from __future__ import annotations

import json
import time
import uuid
from typing import Any, Optional

from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry.sdk.trace import TracerProvider, sampling
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter as GrpcSpanExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter as HttpSpanExporter

from backend.app.core.config import Settings
from backend.app.services.auth_tokens import verify_token

_telemetry_initialized = False
_tracer: trace.Tracer | None = None

# 敏感字段，不记录到 trace
_SENSITIVE_FIELDS = {"password", "token", "api_key", "secret", "authorization"}
_MAX_ATTR_LENGTH = 4096  # 限制属性长度，避免过大


def _truncate(value: str, max_len: int = _MAX_ATTR_LENGTH) -> str:
    """截断过长的字符串"""
    if len(value) <= max_len:
        return value
    return value[:max_len] + f"... [truncated, total {len(value)} chars]"


def _sanitize_dict(data: dict, depth: int = 0) -> dict:
    """过滤敏感字段，限制深度"""
    if depth > 3:
        return {"_truncated": "max depth exceeded"}
    result = {}
    for k, v in data.items():
        if k.lower() in _SENSITIVE_FIELDS:
            result[k] = "[REDACTED]"
        elif isinstance(v, dict):
            result[k] = _sanitize_dict(v, depth + 1)
        elif isinstance(v, list) and len(v) > 10:
            result[k] = f"[list with {len(v)} items]"
        else:
            result[k] = v
    return result


def get_tracer() -> trace.Tracer:
    """获取 tracer 实例，用于创建自定义 span"""
    global _tracer
    if _tracer is None:
        _tracer = trace.get_tracer("kidney-care-assistant")
    return _tracer


def add_span_event(name: str, attributes: dict[str, Any] | None = None) -> None:
    """在当前 span 中添加事件（用于记录重要节点）"""
    span = trace.get_current_span()
    if span and span.is_recording():
        safe_attrs = {}
        if attributes:
            for k, v in attributes.items():
                if isinstance(v, (str, int, float, bool)):
                    safe_attrs[k] = _truncate(str(v)) if isinstance(v, str) else v
                elif isinstance(v, dict):
                    safe_attrs[k] = _truncate(json.dumps(_sanitize_dict(v), ensure_ascii=False))
                elif isinstance(v, list):
                    safe_attrs[k] = _truncate(json.dumps(v, ensure_ascii=False))
                else:
                    safe_attrs[k] = str(v)
        span.add_event(name, attributes=safe_attrs)


def set_span_attributes(attributes: dict[str, Any]) -> None:
    """批量设置当前 span 的属性"""
    span = trace.get_current_span()
    if span and span.is_recording():
        for k, v in attributes.items():
            if isinstance(v, str):
                span.set_attribute(k, _truncate(v))
            elif isinstance(v, (int, float, bool)):
                span.set_attribute(k, v)
            elif v is not None:
                span.set_attribute(k, _truncate(str(v)))


def _default_otlp_endpoint(protocol: str) -> str:
    if protocol == "http/protobuf":
        return "http://localhost:4318/v1/traces"
    return "http://localhost:4317"


def _build_exporter(protocol: str, endpoint: Optional[str]):
    resolved_endpoint = endpoint or _default_otlp_endpoint(protocol)
    if protocol == "http/protobuf":
        return HttpSpanExporter(endpoint=resolved_endpoint)
    insecure = resolved_endpoint.startswith("http://")
    return GrpcSpanExporter(endpoint=resolved_endpoint, insecure=insecure)


def setup_telemetry(settings: Settings) -> bool:
    global _telemetry_initialized
    if _telemetry_initialized or not settings.otel_enabled:
        return False

    sampler = sampling.ParentBased(sampling.TraceIdRatioBased(settings.otel_sample_rate))
    resource = Resource.create({SERVICE_NAME: settings.otel_service_name})
    provider = TracerProvider(resource=resource, sampler=sampler)
    trace.set_tracer_provider(provider)

    exporter = _build_exporter(
        protocol=settings.otel_exporter_otlp_protocol,
        endpoint=settings.otel_exporter_otlp_endpoint,
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))

    LoggingInstrumentor().instrument(set_logging_format=False)
    HTTPXClientInstrumentor().instrument()
    RequestsInstrumentor().instrument()
    _telemetry_initialized = True
    return True


def instrument_fastapi_app(app, settings: Settings) -> None:
    if not settings.otel_enabled:
        return
    FastAPIInstrumentor.instrument_app(app)


def add_request_tracing_middleware(app, settings: Settings) -> None:
    if not settings.otel_enabled:
        return

    @app.middleware("http")
    async def _trace_middleware(request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        # 解析请求体
        body_json: dict | None = None
        raw_body: bytes = b""
        if request.method in {"POST", "PUT", "PATCH"}:
            try:
                raw_body = await request.body()
                if raw_body:
                    body_json = json.loads(raw_body)
            except Exception:
                body_json = None

        # 解析认证信息
        auth_phone: str | None = None
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[len("Bearer ") :].strip()
            if token:
                try:
                    auth_phone = verify_token(settings, token=token)
                except Exception:
                    auth_phone = None

        # 解析 query params
        query_params = dict(request.query_params) if request.query_params else {}

        start = time.perf_counter()
        response = None
        try:
            response = await call_next(request)
            return response
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            span = trace.get_current_span()
            if span and span.is_recording():
                # 基础 HTTP 信息
                span.set_attribute("http.request_id", request_id)
                span.set_attribute("app.duration_ms", round(duration_ms, 2))
                span.set_attribute("http.method", request.method)
                span.set_attribute("http.target", request.url.path)

                route = request.scope.get("route")
                route_path = getattr(route, "path", None)
                if route_path:
                    span.set_attribute("http.route", route_path)

                # 用户信息
                if auth_phone:
                    span.set_attribute("enduser.id", auth_phone)
                    span.set_attribute("enduser.authenticated", True)
                else:
                    span.set_attribute("enduser.authenticated", False)

                # 记录请求事件（包含详细参数）
                request_event_attrs: dict[str, Any] = {
                    "method": request.method,
                    "path": request.url.path,
                }
                if query_params:
                    request_event_attrs["query_params"] = json.dumps(
                        _sanitize_dict(query_params), ensure_ascii=False
                    )
                    # 也设置为 span attribute 方便搜索
                    for k, v in query_params.items():
                        span.set_attribute(f"http.query.{k}", _truncate(str(v), 256))

                if body_json:
                    sanitized_body = _sanitize_dict(body_json)
                    request_event_attrs["body"] = json.dumps(sanitized_body, ensure_ascii=False)

                    # 提取关键业务字段作为 span attributes
                    session_id = body_json.get("session_id")
                    if session_id:
                        span.set_attribute("app.session_id", str(session_id))

                    message = body_json.get("message")
                    if message:
                        span.set_attribute("app.request.message", _truncate(str(message), 500))
                        span.set_attribute("app.request.message_length", len(str(message)))

                    options = body_json.get("options") or {}
                    provider = options.get("provider") or body_json.get("provider")
                    model = options.get("model") or body_json.get("model")
                    if provider:
                        span.set_attribute("app.llm.provider", str(provider))
                    if model:
                        span.set_attribute("app.llm.model", str(model))

                    images = body_json.get("images")
                    if isinstance(images, list):
                        span.set_attribute("app.request.images_count", len(images))

                span.add_event("http.request", attributes=request_event_attrs)

                # 响应信息
                if response is not None:
                    status_code = response.status_code
                    span.set_attribute("http.status_code", status_code)
                    content_type = response.headers.get("content-type", "")
                    is_streaming = "text/event-stream" in content_type
                    span.set_attribute("app.response.streaming", is_streaming)

                    content_length = response.headers.get("content-length")
                    if content_length and content_length.isdigit():
                        span.set_attribute("app.response.content_length", int(content_length))

                    span.add_event("http.response", attributes={
                        "status_code": status_code,
                        "content_type": content_type,
                        "streaming": is_streaming,
                    })

            if response is not None:
                response.headers["X-Request-ID"] = request_id

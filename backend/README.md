# 家庭医生助手后端

基于 FastAPI 的 LLM 网关（默认对接 LM Studio 的 OpenAI 兼容接口）。

## 环境准备
- Python 3.11+ 推荐
- 虚拟环境：`python -m venv .venv && source .venv/bin/activate`
- 安装依赖：`pip install -r requirements.txt`
- 配置 `.env`（参考仓库根目录 `.env.example`）：
  - `LLM_BASE_URL`、`LLM_MODEL`、`LLM_API_KEY`（本地 LM Studio 默认 `lm-studio`）
  - `LLM_TIMEOUT`、`LLM_MAX_RETRIES`
  - （可选）`ENABLE_RAG`、`ENABLE_TOOLS`、`DATA_DIR`

## 运行
- 在 `backend/` 下启动：`python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
- 交互文档：`http://127.0.0.1:8000/docs`
- 响应头自动附带 `X-Request-ID` 便于链路追踪。

## API 摘要
- `POST /api/v1/chat`：返回 `ChatResponse`，`meta` 包含 `request_id/model/provider/latency_ms`
- `POST /api/v1/chat/stream`：`text/event-stream`，事件顺序 `meta` → 多个 `delta` → `done`
  - `meta`: `{request_id, model, provider}`
  - `delta`: `{content}`，逐段文本
  - `done`: `{latency_ms}`
- 前端需用 `fetch + ReadableStream` 解析 SSE；原生 `EventSource` 不支持 POST/自定义 header。

## 目录速览
- `app/main.py`：FastAPI 入口，lifespan 初始化 settings/LLM 客户端与路由。
- `app/config.py`：Pydantic Settings，加载 `.env`。
- `app/routers/`：按模块拆分的路由（chat/kb/ws）。
- `app/schemas/`：请求/响应模型。
- `app/services/`：`LLMClient` 与对话服务。
- `app/middleware/request_id.py`：请求 ID 透传 + 结构化日志。
- `docs/runbook.md`：本地运行、curl 验证与排障说明。

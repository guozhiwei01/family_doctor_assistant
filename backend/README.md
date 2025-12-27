# Backend README

Entry point: backend/app/main.py

Run (from repo root):
uvicorn backend.app.main:app --reload

Tracing (OpenTelemetry):
- Set `OTEL_ENABLED=true` and point `OTEL_EXPORTER_OTLP_ENDPOINT` to your collector.
- Example: `OTEL_ENABLED=true OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317 uvicorn backend.app.main:app --reload`

# 后端 API 说明

## Base URL
- 默认：`http://127.0.0.1:8000`

## 统一请求体
`ChatRequest`
- `message`: string，必填
- `session_id`: string | null，可选（用于客户端会话标识透传）

## 1) 非流式对话
`POST /api/v1/chat`

### Response JSON
`ChatResponse`
- `reply`: string
- `session_id`: string | null

### 示例
```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"头痛怎么办？","session_id":"demo-123"}'
```

## 2) 流式对话
`POST /api/v1/chat/stream`

### Response
- `Content-Type: text/plain; charset=utf-8`
- 以 chunked 方式返回纯文本分块；前端持续读取并拼接渲染。

### 示例
```bash
curl -N -X POST http://127.0.0.1:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message":"给我一个肾脏保健的建议","session_id":"demo-123"}'
```

## 错误与降级
- 未配置模型（既没有 `OPENAI_API_KEY` 也没有 `LLM_BASE_URL`）时，会返回可读提示文本（不会 500）。
- 本地模型不可达/代理环境异常等导致的模型调用失败，也会返回可读错误提示，方便前端直接展示与排障。


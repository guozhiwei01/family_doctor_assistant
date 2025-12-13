# 家庭医生助手：业务与技术架构概览

## 1. 业务定位（What）
“家庭医生助手”是一个面向大众健康咨询的对话式应用，提供：
- 常见症状的初步分析与健康建议
- 生活方式、预防措施、就医指引等通用信息

产品原则（安全边界）：
- 输出为健康科普与就医建议，不替代线下诊断
- 不提供具体药物剂量与处方级细节（由系统提示词约束）

## 2. 用户使用流程（User Flow）
1) 用户在前端页面输入问题并发送  
2) 前端调用后端聊天接口（优先流式 `/api/v1/chat/stream`）  
3) 后端通过 LangChain + ChatOpenAI（OpenAI 或本地 OpenAI 兼容服务，如 LM Studio）生成回复  
4) 回复以“流式分块”传回前端并实时渲染（若流式不可用可回退到非流式接口）  

## 3. 技术架构（High-level）

### 3.1 组件划分
- 前端（`frontend/index.html`）
  - 零构建单页（Vue 3 + Tailwind CDN）
  - Fetch 调用后端 REST API
  - 流式读取 `ReadableStream` 并增量渲染
  - 支持浅色/深色主题切换、回复一键复制

- 后端（`backend/`）
  - FastAPI 提供对话 API
  - Service 层封装 LLM 调用与提示词
  - 可对接：
    - OpenAI（`OPENAI_API_KEY`）
    - 本地 OpenAI 兼容服务（`LLM_BASE_URL`，如 LM Studio）

### 3.2 模块与关键文件
- `backend/app/main.py`
  - FastAPI 应用入口
  - 路由：
    - `POST /api/v1/chat`（非流式）
    - `POST /api/v1/chat/stream`（流式）
  - 启动时自动加载仓库根目录 `.env`（不覆盖已有环境变量）

- `backend/app/models.py`
  - Pydantic 请求/响应模型：`ChatRequest`、`ChatResponse`

- `backend/services/chat_service.py`
  - 对话核心逻辑：
    - 家庭医生系统提示词
    - 构建 LangChain pipeline（流式/非流式两套）
    - `generate_reply()` 与 `stream_reply()`

- `backend/services/llm_factory.py`
  - 统一创建 `ChatOpenAI`，兼容不同版本参数差异
  - 自动读取 base_url / api_key 并开启 streaming

- `backend/services/env_loader.py`
  - 轻量 `.env` 加载器（无外部依赖）

- `backend/chat_cli.py`
  - 终端聊天客户端（便于调试），直接调用 service 层

## 4. 接口设计（API）

### 4.1 非流式
`POST /api/v1/chat`
- Request JSON：
  - `message`: string（必填）
  - `session_id`: string | null（可选）
- Response JSON：
  - `reply`: string
  - `session_id`: string | null

### 4.2 流式
`POST /api/v1/chat/stream`
- Request JSON：同上
- Response：`text/plain`（chunked streaming）
  - 前端通过 `response.body.getReader()` 逐块读取并追加到 UI

## 5. 配置与运行（Config & Run）

### 5.1 环境变量（建议写在仓库根目录 `.env`）
二选一：
- OpenAI：
  - `OPENAI_API_KEY=...`
  - （可选）`LLM_MODEL=gpt-4o-mini`
- 本地 OpenAI 兼容服务（LM Studio 等）：
  - `LLM_BASE_URL=http://127.0.0.1:1234/v1`
  - `LLM_MODEL=...`
  - （可选）`LLM_API_KEY=local-api-key`

### 5.2 启动
- 后端：
  - `cd backend`
  - `python -m uvicorn app.main:app --reload --port 8000`
  - 或显式指定 env：`python -m uvicorn app.main:app --reload --port 8000 --env-file ../.env`
- 前端：
  - `cd frontend`
  - `python3 -m http.server 4173`
  - 浏览器打开 `http://127.0.0.1:4173`

## 6. 会话与上下文（Session）
当前 `session_id` 作为客户端标识透传到后端元信息中；是否“真实记忆上下文”取决于 LLM/链路是否接入对话历史存储（现阶段以单轮为主，可扩展为多轮记忆）。

## 7. 风险与扩展点（Roadmap）
- 医疗安全：进一步完善提示词与风险提示（红旗症状、紧急就医等）
- 对话记忆：按 `session_id` 持久化对话历史并接入 LangChain memory
- 结构化输出：对症状问诊可输出结构化 JSON（便于前端展示与复核）
- 权限与审计：日志脱敏、隐私合规、可配置 CORS 与访问控制

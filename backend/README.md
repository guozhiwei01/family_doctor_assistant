# 家庭医生助手后端

基于 FastAPI + Pydantic + LangChain 的后端骨架，提供 `/api/v1/chat` 聊天接口。

## 环境准备
- Python 3.11+ 推荐
- 安装虚拟环境：`python -m venv .venv && source .venv/bin/activate`
- 安装依赖：`pip install -r requirements.txt`
- 二选一配置模型：
  - 使用本地大模型（OpenAI 兼容接口）：设置 `LLM_BASE_URL`（例如 `http://127.0.0.1:1234/v1`）和 `LLM_MODEL`
  - 使用 OpenAI：设置 `OPENAI_API_KEY`
- 后端启动时会尝试加载仓库根目录的 `.env`（不覆盖已有变量）；也可在运行 `uvicorn` 时使用 `--env-file ../.env`

## 运行
- 开发模式启动：`uvicorn app.main:app --reload --port 8000`
- 接口示例：
  ```bash
  curl -X POST http://localhost:8000/api/v1/chat \
    -H "Content-Type: application/json" \
    -d '{"message": "头痛怎么办？", "session_id": "demo-123"}'
  ```
  未配置 `OPENAI_API_KEY` 且未配置 `LLM_BASE_URL` 时会返回缺少配置的提示；配置后将通过 LangChain + ChatOpenAI 返回模型回答。

## 本地模型（127.0.0.1:1234）配置示例
- 设置环境变量（也可参考根目录 `.env.example`）：
  - `LLM_BASE_URL=http://127.0.0.1:1234/v1`
  - `LLM_MODEL=<你的模型ID>`
- 模型 ID 通常可通过以下接口查看：
  - `curl http://127.0.0.1:1234/v1/models`

## 项目结构
- `app/main.py`：FastAPI 应用入口与路由。
- `app/models.py`：Pydantic 请求/响应模型。
- `services/chat_service.py`：封装 LangChain 对话调用的服务层（内置 ChatPromptTemplate + ChatOpenAI + StrOutputParser）。
- `requirements.txt`：项目依赖。

## 下一步
- 按业务需求调整 Prompt/模型或接入工具；可在 `.env.example` 中记录所需环境变量。
- 添加单元测试与运行脚本，确保接口契约稳定。

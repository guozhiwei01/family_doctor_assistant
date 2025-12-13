# 本地运行与排障手册

## 1. 环境准备
- Python：建议 3.10+（项目依赖以 `backend/requirements.txt` 为准）
- 虚拟环境（在仓库根目录）：
  - `python -m venv .venv`
  - `source .venv/bin/activate`
  - `pip install -r backend/requirements.txt`

## 2. 模型配置
后端启动时会读取仓库根目录 `.env`（不覆盖已存在的环境变量）。

二选一：
- OpenAI：
  - `OPENAI_API_KEY=...`
  - （可选）`LLM_MODEL=gpt-4o-mini`
- 本地 OpenAI 兼容服务（例如 LM Studio）：
  - `LLM_BASE_URL=http://127.0.0.1:1234/v1`
  - `LLM_MODEL=<你的模型ID>`
  - （可选）`LLM_API_KEY=local-api-key`

## 3. 启动命令
建议绑定到本机地址，避免权限/沙箱环境带来的监听限制。

### 3.1 启动后端（FastAPI）
两种方式任选其一：
- 不激活 venv（直接用 venv 的 python，最稳）：
  - `cd backend && ../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
- 先激活 venv：
  - `source .venv/bin/activate`
  - `cd backend && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`

### 3.2 启动前端（静态页）
- `cd frontend && ../.venv/bin/python -m http.server 4173 --bind 127.0.0.1`
- 浏览器打开：`http://127.0.0.1:4173`

## 4. 停止服务
- 找到进程后停止：
  - `ps -ef | rg "uvicorn app.main:app|http.server 4173"`
  - `kill <PID>`

## 5. 常见问题

### 5.1 `Address already in use`
端口被占用（例如 8000 已有后端在跑）。
- 查看占用：
  - `lsof -iTCP:8000 -sTCP:LISTEN -n -P`
- 结束占用：
  - `kill <PID>`
  - 或 `fuser -k 8000/tcp`
- 或改端口启动：
  - `--port 8001`，并在前端把 API Base 改成 `http://127.0.0.1:8001`

### 5.2 返回 500 或提示模型调用失败
优先检查：
- 本地模型服务是否已启动、`LLM_BASE_URL` 是否可访问
- 是否误配了代理环境变量（例如 `ALL_PROXY` / `HTTP_PROXY` / `HTTPS_PROXY`）
  - 本项目对本地 `LLM_BASE_URL` 会尽量忽略代理环境，避免 SOCKS 代理导致的依赖问题


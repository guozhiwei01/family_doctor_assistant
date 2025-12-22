# 多提供商 LLM 配置指南

本项目现在支持多个 LLM 提供商,您可以轻松在不同的 AI 服务之间切换。

## 支持的提供商

1. **Google Gemini** - Google 的最新 AI 模型
2. **OpenAI** - GPT-4, GPT-4o-mini 等
3. **LM Studio** - 本地运行的开源模型

## 快速开始

### 1. 配置环境变量

复制 `.env.example` 到 `.env`:
```bash
cp .env.example .env
```

### 2. 选择提供商

在 `.env` 文件中设置 `LLM_PROVIDER`:

#### 使用 Google Gemini (推荐)
```bash
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-api-key-here
GEMINI_MODEL=gemini-2.0-flash-exp
```

获取 API Key: https://aistudio.google.com/apikey

#### 使用 OpenAI
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

#### 使用 LM Studio (本地)
```bash
LLM_PROVIDER=lmstudio
LLM_BASE_URL=http://127.0.0.1:1234/v1
LLM_MODEL=your-local-model-id
LLM_API_KEY=lm-studio
```

### 3. 安装依赖

```bash
pip install -r backend/requirements.txt
```

### 4. 测试配置

```bash
python test_llm_client.py
```

### 5. 启动服务

```bash
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 提供商对比

| 特性 | Gemini | OpenAI | LM Studio |
|------|--------|--------|-----------|
| 成本 | 免费额度 | 按使用付费 | 完全免费 |
| 速度 | 快 | 快 | 取决于硬件 |
| 隐私 | 云端 | 云端 | 本地 |
| 模型 | Gemini 2.0 | GPT-4o | 开源模型 |

## 切换提供商

只需修改 `.env` 文件中的 `LLM_PROVIDER` 值,然后重启服务即可:

```bash
# 切换到 Gemini
LLM_PROVIDER=gemini

# 切换到 OpenAI  
LLM_PROVIDER=openai

# 切换到 LM Studio
LLM_PROVIDER=lmstudio
```

## API 使用示例

### 请求格式 (所有提供商通用)

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好,请介绍一下肾脏保健知识",
    "session_id": "demo-123"
  }'
```

### 流式请求

```bash
curl -N -X POST http://127.0.0.1:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "如何预防肾结石?",
    "session_id": "demo-123"
  }'
```

## 故障排除

### Gemini API 错误
- 检查 API Key 是否正确
- 确认网络可以访问 Google API
- 查看配额限制: https://aistudio.google.com/

### OpenAI API 错误
- 验证 API Key 有效性
- 检查账户余额
- 确认模型名称正确

### LM Studio 连接失败
- 确认 LM Studio 正在运行
- 检查端口是否正确 (默认 1234)
- 验证模型已加载

## 高级配置

### 自定义超时和重试

```bash
LLM_TIMEOUT=60        # 请求超时时间(秒)
LLM_MAX_RETRIES=3     # 最大重试次数
```

### 启用 RAG 和工具

```bash
ENABLE_RAG=true       # 启用检索增强生成
ENABLE_TOOLS=true     # 启用工具调用
DATA_DIR=./data       # 数据目录
```

## 开发者信息

### 添加新提供商

1. 在 `backend/app/services/` 创建新客户端类
2. 实现 `LLMClientProtocol` 接口
3. 在 `llm_client.py` 的 `create_llm_client()` 中注册
4. 更新 `config.py` 添加配置项

### 架构说明

```
app/services/
├── llm_client.py          # 工厂函数和协议定义
├── gemini_client.py       # Gemini 客户端
├── openai_client.py       # OpenAI 客户端
└── lmstudio_client.py     # LM Studio 客户端
```

所有客户端都实现相同的接口,确保无缝切换。

## 许可证

本项目遵循原项目许可证。

# 模型更新说明

## ✅ 已更新到 Gemini 3 Flash Preview

### 更新内容

**旧模型**: `gemini-2.0-flash-exp`  
**新模型**: `models/gemini-3-flash-preview`

### 更新的文件

1. ✅ `.env` - 运行时配置
2. ✅ `backend/app/config.py` - 默认配置
3. ✅ `.env.example` - 配置示例

### 当前配置

```bash
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIzaSyAYz7_ekPQngR0grefn5Aldw9Vy6jGfHDc
GEMINI_MODEL=models/gemini-3-flash-preview
```

### 服务状态

- ✅ 后端服务已自动重新加载
- ✅ 新模型配置已生效
- ✅ 可以开始使用

### Gemini 3 Flash Preview 特性

Gemini 3 Flash Preview 是 Google 最新的预览版模型,具有以下特点:

- 🚀 **更快的响应速度**
- 🎯 **更准确的理解能力**
- 💡 **改进的推理能力**
- 🌐 **更好的多语言支持**

### 测试新模型

#### 方式 1: 使用测试页面
```bash
cd frontend
python -m http.server 4173 --bind 127.0.0.1
# 访问: http://127.0.0.1:4173/test-llm.html
```

#### 方式 2: 使用 curl
```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "你好,请用一句话介绍你自己"}'
```

#### 方式 3: 使用 API 文档
访问: http://127.0.0.1:8000/docs

### 注意事项

⚠️ **速率限制**: Gemini API 免费额度有限,如遇速率限制错误,请:
- 等待一段时间后重试
- 查看配额使用情况: https://aistudio.google.com/
- 考虑升级到付费计划

### 回退到旧模型

如需回退,修改 `.env`:
```bash
GEMINI_MODEL=gemini-2.0-flash-exp
```

然后重启服务或等待自动重载。

---

**更新时间**: 2025-12-19  
**状态**: ✅ 已完成并生效

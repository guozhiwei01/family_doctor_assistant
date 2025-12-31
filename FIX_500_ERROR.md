# 🔧 修复 500 Internal Server Error

## 问题诊断

通过诊断脚本发现，500 错误的根本原因是：**嵌入模型配置错误**

```
text-embedding-3-small is not a valid model identifier
```

## 问题分析

- `text-embedding-3-small` 是 **OpenAI 的 API 嵌入模型**
- 你的代码使用 `sentence-transformers` 库，它只能加载 **HuggingFace 的开源模型**
- 系统尝试从 HuggingFace 下载 `sentence-transformers/text-embedding-3-small`，但该模型不存在

## 解决方案

### 方案1：使用本地开源模型（推荐）✅

编辑你的 `.env` 文件，修改或注释掉 `EMBEDDING_MODEL` 配置：

```bash
# ========== RAG 配置 ==========
# OPENAI_API_KEY=sk-your-api-key-here

# 使用本地开源嵌入模型（推荐）
# 不设置 EMBEDDING_MODEL，使用默认的 BAAI/bge-m3
# 或者显式设置以下任一模型：

# 选项1: BAAI/bge-m3 (推荐，中英文都支持，8192 tokens)
# EMBEDDING_MODEL=BAAI/bge-m3

# 选项2: 轻量级模型（faster, smaller）
# EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# 选项3: 中文优化模型
# EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5

# 注释掉或删除 OpenAI 模型配置
# EMBEDDING_MODEL=text-embedding-3-small  # ❌ 这个不能用！

# LLM_MODEL=gpt-4-turbo
CHUNK_SIZE=600
CHUNK_OVERLAP=80
TOP_K_MAX=20
```

### 方案2：使用 OpenAI API 嵌入模型

如果你确实想使用 OpenAI 的嵌入服务，需要：

1. **修改代码**：在 `backend/app/services/rag/embeddings.py` 中添加 OpenAI API 支持
2. **配置 API Key**：设置 `OPENAI_API_KEY`
3. **处理 API 调用**：将 sentence-transformers 替换为 OpenAI API 调用

**注意**：这需要修改代码，并且会产生 API 费用。

## 快速修复步骤

1. **编辑 `.env` 文件**：
   ```bash
   # 找到这一行并注释掉或删除
   # EMBEDDING_MODEL=text-embedding-3-small
   
   # 可选：显式设置为默认模型（或者直接注释掉，使用代码中的默认值）
   # EMBEDDING_MODEL=BAAI/bge-m3
   ```

2. **重启应用**：
   ```bash
   # 如果使用 uvicorn
   # 按 Ctrl+C 停止，然后重新运行
   ```

3. **验证修复**：
   ```bash
   python backend/scripts/diagnose_500.py
   ```
   应该会看到：
   ```
   ✅ Embedding service initialized
   ✅ RAG Service initialized successfully
   ```

## 推荐模型对比

| 模型 | 维度 | 优势 | 适用场景 |
|------|------|------|---------|
| **BAAI/bge-m3** | 1024 | 多语言，长文本(8192) | 🌟 推荐，中英文混合 |
| BAAI/bge-small-zh-v1.5 | 512 | 中文优化，快速 | 纯中文场景 |
| paraphrase-multilingual-MiniLM-L12-v2 | 384 | 轻量，多语言 | 资源受限环境 |

## 首次运行注意

第一次运行时，模型会从 HuggingFace 自动下载（约 300MB-2GB），需要：
- 稳定的网络连接
- 等待几分钟下载时间
- 确保有足够的磁盘空间

下载后会缓存到：`~/.cache/huggingface/`

## 验证修复成功

运行诊断脚本，应看到全部通过：
```bash
python backend/scripts/diagnose_500.py
```

期望输出：
```
✅ Embedding service initialized
   - Dimension: 1024
✅ Test encoding successful
✅ Vector store initialized
✅ RAG Service initialized successfully
✅ ALL DIAGNOSTICS COMPLETED
```

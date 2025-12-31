# 知识库管理功能使用指南

## 🎉 问题已修复！

**原因**：前端JavaScript代码中缺少完整的知识库(`KB`)管理函数实现，导致点击"知识库管理"按钮后页面空白。

**修复内容**：
- ✅ 实现 `openKnowledgeBase()` - 打开知识库modal并加载数据
- ✅ 实现 `fetchTenants()` - 获取用户的租户列表
- ✅ 实现 `fetchDocuments()` - 获取当前租户的文档列表
- ✅ 实现 `fetchStats()` - 获取统计数据
- ✅ 实现 `uploadDocument()` - 上传新文档到RAG系统
- ✅ 实现 `deleteDocument()` - 删除指定文档
- ✅ 实现 `formatDate()` - 格式化日期显示
- ✅ 添加 `currentTenantId` watcher - 自动更新tenant变化

## 🚀 如何使用

### 1. 启动应用

确保后端服务正在运行：
```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. 登录系统

使用以下测试账号登录：
- 📱 手机号: `13203803103`
- 🔒 密码: `123456`

### 3. 访问知识库管理

1. 点击左侧边栏的 **"知识库管理"** 按钮
2. 系统会自动加载您的租户信息和文档列表

## 📚 功能说明

### 文档列表标签

- **查看文档**：显示所有已上传的文档
  - 文档名称
  - 上传时间（智能显示："刚刚"、"5分钟前"、"3小时前"等）
  - 文档状态
- **删除文档**：鼠标悬停时显示删除按钮

### 数据统计标签

- 📊 **文档总数**：当前租户的文档数量
- 📦 **知识片段**：文档被分割成的chunk数量
- 👥 **成员数量**：租户成员总数
- 🔍 **查询次数**：RAG查询历史记录

### 上传新文档

1. **填写信息**：
   - 文档名称：例如 "肾病饮食指南"
   - 文档内容：粘贴您的知识内容
   
2. **点击"添加文档"**

3. **后台处理**：
   - 自动分割文档为chunks
   - 生成embeddings（使用 BAAI/bge-m3模型）
   - 存储到FAISS向量数据库
   - 状态变为 "ready"

## 🛠 技术细节

### API端点

```javascript
// 获取租户列表
GET /api/v1/rag/tenants/me

// 获取文档列表
GET /api/v1/rag/documents?tenant_id=1&limit=50

// 上传文档
POST /api/v1/rag/documents?tenant_id=1

// 删除文档
DELETE /api/v1/rag/documents/{id}?tenant_id=1

// 获取统计
GET /api/v1/rag/tenants/{tenant_id}/stats
```

### 文档上传流程

```
用户输入文档
    ↓
前端发送POST请求
    ↓
后端RAG Service处理
    ↓
1. 创建文档记录（status: processing）
2. 分割文档（chunk_size=600, overlap=80）
3. 生成embeddings（BAAI/bge-m3, dim=1024）
4. 存储chunks到PostgreSQL
5. 添加vectors到FAISS
6. 更新文档状态（status: ready）
    ↓
前端刷新列表
```

## 🎯 已测试的功能

✅ 租户列表加载
✅ 文档列表显示
✅ 新文档上传
✅ 文档删除
✅ 统计数据查看
✅ 租户切换（如果有多个租户）
✅ 日期格式化显示
✅ 错误处理和提示

## 📝 示例：上传测试文档

```
文档名称：慢性肾病饮食指南

文档内容：
慢性肾病患者的饮食管理非常重要。首先，应该控制蛋白质的摄入量，避免加重肾脏负担。
其次，要限制钠盐的摄入，每天不超过3克，以防止水肿和高血压。
此外，还需要注意钾和磷的摄入，避免高钾血症和高磷血症。
建议多吃新鲜蔬菜和水果，但要注意选择低钾的品种。
```

上传后，系统会自动：
- 将文档分割为2-3个chunks
- 为每个chunk生成1024维的向量
- 存储到FAISS向量数据库
- 可用于后续的RAG问答查询

## 🔍 故障排查

### 如果modal打开后仍然空白

1. **检查浏览器控制台**：
   ```javascript
   // 打开开发工具 F12
   // 查看Console标签是否有错误
   ```

2. **检查网络请求**：
   ```javascript
   // Network标签
   // 确认API请求都返回200状态码
   ```

3. **确认登录状态**：
   ```javascript
   // Application -> Local Storage
   // 确认 authToken 存在
   ```

### 常见错误

| 错误信息 | 原因 | 解决方法 |
|---------|------|---------|
| "请先登录" | 未登录 | 访问 login.html 登录 |
| "获取文档失败" | API错误 | 检查后端服务是否运行 |
| "上传失败" | 未填写信息 | 填写完整的名称和内容 |
| "User-tenant relationship not found" | 数据未初始化 | 运行 `python backend/scripts/init_rag.py` |

## 🎊 完成！

现在您可以：
1. ✅ 查看和管理知识库文档
2. ✅ 上传新的知识内容
3. ✅ 删除过时的文档
4. ✅ 查看统计数据

所有文档都会被自动处理成向量，可以在对话中通过RAG增强回答质量！

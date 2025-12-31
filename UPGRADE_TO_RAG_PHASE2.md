# 升级到 RAG 二期部署指南

## 📋 升级概述

从一期升级到二期（RAG系统），需要：
1. 备份现有数据
2. 更新代码和依赖
3. 运行数据库迁移（添加RAG表）
4. 更新环境配置
5. 重启服务

**预计时间**: 10-15分钟  
**停机时间**: 约2-3分钟

---

## 🚀 升级步骤

### 步骤1：连接到AWS服务器

```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
cd /opt/kidney-care  # 或你的应用目录
```

### 步骤2：备份现有数据

```bash
# 备份数据库
pg_dump -U postgres -d kidney_care > backup_phase1_$(date +%Y%m%d).sql

# 备份当前代码
cp -r /opt/kidney-care /opt/kidney-care.backup.$(date +%Y%m%d)

# 备份环境配置
cp .env .env.backup
```

### 步骤3：停止服务

```bash
sudo systemctl stop kidney-care
```

### 步骤4：更新代码

```bash
# 方法A：使用Git（如果你的代码在Git仓库）
git pull origin main

# 方法B：手动上传（从本地上传新代码）
# 在本地机器执行：
# scp -i your-key.pem -r d:\project\python\kidney-care-assistant/* ubuntu@your-ec2-ip:/opt/kidney-care/
```

### 步骤5：更新Python依赖

```bash
# 激活虚拟环境
source .venv/bin/activate

# 更新依赖（包含RAG相关包）
pip install --upgrade pip
pip install -r backend/requirements.txt

# 预下载embedding模型（约120MB，避免首次使用时下载）
python3 << 'EOF'
from sentence_transformers import SentenceTransformer
print("下载 BAAI/bge-m3 模型...")
model = SentenceTransformer('BAAI/bge-m3')
print("模型缓存成功！")
EOF
```

### 步骤6：运行数据库迁移

```bash
# 运行RAG schema迁移
psql -U postgres -d kidney_care -h localhost -f backend/SQL/2_rag_schema.sql

# 验证表已创建
psql -U postgres -d kidney_care -h localhost -c "\dt rag_*"
```

**预期输出**：
```
 rag_chunks
 rag_documents
 rag_faiss_mappings
 rag_query_logs
 rag_tenants
 rag_user_tenants
```

### 步骤7：更新环境配置

```bash
nano .env
```

**确保以下配置存在**：
```bash
# RAG 功能开关
ENABLE_RAG=true

# Embedding 模型
EMBEDDING_MODEL=BAAI/bge-m3

# 分块设置
CHUNK_SIZE=600
CHUNK_OVERLAP=80

# 检索设置
TOP_K=10
TOP_K_MAX=20
MIN_SCORE=0.2

# 存储路径
FAISS_BASE_DIR=/opt/kidney-care/data/faiss
UPLOAD_BASE_DIR=/opt/kidney-care/data/uploads

# Prompt版本
PROMPT_VERSION=v1.0
```

### 步骤8：创建数据目录

```bash
mkdir -p /opt/kidney-care/data/faiss
mkdir -p /opt/kidney-care/data/uploads
chmod -R 755 /opt/kidney-care/data
```

### 步骤9：重启服务

```bash
sudo systemctl start kidney-care

# 等待几秒
sleep 3

# 检查服务状态
sudo systemctl status kidney-care
```

### 步骤10：验证部署

```bash
# 检查API是否响应
curl http://localhost:8000/docs

# 测试RAG端点
curl http://localhost:8000/api/v1/rag/documents

# 查看日志
sudo journalctl -u kidney-care -f
```

---

## ✅ 验证清单

运行以下命令验证升级成功：

```bash
# 1. 服务运行中
sudo systemctl is-active kidney-care
# 预期输出: active

# 2. API响应正常
curl -s http://localhost:8000/docs | grep -q "FastAPI" && echo "✓ API正常"

# 3. RAG表已创建
psql -U postgres -d kidney_care -c "SELECT COUNT(*) FROM rag_tenants;" 2>/dev/null && echo "✓ RAG表正常"

# 4. 数据目录存在
[ -d "/opt/kidney-care/data/faiss" ] && echo "✓ FAISS目录存在"

# 5. Embedding模型已缓存
python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3')" 2>/dev/null && echo "✓ 模型已缓存"
```

---

## 🧪 测试RAG功能

### 1. 创建租户（如果还没有）

```bash
curl -X POST "http://localhost:8000/api/v1/rag/tenants" \
  -H "Authorization: Bearer test-token" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "测试医院",
    "description": "测试租户"
  }'
```

### 2. 上传测试文档

```bash
curl -X POST "http://localhost:8000/api/v1/rag/documents?tenant_id=1" \
  -H "Authorization: Bearer test-token" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "肾病护理指南",
    "content": "慢性肾病患者应注意低盐饮食，每日盐摄入量不超过6克。同时要控制蛋白质摄入，优质蛋白为主。定期监测肾功能指标。",
    "visibility": "tenant"
  }'
```

### 3. 测试RAG查询

```bash
curl -X POST "http://localhost:8000/api/v1/rag/query?tenant_id=1" \
  -H "Authorization: Bearer test-token" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "肾病患者应该如何饮食？",
    "top_k": 5,
    "include_sources": true
  }'
```

---

## 🔄 回滚方案（如果升级失败）

```bash
# 1. 停止服务
sudo systemctl stop kidney-care

# 2. 恢复代码
rm -rf /opt/kidney-care
mv /opt/kidney-care.backup.$(date +%Y%m%d) /opt/kidney-care

# 3. 恢复数据库
psql -U postgres -d kidney_care < backup_phase1_$(date +%Y%m%d).sql

# 4. 恢复配置
cp .env.backup .env

# 5. 重启服务
sudo systemctl start kidney-care
```

---

## 📊 性能优化建议

### 对于 t2.micro 实例：

```bash
# 1. 检查内存使用
free -h

# 2. 如果内存紧张，调整uvicorn workers
sudo nano /etc/systemd/system/kidney-care.service
# 修改: --workers 1  (从2改为1)

sudo systemctl daemon-reload
sudo systemctl restart kidney-care
```

### 对于生产环境：

考虑升级到 **t3.small** (2 vCPU, 2GB RAM)：
- 更好的RAG性能
- 支持更多并发查询
- 成本约 $15/月

---

## 🐛 常见问题

### 问题1: 模型下载失败

```bash
# 手动下载模型
pip install huggingface_hub
python3 -c "from huggingface_hub import snapshot_download; snapshot_download('BAAI/bge-m3')"
```

### 问题2: 数据库迁移失败

```bash
# 检查错误
psql -U postgres -d kidney_care -f backend/SQL/2_rag_schema.sql 2>&1 | tee migration_error.log

# 如果表已存在，可以跳过
```

### 问题3: 服务启动失败

```bash
# 查看详细日志
sudo journalctl -u kidney-care -n 100 --no-pager

# 检查配置
python3 -c "from backend.app.core.config import settings; print(settings.ENABLE_RAG)"
```

### 问题4: 内存不足

```bash
# 添加swap空间
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

---

## 📞 升级后检查

```bash
# 创建健康检查脚本
cat > /opt/kidney-care/health_check.sh << 'EOF'
#!/bin/bash
echo "=== 健康检查 ==="
echo -n "服务状态: "
systemctl is-active kidney-care
echo -n "API响应: "
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/docs
echo ""
echo -n "数据库连接: "
psql -U postgres -d kidney_care -c "SELECT 1" > /dev/null 2>&1 && echo "OK" || echo "FAILED"
echo -n "内存使用: "
free -h | awk 'NR==2 {print $3 "/" $2}'
echo -n "磁盘使用: "
df -h / | awk 'NR==2 {print $5}'
EOF

chmod +x /opt/kidney-care/health_check.sh
./health_check.sh
```

---

## 🎉 升级完成

升级成功后，你的系统将具备：

✅ **文档管理** - 上传、存储医疗文档  
✅ **智能检索** - 基于向量相似度的文档检索  
✅ **RAG问答** - 结合知识库的智能问答  
✅ **多租户隔离** - 数据安全隔离  
✅ **查询日志** - 完整的审计追踪  

**API文档**: http://your-server-ip/docs  
**RAG端点**: `/api/v1/rag/*`

---

## 📚 相关文档

- `RAG_IMPLEMENTATION.md` - RAG系统详细说明
- `README.md` - 项目总体说明
- `backend/SQL/2_rag_schema.sql` - 数据库schema

---

**升级时间**: 预计10-15分钟  
**建议时间**: 业务低峰期  
**备份**: 升级前必须备份！

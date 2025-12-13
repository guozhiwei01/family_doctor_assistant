# 家庭医生助手前端（Vue 3）

一个零构建的单页，直接通过浏览器与后端 `/api/v1/chat` 对话。

## 快速启动
1) 确保后端在本地运行：`cd backend && uvicorn app.main:app --reload --port 8000`
2) 在仓库根目录起一个静态服务（或直接双击打开文件）：
   ```bash
   cd frontend
   python -m http.server 4173
   # 浏览器访问 http://127.0.0.1:4173
   ```
   也可以直接用浏览器打开 `frontend/index.html`（file://），后端需允许 CORS。
3) 页面上可修改 API Base（默认 `http://127.0.0.1:8000`）和 Session ID；输入问题回车发送。

## 功能
- Vue 3 + Fetch，字符级“流式”打字效果。
- 会话 ID 可自定义/重置，方便保持上下文。
- 简单错误提示（后端未启动、接口异常等）。

> 说明：本页使用 CDN 加载 Vue 和字体，无需额外构建步骤。确保网络可访问 CDN 域名。

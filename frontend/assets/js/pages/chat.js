const { createApp, computed, ref, reactive, nextTick, onMounted, watch } = Vue;



createApp({

  setup() {

    const theme = ref(localStorage.getItem("theme") || "light");

    const storedApiBase = localStorage.getItem("apiBase");

    // Auto-detect API base: use localhost for local dev, otherwise use current origin
    const isLocalDev = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
    const defaultApiBase = isLocalDev ? "http://127.0.0.1:8000" : window.location.origin;

    // In production, ignore stored localhost addresses
    const isStoredLocalhost = storedApiBase && (storedApiBase.includes('127.0.0.1') || storedApiBase.includes('localhost'));
    const apiBase = ref((!isLocalDev && isStoredLocalhost) ? defaultApiBase : (storedApiBase || defaultApiBase));

    const sessionId = ref(`web-${Date.now()}`);

    const draft = ref("");

    const messages = ref([]);

    const loading = ref(false);

    const abortController = ref(null);

    const error = ref("");

    const messageList = ref(null);

    const showSidebar = ref(false);

    const copying = ref(false);

    const lastUserMessage = ref("");

    const lastAssistantMessage = ref("");

    const lastStopped = ref(false);

    const assistantBasePrefix = ref("");

    const selectedProvider = ref(localStorage.getItem("selectedProvider") || "gemini");

    const selectedModel = ref(localStorage.getItem("selectedModel") || "models/gemini-3-flash-preview");

    const capabilities = ref(null);

    const authPhone = ref(localStorage.getItem("authPhone") || "");

    const authToken = ref(localStorage.getItem("authToken") || "");

    const isAuthenticated = computed(() => Boolean(authToken.value));

    const historyItems = ref([]);

    const historyLoading = ref(false);

    const selectedHistoryId = ref("");

    // Knowledge Base State
    const showKBModal = ref(false);
    const kbLoading = ref(false);
    const kbUploading = ref(false);
    const kbDocuments = ref([]);
    const tenants = ref([]);
    const kbStats = ref(null);
    const kbTab = ref('docs'); // 'docs' or 'stats'
    const currentTenantId = ref(null);
    const uploadMode = ref('text'); // 'text' or 'file'
    const fileDragOver = ref(false);
    const fileInput = ref(null);
    const kbForm = reactive({
      name: "",
      content: "",
      visibility: "tenant",
      selectedFile: null
    });



    // Image upload state

    const uploadedImages = ref([]);

    const isDragging = ref(false);



    const defaultProviderModels = {

      gemini: ["models/gemini-3-flash-preview", "models/gemini-3-pro-preview"],

      google: ["models/gemini-3-flash-preview", "models/gemini-3-pro-preview"], // alias for older storage

      lmstudio: ["meta-llama-3.1-8b-instruct:2"],

      deepseek: ["deepseek-chat", "deepseek-reasoner"],

      openai: ["gpt-4o-mini"]

    };



    const providerLabels = {

      gemini: "Google (Gemini)",

      google: "Google (Gemini)",

      lmstudio: "LM Studio (本地)",

      deepseek: "DeepSeek",

      openai: "OpenAI"

    };



    const providerOptions = ref([

      { value: "gemini", label: providerLabels.gemini },

      { value: "lmstudio", label: providerLabels.lmstudio },

      { value: "deepseek", label: providerLabels.deepseek },

      { value: "openai", label: providerLabels.openai },

    ]);



    const providerModels = ref({ ...defaultProviderModels });



    const currentModels = computed(() => providerModels.value[selectedProvider.value] || []);



    const onProviderChange = () => {

      // Set default model for the selected provider

      const models = providerModels.value[selectedProvider.value] || [];

      selectedModel.value = models[0] || "";

      localStorage.setItem("selectedProvider", selectedProvider.value);

      localStorage.setItem("selectedModel", selectedModel.value);

    };



    const supportsImages = () => {

      const providerKey = (selectedProvider.value || "").toLowerCase();

      const modelName = selectedModel.value;

      const caps = capabilities.value;



      const modelCaps = caps?.models?.[providerKey]?.[modelName];

      if (modelCaps && typeof modelCaps.supports_images !== "undefined") {

        return Boolean(modelCaps.supports_images);

      }



      const providerCaps = caps?.providers?.[providerKey];

      if (providerCaps && typeof providerCaps.supports_images !== "undefined") {

        return Boolean(providerCaps.supports_images);

      }



      return providerKey === "google";

    };



    const inputPlaceholder = computed(() => {

      return supportsImages()

        ? "描述你的症状或问题... (支持拖拽上传图片)"

        : "描述你的症状或问题...";

    });



    const applyCapabilities = (caps) => {

      if (!caps) return;



      const providerKeys = Object.keys(caps.providers || {});

      if (providerKeys.length) {

        const mappedProviders = providerKeys

          .filter((key) => providerLabels[key])

          .map((key) => ({ value: key, label: providerLabels[key] }));



        if (mappedProviders.length > 0) {

          providerOptions.value = mappedProviders;

        }

      }



      const updatedModels = {};

      providerKeys.forEach((key) => {

        const modelsFromCaps = Object.keys(caps.models?.[key] || {});

        if (modelsFromCaps.length) {

          updatedModels[key] = modelsFromCaps;

        } else if (defaultProviderModels[key]) {

          updatedModels[key] = defaultProviderModels[key];

        }

      });



      if (Object.keys(updatedModels).length > 0) {

        providerModels.value = updatedModels;

      }



      if (!currentModels.value.includes(selectedModel.value)) {

        selectedModel.value = currentModels.value[0] || "";

      }

      if (!providerOptions.value.find(p => p.value === selectedProvider.value)) {

        selectedProvider.value = providerOptions.value[0]?.value || "gemini";

        selectedModel.value = currentModels.value[0] || "";

      }



      localStorage.setItem("selectedProvider", selectedProvider.value);

      localStorage.setItem("selectedModel", selectedModel.value);

    };



    const fetchCapabilities = async () => {

      try {

        const resp = await fetch(`${apiBase.value}/api/v1/capabilities`);

        if (!resp.ok) return;

        capabilities.value = await resp.json();

        applyCapabilities(capabilities.value);

      } catch {

        // Ignore capability fetch errors and fall back to defaults.

      }

    };



    const fetchHistory = async () => {

      if (!authToken.value) return;

      historyLoading.value = true;

      try {

        const resp = await fetch(`${apiBase.value}/api/v1/chat/history?limit=200`, {

          headers: { Authorization: `Bearer ${authToken.value}` },

        });

        if (!resp.ok) return;

        const data = await resp.json();

        historyItems.value = Array.isArray(data?.items) ? data.items : [];

      } catch {

        // ignore history errors

      } finally {

        historyLoading.value = false;

      }

    };



    onMounted(() => {

      fetchCapabilities();

    });



    watch(apiBase, () => {

      localStorage.setItem("apiBase", apiBase.value);

      fetchCapabilities();

      fetchHistory();

    });



    const redirectToLogin = () => {

      window.location.href = "login.html";

    };



    const logout = () => {

      localStorage.removeItem("authToken");

      localStorage.removeItem("authPhone");

      authToken.value = "";

      authPhone.value = "";

      redirectToLogin();

    };



    const renderIcons = () => {

      lucide.createIcons({ attrs: { "stroke-width": "2.2" } });

    };



    const applyTheme = () => {

      const isDark = theme.value === "dark";

      document.documentElement.classList.toggle("dark", isDark);

      localStorage.setItem("theme", theme.value);

    };



    const toggleTheme = () => {

      theme.value = theme.value === "dark" ? "light" : "dark";

      applyTheme();

    };



    // Image upload functions

    const processFiles = async (files) => {

      for (const file of files) {

        if (!file.type.startsWith('image/')) continue;

        if (uploadedImages.value.length >= 5) {

          error.value = "最多上传5张图片";

          break;

        }



        const reader = new FileReader();

        reader.onload = (e) => {

          const base64 = e.target.result.split(',')[1]; // Remove data:image/...;base64, prefix

          uploadedImages.value.push({

            data: base64,

            mime_type: file.type,

            preview: e.target.result

          });

          nextTick(() => renderIcons());

        };

        reader.readAsDataURL(file);

      }

    };



    const onFileSelect = (e) => {

      if (!supportsImages()) {

        error.value = "Images are not supported for this provider/model.";

        return;

      }

      processFiles(e.target.files);

      e.target.value = ''; // Reset input

    };



    const onDragOver = () => {

      if (supportsImages()) {

        isDragging.value = true;

      }

    };



    const onDragLeave = () => {

      isDragging.value = false;

    };



    const onDrop = (e) => {

      isDragging.value = false;

      if (!supportsImages()) {

        error.value = "Images are not supported for this provider/model.";

        return;

      }

      processFiles(e.dataTransfer.files);

    };



    const removeImage = (idx) => {

      uploadedImages.value.splice(idx, 1);

    };



    // Auto resize textarea

    const adjustTextareaHeight = (el) => {

      el.style.height = 'auto';

      el.style.height = el.scrollHeight + 'px';

    };



    const scrollToBottom = () => {

      nextTick(() => {

        if (messageList.value) {

          messageList.value.scrollTop = messageList.value.scrollHeight;

        }

      });

    };



    const stamp = () => new Date().toLocaleTimeString("zh-CN", { hour12: false, hour: '2-digit', minute: '2-digit' });



    const historySessions = computed(() => {

      const items = historyItems.value || [];

      const bySession = new Map();

      for (const item of items) {

        const sid = item.session_id || "unknown";

        const prev = bySession.get(sid);

        if (!prev || item.created_at > prev.created_at) {

          bySession.set(sid, item);

        }

      }

      return Array.from(bySession.values())

        .sort((a, b) => (a.created_at < b.created_at ? 1 : -1))

        .map((item) => ({

          session_id: item.session_id,

          title: (item.user_message || "对话").slice(0, 20),

          created_at: item.created_at,

        }));

    });



    const applyHistorySession = (session) => {

      if (!session?.session_id) return;

      selectedHistoryId.value = session.session_id;

      sessionId.value = session.session_id;

      const items = historyItems.value

        .filter((item) => item.session_id === session.session_id)

        .sort((a, b) => (a.created_at > b.created_at ? 1 : -1));

      const nextMessages = [];

      for (const item of items) {

        if (item.user_message) {

          nextMessages.push({

            role: "user",

            content: item.user_message,

            time: new Date(item.created_at).toLocaleTimeString("zh-CN", { hour12: false, hour: '2-digit', minute: '2-digit' }),

          });

        }

        if (item.assistant_message) {

          nextMessages.push({

            role: "assistant",

            content: item.assistant_message,

            time: new Date(item.created_at).toLocaleTimeString("zh-CN", { hour12: false, hour: '2-digit', minute: '2-digit' }),

          });

        }

      }

      messages.value = nextMessages;

      const lastUser = [...nextMessages].reverse().find((m) => m.role === "user");

      const lastAssistant = [...nextMessages].reverse().find((m) => m.role === "assistant");

      lastUserMessage.value = lastUser?.content || "";

      lastAssistantMessage.value = lastAssistant?.content || "";

      lastStopped.value = false;

      nextTick(() => renderIcons());

      scrollToBottom();

    };



    // Stream reader: accumulate text chunks

    const consumeStream = async (response, targetMsg, abortSignal) => {

      const reader = response.body?.getReader();

      if (!reader) throw new Error("浏览器不支持流式读取");



      const decoder = new TextDecoder();

      let buffer = "";



      const handleChunk = (chunk) => {

        buffer += chunk;

        const blocks = buffer.split("\n\n");

        buffer = blocks.pop() || "";



        for (const block of blocks) {

          const lines = block.split("\n").filter(Boolean);

          const eventLine = lines.find((l) => l.startsWith("event:"));

          const dataLine = lines.find((l) => l.startsWith("data:"));

          if (!eventLine || !dataLine) continue;



          const event = eventLine.replace("event:", "").trim();

          let data;

          try {

            data = JSON.parse(dataLine.replace("data:", "").trim());

          } catch {

            data = {};

          }



          if (event === "delta" && data.content) {

            targetMsg.content += data.content;

            lastAssistantMessage.value = assistantBasePrefix.value + targetMsg.content;

            scrollToBottom();

          }

          if (event === "meta") {

            targetMsg.meta = data;

          }

          if (event === "done") {

            targetMsg.done = true;

          }

        }

      };



      while (true) {

        if (abortSignal?.aborted) {

          throw new DOMException("Aborted", "AbortError");

        }

        const { done, value } = await reader.read();

        if (done) break;

        const text = decoder.decode(value, { stream: true });

        handleChunk(text);

      }

      // flush remaining buffered bytes and parse trailing block

      const tail = decoder.decode();

      if (tail) handleChunk(tail);

    };



    const send = async ({

      requestContent = null,

      displayContent = null,

      imagesOverride = null,

      isContinuation = false,

      assistantBase = "",

      optionsOverride = null,

    } = {}) => {

      const rawContent = requestContent ?? draft.value;

      const content = rawContent.trim();

      const imagesSource = imagesOverride ?? uploadedImages.value;

      const hasImages = imagesSource.length > 0;



      if ((!content && !hasImages) || loading.value) return;

      error.value = "";

      if (hasImages && !supportsImages()) {

        error.value = "Images are not supported for this provider/model.";

        uploadedImages.value = [];

        return;

      }

      if (!authToken.value) {

        error.value = "Please login to chat.";

        redirectToLogin();

        return;

      }



      // Reset textarea height

      const textarea = document.querySelector('textarea');

      if (textarea) textarea.style.height = 'auto';



      // Build user message with image indicator

      const displayText = (displayContent ?? content).trim();

      const userContent = hasImages

        ? displayText + ` [📷 ${imagesSource.length}张图片]`

        : displayText;

      messages.value.push({ role: "user", content: userContent, time: stamp() });

      const assistantMsg = reactive({ role: "assistant", content: "", time: stamp() });

      messages.value.push(assistantMsg);

      nextTick(() => renderIcons());

      if (!isContinuation) {

        lastUserMessage.value = content;

      }

      lastAssistantMessage.value = assistantBase;

      lastStopped.value = false;

      assistantBasePrefix.value = assistantBase;



      // Prepare images for request

      const imagesToSend = imagesSource.map(img => ({

        data: img.data,

        mime_type: img.mime_type

      }));



      draft.value = "";

      if (!imagesOverride) {

        uploadedImages.value = []; // Clear images after sending

      }

      scrollToBottom();



      loading.value = true;

      abortController.value = new AbortController();

      // Save provider and model selection

      localStorage.setItem("selectedProvider", selectedProvider.value);

      localStorage.setItem("selectedModel", selectedModel.value);



      const requestBody = {

        message: content || "请分析这张图片",

        session_id: sessionId.value,

        user_phone: authPhone.value || undefined,

        images: imagesToSend.length > 0 ? imagesToSend : undefined,

        options: {

          provider: selectedProvider.value,

          model: selectedModel.value,

          ...(optionsOverride || {})

        }

      };

      const authHeaders = {

        Authorization: `Bearer ${authToken.value}`,

      };

      try {

        // Prefer streaming endpoint

        const streamResp = await fetch(`${apiBase.value}/api/v1/chat/stream`, {

          method: "POST",

          headers: { "Content-Type": "application/json", ...authHeaders },

          body: JSON.stringify(requestBody),

          signal: abortController.value.signal,

        });

        if (!streamResp.ok) {

          throw new Error(`流式服务连接失败：${streamResp.status}`);

        }

        if (!streamResp.body) {

          throw new Error("流式响应为空");

        }

        await consumeStream(streamResp, assistantMsg, abortController.value?.signal);

        lastStopped.value = false;

      } catch (streamErr) {

        if (streamErr.name === "AbortError") {

          assistantMsg.content = assistantMsg.content || "已停止生成";

          lastStopped.value = true;

          return;

        }

        // Fallback to non-streaming endpoint

        try {

          const resp = await fetch(`${apiBase.value}/api/v1/chat`, {

            method: "POST",

            headers: { "Content-Type": "application/json", ...authHeaders },

            body: JSON.stringify(requestBody),

            signal: abortController.value.signal,

          });

          if (!resp.ok) {

            throw new Error(`服务连接失败：${resp.status}`);

          }

          const data = await resp.json();

          sessionId.value = data.session_id || sessionId.value;

          assistantMsg.content = data.reply || "（无回复）";

          lastAssistantMessage.value = assistantBasePrefix.value + assistantMsg.content;

          lastStopped.value = false;

        } catch (err) {

          if (err.name === "AbortError") {

            assistantMsg.content = assistantMsg.content || "已停止生成";

            lastStopped.value = true;

          } else {

            if (!assistantMsg.content) {

              assistantMsg.content = "抱歉，我暂时无法连接到大脑（后端服务）。请检查网络或服务状态。";

            }

            error.value = err?.message || streamErr?.message || "请求失败";

          }

        }

      } finally {

        loading.value = false;

        abortController.value = null;

        fetchHistory();

        scrollToBottom();

      }

    };



    const stopGeneration = () => {

      if (abortController.value) {

        abortController.value.abort();

      }

      loading.value = false;

      lastStopped.value = true;

    };



    const continueGeneration = () => {

      if (loading.value) return;

      if (!lastUserMessage.value || !lastAssistantMessage.value) return;



      const tailLimit = 600;

      const tail = lastAssistantMessage.value.slice(-tailLimit);

      const continuationPrompt = [

        `用户问题：${lastUserMessage.value}`,

        "",

        "已输出内容末尾：",

        tail,

        "",

        "请从上述末尾继续，保持原语言和格式，不要重复已输出内容，不要寒暄。",

      ].join("\n");



      send({

        requestContent: continuationPrompt,

        displayContent: "继续生成",

        imagesOverride: [],

        isContinuation: true,

        assistantBase: "",

        optionsOverride: {

          include_history: true,

          continue_from_last: false,

        },

      });

    };



    const copyText = async (msg) => {

      if (!msg?.content || copying.value) return;

      copying.value = true;

      try {

        if (navigator?.clipboard?.writeText) {

          await navigator.clipboard.writeText(msg.content);

        } else {

          const ta = document.createElement("textarea");

          ta.value = msg.content;

          ta.style.position = "fixed";

          ta.style.opacity = "0";

          document.body.appendChild(ta);

          ta.select();

          document.execCommand("copy");

          document.body.removeChild(ta);

        }

        msg.copied = true;

        setTimeout(() => (msg.copied = false), 1200);

      } catch (err) {

        console.error("复制失败", err);

      } finally {

        copying.value = false;

      }

    };



    const handleKeydown = (e) => {

      if (e.key === "Enter" && !e.shiftKey) {

        e.preventDefault();

        send();

      }

      // Auto resize on input

      nextTick(() => {

        adjustTextareaHeight(e.target);

      });

    };



    const resetSession = () => {

      sessionId.value = `web-${Date.now()}`;

      messages.value = [];

      error.value = "";

      showSidebar.value = false;

      selectedHistoryId.value = "";

    };



    const prefillAndSend = (text) => {

      draft.value = text;

      send();

    };



    // ========== Knowledge Base Management ==========

    /**
     * Open knowledge base modal and fetch initial data
     */
    const openKnowledgeBase = async () => {
      if (!authToken.value) {
        error.value = "请先登录";
        return;
      }

      showKBModal.value = true;

      // Fetch tenants
      await fetchTenants();

      // Check if user has any tenants
      if (tenants.value.length === 0) {
        error.value = "您尚未关联任何租户，请联系管理员分配租户权限。管理员可在数据库中执行：INSERT INTO rag_user_tenants (phone, tenant_id, role, created_at) VALUES ('您的手机号', 租户ID, 'member', NOW());";
        return;
      }

      // Fetch documents for current tenant
      if (currentTenantId.value) {
        await fetchDocuments();
      }

      nextTick(() => renderIcons());
    };

    /**
     * Fetch user's tenants
     */
    const fetchTenants = async () => {
      try {
        const resp = await fetch(`${apiBase.value}/api/v1/rag/tenants/me`, {
          headers: { Authorization: `Bearer ${authToken.value}` },
        });

        if (!resp.ok) {
          console.error("Failed to fetch tenants");
          return;
        }

        const data = await resp.json();
        tenants.value = Array.isArray(data) ? data : [];

        // Set first tenant as default
        if (tenants.value.length > 0 && !currentTenantId.value) {
          currentTenantId.value = tenants.value[0].tenant_id;
        }
      } catch (err) {
        console.error("Error fetching tenants:", err);
      }
    };

    /**
     * Fetch documents for current tenant
     */
    const fetchDocuments = async () => {
      if (!currentTenantId.value) return;

      kbLoading.value = true;
      try {
        const url = `${apiBase.value}/api/v1/rag/documents?tenant_id=${currentTenantId.value}&limit=50`;
        const resp = await fetch(url, {
          headers: { Authorization: `Bearer ${authToken.value}` },
        });

        if (!resp.ok) {
          throw new Error(`Failed to fetch documents: ${resp.statusText}`);
        }

        const data = await resp.json();
        kbDocuments.value = Array.isArray(data.items) ? data.items : [];

        nextTick(() => renderIcons());
      } catch (err) {
        console.error("Error fetching documents:", err);
        error.value = `获取文档失败: ${err.message}`;
      } finally {
        kbLoading.value = false;
      }
    };

    /**
     * Fetch statistics for current tenant
     */
    const fetchStats = async () => {
      if (!currentTenantId.value) return;

      try {
        const url = `${apiBase.value}/api/v1/rag/tenants/${currentTenantId.value}/stats`;
        const resp = await fetch(url, {
          headers: { Authorization: `Bearer ${authToken.value}` },
        });

        if (!resp.ok) {
          throw new Error("Failed to fetch stats");
        }

        kbStats.value = await resp.json();
        nextTick(() => renderIcons());
      } catch (err) {
        console.error("Error fetching stats:", err);
      }
    };

    /**
     * Upload a new document
     */
    const uploadDocument = async () => {
      if (!currentTenantId.value) {
        error.value = "请先选择租户";
        return;
      }

      // Validate based on upload mode
      if (uploadMode.value === 'text') {
        if (!kbForm.content.trim()) {
          error.value = "请填写文档内容";
          return;
        }
      } else if (uploadMode.value === 'file') {
        if (!kbForm.selectedFile) {
          error.value = "请选择要上传的文件";
          return;
        }
      }

      kbUploading.value = true;
      error.value = "";

      try {
        if (uploadMode.value === 'file') {
          // File upload mode
          const formData = new FormData();
          formData.append('file', kbForm.selectedFile);
          if (kbForm.name.trim()) {
            formData.append('name', kbForm.name.trim());
          }
          formData.append('visibility', kbForm.visibility || 'tenant');
          formData.append('tenant_id', currentTenantId.value);

          const url = `${apiBase.value}/api/v1/rag/documents/upload-file?tenant_id=${currentTenantId.value}`;
          const resp = await fetch(url, {
            method: "POST",
            headers: {
              Authorization: `Bearer ${authToken.value}`,
            },
            body: formData,
          });

          if (!resp.ok) {
            const errorData = await resp.json().catch(() => ({ detail: "上传失败" }));
            throw new Error(errorData.detail || "上传失败");
          }
        } else {
          // Text upload mode
          const url = `${apiBase.value}/api/v1/rag/documents?tenant_id=${currentTenantId.value}`;
          const resp = await fetch(url, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${authToken.value}`,
            },
            body: JSON.stringify({
              name: kbForm.name.trim(),
              content: kbForm.content.trim(),
              visibility: kbForm.visibility || "tenant",
            }),
          });

          if (!resp.ok) {
            const errorData = await resp.json().catch(() => ({ detail: "上传失败" }));
            throw new Error(errorData.detail || "上传失败");
          }
        }

        // Clear form
        kbForm.name = "";
        kbForm.content = "";
        kbForm.selectedFile = null;

        // Refresh document list
        await fetchDocuments();

        // Show success (you could add a toast notification here)
        console.log("Document uploaded successfully");
      } catch (err) {
        console.error("Error uploading document:", err);
        error.value = `上传失败: ${err.message}`;
      } finally {
        kbUploading.value = false;
      }
    };

    /**
     * Delete a document
     */
    const deleteDocument = async (documentId) => {
      if (!confirm("确定要删除这个文档吗？")) {
        return;
      }

      try {
        const url = `${apiBase.value}/api/v1/rag/documents/${documentId}?tenant_id=${currentTenantId.value}`;
        const resp = await fetch(url, {
          method: "DELETE",
          headers: {
            Authorization: `Bearer ${authToken.value}`,
          },
        });

        if (!resp.ok) {
          const errorData = await resp.json().catch(() => ({ detail: "删除失败" }));
          throw new Error(errorData.detail || "删除失败");
        }

        // Refresh document list
        await fetchDocuments();

        console.log("Document deleted successfully");
      } catch (err) {
        console.error("Error deleting document:", err);
        error.value = `删除失败: ${err.message}`;
      }
    };

    /**
     * File handling functions for knowledge base
     */
    const triggerFileSelect = () => {
      fileInput.value?.click();
    };

    const handleFileSelect = (event) => {
      const files = event.target.files;
      if (files && files.length > 0) {
        kbForm.selectedFile = files[0];
        // Auto-fill name from filename if empty
        if (!kbForm.name.trim()) {
          kbForm.name = files[0].name.replace(/\.[^/.]+$/, "");
        }
      }
    };

    const handleFileDrop = (event) => {
      fileDragOver.value = false;
      const files = event.dataTransfer.files;
      if (files && files.length > 0) {
        kbForm.selectedFile = files[0];
        // Auto-fill name from filename if empty
        if (!kbForm.name.trim()) {
          kbForm.name = files[0].name.replace(/\.[^/.]+$/, "");
        }
      }
    };

    const clearSelectedFile = () => {
      kbForm.selectedFile = null;
      if (fileInput.value) {
        fileInput.value.value = '';
      }
    };

    const formatFileSize = (bytes) => {
      if (bytes < 1024) return bytes + ' B';
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
      return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    };

    const canUpload = () => {
      if (uploadMode.value === 'text') {
        return kbForm.content.trim().length > 0;
      } else if (uploadMode.value === 'file') {
        return kbForm.selectedFile !== null;
      }
      return false;
    };

    /**
     * Format date string for display
     */
    const formatDate = (dateString) => {
      if (!dateString) return "未知";

      try {
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);

        if (diffMins < 1) return "刚刚";
        if (diffMins < 60) return `${diffMins}分钟前`;
        if (diffHours < 24) return `${diffHours}小时前`;
        if (diffDays < 7) return `${diffDays}天前`;

        return date.toLocaleDateString("zh-CN", {
          year: "numeric",
          month: "2-digit",
          day: "2-digit"
        });
      } catch {
        return dateString;
      }
    };

    // Watch for tenant changes
    watch(currentTenantId, async (newId) => {
      if (newId && showKBModal.value) {
        await fetchDocuments();
        if (kbTab.value === 'stats') {
          await fetchStats();
        }
      }
    });





    onMounted(() => {

      applyTheme();

      renderIcons();

      if (!authToken.value) {

        redirectToLogin();

        return;

      }

      fetchCapabilities();

      fetchHistory();

    });



    return {

      theme,

      apiBase,

      sessionId,

      draft,

      messages,

      loading,

      error,

      messageList,

      showSidebar,

      selectedProvider,

      selectedModel,

      providerOptions,

      currentModels,

      authPhone,

      authToken,

      isAuthenticated,

      uploadedImages,

      isDragging,

      historyItems,

      historyLoading,

      historySessions,

      selectedHistoryId,

      supportsImages,

      onProviderChange,

      logout,

      fetchHistory,

      applyHistorySession,

      onFileSelect,

      onDragOver,

      onDragLeave,

      onDrop,

      removeImage,

      send,

      stopGeneration,

      continueGeneration,

      lastStopped,

      handleKeydown,

      resetSession,

      prefillAndSend,

      copyText,

      toggleTheme,

      // Knowledge Base
      showKBModal,
      kbLoading,
      kbUploading,
      kbDocuments,
      tenants,
      kbStats,
      kbTab,
      fetchStats,
      kbForm,
      currentTenantId,
      openKnowledgeBase,
      uploadDocument,
      deleteDocument,
      formatDate,
      // File upload for KB
      uploadMode,
      fileDragOver,
      fileInput,
      triggerFileSelect,
      handleFileSelect,
      handleFileDrop,
      clearSelectedFile,
      formatFileSize,
      canUpload,

    };

  },

}).mount("#app");

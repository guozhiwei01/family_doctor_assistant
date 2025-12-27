const { createApp, onMounted, ref, watch } = Vue;

    createApp({
      setup() {
        const theme = ref(localStorage.getItem("theme") || "light");

        // Auto-detect API base: use localhost for local dev, otherwise use current origin
        const isLocalDev = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
        const defaultApiBase = isLocalDev ? "http://127.0.0.1:8000" : window.location.origin;
        const storedApiBase = localStorage.getItem("apiBase");
        // In production, ignore stored localhost addresses
        const isStoredLocalhost = storedApiBase && (storedApiBase.includes('127.0.0.1') || storedApiBase.includes('localhost'));
        const apiBase = ref((!isLocalDev && isStoredLocalhost) ? defaultApiBase : (storedApiBase || defaultApiBase));

        const phone = ref(localStorage.getItem("authPhone") || "");
        const password = ref("");
        const error = ref("");
        const loading = ref(false);

        const applyTheme = () => {
          const isDark = theme.value === "dark";
          document.documentElement.classList.toggle("dark", isDark);
          localStorage.setItem("theme", theme.value);
        };

        const toggleTheme = () => {
          theme.value = theme.value === "dark" ? "light" : "dark";
          applyTheme();
        };

        const renderIcons = () => {
          lucide.createIcons({ attrs: { "stroke-width": "2.2" } });
        };

        const redirectToChat = () => {
          window.location.href = "index.html";
        };

        const saveAuth = (phoneValue, token) => {
          localStorage.setItem("authPhone", phoneValue);
          localStorage.setItem("authToken", token);
        };

        const login = async () => {
          error.value = "";
          if (!phone.value || !password.value) {
            error.value = "Phone and password are required.";
            return;
          }
          loading.value = true;
          try {
            const resp = await fetch(`${apiBase.value}/api/v1/auth/login`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ phone: phone.value, password: password.value }),
            });
            if (!resp.ok) {
              const data = await resp.json().catch(() => ({}));
              throw new Error(data?.detail || "Login failed.");
            }
            const data = await resp.json();
            saveAuth(data.phone, data.access_token);
            password.value = "";
            redirectToChat();
          } catch (err) {
            error.value = err?.message || "Login failed.";
          } finally {
            loading.value = false;
          }
        };

        const register = async () => {
          error.value = "";
          if (!phone.value || !password.value) {
            error.value = "Phone and password are required.";
            return;
          }
          loading.value = true;
          try {
            const resp = await fetch(`${apiBase.value}/api/v1/auth/register`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ phone: phone.value, password: password.value }),
            });
            if (!resp.ok) {
              const data = await resp.json().catch(() => ({}));
              throw new Error(data?.detail || "Registration failed.");
            }
            await login();
          } catch (err) {
            error.value = err?.message || "Registration failed.";
          } finally {
            loading.value = false;
          }
        };

        watch(apiBase, () => {
          localStorage.setItem("apiBase", apiBase.value);
        });

        onMounted(() => {
          applyTheme();
          renderIcons();
          const token = localStorage.getItem("authToken");
          if (token) {
            redirectToChat();
          }
        });

        return {
          theme,
          apiBase,
          phone,
          password,
          error,
          loading,
          toggleTheme,
          login,
          register,
        };
      },
    }).mount("#app");

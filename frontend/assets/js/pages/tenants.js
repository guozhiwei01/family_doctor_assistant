const { createApp, ref, onMounted, nextTick } = Vue;

createApp({
    setup() {
        // State
        const tenants = ref([]);
        const loading = ref(false);
        const saving = ref(false);
        const error = ref('');
        const success = ref('');
        const showModal = ref(false);
        const editingTenant = ref(null);
        const formData = ref({
            name: '',
        });

        // Auth
        const authPhone = ref(localStorage.getItem('authPhone') || '');
        const authToken = ref(localStorage.getItem('authToken') || '');

        // Auto-detect API base: use localhost for local dev, otherwise use current origin
        const isLocalDev = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
        const defaultApiBase = isLocalDev ? 'http://127.0.0.1:8000' : window.location.origin;
        const storedApiBase = localStorage.getItem('apiBase');
        // In production, ignore stored localhost addresses
        const isStoredLocalhost = storedApiBase && (storedApiBase.includes('127.0.0.1') || storedApiBase.includes('localhost'));
        const apiBase = ref((!isLocalDev && isStoredLocalhost) ? defaultApiBase : (storedApiBase || defaultApiBase));

        // Icon rendering
        const renderIcons = () => {
            nextTick(() => {
                lucide.createIcons({ attrs: { 'stroke-width': '2.2' } });
            });
        };

        // Helper: Format date
        const formatDate = (dateStr) => {
            if (!dateStr) return '';
            const date = new Date(dateStr);
            return date.toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
            });
        };

        // Fetch all tenants
        const fetchTenants = async () => {
            loading.value = true;
            error.value = '';

            try {
                const response = await fetch(`${apiBase.value}/api/v1/rag/admin/tenants?limit=100`, {
                    headers: {
                        'Authorization': `Bearer ${authToken.value}`,
                    },
                });

                if (!response.ok) {
                    if (response.status === 401) {
                        logout();
                        return;
                    }
                    throw new Error(`Failed to fetch tenants: ${response.statusText}`);
                }

                const data = await response.json();
                tenants.value = data.items || [];
                renderIcons();
            } catch (err) {
                console.error('Error fetching tenants:', err);
                error.value = `获取租户列表失败: ${err.message}`;
            } finally {
                loading.value = false;
            }
        };

        // Open create modal
        const openCreateModal = () => {
            editingTenant.value = null;
            formData.value = { name: '' };
            showModal.value = true;
            renderIcons();
        };

        // Open edit modal
        const openEditModal = (tenant) => {
            editingTenant.value = tenant;
            formData.value = {
                name: tenant.name,
            };
            showModal.value = true;
            renderIcons();
        };

        // Close modal
        const closeModal = () => {
            showModal.value = false;
            editingTenant.value = null;
            formData.value = { name: '' };
        };

        // Save tenant (create or update)
        const saveTenant = async () => {
            if (!formData.value.name.trim()) {
                error.value = '请输入租户名称';
                return;
            }

            saving.value = true;
            error.value = '';
            success.value = '';

            try {
                let response;

                if (editingTenant.value) {
                    // Update
                    response = await fetch(`${apiBase.value}/api/v1/rag/admin/tenants/${editingTenant.value.id}`, {
                        method: 'PUT',
                        headers: {
                            'Content-Type': 'application/json',
                            'Authorization': `Bearer ${authToken.value}`,
                        },
                        body: JSON.stringify({
                            name: formData.value.name.trim(),
                        }),
                    });
                } else {
                    // Create
                    response = await fetch(`${apiBase.value}/api/v1/rag/admin/tenants`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'Authorization': `Bearer ${authToken.value}`,
                        },
                        body: JSON.stringify({
                            name: formData.value.name.trim(),
                        }),
                    });
                }

                if (!response.ok) {
                    const errorData = await response.json().catch(() => ({}));
                    throw new Error(errorData.detail || '保存失败');
                }

                success.value = editingTenant.value ? '租户更新成功' : '租户创建成功';
                closeModal();
                await fetchTenants();

                // Auto-hide success message after 3 seconds
                setTimeout(() => {
                    success.value = '';
                }, 3000);
            } catch (err) {
                console.error('Error saving tenant:', err);
                error.value = `保存失败: ${err.message}`;
            } finally {
                saving.value = false;
            }
        };

        // Confirm and delete tenant
        const confirmDelete = async (tenant) => {
            if (!confirm(`确定要删除租户 "${tenant.name}" 吗？\n\n注意：如果该租户有关联的用户或文档，删除将会失败。`)) {
                return;
            }

            error.value = '';
            success.value = '';

            try {
                const response = await fetch(`${apiBase.value}/api/v1/rag/admin/tenants/${tenant.id}`, {
                    method: 'DELETE',
                    headers: {
                        'Authorization': `Bearer ${authToken.value}`,
                    },
                });

                if (!response.ok) {
                    const errorData = await response.json().catch(() => ({}));
                    throw new Error(errorData.detail || '删除失败');
                }

                success.value = '租户删除成功';
                await fetchTenants();

                // Auto-hide success message
                setTimeout(() => {
                    success.value = '';
                }, 3000);
            } catch (err) {
                console.error('Error deleting tenant:', err);
                error.value = `删除失败: ${err.message}`;
            }
        };

        // Logout
        const logout = () => {
            localStorage.removeItem('authToken');
            localStorage.removeItem('authPhone');
            window.location.href = 'login.html';
        };

        // Lifecycle
        onMounted(() => {
            if (!authToken.value) {
                logout();
                return;
            }

            renderIcons();
            fetchTenants();
        });

        return {
            tenants,
            loading,
            saving,
            error,
            success,
            showModal,
            editingTenant,
            formData,
            authPhone,
            formatDate,
            fetchTenants,
            openCreateModal,
            openEditModal,
            closeModal,
            saveTenant,
            confirmDelete,
            logout,
        };
    },
}).mount('#app');

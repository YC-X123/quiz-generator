const API_BASE = "";

const api = {
    async request(method, path, data = null, formData = false) {
        const url = `${API_BASE}${path}`;
        const opts = { method };
        if (data) {
            if (formData) {
                opts.body = data;
            } else {
                opts.headers = { "Content-Type": "application/json" };
                opts.body = JSON.stringify(data);
            }
        }
        const res = await fetch(url, opts);
        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: res.statusText }));
            throw new Error(err.detail || `请求失败 (${res.status})`);
        }
        return res.json();
    },

    getPromptOptions() { return api.request("GET", "/api/prompt-options"); },
    generateQuestions(data) { return api.request("POST", "/api/questions/generate", data); },
    listQuestions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        return api.request("GET", `/api/questions?${qs}`);
    },
    getQuestion(id) { return api.request("GET", `/api/questions/${id}`); },
    createQuestion(data) { return api.request("POST", "/api/questions", data); },
    batchCreate(questions) { return api.request("POST", "/api/questions/batch", questions); },
    updateQuestion(id, data) { return api.request("PUT", `/api/questions/${id}`, data); },
    deleteQuestion(id) { return api.request("DELETE", `/api/questions/${id}`); },

    async uploadImage(file) {
        const fd = new FormData();
        fd.append("file", file);
        return api.request("POST", "/api/upload/image", fd, true);
    },

    compose(data) {
        const fd = new FormData();
        for (const [k, v] of Object.entries(data)) {
            fd.append(k, String(v));
        }
        return api.request("POST", "/api/compose", fd, true);
    },

    composeVideo(data) {
        return api.request("POST", "/api/compose/batch", data);
    },

    generateAudio(questionId, voice = "zh-CN-XiaoxiaoNeural") {
        const fd = new FormData();
        fd.append("question_id", String(questionId));
        fd.append("voice", voice);
        return api.request("POST", "/api/audio/generate", fd, true);
    },

    exportQuestions(data) {
        const fd = new FormData();
        for (const [k, v] of Object.entries(data)) {
            if (Array.isArray(v)) fd.append(k, v.join(","));
            else fd.append(k, String(v));
        }
        return api.request("POST", "/api/export", fd, true);
    },

    getExportFormats() { return api.request("GET", "/api/export/formats"); },
};
 // Auth token management
 let authToken = localStorage.getItem("auth_token") || "";
 
 function setAuthToken(token) {
     authToken = token;
     if (token) localStorage.setItem("auth_token", token);
     else localStorage.removeItem("auth_token");
 }
 
 function getAuthToken() {
     return authToken || localStorage.getItem("auth_token") || "";
 }
 
 // Extend api to include auth token
 const originalRequest = api.request;
 api.request = async function(method, path, data = null, formData = false) {
     const url = `${API_BASE}${path}`;
     const opts = { method };
     const token = getAuthToken();
     if (token) {
         opts.headers = { "Authorization": `Bearer ${token}` };
     }
     if (data) {
         if (formData) {
             opts.body = data;
         } else {
             opts.headers = opts.headers || {};
             opts.headers["Content-Type"] = "application/json";
             opts.body = JSON.stringify(data);
         }
     }
     const res = await fetch(url, opts);
     if (!res.ok) {
         const err = await res.json().catch(() => ({ detail: res.statusText }));
         throw new Error(err.detail || `\u8bf7\u6c42\u5931\u8d25 (${res.status})`);
     }
     return res.json();
 };
 
 // Auth API
 api.auth = {
     setToken: setAuthToken,
     getToken: getAuthToken,
     isLoggedIn() { return !!getAuthToken(); },
     
     login(username, password) {
         return api.request("POST", "/api/auth/login", { username, password });
     },
     register(data) {
         return api.request("POST", "/api/auth/register", data);
     },
     me() {
         return api.request("GET", "/api/auth/me");
     },
     refresh() {
         return api.request("POST", "/api/auth/refresh");
     },
     listUsers(search) {
         let path = "/api/auth/users";
         if (search) path += `?search=${encodeURIComponent(search)}`;
         return api.request("GET", path);
     },
     updateUserRole(userId, newRole) {
         return api.request("PUT", `/api/auth/users/${userId}/role?new_role=${encodeURIComponent(newRole)}`);
     },
     deleteUser(userId) {
         return api.request("DELETE", `/api/auth/users/${userId}`);
     },
     listCities() {
         return api.request("GET", "/api/auth/cities");
     },
     createCity(name) {
         return api.request("POST", "/api/auth/cities", { name });
     },
     updateCity(cityId, name) {
         return api.request("PUT", `/api/auth/cities/${cityId}`, { name });
     },
     deleteCity(cityId) {
         return api.request("DELETE", `/api/auth/cities/${cityId}`);
     },
     listStores(cityId) {
         let path = "/api/auth/stores";
         if (cityId) path += `?city_id=${cityId}`;
         return api.request("GET", path);
     },
     createStore(name, cityId) {
         return api.request("POST", "/api/auth/stores", { name, city_id: cityId || 0 });
     },
     updateStore(storeId, name, cityId) {
         return api.request("PUT", `/api/auth/stores/${storeId}`, { name, city_id: cityId || 0 });
     },
     deleteStore(storeId) {
         return api.request("DELETE", `/api/auth/stores/${storeId}`);
     },
     listRegCodes() {
         return api.request("GET", "/api/auth/reg-codes");
     },
     createRegCodes(level, count) {
         return api.request("POST", "/api/auth/reg-codes", { level, count });
     },
     deleteRegCode(codeId) {
         return api.request("DELETE", `/api/auth/reg-codes/${codeId}`);
     },
     getCitiesAndStores() {
         return api.request("GET", "/api/auth/public/cities-and-stores");
     },
 };

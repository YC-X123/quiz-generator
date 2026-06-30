 // ====== Auth System ======
 let currentUser = null;
 let isLoggedIn = false;
 
 const authOverlay = document.getElementById("auth-overlay");
 const authLoginForm = document.getElementById("auth-login-form");
 const authRegisterForm = document.getElementById("auth-register-form");
 const authLoginError = document.getElementById("auth-login-error");
 const authRegisterError = document.getElementById("auth-register-error");
 const sidebarUserInfo = document.getElementById("sidebar-user-info");
 const sidebarUsername = document.getElementById("sidebar-username");
 const sidebarRoleBadge = document.getElementById("sidebar-role-badge");
 const btnAdminPanel = document.getElementById("btn-admin-panel");
 const adminNavItem = document.querySelector('.nav-item[data-view="admin"]');
 
 // Event Listeners
 document.getElementById("btn-auth-login").addEventListener("click", handleLogin);
 document.getElementById("btn-auth-register").addEventListener("click", handleRegister);
 document.getElementById("auth-to-register").addEventListener("click", function(e) {
     e.preventDefault();
     authLoginForm.style.display = "none";
     authRegisterForm.style.display = "block";
     document.getElementById("auth-subtitle").textContent = "\u6ce8\u518c\u65b0\u8d26\u53f7";
     loadRegCitiesAndStores();
 });
 document.getElementById("auth-to-login").addEventListener("click", function(e) {
     e.preventDefault();
     authRegisterForm.style.display = "none";
     authLoginForm.style.display = "block";
     document.getElementById("auth-subtitle").textContent = "\u767b\u5f55\u4ee5\u7ee7\u7eed\u4f7f\u7528";
 });
 document.getElementById("auth-username").addEventListener("keydown", function(e) {
     if (e.key === "Enter") handleLogin();
 });
 document.getElementById("auth-password").addEventListener("keydown", function(e) {
     if (e.key === "Enter") handleLogin();
 });
 document.getElementById("btn-logout").addEventListener("click", handleLogout);
 
 btnAdminPanel.addEventListener("click", function() {
     var adminView = document.getElementById("view-admin");
     var adminNav = document.querySelector('.nav-item[data-view="admin"]');
     if (adminView && adminNav) {
         document.querySelectorAll(".nav-item").forEach(function(n) { n.classList.remove("active"); });
         document.querySelectorAll(".view").forEach(function(v) { v.classList.remove("active"); });
         adminNav.classList.add("active");
         adminView.classList.add("active");
         loadAdminUsers();
         loadAdminCities();
         loadAdminStores();
         loadAdminRegCodes();
     }
 });
 
 // Admin tab switching
 document.querySelectorAll(".admin-tab").forEach(function(tab) {
     tab.addEventListener("click", function() {
         document.querySelectorAll(".admin-tab").forEach(function(t) { t.classList.remove("active"); });
         document.querySelectorAll(".admin-tab-content").forEach(function(c) { c.classList.remove("active"); });
         tab.classList.add("active");
         var content = document.getElementById("admin-" + tab.dataset.tab);
         if (content) content.classList.add("active");
         if (tab.dataset.tab === "users") loadAdminUsers();
         if (tab.dataset.tab === "cities") loadAdminCities();
         if (tab.dataset.tab === "stores") loadAdminStores();
         if (tab.dataset.tab === "regcodes") loadAdminRegCodes();
     });
 });
 
 document.getElementById("btn-admin-user-search").addEventListener("click", function() { loadAdminUsers(); });
 document.getElementById("admin-user-search").addEventListener("keydown", function(e) {
     if (e.key === "Enter") loadAdminUsers();
 });
 document.getElementById("btn-admin-add-city").addEventListener("click", async function() {
     var input = document.getElementById("admin-city-input");
     var name = input.value.trim();
     if (!name) { showToast("\u8bf7\u8f93\u5165\u57ce\u5e02\u540d\u79f0", "warning"); return; }
     try { await api.auth.createCity(name); input.value = ""; showToast("\u57ce\u5e02\u5df2\u6dfb\u52a0", "success"); loadAdminCities(); }
     catch (e) { showToast("\u6dfb\u52a0\u5931\u8d25: " + e.message, "error"); }
 });
 document.getElementById("btn-admin-add-store").addEventListener("click", async function() {
     var input = document.getElementById("admin-store-input");
     var name = input.value.trim();
     var cityFilter = document.getElementById("admin-store-city-filter");
     var cityId = parseInt(cityFilter.value) || 0;
     if (!name) { showToast("\u8bf7\u8f93\u5165\u95e8\u5e97\u540d\u79f0", "warning"); return; }
     try { await api.auth.createStore(name, cityId); input.value = ""; showToast("\u95e8\u5e97\u5df2\u6dfb\u52a0", "success"); loadAdminStores(); }
     catch (e) { showToast("\u6dfb\u52a0\u5931\u8d25: " + e.message, "error"); }
 });
 document.getElementById("btn-admin-gen-regcodes").addEventListener("click", async function() {
     var level = parseInt(document.getElementById("admin-regcode-level").value);
     var count = parseInt(document.getElementById("admin-regcode-count").value) || 5;
     try {
         var res = await api.auth.createRegCodes(level, count);
         showToast("\u5df2\u751f\u6210 " + res.count + " \u4e2a\u6ce8\u518c\u7801", "success");
         loadAdminRegCodes();
     } catch (e) { showToast("\u751f\u6210\u5931\u8d25: " + e.message, "error"); }
 });
 document.getElementById("admin-store-city-filter").addEventListener("change", function() { loadAdminStores(); });
 
 // Sidebar user info
 function updateSidebarUser(user) {
     currentUser = user;
     isLoggedIn = true;
     sidebarUserInfo.style.display = "block";
     sidebarUsername.textContent = user.username;
     var roleLabels = { "dev_admin": "\u5f00\u53d1\u8005\u7ba1\u7406\u5458", "super_admin": "\u8d85\u7ea7\u7ba1\u7406\u5458", "admin": "\u7ba1\u7406\u5458", "user": "\u666e\u901a\u7528\u6237" };
     var roleColors = { "dev_admin": "#7c3aed", "super_admin": "#dc2626", "admin": "#2563eb", "user": "#64748b" };
     sidebarRoleBadge.textContent = roleLabels[user.role] || user.role;
     sidebarRoleBadge.style.background = roleColors[user.role] || "#64748b";
     sidebarRoleBadge.style.color = "#fff";
     var isAdmin = user.role === "admin" || user.role === "super_admin" || user.role === "dev_admin";
     if (adminNavItem) adminNavItem.style.display = isAdmin ? "" : "none";
     btnAdminPanel.style.display = isAdmin ? "" : "none";
 }
 
 // Login
 async function handleLogin() {
     var username = document.getElementById("auth-username").value.trim();
     var password = document.getElementById("auth-password").value.trim();
     if (!username || !password) {
         authLoginError.textContent = "\u8bf7\u8f93\u5165\u7528\u6237\u540d\u548c\u5bc6\u7801";
         authLoginError.style.display = "block";
         return;
     }
     var btn = document.getElementById("btn-auth-login");
     btn.disabled = true;
     btn.textContent = "\u767b\u5f55\u4e2d...";
     authLoginError.style.display = "none";
     try {
         var res = await api.auth.login(username, password);
         api.auth.setToken(res.access_token);
         authOverlay.style.display = "none";
         updateSidebarUser(res.user);
         showToast("\u767b\u5f55\u6210\u529f\uff0c\u6b22\u8fce " + res.user.username, "success");
         initApp();
     } catch (e) {
         authLoginError.textContent = e.message;
         authLoginError.style.display = "block";
     }
     btn.disabled = false;
     btn.textContent = "\u767b\u5f55";
 }
 
 var regCitiesLoaded = false;
 async function loadRegCitiesAndStores() {
     if (regCitiesLoaded) return;
     try {
         var data = await api.auth.getCitiesAndStores();
         var citySelect = document.getElementById("reg-city");
         var storeSelect = document.getElementById("reg-store");
         citySelect.innerHTML = '<option value="">\u8bf7\u9009\u62e9\u57ce\u5e02\uff08\u53ef\u9009\uff09</option>' +
             data.cities.map(function(c) { return '<option value="' + c.name + '">' + c.name + '</option>'; }).join("");
         storeSelect.innerHTML = '<option value="">\u8bf7\u9009\u62e9\u95e8\u5e97\uff08\u53ef\u9009\uff09</option>' +
             data.stores.map(function(s) { return '<option value="' + s.name + '">' + s.name + '</option>'; }).join("");
         regCitiesLoaded = true;
     } catch (e) { console.log("Failed to load cities/stores: " + e.message); }
 }
 
 // Register
 async function handleRegister() {
     var username = document.getElementById("reg-username").value.trim();
     var password = document.getElementById("reg-password").value.trim();
     var regCode = document.getElementById("reg-code").value.trim();
     var city = document.getElementById("reg-city").value;
     var store = document.getElementById("reg-store").value;
     if (!username || !password || !regCode) {
         authRegisterError.textContent = "\u8bf7\u586b\u5199\u7528\u6237\u540d\u3001\u5bc6\u7801\u548c\u6ce8\u518c\u7801";
         authRegisterError.style.display = "block";
         return;
     }
     if (password.length < 6) {
         authRegisterError.textContent = "\u5bc6\u7801\u81f3\u5c116\u4f4d";
         authRegisterError.style.display = "block";
         return;
     }
     var btn = document.getElementById("btn-auth-register");
     btn.disabled = true;
     btn.textContent = "\u6ce8\u518c\u4e2d...";
     authRegisterError.style.display = "none";
     try {
         var res = await api.auth.register({ username: username, password: password, reg_code: regCode, city: city || "", store: store || "" });
         api.auth.setToken(res.access_token);
         authOverlay.style.display = "none";
         updateSidebarUser(res.user);
         showToast("\u6ce8\u518c\u6210\u529f\uff0c\u6b22\u8fce " + res.user.username, "success");
         initApp();
     } catch (e) {
         authRegisterError.textContent = e.message;
         authRegisterError.style.display = "block";
     }
     btn.disabled = false;
     btn.textContent = "\u6ce8\u518c";
 }
 
 // Logout
 function handleLogout() {
     if (!confirm("\u786e\u5b9a\u8981\u9000\u51fa\u767b\u5f55\u5417\uff1f")) return;
     api.auth.setToken("");
     currentUser = null;
     isLoggedIn = false;
     sidebarUserInfo.style.display = "none";
     authOverlay.style.display = "flex";
     authLoginForm.style.display = "block";
     authRegisterForm.style.display = "none";
     document.getElementById("auth-subtitle").textContent = "\u767b\u5f55\u4ee5\u7ee7\u7eed\u4f7f\u7528";
     document.getElementById("auth-username").value = "";
     document.getElementById("auth-password").value = "";
     authLoginError.style.display = "none";
     authRegisterError.style.display = "none";
     if (adminNavItem) adminNavItem.style.display = "none";
 }
 
 // Auto login
 async function tryAutoLogin() {
     var token = api.auth.getToken();
     if (!token) return false;
     try {
         var user = await api.auth.me();
         authOverlay.style.display = "none";
         updateSidebarUser(user);
         showToast("\u5df2\u81ea\u52a8\u767b\u5f55", "success");
         initApp();
         return true;
     } catch (e) { api.auth.setToken(""); return false; }
 }
 
 function initAuthAndApp() { tryAutoLogin().then(function(loggedIn) {}); }
 
 // Admin: Users
 async function loadAdminUsers() {
     var container = document.getElementById("admin-user-list");
     var search = document.getElementById("admin-user-search").value.trim();
     try {
         var res = await api.auth.listUsers(search);
         var users = res.users || [];
         if (!users.length) { container.innerHTML = '<div class="empty-state"><p>\u6682\u65e0\u7528\u6237</p></div>'; return; }
         var isSuperAdmin = currentUser && (currentUser.role === "super_admin" || currentUser.role === "dev_admin");
         var roleLabels = {"dev_admin":"\u5f00\u53d1\u8005\u7ba1\u7406\u5458","super_admin":"\u8d85\u7ea7\u7ba1\u7406\u5458","admin":"\u7ba1\u7406\u5458","user":"\u666e\u901a\u7528\u6237"};
         var html = '<table class="admin-table"><thead><tr><th>ID</th><th>\u7528\u6237\u540d</th><th>\u89d2\u8272</th><th>\u57ce\u5e02</th><th>\u95e8\u5e97</th><th>\u6ce8\u518c\u65f6\u95f4</th>';
         if (isSuperAdmin) html += '<th>\u64cd\u4f5c</th>';
         html += '</tr></thead><tbody>';
         for (var i = 0; i < users.length; i++) {
             var u = users[i];
             var roleOpts = ["user","admin","super_admin"].map(function(r) {
                 return '<option value="' + r + '" ' + (u.role === r ? "selected" : "") + '>' + (roleLabels[r] || r) + '</option>';
             }).join("");
             var canManage = isSuperAdmin && u.role !== "dev_admin";
             html += '<tr><td>' + u.id + '</td><td>' + u.username + '</td>';
             html += '<td><select class="admin-role-select" data-user-id="' + u.id + '" ' + (canManage ? "" : "disabled") + '>' + roleOpts + '</select></td>';
             html += '<td>' + (u.city || "-") + '</td><td>' + (u.store || "-") + '</td>';
             html += '<td>' + (u.created_at ? u.created_at.slice(0, 10) : "-") + '</td>';
             if (isSuperAdmin) html += '<td>' + (canManage ? '<button class="btn btn-danger btn-sm" onclick="adminDeleteUser(' + u.id + ')">\u5220\u9664</button>' : '-') + '</td>';
             html += '</tr>';
         }
         html += '</tbody></table>';
         container.innerHTML = html;
         container.querySelectorAll(".admin-role-select").forEach(function(sel) {
             sel.addEventListener("change", async function() {
                 try { await api.auth.updateUserRole(parseInt(this.dataset.userId), this.value); showToast("\u89d2\u8272\u5df2\u66f4\u65b0", "success"); }
                 catch (e) { showToast("\u66f4\u65b0\u5931\u8d25: " + e.message, "error"); loadAdminUsers(); }
             });
         });
     } catch (e) { container.innerHTML = '<div class="empty-state"><p>\u52a0\u8f7d\u5931\u8d25: ' + e.message + '</p></div>'; }
 }
 function adminDeleteUser(userId) {
     if (!confirm("\u786e\u5b9a\u8981\u5220\u9664\u8be5\u7528\u6237\u5417\uff1f")) return;
     api.auth.deleteUser(userId).then(function() { showToast("\u7528\u6237\u5df2\u5220\u9664", "success"); loadAdminUsers(); })
         .catch(function(e) { showToast("\u5220\u9664\u5931\u8d25: " + e.message, "error"); });
 }
 
 // Admin: Cities
 async function loadAdminCities() {
     var container = document.getElementById("admin-city-list");
     try {
         var res = await api.auth.listCities();
         var cities = res.cities || [];
         if (!cities.length) { container.innerHTML = '<div class="empty-state"><p>\u6682\u65e0\u57ce\u5e02\uff0c\u8bf7\u6dfb\u52a0</p></div>'; return; }
         var html = '<table class="admin-table"><thead><tr><th>ID</th><th>\u57ce\u5e02\u540d\u79f0</th><th>\u64cd\u4f5c</th></tr></thead><tbody>';
         cities.forEach(function(c) { html += '<tr><td>' + c.id + '</td><td>' + c.name + '</td><td><button class="btn btn-danger btn-sm" onclick="adminDeleteCity(' + c.id + ')">\u5220\u9664</button></td></tr>'; });
         html += '</tbody></table>';
         container.innerHTML = html;
     } catch (e) { container.innerHTML = '<div class="empty-state"><p>\u52a0\u8f7d\u5931\u8d25: ' + e.message + '</p></div>'; }
 }
 function adminDeleteCity(cityId) {
     if (!confirm("\u786e\u5b9a\u8981\u5220\u9664\u8be5\u57ce\u5e02\u5417\uff1f")) return;
     api.auth.deleteCity(cityId).then(function() { showToast("\u57ce\u5e02\u5df2\u5220\u9664", "success"); loadAdminCities(); loadAdminStores(); })
         .catch(function(e) { showToast("\u5220\u9664\u5931\u8d25: " + e.message, "error"); });
 }
 
 // Admin: Stores
 async function loadAdminStores() {
     var container = document.getElementById("admin-store-list");
     var cityFilter = document.getElementById("admin-store-city-filter");
     var cityId = parseInt(cityFilter.value) || 0;
     try {
         var citiesRes = await api.auth.listCities();
         var cities = citiesRes.cities || [];
         cityFilter.innerHTML = '<option value="">\u5168\u90e8\u57ce\u5e02</option>' +
             cities.map(function(c) { return '<option value="' + c.id + '" ' + (c.id === cityId ? "selected" : "") + '>' + c.name + '</option>'; }).join("");
         var res = await api.auth.listStores(cityId || undefined);
         var stores = res.stores || [];
         if (!stores.length) { container.innerHTML = '<div class="empty-state"><p>\u6682\u65e0\u95e8\u5e97\uff0c\u8bf7\u6dfb\u52a0</p></div>'; return; }
         var cityMap = {}; cities.forEach(function(c) { cityMap[c.id] = c.name; });
         var html = '<table class="admin-table"><thead><tr><th>ID</th><th>\u95e8\u5e97\u540d\u79f0</th><th>\u6240\u5c5e\u57ce\u5e02</th><th>\u64cd\u4f5c</th></tr></thead><tbody>';
         stores.forEach(function(s) { html += '<tr><td>' + s.id + '</td><td>' + s.name + '</td><td>' + (cityMap[s.city_id] || "-") + '</td><td><button class="btn btn-danger btn-sm" onclick="adminDeleteStore(' + s.id + ')">\u5220\u9664</button></td></tr>'; });
         html += '</tbody></table>';
         container.innerHTML = html;
     } catch (e) { container.innerHTML = '<div class="empty-state"><p>\u52a0\u8f7d\u5931\u8d25: ' + e.message + '</p></div>'; }
 }
 function adminDeleteStore(storeId) {
     if (!confirm("\u786e\u5b9a\u8981\u5220\u9664\u8be5\u95e8\u5e97\u5417\uff1f")) return;
     api.auth.deleteStore(storeId).then(function() { showToast("\u95e8\u5e97\u5df2\u5220\u9664", "success"); loadAdminStores(); })
         .catch(function(e) { showToast("\u5220\u9664\u5931\u8d25: " + e.message, "error"); });
 }
 
 // Admin: Reg Codes
 async function loadAdminRegCodes() {
     var container = document.getElementById("admin-regcode-list");
     try {
         var res = await api.auth.listRegCodes();
         var codes = res.reg_codes || [];
         if (!codes.length) { container.innerHTML = '<div class="empty-state"><p>\u6682\u65e0\u6ce8\u518c\u7801\uff0c\u8bf7\u751f\u6210</p></div>'; return; }
         var levelLabels = {1:"\u666e\u901a\u7528\u6237", 2:"\u666e\u901a\u7ba1\u7406\u5458", 3:"\u8d85\u7ea7\u7ba1\u7406\u5458"};
         var html = '<table class="admin-table"><thead><tr><th>ID</th><th>\u6ce8\u518c\u7801</th><th>\u7b49\u7ea7</th><th>\u72b6\u6001</th><th>\u4f7f\u7528\u8005</th><th>\u521b\u5efa\u65f6\u95f4</th><th>\u4f7f\u7528\u65f6\u95f4</th><th>\u64cd\u4f5c</th></tr></thead><tbody>';
         codes.forEach(function(c) {
             html += '<tr><td>' + c.id + '</td><td><code>' + c.code + '</code></td><td>' + (levelLabels[c.level] || c.level) + '</td>';
             html += '<td>' + (c.used ? '<span style="color:#ef4444;">\u5df2\u4f7f\u7528</span>' : '<span style="color:#10b981;">\u672a\u4f7f\u7528</span>') + '</td>';
             html += '<td>' + (c.used_by_username || "-") + '</td>';
             html += '<td>' + (c.created_at ? c.created_at.slice(0, 10) : "-") + '</td>';
             html += '<td>' + (c.used_at ? c.used_at.slice(0, 19).replace("T", " ") : "-") + '</td>';
             html += '<td>' + (c.used ? '-' : '<button class="btn btn-danger btn-sm" onclick="adminDeleteRegCode(' + c.id + ')">\u5220\u9664</button>') + '</td></tr>';
         });
         html += '</tbody></table>';
         container.innerHTML = html;
     } catch (e) { container.innerHTML = '<div class="empty-state"><p>\u52a0\u8f7d\u5931\u8d25: ' + e.message + '</p></div>'; }
 }
 function adminDeleteRegCode(codeId) {
     if (!confirm("\u786e\u5b9a\u8981\u5220\u9664\u8be5\u6ce8\u518c\u7801\u5417\uff1f")) return;
     api.auth.deleteRegCode(codeId).then(function() { showToast("\u6ce8\u518c\u7801\u5df2\u5220\u9664", "success"); loadAdminRegCodes(); })
         .catch(function(e) { showToast("\u5220\u9664\u5931\u8d25: " + e.message, "error"); });
 }
 
 // Admin styles
 var adminStyle = document.createElement("style");
 adminStyle.textContent = ".admin-table { width: 100%; border-collapse: collapse; font-size: 13px; } .admin-table th, .admin-table td { padding: 8px 12px; text-align: left; border-bottom: 1px solid var(--border); } .admin-table th { font-weight: 600; color: var(--text-secondary); background: var(--surface-alt); font-size: 12px; } .admin-table tr:hover { background: var(--surface-alt); } .admin-table code { font-family: monospace; font-size: 12px; background: var(--surface-alt); padding: 2px 6px; border-radius: 4px; } .admin-tab { padding: 8px 16px; border: none; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 500; background: transparent; color: var(--text-secondary); } .admin-tab:hover { background: var(--surface); color: var(--text); } .admin-tab.active { background: var(--surface); color: var(--primary); font-weight: 600; box-shadow: 0 1px 3px rgba(0,0,0,0.08); } .admin-tab-content { display: none; } .admin-tab-content.active { display: block; } .admin-role-select { padding: 4px 8px; border: 1px solid var(--border); border-radius: 4px; font-size: 12px; } .btn-danger { background: var(--danger); color: white; padding: 4px 10px; border: none; border-radius: 4px; cursor: pointer; font-size: 12px; } .btn-danger:hover { opacity: 0.9; }";
 document.head.appendChild(adminStyle);
 
 // Start
 initAuthAndApp();

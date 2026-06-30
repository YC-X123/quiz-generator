// App State
let promptOptions = null;
let currentPage = { bank: 1 };
let generatedQuestions = [];
let composeImagePath = "";
let bankQuestions = [];
let exportQuestions = [];
const $$ = (id) => document.getElementById(id);

function showToast(msg, type) {
    const c = $$("toast-container");
    const t = document.createElement("div");
    t.className = "toast " + (type || "info");
    t.textContent = msg;
    c.appendChild(t);
    setTimeout(() => t.remove(), 3000);
}

// Navigation
document.querySelectorAll(".nav-item").forEach((item) => {
    item.addEventListener("click", () => {
        document.querySelectorAll(".nav-item").forEach((n) => n.classList.remove("active"));
        document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
        item.classList.add("active");
        const view = $$("view-" + item.dataset.view);
        if (view) view.classList.add("active");
        if (item.dataset.view === "bank") loadBank();
        if (item.dataset.view === "export") loadExportList();
        if (item.dataset.view === "compose") { loadComposeQuestions();  }
    });
});

// Init
async function init() {
    try {
        promptOptions = await api.getPromptOptions();
        populateGenerateForm();
        populateFilters();
        $$("api-status").className = "status-indicator online";
    } catch (e) {
        $$("api-status").className = "status-indicator offline";
        showToast("后端未连接 " + e.message, "error");
    }
}

// Populate Generate Form
function populateGenerateForm() {
    if (!promptOptions) return;
    $$("gen-type").innerHTML = promptOptions.question_types.map(t => '<option value="' + t + '">' + t + '</option>').join("");
    $$("gen-type").addEventListener("change", updateAnswerOptions);
    $$("gen-difficulty").innerHTML = promptOptions.difficulties.map(d => '<option value="' + d + '">' + d + '</option>').join("");
    $$("gen-age").innerHTML = promptOptions.age_education.map(a => '<option value="' + a.age + '">' + a.label + '</option>').join("");
    updateAnswerOptions();
}


// Update Answer Options Based on Question Type
function updateAnswerOptions() {
    var qType = $$("gen-type").value;
    var container = $$("gen-answer-options");
    container.innerHTML = "";
    if (qType === "判断题") {
        container.innerHTML = '';
        var labels = ["A. √（正确）", "B. ×（错误）"];
        labels.forEach(function(lbl) {
            var letter = lbl.charAt(0);
            var label = document.createElement("label");
            label.className = "answer-option";
            var input = document.createElement("input");
            input.type = "radio";
            input.name = "gen-answer";
            input.value = letter;
            input.onchange = checkAnswerReady;
            label.appendChild(input);
            label.appendChild(document.createTextNode(" " + lbl));
            container.appendChild(label);
        });
    } else if (qType === "多选题") {
        ["A", "B", "C", "D"].forEach(function(letter) {
            var label = document.createElement("label");
            label.className = "answer-option";
            var input = document.createElement("input");
            input.type = "checkbox";
            input.name = "gen-answer";
            input.value = letter;
            input.onchange = checkAnswerReady;
            label.appendChild(input);
            label.appendChild(document.createTextNode(" " + letter));
            container.appendChild(label);
        });
    } else {
        ["A", "B", "C", "D"].forEach(function(letter) {
            var label = document.createElement("label");
            label.className = "answer-option";
            var input = document.createElement("input");
            input.type = "radio";
            input.name = "gen-answer";
            input.value = letter;
            input.onchange = checkAnswerReady;
            label.appendChild(input);
            label.appendChild(document.createTextNode(" " + letter));
            container.appendChild(label);
        });
    }
    checkAnswerReady();
}

function checkAnswerReady() {
    var checked = $$("gen-answer-options").querySelectorAll("input:checked");
    $$("btn-generate").disabled = checked.length === 0;
}

function getSelectedGenAnswer() {
    var checked = $$("gen-answer-options").querySelectorAll("input:checked");
    return Array.from(checked).map(function(cb) { return cb.value; }).join("");
}
// Generate Questions
$$("btn-generate").addEventListener("click", async () => {
    const btn = $$("btn-generate");
    btn.disabled = true; btn.innerHTML = "生成中..";
    const ageSelect = $$("gen-age");
    const age = ageSelect.value;
    const ageLabel = ageSelect.options[ageSelect.selectedIndex].text;
    try {
        const res = await api.generateQuestions({
            subject: $$("gen-subject").value || "通用",
            question_type: $$("gen-type").value,
            difficulty: $$("gen-difficulty").value,
            count: parseInt($$("gen-count").value) || 5,
            education_level: ageLabel,
            answer: getSelectedGenAnswer(),
            additional_instructions: $$("gen-instructions").value,
        });
        generatedQuestions = res.questions || [];
        renderGenerated();
        $$("generate-result").style.display = "block";
        if (generatedQuestions.length) showToast("成功" + generatedQuestions.length + "  道题", "success");
    } catch (e) { showToast("生成失败: " + e.message, "error"); }
    finally { btn.disabled = false; btn.innerHTML = "开始生成"; }
});

// Render Generated Questions
function renderGenerated() {
    const c = $$("generated-questions");
    c.innerHTML = generatedQuestions.map((q, i) => {
        const opts = q.options || [];
        const optHtml = opts.length ? '<div class="q-options">' + opts.map(function(o) { return '<div class="q-option">' + o + '</div>'; }).join("") + '</div>' : "";
        const ansHtml = '<div class="q-answer"><strong>正确答案：</strong>' + (q.answer || " —") + '</div>';
        const expHtml = q.explanation ? '<div class="q-explanation"><strong>解析：</strong>' + q.explanation + '</div>' : "";
        return '<div class="question-card" data-idx="' + i + '">' +
            '<div class="q-header">' +
            '<span class="q-badge subject">' + (q.subject || "通用") + '</span>' +
            '<span class="q-badge type">' + (q.type || "单选题") + '</span>' +
            '<span class="q-badge ' + (q.difficulty === "高" ? "hard" : q.difficulty === "低" ? "easy" : "medium") + '">' + (q.difficulty || "中") + '</span>' +
            '</div>' +
            '<div class="q-content">' + q.content + '</div>' +
            optHtml + ansHtml + expHtml +
            '<div class="q-footer">' +
            '<div class="q-actions"><button class="btn btn-success btn-sm" onclick="saveOne(' + i + ')">存入题库</button></div></div></div>';
    }).join("");
}
async function saveOne(idx) {
    const q = generatedQuestions[idx];
    if (!q) return;
    const selectedAns = q.answer || "";
    try {
        await api.createQuestion({
            content: q.content,
            type: q.type || "单选题",
            subject: q.subject || "通用",
            difficulty: q.difficulty || "中",
            options: q.options || [],
            answer: selectedAns,
            explanation: q.explanation || "",
            tags: q.tags || [],
            education_level: q.education_level || "",
            prompt_options: {
                subject: $$("gen-subject").value,
                type: $$("gen-type").value,
                difficulty: $$("gen-difficulty").value,
                age: $$("gen-age").value,
            },
        });
        showToast("已存入题目库, ", "success");
    } catch (e) { showToast("删除失败: " + e.message, "error"); }
}

$$("btn-save-all").addEventListener("click", async () => {
    if (!generatedQuestions.length) return;
    try {
        const items = generatedQuestions.map((q, i) => ({
            content: q.content, type: q.type || "单选题",
            subject: q.subject || "通用", difficulty: q.difficulty || "中",
            options: q.options || [], answer: q.answer || "",
            explanation: q.explanation || "", tags: q.tags || [],
            education_level: q.education_level || "",
            prompt_options: { subject: $$("gen-subject").value, type: $$("gen-type").value, difficulty: $$("gen-difficulty").value, age: $$("gen-age").value },
        }));
        const res = await api.batchCreate(items);
        showToast("全部" + res.total + " 道题已存入题库", "success");
    } catch (e) { showToast("加载失败: " + e.message, "error"); }
});

$$("btn-regenerate").addEventListener("click", function() {
    $$("generate-result").style.display = "none";
    generatedQuestions = [];
});

// Bank Functions
function populateFilters() {
    if (!promptOptions) return;
    $$("bank-filter-type").innerHTML = '<option value="">全部题型</option>' + promptOptions.question_types.map(function(v) { return '<option value="' + v + '">' + v + '</option>'; }).join("");
    $$("bank-filter-difficulty").innerHTML = '<option value="">全部难度</option>' + promptOptions.difficulties.map(function(v) { return '<option value="' + v + '">' + v + '</option>'; }).join("");
}

async function loadBank(page) {
    if (page === undefined) page = currentPage.bank;
    currentPage.bank = page;
    var params = { page: page, page_size: 20 };
    var s = $$("bank-search").value; if (s) params.search = s;
    var typ = $$("bank-filter-type").value; if (typ) params.type = typ;
    var diff = $$("bank-filter-difficulty").value; if (diff) params.difficulty = diff;
    try {
        var res = await api.listQuestions(params);
        bankQuestions = res.items || [];
        renderBank(res);
    } catch (e) { showToast("删除失败: " + e.message, "error"); }
}

function renderBank(data) {
    var items = data.items || [];
    var c = $$("bank-questions");
    if (!items.length) {
        c.innerHTML = '<div class="empty-state"><p>暂无题目</p></div>';
        $$("bank-pagination").innerHTML = "";
        return;
    }
    c.innerHTML = items.map(function(q) {
        return '<div class="question-card" data-id="' + q.id + '"><input type="checkbox" class="bank-select-cb" value="' + q.id + '">' +
        '<div class="q-header"><span class="q-badge subject">' + (q.subject || "通用") + '</span>' +
        '<span class="q-badge type">' + (q.type || "单选题") + '</span>' +
        '<span class="q-badge ' + (q.difficulty === "高" ? "hard" : q.difficulty === "低" ? "easy" : "medium") + '">' + (q.difficulty || "中") + '</span>' +
        (q.education_level ? '<span class="q-tag">' + q.education_level + '</span>' : '') + (q.compose_status === "video" ? '<span class="q-badge tag-composed" onclick="playVideo(' + q.id + ')">\u25b6 \u5df2\u5408\u6210</span>' : '<span class="q-badge tag-not-composed">\u25a0 \u672a\u5408\u6210</span>') +
        (q.tags || []).map(function(t) { return '<span class="q-tag">' + t + '</span>'; }).join("") + '</div>' +
        '<div class="q-content">' + q.content + '</div>' +
        (q.options && q.options.length ? '<div class="q-options">' + q.options.map(function(o) { return '<div class="q-option">' + o + '</div>'; }).join("") + '</div>' : "") +
        (q.explanation ? '<div class="q-explanation">解析：' + q.explanation + '</div>' : "") +
        '<div class="q-footer"><span>答案: ' + (q.answer || " —") + (q.image_count ? ' | 合成 ' + q.image_count + ' 次' : '') + '</span>' +
        '<div class="q-actions"><button class="btn btn-secondary btn-sm" onclick="editQuestion(' + q.id + ')">编辑</button>' +
        '<button class="btn btn-secondary btn-sm" onclick="deleteQuestion(' + q.id + ')">删除</button></div></div></div>';
    }).join("");
    var pg = $$("bank-pagination");
    if (data.total_pages <= 1) { pg.innerHTML = ""; return; }
    var html = "";
    for (var i = 1; i <= data.total_pages; i++) {
        html += '<button class="' + (i === data.page ? "active" : "") + '" onclick="loadBank(' + i + ')">' + i + '</button>';
    }
    pg.innerHTML = html;
}

$$("btn-bank-search").addEventListener("click", function() { loadBank(1); });
$$("bank-search").addEventListener("keydown", function(e) { if (e.key === "Enter") loadBank(1); });
var _el=document.getElementById("bank-questions");if(_el)_el.addEventListener("change",function(e){if(e.target.classList.contains("bank-select-cb")){var c=document.querySelectorAll(".bank-select-cb:checked");document.getElementById("btn-bank-export").style.display=c.length?"":"none";}});
$$("bank-filter-type").addEventListener("change", function() { loadBank(1); });
$$("bank-filter-difficulty").addEventListener("change", function() { loadBank(1); });
$$("btn-bank-refresh").addEventListener("click", function() { loadBank(1); });
$$("btn-bank-export").addEventListener("click", function() {
    var checked = document.querySelectorAll(".bank-select-cb:checked");
    var ids = [];
    checked.forEach(function(cb) { ids.push(cb.value); });
    if (!ids.length) { showToast("请先勾选题目", "warning"); return; }
    var format = $$("bank-export-format").value;
    var btn = this;
    btn.disabled = true; btn.innerHTML = "\u5bfc\u51fa\u4e2d...";
    var fd = new FormData();
    fd.append("question_ids", ids.join(","));
    fd.append("format", format);
    fetch("/api/export", { method: "POST", body: fd }).then(function(r){return r.json()}).then(function(res){
        if (res.url) { var a = document.createElement("a"); a.href = res.url; a.download = res.path.split("/").pop(); document.body.appendChild(a); a.click(); setTimeout(function(){document.body.removeChild(a)},100); }
        showToast("导出成功", "success");
    }).catch(function(e){ showToast("导出失败" + e.message, "error"); })
    .finally(function(){ btn.disabled = false; btn.innerHTML = "\u5bfc\u51fa\u9009\u4e2d"; });
});

async function deleteQuestion(id) {
    if (!confirm("确定删除？")) return;
    try { await api.deleteQuestion(id); showToast("删除成功", "success"); loadBank(currentPage.bank); }
    catch (e) { showToast("删除失败", "error"); }
}

async function editQuestion(id) {
    try {
        var q = await api.getQuestion(id);
        var mc = $$("modal-content");
        mc.innerHTML = '<h3 style="margin-bottom:16px;">编辑题目</h3>' +
        '<div class="form-group"><label>内容</label><textarea id="edit-content" class="form-textarea" style="min-height:80px;">' + q.content + '</textarea></div>' +
        '<div class="form-group"><label>答案</label><input id="edit-answer" class="form-input" value="' + (q.answer || "") + '"></div>' +
        '<div class="form-group"><label>解析</label><textarea id="edit-explanation" class="form-textarea">' + (q.explanation || "") + '</textarea></div>' +
        '<div style="display:flex;gap:8px;margin-top:16px;justify-content:flex-end;">' +
        '<button class="btn btn-secondary" onclick="closeModal()">取消</button>' +
        '<button class="btn btn-primary" onclick="saveEdit(' + id + ')">保存</button></div>';
        $$("modal-overlay").style.display = "flex";
    } catch (e) { showToast("加载失败", "error"); }
}

async function saveEdit(id) {
    try {
        await api.updateQuestion(id, {
            content: $$("edit-content").value,
            answer: $$("edit-answer").value,
            explanation: $$("edit-explanation").value,
        });
        closeModal();
        showToast("保存成功", "success");
        loadBank(currentPage.bank);
    } catch (e) { showToast("保存失败", "error"); }
}

function closeModal() { $$("modal-overlay").style.display = "none"; }




// Compose Functions
$$("upload-area").addEventListener("click", function() { $$("image-upload").click(); });
$$("image-upload").addEventListener("change", async function(e) {
    var file = e.target.files[0];
    if (!file) return;
    try {
        var res = await api.uploadImage(file);
        composeImagePath = res.path;
        $$("upload-area").style.display = "none";
        var p = $$("upload-preview");
        p.style.display = "block";
        $$("preview-img").src = res.url;
        showToast("图片上传成功", "success");
        checkComposeReady();
    } catch (e2) { showToast("上传失败", "error"); }
});

$$("btn-change-image").addEventListener("click", function() {
    composeImagePath = "";
    $$("upload-area").style.display = "block";
    $$("upload-preview").style.display = "none";
    $$("image-upload").value = "";
    checkComposeReady();
});

async function loadComposeQuestions() {
    try {
        var res = await api.listQuestions({ page: 1, page_size: 100 });
        var sel = $$("compose-question-select");
        sel.innerHTML = res.items.map(function(q) {
            return '<option value="' + q.id + '">[' + q.subject + '] ' + q.content.slice(0, 40) + (q.content.length > 40 ? "..." : "") + '</option>';
        }).join("");
        sel.addEventListener("change", checkComposeReady);
    } catch (e) {}
}

function checkComposeReady() {
    var sel = $$("compose-question-select");
    var hasQ = sel.selectedOptions.length > 0;
    $$("btn-compose").disabled = !(composeImagePath && hasQ);
$$("btn-batch-compose").disabled = !hasQ;


// Compose Event
$$("btn-compose").addEventListener
}


// Compose Event
$$("btn-compose").addEventListener("click", async function() {
    var btn = $$("btn-compose"); btn.disabled = true; btn.innerHTML = "\u5408\u6210\u4e2d..";
    var sel = $$("compose-question-select");
    var ids = []; for (var i = 0; i < sel.selectedOptions.length; i++) ids.push(sel.selectedOptions[i].value);
    if (!ids.length) { showToast("\u8bf7\u9009\u62e9\u9898\u76ee", "warning"); btn.disabled = false; btn.innerHTML = "\u5f00\u59cb\u5408\u6210"; return; }
    try {
        var res = await api.compose({ question_ids: ids.join(","), image_path: composeImagePath || "", style: $$("compose-style").value, with_audio: $$("compose-audio").checked });
        $$("compose-result").innerHTML = "<h4>\u5408\u6210\u7ed3\u679c</h4>";
        if (res.image_urls) res.image_urls.forEach(function(u){var i=document.createElement("img");i.src=u;$$("compose-result").appendChild(i)});
        if (res.audio_urls) res.audio_urls.forEach(function(u){var a=document.createElement("audio");a.src=u;a.controls=true;$$("compose-result").appendChild(a)});
        if (res.audio_error) showToast("\u914d\u97f3\u5931\u8d25: "+res.audio_error,"warning");
        showToast("\u5408\u6210\u6210\u529f","success");
    } catch(e) { showToast("\u5408\u6210\u5931\u8d25: "+e.message,"error"); }
    finally { btn.disabled = false; btn.innerHTML = "\u5f00\u59cb\u5408\u6210"; }
});
// Export
async function loadExportList() {
    try {
        var r = await api.listQuestions({page:1,page_size:100});
        exportQuestions = r.items||[]; var c=$$("export-question-list");
        if(!exportQuestions.length){c.innerHTML='<div class="empty-state"><p>\u9898\u5e93\u4e3a\u7a7a</p></div>';$$("btn-export").disabled=true;return;}
        c.innerHTML=exportQuestions.map(function(q){return '<div class="export-item" onclick="toggleExportItem(this)"><input type="checkbox" value="'+q.id+'"><span>['+(q.subject||"\u901a\u7528")+'] '+q.content.slice(0,50)+(q.content.length>50?"...":"")+'</span></div>';}).join("");
        c.addEventListener("change",updateExportBtn);
    } catch(e){showToast("\u52a0\u8f7d\u5931\u8d25: "+e.message,"error");}
}
function toggleExportItem(el){var c=el.querySelector("input");c.checked=!c.checked;updateExportBtn();}
function updateExportBtn(){$$("btn-export").disabled=document.querySelectorAll("#export-question-list input:checked").length===0;}
$$("btn-select-all").addEventListener("click",function(){document.querySelectorAll("#export-question-list input").forEach(function(c){c.checked=true});updateExportBtn()});
$$("btn-deselect-all").addEventListener("click",function(){document.querySelectorAll("#export-question-list input").forEach(function(c){c.checked=false});updateExportBtn()});
$$("btn-export").addEventListener("click",async function(){
    var btn=$$("btn-export");btn.disabled=true;btn.innerHTML="\u5bfc\u51fa\u4e2d..";
    var checked=[];document.querySelectorAll("#export-question-list input:checked").forEach(function(c){checked.push(c.value)});
    try{
        var r=await api.exportQuestions({question_ids:checked.join(","),format:$$("export-format").value,include_images:$$("export-include-images").checked,include_audio:$$("export-include-audio").checked});
        var a=document.createElement("a");a.href=r.url;a.download=r.path.split("/").pop();a.click();showToast("\u5bfc\u51fa\u6210\u529f","success");
    }catch(e){showToast("\u5bfc\u51fa\u5931\u8d25: "+e.message,"error");}
    finally{btn.disabled=false;btn.innerHTML="\u5bfc\u51fa";}
});
// Mode Toggle
document.querySelectorAll('input[name="compose-mode"]').forEach(function(rb){rb.addEventListener("change",function(){
    var v=this.value==="video";
    if(v){$$("btn-compose").style.display="none";$$("btn-batch-compose").style.display="";$$("compose-question-select").setAttribute("multiple","multiple");
    }else{$$("btn-compose").style.display="";$$("btn-batch-compose").style.display="none";$$("compose-question-select").removeAttribute("multiple");}
    if(typeof checkComposeReady==="function")checkComposeReady();
})});
(function(){var c=document.querySelector('input[name="compose-mode"]:checked');if(c){var e=new Event("change");c.dispatchEvent(e)}})();
// Batch Compose
document.getElementById("btn-batch-compose").addEventListener("click",async function(){
    var btn=this;btn.disabled=true;var sel=document.getElementById("compose-question-select");
    var ids=[];for(var i=0;i<sel.selectedOptions.length;i++)ids.push(parseInt(sel.selectedOptions[i].value));
    if(!ids.length){showToast("\u8bf7\u9009\u62e9\u9898\u76ee","warning");btn.disabled=false;return;}
    if(ids.length>50){showToast("\u6700\u591a\u9009\u62e950\u9053\u9898","warning");btn.disabled=false;return;}
    var pb=document.getElementById("batch-progress");pb.style.display="block";
    var pbar=document.getElementById("batch-progress-bar");pbar.style.width="10%";
    var rdiv=document.getElementById("compose-result");rdiv.innerHTML="<h4>\u6b63\u5728\u5408\u6210...</h4>";
    var done=0,total=ids.length,videos=[];
    for(var j=0;j<total;j++){
        try{
            rdiv.innerHTML="<h4>\u6b63\u5728\u5408\u6210\uFF08"+(j+1)+"/"+total+"\uFF09</h4>";
            var res=await api.composeVideo({question_ids:[ids[j]],image_path:composeImagePath,style:$$("compose-style").value,with_audio:$$("compose-audio").checked});
            done++;if(res.video_urls&&res.video_urls.length)videos.push(res.video_urls[0]);
            pbar.style.width=Math.round(done/total*100)+"%";
        }catch(e){done++;showToast("\u7b2c"+(j+1)+"\u9053\u5931\u8d25: "+e.message,"error");}
    }
    pbar.style.width="100%";
    var h="<h4>\u5408\u6210\u5b8c\u6210\uff01\u5171"+done+"/"+total+"\u4e2a\u89c6\u9891</h4>";
    for(var k=0;k<videos.length;k++)h+="<video controls width='100%' style='max-width:320px;border-radius:8px;margin:8px auto;display:block;' src='"+videos[k]+"'></video>";
    h+="<p style='margin-top:12px;text-align:center;'><button class='btn btn-primary btn-sm' onclick='document.querySelector(\"[data-view=bank]\").click()'>\u67e5\u770b\u9898\u5e93</button></p>";
    rdiv.innerHTML=h;showToast("\u89c6\u9891\u5408\u6210\u5b8c\u6210\uff0c\u5171"+done+"\u4e2a","success");
    pb.style.display="none";btn.disabled=false;
});
function playVideo(id){window.open('/api/video/'+id,'_blank');}
if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",init);}else{init();}

function initApp() { init(); }

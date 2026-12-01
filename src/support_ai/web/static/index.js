const SENDER_BOT = "Григорий";
const SENDER_USER = "Пользователь";

// Состояние чата
const chatState = {
    history: [],
    prevIds: [],          // <-- ids последнего ответа генерирующего метода
    currentQuestion: null,
    awaitingApproval: false,
    inputLocked: false
};

document.addEventListener("DOMContentLoaded", () => {
    // ===== TABS =====
    const tabs = document.querySelectorAll(".tab");
    const tabContents = document.querySelectorAll(".tab-content");
    tabs.forEach(tab => {
        tab.addEventListener("click", () => {
            tabs.forEach(t => t.classList.remove("active"));
            tabContents.forEach(c => c.classList.remove("active"));
            tab.classList.add("active");
            document.getElementById("tab-" + tab.dataset.tab).classList.add("active");
        });
    });

    // ===== CHAT ELEMENTS =====
    const inputField = document.getElementById("input");
    const inputForm = document.getElementById("inputForm");
    const messages = document.getElementById("messages");
    const clearHistoryBtn = document.getElementById("clearHistoryBtn");
    const sendBtn = inputForm.querySelector(".send-btn");

    // ===== TOAST =====
    const toast = document.createElement("div");
    toast.className = "toast";
    document.body.appendChild(toast);
    function showToast(text, type = "") {
        toast.textContent = text;
        toast.className = "toast show " + type;
        clearTimeout(toast._t);
        toast._t = setTimeout(() => toast.classList.remove("show"), 2800);
    }

    function setInputLocked(locked) {
        chatState.inputLocked = locked;
        inputField.disabled = locked;
        sendBtn.disabled = locked;
    }

    function scrollToBottom() {
        requestAnimationFrame(() => { messages.scrollTop = messages.scrollHeight; });
    }

    function createMessageElement(text, isUser) {
        const row = document.createElement("div");
        row.className = "message-row " + (isUser ? "user" : "bot");

        const avatar = document.createElement("div");
        avatar.className = "avatar " + (isUser ? "avatar-user" : "avatar-bot");

        const body = document.createElement("div");
        body.className = "message-body";

        const sender = document.createElement("div");
        sender.className = "message-sender";
        sender.textContent = isUser ? SENDER_USER : SENDER_BOT;

        const bubble = document.createElement("div");
        bubble.className = "message-bubble";
        bubble.textContent = text;

        body.appendChild(sender);
        body.appendChild(bubble);
        row.appendChild(avatar);
        row.appendChild(body);
        messages.appendChild(row);
        scrollToBottom();

        return { row, body, bubble };
    }

    // ===== TYPING INDICATOR =====
    let typingRow = null;
    function showTyping() {
        if (typingRow) return;
        typingRow = document.createElement("div");
        typingRow.className = "typing-row";
        typingRow.innerHTML = `
            <div class="avatar avatar-bot"></div>
            <div class="typing-bubble">
                <span>Григорий пишет</span>
                <span class="typing-dots"><span></span><span></span><span></span></span>
            </div>
        `;
        messages.appendChild(typingRow);
        scrollToBottom();
    }
    function hideTyping() {
        if (typingRow) { typingRow.remove(); typingRow = null; }
    }

    // ===== ACTION BUTTONS =====
    function attachActions(bodyEl, ids, attempt, result, bubbleEl) {
        bodyEl.dataset.ids = JSON.stringify(ids);
        bodyEl.dataset.attempt = String(attempt);
        bodyEl.dataset.result = JSON.stringify(result);

        const actions = document.createElement("div");
        actions.className = "message-actions";

        const approveBtn = document.createElement("button");
        approveBtn.className = "action-btn primary";
        approveBtn.textContent = "✓ Одобрить";

        const regenBtn = document.createElement("button");
        regenBtn.className = "action-btn";
        regenBtn.textContent = "↻ Перегенерировать";

        const shiftBtn = document.createElement("button");
        shiftBtn.className = "action-btn shift";
        shiftBtn.textContent = "💡 Подумать ещё";

        const manualBtn = document.createElement("button");
        manualBtn.className = "action-btn";
        manualBtn.textContent = "✎ Ответить вручную";

        actions.appendChild(approveBtn);
        actions.appendChild(regenBtn);
        actions.appendChild(shiftBtn);
        actions.appendChild(manualBtn);
        bodyEl.appendChild(actions);
        scrollToBottom();

        const getCurrentIds = () => JSON.parse(bodyEl.dataset.ids);
        const getCurrentAttempt = () => parseInt(bodyEl.dataset.attempt, 10) || 0;
        const getCurrentResult = () => JSON.parse(bodyEl.dataset.result);

        const updateFromResponse = (data) => {
            bubbleEl.textContent = data.result.answer;
            bodyEl.dataset.ids = JSON.stringify(data.ids);
            bodyEl.dataset.attempt = String(data.attempt);
            bodyEl.dataset.result = JSON.stringify(data.result);
            // Обновляем глобальные prevIds — это ids последней генерации
            chatState.prevIds = data.ids;
        };

        // === Approve ===
        approveBtn.addEventListener("click", async () => {
            setActionsDisabled(actions, true);
            try {
                const res = await fetch("/api/approve_answer", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ ids: getCurrentIds() })
                });
                if (!res.ok) throw new Error("HTTP " + res.status);
                chatState.history.push(getCurrentResult());
                // prevIds НЕ меняем — они уже актуальны из последней генерации
                showToast("Ответ одобрен", "success");
            } catch (e) {
                console.error(e);
                showToast("Ошибка одобрения", "error");
            } finally {
                finalizeCurrentTurn(actions);
            }
        });

        regenBtn.addEventListener("click", () => runRegenerate("fine"));
        shiftBtn.addEventListener("click", () => runRegenerate("shift"));

        async function runRegenerate(strategy) {
            setActionsDisabled(actions, true);
            const prevIds = getCurrentIds();
            const prevResult = getCurrentResult();
            const attempt = getCurrentAttempt();

            showTyping();
            try {
                const res = await fetch("/api/regenerate_answer", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        prev_ids: prevIds,
                        prev_result: prevResult,
                        strategy: strategy,
                        attempt: attempt,
                        history: chatState.history
                    })
                });
                if (!res.ok) throw new Error("HTTP " + res.status);
                const data = await res.json();
                hideTyping();

                updateFromResponse(data); // <-- здесь обновляется и chatState.prevIds
                setActionsDisabled(actions, false);
                scrollToBottom();
            } catch (e) {
                console.error(e);
                hideTyping();
                showToast("Ошибка перегенерации", "error");
                setActionsDisabled(actions, false);
            }
        }

        // === Manual answer ===
        manualBtn.addEventListener("click", () => {
            actions.remove();
            const form = document.createElement("div");
            form.className = "manual-answer-form";
            form.innerHTML = `
                <textarea placeholder="Введите правильный ответ..."></textarea>
                <div class="form-row">
                    <button type="button" class="action-btn cancel-manual">Отмена</button>
                    <button type="button" class="action-btn primary send-manual">Отправить</button>
                </div>
            `;
            bodyEl.appendChild(form);
            const ta = form.querySelector("textarea");
            const sendManualBtn = form.querySelector(".send-manual");
            const cancelManualBtn = form.querySelector(".cancel-manual");
            ta.focus();
            scrollToBottom();

            cancelManualBtn.addEventListener("click", () => {
                form.remove();
                bodyEl.appendChild(actions);
                setActionsDisabled(actions, false);
            });

            sendManualBtn.addEventListener("click", async () => {
                const correct = ta.value.trim();
                if (!correct) { ta.focus(); return; }
                setActionsDisabled(form, true);
                const curResult = getCurrentResult();
                try {
                    const res = await fetch("/api/mistake_report", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            correct_result: {
                                question: curResult.question,
                                answer: correct,
                                extended_question: curResult.extended_question ?? null,
                                question_intent: curResult.question_intent ?? "SEARCH"
                            },
                            ids: getCurrentIds()
                        })
                    });
                    if (!res.ok) throw new Error("HTTP " + res.status);
                    bubbleEl.textContent = correct;
                    chatState.history.push({
                        question: curResult.question,
                        answer: correct,
                        extended_question: curResult.extended_question ?? null,
                        question_intent: curResult.question_intent ?? "SEARCH"
                    });
                    // prevIds НЕ меняем: mistake_report не возвращает id нового ответа
                    showToast("Ответ сохранён", "success");
                } catch (e) {
                    console.error(e);
                    showToast("Ошибка отправки", "error");
                    setActionsDisabled(form, false);
                    return;
                }
                finalizeCurrentTurn(form);
            });
        });
    }

    function setActionsDisabled(container, disabled) {
        container.querySelectorAll("button, textarea, input").forEach(el => { el.disabled = disabled; });
    }

    function finalizeCurrentTurn(actionsOrFormEl) {
        actionsOrFormEl.remove();
        chatState.awaitingApproval = false;
        chatState.currentQuestion = null;
        setInputLocked(false);
        inputField.focus();
    }

    // ===== SEND QUESTION =====
    async function sendQuestion(text) {
        chatState.currentQuestion = text;
        setInputLocked(true);
        showTyping();

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    question: text,
                    history: chatState.history,
                    prev_ids: chatState.prevIds   // <-- передаём ids предыдущего ответа
                })
            });
            if (!res.ok) throw new Error("HTTP " + res.status);
            const data = await res.json();
            hideTyping();

            // Сохраняем ids как prevIds для следующего запроса
            chatState.prevIds = data.ids;

            const { body, bubble } = createMessageElement(data.result.answer, false);
            chatState.awaitingApproval = true;
            attachActions(body, data.ids, data.attempt ?? 0, data.result, bubble);
        } catch (e) {
            console.error(e);
            hideTyping();
            setInputLocked(false);
            chatState.currentQuestion = null;
            showToast("Не удалось получить ответ", "error");
        }
    }

    // ===== INPUT FORM =====
    inputForm.addEventListener("submit", (e) => {
        e.preventDefault();
        if (chatState.inputLocked) return;
        const text = inputField.value.trim();
        if (!text) return;
        createMessageElement(text, true);
        inputField.value = "";
        sendQuestion(text);
    });

    // ===== CLEAR HISTORY =====
    clearHistoryBtn.addEventListener("click", () => {
        if (chatState.awaitingApproval) {
            showToast("Сначала завершите текущий диалог", "error");
            return;
        }
        if (!messages.children.length) return;
        if (!confirm("Очистить историю сообщений на экране?")) return;
        messages.innerHTML = "";
        chatState.history = [];
        chatState.prevIds = [];   // <-- сбрасываем и prevIds
        showToast("История очищена", "success");
    });

    // ===== CONTROL PANEL =====
    const wipeBtn = document.getElementById("wipeBtn");
    const singleQaBtn = document.getElementById("singleQaBtn");
    const bulkQaBtn = document.getElementById("bulkQaBtn");
    const sysPromptBtn = document.getElementById("sysPromptBtn");
    const gitlabBtn = document.getElementById("gitlabBtn");
    const attachBtn = document.getElementById("attachBtn");

    async function panelRequest(url, method, body, successMsg) {
        try {
            const res = await fetch(url, {
                method: method,
                headers: { "Content-Type": "application/json" },
                body: body ? JSON.stringify(body) : undefined
            });
            if (!res.ok) throw new Error("HTTP " + res.status);
            showToast(successMsg, "success");
            return true;
        } catch (e) {
            console.error(e);
            showToast("Ошибка: " + e.message, "error");
            return false;
        }
    }

    wipeBtn.addEventListener("click", async () => {
        if (!confirm("Удалить ВСЕ данные из Qdrant? Это действие необратимо.")) return;
        await panelRequest("/api/wipe", "DELETE", null, "База данных очищена");
    });

    singleQaBtn.addEventListener("click", async () => {
        const q = document.getElementById("singleQ").value.trim();
        const a = document.getElementById("singleA").value.trim();
        if (!q || !a) { showToast("Заполните вопрос и ответ", "error"); return; }
        const ok = await panelRequest("/api/update_qa", "PUT", { question: q, answer: a }, "Пара сохранена");
        if (ok) {
            document.getElementById("singleQ").value = "";
            document.getElementById("singleA").value = "";
        }
    });

    bulkQaBtn.addEventListener("click", async () => {
        const q = document.getElementById("bulkQ").value.trim();
        const a = document.getElementById("bulkA").value.trim();
        const n = parseInt(document.getElementById("bulkN").value, 10);
        if (!q || !a) { showToast("Заполните вопрос и ответ", "error"); return; }
        if (!Number.isFinite(n) || n < 1) { showToast("num_questions должно быть ≥ 1", "error"); return; }
        const ok = await panelRequest(
            "/api/update_questions_answers", "PUT",
            { question: q, answer: a, num_questions: n },
            "Группа обновлена"
        );
        if (ok) {
            document.getElementById("bulkQ").value = "";
            document.getElementById("bulkA").value = "";
        }
    });

    sysPromptBtn.addEventListener("click", async () => {
        const msg = document.getElementById("sysPrompt").value.trim();
        if (!msg) { showToast("Введите системный промпт", "error"); return; }
        await panelRequest("/api/sys_prompt", "POST", { message: msg }, "Промпт обновлён");
    });

    gitlabBtn.addEventListener("click", async () => {
        const url = document.getElementById("gitlabUrl").value.trim();
        const token = document.getElementById("gitlabToken").value.trim();
        const compression_needed = document.getElementById("gitlabCompression").checked;
        const compression_threshold_raw = document.getElementById("gitlabThreshold").value.trim();
        const only_first_quans = document.getElementById("gitlabOnlyFirst").checked;
        const confidential_included = document.getElementById("gitlabConfidential").checked;

        if (!url || !token) { showToast("Укажите URL и токен", "error"); return; }

        const payload = { url, token, compression_needed, only_first_quans, confidential_included };
        if (compression_threshold_raw !== "") {
            const t = parseFloat(compression_threshold_raw);
            if (!Number.isFinite(t) || t <= 0 || t >= 1) {
                showToast("compression_threshold должен быть в (0, 1)", "error");
                return;
            }
            payload.compression_threshold = t;
        }
        await panelRequest("/api/parse_gitlab", "POST", payload, "Парсинг GitLab запущен");
    });

    attachBtn.addEventListener("click", async () => {
        const fileInput = document.getElementById("attachFile");
        const file = fileInput.files[0];
        if (!file) { showToast("Выберите файл", "error"); return; }
        const compression_needed = document.getElementById("attachCompression").checked;
        const compression_threshold_raw = document.getElementById("attachThreshold").value.trim();
        const only_first_quans = document.getElementById("attachOnlyFirst").checked;
        const confidential_included = document.getElementById("attachConfidential").checked;

        const form = new FormData();
        form.append("file", file);
        form.append("compression_needed", String(compression_needed));
        form.append("only_first_quans", String(only_first_quans));
        form.append("confidential_included", String(confidential_included));

        if (compression_threshold_raw !== "") {
            const t = parseFloat(compression_threshold_raw);
            if (!Number.isFinite(t) || t <= 0 || t >= 1) {
                showToast("compression_threshold должен быть в (0, 1)", "error");
                return;
            }
            form.append("compression_threshold", String(t));
        }

        try {
            const res = await fetch("/api/parse_attachment", { method: "PUT", body: form });
            if (!res.ok) throw new Error("HTTP " + res.status);
            showToast("Файл отправлен на парсинг", "success");
            fileInput.value = "";
        } catch (e) {
            console.error(e);
            showToast("Ошибка: " + e.message, "error");
        }
    });
});
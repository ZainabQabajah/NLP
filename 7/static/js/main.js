/**
 * Al-Quds Restaurant Chatbot - Frontend Script
 * Assignment #7
 */

// Generate or retrieve persistent session ID for the user
let sessionId = localStorage.getItem("alquds_chatbot_session_id");
if (!sessionId) {
    sessionId = "sess_" + Math.random().toString(36).substring(2, 11) + "_" + Date.now();
    localStorage.setItem("alquds_chatbot_session_id", sessionId);
}

const chatWidget = document.getElementById("chat-widget");
const chatMessages = document.getElementById("chat-messages");
const messageInput = document.getElementById("message-input");
const quickChipsContainer = document.getElementById("quick-chips");
let isWaitingForResponse = false;

/**
 * Toggle chat open / closed
 */
function toggleChat(forceOpen = null) {
    if (forceOpen === true) {
        chatWidget.classList.add("active");
        setTimeout(() => messageInput.focus(), 200);
    } else if (forceOpen === false) {
        chatWidget.classList.remove("active");
    } else {
        chatWidget.classList.toggle("active");
        if (chatWidget.classList.contains("active")) {
            setTimeout(() => messageInput.focus(), 200);
        }
    }
}

/**
 * Append a chat bubble to the stream
 */
function appendMessage(sender, text) {
    const wrapper = document.createElement("div");
    wrapper.className = `message-wrapper ${sender}`;

    const bubble = document.createElement("div");
    bubble.className = `bubble ${sender}-bubble`;
    bubble.textContent = text;

    wrapper.appendChild(bubble);
    chatMessages.appendChild(wrapper);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

/**
 * Show animated typing indicator
 */
function showTypingIndicator() {
    const wrapper = document.createElement("div");
    wrapper.className = "message-wrapper bot typing-indicator-wrapper";
    wrapper.id = "typing-indicator";

    const bubble = document.createElement("div");
    bubble.className = "bubble bot-bubble";
    bubble.innerHTML = `
        <div class="typing-dots">
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
        </div>
    `;

    wrapper.appendChild(bubble);
    chatMessages.appendChild(wrapper);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

/**
 * Remove typing indicator
 */
function removeTypingIndicator() {
    const indicator = document.getElementById("typing-indicator");
    if (indicator) {
        indicator.remove();
    }
}

/**
 * Dynamically update quick chips based on dialogue state
 */
function updateQuickChips(state, missingSlot) {
    if (!quickChipsContainer) return;

    let chips = [];
    if (state === "RESERVING") {
        if (missingSlot === "size") {
            chips = [
                { label: "شخصين 👥", msg: "شخصين" },
                { label: "4 أشخاص 👨‍👩‍👧‍👦", msg: "4 أشخاص" },
                { label: "6 أشخاص", msg: "6 أشخاص" },
                { label: "إلغاء الحجز ❌", msg: "إلغاء" }
            ];
        } else if (missingSlot === "day") {
            chips = [
                { label: "اليوم 📅", msg: "اليوم" },
                { label: "غداً (بكرة) 🌅", msg: "غداً" },
                { label: "يوم الجمعة 🕌", msg: "يوم الجمعة" },
                { label: "إلغاء ❌", msg: "إلغاء" }
            ];
        } else if (missingSlot === "time") {
            chips = [
                { label: "الساعة 7:00 مساءً 🕖", msg: "الساعة 7:00 مساءً" },
                { label: "الساعة 8:30 ليلاً 🕣", msg: "الساعة 8:30 ليلاً" },
                { label: "الساعة 2:00 ظهراً 🕑", msg: "الساعة 2:00 ظهراً" },
                { label: "إلغاء ❌", msg: "إلغاء" }
            ];
        }
    } else {
        // IDLE state
        chips = [
            { label: "🍽️ 1) حجز طاولة", msg: "1" },
            { label: "❓ 2) استفسارات عامة", msg: "2" },
            { label: "🥩 أسعار المشاوي", msg: "شو أسعار المشاوي؟" },
            { label: "⏰ أوقات الدوام", msg: "متى أوقات الدوام؟" },
            { label: "🛵 التوصيل", msg: "معلومات التوصيل" }
        ];
    }

    quickChipsContainer.innerHTML = "";
    chips.forEach(chip => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "chip";
        btn.textContent = chip.label;
        btn.onclick = () => sendQuickMessage(chip.msg);
        quickChipsContainer.appendChild(btn);
    });
}

/**
 * Send message from quick chip
 */
function sendQuickMessage(msg) {
    if (isWaitingForResponse) return;
    sendMessage(msg);
}

/**
 * Handle form submission
 */
function handleChatSubmit(event) {
    event.preventDefault();
    const text = messageInput.value.trim();
    if (!text || isWaitingForResponse) return;

    messageInput.value = "";
    sendMessage(text);
}

/**
 * Core send message function with AJAX request to /api/chat
 */
async function sendMessage(text) {
    // Append user bubble
    appendMessage("user", text);
    isWaitingForResponse = true;
    showTypingIndicator();

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: text,
                session_id: sessionId
            })
        });

        const data = await response.json();
        removeTypingIndicator();

        if (data.reply) {
            appendMessage("bot", data.reply);
        }

        // Update chips according to the slot filling state
        updateQuickChips(data.state, data.missing_slot);

    } catch (err) {
        console.error("Chat error:", err);
        removeTypingIndicator();
        appendMessage("bot", "عذراً، حدث خطأ أثناء الاتصال بالخادم. يرجى التأكد من تشغيل app.py والمحاولة مجدداً.");
    } finally {
        isWaitingForResponse = false;
        messageInput.focus();
    }
}

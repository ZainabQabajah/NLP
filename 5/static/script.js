/**
 * =========================================================
 * مساعد جامعة بوليتكنك فلسطين الذكي (PPU Chatbot)
 * ملف الجافاسكريبت للتحكم بالواجهة وربطها مع خادم Flask
 * =========================================================
 */

document.addEventListener('DOMContentLoaded', () => {
    // عناصر واجهة المستخدم
    const messagesArea = document.getElementById('messagesArea');
    const chatForm = document.getElementById('chatForm');
    const messageInput = document.getElementById('messageInput');
    const sendBtn = document.getElementById('sendBtn');
    const typingIndicator = document.getElementById('typingIndicator');
    const clearChatBtn = document.getElementById('clearChatBtn');
    const errorAlert = document.getElementById('errorAlert');
    const errorMessage = document.getElementById('errorMessage');
    const closeErrorBtn = document.getElementById('closeErrorBtn');
    const initialTimestamp = document.getElementById('initialTimestamp');
    const suggestedQuestionsBox = document.getElementById('suggestedQuestionsBox');

    // تعيين التوقيت للرسالة الترحيبية الأولى
    if (initialTimestamp) {
        initialTimestamp.textContent = getCurrentTime();
    }

    // التركيز التلقائي على حقل الإدخال
    messageInput.focus();

    // =========================================================
    // أحداث الإرسال والتفاعل
    // =========================================================

    // عند الضغط على زر الإرسال أو الضغط على Enter في النموذج
    chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        handleSendMessage();
    });

    // التعامل مع الضغط على زر Enter داخل حقل النص
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
        }
    });

    // إغلاق تنبيه الخطأ يدوياً
    if (closeErrorBtn) {
        closeErrorBtn.addEventListener('click', () => {
            hideError();
        });
    }

    // زر بدء محادثة جديدة
    if (clearChatBtn) {
        clearChatBtn.addEventListener('click', () => {
            resetChat();
        });
    }

    // تفعيل أزرار الأسئلة المقترحة
    setupSuggestedQuestions();

    // =========================================================
    // الدوال الأساسية لإرسال واستقبال الرسائل
    // =========================================================

    /**
     * معالجة إرسال الرسالة من المستخدم
     */
    async function handleSendMessage() {
        const text = messageInput.value.trim();

        // التحقق من صحة المدخلات
        if (!text) {
            showError('الرجاء كتابة استفسارك أولاً قبل الإرسال.');
            messageInput.focus();
            return;
        }

        hideError();

        // 1. إضافة رسالة المستخدم إلى الواجهة
        appendUserMessage(text);

        // 2. تفريغ حقل الإدخال وتعطيل الإرسال مؤقتاً
        messageInput.value = '';
        setInputState(false);

        // 3. إظهار مؤشر التحميل (الكتابة)
        showTypingIndicator();

        try {
            // 4. إرسال الرسالة إلى الـ Backend الفعلي (Flask)
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json'
                },
                body: JSON.stringify({ message: text })
            });

            const data = await response.json();

            // إخفاء مؤشر التحميل
            hideTypingIndicator();

            if (response.ok && data.success) {
                // 5. عرض الرد الفعلي القادم من دالة respond(message) في app.py
                appendBotMessage(data.reply);
            } else {
                // عرض رسالة الخطأ الواردة من السيرفر
                const errorMsg = data.error || 'عذراً، لم نتمكن من معالجة طلبك حالياً.';
                showError(errorMsg);
                appendBotMessage('عذراً، حدث خطأ أثناء الرد. يرجى المحاولة مرة أخرى.');
            }

        } catch (err) {
            console.error('Chat Error:', err);
            hideTypingIndicator();
            showError('تعذر الاتصال بالخادم. تأكد من أن server.py يعمل في الطرفية (Terminal).');
            appendBotMessage('⚠️ تعذر الاتصال بخادم الشات بوت. يرجى التأكد من تشغيل السيرفر والمحاولة مجدداً.');
        } finally {
            // إعادة تفعيل الإدخال والتركيز
            setInputState(true);
            messageInput.focus();
        }
    }

    /**
     * إضافة فقاعة رسالة المستخدم
     * @param {string} text 
     */
    function appendUserMessage(text) {
        const time = getCurrentTime();
        const row = document.createElement('div');
        row.className = 'message-row user-row';

        row.innerHTML = `
            <div class="avatar user-avatar" title="أنت">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                    <circle cx="12" cy="7" r="4"></circle>
                </svg>
            </div>
            <div class="bubble user-bubble">
                <div class="bubble-header">
                    <span class="sender-name">أنت</span>
                </div>
                <div class="bubble-text">${escapeHtml(text)}</div>
                <div class="bubble-footer">
                    <span class="timestamp">${time}</span>
                </div>
            </div>
        `;

        messagesArea.appendChild(row);
        scrollToBottom();
    }

    /**
     * إضافة فقاعة رد الشات بوت
     * @param {string} text 
     */
    function appendBotMessage(text) {
        const time = getCurrentTime();
        const row = document.createElement('div');
        row.className = 'message-row bot-row';

        // تحويل الروابط إن وجدت إلى روابط قابلة للنقر
        const formattedText = formatMessageText(text);

        row.innerHTML = `
            <div class="avatar bot-avatar" title="مساعد جامعة بوليتكنك فلسطين">
                <svg viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12 2a2 2 0 0 1 2 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 0 1 7 7h1a1 1 0 0 1 1 1v3a1 1 0 0 1-1 1h-1v1a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-1H2a1 1 0 0 1-1-1v-3a1 1 0 0 1 1-1h1a7 7 0 0 1 7-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 0 1 2-2M7.5 13A2.5 2.5 0 0 0 5 15.5 2.5 2.5 0 0 0 7.5 18a2.5 2.5 0 0 0 2.5-2.5A2.5 2.5 0 0 0 7.5 13m9 0a2.5 2.5 0 0 0-2.5 2.5 2.5 2.5 0 0 0 2.5 2.5 2.5 2.5 0 0 0 2.5-2.5 2.5 2.5 0 0 0-2.5-2.5"/>
                </svg>
            </div>
            <div class="bubble bot-bubble">
                <div class="bubble-header">
                    <span class="sender-name">مساعد البوليتكنك</span>
                </div>
                <div class="bubble-text">${formattedText}</div>
                <div class="bubble-footer">
                    <span class="timestamp">${time}</span>
                </div>
            </div>
        `;

        messagesArea.appendChild(row);
        scrollToBottom();
    }

    /**
     * إعداد أزرار الأسئلة المقترحة
     */
    function setupSuggestedQuestions() {
        const chips = document.querySelectorAll('.suggestion-chip');
        chips.forEach(chip => {
            chip.addEventListener('click', () => {
                const question = chip.getAttribute('data-question');
                if (question) {
                    messageInput.value = question;
                    handleSendMessage();
                }
            });
        });
    }

    /**
     * إعادة تعيين المحادثة وبدء جلسة جديدة
     */
    function resetChat() {
        // حذف الرسائل السابقة والإبقاء على الترحيب والمقترحات
        const allRows = messagesArea.querySelectorAll('.message-row');
        allRows.forEach((row, index) => {
            if (index > 0 && row.id !== 'typingIndicator') {
                row.remove();
            }
        });

        // التأكد من ظهور الأسئلة المقترحة مجدداً
        if (suggestedQuestionsBox) {
            suggestedQuestionsBox.style.display = 'block';
        }

        hideError();
        messageInput.value = '';
        messageInput.focus();
        scrollToBottom();
    }

    // =========================================================
    // دوال المساعدة (Helpers)
    // =========================================================

    function showTypingIndicator() {
        if (typingIndicator) {
            // نقل المؤشر إلى نهاية القائمة وإظهاره
            messagesArea.appendChild(typingIndicator);
            typingIndicator.style.display = 'flex';
            scrollToBottom();
        }
    }

    function hideTypingIndicator() {
        if (typingIndicator) {
            typingIndicator.style.display = 'none';
        }
    }

    function setInputState(enabled) {
        messageInput.disabled = !enabled;
        sendBtn.disabled = !enabled;
    }

    function showError(msg) {
        if (errorAlert && errorMessage) {
            errorMessage.textContent = msg;
            errorAlert.style.display = 'flex';
            setTimeout(() => {
                hideError();
            }, 6000);
        }
    }

    function hideError() {
        if (errorAlert) {
            errorAlert.style.display = 'none';
        }
    }

    function scrollToBottom() {
        setTimeout(() => {
            messagesArea.scrollTop = messagesArea.scrollHeight;
        }, 50);
    }

    function getCurrentTime() {
        const now = new Date();
        return now.toLocaleTimeString('ar-EG', {
            hour: '2-digit',
            minute: '2-digit',
            hour12: true
        });
    }

    function escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, (m) => map[m]);
    }

    function formatMessageText(text) {
        const safe = escapeHtml(text);
        // تحويل روابط URL إلى روابط قابلة للنقر بشكل آمن
        const urlRegex = /(https?:\/\/[^\s]+)/g;
        return safe.replace(urlRegex, (url) => {
            return `<a href="${url}" target="_blank" rel="noopener noreferrer" style="color: #2563eb; text-decoration: underline; font-weight: 600;">${url}</a>`;
        });
    }
});

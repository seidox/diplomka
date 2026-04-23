(() => {
  const CHAT_FONT = '"Segoe UI","Noto Sans","Arial",sans-serif';
  const ASSISTANT_NAME = "AI Консьерж";

  const btn = document.createElement("button");
  btn.id = "ai-concierge-toggle";
  btn.textContent = "AI КОНСЬЕРЖ";
  btn.style.position = "fixed";
  btn.style.bottom = "24px";
  btn.style.right = "24px";
  btn.style.zIndex = "9999";
  btn.style.padding = "16px 28px";
  btn.style.background = "#000";
  btn.style.color = "#fff";
  btn.style.border = "1px solid #fff";
  btn.style.borderRadius = "0";
  btn.style.cursor = "pointer";
  btn.style.fontFamily = CHAT_FONT;
  btn.style.fontSize = "1rem";
  btn.style.fontWeight = "700";
  btn.style.letterSpacing = "0.14em";
  btn.style.textTransform = "uppercase";
  btn.style.lineHeight = "1";

  const panel = document.createElement("div");
  panel.id = "ai-concierge-panel";
  panel.style.position = "fixed";
  panel.style.bottom = "78px";
  panel.style.right = "24px";
  panel.style.width = "420px";
  panel.style.maxHeight = "620px";
  panel.style.background = "#fff";
  panel.style.border = "1px solid #000";
  panel.style.boxShadow = "0 14px 42px rgba(0,0,0,0.2)";
  panel.style.borderRadius = "0";
  panel.style.display = "none";
  panel.style.flexDirection = "column";
  panel.style.overflow = "hidden";
  panel.style.zIndex = "9999";
  panel.style.fontFamily = CHAT_FONT;

  panel.innerHTML = `
    <div style="background:#000;color:#fff;padding:14px 18px;font-family:${CHAT_FONT};font-size:1.05rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;">AI КОНСЬЕРЖ</div>
    <div id="ai-chat-log" style="padding:14px 16px;overflow:auto;flex:1;font-size:16px;line-height:1.55;max-height:420px;background:#fff;color:#111;font-family:${CHAT_FONT};"></div>
    <div style="padding:12px 14px;border-top:1px solid #000;display:flex;gap:8px;background:#fff;">
      <input id="ai-chat-input" type="text" placeholder="Ваш вопрос..." style="flex:1;padding:11px 12px;border:1px solid #000;border-radius:0;background:#fff;color:#111;font-size:16px;font-family:${CHAT_FONT};" />
      <button id="ai-chat-send" style="padding:11px 16px;border:1px solid #000;background:#000;color:#fff;border-radius:0;cursor:pointer;font-family:${CHAT_FONT};font-size:14px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;">Отправить</button>
    </div>
  `;

  document.body.appendChild(btn);
  document.body.appendChild(panel);

  const log = panel.querySelector("#ai-chat-log");
  const input = panel.querySelector("#ai-chat-input");
  const sendBtn = panel.querySelector("#ai-chat-send");
  let greetingShown = false;

  const appendMessage = (author, text) => {
    const item = document.createElement("div");
    item.style.marginBottom = "12px";
    item.style.fontFamily = CHAT_FONT;
    item.style.fontSize = "15px";
    item.style.lineHeight = "1.55";
    item.innerHTML = `<strong style=\"font-weight:700;\">${author}:</strong> ${text}`;
    log.appendChild(item);
    log.scrollTop = log.scrollHeight;
  };

  const ensureGreeting = () => {
    if (greetingShown) return;
    greetingShown = true;
    appendMessage(
      ASSISTANT_NAME,
      [
        'Саламатсыз ба! Сіз "City Hotel" Қонақ үйіне хабарластыңыз, қандай көмек көрсете аламыз?',
        'Здравствуйте! Вы обратились в "City Hotel", чем мы можем Вам помочь?',
        'Hello! You contacted the "City Hotel", how can we help you?',
      ].join("<br>")
    );
  };

  btn.addEventListener("click", () => {
    const isHidden = panel.style.display === "none";
    panel.style.display = isHidden ? "flex" : "none";
    if (isHidden) {
      ensureGreeting();
      input.focus();
    }
  });

  const sendMessage = async () => {
    const message = input.value.trim();
    if (!message) return;

    appendMessage("Вы", message);
    input.value = "";

    try {
      const resp = await fetch("/ai/chat/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
        body: JSON.stringify({ message }),
      });

      const data = await resp.json();
      if (!resp.ok) {
        appendMessage("Ошибка", data.error || "Не удалось получить ответ");
      } else {
        appendMessage(ASSISTANT_NAME, data.reply);
      }
    } catch (_) {
      appendMessage("Ошибка", "Сбой при отправке запроса");
    }
  };

  sendBtn.addEventListener("click", sendMessage);
  input.addEventListener("keypress", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      sendMessage();
    }
  });

  function getCsrfToken() {
    const hiddenToken = document.querySelector(
      '#csrf-token-container input[name="csrfmiddlewaretoken"]'
    );
    if (hiddenToken && hiddenToken.value) {
      return hiddenToken.value;
    }

    const name = "csrftoken";
    const cookies = document.cookie ? document.cookie.split("; ") : [];
    for (let i = 0; i < cookies.length; i += 1) {
      const cookie = cookies[i];
      if (cookie.startsWith(name + "=")) {
        return decodeURIComponent(cookie.split("=")[1]);
      }
    }

    return "";
  }
})();

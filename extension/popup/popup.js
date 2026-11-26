// DIVA - YouTube AI Assistant Popup Script
(function () {
  "use strict";

  let activeBackendUrl = "http://localhost:8000";

  async function apiFetch(endpoint, options = {}) {
    const urls = [activeBackendUrl, activeBackendUrl.includes("localhost") ? "http://127.0.0.1:8000" : "http://localhost:8000"];
    let lastError = null;
    for (const base of urls) {
      try {
        const resp = await fetch(`${base}${endpoint}`, options);
        activeBackendUrl = base;
        return resp;
      } catch (err) {
        lastError = err;
      }
    }
    throw lastError;
  }

  let activeVideoId = null;
  let isIndexing = false;
  let isQuerying = false;

  function getVideoId(url) {
    if (!url) return null;
    const match = url.match(/(?:v=|\/embed\/|\/v\/|youtu\.be\/|\/shorts\/|^)([0-9A-Za-z_-]{11})(?:[&?\/]|$)/);
    return match ? match[1] : null;
  }

  function formatMarkdown(text) {
    if (!text) return "";
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");

    const lines = html.split("\n");
    let inList = false;
    let formattedLines = [];

    for (let line of lines) {
      const trimmed = line.trim();
      if (trimmed.startsWith("* ") || trimmed.startsWith("- ")) {
        if (!inList) {
          formattedLines.push("<ul>");
          inList = true;
        }
        formattedLines.push(`<li>${trimmed.substring(2)}</li>`);
      } else {
        if (inList) {
          formattedLines.push("</ul>");
          inList = false;
        }
        if (trimmed) {
          formattedLines.push(`<p>${line}</p>`);
        }
      }
    }
    if (inList) formattedLines.push("</ul>");
    return formattedLines.join("");
  }

  function appendUserMessage(text) {
    const chat = document.getElementById("diva-chat-messages");
    if (!chat) return;

    const div = document.createElement("div");
    div.className = "diva-message-user";
    div.innerHTML = `
      <div class="diva-bubble-label">YOU</div>
      <div class="diva-message-text">${text}</div>
    `;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
  }

  function appendAssistantMessage(text) {
    const chat = document.getElementById("diva-chat-messages");
    if (!chat) return;

    const div = document.createElement("div");
    div.className = "diva-message-assistant";
    div.innerHTML = `
      <div class="diva-bubble-label">DIVA</div>
      <div class="diva-message-text">${formatMarkdown(text)}</div>
    `;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
  }

  function appendErrorBanner(message, isBackendError = false) {
    const chat = document.getElementById("diva-chat-messages");
    if (!chat) return;

    const div = document.createElement("div");
    div.className = "diva-banner-error";
    if (isBackendError) {
      div.innerHTML = `
        <strong>Couldn't connect to DIVA backend at http://localhost:8000.</strong>
        <span>Please start your local backend server:</span>
        <code>python3 run_backend.py</code>
      `;
    } else {
      div.innerHTML = `<span>${message}</span>`;
    }
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
  }

  function showTypingIndicator() {
    removeTypingIndicator();
    const chat = document.getElementById("diva-chat-messages");
    if (!chat) return;

    const div = document.createElement("div");
    div.id = "diva-typing-indicator";
    div.className = "diva-typing-box";
    div.innerHTML = `
      <div class="diva-typing-dot"></div>
      <div class="diva-typing-dot"></div>
      <div class="diva-typing-dot"></div>
      <span>DIVA is thinking...</span>
    `;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
  }

  function removeTypingIndicator() {
    const el = document.getElementById("diva-typing-indicator");
    if (el) el.remove();
  }

  async function sendMessage(query) {
    if (isQuerying) return;
    if (!activeVideoId) {
      appendErrorBanner("Please open a YouTube video first to ask questions.");
      return;
    }

    appendUserMessage(query);
    isQuerying = true;
    showTypingIndicator();

    const savedApiKey = localStorage.getItem("diva_custom_key") || "";

    try {
      const resp = await apiFetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          video_id: activeVideoId,
          query: query,
          api_key: savedApiKey
        })
      });

      removeTypingIndicator();

      if (!resp.ok) {
        const errData = await resp.json().catch(() => ({}));
        throw new Error(errData.error || errData.detail || `Server returned ${resp.status}`);
      }

      const data = await resp.json();
      appendAssistantMessage(data.answer);
    } catch (err) {
      removeTypingIndicator();
      console.log("[DIVA] Ask Notice:", err.message);
      appendErrorBanner(err.message, err.message.includes("Failed to fetch") || err.message.includes("NetworkError"));
    } finally {
      isQuerying = false;
    }
  }

  async function initActiveTab() {
    const titleEl = document.getElementById("diva-card-title");
    const statusTextEl = document.getElementById("diva-status-text");
    const statusDotEl = document.getElementById("diva-status-dot");

    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab || !tab.url) {
        titleEl.innerText = "No active tab detected";
        statusTextEl.innerText = "Please open YouTube in a tab.";
        statusDotEl.className = "diva-status-dot error";
        return;
      }

      const vidId = getVideoId(tab.url);
      if (!vidId) {
        titleEl.innerText = "No YouTube video detected";
        statusTextEl.innerText = "Open a YouTube video to get started.";
        statusDotEl.className = "diva-status-dot error";
        return;
      }

      activeVideoId = vidId;
      const cleanTabTitle = (tab.title || "").replace(" - YouTube", "") || `Video ID: ${vidId}`;
      titleEl.innerText = cleanTabTitle;
      statusTextEl.innerText = "Indexing video transcript...";
      statusDotEl.className = "diva-status-dot indexing";

      const resp = await apiFetch("/api/init_video", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ video_id: vidId, url: tab.url })
      });

      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || "Indexing failed");
      }

      const data = await resp.json();
      titleEl.innerText = data.title || cleanTabTitle;
      statusTextEl.innerText = `${data.channel || "YouTube"} • Ready (${data.chunks_count || 0} chunks)`;
      statusDotEl.className = "diva-status-dot";

      appendAssistantMessage(`Hi! I'm **DIVA**. I have indexed **"${titleEl.innerText}"**.\n\nAsk me any question about this video!`);
    } catch (err) {
      console.log("[DIVA] Backend offline, waiting for server start: (Run: python3 run_backend.py)");
      statusTextEl.innerText = "Backend offline (Click to retry)";
      statusTextEl.style.cursor = "pointer";
      statusDotEl.className = "diva-status-dot error";
      appendErrorBanner("Backend server not responding. Please run 'python3 run_backend.py' in your terminal.", true);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const inputField = document.getElementById("diva-user-input");
    const sendBtn = document.getElementById("diva-send-btn");

    sendBtn.addEventListener("click", () => {
      const q = inputField.value.trim();
      if (q) {
        inputField.value = "";
        sendMessage(q);
      }
    });

    inputField.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        const q = inputField.value.trim();
        if (q) {
          inputField.value = "";
          sendMessage(q);
        }
      }
    });

    // Custom chip focuses input
    document.getElementById("diva-chip-custom")?.addEventListener("click", () => {
      inputField.focus();
      inputField.placeholder = "Type your custom question and press Enter...";
    });

    // Settings drawer handlers
    const settingsBtn = document.getElementById("diva-settings-btn");
    const settingsDrawer = document.getElementById("diva-settings-drawer");
    const apiKeyInput = document.getElementById("diva-api-key-input");
    const saveKeyBtn = document.getElementById("diva-save-key-btn");
    const keyHint = document.getElementById("diva-key-status-hint");

    if (apiKeyInput) {
      apiKeyInput.value = localStorage.getItem("diva_custom_key") || "";
    }

    settingsBtn?.addEventListener("click", () => {
      const isHidden = settingsDrawer.style.display === "none";
      settingsDrawer.style.display = isHidden ? "flex" : "none";
      if (isHidden) apiKeyInput?.focus();
    });

    saveKeyBtn?.addEventListener("click", async () => {
      const key = apiKeyInput.value.trim();
      if (!key) return;
      localStorage.setItem("diva_custom_key", key);
      try {
        const resp = await apiFetch("/api/set_api_key", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ api_key: key })
        });
        if (resp.ok) {
          keyHint.innerText = "✓ Custom API Key updated & saved!";
          keyHint.style.color = "#10b981";
          setTimeout(() => { settingsDrawer.style.display = "none"; }, 1500);
        } else {
          keyHint.innerText = "Error saving key.";
          keyHint.style.color = "#ef4444";
        }
      } catch (e) {
        keyHint.innerText = "Saved locally for extension.";
        keyHint.style.color = "#10b981";
      }
    });

    // Click on status text to retry connecting
    document.getElementById("diva-status-text")?.addEventListener("click", () => {
      initActiveTab();
    });

    document.querySelectorAll(".diva-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const query = chip.getAttribute("data-query");
        if (query) sendMessage(query);
      });
    });

    initActiveTab();
  });
})();

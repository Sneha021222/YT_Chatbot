// DIVA - YouTube AI Assistant Content Script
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
  let isPanelOpen = false;
  let isIndexing = false;
  let isQuerying = false;

  // Extract 11-char YouTube ID from URL
  function getVideoId(url) {
    if (!url) return null;
    const match = url.match(/(?:v=|\/embed\/|\/v\/|youtu\.be\/|\/shorts\/|^)([0-9A-Za-z_-]{11})(?:[&?\/]|$)/);
    return match ? match[1] : null;
  }

  // Basic Markdown Formatter for Assistant Responses
  function formatMarkdown(text) {
    if (!text) return "";
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    // Bold **text**
    html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");

    // Bullet points (* or -)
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

  // Inject UI Components into YouTube
  function injectDIVA() {
    if (document.getElementById("diva-panel-root")) return;

    // 1. Floating Launcher Button
    const launcher = document.createElement("div");
    launcher.id = "diva-launcher-btn";
    launcher.innerHTML = `
      <div class="diva-badge-icon">D</div>
      <span>DIVA AI</span>
    `;
    launcher.addEventListener("click", togglePanel);
    document.body.appendChild(launcher);

    // 2. Main Chat Panel (Upper Right Corner of YouTube)
    const panel = document.createElement("div");
    panel.id = "diva-panel-root";
    panel.style.display = "none";
    panel.innerHTML = `
      <!-- Header -->
      <div class="diva-header">
        <div class="diva-header-left">
          <div class="diva-logo-box">D</div>
          <div class="diva-header-info">
            <span class="diva-header-title">DIVA</span>
            <span class="diva-header-subtitle">Your YouTube AI companion</span>
          </div>
        </div>
        <div class="diva-header-actions">
          <button class="diva-icon-btn" id="diva-settings-btn" title="API Key Settings">⚙️</button>
          <button class="diva-icon-btn" id="diva-close-btn" title="Close Panel">✕</button>
        </div>
      </div>

      <!-- Settings Drawer for Custom API Key -->
      <div class="diva-settings-drawer" id="diva-settings-drawer" style="display: none;">
        <div class="diva-settings-title">Google Gemini API Key</div>
        <div class="diva-settings-row">
          <input type="password" id="diva-api-key-input" placeholder="Paste Gemini Key (AIzaSy...)" class="diva-settings-input" />
          <button id="diva-save-key-btn" class="diva-save-key-btn">Save</button>
        </div>
        <span class="diva-settings-hint" id="diva-key-status-hint">Optional: Change key if free quota runs out</span>
      </div>

      <!-- Current Video Card (Auto-detected, No manual load button) -->
      <div class="diva-video-card">
        <div class="diva-video-card-header">CURRENT VIDEO</div>
        <div class="diva-video-content">
          <div class="diva-video-icon-box">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
              <polygon points="5 3 19 12 5 21 5 3"></polygon>
            </svg>
          </div>
          <div class="diva-video-details">
            <span class="diva-video-title" id="diva-card-title">Detecting video...</span>
            <span class="diva-video-status" id="diva-card-status">
              <span class="diva-status-dot indexing" id="diva-status-dot"></span>
              <span id="diva-status-text">Checking status...</span>
            </span>
          </div>
        </div>
      </div>

      <!-- Quick Action Chips -->
      <div class="diva-chips-container">
        <button class="diva-chip" data-query="Can you summarize the key takeaways and main lessons discussed in this video?">⚡ Summarize video</button>
        <button class="diva-chip" data-query="What are the main topics and key points in this video?">📌 Key Takeaways</button>
        <button class="diva-chip" data-query="Iss video me kya sikhaya gaya hai aur main points kya hain?">🗣️ Explain in Hinglish</button>
        <button class="diva-chip" id="diva-chip-custom" title="Focus input to type your own question">✍️ Ask custom question</button>
      </div>

      <!-- Chat Messages Scroll Area -->
      <div class="diva-chat-area" id="diva-chat-messages">
        <!-- Messages appended dynamically -->
      </div>

      <!-- Bottom Input Field -->
      <div class="diva-input-wrapper">
        <div class="diva-input-box">
          <input type="text" class="diva-input-field" id="diva-user-input" placeholder="Ask any question about this video..." autocomplete="off" />
          <button class="diva-send-btn" id="diva-send-btn" title="Send Question">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <line x1="22" y1="2" x2="11" y2="13"></line>
              <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
            </svg>
          </button>
        </div>
      </div>
    `;

    document.body.appendChild(panel);

    // Stop YouTube keyboard shortcuts (space, f, k, m, t, 0-9, j, l, /) from hijacking typing
    const stopBubble = (e) => {
      e.stopPropagation();
      e.stopImmediatePropagation();
    };

    // Event Listeners
    document.getElementById("diva-close-btn").addEventListener("click", togglePanel);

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
      stopBubble(e);
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        const q = inputField.value.trim();
        if (q) {
          inputField.value = "";
          sendMessage(q);
        }
      }
    });
    inputField.addEventListener("keyup", stopBubble);
    inputField.addEventListener("keypress", stopBubble);

    panel.addEventListener("keydown", (e) => {
      if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") {
        stopBubble(e);
      }
    });
    panel.addEventListener("keyup", (e) => {
      if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") {
        stopBubble(e);
      }
    });
    panel.addEventListener("keypress", (e) => {
      if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") {
        stopBubble(e);
      }
    });

    // Quick chips click handlers
    document.querySelectorAll(".diva-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const query = chip.getAttribute("data-query");
        if (query) sendMessage(query);
      });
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

    apiKeyInput?.addEventListener("keydown", stopBubble);
    apiKeyInput?.addEventListener("keyup", stopBubble);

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

    // Click status text to retry indexing
    document.getElementById("diva-status-text")?.addEventListener("click", () => {
      checkVideoChange(true);
    });

    // Make panel draggable by its header so user can move it anywhere
    const headerEl = panel.querySelector(".diva-header");
    if (headerEl) {
      let isDragging = false;
      let startX = 0, startY = 0;
      let initLeft = 0, initTop = 0;

      headerEl.addEventListener("mousedown", (e) => {
        if (e.target.closest("button") || e.target.closest("input")) return;
        isDragging = true;
        const rect = panel.getBoundingClientRect();
        startX = e.clientX;
        startY = e.clientY;
        initLeft = rect.left;
        initTop = rect.top;

        panel.style.setProperty("right", "auto", "important");
        panel.style.setProperty("bottom", "auto", "important");
        panel.style.setProperty("left", initLeft + "px", "important");
        panel.style.setProperty("top", initTop + "px", "important");

        function onMouseMove(moveEvent) {
          if (!isDragging) return;
          const dx = moveEvent.clientX - startX;
          const dy = moveEvent.clientY - startY;
          const maxLeft = window.innerWidth - rect.width - 8;
          const maxTop = window.innerHeight - rect.height - 8;
          const newLeft = Math.max(8, Math.min(maxLeft, initLeft + dx));
          const newTop = Math.max(8, Math.min(maxTop, initTop + dy));
          panel.style.setProperty("left", newLeft + "px", "important");
          panel.style.setProperty("top", newTop + "px", "important");
        }

        function onMouseUp() {
          isDragging = false;
          window.removeEventListener("mousemove", onMouseMove);
          window.removeEventListener("mouseup", onMouseUp);
        }

        window.addEventListener("mousemove", onMouseMove);
        window.addEventListener("mouseup", onMouseUp);
      });
    }

    // Check current video
    checkVideoChange();
  }

  function togglePanel() {
    const panel = document.getElementById("diva-panel-root");
    const launcher = document.getElementById("diva-launcher-btn");
    if (!panel) return;
    isPanelOpen = !isPanelOpen;
    panel.style.display = isPanelOpen ? "flex" : "none";
    if (launcher) {
      launcher.style.display = isPanelOpen ? "none" : "flex";
    }
    if (isPanelOpen) {
      document.getElementById("diva-user-input")?.focus();
      checkVideoChange();
    }
  }

  // Keyboard shortcut Alt + D to toggle panel
  document.addEventListener("keydown", (e) => {
    if (e.altKey && (e.key === "d" || e.key === "D")) {
      e.preventDefault();
      togglePanel();
    }
  });

  // Append user message bubble (matches user's screenshot YOU bubble)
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

  // Append assistant message bubble (matches DIVA bubble with formatted markdown)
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

  // Append offline/error banner (matches user's screenshot error card)
  function appendErrorBanner(message, isBackendError = false) {
    const chat = document.getElementById("diva-chat-messages");
    if (!chat) return;

    const div = document.createElement("div");
    div.className = "diva-banner-error";
    if (isBackendError) {
      div.innerHTML = `
        <strong>Couldn't get an answer: Failed to connect to DIVA backend.</strong>
        <span>Please make sure your local backend server is running:</span>
        <code>python3 run_backend.py</code>
        <button class="diva-retry-btn" id="diva-reconnect-btn">Retry Connection</button>
      `;
      div.querySelector("#diva-reconnect-btn")?.addEventListener("click", () => {
        div.remove();
        checkVideoChange(true);
      });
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
      <span>DIVA is analyzing...</span>
    `;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
  }

  function removeTypingIndicator() {
    const el = document.getElementById("diva-typing-indicator");
    if (el) el.remove();
  }

  // Send Question to Backend
  async function sendMessage(query) {
    if (isQuerying) return;
    if (!activeVideoId) {
      activeVideoId = getVideoId(window.location.href);
    }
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

  // Automatic Video Detection & Indexing
  async function checkVideoChange(forceReindex = false) {
    const currentUrl = window.location.href;
    const vidId = getVideoId(currentUrl);

    const titleEl = document.getElementById("diva-card-title");
    const statusTextEl = document.getElementById("diva-status-text");
    const statusDotEl = document.getElementById("diva-status-dot");

    if (!titleEl || !statusTextEl || !statusDotEl) return;

    if (!vidId) {
      activeVideoId = null;
      titleEl.innerText = "No YouTube video detected";
      statusTextEl.innerText = "Open a YouTube video to get started.";
      statusDotEl.className = "diva-status-dot error";
      return;
    }

    if (vidId === activeVideoId && !forceReindex) return;

    activeVideoId = vidId;

    // Grab live title from YouTube DOM if available
    let ytDomTitle = document.querySelector("h1.ytd-watch-metadata yt-formatted-string")?.innerText ||
                     document.querySelector("#title h1")?.innerText ||
                     document.title.replace(" - YouTube", "") ||
                     `Video ID: ${vidId}`;

    titleEl.innerText = ytDomTitle;
    statusTextEl.innerText = "Initializing & indexing transcript...";
    statusDotEl.className = "diva-status-dot indexing";

    isIndexing = true;

    try {
      const resp = await apiFetch("/api/init_video", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ video_id: vidId, url: currentUrl })
      });

      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || "Indexing failed");
      }

      const data = await resp.json();
      titleEl.innerText = data.title || ytDomTitle;
      statusTextEl.innerText = `${data.channel || "YouTube"} • Ready (${data.chunks_count || 0} chunks)`;
      statusDotEl.className = "diva-status-dot";

      // Welcome prompt in chat
      const chat = document.getElementById("diva-chat-messages");
      if (chat && chat.children.length === 0) {
        appendAssistantMessage(`Hi! I'm **DIVA**. I have loaded and indexed **"${titleEl.innerText}"**.\n\nAsk me anything about this video in English, Hindi, or Hinglish!`);
      }
    } catch (err) {
      console.log("[DIVA] Backend offline, waiting for server start: (Run: python3 run_backend.py)");
      statusTextEl.innerText = "Backend offline (Click to retry)";
      statusTextEl.style.cursor = "pointer";
      statusDotEl.className = "diva-status-dot error";
      appendErrorBanner("Backend server not responding.", true);
    } finally {
      isIndexing = false;
    }
  }

  // Listen to YouTube Single Page App (SPA) navigations
  window.addEventListener("yt-navigate-finish", () => checkVideoChange());
  window.addEventListener("popstate", () => checkVideoChange());

  // Polling fallback for dynamic title updates
  setInterval(() => {
    const vidId = getVideoId(window.location.href);
    if (vidId && vidId !== activeVideoId) {
      checkVideoChange();
    }
  }, 1200);

  // Initialize once DOM is ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", injectDIVA);
  } else {
    injectDIVA();
  }
})();

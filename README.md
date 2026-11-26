# 🌟 DIVA – YouTube AI Assistant (Chrome Extension & Backend)

DIVA is your intelligent YouTube AI Companion. It injects a floating assistant into the **upper right corner of YouTube**, automatically detects the currently playing video, indexes its transcript/content, and lets you chat, summarize, and ask questions in **English, Hindi, and Hinglish**!

---

## 📁 Project Structure

```
UTube chat/
├── backend/
│   ├── server.py              # Zero-dependency HTTP RAG server (FAISS + Gemini + yt-dlp)
│   └── requirements.txt       # Backend dependencies
├── extension/                 # 👈 LOAD THIS FOLDER IN CHROME
│   ├── manifest.json          # Chrome Manifest V3
│   ├── content.js             # In-page UI (Upper right corner of YouTube)
│   ├── content.css            # Sleek DIVA theme & animations
│   ├── icons/                 # Generated 16x16, 48x48, 128x128 icons
│   └── popup/                 # Toolbar popup (popup.html, popup.js)
├── run_backend.py             # One-click Python backend launcher
├── start_server.sh            # One-click Shell launcher
├── diva-extension.zip         # Pre-packaged Chrome extension archive
└── UTube (2).ipynb            # Original Jupyter Notebook (retained)
```

---

## 🚀 Quick Start Guide (Step-by-Step)

### Step 1: Start the Local Backend Server

The backend runs the LangChain RAG pipeline, FAISS vector store, and Gemini model.

In your terminal, navigate to the folder and run:
```bash
python3 run_backend.py
```
*(Or `./start_server.sh`)*

You will see:
```
🚀 Starting DIVA YouTube AI Assistant Backend Server on http://localhost:8000...
```

---

### Step 2: Upload the Extension to Google Chrome

1. Open **Google Chrome**.
2. In the URL address bar, enter:
   ```
   chrome://extensions
   ```
3. In the top-right corner, turn **ON** the **Developer mode** toggle.
4. Click the **Load unpacked** button (top-left).
5. Select the **`extension`** folder:
   `/home/sneha/Desktop/UTube chat/extension`
6. You will see **DIVA - YouTube AI Assistant** appear in your extension list! 🎉

---

### Step 3: Open YouTube and Chat!

1. Open any video on [YouTube](https://www.youtube.com).
2. Look at the **upper right corner** of the page — you will see the floating **DIVA AI** launcher button!
3. Click it (or press **Alt + D**):
   - The currently playing video is **automatically detected**.
   - The transcript is **automatically indexed**.
   - No manual URL input or "Load" button needed!
4. Click any quick chip like **⚡ Summarize video** or ask any question:
   - *"What is the outcome from this video?"*
   - *"Iss video me kya sikhaya gaya hai?"*
   - *"Key takeaways in 3 bullet points"*

---

## ✨ Features

- **No Manual Load Button**: Automatically syncs with whichever video is playing or opened via YouTube recommendations.
- **Multilingual Support**: Responds in English, pure Hindi, or natural Romanized Hinglish based on your question.
- **Robust Subtitle Handling**: Multi-client Android/iOS emulation to bypass YouTube datacenter rate limits.
- **In-Page Overlay & Toolbar Popup**: Chat directly inside the YouTube webpage or via the Chrome toolbar icon.
- **Draggable Floating UI**: Easily drag and reposition the chat widget anywhere on your screen.

---

## 🔑 Environment & API Key Setup (Optional)

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Add your Google Gemini API key:
   ```env
   GOOGLE_API_KEY=your_gemini_api_key_here
   ```
   *(You can get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey).)*
3. Alternatively, you can paste and save your API key directly inside the extension UI by clicking the **⚙️** icon in the DIVA header!

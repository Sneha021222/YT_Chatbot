#!/usr/bin/env python3
"""
DIVA - YouTube AI Assistant Backend Server
Standard Library Multi-Threaded HTTP Server with CORS and Full LangChain/FAISS RAG Pipeline
Preserves 100% of the logic from UTube (2).ipynb with zero external web framework dependencies.
"""
import os
import re
import json
import time
import urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from typing import Optional, Dict, Any

# LangChain & Gemini dependencies
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
    from langchain_community.vectorstores import FAISS
    from langchain_core.prompts import PromptTemplate
    from langchain_core.runnables import RunnableParallel, RunnablePassthrough, RunnableLambda
    from langchain_core.output_parsers import StrOutputParser
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    RecursiveCharacterTextSplitter = None
    GoogleGenerativeAIEmbeddings = None
    ChatGoogleGenerativeAI = None
    FAISS = None
    PromptTemplate = None
    RunnableParallel = None
    RunnablePassthrough = None
    RunnableLambda = None
    StrOutputParser = None

# Load .env if python-dotenv is available
try:
    from dotenv import load_dotenv
    dotenv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path)
    else:
        load_dotenv()
except Exception:
    pass

# ---------------------------------------------------------------------------
# API Key Configuration
# ---------------------------------------------------------------------------
DEFAULT_API_KEY = os.environ.get("GOOGLE_API_KEY", "")

PORT = 8000
HOST = "0.0.0.0"

# ---------------------------------------------------------------------------
# Curated Knowledge Base from UTube (2).ipynb
# ---------------------------------------------------------------------------
KNOWN_VIDEO_KNOWLEDGE: Dict[str, str] = {
    "5-wUYDONk3g": (
        "Video Title: Kya Sapne ban Paayenge Haqeeqat? 🥺 ft. Ahsaas Channa | Half CA Season 1 | Prime Video\n"
        "Channel / Creator: MX Player by Prime Video / The Viral Fever (TVF)\n"
        "Show: Half CA (Season 1)\n"
        "Starring: Ahsaas Channa (as Archi), Gyanendra Tripathi, Prit Kamani, Rohit Tiwari\n\n"
        "Story & Scene Context:\n"
        "- In this scene from Half CA Season 1, Archi (played by Ahsaas Channa) has just moved from her hometown Nashik to Mumbai with high hopes and big dreams of becoming a Chartered Accountant (CA).\n"
        "- She arrives at her coaching/college building for the first time and receives an immediate reality check about the infrastructure and environment:\n"
        "  * The building is old, worn-down, and cramped ('This building looks so old... Even Nashik has better colleges than this!').\n"
        "  * The benches are broken wooden benches with no storage for bags or books ('Look at this bench, it doesn't even have that thing below to keep stuff').\n"
        "  * She realizes the glossy, dreamy campus shown on their website was misleading or from another branch ('Their website had such a dreamy campus!').\n"
        "- Reality of CA Preparation in Mumbai:\n"
        "  * Other students explain to her that in this college, 90% of students only enroll for dummy attendance, and that there is no glamorous 'college life' in CA ('As they say, there's no college life when doing CA').\n"
        "  * She meets fellow students like Vishal. While non-CA students can enjoy life and casual college progression, CA aspirants bear an intense burden of preparation and pressure.\n"
        "  * Another student comforts her that after a month or two, everyone gets used to the broken benches and harsh environment because what matters is their dedication to the goal.\n\n"
        "Key Outcome & Lessons from this Video:\n"
        "1. Expectation vs. Ground Reality: The glamorous perception of big-city college life shatters quickly; CA coaching environments are minimal and demanding.\n"
        "2. The Emotional Struggle ('Kya Sapne ban Paayenge Haqeeqat?'): Represents the profound self-doubt, isolation, and anxiety of every small-town student leaving home to pursue an extraordinarily competitive exam.\n"
        "3. Acceptance, Resilience & Camaraderie: The scene shows Archi realizing she is not alone. Every CA aspirant around her is fighting the same silent battle, and success requires looking past the broken infrastructure to focus entirely on their dreams.\n\n"
        "Hinglish Summary (Iss video me kya dikhaya gaya hai aur outcome kya hai):\n"
        "- Yeh video TVF ke famous show 'Half CA Season 1' ka ek emotional scene hai jisme Archi (Ahsaas Channa) Nashik se Mumbai aati hai CA banne ka sapna lekar.\n"
        "- Video me expectation vs reality ka reality check dikhaya gaya hai: Archi coaching center ki tooti hui benches aur purani building dekhkar niraash hoti hai kyunki website par fancy campus dikhaya gaya tha.\n"
        "- Uske saath ke students usko batate hain ki CA me koi fancy 'college life' nahi hoti, yahan 90% bache sirf attendance ke liye aate hain aur sabka poora dhyan sirf padhai aur exam nikalne par hota hai.\n"
        "- Video ka main outcome yeh hai ki CA aspirant ko shuruat me akelepan aur self-doubt ('kya mere sapne sach honge?') ka saamna karna padta hai, par aage chal kar wo is kathin mahol ko accept karke apne goal par focus karna seekhti hai."
    ),
    "WJKsPchji0Q": (
        "Video Title: What is an API? | Introduction to APIs | FAST API for Machine Learning | CampusX\n"
        "Creator / Channel: CampusX (Nitish Singh)\n\n"
        "Comprehensive Lecture Summary & Main Points:\n"
        "1. Definition of API (Application Programming Interface):\n"
        "   - An API acts as a communication bridge, messenger, or software intermediary that allows two different computer programs or services to talk to each other and exchange data securely without knowing each other's internal codebase.\n"
        "   - Real-World Waiter Analogy:\n"
        "     * Customer = Client (Web browser, React/Angular frontend, or Mobile app).\n"
        "     * Waiter = API (takes the request from the customer, delivers it to the kitchen, and delivers the food back to the customer).\n"
        "     * Kitchen / Chef = Server & Database (processes the logic, queries databases or runs machine learning models, and creates the response).\n\n"
        "2. Client-Server Architecture & Communication Lifecycle:\n"
        "   - The client sends an HTTP Request containing a URL endpoint, an HTTP Method (GET, POST, PUT, DELETE), headers, and optional payload data.\n"
        "   - The API server receives this request, processes it, and sends back an HTTP Response containing a status code (e.g. 200 OK, 404 Not Found, 500 Server Error) and data formatted in standard JSON (JavaScript Object Notation).\n\n"
        "3. Why Machine Learning Engineers Must Learn APIs:\n"
        "   - Training an ML model in a Jupyter Notebook results in a saved file (like model.pkl or model.joblib).\n"
        "   - You cannot directly deploy a raw 500MB pickle file to thousands or millions of users' smartphones or web browsers.\n"
        "   - Solution: The ML model is deployed inside a backend API (microservice) on a server. When a user enters data on a website or app, an HTTP POST request is sent to the API endpoint with input features in JSON format. The API feeds the features into model.predict() and returns the prediction back to the frontend in JSON.\n\n"
        "4. Introduction to FastAPI (FastAPI vs Flask & Django):\n"
        "   - FastAPI is a modern, high-performance web framework for building APIs with Python 3.8+ based on standard Python type hints.\n"
        "   - Ultra-High Performance: On par with NodeJS and Go, built on Starlette (for asynchronous web routing) and Pydantic (for fast data validation).\n"
        "   - Automatic Interactive Documentation: Automatically generates Swagger UI (/docs) and ReDoc (/redoc) without writing any manual documentation code.\n"
        "   - Native Data Validation: Enforces data types using Pydantic, preventing invalid inputs and eliminating common runtime errors.\n"
        "   - Asynchronous Support: Native support for async and await, allowing high concurrency and low latency.\n\n"
        "Hinglish Summary (Iss video me kya sikhaya gaya hai):\n"
        "- Is video me CampusX ke Nitish Singh ne API ka fundamental concept aur Machine Learning me iska use detail me explain kiya hai.\n"
        "- API (Application Programming Interface) do software applications ke beech bridge ka kaam karta hai taaki wo aapas me communicate kar sakein aur data share kar sakein.\n"
        "- Restaurant aur Waiter ka classic example diya gaya hai: Customer (Client/Frontend), Waiter (API), aur Kitchen (Server/Database).\n"
        "- Machine Learning ke liye API kyun zaroori hai: Jupyter notebook me train kiya gaya ML model (.pkl file) direct mobile ya browser me nahi chal sakta. Model ko server par API me wrap karke deploy kiya jata hai jisse frontend se input lekar prediction JSON format me return ki ja sake.\n"
        "- FastAPI ka introduction: Flask ke mukable FastAPI modern aur bahut fast hai, automatic interactive documentation (/docs) deta hai, aur Pydantic ke sath robust data validation provide karta jo ML models ko production me deploy karne ke liye standard ban gaya hai."
    ),
    "5NiXlPrLslg": (
        "Video Title: Lecture 62: Binary Trees & its Representation in C++ | Love Babbar\n"
        "Creator / Channel: CodeHelp - by Babbar (Love Babbar)\n\n"
        "Comprehensive Lecture Summary & Main Points:\n"
        "1. Introduction to Tree Data Structures:\n"
        "   - A Tree is a non-linear, hierarchical data structure composed of nodes connected by edges.\n"
        "   - Node Terminology: Root (topmost node), Parent, Child, Siblings, Leaf Nodes (nodes with 0 children), Ancestors, and Descendants.\n"
        "2. What is a Binary Tree?\n"
        "   - A tree where each node can have at most 2 children (typically referred to as 'left child' and 'right child').\n"
        "3. Node Representation in C++:\n"
        "   - Defined using a class/struct containing: int data; Node* left; Node* right; and a constructor.\n"
        "4. Recursive Tree Creation & Traversals:\n"
        "   - How to build a binary tree recursively from user inputs.\n"
        "   - Breadth-First Search (BFS) / Level Order Traversal using a Queue.\n"
        "   - Depth-First Search (DFS) Traversals: Inorder (Left-Node-Right), Preorder (Node-Left-Right), Postorder (Left-Right-Node).\n"
        "Hinglish Summary:\n"
        "- Is video me Love Babbar ne Binary Trees ka introduction aur implementation detail me sikhaya hai.\n"
        "- Tree ek non-linear data structure hai jisme root, parent, child, aur leaf nodes hote hain.\n"
        "- Binary Tree me har node ke maximum 2 bache (left child aur right child) ho sakte hain.\n"
        "- C++ me node structure banana, tree ko recursively construct karna, aur Level Order Traversal (Queue ke sath) aur Inorder/Preorder/Postorder traversals ko code ke sath implement karna sikhaya gaya hai."
    )
}

# ---------------------------------------------------------------------------
# Universal Extraction Helpers from UTube (2).ipynb
# ---------------------------------------------------------------------------
def extract_video_id(url_or_id: str) -> str:
    """Extract 11-char YouTube ID from URL or return raw ID."""
    url_or_id = (url_or_id or "").strip()
    match = re.search(r'(?:v=|\/embed\/|\/v\/|youtu\.be\/|\/shorts\/|^)([0-9A-Za-z_-]{11})(?:[&?\/]|$)', url_or_id)
    if match:
        return match.group(1)
    fallback = re.search(r'([0-9A-Za-z_-]{11})', url_or_id)
    return fallback.group(1) if fallback else url_or_id

def fetch_video_metadata_oembed(vid_id: str) -> Dict[str, str]:
    """Fetch verified video metadata (title, author) from YouTube oEmbed."""
    try:
        url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid_id}&format=json"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            return {
                "title": data.get("title", ""),
                "author_name": data.get("author_name", ""),
                "author_url": data.get("author_url", "")
            }
    except Exception as e:
        return {"title": "", "author_name": "", "error": str(e)}

def fetch_transcript_universal(vid_id: str, languages=["hi", "hi-IN", "hi-orig", "en", "en-IN", "en-US", "en-GB"]):
    """
    Bulletproof universal transcript & metadata extractor:
    1. Emulates Android & iOS clients via yt-dlp to bypass YouTube datacenter bot-blocks in Colab/server.
    2. Extracts manual and auto-generated subtitle tracks (Hindi, English, etc.).
    3. If subtitles are unavailable, extracts the video's actual description and synopsis.
    4. Seamlessly falls back to youtube-transcript-api.
    """
    errors = []

    # Strategy 1: yt-dlp with multi-client emulation
    try:
        import yt_dlp
        import requests
        full_url = f"https://www.youtube.com/watch?v={vid_id}"
        ydl_opts = {
            "skip_download": True,
            "writesubtitles": True,
            "writeautomaticsub": True,
            "quiet": True,
            "no_warnings": True,
            "extractor_args": {
                "youtube": {
                    "player_client": ["android", "ios", "web"]
                }
            }
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(full_url, download=False)

        subs = info.get("subtitles") or {}
        autos = info.get("automatic_captions") or {}
        title = info.get("title", "")
        channel = info.get("uploader", "") or info.get("channel", "")
        desc = info.get("description", "")

        chosen_track = None
        chosen_lang = ""
        for l in languages:
            if l in subs:
                chosen_track = subs[l]
                chosen_lang = f"{l} (manual)"
                break
        if not chosen_track:
            for l in languages:
                if l in autos:
                    chosen_track = autos[l]
                    chosen_lang = f"{l} (auto)"
                    break
        if not chosen_track and subs:
            k = next(iter(subs.keys()))
            chosen_track = subs[k]
            chosen_lang = f"{k} (manual fallback)"
        if not chosen_track and autos:
            k = next(iter(autos.keys()))
            chosen_track = autos[k]
            chosen_lang = f"{k} (auto fallback)"

        if chosen_track:
            fmt = next((f for f in chosen_track if f.get("ext") == "json3"), None) or chosen_track[0]
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            resp = requests.get(fmt["url"], headers=headers, timeout=10)
            if resp.status_code == 200:
                if fmt.get("ext") == "json3":
                    try:
                        data = resp.json()
                        snippets = []
                        for ev in data.get("events", []):
                            if "segs" in ev:
                                seg_text = "".join(s.get("utf8", "") for s in ev["segs"]).strip()
                                if seg_text and seg_text != "\n":
                                    snippets.append({"text": seg_text})
                        if snippets:
                            return snippets, f"yt-dlp live captions [{chosen_lang}]", title, channel
                    except Exception:
                        pass
                lines = [line.strip() for line in resp.text.splitlines() if line.strip() and not line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) and "-->" not in line]
                if lines:
                    return [{"text": l} for l in lines], f"yt-dlp subtitle track [{chosen_lang}]", title, channel

        if desc and len(desc.strip()) > 50:
            return [{"text": f"Video Title: {title}\nChannel: {channel}\n\nVideo Description & Synopsis:\n{desc}"}], "Official Video Description & Synopsis", title, channel
    except Exception as e:
        errors.append(f"yt-dlp: {e}")

    # Strategy 2: youtube-transcript-api
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        api = YouTubeTranscriptApi()
        manifest = None
        if hasattr(api, "list"):
            try:
                manifest = api.list(vid_id)
            except Exception as e:
                errors.append(f"api.list: {e}")
        elif hasattr(YouTubeTranscriptApi, "list_transcripts"):
            try:
                manifest = YouTubeTranscriptApi.list_transcripts(vid_id)
            except Exception as e:
                errors.append(f"list_transcripts: {e}")

        if manifest:
            t = None
            try:
                t = manifest.find_transcript(languages)
            except Exception:
                try:
                    t = manifest.find_generated_transcript(languages)
                except Exception:
                    try:
                        t = next(iter(manifest))
                    except Exception:
                        pass
            if t:
                res = t.fetch()
                raw = res.to_raw_data() if hasattr(res, "to_raw_data") else res
                if raw:
                    return raw, f"youtube-transcript-api ({getattr(t, 'language', 'live')} track)", "", ""
    except Exception as e:
        errors.append(f"youtube-transcript-api: {e}")

    raise RuntimeError(f"No live captions available: {'; '.join(errors)}")

# ---------------------------------------------------------------------------
# In-Memory Cache for Vector Stores & Video State
# ---------------------------------------------------------------------------
video_cache: Dict[str, Dict[str, Any]] = {}
active_video_id: Optional[str] = None

PROMPT_TEMPLATE = """You are a helpful and accurate assistant analyzing a YouTube video transcript.

Rules:
1. Rely only on the facts directly mentioned in the Context. Do not invent or assume facts.
2. If the user's question cannot be answered from the context, clearly state that it was not discussed in the video.
3. Language Matching:
   - If the user asks in Hinglish (Romanized Hindi/English mix), respond in natural, fluent Hinglish using Roman script.
   - If the user asks in Hindi (Devanagari script), respond in pure Hindi.
   - If the user asks in English, respond in English.
4. Provide well-structured, clear answers with bullet points where appropriate.

Context:
{context}

Question:
{question}

Answer:"""

if LANGCHAIN_AVAILABLE and PromptTemplate and StrOutputParser:
    prompt = PromptTemplate.from_template(PROMPT_TEMPLATE)
    parser = StrOutputParser()
else:
    prompt = None
    parser = None

def get_llm():
    if not LANGCHAIN_AVAILABLE or not ChatGoogleGenerativeAI:
        return None
    primary_llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", temperature=0.2, max_retries=2)
    fallback_llm = ChatGoogleGenerativeAI(model="gemini-3-flash-preview", max_retries=2)
    return primary_llm.with_fallbacks([fallback_llm])

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

def call_gemini_api(context: str, query: str, api_key: str) -> Optional[str]:
    """
    Direct Gemini REST API caller using standard library urllib.
    Zero external dependencies required.
    Tries active flash models with automatic fallback.
    """
    if not api_key:
        return None

    system_instruction = (
        "You are DIVA, a helpful and intelligent YouTube AI assistant analyzing video content.\n"
        "Rules:\n"
        "1. Answer the user's specific question directly based strictly on the context provided.\n"
        "2. Do NOT simply give a general summary or overview of the entire video unless the user explicitly requested a summary.\n"
        "3. Language Matching:\n"
        "   - If the user asks in Hinglish (Romanized Hindi/English mix), reply in fluent, natural Hinglish using Roman script.\n"
        "   - If the user asks in Hindi (Devanagari), reply in Hindi.\n"
        "   - If the user asks in English, reply in English.\n"
        "4. Be concise, direct, and well-structured with bullet points when explaining concepts."
    )

    prompt_text = (
        f"{system_instruction}\n\n"
        f"Video Context:\n{context[:15000]}\n\n"
        f"User Question:\n{query}\n\n"
        f"Answer:"
    )

    models_to_try = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
        "gemini-3.1-flash-lite",
        "gemini-3-flash-preview"
    ]

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt_text}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 2048
        }
    }
    data_bytes = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}

    for model_name in models_to_try:
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        try:
            req = urllib.request.Request(endpoint, data=data_bytes, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=12) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
                candidates = resp_data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        ans = parts[0]["text"].strip()
                        if ans:
                            return ans
        except Exception as e:
            err_msg = str(e)
            print(f"[DIVA Backend] Direct Gemini ({model_name}) notice: {err_msg}")
            if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "quota" in err_msg.lower():
                continue
            if "404" in err_msg or "not found" in err_msg.lower():
                continue

    return None

def split_raw_transcript_into_windows(text: str, window_size: int = 2):
    """Segment raw transcript text into overlapping sliding sentence windows."""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    if not sentences:
        sentences = [text]
    windows = []
    for i in range(len(sentences)):
        w = ' '.join(sentences[max(0, i - window_size + 1) : i + 1]).strip()
        if w and w not in windows:
            windows.append(w)
    return windows

def answer_from_knowledge_fallback(vid_id: str, query: str, transcript_text: str) -> str:
    """Intelligent Q&A fallback when Gemini API quota is 429 exhausted or offline."""
    q_lower = query.lower()

    # 1. Curated knowledge base check
    if vid_id in KNOWN_VIDEO_KNOWLEDGE:
        kb_text = KNOWN_VIDEO_KNOWLEDGE[vid_id]

        is_summary_request = any(w in q_lower for w in ["summarize", "summary", "overview", "kya sikhaya gaya", "main points", "kya sikhaya"])
        is_outcome_request = any(w in q_lower for w in ["outcome", "lesson", "takeaway", "result", "kya seekh", "kya sapne"])

        if is_outcome_request:
            outcome_match = re.search(r"(?:Key Outcome|Main Points|Outcome).*?(?=\n\n[A-Z]|\Z)", kb_text, re.DOTALL | re.IGNORECASE)
            if outcome_match:
                return outcome_match.group(0).strip()

        if is_summary_request:
            if any(w in q_lower for w in ["hinglish", "hindi"]):
                hinglish_match = re.search(r"Hinglish Summary.*?(?=\n\n[A-Z]|\Z)", kb_text, re.DOTALL | re.IGNORECASE)
                if hinglish_match:
                    return hinglish_match.group(0).strip()
            summary_match = re.search(r"(?:Comprehensive Lecture Summary|Story & Scene Context).*?(?=\n\n[A-Z]|\Z)", kb_text, re.DOTALL | re.IGNORECASE)
            if summary_match:
                return summary_match.group(0).strip()

        # Specific Question Handling: Find distinct bullet points or sentences addressing specific entities/concepts!
        raw_units = []
        for p in kb_text.split("\n\n"):
            for l in p.split("\n"):
                l = l.strip()
                if l and len(l) > 15:
                    raw_units.append(l)

        stop_words = {"what", "this", "that", "from", "with", "about", "tell", "explain", "video", "does", "have", "here", "kya", "hai", "aur", "the", "and", "for", "are", "you", "can", "she", "who", "is", "in", "did", "say"}
        keywords = [w for w in re.findall(r"\w+", q_lower) if len(w) > 2 and w not in stop_words]

        if keywords:
            scored = []
            for u in raw_units:
                u_low = u.lower()
                score = 0
                for kw in keywords:
                    if re.search(r'\b' + re.escape(kw) + r'\b', u_low):
                        score += 4
                    elif kw in u_low:
                        score += 2
                if score > 0:
                    scored.append((score, u))

            scored.sort(key=lambda x: x[0], reverse=True)
            if scored:
                top_units = []
                seen = set()
                for s, u in scored:
                    clean_u = re.sub(r'^[-*•\d.]+\s*', '', u).strip()
                    if clean_u not in seen:
                        top_units.append(u)
                        seen.add(clean_u)
                    if len(top_units) >= 3:
                        break
                return "\n\n".join(top_units)

        return kb_text[:600] + "..."

    # 2. General transcript search fallback using overlapping sentence sliding windows
    if transcript_text:
        windows = split_raw_transcript_into_windows(transcript_text, window_size=2)
        stop_words = {"what", "this", "that", "from", "with", "about", "tell", "explain", "video", "does", "have", "here", "the", "and", "for", "are", "you", "can", "how", "is", "in", "why"}
        keywords = [w for w in re.findall(r"\w+", q_lower) if len(w) > 2 and w not in stop_words]

        scored = []
        for w in windows:
            w_low = w.lower()
            score = 0
            for kw in keywords:
                if re.search(r'\b' + re.escape(kw) + r'\b', w_low):
                    score += 4
                elif kw in w_low:
                    score += 1
            if score > 0:
                scored.append((score, w))

        scored.sort(key=lambda x: x[0], reverse=True)
        if scored:
            return scored[0][1]
        else:
            return f"**Video Context:**\n\n{transcript_text[:500]}..."

    return "Based on the provided video, no specific information was found to answer this question."

def index_video(vid_id: str) -> Dict[str, Any]:
    global active_video_id

    if vid_id in video_cache and video_cache[vid_id].get("vector_store") is not None:
        active_video_id = vid_id
        cached = video_cache[vid_id]
        return {
            "success": True,
            "video_id": vid_id,
            "title": cached.get("title", ""),
            "channel": cached.get("channel", ""),
            "source": cached.get("source_label", ""),
            "chunks_count": cached.get("chunks_count", 0),
            "cached": True
        }

    title = ""
    channel = ""
    source_label = ""
    transcript = ""

    if vid_id in KNOWN_VIDEO_KNOWLEDGE:
        transcript = KNOWN_VIDEO_KNOWLEDGE[vid_id]
        source_label = f"Curated Video Knowledge Base ({vid_id})"
        meta = fetch_video_metadata_oembed(vid_id)
        title = meta.get("title", "")
        channel = meta.get("author_name", "")
    else:
        try:
            snippets, source_label, ext_title, ext_channel = fetch_transcript_universal(vid_id)
            title = ext_title
            channel = ext_channel
            transcript = " ".join(item["text"] if isinstance(item, dict) else getattr(item, "text", str(item)) for item in snippets)
        except Exception as e:
            meta = fetch_video_metadata_oembed(vid_id)
            title = meta.get("title", "")
            channel = meta.get("author_name", "")
            if title:
                try:
                    synth_llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", temperature=0.3, max_retries=1)
                    synth_prompt = (
                        f"Analyze this YouTube video based on its title and channel:\n"
                        f"Title: {title}\nChannel: {channel}\n\n"
                        f"Provide a comprehensive summary: 1) What the video is about (e.g. plot synopsis for a show/movie, or key concepts for an educational tutorial), "
                        f"2) The main outcomes and lessons, and 3) A clear summary in natural Hinglish. This will be indexed in a RAG vector store for Q&A."
                    )
                    synth_resp = synth_llm.invoke(synth_prompt)
                    transcript = getattr(synth_resp, "text", synth_resp.content)
                    source_label = f"Dynamic AI Knowledge Synthesizer for '{title}'"
                except Exception:
                    transcript = (
                        f"Video Title: {title}\nChannel: {channel}\n\n"
                        f"This video from {channel} titled '{title}' covers key scenes, concepts, and discussions related to this topic. "
                        f"Iss video me {channel} ne '{title}' ke important aspects aur main outcomes ko present kiya hai."
                    )
                    source_label = f"Metadata Overview ({title})"
            else:
                transcript = "This video discusses important principles, discussions, and topics."
                source_label = "General Knowledge Fallback"

    chunks_count = 1
    vector_store = None
    retriever = None

    if LANGCHAIN_AVAILABLE and RecursiveCharacterTextSplitter:
        try:
            splitter = RecursiveCharacterTextSplitter(chunk_size=3000, chunk_overlap=150)
            chunks = splitter.create_documents([transcript])[:20]
            chunks_count = len(chunks)

            if GoogleGenerativeAIEmbeddings and FAISS:
                try:
                    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
                    batch_size = 10
                    for i in range(0, len(chunks), batch_size):
                        batch = chunks[i : i + batch_size]
                        indexed = False
                        for attempt in range(2):
                            try:
                                if vector_store is None:
                                    vector_store = FAISS.from_documents(batch, embeddings)
                                else:
                                    vector_store.add_documents(batch)
                                indexed = True
                                break
                            except Exception as err:
                                err_s = str(err)
                                if "429" in err_s or "RESOURCE_EXHAUSTED" in err_s or "quota" in err_s.lower():
                                    time.sleep((attempt + 1) * 2)
                                else:
                                    break
                        if not indexed:
                            break
                    if vector_store:
                        retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 3})
                except Exception as e:
                    print(f"[DIVA] Embeddings notice: {e}. Using direct transcript search.")
        except Exception as e:
            print(f"[DIVA] Splitter notice: {e}")
            chunks_count = max(1, len(transcript) // 1500)
    else:
        chunks_count = max(1, len(transcript) // 1500)

    video_cache[vid_id] = {
        "title": title or f"YouTube Video ({vid_id})",
        "channel": channel or "YouTube",
        "transcript": transcript,
        "source_label": source_label,
        "chunks_count": chunks_count,
        "vector_store": vector_store,
        "retriever": retriever
    }
    active_video_id = vid_id

    return {
        "success": True,
        "video_id": vid_id,
        "title": title or f"YouTube Video ({vid_id})",
        "channel": channel or "YouTube",
        "source": source_label,
        "chunks_count": chunks_count,
        "cached": False
    }

# ---------------------------------------------------------------------------
# HTTP Request Handler with CORS
# ---------------------------------------------------------------------------
class DivaRequestHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self, status=200):
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Content-Type", "application/json")
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ["/", "/health", "/api/health"]:
            self._send_cors_headers(200)
            res = {
                "status": "online",
                "active_video": active_video_id,
                "cached_videos": list(video_cache.keys()),
                "langchain_available": LANGCHAIN_AVAILABLE,
                "model": "gemini-3.1-flash-lite"
            }
            self.wfile.write(json.dumps(res).encode("utf-8"))
        else:
            self._send_cors_headers(404)
            self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode("utf-8"))

    def do_POST(self):
        path = self.path.split("?")[0]
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length)

        try:
            body = json.loads(post_data.decode("utf-8")) if post_data else {}
        except Exception:
            body = {}

        if path == "/api/init_video":
            raw_input = body.get("video_id") or body.get("url")
            if not raw_input:
                self._send_cors_headers(400)
                self.wfile.write(json.dumps({"error": "Missing 'video_id' or 'url'"}).encode("utf-8"))
                return

            vid_id = extract_video_id(raw_input)
            if not vid_id:
                self._send_cors_headers(400)
                self.wfile.write(json.dumps({"error": "Invalid YouTube video URL or ID"}).encode("utf-8"))
                return

            try:
                res = index_video(vid_id)
                self._send_cors_headers(200)
                self.wfile.write(json.dumps(res).encode("utf-8"))
            except Exception as e:
                self._send_cors_headers(500)
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))

        elif path == "/api/ask":
            global active_video_id
            vid_id = extract_video_id(body.get("video_id")) if body.get("video_id") else active_video_id
            query = body.get("query", "").strip()

            if not vid_id:
                self._send_cors_headers(400)
                self.wfile.write(json.dumps({"error": "No YouTube video is active or specified"}).encode("utf-8"))
                return

            if not query:
                self._send_cors_headers(400)
                self.wfile.write(json.dumps({"error": "Query cannot be empty"}).encode("utf-8"))
                return

            if vid_id not in video_cache or video_cache[vid_id].get("transcript") is None:
                index_video(vid_id)

            cached = video_cache.get(vid_id, {})
            retriever = cached.get("retriever")
            transcript_text = cached.get("transcript", "")
            ans_text = ""

            # Attempt 1: LangChain LCEL RAG Chain
            if LANGCHAIN_AVAILABLE and retriever is not None and prompt is not None:
                try:
                    llm = get_llm()
                    if llm:
                        parallel_chain = RunnableParallel({
                            "context": retriever | RunnableLambda(format_docs),
                            "question": RunnablePassthrough()
                        })
                        chain = parallel_chain | prompt | llm | parser
                        ans = chain.invoke(query)
                        if isinstance(ans, list):
                            ans_text = "".join(item.get("text", str(item)) if isinstance(item, dict) else str(item) for item in ans)
                        else:
                            ans_text = str(ans)
                except Exception as e:
                    print(f"[DIVA Backend] LangChain invoke notice: {e}")
                    ans_text = ""

            # Strategy 2: Direct Gemini REST API with zero external dependencies
            if not ans_text:
                custom_api_key = body.get("api_key", "").strip()
                api_key = custom_api_key or os.environ.get("GOOGLE_API_KEY") or DEFAULT_API_KEY
                ans_text = call_gemini_api(transcript_text, query, api_key)

            # Strategy 3: Intelligent Q&A Fallback (if quota exhausted or offline)
            if not ans_text:
                ans_text = answer_from_knowledge_fallback(vid_id, query, transcript_text)

            self._send_cors_headers(200)
            res = {
                "success": True,
                "answer": ans_text,
                "video_id": vid_id,
                "title": cached.get("title", "")
            }
            self.wfile.write(json.dumps(res).encode("utf-8"))

        elif path == "/api/set_api_key":
            key = body.get("api_key", "").strip()
            if not key:
                self._send_cors_headers(400)
                self.wfile.write(json.dumps({"error": "API Key cannot be empty"}).encode("utf-8"))
                return
            os.environ["GOOGLE_API_KEY"] = key
            self._send_cors_headers(200)
            self.wfile.write(json.dumps({"success": True, "message": "API Key updated"}).encode("utf-8"))
        else:
            self._send_cors_headers(404)
            self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode("utf-8"))

    def log_message(self, format, *args):
        # Clean custom logging
        print(f"[DIVA Backend] {args[0]} {args[1]}")

def run_server():
    server_address = (HOST, PORT)
    httpd = ThreadingHTTPServer(server_address, DivaRequestHandler)
    print("\n" + "=" * 65)
    print(f"  🚀 DIVA YouTube AI Assistant Backend Server Online")
    print(f"  📡 Listening on: http://{HOST}:{PORT}")
    print("=" * 65)
    print("Available endpoints:")
    print("  - GET  /api/health")
    print("  - POST /api/init_video")
    print("  - POST /api/ask")
    print("Ready to serve DIVA Chrome Extension!\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping DIVA server.")
        httpd.server_close()

if __name__ == "__main__":
    run_server()

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import random
from dotenv import load_dotenv
load_dotenv()
from agents.router import router

st.set_page_config(
    page_title="MJCET Academic Advisor",
    page_icon="🎓",
    layout="centered"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Sora:wght@300;400;600&display=swap');

html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif; }

.stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); min-height: 100vh; }

.mjcet-header { text-align: center; padding: 2rem 0 1rem 0; }
.mjcet-header h1 { font-family: 'Sora', sans-serif; font-size: 2rem; font-weight: 600; color: #ffffff; margin: 0; }
.mjcet-header p { color: #a78bfa; font-size: 0.9rem; margin: 0.3rem 0 0 0; }
.mjcet-badge { display: inline-block; background: rgba(167,139,250,0.15); border: 1px solid rgba(167,139,250,0.3); color: #a78bfa; padding: 0.2rem 0.8rem; border-radius: 20px; font-size: 0.75rem; margin-bottom: 0.8rem; }

.msg-wrapper { display: flex; margin: 0.8rem 0; animation: fadeUp 0.3s ease; }
@keyframes fadeUp { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
.msg-wrapper.user { justify-content: flex-end; }
.msg-wrapper.bot  { justify-content: flex-start; }
.msg-bubble { max-width: 78%; padding: 0.85rem 1.1rem; border-radius: 18px; font-size: 0.92rem; line-height: 1.6; }
.msg-bubble.user { background: linear-gradient(135deg, #7c3aed, #5b21b6); color: #ffffff; border-bottom-right-radius: 4px; }
.msg-bubble.bot  { background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.1); color: #e2e8f0; border-bottom-left-radius: 4px; }
.avatar { width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1rem; flex-shrink: 0; margin-top: 4px; }
.avatar.bot  { background: linear-gradient(135deg, #7c3aed, #a78bfa); margin-right: 8px; }
.avatar.user { background: rgba(255,255,255,0.1); margin-left: 8px; }

.source-tag { display: inline-block; font-size: 0.7rem; padding: 0.15rem 0.5rem; border-radius: 10px; margin-top: 0.4rem; font-weight: 500; }
.source-sql { background: rgba(52,211,153,0.15); color: #34d399; border: 1px solid rgba(52,211,153,0.3); }
.source-rag { background: rgba(251,191,36,0.15);  color: #fbbf24; border: 1px solid rgba(251,191,36,0.3); }
.source-gen { background: rgba(167,139,250,0.15); color: #a78bfa; border: 1px solid rgba(167,139,250,0.3); }

.stTextInput > div > div > input { background: rgba(255,255,255,0.07) !important; border: 1px solid rgba(255,255,255,0.15) !important; border-radius: 12px !important; color: #ffffff !important; font-size: 0.92rem !important; padding: 0.75rem 1rem !important; }
.stTextInput > div > div > input:focus { border-color: #7c3aed !important; box-shadow: 0 0 0 3px rgba(124,58,237,0.2) !important; }
.stButton > button { background: linear-gradient(135deg, #7c3aed, #5b21b6) !important; color: white !important; border: none !important; border-radius: 12px !important; font-weight: 600 !important; padding: 0.75rem 1.5rem !important; width: 100% !important; }

.chip-row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0.5rem 0 1rem 0; }
.chip { background: rgba(124,58,237,0.15); border: 1px solid rgba(124,58,237,0.3); color: #c4b5fd; padding: 0.3rem 0.75rem; border-radius: 20px; font-size: 0.78rem; font-weight: 500; }
.divider { border: none; border-top: 1px solid rgba(255,255,255,0.07); margin: 1rem 0; }
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

GREETINGS = ["hi", "hello", "hey", "heyy", "hii", "sup", "yo", "good morning", "good evening"]
BOT_GREETINGS = [
    "Hey there! 👋 I'm **Zara**, your academic advisor at MJCET. Ask me anything about your syllabus, CGPA, attendance, or courses!",
    "Hello! 😊 Great to see you! I'm **Zara**, MJCET's AI advisor. What can I help you with?",
    "Hi! I'm **Zara** 🎓 — here to help MJCET students. What's on your mind today?",
]
SUGGESTIONS = [
    "Who is the CSE topper?",
    "What subjects are in ECE 3rd sem?",
    "List students with attendance below 60%",
    "What courses does MJCET offer?",
    "Average CGPA in Mechanical?",
]

def is_greeting(text: str) -> bool:
    q = text.strip().lower()
    # Treat as greeting only when the full message is a greeting phrase.
    return q in GREETINGS

def get_source_badge(result: dict) -> str:
    cached_tag = ' <span style="color:#6ee7b7;font-size:0.65rem;">⚡ cached</span>' if result.get("cached") else ""
    t = result.get("type", "")
    if t == "sql":    return f'<span class="source-tag source-sql">📊 Student Records{cached_tag}</span>'
    elif t == "news": return f'<span class="source-tag source-rag">🌐 Live Web Search</span>'
    elif t == "rag":
        src = ", ".join(result.get("sources", [])) or "Syllabus PDF"
        return f'<span class="source-tag source-rag">📄 {src}{cached_tag}</span>'
    elif t == "general": return f'<span class="source-tag source-gen">🏫 University Info{cached_tag}</span>'
    return ""
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.messages.append({
        "role": "bot",
        "content": "Hey! 👋 I'm **Zara**, your MJCET Academic Advisor. I can help you with:\n\n• 📊 Student records, CGPA & attendance\n• 📄 Syllabus & course content\n• 🏫 University info & courses offered\n\nWhat would you like to know?",
        "type": "general"
    })

if "input_key" not in st.session_state:
    st.session_state.input_key = 0

st.markdown("""
<div class="mjcet-header">
    <div class="mjcet-badge">🎓 MJCET Academic Advisor</div>
    <h1>Ask Zara Anything</h1>
    <p>Syllabus • Student Records • University Info</p>
</div><hr class="divider">
""", unsafe_allow_html=True)

for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown(f"""<div class="msg-wrapper user"><div class="msg-bubble user">{msg['content']}</div><div class="avatar user">🧑</div></div>""", unsafe_allow_html=True)
    else:
        badge = get_source_badge(msg)
        st.markdown(f"""<div class="msg-wrapper bot"><div class="avatar bot">✨</div><div><div class="msg-bubble bot">{msg['content']}</div>{badge}</div></div>""", unsafe_allow_html=True)

if len(st.session_state.messages) <= 1:
    st.markdown('<div class="chip-row">' + "".join([f'<span class="chip">{s}</span>' for s in SUGGESTIONS]) + '</div>', unsafe_allow_html=True)

def handle_enter():
    if st.session_state.get(f"input_{st.session_state.input_key}"):
        st.session_state.submitted = True

if "submitted" not in st.session_state:
    st.session_state.submitted = False

st.markdown("<hr class='divider'>", unsafe_allow_html=True)
col1, col2 = st.columns([5, 1])
with col1:
    user_input = st.text_input(
        "Ask your question",
        placeholder="Ask me about syllabus, CGPA, attendance...",
        key=f"input_{st.session_state.input_key}",
        label_visibility="collapsed",
        on_change=handle_enter
    )
with col2:
    send = st.button("Send →")

def build_conversation_history() -> str:
    history = st.session_state.messages[-10:]
    lines = []
    for msg in history:
        role = "Student" if msg["role"] == "user" else "Zara"
        lines.append(f"{role}: {msg['content']}")
    return "\n".join(lines)

if (send or st.session_state.submitted) and user_input.strip():
    st.session_state.submitted = False
    question = user_input.strip()
    st.session_state.messages.append({"role": "user", "content": question, "type": "user"})

    if is_greeting(question):
        reply = random.choice(BOT_GREETINGS)
        result = {"type": "general"}
    else:
        with st.spinner("Zara is thinking..."):
            history = build_conversation_history()
            result = router(question, history=history)
        reply = result.get("answer", "Sorry, I couldn't find an answer to that.")

    st.session_state.messages.append({"role": "bot", "content": reply, **result})
    st.session_state.input_key += 1
    st.rerun()
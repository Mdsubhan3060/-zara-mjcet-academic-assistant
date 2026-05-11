import os
from openai import AzureOpenAI
from agents.sql_agent import sql_agent
from agents.rag_agent import rag_agent
from agents.news_agent import news_agent
from utils.cache import get_cache, set_cache
router_client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
)
ROUTER_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME_ROUTER", "gpt-4o")

UNIVERSITY_INFO = {
    "name": "MJCET",
    "full_name": "Muffakham Jah College of Engineering and Technology",
    "courses": [
        "B.Tech Computer Science Engineering (CSE)",
        "B.Tech Information Technology (IT)",
        "B.Tech Electronics & Communication Engineering (ECE)",
        "B.Tech Civil Engineering (CIVIL)"
    ]
}

DEPT_MAP = {
    "cse": "cse", "computer science": "cse", "cs": "cse",
    "ece": "ece", "electronics": "ece", "communication": "ece",
    "it": "it", "information technology": "it",
    "civil": "civil"
}

ROUTER_SYSTEM_PROMPT = """You are a smart query router for MJCET university's academic chatbot.

Classify the user's question into exactly one category:

- "sql"      → student records, CGPA, attendance, marks, toppers, pass/fail
- "rag"      → syllabus, subjects, curriculum, course content, faculty, labs
- "news"     → scholarships, internships, jobs, placements, hackathons
- "general"  → about MJCET, courses offered, university info, location
- "greeting" → ONLY these exact words alone: hi, hello, hey, sup, yo
               If message has ANY question after greeting → classify by question content
               Example: "hey what subjects in CSE" → rag NOT greeting
               Example: "hello who is topper" → sql NOT greeting

Rules:
- Reply with ONLY one word, nothing else
- Be decisive, no explanation"""

def classify_with_llm(question: str) -> str:
    response = router_client.chat.completions.create(
        model=ROUTER_DEPLOYMENT,
        messages=[
            {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
            {"role": "user",   "content": question}
        ],
        temperature=0,
        max_tokens=5,
    )
    label = response.choices[0].message.content.strip().lower()
    print(f"🧠 Router decision: {label}")
    return label if label in ["sql", "rag", "news", "general", "greeting"] else "rag"


def detect_department(question: str) -> str | None:
    q = question.lower()
    for keyword, dept in DEPT_MAP.items():
        if keyword in q:
            return dept
    return None


def router(question: str, history: str = "") -> dict:
    question = question.strip()
    if not question:
        return {"answer": "Please ask a question!", "type": "error"}

    # Check cache first
    cached = get_cache(question)
    if cached:
        return cached

    # Add history context to question for routing
    full_context = f"Conversation so far:\n{history}\n\nNew question: {question}" if history else question

    route = classify_with_llm(full_context)
    dept  = detect_department(question)

    print(f"🔀 Route: {route.upper()} | Dept: {dept or 'all'}")

    if route == "greeting":
        result = {"answer": "Hey! 👋 I'm **Zara**. What can I help you with?", "type": "greeting", "success": True}
    elif route == "general":
        courses = "\n".join([f"• {c}" for c in UNIVERSITY_INFO["courses"]])
        result = {"answer": f"{UNIVERSITY_INFO['full_name']} offers:\n\n{courses}", "type": "general", "success": True}
    elif route == "sql":
        result = sql_agent(question)
        result["type"] = "sql"
    elif route == "rag":
        # Pass history to rag agent too
        result = rag_agent(question, department_filter=dept, history=history)
        result["type"] = "rag"
    elif route == "news":
        result = news_agent(question)
        result["type"] = "news"

    set_cache(question, result)
    return result
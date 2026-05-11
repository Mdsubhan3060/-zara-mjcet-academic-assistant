import os
import re
from openai import AzureOpenAI
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document

# ── Azure client ───────────────────────────────────────────────────────────────
client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
)
DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
HF_MODEL_NAME = "all-MiniLM-L6-v2"
PDF_BASE = "data"
VECTORSTORE_PATH = "data/vectorstore"
DEPARTMENTS = ["cse", "ece", "it", "civil"]

# ── Cached raw chunks (loaded once) ───────────────────────────────────────────
_all_chunks_cache = None
_vectorstore_cache = None

def get_embeddings():
    return HuggingFaceEmbeddings(model_name=HF_MODEL_NAME)


# ── STEP 1: Load PDFs ──────────────────────────────────────────────────────────
def load_all_pdfs() -> list:
    docs = []
    for dept in DEPARTMENTS:
        dept_path = os.path.join(PDF_BASE, dept)
        if not os.path.exists(dept_path):
            print(f"⚠️  Folder missing: {dept_path}")
            continue
        for filename in os.listdir(dept_path):
            if filename.endswith(".pdf"):
                path = os.path.join(dept_path, filename)
                print(f"📄 Loading: {path}")
                loader = PyPDFLoader(path)
                pages = loader.load()
                for i, page in enumerate(pages):
                    page.metadata["department"] = dept
                    page.metadata["source_file"] = filename
                    page.metadata["page"] = i
                docs.extend(pages)
    print(f"✅ Total pages loaded: {len(docs)}")
    return docs


# ── STEP 2: Regular chunking ───────────────────────────────────────────────────
def chunk_documents(docs: list) -> list:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=3000,
        chunk_overlap=500,
        separators=["\n\nI YEAR", "\n\nII YEAR", "\n\nIII YEAR", "\n\nIV YEAR", "\n\n", "\n", " "]
    )
    chunks = splitter.split_documents(docs)
    print(f"✅ Total chunks: {len(chunks)}")
    return chunks


# ── STEP 3: Semester splitting ─────────────────────────────────────────────────
def split_by_semester(docs: list) -> list:
    semester_pattern = re.compile(
        r'(I{1,3}V?\s+YEAR\s+I{1,2}\s+SEMESTER|I\s+Year\s+I{1,2}\s+Semester)',
        re.IGNORECASE
    )
    new_docs = []
    for doc in docs:
        text = doc.page_content
        splits = semester_pattern.split(text)
        if len(splits) <= 1:
            new_docs.append(doc)
            continue
        i = 1
        while i < len(splits) - 1:
            heading = splits[i].strip()
            content = splits[i + 1].strip()
            if content:
                new_docs.append(Document(
                    page_content=f"{heading}\n{content}",
                    metadata={**doc.metadata, "semester_heading": heading}
                ))
            i += 2
    print(f"✅ Semester-split chunks: {len(new_docs)}")
    return new_docs


# ── STEP 4: Build & save FAISS ────────────────────────────────────────────────
def build_vectorstore(chunks: list):
    os.makedirs(VECTORSTORE_PATH, exist_ok=True)
    embeddings = get_embeddings()
    print("⏳ Building FAISS vectorstore...")
    vectorstore = FAISS.from_documents(chunks, embeddings)
    vectorstore.save_local(VECTORSTORE_PATH)
    print(f"✅ Saved to {VECTORSTORE_PATH}")


# ── STEP 5: Load FAISS ────────────────────────────────────────────────────────
def load_vectorstore():
    global _vectorstore_cache
    if _vectorstore_cache is None:
        _vectorstore_cache = FAISS.load_local(
            VECTORSTORE_PATH,
            get_embeddings(),
            allow_dangerous_deserialization=True
        )
    return _vectorstore_cache


# ── STEP 6: Semester mapping ───────────────────────────────────────────────────
def map_semester(question: str) -> str | None:
    q = question.lower()
    mapping = {
        ("1st sem", "sem 1", "first sem", "i year i sem", "semester 1"): "I YEAR I SEMESTER",
        ("2nd sem", "sem 2", "second sem", "i year ii sem", "semester 2"): "I YEAR II SEMESTER",
        ("3rd sem", "sem 3", "third sem", "ii year i sem", "semester 3"): "II YEAR I SEMESTER",
        ("4th sem", "sem 4", "fourth sem", "ii year ii sem", "semester 4"): "II YEAR II SEMESTER",
        ("5th sem", "sem 5", "fifth sem", "iii year i sem", "semester 5"): "III YEAR I SEMESTER",
        ("6th sem", "sem 6", "sixth sem", "iii year ii sem", "semester 6"): "III YEAR II SEMESTER",
        ("7th sem", "sem 7", "seventh sem", "iv year i sem", "semester 7"): "IV YEAR I SEMESTER",
        ("8th sem", "sem 8", "eighth sem", "iv year ii sem", "semester 8"): "IV YEAR II SEMESTER",
        ("3rd year", "third year", "iii year"): "III YEAR",  # maps to both 5th and 6th sem
        ("1st year", "first year", "i year"):   "I YEAR",
        ("2nd year", "second year", "ii year"): "II YEAR",  
        ("4th year", "fourth year", "iv year"): "IV YEAR",
    }
    for keywords, heading in mapping.items():
        if any(kw in q for kw in keywords):
            return heading
    return None


# ── STEP 7: Direct chunk scan (bypass FAISS for semester questions) ────────────
def get_semester_chunk(department: str, semester_heading: str) -> list:
    """Directly scan raw chunks for exact semester heading — no FAISS needed."""
    global _all_chunks_cache
    if _all_chunks_cache is None:
        docs = load_all_pdfs()
        semester_chunks = split_by_semester(docs)
        regular_chunks = chunk_documents(docs)
        _all_chunks_cache = semester_chunks + regular_chunks

    matches = []
    heading_clean = semester_heading.replace(" ", "").lower()
    for c in _all_chunks_cache:
        if c.metadata.get("department") != department:
            continue
        content_clean = c.page_content.replace(" ", "").lower()
        if heading_clean in content_clean:
            matches.append(c)
    return matches[:4]


# ── STEP 8: RAG Agent ─────────────────────────────────────────────────────────
def rag_agent(user_question: str, department_filter: str = None, history: str = "") -> dict:
    try:
        semester_heading = map_semester(user_question)

        if semester_heading and department_filter:
            chunks = get_semester_chunk(department_filter, semester_heading)
            if not chunks:
                vectorstore = load_vectorstore()
                chunks = vectorstore.similarity_search(
                    user_question, k=8,
                    filter={"department": department_filter}
                )
        else:
            vectorstore = load_vectorstore()
            retriever = vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={"k": 10, "fetch_k": 20}
            )
            chunks = retriever.invoke(user_question)

        if not chunks:
            return {"answer": "I couldn't find that in the syllabus PDFs.", "sources": [], "success": False}

        context = "\n\n".join([
            f"[{c.metadata.get('department','').upper()} - {c.metadata.get('source_file','')}]\n{c.page_content}"
            for c in chunks
        ])

        # History added to prompt
        history_section = f"""Previous conversation:
{history}

""" if history else ""

        prompt = f"""You are a helpful academic advisor at MJCET university.

{history_section}SEMESTER MAPPING:
- 1st sem = I YEAR I SEMESTER
- 2nd sem = I YEAR II SEMESTER
- 3rd sem = II YEAR I SEMESTER
- 4th sem = II YEAR II SEMESTER
- 5th sem = III YEAR I SEMESTER
- 6th sem = III YEAR II SEMESTER
- 7th sem = IV YEAR I SEMESTER
- 8th sem = IV YEAR II SEMESTER

Instructions:
- Use conversation history to understand follow up questions
- Find the correct semester section in the context
- List ALL subjects with their course codes and credits
- Only say "I don't have that information" if context has absolutely nothing relevant

Context:
{context}

Student question: {user_question}
Answer:"""

        response = client.chat.completions.create(
            model=DEPLOYMENT,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )

        answer = response.choices[0].message.content.strip()
        sources = list(set([c.metadata.get("source_file", "") for c in chunks]))
        return {"answer": answer, "sources": sources, "success": True}

    except Exception as e:
        return {"answer": f"RAG agent error: {str(e)}", "sources": [], "success": False}
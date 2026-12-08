"""RAG logic: load, split, embed, store, retrieve, augment, generate.
No Streamlit code here, so it can be tested on its own.
"""
import io
from pathlib import Path

from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

# ---- Settings you can tune ----
CHUNK_SIZE = 800
CHUNK_OVERLAP = 120
TOP_K = 4
CHAT_MODEL = "gemini-2.5-flash"
EMBED_MODEL = "models/gemini-embedding-001"
# Extra feature: closeness cut-off. If even the best chunk scores below this
# (cosine similarity, 0 to 1), we return the fallback without calling Gemini.
MIN_SCORE = 0.55

FALLBACK = "I don't have that information in the documents."
KB_DIR = Path(__file__).parent / "knowledge_base"


def read_file(name, data):
    """Turn one file (name + bytes) into Documents, one per page."""
    docs = []
    if name.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        for i, page in enumerate(reader.pages, 1):
            text = (page.extract_text() or "").strip()
            if text:
                docs.append(Document(page_content=text, metadata={"source": name, "page": i}))
    elif name.lower().endswith((".txt", ".md")):
        text = data.decode("utf-8", errors="ignore").strip()
        if text:
            docs.append(Document(page_content=text, metadata={"source": name, "page": 1}))
    return docs


def sample_files():
    """The sample documents kept in knowledge_base/."""
    return [(p.name, p.read_bytes()) for p in sorted(KB_DIR.iterdir())
            if p.suffix.lower() in (".pdf", ".txt", ".md")]


def build_store(files, api_key):
    """Split, embed and store the files in memory. Returns (store, chunk_count)."""
    pages = []
    for name, data in files:
        pages.extend(read_file(name, data))
    if not pages:
        raise ValueError("No readable text found in the documents.")

    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks = splitter.split_documents(pages)

    embeddings = GoogleGenerativeAIEmbeddings(model=EMBED_MODEL, google_api_key=api_key)
    store = InMemoryVectorStore(embeddings)
    store.add_documents(chunks)
    return store, len(chunks)


def ask(question, store, api_key):
    """Answer one question. Returns (answer, list of (doc, score))."""
    # 1. RETRIEVE
    hits = store.similarity_search_with_score(question, k=TOP_K)

    # Extra feature: skip the model when nothing is close enough
    if not hits or hits[0][1] < MIN_SCORE:
        return FALLBACK, hits

    context = "\n\n".join(
        f"[{i}] (from {d.metadata['source']}, page {d.metadata['page']})\n{d.page_content}"
        for i, (d, _) in enumerate(hits, 1)
    )

    # 2. AUGMENT
    prompt = f"""You are a helpful assistant that answers questions about home composting
based ONLY on the numbered sources below.

Rules:
- Use only facts from the sources. Do not use outside knowledge.
- Put the source number in square brackets after each fact, like [1] or [2].
- If the sources do not contain the answer, reply exactly:
"{FALLBACK}"

Sources:
{context}

Question: {question}

Answer:"""

    # 3. GENERATE
    llm = ChatGoogleGenerativeAI(model=CHAT_MODEL, temperature=0.1, google_api_key=api_key)
    response = llm.invoke(prompt)
    answer = response.content if isinstance(response.content, str) else response.text
    return answer, hits

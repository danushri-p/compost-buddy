import hashlib
import os

import streamlit as st

try:
    from dotenv import find_dotenv, load_dotenv
    load_dotenv(find_dotenv(usecwd=True))  # searches this folder and its parents
except ImportError:
    pass
from rag_core import MIN_SCORE, ask, build_store, sample_files

st.set_page_config(page_title="Compost Buddy", page_icon="🌱")


def default_key():
    """Key from Streamlit Secrets (deployed) or .env (local). Never stored in the repo."""
    try:
        if "GOOGLE_API_KEY" in st.secrets:
            return st.secrets["GOOGLE_API_KEY"]
    except Exception:
        pass  # no secrets file locally
    return os.getenv("GOOGLE_API_KEY", "")


LOCAL_KEY = default_key()
st.title("🌱 Compost Buddy")
st.caption("Ask about home composting. Answers come only from the documents, with sources.")

# ---- Sidebar: visitor's own key and documents ----
with st.sidebar:
    st.header("🔑 Your key")
    if LOCAL_KEY:
        st.success("Ready: a built-in key is set up. You can start asking.")
        typed_key = st.text_input("Use your own Gemini key instead (optional)", type="password",
                                  placeholder="Paste your key here",
                                  help="Kept only in this browser session. Never saved or logged.")
    else:
        typed_key = st.text_input("Gemini API key", type="password", placeholder="Paste your key here",
                                  help="Kept only in this browser session. Never saved or logged.")
        st.markdown("No key? [Get a free one in Google AI Studio](https://aistudio.google.com/apikey).")
    api_key = typed_key or LOCAL_KEY

    st.divider()
    st.header("📄 Step 2: Documents")
    uploads = st.file_uploader("Upload your own files (optional)",
                               type=["pdf", "txt", "md"], accept_multiple_files=True)
    if not uploads:
        st.markdown("Or just ask: by default the bot searches three composting guides:")
        st.markdown("- Home Composting Basics\n- Compost Troubleshooting\n- Worm Composting")

    st.divider()
    st.caption("🔒 Your key and files stay in this session only. "
               "Answers come only from the documents, with page sources.")

if not api_key:
    st.info("Paste your Gemini API key in the sidebar to start.")
    st.stop()

# ---- Build the index (only when the document set changes) ----
files = [(f.name, f.getvalue()) for f in uploads] if uploads else sample_files()
fingerprint = hashlib.sha256(api_key.encode() + b"".join(n.encode() + d for n, d in files)).hexdigest()

if st.session_state.get("fingerprint") != fingerprint:
    try:
        with st.spinner("Reading and indexing the documents..."):
            store, n_chunks = build_store(files, api_key)
    except Exception as e:
        st.error(f"Could not index the documents: {e}")
        st.stop()
    st.session_state.store = store
    st.session_state.n_chunks = n_chunks
    st.session_state.fingerprint = fingerprint
    st.session_state.messages = []

names = ", ".join(n for n, _ in files)
st.sidebar.success(f"Searching {len(files)} file(s), {st.session_state.n_chunks} chunks: {names}")


def show_sources(hits):
    with st.expander("Sources"):
        for i, (d, score) in enumerate(hits, 1):
            st.markdown(f"**[{i}] {d.metadata['source']}, page {d.metadata['page']}** "
                        f"(closeness {score:.2f})")
            st.caption(d.page_content[:300] + ("..." if len(d.page_content) > 300 else ""))


# ---- Chat history ----
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("hits"):
            show_sources(m["hits"])

question = st.chat_input("Ask a question about the documents")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."):
                answer, hits = ask(question, st.session_state.store, api_key)
        except Exception as e:
            answer, hits = f"Something went wrong: {e}", []
        st.markdown(answer)
        if hits and hits[0][1] < MIN_SCORE:
            st.caption(f"Closest chunk scored {hits[0][1]:.2f}, below the cut-off of "
                       f"{MIN_SCORE}, so the model was not called.")
        if hits:
            show_sources(hits)
    st.session_state.messages.append({"role": "assistant", "content": answer, "hits": hits})

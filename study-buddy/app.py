import os
from datetime import datetime

import streamlit as st

try:
    from dotenv import find_dotenv, load_dotenv
    load_dotenv(find_dotenv(usecwd=True))  # local .env only, never committed
except ImportError:
    pass

from assistant_core import run_turn

st.set_page_config(page_title="Study Buddy", page_icon="📚")
st.title("📚 Study Buddy")
st.caption("Plan your exam revision: days left, hours per subject and a simple weekly plan.")


def default_key():
    """Key from Streamlit Secrets (deployed) or .env (local). Never stored in the repo."""
    try:
        if "GOOGLE_API_KEY" in st.secrets:
            return st.secrets["GOOGLE_API_KEY"]
    except Exception:
        pass
    return os.getenv("GOOGLE_API_KEY", "")


BUILT_IN_KEY = default_key()

if "messages" not in st.session_state:
    st.session_state.messages = []

# ---- Sidebar ----
with st.sidebar:
    st.header("🔑 Your key")
    if BUILT_IN_KEY:
        st.success("Ready: a built-in key is set up.")
        typed_key = st.text_input("Use your own Gemini key instead (optional)", type="password",
                                  placeholder="Paste your key here")
    else:
        typed_key = st.text_input("Gemini API key", type="password", placeholder="Paste your key here",
                                  help="Kept only in this browser session. Never saved or logged.")
        st.markdown("No key? [Get a free one in Google AI Studio](https://aistudio.google.com/apikey).")
    api_key = typed_key or BUILT_IN_KEY

    st.divider()
    st.header("🧰 Tools")
    st.markdown("- **days_until**: days left until a date\n- **split_hours**: share study hours across subjects")

    st.divider()
    if st.button("🗑️ Clear chat"):
        st.session_state.messages = []
        st.rerun()

    # Extra feature: download the conversation as a text file
    if st.session_state.messages:
        transcript = "\n\n".join(f"{m['role'].upper()}: {m['content']}" for m in st.session_state.messages)
        st.download_button("⬇️ Download chat", transcript,
                           file_name=f"study-plan-{datetime.now():%Y%m%d-%H%M}.txt")


def show_tools(tools_used):
    with st.expander(f"🧰 Tools used ({len(tools_used)})"):
        for name, args, result in tools_used:
            st.markdown(f"**{name}**({', '.join(f'{k}={v!r}' for k, v in args.items())})")
            st.code(result, language=None)


# ---- Chat ----
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("tools"):
            show_tools(m["tools"])

if not api_key:
    st.info("Paste your Gemini API key in the sidebar to start.")
    st.stop()

if not st.session_state.messages:
    st.markdown("**Try:** *My maths exam is on 2027-03-15. How many days do I have?*")

question = st.chat_input("Ask about your study plan")
if question:
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."):
                answer, tools_used = run_turn(history, question, api_key)
        except Exception as e:
            answer, tools_used = f"Something went wrong ({type(e).__name__}). Check your key and try again.", []
        st.markdown(answer)
        if tools_used:
            show_tools(tools_used)
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append({"role": "assistant", "content": answer, "tools": tools_used})
    st.rerun()

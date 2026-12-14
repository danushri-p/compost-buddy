"""LU 3.2: an email workflow with LangGraph.
classify (Gemini) -> decide (plain Python) -> draft_reply / flag_for_review / end.
Reads your newest Gmail email if GMAIL_ADDRESS and GMAIL_APP_PASSWORD are in .env,
otherwise runs on three sample emails. It never sends mail.
Run: python email_workflow.py
"""
import email
import imaplib
import os
import re
from email.header import decode_header
from typing import TypedDict

from dotenv import find_dotenv, load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph

load_dotenv(find_dotenv(usecwd=True))
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "Rag_Lu_04", ".env"))  # reuse the Gemini key

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")


# ---------- Step 1: read the newest email ----------
def decode_text(value):
    if not value:
        return ""
    result = ""
    for part, encoding in decode_header(value):
        result += part.decode(encoding or "utf-8", errors="ignore") if isinstance(part, bytes) else part
    return result


def get_email_body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode("utf-8", errors="ignore")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            return payload.decode("utf-8", errors="ignore")
    return ""


def get_latest_email():
    print("📬 Reading Gmail...")
    mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    mail.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
    mail.select("INBOX")
    _, messages = mail.search(None, "ALL")
    latest_email_id = messages[0].split()[-1]  # [-1] = newest, [0] = oldest
    _, data = mail.fetch(latest_email_id, "(RFC822)")
    msg = email.message_from_bytes(data[0][1])
    mail.logout()
    return {"sender": decode_text(msg.get("From")),
            "subject": decode_text(msg.get("Subject")),
            "body": get_email_body(msg)}


SAMPLE_EMAILS = [
    {"sender": "accounts@hostel.example", "subject": "Final invoice for room A-806",
     "body": "Hi, your final invoice for room A-806 is ready. Please confirm you have received it."},
    {"sender": "ops@company.example", "subject": "URGENT: server down",
     "body": "The production server is down since 9am. We need someone to look at it right now."},
    {"sender": "noreply@college.example", "subject": "Fee receipt for October",
     "body": "This is your receipt for the October hostel fee. No action is needed."},
]


# ---------- Step 3: turn Gemini's text into data (hardened) ----------
def parse_reply(text):
    """Read 'Label: value' lines. Copes with **bold**, extra spaces and 'Yes.'"""
    out = {"intent": "", "urgency": "", "needs_reply": False, "summary": ""}
    for line in text.splitlines():
        clean = re.sub(r"[*_#`]", "", line).strip().lstrip("-• ").strip()  # drop markdown marks
        label, sep, value = clean.partition(":")
        if not sep:
            continue
        label, value = label.strip().lower(), value.strip()
        if label == "intent":
            out["intent"] = value
        elif label == "urgency":
            out["urgency"] = value.rstrip(".").capitalize()
        elif label == "needs reply":
            out["needs_reply"] = value.lower().rstrip(".! ").startswith("yes")
        elif label == "summary":
            out["summary"] = value
    return out


# ---------- Step 4: the shared state ----------
class EmailState(TypedDict):
    sender: str
    subject: str
    body: str
    intent: str
    urgency: str
    needs_reply: bool
    summary: str
    email_context: str
    draft_reply: str
    action: str


llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")


# ---------- Step 5: node 1, classify ----------
def classify_email(state: EmailState):
    print("\n🧠 NODE: classify_email")
    prompt = f"""You are an intelligent email assistant.

Analyze this email.

From: {state["sender"]}
Subject: {state["subject"]}
Body:
{state["body"]}

Determine:
1. Intent
2. Urgency: Low, Medium, or High
3. Whether a reply is required
4. A short summary

Return exactly in this format, with no markdown:

Intent: ...
Urgency: ...
Needs Reply: Yes or No
Summary: ..."""
    text = str(llm.invoke(prompt).text)
    print("\nGemini says:\n" + text)
    return parse_reply(text)


# ---------- Step 6: node 2, decide (no model, plain rules) ----------
def decide_action(state: EmailState):
    print("\n🔀 NODE: decide_action")
    if "newsletter" in state["intent"].lower():   # practice task: newsletters are always ignored
        action = "no_action"
    elif state["urgency"].lower() == "high":      # checked first: urgent goes to a person
        action = "flag_for_review"
    elif state["needs_reply"]:
        action = "draft_reply"
    else:
        action = "no_action"
    print(f"Decision: {action}")
    return {"action": action}


# ---------- Step 7: nodes 3 and 4 ----------
def draft_reply(state: EmailState):
    print("\n✍️ NODE: draft_reply")
    prompt = f"""You are helping me reply to an email.

Original email:
From: {state["sender"]}
Subject: {state["subject"]}
Body:
{state["body"]}

Write a concise, professional reply.
Rules:
- Do not invent facts.
- Do not make commitments that are not present.
- Be polite.
- Keep it short.
- Return only the email body."""
    draft = str(llm.invoke(prompt).text)
    print("\nDraft generated:\n" + "-" * 50 + "\n" + draft + "\n" + "-" * 50)
    return {"draft_reply": draft}  # stored for a person to review, never sent


def flag_for_review(state: EmailState):
    print("\n🚨 NODE: flag_for_review")
    print("\n⚠️ IMPORTANT EMAIL")
    print("Subject:", state["subject"])
    print("Urgency:", state["urgency"])
    print("Summary:", state["summary"])
    return {}


def log_result(state: EmailState):
    """Practice task: every route passes through here before the end."""
    print(f"\n📝 NODE: log_result -> action={state['action']} | subject={state['subject']}")
    return {}


# ---------- Step 8: route and build the graph ----------
def route_after_decision(state: EmailState):
    if state["action"] == "draft_reply":
        return "draft_reply"
    if state["action"] == "flag_for_review":
        return "flag_for_review"
    return "end"


builder = StateGraph(EmailState)
builder.add_node("classify", classify_email)
builder.add_node("decide", decide_action)
builder.add_node("draft_reply", draft_reply)
builder.add_node("flag_for_review", flag_for_review)
builder.add_node("log_result", log_result)

builder.add_edge(START, "classify")
builder.add_edge("classify", "decide")
builder.add_conditional_edges("decide", route_after_decision, {
    "draft_reply": "draft_reply",
    "flag_for_review": "flag_for_review",
    "end": "log_result",
})
builder.add_edge("draft_reply", "log_result")
builder.add_edge("flag_for_review", "log_result")
builder.add_edge("log_result", END)
graph = builder.compile()


# ---------- Step 9: run it ----------
def run(email_data):
    initial_state = {**email_data, "intent": "", "urgency": "", "needs_reply": False,
                     "summary": "", "email_context": "", "draft_reply": "", "action": ""}
    print("\n🚀 Starting LangGraph... Subject:", email_data["subject"])
    result = graph.invoke(initial_state)
    print("\n" + "=" * 60 + "\nFINAL RESULT\n" + "=" * 60)
    print("Intent:", result["intent"])
    print("Urgency:", result["urgency"])
    print("Needs reply:", result["needs_reply"])
    print("Action:", result["action"])
    print("=" * 60)


if __name__ == "__main__":
    if GMAIL_ADDRESS and GMAIL_APP_PASSWORD:
        emails = [get_latest_email()]
    else:
        print("No Gmail details in .env, so using 3 sample emails.")
        emails = SAMPLE_EMAILS
    for e in emails:
        run(e)

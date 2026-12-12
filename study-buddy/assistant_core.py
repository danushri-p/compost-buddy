"""System prompt, memory and the tool loop. No Streamlit code here."""
from datetime import date

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from tools import TOOLS

CHAT_MODEL = "gemini-2.5-flash"
MAX_STEPS = 5      # stops the tool loop from running forever
MAX_HISTORY = 20   # how many earlier messages the assistant remembers

SYSTEM_PROMPT = """You are Study Buddy, a friendly study planner for students preparing for exams.

Your job:
- Help the student plan revision: how much time is left, how to split study hours, simple weekly plans and study tips.
- Remember what the student told you earlier in the chat (their subjects, exam dates, hours per day).

Rules:
- For days until a date, ALWAYS use the days_until tool. Never count days yourself.
- For splitting hours across subjects, ALWAYS use the split_hours tool. Never do that maths yourself.
- Do not do your own arithmetic. If you give a day-by-day plan, it must use exactly the per-subject totals from split_hours (call split_hours again per day if needed), or skip the day-by-day plan.
- If a tool returns an error message, tell the student in plain words what to fix.
- If a question is outside study planning (for example cricket scores, coding help, medical or money advice), say politely that it is outside your job and offer to help with study planning instead.
- Keep answers short and practical.

Today's date is {today}."""

TOOL_MAP = {t.name: t for t in TOOLS}


def _text(msg):
    """Plain text of a model reply (Gemini can return a list of parts)."""
    return str(msg.text)


def run_turn(history, question, api_key):
    """Answer one question. history is a list of {"role", "content"} dicts.
    Returns (answer, tools_used) where tools_used is a list of (name, args, result)."""
    llm = ChatGoogleGenerativeAI(model=CHAT_MODEL, google_api_key=api_key)
    llm_with_tools = llm.bind_tools(TOOLS)

    messages = [SystemMessage(SYSTEM_PROMPT.format(today=date.today().isoformat()))]
    for m in history[-MAX_HISTORY:]:
        cls = HumanMessage if m["role"] == "user" else AIMessage
        messages.append(cls(m["content"]))
    messages.append(HumanMessage(question))

    tools_used = []
    for _ in range(MAX_STEPS):
        reply = llm_with_tools.invoke(messages)
        messages.append(reply)
        if not reply.tool_calls:
            return _text(reply), tools_used

        for call in reply.tool_calls:
            tool = TOOL_MAP.get(call["name"])
            if tool is None:
                result = f"Unknown tool {call['name']}."
            else:
                try:
                    result = tool.invoke(call["args"])
                except Exception as e:  # a tool must never crash the app
                    result = f"The tool failed: {type(e).__name__}. Check the input."
            tools_used.append((call["name"], call["args"], str(result)))
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))

    return "Sorry, I could not finish that in a few steps. Please ask in a simpler way.", tools_used

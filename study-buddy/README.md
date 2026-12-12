# 📚 Study Buddy: an exam revision planner

A chat assistant for students preparing for exams. It remembers what you tell it (your subjects, exam dates, hours you can study), uses two tools for the exact parts (counting days and splitting hours) and politely says when a question is outside its job.

**Live app:** https://YOUR-APP.streamlit.app

## How to use it
1. Paste your own free Gemini API key in the sidebar ([get one here](https://aistudio.google.com/apikey)). It stays in your browser session only and is never saved or printed.
2. Tell it your subjects and exam date, then ask things like *"How many days do I have left?"* or *"Split 20 hours across my subjects, Maths needs double."*
3. Open **Tools used** under an answer to see which tool ran, with what input and what it returned.

## Tools (`tools.py`)
| Tool | What it does | Example question |
|------|--------------|------------------|
| `days_until(exam_date)` | Days and weeks from today until a YYYY-MM-DD date. Rejects bad or impossible dates with a clear message | "My exam is on 2027-03-15. How long do I have?" |
| `split_hours(total_hours, subjects)` | Splits study hours across subjects, with optional weights like `Maths:2, Physics:1`. Rejects negative hours and bad weights | "I have 21 hours, Maths needs twice as much. How should I split it?" |

Both tools are plain offline Python: no internet and no extra keys.

## Extra feature
- **Download chat:** a sidebar button saves the conversation as a `.txt` study plan.
- **Clear chat** resets the memory.

## How it works
`assistant_core.run_turn` builds the message list (system prompt, last 20 messages, new question) and sends it to `gemini-2.5-flash` with the tools bound. If the model asks for a tool, the tool runs, its result goes back as a `ToolMessage` and the model is called again, up to 5 steps. The system prompt sets the job (study planning), forces the tools for days and hour splits, and tells it to decline off-topic questions.

## Run locally
```
python -m venv .venv
.venv\Scripts\activate        # Windows  (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
streamlit run app.py
```

## Tests
See [tests.md](tests.md): 6 scenarios, 6/6 after one fix.

## In my own words
**1. When the assistant gave a wrong answer, how did you find out whether the tool or the model was at fault?**

_Write 2 to 4 sentences yourself._

**2. Why did you choose these two tools, and what would go wrong if the model did that work without them?**

_Write 2 to 4 sentences yourself._

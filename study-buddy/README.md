# ðŸ“š Study Buddy: an exam revision planner

A chat assistant for students preparing for exams. It remembers what you tell it (your subjects, exam dates, hours you can study), uses two tools for the exact parts (counting days and splitting hours) and politely says when a question is outside its job.

**Live app:** https://danushri-p-compost-buddy-study-buddyapp-oc55si.streamlit.app/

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

I opened the Tools used box under the answer to see which tool ran, with what input, and what it returned. When I asked to split 21 hours with Maths getting double, the box showed split_hours was called with the right weights and returned the right numbers (10.5, 5.25, 5.25), so the tool was fine. The mistake was in the model's own day-by-day plan written after the tool, which added up to 12.5 hours of Maths, so I fixed the system prompt instead of the tool.

**2. Why did you choose these two tools, and what would go wrong if the model did that work without them?**

Counting days to an exam and splitting hours are the two things a student planner needs most, and both are exact maths that a language model is bad at. Without days_until, the model does not reliably know today's date and can miscount across months, and it would happily accept an impossible date like 31 February. Without split_hours, the totals can quietly stop adding up, which is exactly what happened when the model did its own arithmetic in my test.

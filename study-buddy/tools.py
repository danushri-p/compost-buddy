"""The assistant's tools: small offline Python functions the model can call.
Test one on its own:  python -c "from tools import days_until; print(days_until.invoke({'exam_date': '2027-03-15'}))"
"""
from datetime import date, datetime

from langchain_core.tools import tool


@tool
def days_until(exam_date: str) -> str:
    """Count how many days and weeks are left from today until a date written as YYYY-MM-DD, such as an exam date."""
    try:
        target = datetime.strptime(exam_date.strip(), "%Y-%m-%d").date()
    except ValueError:
        return f"Could not read '{exam_date}'. Please give the date as YYYY-MM-DD, for example 2027-03-15."
    days = (target - date.today()).days
    if days < 0:
        return f"{target:%d %B %Y} was {-days} days ago, so it has already passed."
    if days == 0:
        return f"{target:%d %B %Y} is today."
    weeks, rest = divmod(days, 7)
    return f"{days} days left until {target:%d %B %Y} (about {weeks} weeks and {rest} days)."


@tool
def split_hours(total_hours: float, subjects: str) -> str:
    """Split a number of study hours across subjects; give subjects comma-separated, optionally with weights like 'Maths:2, Physics:1'."""
    if total_hours <= 0 or total_hours > 200:
        return "Total hours must be more than 0 and at most 200."

    parts = [p.strip() for p in subjects.split(",") if p.strip()]
    if not parts:
        return "Please give at least one subject, for example 'Maths, Physics'."

    weighted = []
    for p in parts:
        name, _, weight = p.partition(":")
        try:
            w = float(weight) if weight.strip() else 1.0
        except ValueError:
            return f"Could not read the weight in '{p}'. Use a number, like 'Maths:2'."
        if w <= 0:
            return f"The weight for '{name.strip()}' must be more than 0."
        weighted.append((name.strip(), w))

    total_weight = sum(w for _, w in weighted)
    lines = [f"- {name}: {round(total_hours * w / total_weight, 2):g} hours" for name, w in weighted]
    return f"Split of {total_hours:g} hours:\n" + "\n".join(lines)


TOOLS = [days_until, split_hours]

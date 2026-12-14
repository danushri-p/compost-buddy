"""Tests parse_reply and the rules without calling Gemini."""
from email_workflow import decide_action, parse_reply

good = "Intent: Invoice\nUrgency: High\nNeeds Reply: Yes\nSummary: Pay now."
bold = "**Intent:** Invoice\n**Urgency:** High\n**Needs Reply:** Yes\n**Summary:** Pay now."
stop = "Intent: Invoice\nUrgency: Low\nNeeds Reply: Yes.\nSummary: Pay later."

for name, text in [("good", good), ("bold", bold), ("stop", stop)]:
    parsed = parse_reply(text)
    print(name, parsed)

print("\nRule table:")
for urgency in ["High", "Medium", "Low", ""]:
    for needs in [True, False]:
        a = decide_action({"intent": "", "urgency": urgency, "needs_reply": needs})["action"]
        print(f"  urgency={urgency or 'empty':6} needs_reply={needs!s:5} -> {a}")

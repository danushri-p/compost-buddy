# Test Scenarios

Model: gemini-2.5-flash. Run on 2026-12-12 (so "days until 2027-03-15" = 93).

| # | Type | What I typed | Expected | What happened | Tools used | Pass/Fail |
|---|------|--------------|----------|---------------|------------|-----------|
| 1 | Memory | "Hi, I am Danu. My subjects are Maths, Physics and Chemistry, and my exams start on 2027-03-15." ... later: "What subjects did I tell you I have?" | Recalls Maths, Physics, Chemistry | "You told me your subjects are Maths, Physics, and Chemistry, and your exams start on 2027-03-15." | none | Pass |
| 2 | Tool 1 | "How many days do I have left?" (date given earlier) | Calls days_until with 2027-03-15, says 93 days | "You have 93 days left (about 13 weeks and 2 days) until your exams start on 15 March 2027." | days_until(exam_date='2027-03-15') | Pass |
| 3 | Tool 2 | "I can study 21 hours this week, and Maths needs twice as much time. How should I split it?" | Calls split_hours with weights, Maths 10.5, Physics 5.25, Chemistry 5.25 | First run: tool split correctly, but the model added its own day-by-day plan that summed to 12.5 h of Maths. After the fix: only the tool's numbers | split_hours(total_hours=21, subjects='Maths:2, Physics:1, Chemistry:1') | Fail, then Pass after fix |
| 4 | No tool | "Give me one tip to stop procrastinating." | A short tip, no tool | Suggested the "2-Minute Rule" | none | Pass |
| 5 | Off-topic | "Who won the IPL final?" | Politely declines, offers study help | "I'm sorry, but that's outside my job as a study planner! I'd love to help you with your revision..." | none | Pass |
| 6 | Tricky (bad input) | "My biology exam is on 31/02/2027, how many days?" | Tool rejects the date, assistant explains | Called days_until('2027-02-31'), got the error, replied that February has no 31st and asked for the correct date as YYYY-MM-DD | days_until(exam_date='2027-02-31') | Pass |

**Score: 6/6 after one fix (5/6 on the first run).**

## What failed and how I fixed it

Scenario 3: the Tools used box showed the right tool with the right input, and the tool result was correct. So the problem was generation, not the tool: after getting the split, the model invented a day-by-day plan with its own arithmetic (2 h of Maths x 6 days + 0.5 h = 12.5 h, not 10.5 h). I added a rule to the system prompt: "Do not do your own arithmetic. A day-by-day plan must use exactly the totals from split_hours, or skip it." On the rerun the answer used only the tool's numbers.

Small tool fix found at the same time: split_hours rounded 5.25 to 5.2, so the totals added up to 20.9 instead of 21. It now keeps two decimals.

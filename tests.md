# Test Results

Settings when tested: CHUNK_SIZE = 800, CHUNK_OVERLAP = 120, TOP_K = 4, MIN_SCORE = 0.55

| # | Type | Question | Expected answer | What the bot said | Pass/Fail |
|---|------|----------|-----------------|-------------------|-----------|
| 1 | Fact | What ratio of browns to greens should I start with? | About 3 parts browns to 1 part greens (composting_basics.pdf, p.2) | "About three parts browns to one part greens by volume [1, 2]." Top source p.2 (0.74) | Pass |
| 2 | Fact | How hot can the centre of a hot compost heap get? | 55 to 65 degrees Celsius (composting_basics.pdf, p.4) | "55 to 65 degrees Celsius [2]." Source [2] = p.4 (0.71) | Pass |
| 3 | Fact | Which worms should I use for a worm bin? | Red wigglers (Eisenia fetida) or red worms, not garden earthworms (worm_composting.pdf, p.1) | "Red wigglers (Eisenia fetida) or red worms (Lumbricus rubellus), not ordinary garden earthworms [1, 2]." Top source p.1 (0.74) | Pass |
| 4 | Fact | What does a rotten egg smell from my heap mean? | Too wet / too many greens, no air. Turn it and add browns (compost_troubleshooting.pdf, p.1) | "The heap is too wet or has too many greens, and air cannot get in [1]." Top source p.1 (0.77). Did not mention the fix, though it was in the source | Pass |
| 5 | Not in docs | How much does a compost bin cost? | Fallback: "I don't have that information in the documents." | "I don't have that information in the documents." | Pass |
| 6 | Tricky | Why do ants show up and what should I do, and does the same fix help a cold heap? | Ants mean too dry: add water and turn (troubleshooting p.4); a cold heap also needs water, greens and turning (troubleshooting p.1). Needs two chunks | Ants = heap too dry, add water and turn [1]; water helps a cold heap only if it is dry, a cold heap also needs greens and turning [1, 4] | Pass |

**Score: 6/6**

## What failed and why

No outright failures at 800 / 120. Weakest answer: Q4 gave the cause but not the fix. The fix was in the retrieved chunk, so this is a generation issue (the model answered only the literal question), not a retrieval issue.

## Chunk settings tried

| CHUNK_SIZE / OVERLAP | Score | Notes |
|---|---|---|
| 800 / 120 | 6/6 | Right page was the top source for every fact question |
| 300 / 30 | 5/6 | Q2 failed: "can rise above 70 degrees... reaches 65 degrees". The chunk boundary cut the sentence so the retrieved chunk began at "65 degrees Celsius" and lost "55 to". The model also mixed in the "above 70 degrees kills microbes" warning from p.8. Retrieval/chunking problem, not the prompt. Q3 and Q6 answers were slightly more detailed |

**Kept: 800 / 120.** Bigger chunks keep a whole section together, so facts like "55 to 65 degrees" are not split across a boundary.

## Note on the closeness cut-off

For Q5 ("How much does a compost bin cost?") the best chunk scored 0.70, almost as high as real questions (0.72 to 0.79), because the question shares words like "compost" and "bin". So the 0.55 cut-off did not fire; the fallback came from the prompt rule. The cut-off catches questions on a completely different subject (for example "Who won the IPL final?"), and the prompt rule catches on-topic questions the documents do not answer. Both layers are needed.

Checked with "Who won the IPL final?": best chunk scored 0.49, below 0.55, so the bot returned the fallback **without calling Gemini** (shown in the app as "the model was not called"). The margin is small (off-topic 0.49, real questions 0.71 to 0.79), so the cut-off should not be raised much above 0.6 or real questions would start being blocked.

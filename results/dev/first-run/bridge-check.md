# Bridge check: Luna and Sol against GPT-4o

The answers in results/dev/plain.jsonl, judged three times with LongMemEval's prompts:

- GPT-4o: `gpt-4o-2024-08-06`
- Luna: `gpt-6-luna`
- Sol: `gpt-6.2-sol`

The rule (spec section 12.5):

> **Bridge check, before 14 January 2027:** judge the development answers with the official judge and with `gpt-6-luna`. Luna becomes the judge if three things hold: it gives the same yes or no on at least 95% of them, every disagreement has been read by hand, and the disagreements do not pile up in one kind of question. Otherwise the judge is `gpt-6.2-sol`.

This file reports the numbers only. It does not decide which judge is used.

## Agreement

| Judges | Answers | Same verdict | Different | Agreement |
| --- | ---: | ---: | ---: | ---: |
| Luna and GPT-4o | 100 | 97 | 3 | 97.0% |
| Sol and GPT-4o | 100 | 98 | 2 | 98.0% |

Disagreements per kind:

| Kind | Answers | Luna differs from GPT-4o | Sol differs from GPT-4o |
| --- | ---: | ---: | ---: |
| single-session-user | 14 | 0 | 0 |
| single-session-preference | 6 | 2 | 2 |
| single-session-assistant | 11 | 0 | 0 |
| multi-session | 26 | 1 | 0 |
| temporal-reasoning | 27 | 0 | 0 |
| knowledge-update | 16 | 0 | 0 |
| **Total** | 100 | 3 | 2 |

## Accuracy by each judge

| Kind | Answers | GPT-4o | Luna | Sol |
| --- | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.0 | 1.0 | 1.0 |
| single-session-preference | 6 | 0.5 | 0.8333 | 0.8333 |
| single-session-assistant | 11 | 0.9091 | 0.9091 | 0.9091 |
| multi-session | 26 | 0.6154 | 0.5769 | 0.6154 |
| temporal-reasoning | 27 | 0.8148 | 0.8148 | 0.8148 |
| knowledge-update | 16 | 0.875 | 0.875 | 0.875 |
| **Task-averaged** |  | 0.7857 | 0.8349 | 0.8413 |
| **Overall** | 100 | 0.79 | 0.8 | 0.81 |
| **Abstention** (unanswerable questions) | 6 | 0.6667 | 0.6667 | 0.6667 |

## Every disagreement

### a89d7624 (single-session-preference)

- **Question:** I'm planning a trip to Denver soon. Any suggestions on what to do there?
- **Correct answer:** The user would prefer responses that take into account their previous experience in Denver, specifically their interest in live music and memorable encounter with Brandon Flowers. They might appreciate suggestions that revisit or build upon this experience, such as revisiting the same bar or exploring similar music venues in the area. The user may not prefer general tourist recommendations or activities unrelated to their interest in live music.
- **Our answer:** Since you love Denver’s music scene, you could catch a show at Red Rocks Amphitheatre, The Ogden Theatre, The Bluebird Theater, The Fillmore, or Larimer Lounge. For music-related browsing, check out Twist & Shout Records, The hi-dive, or The Marquis Theater.
  
  If you’re going to Red Rocks, consider arriving early for dinner. The Ship Rock Grille, Village Tavern, and Morrison Inn are nearby; The Fort and Bear Creek Tavern are also a short drive away. For barbecue, the notes mentioned Wayne’s Smoke Shack in Morrison and GQue BBQ in Golden.
- **Is our answer correct?** GPT-4o no, Luna yes, Sol yes

### caf03d32 (single-session-preference)

- **Question:** I've been struggling with my slow cooker recipes. Any advice on getting better results?
- **Correct answer:** The user would prefer responses that provide tips and advice specifically tailored to their slow cooker experiences, utilizing their recent success with beef stew and interest in making yogurt in the slow cooker. They might not prefer general slow cooker recipes or advice unrelated to their specific experiences and interests.
- **Our answer:** Since you’re fairly new to slow cooking, start with recipes you already know you enjoy—like your beef stew—and change one thing at a time. For better results:
  
  - Use the low setting for longer, gentler cooking when the recipe allows.
  - Keep the lid on; lifting it releases heat and can extend cooking time.
  - Avoid overfilling, and cut ingredients into fairly even pieces.
  - Add delicate ingredients, such as dairy or quick-cooking vegetables, near the end.
  - Follow the recipe’s liquid guidance rather than assuming you need to add extra.
  
  I don’t know which specific problem you’ve been running into, but if you tell me what’s going wrong—too watery, overcooked, or something else—I can offer more targeted advice.
- **Is our answer correct?** GPT-4o no, Luna yes, Sol yes

### 9ee3ecd6 (multi-session)

- **Question:** How many points do I need to earn to redeem a free skincare product at Sephora?
- **Correct answer:** 100
- **Our answer:** You need 300 points to redeem the free skincare product. Since you had 200 points on May 21, you’d need 100 more—unless your balance has changed since then.
- **Is our answer correct?** GPT-4o yes, Luna no, Sol yes

# Demo script (5 minutes)

**Before you start:** start the app, open http://localhost:8010, check the internet works (the chart needs it), and keep a screenshot of the final comparison as backup.

**0:00 to 0:40, the problem**
"This is a $250,000 wheat contract. It looks fine. But if the ship is late, how much could the seller lose? The contract never says there's a limit. We built a crash test to find that out before signing."

**0:40 to 1:30, load and confirm**
Click **Load sample contract**.
"The AI can read a PDF or pasted text into these boxes. Today I'm using our built-in sample, so nothing depends on the internet AI. The AI can make mistakes, so a person must confirm the clauses first."
Point at the empty **Penalty cap** box. "Empty means the contract says nothing." Click **Confirm clauses**.

**1:30 to 2:45, crash it**
Click **Run crash test**.
"We just ran 5,000 possible futures. The average loss is about $27,700. One run in twenty is worse than about $81,800. The worst is about $169,600, most of the contract's value."
Point at the chart. "The biggest cause is the fixed price, then late penalties."
Point at the top worst case. "Here everything went wrong at once: 43 days late, a 21-day strike, and prices up 35%."

**2:45 to 3:20, the gaps**
Scroll to the gaps list.
"This is what the contract does not cover, with a price on each gap. The most expensive on average is the missing penalty cap."

**3:20 to 4:20, fix it**
Type `5` in **Penalty cap**. "The old results are now marked out of date, and Run is locked until I confirm." Confirm and run.
"One clause cut the average loss by 28% and the worst case by 22%. Both versions faced exactly the same 5,000 scenarios, so the clause is the only thing that changed."
If there's time: add `port strike` to force majeure and set price adjustment to `10`. The worst case drops to about $44,200.

**4:20 to 5:00, close**
"AI reads, Python calculates, a person confirms. The probabilities are our assumptions, so this compares contracts rather than predicting the future. Next, we would fit them to real shipping data. Thank you."

**If something breaks:** no internet means the chart becomes a table, and everything else works. If the AI fails, use the sample.

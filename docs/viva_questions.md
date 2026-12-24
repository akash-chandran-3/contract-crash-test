# 10 likely viva questions

**1. What does your project do, in one line?**
It tests a trade contract against thousands of possible problems and shows what they could cost the seller, before anyone signs.

**2. Where do you use AI, and why not for the calculations?**
Only to turn contract text into fields. AI can give a different or wrong answer each time. Money calculations must be repeatable and testable, so they are plain Python.

**3. What if the AI invents a clause?**
There are three checks: its quote must appear in the contract or the value is marked low confidence, Pydantic rejects invalid values, and the user must confirm before running. A real quote can still be misread, which is why the user has the final say.

**4. What is Monte Carlo simulation?**
Trying many random situations and studying the spread of results. We draw 5,000 combinations of delay, strike, price change and moisture, then calculate the loss in each.

**5. Why use a fixed seed?**
The same seed gives the same scenarios every time. Results are repeatable, and before and after face identical disruptions, so any difference comes from the clauses.

**6. What does the 95th percentile mean?**
95% of runs lose that amount or less, so about 1 in 20 is worse. It shows a bad but realistic day, while the average hides extremes and the worst case is a single run.

**7. Work through the late penalty.**
1,000 tonnes × $250 = $250,000. At 0.5% a day for 30 days that is 15%, or $37,500. A 5% cap limits it to $12,500.

**8. Where do your probabilities come from?**
They are our assumptions, such as a 35% chance of delay and 10% chance of a strike. So the dollar figures are illustrative, and the tool is best for comparing versions of a contract. The next step is fitting them to real data.

**9. How do you put a price on something that is not in the contract?**
We run the same scenarios twice, once as written and once with a typical fix. The difference is the exposure. Fixes overlap, so the exposures cannot be added together.

**10. Does a penalty cap really remove risk?**
No, it moves risk from the seller to the buyer. We only show the seller's side, so a buyer would see it differently. Showing both sides is a next step.

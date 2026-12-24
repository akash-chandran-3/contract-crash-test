# Slide outline (6 slides)

## 1. Problem: contracts hide their worst day
- A seller signs a $250,000 wheat contract that looks normal
- One long delay, strike or price jump can cost over half its value
- The danger is often in what the contract does not say
- **Visual:** the sample contract with an empty box labelled "penalty cap?"

## 2. Approach: crash-test the contract before signing
- Read the clauses, confirm them, simulate 5,000 disruptions, fix, rerun
- AI reads. Python calculates. The user confirms.
- **Visual:** those five steps as a simple flow

## 3. Architecture: AI is kept away from the maths
- One web page, a FastAPI server, a SQLite database
- Groq is called only to turn text into fields
- Every AI value needs a quote that really appears in the contract
- **Visual:** page → FastAPI → (Groq reader | simulation engine | gap detector) → SQLite

## 4. Demo: one missing sentence
- Load the sample, run it, add a 5% penalty cap, run again
- **Visual:** live app, with a screenshot of the comparison table as backup

## 5. Outcome: the same storms, a safer contract

| Seller's loss | Original | 5% cap | All three gaps fixed |
|---|---|---|---|
| Average | $27,665 | $20,033 | $13,679 |
| 95th percentile | $81,825 | $66,649 | $37,500 |
| Worst case | $169,602 | $132,829 | $44,223 |

- Footnote: illustrative probabilities, not a forecast

## 6. Next steps
- Fit probabilities to real shipping, price and quality data
- Model linked disruptions and more clauses, such as payment default
- Show the buyer's side, to support fair negotiation

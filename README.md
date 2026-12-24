# Contract Crash Test

Upload a commodity trade contract, run it through 5,000 simulated disruptions, and see what it could cost the seller, which clause causes each loss, and what the contract forgets to cover. Then edit a clause, rerun, and compare.

## Run it

Needs Python 3.10 or newer. In PowerShell, from this folder:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --port 8010
```

Open http://localhost:8010 and click **Load sample contract**. No API key is needed for this.

To read your own contracts with AI, set a Groq key in the same terminal before starting the app:

```powershell
$env:GROQ_API_KEY = "your-key-here"
```

`GROQ_MODEL` changes the model (default `openai/gpt-oss-120b`, because Groq retired its Llama chat models in August 2026). Contract text is sent to Groq, so do not upload confidential contracts.

Run the tests with `.venv\Scripts\python -m pytest`. They need no key.

## How it works

1. **Read:** the AI turns contract text into draft fields. Each value needs a quote; if the quote is not in the contract, the value is marked low confidence.
2. **Confirm:** the user corrects the fields. Only confirmed contracts can be run.
3. **Simulate:** plain Python calculates the loss in each scenario. No AI is involved.
4. **Find gaps:** each missing clause is priced by rerunning the same scenarios with a typical fix.
5. **Compare:** the edited contract is shown against the original.

| File | Job |
|---|---|
| `app/schema.py` | Contract fields and validation |
| `app/extract.py` | PDF and AI reading (the only AI code) |
| `app/engine.py` | Loss formulas and simulation |
| `app/gaps.py` | Missing clauses and their cost |
| `app/db.py` | SQLite storage |
| `app/main.py` | API endpoints |
| `static/index.html` | The web page |
| `data/` | Sample contract as JSON and as readable text |

## Loss formulas

Contract value = quantity × price. All losses are the seller's.

- **Late delivery:** value × daily % × days late, up to the cap.
- **Port strike:** the extra late penalty caused by strike days, or zero if port strikes are force majeure.
- **Moisture:** value × discount % × points over the limit.
- **Price:** value × market rise %, limited to the price adjustment threshold if there is one.

## Assumptions and limits

- Disruption probabilities are illustrative, not fitted to real data. They are constants at the top of `app/engine.py`.
- If a clause is missing, the engine assumes 1% per day for lateness, a 14% moisture limit, and a 20% loss when wet cargo is rejected.
- Scenarios are drawn independently. In reality, disruptions can be linked.
- Only these clauses are modelled. "No gaps found" does not mean a contract is safe.
- This is a decision aid, not legal advice.

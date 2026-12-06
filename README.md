# Glow Beauty Salon - Booking App (Local Security Test)

A small Flask + SQLite booking app with two roles (customer, staff), built to practise
testing for **IDOR / broken access control** (changing an ID in the URL).

## IMPORTANT: scope and data
- **All data in this project is generated sample data.** Every customer name, phone number,
  email and booking note is fake and created by `seed.py`. No real customer data is used.
- **All testing was done only on the intern's own machine** (`127.0.0.1`), against this app,
  which I built myself. No other system, website or network was tested.
- The detail page is **intentionally vulnerable by default** so the issue can be demonstrated.
  Do not deploy this app anywhere.

## Run steps
```bash
git clone <your-repo-url> && cd glow-booking
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python seed.py          # creates glow.db with fake customers and bookings
python app.py           # runs at http://127.0.0.1:5000
```

Sample logins (password for all: `demo123`):

| Username | Role | Owns bookings |
|---|---|---|
| customerA | customer | 101, 102 |
| customerB | customer | 201, 202 |
| customerC | customer | 301 |
| staff1 | staff | sees all |

## Reproduce the test
1. Start the app (above), then in another terminal: `./run_idor_test.sh evidence_vulnerable.txt`
   (logs in as customerA with curl, opens own booking 101, then requests 201 and 301).
2. Or manually in a browser: log in as `customerA`, open `/bookings/101`, change the URL to `/bookings/201`.
3. To see the fix: stop the app, run `SECURE=1 python app.py`, repeat; other customers' bookings return `403`.

## Files
- `app.py`, `templates/` - the app
- `seed.py` - sample-data script (fake customers + bookings)
- `run_idor_test.sh` - records every request/response with curl
- `FINDINGS.md` - write-up with evidence; `evidence_vulnerable.txt` / `evidence_fixed.txt` - raw logs

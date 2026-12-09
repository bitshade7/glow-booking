# Glow Beauty Salon - Booking App (Local Security Test)

A small Flask + SQLite booking app with three roles (customer, staff, owner), built to practise testing for
broken access control (IDOR), role-restriction failures and session problems.

## IMPORTANT: scope and data
- **All data in this project is generated sample data.** Every name, phone number, email, address and note is
  fake and created by `seed.py`. No real customer data is used.
- **All testing was done only on the intern's own machine** (`127.0.0.1`), against this app, which I built myself.
  No other system, website or network was tested.
- The app is **intentionally vulnerable by default** so findings can be shown. Do not deploy it anywhere.

## Run steps
```bash
pip install -r requirements.txt
python seed.py          # creates glow.db with fake users and bookings
python app.py           # http://127.0.0.1:5000  (vulnerable mode)
```
Fixed mode, for the retest: `SECURE=1 python app.py` (PowerShell: `$env:SECURE="1"; python app.py`).

Logins (password for all: `demo123`):

| Username | Role | Owns |
|---|---|---|
| customerA | customer | client #2, bookings 101, 102 |
| customerB | customer | client #3, bookings 201, 202 |
| customerC | customer | client #4, booking 301 |
| staff1 | staff | sees all |
| owner1 | owner | sees all + owner pages |

## Reproduce every finding
**Quick way (all findings at once).** With the app running in one terminal, open a second terminal in the same folder:
```bash
python run_tests.py evidence_task2_vulnerable.txt     # needs only Python, works on Windows
python build_findings.py                              # rebuilds FINDINGS_TASK2.md from your own run
```
Stop the app, start it with `SECURE=1`, run `python run_tests.py evidence_task2_fixed.txt`, then
`python build_findings.py` again to include the retest table. `FAIL` = vulnerability present, `PASS` = secure.

**By hand in a browser** (vulnerable mode; to log out and in again, use the Logout link):

| Finding | Steps | What you should see |
|---|---|---|
| F-01 booking IDOR | Log in as `customerA`, open `/bookings/101`, change the URL to `/bookings/201` | Customer B's booking and details (fixed: 404) |
| F-02 API IDOR | Still as customerA, open `/api/bookings/201` | JSON with Customer B's name, email, phone (fixed: 404) |
| F-03 client IDOR | As customerA, open `/clients/3` | Customer B's record with staff-only notes (fixed: 404) |
| F-04 customer on staff page | As customerA, open `/staff/dashboard` (no link is shown, type the address) | Every client's details and notes (fixed: 403) |
| F-05 staff on owner page | Log in as `staff1`, open `/owner/revenue` | Revenue figures (fixed: 403) |
| F-06 session after logout | Log in as customerA, press F12 > Application > Cookies, copy the `session` value. Click Logout. Put the copied value back as the `session` cookie and open `/bookings` | Still logged in as customer A (fixed: sent to login) |
| F-07 cookie flags | Log in, F12 > Network > the `login` request > Response Headers > `Set-Cookie` | `HttpOnly` only; no `SameSite` or `Secure` (fixed: `SameSite=Lax`) |

## Files
- `app.py`, `templates/`: the app (set `SECURE=1` for the fixed version)
- `seed.py`: sample-data script (fake users, bookings, notes)
- `run_tests.py`: runs all tests and records every request and response; `build_findings.py`: builds the findings file
- `FINDINGS_TASK2.md`: 7 ranked findings with evidence; `evidence_task2_vulnerable.txt`, `evidence_task2_fixed.txt`: full logs
- `ARCHITECTURE.md`: trust boundaries and the fix trade-off
- Task 1 files (`FINDINGS.md`, `evidence.txt`) are kept as they were.

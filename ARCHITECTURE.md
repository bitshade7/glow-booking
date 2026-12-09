# Architecture note - Glow Beauty Salon booking app

All data is generated sample data; everything was tested on my own machine only (127.0.0.1).

## Trust boundaries

```
 [ Browser ]  ──(B1)──▶  [ Flask app ]  ──(B2)──▶  [ SQLite database ]
  untrusted               enforces rules            trusted only by the app
```

**Browser (untrusted).** The user controls everything that leaves it: the URL and its ID numbers, form fields and the session cookie. Hiding a menu link does not protect anything, because a user can type any address. Flask's session cookie is signed, so it cannot be edited without the secret key, but it is stored in the browser, so a copy can be kept and replayed (finding F-06).

**Boundary B1: browser to app.** Every request crossing here must be treated as hostile. The app has to answer three questions on the server for every request: who is this (login), what role do they have, and does this specific record belong to them. Findings F-01 to F-05 are all failures at B1: the app checked "logged in" but not "is it yours" or "is your role allowed".

**App (the enforcement point).** The only place that can decide who sees what. The database cannot do it, because it does not know who the person is.

**Boundary B2: app to database.** Only the app talks to the database, using parameterised queries (no string-built SQL). The database trusts the app completely and returns whatever it is asked for, so the ownership check must happen in the app before the data is sent back.

**Known limits of this lab:** the secret key is hard-coded in `app.py` (fine for a local test; anyone with it could forge a session), and the app runs over plain HTTP, so the cookie `Secure` flag cannot be tested here.

## Fix decision for the biggest issue (IDOR, F-01 to F-03)

**Decision:** one shared helper, `own_or_abort()`, runs on the server after the record is loaded. If a customer asks for a record that is not theirs, the app returns **404 Not Found** (not 403) and writes a warning to the log. Staff and owner are not restricted.

**Trade-off:** 404 does not confirm that someone else's booking exists, so an attacker cannot tell which IDs are real. The cost is that a genuine "access denied" is harder to tell apart from a typo, which makes debugging and customer support harder; I accepted that and logged each denial so the information is still available to the team.

**Alternatives rejected:**
- *Random IDs (UUIDs) instead of 101, 201...* They make guessing harder but are not a control: a leaked or shared link would still work for anyone. Useful as extra protection, not as the fix.
- *403 Forbidden:* clearer, but it confirms the record exists.
- *Check in each route separately:* simple for a small app, but it is how the API route was missed. The shared helper reduces that risk, though a new route could still forget to call it, so tests (`run_tests.py`) must cover every new route.

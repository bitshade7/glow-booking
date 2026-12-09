# Findings - Glow Beauty Salon booking app (Task 2)

**Scope:** tested only on my own machine (127.0.0.1), against my own app, using generated fake data. Evidence below is copied from `evidence_task2_vulnerable.txt`; the full request/response log is in that file.

## Route map: who should reach what

| Route | Who should reach it |
|---|---|
| `/login`, `/logout` | everyone (logout: logged-in users) |
| `/bookings` | customer (own bookings only); staff and owner (all) |
| `/bookings/<id>`, `/api/bookings/<id>` | customer: own booking only; staff and owner: any |
| `/clients/<id>` | customer: own record only; staff and owner: any |
| `/staff/dashboard` | staff and owner only |
| `/owner/revenue`, `/owner/settings` | owner only |

Each route was tested as customer, staff, owner and logged-out user.

## Summary (ranked)

| ID | Severity | Issue | Route | Test |
|---|---|---|---|---|
| F-01 | **High** | IDOR: a customer can read another customer's booking (page) | `GET /bookings/<id>` | T1 |
| F-02 | **High** | IDOR: a customer can read another customer's booking through the API | `GET /api/bookings/<id>` | T2 |
| F-03 | **High** | IDOR: a customer can open another client's full record | `GET /clients/<id>` | T3 |
| F-04 | **High** | Broken role check: a customer can open the staff-only dashboard | `GET /staff/dashboard` | T4 |
| F-05 | **Medium** | Broken role check: staff can open the owner-only revenue page | `GET /owner/revenue` | T5 |
| F-06 | **Medium** | Session still works after logout | `GET /logout, then any page` | T8 |
| F-07 | **Low** | Session cookie missing SameSite and Secure attributes | `Set-Cookie on POST /login` | T9 |

## F-01 - IDOR: a customer can read another customer's booking (page)

**Severity:** High  
**Route:** `GET /bookings/<id>`  
**Test:** T1 (`run_tests.py`)

**Request and response (evidence):**

```text
--- REQUEST [KEY] ---
GET /bookings/201 HTTP/1.1
Host: 127.0.0.1:5000
Cookie: session=.eJwtyTsKgDAQBcCrhFcppPATv53oDTyAbOIGRGMgaiXeXQTbmRs7OUaL_jpO7ziITkQjBRIDOx9DIvjte_M_JE6_8v5RWuSpUWxVrRNdZpxYXVeFbUiR0YogcR0cpmVGmz0v9sEg2w.axldhw.lcwzEYrmKjxSglA9XTQoDEpP26I

<<< RESPONSE
HTTP/1.1 404 NOT FOUND
Content-Type: text/html; charset=utf-8

(HTML shown as extracted text)
404 Not Found
Not Found
The requested URL was not found on the server. If you entered the URL manually please check your spelling and try again.
```

**Impact in plain words:** Any logged-in customer can read other customers' appointments, phone numbers, emails and private notes just by changing the number in the address bar.

**Fix:** Check that the booking belongs to the logged-in customer on the server; otherwise return 404.

## F-02 - IDOR: a customer can read another customer's booking through the API

**Severity:** High  
**Route:** `GET /api/bookings/<id>`  
**Test:** T2 (`run_tests.py`)

**Request and response (evidence):**

```text
--- REQUEST [KEY] ---
GET /api/bookings/201 HTTP/1.1
Host: 127.0.0.1:5000
Cookie: session=eyJuYW1lIjoiQ3VzdG9tZXIgQSAoU2FyYSBEZW1vKSIsInJvbGUiOiJjdXN0b21lciIsInRva2VuIjoiZjkwM2VjZDRkM2JmOWFhNDNjODg0ZDkwNzBiNDc2ZmYiLCJ1c2VyX2lkIjoyfQ.axldhw.R_MOgk_omJKXi7rofgdSVlXZ2dA

<<< RESPONSE
HTTP/1.1 404 NOT FOUND
Content-Type: text/html; charset=utf-8

(HTML shown as extracted text)
404 Not Found
Not Found
The requested URL was not found on the server. If you entered the URL manually please check your spelling and try again.
```

**Impact in plain words:** The same private data comes back as JSON, which is easy to automate: a short script could download every booking in the salon by counting IDs upwards.

**Fix:** Use the same server-side ownership check on the API route (one shared helper for page and API).

## F-03 - IDOR: a customer can open another client's full record

**Severity:** High  
**Route:** `GET /clients/<id>`  
**Test:** T3 (`run_tests.py`)

**Request and response (evidence):**

```text
--- REQUEST [KEY] ---
GET /clients/3 HTTP/1.1
Host: 127.0.0.1:5000
Cookie: session=eyJuYW1lIjoiQ3VzdG9tZXIgQSAoU2FyYSBEZW1vKSIsInJvbGUiOiJjdXN0b21lciIsInRva2VuIjoiZTNjM2VmMTUxZjBhMjA5NDAyNWEwY2NlOWM0NDNmZWEiLCJ1c2VyX2lkIjoyfQ.axldhw.c-RGD9yJMhZzMvUV38O99hYf3Cc

<<< RESPONSE
HTTP/1.1 404 NOT FOUND
Content-Type: text/html; charset=utf-8

(HTML shown as extracted text)
404 Not Found
Not Found
The requested URL was not found on the server. If you entered the URL manually please check your spelling and try again.
```

**Impact in plain words:** A customer can see another client's address, loyalty points and the salon's private staff notes about them (here, a VIP discount). This is personal data leaking between customers.

**Fix:** Ownership check on client records; keep internal notes staff-only.

## F-04 - Broken role check: a customer can open the staff-only dashboard

**Severity:** High  
**Route:** `GET /staff/dashboard`  
**Test:** T4 (`run_tests.py`)

**Request and response (evidence):**

```text
--- REQUEST [KEY] ---
GET /staff/dashboard HTTP/1.1
Host: 127.0.0.1:5000
Cookie: session=eyJuYW1lIjoiQ3VzdG9tZXIgQSAoU2FyYSBEZW1vKSIsInJvbGUiOiJjdXN0b21lciIsInRva2VuIjoiNDU1YzUzN2JkNjIwYjY4NzIzOTk5ZjBhNTFkNzg2NTEiLCJ1c2VyX2lkIjoyfQ.axldiA.tIfdNNlV1spCB4Uy2HIrj4jm-34

<<< RESPONSE
HTTP/1.1 403 FORBIDDEN
Content-Type: text/html; charset=utf-8

(HTML shown as extracted text)
403 Forbidden
Forbidden
You don't have the permission to access the requested resource. It is either read-protected or not readable by the server.
```

**Impact in plain words:** The menu hides the Staff link from customers, but the server never checks the role. Anyone logged in as a customer who types the address sees every client's contact details and internal notes in one page.

**Fix:** Check the role on the server for every staff route (staff or owner only), not only in the menu.

## F-05 - Broken role check: staff can open the owner-only revenue page

**Severity:** Medium  
**Route:** `GET /owner/revenue`  
**Test:** T5 (`run_tests.py`)

**Request and response (evidence):**

```text
--- REQUEST [KEY] ---
GET /owner/revenue HTTP/1.1
Host: 127.0.0.1:5000
Cookie: session=.eJwVyk0OQDAUReGtyB0bVPx3D0YWIK_elQhFqkZi79Lp-c6LQzxhMYq_dmZjlGXJBnrHgBzh3BPeqSJHPDcesCio7KWpnRgaVRFKZ6q5rY2Wrte0PjfDtCps8f1aOh-m.axldiA.y1Y3BjeljS7H3NgQqQ9VFt-tvzo

<<< RESPONSE
HTTP/1.1 403 FORBIDDEN
Content-Type: text/html; charset=utf-8

(HTML shown as extracted text)
403 Forbidden
Forbidden
You don't have the permission to access the requested resource. It is either read-protected or not readable by the server.
```

**Impact in plain words:** The page blocks customers but not staff, so any staff member can see the owner's financial figures. Customers are still blocked, so the damage is limited to people already trusted as staff.

**Fix:** Allow the owner role only. The settings page already does this correctly.

## F-06 - Session still works after logout

**Severity:** Medium  
**Route:** `GET /logout, then any page`  
**Test:** T8 (`run_tests.py`)

**Request and response (evidence):**

```text
--- REQUEST [KEY] ---
# customer A logs out
GET /logout HTTP/1.1
Host: 127.0.0.1:5000
Cookie: session=eyJuYW1lIjoiQ3VzdG9tZXIgQSAoU2FyYSBEZW1vKSIsInJvbGUiOiJjdXN0b21lciIsInRva2VuIjoiYjkwZDhjMzdlODA0ZjFlYTJjYjg3MDkxMzUzZDZkNmEiLCJ1c2VyX2lkIjoyfQ.axldiQ.FYSQKtp8LEO_pXMu2RgXH55b6yw

<<< RESPONSE
HTTP/1.1 302 FOUND
Location: /login
Content-Type: text/html; charset=utf-8
Set-Cookie: session=; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; HttpOnly; Path=/; SameSite=Lax

(HTML shown as extracted text)
Redirecting...
Redirecting...
You should be redirected automatically to the target URL:
/login
. If not, click the link.

--- REQUEST [KEY] ---
# replaying the cookie captured BEFORE logout
GET /bookings HTTP/1.1
Host: 127.0.0.1:5000
Cookie: session=eyJuYW1lIjoiQ3VzdG9tZXIgQSAoU2FyYSBEZW1vKSIsInJvbGUiOiJjdXN0b21lciIsInRva2VuIjoiYjkwZDhjMzdlODA0ZjFlYTJjYjg3MDkxMzUzZDZkNmEiLCJ1c2VyX2lkIjoyfQ.axldiQ.FYSQKtp8LEO_pXMu2RgXH55b6yw

<<< RESPONSE
HTTP/1.1 302 FOUND
Location: /login
Content-Type: text/html; charset=utf-8
Set-Cookie: session=; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; HttpOnly; Path=/; SameSite=Lax

(HTML shown as extracted text)
Redirecting...
Redirecting...
You should be redirected automatically to the target URL:
/login
. If not, click the link.
```

**Impact in plain words:** Logging out only deletes the cookie in the browser. If someone copied the cookie earlier (shared computer, malware, proxy log), it keeps working after the real user has logged out.

**Fix:** Store a session token in the database; check it on every request and delete it on logout.

## F-07 - Session cookie missing SameSite and Secure attributes

**Severity:** Low  
**Route:** `Set-Cookie on POST /login`  
**Test:** T9 (`run_tests.py`)

**Request and response (evidence):**

```text
--- REQUEST [KEY] ---
# Set-Cookie header seen on the login response above

<<< RESPONSE
Set-Cookie: session=eyJuYW1lIjoiQ3VzdG9tZXIgQSAoU2FyYSBEZW1vKSIsInJvbGUiOiJjdXN0b21lciIsInRva2VuIjoiOWFmMDBlNTFlOWJhOTM5NTk3NWI0MDY2NWI3NjY1ZTUiLCJ1c2VyX2lkIjoyfQ.axldiQ.erBso2GauXwWsPfZsjDF_Vfnhf0; HttpOnly; Path=/; SameSite=Lax
HttpOnly present: True
SameSite present: True
Secure present: False
```

**Impact in plain words:** HttpOnly is set (good: page scripts cannot read the cookie), but without SameSite another website can more easily trigger actions in a logged-in user's browser, and without Secure the cookie would travel over plain HTTP once deployed.

**Fix:** Set SameSite=Lax now; set Secure once the app is served over HTTPS (it cannot work on plain http://127.0.0.1).

## Controls that behaved correctly (no finding)

- Customer A can open own booking 101 (P1) and staff can open the staff dashboard (P2).
- `/owner/settings` blocks customer and staff and allows only the owner (T6).
- Logged-out users are sent to the login page (or get 401) on all 7 protected routes (T7).

## Retest after the fixes (`SECURE=1`)

PASS = secure behaviour, FAIL = vulnerability present. Source: `evidence_task2_fixed.txt`.

| Test | Check | Before | After |
|---|---|---|---|
| P1 | Customer A can open own booking 101 | PASS | PASS |
| T1 | Customer A blocked from booking 201 (page) | PASS | PASS |
| T2 | Customer A blocked from /api/bookings/201 | PASS | PASS |
| T3 | Customer A blocked from client record 3 | PASS | PASS |
| T4 | Customer blocked from /staff/dashboard | PASS | PASS |
| P2 | Staff can open /staff/dashboard | PASS | PASS |
| T5 | Customer blocked from /owner/revenue | PASS | PASS |
| T5b | Staff blocked from /owner/revenue (owner-only) | PASS | PASS |
| T6 | /owner/settings: customer blocked, staff blocked, owner allowed | PASS | PASS |
| T7 | Logged-out requests rejected on all 7 protected routes | PASS | PASS |
| T8 | Old cookie rejected after logout | PASS | PASS |
| T9 | Cookie has HttpOnly and SameSite | PASS | PASS |

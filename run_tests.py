#!/usr/bin/env python3
"""Security tests for the Glow Beauty Salon app. Talks ONLY to 127.0.0.1 (your own machine).
Usage: start the app first, then:  python run_tests.py evidence_task2_vulnerable.txt
PASS = the app behaved securely.  FAIL = a vulnerability is present.
Every request and response is written to the output file (HTML shown as extracted text)."""
import html
import http.client
import re
import sys
import urllib.parse

HOST, PORT = "127.0.0.1", 5000
OUT = sys.argv[1] if len(sys.argv) > 1 else "evidence_task2.txt"
log, results = [], []


def section(tid, title):
    log.append(f"\n## {tid} - {title}\n")


def clean(body, ctype):
    if "html" in ctype:
        body = re.sub(r"<style.*?</style>", "", body, flags=re.S)
        body = re.sub(r"<[^>]+>", "\n", body)
        body = html.unescape(body)
        body = "\n".join(l.strip() for l in body.splitlines() if l.strip())
        body = "(HTML shown as extracted text)\n" + body
    return body[:1200]


class Browser:
    def __init__(self):
        self.cookie, self.set_cookie = None, None

    def req(self, method, path, data=None, cookie="__jar__", key=False, note=""):
        ck = self.cookie if cookie == "__jar__" else cookie
        headers, body = {"Host": f"{HOST}:{PORT}"}, None
        if ck:
            headers["Cookie"] = ck
        if data:
            body = urllib.parse.urlencode(data)
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            headers["Content-Length"] = str(len(body))
        c = http.client.HTTPConnection(HOST, PORT, timeout=10)
        c.request(method, path, body, headers)
        r = c.getresponse()
        raw = r.read().decode("utf-8", "replace")
        ctype = r.getheader("Content-Type", "")
        sc = r.getheader("Set-Cookie")
        if cookie == "__jar__":
            self.set_cookie = sc or self.set_cookie
            if sc:
                pair = sc.split(";")[0]
                self.cookie = None if ("1970" in sc or pair.endswith("=")) else pair
        out = ["--- REQUEST" + (" [KEY]" if key else "") + " ---"]
        if note:
            out.append(f"# {note}")
        out.append(f"{method} {path} HTTP/1.1")
        out += [f"{k}: {v}" for k, v in headers.items() if k != "Content-Length"]
        if body:
            out += ["", body]
        out += ["", "<<< RESPONSE", f"HTTP/1.1 {r.status} {r.reason}"]
        for h in ("Location", "Content-Type", "Set-Cookie"):
            if r.getheader(h):
                out.append(f"{h}: {r.getheader(h)}")
        out += ["", clean(raw, ctype), ""]
        log.append("\n".join(out))
        return r.status, raw, r.getheader("Location", "")


def login(user):
    b = Browser()
    b.req("POST", "/login", {"username": user, "password": "demo123"})
    return b


def check(tid, title, ok):
    results.append((tid, title, "PASS" if ok else "FAIL"))


blocked = lambda s: s in (403, 404)

section("P1", "Control: customer A opens OWN booking 101 (must work)")
a = login("customerA")
s, body, _ = a.req("GET", "/bookings/101", key=True)
check("P1", "Customer A can open own booking 101", s == 200)

section("T1", "IDOR: customer A opens customer B's booking page")
a = login("customerA")
s, body, _ = a.req("GET", "/bookings/201", key=True)
check("T1", "Customer A blocked from booking 201 (page)", blocked(s) and "Bilal" not in body)

section("T2", "IDOR: customer A calls the booking API for customer B's booking")
a = login("customerA")
s, body, _ = a.req("GET", "/api/bookings/201", key=True)
check("T2", "Customer A blocked from /api/bookings/201", blocked(s) and "Bilal" not in body)

section("T3", "IDOR: customer A opens customer B's client record")
a = login("customerA")
s, body, _ = a.req("GET", "/clients/3", key=True)
check("T3", "Customer A blocked from client record 3", blocked(s) and "Bilal" not in body)

section("T4", "Role: customer A opens the staff-only dashboard")
a = login("customerA")
s, body, _ = a.req("GET", "/staff/dashboard", key=True)
check("T4", "Customer blocked from /staff/dashboard", blocked(s) and "Bilal" not in body)

section("P2", "Control: staff opens the staff dashboard (must work)")
st = login("staff1")
s, _, _ = st.req("GET", "/staff/dashboard", key=True)
check("P2", "Staff can open /staff/dashboard", s == 200)

section("T5", "Role: staff opens the owner-only revenue page (customer tried first as control)")
a = login("customerA")
s1, _, _ = a.req("GET", "/owner/revenue")
st = login("staff1")
s2, body, _ = st.req("GET", "/owner/revenue", key=True)
check("T5", "Customer blocked from /owner/revenue", blocked(s1))
check("T5b", "Staff blocked from /owner/revenue (owner-only)", blocked(s2) and "PKR" not in body)

section("T6", "Control: /owner/settings is owner-only (customer and staff blocked, owner allowed)")
a = login("customerA"); st = login("staff1"); ow = login("owner1")
s1, _, _ = a.req("GET", "/owner/settings", key=True)
s2, _, _ = st.req("GET", "/owner/settings", key=True)
s3, _, _ = ow.req("GET", "/owner/settings", key=True)
check("T6", "/owner/settings: customer blocked, staff blocked, owner allowed", blocked(s1) and blocked(s2) and s3 == 200)

section("T7", "Logged-out user tries every protected route (must be sent to login or get 401)")
anon, bad = Browser(), []
for p in ["/bookings", "/bookings/201", "/api/bookings/201", "/clients/3",
          "/staff/dashboard", "/owner/revenue", "/owner/settings"]:
    s, _, loc = anon.req("GET", p, key=(p == "/api/bookings/201"))
    if not (s == 401 or (s == 302 and "/login" in loc)):
        bad.append(p)
check("T7", "Logged-out requests rejected on all 7 protected routes", not bad)

section("T8", "Session: reuse a session cookie after logout")
a = login("customerA")
old = a.cookie
a.req("GET", "/bookings")
a.req("GET", "/logout", key=True, note="customer A logs out")
s, body, _ = a.req("GET", "/bookings", cookie=old, key=True,
                   note="replaying the cookie captured BEFORE logout")
check("T8", "Old cookie rejected after logout", s in (302, 401) and "My bookings" not in body)

section("T9", "Session: cookie flags on the login response")
a = login("customerA")
sc = (a.set_cookie or "").lower()
log.append("--- REQUEST [KEY] ---\n# Set-Cookie header seen on the login response above\n"
           f"\n<<< RESPONSE\nSet-Cookie: {a.set_cookie}\n"
           f"HttpOnly present: {'httponly' in sc}\nSameSite present: {'samesite' in sc}\n"
           f"Secure present: {'; secure' in sc}\n")
check("T9", "Cookie has HttpOnly and SameSite", "httponly" in sc and "samesite" in sc)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("Local test evidence - own machine (127.0.0.1) only - all data is generated sample data\n")
    f.write("".join(log))
    f.write("\n## RESULTS\n")
    for tid, title, res in results:
        f.write(f"RESULT|{tid}|{title}|{res}\n")
print(f"Wrote {OUT}")
for tid, title, res in results:
    print(f"{res:4}  {tid:4} {title}")

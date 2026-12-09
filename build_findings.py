#!/usr/bin/env python3
"""Builds FINDINGS.md from the recorded evidence files so the write-up always matches the proof.
Usage: python build_findings.py evidence_task2_vulnerable.txt evidence_task2_fixed.txt"""
import re
import sys

VUL = sys.argv[1] if len(sys.argv) > 1 else "evidence_task2_vulnerable.txt"
FIX = sys.argv[2] if len(sys.argv) > 2 else "evidence_task2_fixed.txt"


def load(path):
    t = open(path, encoding="utf-8").read()
    secs = {m.group(1): m.group(3) for m in
            re.finditer(r"^## (\w+) - (.*?)\n(.*?)(?=^## |\Z)", t, re.S | re.M)}
    res = {m.group(1): (m.group(2), m.group(3)) for m in
           re.finditer(r"^RESULT\|(\w+)\|(.*?)\|(PASS|FAIL)$", t, re.M)}
    return secs, res


def key_blocks(sec):
    parts = re.split(r"^--- REQUEST", sec, flags=re.M)
    return "\n".join("--- REQUEST" + p for p in parts[1:] if p.startswith(" [KEY] ---")).strip()


vs, vr = load(VUL)
_, fr = load(FIX)

F = [
 ("F-01", "IDOR: a customer can read another customer's booking (page)", "High", "GET /bookings/<id>", "T1",
  "Any logged-in customer can read other customers' appointments, phone numbers, emails and private notes just by changing the number in the address bar.",
  "Check that the booking belongs to the logged-in customer on the server; otherwise return 404."),
 ("F-02", "IDOR: a customer can read another customer's booking through the API", "High", "GET /api/bookings/<id>", "T2",
  "The same private data comes back as JSON, which is easy to automate: a short script could download every booking in the salon by counting IDs upwards.",
  "Use the same server-side ownership check on the API route (one shared helper for page and API)."),
 ("F-03", "IDOR: a customer can open another client's full record", "High", "GET /clients/<id>", "T3",
  "A customer can see another client's address, loyalty points and the salon's private staff notes about them (here, a VIP discount). This is personal data leaking between customers.",
  "Ownership check on client records; keep internal notes staff-only."),
 ("F-04", "Broken role check: a customer can open the staff-only dashboard", "High", "GET /staff/dashboard", "T4",
  "The menu hides the Staff link from customers, but the server never checks the role. Anyone logged in as a customer who types the address sees every client's contact details and internal notes in one page.",
  "Check the role on the server for every staff route (staff or owner only), not only in the menu."),
 ("F-05", "Broken role check: staff can open the owner-only revenue page", "Medium", "GET /owner/revenue", "T5",
  "The page blocks customers but not staff, so any staff member can see the owner's financial figures. Customers are still blocked, so the damage is limited to people already trusted as staff.",
  "Allow the owner role only. The settings page already does this correctly."),
 ("F-06", "Session still works after logout", "Medium", "GET /logout, then any page", "T8",
  "Logging out only deletes the cookie in the browser. If someone copied the cookie earlier (shared computer, malware, proxy log), it keeps working after the real user has logged out.",
  "Store a session token in the database; check it on every request and delete it on logout."),
 ("F-07", "Session cookie missing SameSite and Secure attributes", "Low", "Set-Cookie on POST /login", "T9",
  "HttpOnly is set (good: page scripts cannot read the cookie), but without SameSite another website can more easily trigger actions in a logged-in user's browser, and without Secure the cookie would travel over plain HTTP once deployed.",
  "Set SameSite=Lax now; set Secure once the app is served over HTTPS (it cannot work on plain http://127.0.0.1)."),
]
rank = {"High": 0, "Medium": 1, "Low": 2}
F.sort(key=lambda f: (rank[f[2]], f[0]))

o = ["# Findings - Glow Beauty Salon booking app (Task 2)\n",
     "**Scope:** tested only on my own machine (127.0.0.1), against my own app, using generated fake data. "
     "Evidence below is copied from `" + VUL + "`; the full request/response log is in that file.\n",
     "## Route map: who should reach what\n",
     "| Route | Who should reach it |", "|---|---|",
     "| `/login`, `/logout` | everyone (logout: logged-in users) |",
     "| `/bookings` | customer (own bookings only); staff and owner (all) |",
     "| `/bookings/<id>`, `/api/bookings/<id>` | customer: own booking only; staff and owner: any |",
     "| `/clients/<id>` | customer: own record only; staff and owner: any |",
     "| `/staff/dashboard` | staff and owner only |",
     "| `/owner/revenue`, `/owner/settings` | owner only |", "",
     "Each route was tested as customer, staff, owner and logged-out user.\n",
     "## Summary (ranked)\n",
     "| ID | Severity | Issue | Route | Test |", "|---|---|---|---|---|"]
for f in F:
    o.append(f"| {f[0]} | **{f[2]}** | {f[1]} | `{f[3]}` | {f[4]} |")
o.append("")
for f in F:
    o += [f"## {f[0]} - {f[1]}\n", f"**Severity:** {f[2]}  \n**Route:** `{f[3]}`  \n**Test:** {f[4]} (`run_tests.py`)\n",
          "**Request and response (evidence):**\n", "```text", key_blocks(vs[f[4]]), "```\n",
          f"**Impact in plain words:** {f[5]}\n", f"**Fix:** {f[6]}\n"]
o += ["## Controls that behaved correctly (no finding)\n",
      "- Customer A can open own booking 101 (P1) and staff can open the staff dashboard (P2).",
      "- `/owner/settings` blocks customer and staff and allows only the owner (T6).",
      "- Logged-out users are sent to the login page (or get 401) on all 7 protected routes (T7).\n",
      "## Retest after the fixes (`SECURE=1`)\n",
      "PASS = secure behaviour, FAIL = vulnerability present. Source: `" + FIX + "`.\n",
      "| Test | Check | Before | After |", "|---|---|---|---|"]
for tid, (title, res) in vr.items():
    o.append(f"| {tid} | {title} | {res} | {fr.get(tid, ('', '-'))[1]} |")
o.append("")
open("FINDINGS_TASK2.md", "w", encoding="utf-8").write("\n".join(o))
print("FINDINGS_TASK2.md written with", len(F), "findings")

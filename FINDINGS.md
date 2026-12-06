# Findings - Glow Beauty Salon booking app

**Scope:** tested only on my own machine (127.0.0.1), against my own app, using generated fake data.

## Finding 1 - IDOR: customer can read another customer's booking (High)

**Where:** GET /bookings/<id>

**What:** The app checks that the user is logged in, but not that the booking belongs to them. Changing the ID in the URL returns other customers' bookings, including name, phone, email and notes.

**Steps:** Log in as customerA, open own booking /bookings/101 (allowed), then change the ID to /bookings/201 (customer B's booking). The app returns 200 OK with customer B's details.

## Evidence (my own requests and responses, from evidence.txt)

```
HTTP/1.1 302 FOUND
Server: Werkzeug/3.1.8 Python/3.14.5
Date: Sun, 06 Dec 2026 14:50:09 GMT
Content-Type: text/html; charset=utf-8
Content-Length: 205
Location: /bookings
Vary: Cookie
Set-Cookie: session=eyJuYW1lIjoiQ3VzdG9tZXIgQSAoU2FyYSBEZW1vKSIsInJvbGUiOiJjdXN0b21lciIsInVzZXJfaWQiOjJ9.axV2IQ._eJ28t_mlKiryucd-Biw_DpLk8o; HttpOnly; Path=/
Connection: close

<!doctype html>
<html lang=en>
<title>Redirecting...</title>
<h1>Redirecting...</h1>
<p>You should be redirected automatically to the target URL: <a href="/bookings">/bookings</a>. If not, click the link.
'n### Customer A opens own booking 101
HTTP/1.1 200 OK
Server: Werkzeug/3.1.8 Python/3.14.5
Date: Sun, 06 Dec 2026 14:55:22 GMT
Content-Type: text/html; charset=utf-8
Content-Length: 836
Vary: Cookie
Connection: close

<!doctype html><html><head><meta charset="utf-8"><title>Glow Beauty Salon</title>
<style>body{font-family:sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px;text-align:left}
nav{margin-bottom:1rem}.err{color:#b00}</style></head><body>
<h1>Glow Beauty Salon <small>(test app, fake data)</small></h1>
<nav>Logged in as Customer A (Sara Demo) (customer) | <a href="/bookings">Bookings</a> | <a href="/logout">Logout</a></nav>

<h2>Booking #101</h2>
<p><b>Customer:</b> Customer A (Sara Demo)<br><b>Phone:</b> 0300-1111111<br><b>Email:</b> sara.demo@example.test</p>
<p><b>Service:</b> Haircut<br><b>Time:</b> 2026-12-10 11:00<br><b>Stylist:</b> Stylist Zara</p>
<p><b>Notes:</b> Sample note: trim only</p><a href="/bookings">Back</a>
</body></html>
'n### Customer A changes ID to 201 (customer B's booking)
HTTP/1.1 200 OK
Server: Werkzeug/3.1.8 Python/3.14.5
Date: Sun, 06 Dec 2026 14:59:48 GMT
Content-Type: text/html; charset=utf-8
Content-Length: 867
Vary: Cookie
Connection: close

<!doctype html><html><head><meta charset="utf-8"><title>Glow Beauty Salon</title>
<style>body{font-family:sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px;text-align:left}
nav{margin-bottom:1rem}.err{color:#b00}</style></head><body>
<h1>Glow Beauty Salon <small>(test app, fake data)</small></h1>
<nav>Logged in as Customer A (Sara Demo) (customer) | <a href="/bookings">Bookings</a> | <a href="/logout">Logout</a></nav>

<h2>Booking #201</h2>
<p><b>Customer:</b> Customer B (Bilal Sample)<br><b>Phone:</b> 0300-2222222<br><b>Email:</b> bilal.sample@example.test</p>
<p><b>Service:</b> Bridal Makeup<br><b>Time:</b> 2026-12-12 09:00<br><b>Stylist:</b> Stylist Zara</p>
<p><b>Notes:</b> Sample note: SECRET-B bridal trial (fake)</p><a href="/bookings">Back</a>
</body></html>

```

## Impact
Any logged-in customer can read every other customer's personal data by changing the ID.

## Recommendation
On the server, check that the booking belongs to the logged-in user (staff excepted) before showing it. Return 403 if not.
"""Creates glow.db with FAKE customers, one staff user and FAKE bookings.
Every name, phone, email and note below is invented sample data."""
import os
import sqlite3
from werkzeug.security import generate_password_hash

DB = os.path.join(os.path.dirname(__file__), "glow.db")
if os.path.exists(DB):
    os.remove(DB)
con = sqlite3.connect(DB)
con.executescript("""
CREATE TABLE users(
  id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT,
  role TEXT CHECK(role IN ('customer','staff')),
  full_name TEXT, phone TEXT, email TEXT);
CREATE TABLE bookings(
  id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES users(id),
  service TEXT, slot TEXT, stylist TEXT, notes TEXT);
""")
pw = generate_password_hash("demo123")
users = [
    (1, "staff1", pw, "staff", "Sample Staff Member", "0300-0000001", "staff@example.test"),
    (2, "customerA", pw, "customer", "Customer A (Sara Demo)", "0300-1111111", "sara.demo@example.test"),
    (3, "customerB", pw, "customer", "Customer B (Bilal Sample)", "0300-2222222", "bilal.sample@example.test"),
    (4, "customerC", pw, "customer", "Customer C (Hina Fake)", "0300-3333333", "hina.fake@example.test"),
]
con.executemany("INSERT INTO users VALUES (?,?,?,?,?,?,?)", users)
bookings = [
    (101, 2, "Haircut", "2026-12-10 11:00", "Stylist Zara", "Sample note: trim only"),
    (102, 2, "Facial", "2026-12-18 15:30", "Stylist Noor", "Sample note: sensitive skin (fake)"),
    (201, 3, "Bridal Makeup", "2026-12-12 09:00", "Stylist Zara", "Sample note: SECRET-B bridal trial (fake)"),
    (202, 3, "Manicure", "2026-12-20 13:00", "Stylist Mina", "Sample note: gel polish"),
    (301, 4, "Hair Colour", "2026-12-14 10:00", "Stylist Noor", "Sample note: SECRET-C balayage (fake)"),
]
con.executemany("INSERT INTO bookings VALUES (?,?,?,?,?,?)", bookings)
con.commit()
print(f"Created {DB}: {len(users)} users, {len(bookings)} bookings (all fake).")
print("Logins: staff1 / customerA / customerB / customerC  -  password: demo123")

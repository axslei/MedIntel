import sqlite3

conn = sqlite3.connect('medintel.db')
c = conn.cursor()

c.execute("SELECT id, name_ru FROM services LIMIT 20")
print("Sample Services:")
for row in c.fetchall():
    print(f"  {row[0]}: {row[1]}")

c.execute("SELECT service_id, price_kzt, clinic_id FROM prices LIMIT 20")
print("\nSample Prices:")
for row in c.fetchall():
    print(f"  {row[0]} -> {row[1]} KZT in {row[2]}")

# Let's count how many prices total
c.execute("SELECT COUNT(*) FROM prices")
print(f"\nTotal prices in DB: {c.fetchone()[0]}")

# Count how many prices for svc_E01_000_001
c.execute("SELECT COUNT(*) FROM prices WHERE service_id = 'svc_E01_000_001'")
print(f"Prices for svc_E01_000_001: {c.fetchone()[0]}")

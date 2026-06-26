import sqlite3
conn = sqlite3.connect('medintel.db')
c = conn.cursor()
c.execute("SELECT service_id, raw_name, match_score, parsed_at FROM prices WHERE raw_name IS NOT NULL LIMIT 10")
res = c.fetchall()
for r in res:
    print(r)

# Check total prices again
c.execute("SELECT COUNT(*) FROM prices")
print("Total prices:", c.fetchone()[0])

# Look for real imported services (e.g., E01)
c.execute("SELECT COUNT(*) FROM services WHERE id LIKE 'svc_E%'")
print("Real services (E01) count:", c.fetchone()[0])

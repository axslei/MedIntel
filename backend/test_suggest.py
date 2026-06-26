import sqlite3
import urllib.request
import json
import urllib.parse

def test():
    conn = sqlite3.connect('medintel.db')
    c = conn.cursor()
    c.execute("SELECT name_ru FROM services WHERE name_ru LIKE '%УЗИ%' LIMIT 5")
    print("DB Direct Match for УЗИ:", c.fetchall())
    
    q = urllib.parse.quote("УЗИ")
    url = f"http://localhost:8000/api/services/suggest?q={q}"
    print(f"Calling: {url}")
    try:
        resp = urllib.request.urlopen(url)
        data = json.loads(resp.read().decode('utf-8'))
        print("API Response:", data)
    except Exception as e:
        print("API Error:", e)

if __name__ == "__main__":
    test()

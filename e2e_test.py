import sys
import time
sys.path.append(r'c:\Users\moksh\Desktop\moksha_fullstack')
from app import app, DB_PATH
import sqlite3

print('Starting E2E test...')
with app.test_client() as client:
    r = client.get('/breeds?q=siamese')
    print('/breeds status', r.status_code, 'len', len(r.data))
    print('breeds body', r.data.decode('utf-8')[:200])

    r2 = client.get('/breed_info?q=maine coon')
    print('/breed_info status', r2.status_code, 'len', len(r2.data))
    print('breed_info body', r2.data.decode('utf-8')[:200])

    # submit form
    payload = {'name':'Test User','email':'test@example.com','cat':'Maine Coon','breed_id':'','message':'Hello'}
    r3 = client.post('/submit', data=payload, follow_redirects=True)
    print('/submit status', r3.status_code)

# verify sqlite
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()
c.execute("SELECT id,name,email,breed FROM submissions ORDER BY id DESC LIMIT 1")
row = c.fetchone()
print('DB row', row)
conn.close()
print('E2E test finished')

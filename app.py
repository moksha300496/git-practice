from flask import Flask, render_template, request, redirect, url_for
import os
from dotenv import load_dotenv
import json
import requests
import sqlite3
from pathlib import Path

load_dotenv()

app = Flask(__name__)

# Expose whether a CAT API key is configured (do not expose raw key in templates)
app.config['HAS_CAT_API'] = bool(os.environ.get('CAT_API_KEY'))

# Temporary in-memory storage for submissions
submissions = []

# Database setup
DB_PATH = Path(__file__).parent / 'catcare.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
    CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        breed TEXT NOT NULL,
        breed_id TEXT,
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    conn.commit()
    conn.close()

init_db()

# Sample cat profiles
CAT_PROFILES = [
    {
        "name": "Luna",
        "breed": "Siamese",
        "age": "2 years",
        "desc": "Affectionate and vocal. Loves window naps.",
        "img": "luna.jpg",
    },
    {
        "name": "Mochi",
        "breed": "Maine Coon",
        "age": "3 years",
        "desc": "Gentle giant with a fluffy coat.",
        "img": "mochi.jpg",
    },
    {
        "name": "Pixel",
        "breed": "British Shorthair",
        "age": "1 year",
        "desc": "Calm and curious; great apartment cat.",
        "img": "pixelbritish.jpg",
    },
]


@app.route('/')
def home():
    return render_template('index.html', cats=CAT_PROFILES)


@app.route('/cats')
def cats_page():
    return render_template('cats.html', cats=CAT_PROFILES)


@app.route('/all_breeds')
def all_breeds():
    """Fetch all breeds from TheCatAPI and display them with one image each where possible.
    Falls back to local CAT_PROFILES if no API key.
    """
    api_key = os.environ.get('CAT_API_KEY')
    breeds = []
    headers = {'x-api-key': api_key} if api_key else {}

    if api_key:
        try:
            url = 'https://api.thecatapi.com/v1/breeds'
            resp = requests.get(url, headers=headers, timeout=8)
            if resp.status_code == 200:
                data = resp.json()
                # For each breed, try to fetch a single image
                for b in data:
                    item = {
                        'id': b.get('id'),
                        'name': b.get('name'),
                        'temperament': b.get('temperament',''),
                        'origin': b.get('origin',''),
                        'description': b.get('description',''),
                        'image': None,
                    }
                    try:
                        img_resp = requests.get('https://api.thecatapi.com/v1/images/search', params={'breed_id': b.get('id'), 'limit': 1}, headers=headers, timeout=5)
                        if img_resp.status_code == 200 and img_resp.json():
                            item['image'] = img_resp.json()[0].get('url')
                    except Exception:
                        pass
                    breeds.append(item)
        except Exception:
            breeds = []

    if not breeds:
        # fallback to local profiles
        for c in CAT_PROFILES:
            breeds.append({'id': None, 'name': c.get('breed'), 'temperament': '', 'origin': '', 'description': c.get('desc'), 'image': url_for('static', filename='images/' + c.get('img'))})

    return render_template('all_breeds.html', breeds=breeds)


@app.route('/breeds')
def breeds():
    """Return a JSON array of matching breeds.
    If CAT_API_KEY is set, query TheCatAPI /breeds/search?q=.
    Otherwise fall back to local CAT_PROFILES search.
    """
    q = request.args.get('q', '').strip()
    results = []
    api_key = os.environ.get('CAT_API_KEY')

    if api_key:
        try:
            headers = {'x-api-key': api_key}
            url = 'https://api.thecatapi.com/v1/breeds/search'
            resp = requests.get(url, params={'q': q}, headers=headers, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                # return minimal fields: id, name, temperament
                for b in data:
                    results.append({'id': b.get('id'), 'name': b.get('name'), 'temperament': b.get('temperament', '')})
        except Exception:
            # On error, fall through to local fallback
            results = []

    if not results:
        # simple local search fallback from CAT_PROFILES
        qlow = q.lower()
        seen = set()
        for c in CAT_PROFILES:
            breed = c.get('breed', '')
            if qlow in breed.lower() or qlow in c.get('name','').lower():
                if breed not in seen:
                    results.append({'id': None, 'name': breed, 'temperament': ''})
                    seen.add(breed)

    return app.response_class(json.dumps(results), mimetype='application/json')


@app.route('/breed_info')
def breed_info():
    """Return breed details including an image URL when available.
    Query TheCatAPI /breeds/search and /images/search?breed_ids=.
    """
    q = request.args.get('q', '').strip()
    api_key = os.environ.get('CAT_API_KEY')
    result = {}

    if api_key:
        try:
            headers = {'x-api-key': api_key}
            url = 'https://api.thecatapi.com/v1/breeds/search'
            resp = requests.get(url, params={'q': q}, headers=headers, timeout=5)
            if resp.status_code == 200 and resp.json():
                b = resp.json()[0]
                result = {
                    'id': b.get('id'), 'name': b.get('name'), 'temperament': b.get('temperament',''),
                    'origin': b.get('origin',''), 'description': b.get('description','')
                }
                # try to fetch an image for the breed
                try:
                    img_resp = requests.get('https://api.thecatapi.com/v1/images/search', params={'breed_id': b.get('id')}, headers=headers, timeout=5)
                    if img_resp.status_code == 200 and img_resp.json():
                        result['image'] = img_resp.json()[0].get('url')
                except Exception:
                    pass
        except Exception:
            result = {}

    if not result:
        # local fallback: find by breed in CAT_PROFILES
        qlow = q.lower()
        for c in CAT_PROFILES:
            if qlow in c.get('breed','').lower() or qlow in c.get('name','').lower():
                result = {'id': None, 'name': c.get('breed'), 'description': c.get('desc'), 'image': url_for('static', filename='images/' + c.get('img'))}
                break

    return app.response_class(json.dumps(result), mimetype='application/json')


@app.route('/submit', methods=['POST'])
def submit():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    cat = request.form.get('cat', '').strip()
    message = request.form.get('message', '').strip()

    # Basic server-side validation
    if not name or not email or not cat:
        return redirect(url_for('home'))

    submission = {
        'name': name,
        'email': email,
        'cat': cat,
        'message': message,
    }
    submissions.append(submission)
    # persist to sqlite
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        breed_id = request.form.get('breed_id') or None
        c.execute('INSERT INTO submissions (name,email,breed,breed_id,message) VALUES (?,?,?,?,?)', (name,email,cat,breed_id,message))
        conn.commit()
        conn.close()
    except Exception:
        pass
    return redirect(url_for('success', name=name))


@app.route('/success')
def success():
    name = request.args.get('name', '')
    return render_template('success.html', name=name)


if __name__ == '__main__':
    app.run(debug=True)

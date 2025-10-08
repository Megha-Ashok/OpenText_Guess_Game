from flask import Flask, render_template, request, redirect, flash, session, g, url_for, abort
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import secrets
import random

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

DATABASE = 'database.db'

# ----------------- DATABASE -----------------
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

# ----------------- ROUTES -----------------
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/register')
def register():
    return render_template('register.html')

@app.route('/index')
def index():
    return render_template("index.html")

# ----------------- REGISTER -----------------
@app.route('/register_details', methods=['GET', 'POST'])
def register_details():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        conn = sqlite3.connect(DATABASE)
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)", (name, email, password))
            conn.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Account already exists with this email.", "error")
        conn.close()
    return render_template('register.html')

@app.route('/login_details', methods=['POST'])
def login_details():
    email = request.form['email']
    password = request.form['password']

    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("SELECT name, password, is_admin FROM users WHERE email = ?", (email,))
    row = cur.fetchone()
    conn.close()

    if row and check_password_hash(row[1], password):
        session['user'] = row[0]
        session['user_email'] = email
        session['is_admin'] = bool(row[2])
        flash("Login successful!", "success")
        return redirect(url_for('home'))
    else:
        flash("Invalid email or password.", "error")
        return redirect(url_for('login'))  # <-- redirect fixes broken register link


# ----------------- ADMIN -----------------
def admin_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get('user'):
            return redirect(url_for('login'))
        if not session.get('is_admin', False):
            abort(403)
        return f(*args, **kwargs)
    return wrapped

@app.route('/admin_users')
def admin_users():
    if 'user_email' not in session or session['user_email'] != 'megharashokashok@gmail.com':
        return redirect(url_for('login'))
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT name, email,password FROM users")
    users = c.fetchall()
    conn.close()
    return render_template('admin_users.html', users=users)

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('home'))

# ----------------- GUESS GAME -----------------
WORDS = ["PYTHON", "FLASK", "ALPINEJS", "TAILWIND", "JAVASCRIPT", "DATABASE"]

@app.route('/game', methods=['GET', 'POST'])
def game():
    # Initialize game if not already
    if 'word' not in session or request.method == 'GET':
        session['word'] = random.choice(WORDS)
        session['attempts'] = 6
        session['guessed'] = []
        session['won'] = False

    word = session['word']
    guessed = session['guessed']
    attempts = session['attempts']
    won = session.get('won', False)
    message = ""

    if request.method == 'POST':
        letter = request.form.get('guess', '').upper()
        if letter and letter not in guessed:
            guessed.append(letter)
            if letter not in word:
                session['attempts'] -= 1
                attempts = session['attempts']
                message = f"❌ '{letter}' is not in the word!"
            else:
                message = f"✅ Good guess! '{letter}' is in the word!"
        # Check if won
        word_display = "".join([l if l in guessed else "_" for l in word])
        if "_" not in word_display:
            session['won'] = True
            won = True
        session['guessed'] = guessed

    word_display = "".join([l if l in guessed else "_" for l in word])
    return render_template("game.html", word_display=word_display, guessed=guessed, attempts=session['attempts'], message=message, won=session.get('won', False))

# ----------------- RUN -----------------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)

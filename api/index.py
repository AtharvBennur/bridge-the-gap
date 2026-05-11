import os
import sys
from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
import sqlite3
import json
import tempfile

# Add the parent directory to Python path for imports
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

# Get the parent directory path for templates and static files
parent_dir = os.path.dirname(os.path.dirname(__file__))
template_dir = os.path.join(parent_dir, 'templates')
static_dir = os.path.join(parent_dir, 'static')

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'super_secret_dummy_key_for_flash_messages')

# Use Vercel's tmp directory for database
DB_PATH = os.path.join('/tmp', 'bridgethegap.db')

# Initialize database if it doesn't exist
def init_db():
    try:
        if not os.path.exists(DB_PATH):
            conn = sqlite3.connect(DB_PATH)
            # Create tables (copy from init_db.py)
            conn.executescript('''
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('student', 'retiree')),
                phone TEXT,
                sector TEXT,
                learning_goals TEXT,
                legacy_bio TEXT,
                achievements TEXT,
                education TEXT,
                verified INTEGER DEFAULT 0,
                mentor_mode INTEGER DEFAULT 1,
                reverse_mentor_mode INTEGER DEFAULT 1,
                avg_rating REAL DEFAULT 0,
                review_count INTEGER DEFAULT 0,
                quiz_answers TEXT
            );
            
            CREATE TABLE sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER,
                retiree_id INTEGER,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                subject TEXT,
                status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'denied', 'completed')),
                initiator_role TEXT,
                FOREIGN KEY (student_id) REFERENCES users (id),
                FOREIGN KEY (retiree_id) REFERENCES users (id)
            );
            
            CREATE TABLE documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                doc_type TEXT,
                s3_link TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            );
        ''')
            conn.commit()
            conn.close()
    except Exception as e:
        print(f"Database initialization error: {e}")

# Initialize database on startup
init_db()

# --- MOCK AWS FUNCTIONS (for Vercel deployment without AWS) ---
def upload_verification_docs(file, user_id):
    """Mock function to simulate file upload without AWS"""
    try:
        # Save file temporarily to simulate upload
        if file and file.filename:
            filename = f"doc_{user_id}_{file.filename}"
            # For now, just return a mock URL
            return f"https://mock-s3-url.com/documents/{filename}"
        return None
    except Exception as e:
        print(f"File upload error: {e}")
        return None

def publish_notification(message):
    """Mock function to simulate SNS notification"""
    print(f"Mock SNS notification: {message}")
    return True

def generate_ai_summary(content):
    """Mock function to simulate AI summary generation"""
    return f"AI Summary: {content[:100]}..."

def update_rating_metrics(user_id, rating):
    """Mock function to simulate rating update"""
    print(f"Mock rating update: User {user_id} rated {rating}")
    return True

# --- DB HELPER ---
def get_db():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

# --- AUTH DECORATOR ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Import all routes from the main app.py
# Copy all the routes and data from app.py here...

# DUMMY DATA FOR NEWS & BOOKING
NEWS_ARTICLES = [
    {
        'id': 1, 'title': 'The Future of AI in Healthcare Diagnostics', 'sector': 'Healthcare',
        'content': 'Recent studies show AI algorithms can detect anomalies in X-rays with 95% accuracy.',
        'mentor_take': 'Dr. Mitchell says: "AI is a tool to augment, not replace, human connection."'
    },
    # ... (copy all other news articles from app.py)
]

ALL_SECTORS = ['Healthcare', 'Technology', 'Defense & Aerospace', 'Finance & Banking', 'Law & Legal Services', 'Education & Academia', 'Engineering', 'Arts & Entertainment']

# Copy all routes from app.py here...
@app.route('/')
def index():
    try:
        if 'user_id' in session:
            return redirect(url_for('profile'))
        return render_template('landing.html')
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/login', methods=['GET', 'POST'])
def login():
    try:
        if request.method == 'POST':
            email = request.form['email']
            password = request.form['password']
            
            conn = get_db()
            if conn:
                user = conn.execute('SELECT * FROM users WHERE email = ? AND password = ?', (email, password)).fetchone()
                conn.close()
                
                if user:
                    session['user_id'] = user['id']
                    session['user_role'] = user['role']
                    session['user_name'] = user['name']
                    flash('Login successful!', 'success')
                    
                    if not user['verified']:
                        return redirect(url_for('setup_profile'))
                    return redirect(url_for('profile'))
                else:
                    flash('Invalid email or password.', 'danger')
            else:
                flash('Database connection error.', 'danger')
                
        return render_template('login.html')
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        import json
        quiz_answers = json.dumps({
            'q1': request.form.get('q1'),
            'q2': request.form.get('q2'),
            'q3': request.form.get('q3')
        })
        
        conn = get_db()
        try:
            cursor = conn.execute('INSERT INTO users (name, email, password, role, quiz_answers) VALUES (?, ?, ?, ?, ?)',
                         (name, email, password, role, quiz_answers))
            conn.commit()
            user_id = cursor.lastrowid
            
            session['user_id'] = user_id
            session['user_role'] = role
            session['user_name'] = name
            
            flash('Registration successful. Please complete your verification profile.', 'success')
            return redirect(url_for('setup_profile'))
        except sqlite3.IntegrityError:
            flash('Email already exists.', 'danger')
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/setup_profile', methods=['GET', 'POST'])
@login_required
def setup_profile():
    try:
        user_id = session['user_id']
        role = session['user_role']
        conn = get_db()
        
        if not conn:
            flash('Database connection error.', 'danger')
            return render_template('setup_profile.html', role=role, sectors=ALL_SECTORS)
    
        if request.method == 'POST':
            phone = request.form.get('phone', '')
            
            govt_id_file = request.files.get('govt_id')
            if govt_id_file and govt_id_file.filename != '':
                try:
                    s3_link = upload_verification_docs(govt_id_file, user_id)
                    if s3_link:
                        conn.execute('INSERT INTO documents (user_id, doc_type, s3_link) VALUES (?, ?, ?)', (user_id, 'Govt ID', s3_link))
                except Exception as e:
                    print(f"File upload error: {e}")
                    flash('Error uploading file. Please try again.', 'danger')
            
            if role == 'student':
                learning_goals = request.form.get('learning_goals', '')
                conn.execute('UPDATE users SET phone = ?, learning_goals = ?, verified = 1 WHERE id = ?', (phone, learning_goals, user_id))
            else:
                sector = request.form.get('sector', '')
                legacy_bio = request.form.get('legacy_bio', '')
                achievements = request.form.get('achievements', '')
                education = request.form.get('education', '')
                
                conn.execute('UPDATE users SET phone = ?, sector = ?, legacy_bio = ?, achievements = ?, education = ?, verified = 1 WHERE id = ?', 
                             (phone, sector, legacy_bio, achievements, education, user_id))

            conn.commit()
            conn.close()
            flash('Profile and Verification Vault updated successfully!', 'success')
            return redirect(url_for('profile'))
            
        conn.close()
        return render_template('setup_profile.html', role=role, sectors=ALL_SECTORS)
    except Exception as e:
        print(f"Setup profile error: {e}")
        flash(f'Error: {str(e)}', 'danger')
        return render_template('setup_profile.html', role=session.get('user_role', 'student'), sectors=ALL_SECTORS)

@app.route('/profile')
@login_required
def profile():
    user_id = session['user_id']
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    documents = conn.execute('SELECT * FROM documents WHERE user_id = ?', (user_id,)).fetchall()
    conn.close()
    
    learning_goals = user['learning_goals'].split('\n') if user['learning_goals'] else []
    achievements = user['achievements'].split('\n') if user['achievements'] else []
    
    return render_template('profile.html', user=user, documents=documents, 
                           learning_goals=learning_goals, achievements=achievements)

# Add all other routes from app.py here...

# Vercel serverless handler
def handler(environ, start_response):
    return app(environ, start_response)

if __name__ == '__main__':
    app.run(debug=True)

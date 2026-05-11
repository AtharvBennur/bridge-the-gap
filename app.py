import os
from dotenv import load_dotenv
load_dotenv()
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
from boto3_services import upload_verification_docs, generate_ai_summary, publish_notification, update_rating_metrics

app = Flask(__name__)
app.secret_key = 'super_secret_dummy_key_for_flash_messages'
DB_PATH = 'bridgethegap.db'

# --- DB HELPER ---
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# --- AUTH DECORATOR ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- DUMMY DATA FOR NEWS & BOOKING ---
NEWS_ARTICLES = [
    {
        'id': 1, 'title': 'The Future of AI in Healthcare Diagnostics', 'sector': 'Healthcare',
        'content': 'Recent studies show AI algorithms can detect anomalies in X-rays with 95% accuracy.',
        'mentor_take': 'Dr. Mitchell says: "AI is a tool to augment, not replace, human connection."'
    },
    {
        'id': 2, 'title': 'New Cybersecurity Frameworks', 'sector': 'Technology',
        'content': 'Global banks are adopting Zero Trust architectures.',
        'mentor_take': 'John D. says: "Training remains our biggest vulnerability and best defense."'
    },
    {
        'id': 3, 'title': 'Advancements in Autonomous Defense Systems', 'sector': 'Defense & Aerospace',
        'content': 'The defense sector is seeing a massive shift towards autonomous drone swarms.',
        'mentor_take': 'Gen. Robert K. says: "Ethical implications are profound."'
    },
    {
        'id': 4, 'title': 'Sustainable Energy Innovations', 'sector': 'Engineering',
        'content': 'Breakthroughs in battery technology promise longer-lasting renewable energy storage.',
        'mentor_take': 'Dr. Alice T. says: "Innovation must balance efficiency with environmental responsibility."'
    },
    {
        'id': 5, 'title': 'Digital Transformation in Finance', 'sector': 'Finance & Banking',
        'content': 'Fintech companies are revolutionizing payment systems with blockchain integration.',
        'mentor_take': 'John D. says: "Security and accessibility are the twin pillars of modern finance."'
    },
    {
        'id': 6, 'title': 'AI Ethics in Legal Practice', 'sector': 'Law & Legal Services',
        'content': 'Legal AI tools are streamlining case research while raising questions about bias.',
        'mentor_take': 'Judge M. R. says: "Technology should serve justice, not define it."'
    },
    {
        'id': 7, 'title': 'Remote Learning Technologies', 'sector': 'Education & Academia',
        'content': 'Virtual reality classrooms are enhancing distance education experiences.',
        'mentor_take': 'Prof. S. L. says: "The future of education lies in personalized, immersive learning."'
    },
    {
        'id': 8, 'title': 'Climate Change Adaptation Strategies', 'sector': 'Engineering',
        'content': 'Cities worldwide are implementing green infrastructure to combat rising temperatures.',
        'mentor_take': 'Dr. Alice T. says: "Engineering solutions must consider social and environmental impacts."'
    },
    {
        'id': 9, 'title': 'Mental Health in the Workplace', 'sector': 'Healthcare',
        'content': 'Companies are adopting comprehensive mental health programs for employee well-being.',
        'mentor_take': 'Dr. Mitchell says: "Prevention and support are key to maintaining workforce productivity."'
    },
    {
        'id': 10, 'title': 'Quantum Computing Breakthroughs', 'sector': 'Technology',
        'content': 'Recent developments bring practical quantum applications closer to reality.',
        'mentor_take': 'John D. says: "Quantum security will redefine cybersecurity paradigms."'
    },
    {
        'id': 11, 'title': 'Space Tourism Industry', 'sector': 'Defense & Aerospace',
        'content': 'Private companies are making commercial space travel accessible to civilians.',
        'mentor_take': 'Gen. Robert K. says: "Space exploration expands human potential and perspective."'
    },
    {
        'id': 12, 'title': 'Cryptocurrency Regulation', 'sector': 'Finance & Banking',
        'content': 'Governments worldwide are developing frameworks for digital currency oversight.',
        'mentor_take': 'John D. says: "Regulation must balance innovation with consumer protection."'
    },
    {
        'id': 13, 'title': 'Biometric Security Systems', 'sector': 'Technology',
        'content': 'Advanced biometrics are enhancing security while raising privacy concerns.',
        'mentor_take': 'John D. says: "Convenience must never compromise fundamental privacy rights."'
    },
    {
        'id': 14, 'title': 'Sustainable Fashion Movement', 'sector': 'Arts & Entertainment',
        'content': 'The fashion industry is embracing eco-friendly materials and ethical production.',
        'mentor_take': 'Ms. L. P. says: "Creativity and sustainability can coexist beautifully."'
    },
    {
        'id': 15, 'title': 'Telemedicine Expansion', 'sector': 'Healthcare',
        'content': 'Remote healthcare services are becoming standard, especially in rural areas.',
        'mentor_take': 'Dr. Mitchell says: "Telemedicine democratizes access to quality healthcare."'
    },
    {
        'id': 16, 'title': 'Autonomous Vehicle Safety', 'sector': 'Engineering',
        'content': 'Self-driving cars are undergoing rigorous testing to ensure public safety.',
        'mentor_take': 'Dr. Alice T. says: "Safety standards must evolve alongside technological advancement."'
    },
    {
        'id': 17, 'title': 'Digital Art Marketplaces', 'sector': 'Arts & Entertainment',
        'content': 'NFTs and blockchain are creating new opportunities for digital artists.',
        'mentor_take': 'Ms. L. P. says: "Technology is expanding the boundaries of artistic expression."'
    },
    {
        'id': 18, 'title': 'Climate Finance Initiatives', 'sector': 'Finance & Banking',
        'content': 'Green bonds and sustainable investment funds are gaining popularity.',
        'mentor_take': 'John D. says: "Financial instruments can drive environmental change."'
    },
    {
        'id': 19, 'title': 'AI in Creative Writing', 'sector': 'Arts & Entertainment',
        'content': 'AI tools are assisting writers while sparking debates about originality.',
        'mentor_take': 'Ms. L. P. says: "AI can be a collaborator, not just a tool."'
    },
    {
        'id': 20, 'title': 'Renewable Energy Policies', 'sector': 'Engineering',
        'content': 'Governments are implementing policies to accelerate clean energy adoption.',
        'mentor_take': 'Dr. Alice T. says: "Policy and technology must work in tandem for real change."'
    },
    {
        'id': 21, 'title': 'Data Privacy Laws', 'sector': 'Law & Legal Services',
        'content': 'New regulations are strengthening consumer data protection worldwide.',
        'mentor_take': 'Judge M. R. says: "Privacy is a fundamental human right in the digital age."'
    },
    {
        'id': 22, 'title': 'Virtual Collaboration Tools', 'sector': 'Technology',
        'content': 'Advanced platforms are making remote work more effective and engaging.',
        'mentor_take': 'John D. says: "Technology should enhance human connection, not replace it."'
    },
    {
        'id': 23, 'title': 'Urban Planning for Aging Populations', 'sector': 'Engineering',
        'content': 'Cities are redesigning infrastructure to accommodate elderly residents.',
        'mentor_take': 'Dr. Alice T. says: "Inclusive design benefits everyone in society."'
    },
    {
        'id': 24, 'title': 'Online Learning Platforms', 'sector': 'Education & Academia',
        'content': 'MOOCs and interactive courses are revolutionizing lifelong learning.',
        'mentor_take': 'Prof. S. L. says: "Education should be accessible throughout life\'s journey."'
    },
    {
        'id': 25, 'title': 'Cybersecurity in IoT', 'sector': 'Technology',
        'content': 'As IoT devices proliferate, security challenges grow exponentially.',
        'mentor_take': 'John D. says: "Every connected device is a potential vulnerability."'
    },
    {
        'id': 26, 'title': 'Genetic Research Ethics', 'sector': 'Healthcare',
        'content': 'CRISPR technology raises important ethical questions about genetic modification.',
        'mentor_take': 'Dr. Mitchell says: "Scientific advancement must be guided by ethical principles."'
    },
    {
        'id': 27, 'title': 'Smart City Initiatives', 'sector': 'Engineering',
        'content': 'Cities are implementing IoT solutions for efficient resource management.',
        'mentor_take': 'Dr. Alice T. says: "Technology can create more livable, sustainable cities."'
    },
    {
        'id': 28, 'title': 'Financial Inclusion Programs', 'sector': 'Finance & Banking',
        'content': 'Initiatives are bringing banking services to underserved populations.',
        'mentor_take': 'John D. says: "Financial access is essential for economic empowerment."'
    },
    {'id': 29, 'title': 'AI in Drug Discovery', 'sector': 'Healthcare', 'content': 'Machine learning models are accelerating the pace of new pharmaceutical development.', 'mentor_take': 'Dr. Mitchell says: "This could reduce time-to-market for life-saving drugs by years."'},
    {'id': 30, 'title': 'Zero Trust Network Architecture', 'sector': 'Technology', 'content': 'Enterprises are moving away from perimeter-based security to zero trust models.', 'mentor_take': 'John D. says: "Trust nothing, verify everything is the new baseline."'},
    {'id': 31, 'title': 'Hypersonic Flight Developments', 'sector': 'Defense & Aerospace', 'content': 'New testing of hypersonic vehicles shows promise for rapid global deployment.', 'mentor_take': 'Gen. Robert K. says: "Speed is a decisive factor in modern deterrence."'},
    {'id': 32, 'title': 'Decentralized Finance (DeFi) Growth', 'sector': 'Finance & Banking', 'content': 'Smart contracts are creating alternatives to traditional financial intermediaries.', 'mentor_take': 'John D. says: "Transparency and risk must be carefully balanced."'},
    {'id': 33, 'title': 'Legal Implications of Smart Contracts', 'sector': 'Law & Legal Services', 'content': 'Courts are beginning to establish precedents for blockchain-based agreements.', 'mentor_take': 'Judge M. R. says: "The law must adapt to code as contract."'},
    {'id': 34, 'title': 'Personalized AI Tutors', 'sector': 'Education & Academia', 'content': 'AI-driven platforms are offering customized learning paths for students.', 'mentor_take': 'Prof. S. L. says: "Every student learns differently; AI can bridge that gap."'},
    {'id': 35, 'title': 'Advanced Robotics in Manufacturing', 'sector': 'Engineering', 'content': 'Collaborative robots (cobots) are working alongside humans to improve efficiency.', 'mentor_take': 'Dr. Alice T. says: "The future is human-machine synergy."'},
    {'id': 36, 'title': 'Digital Twin Technology', 'sector': 'Engineering', 'content': 'Virtual replicas of physical assets are optimizing urban infrastructure.', 'mentor_take': 'Dr. Alice T. says: "Simulation prevents costly physical errors."'},
    {'id': 37, 'title': 'Telepsychiatry Adoption', 'sector': 'Healthcare', 'content': 'Mental health services via video consultation have seen a massive surge.', 'mentor_take': 'Dr. Mitchell says: "Access to mental health care is finally becoming democratized."'},
    {'id': 38, 'title': 'Edge Computing in IoT', 'sector': 'Technology', 'content': 'Processing data closer to the source is reducing latency for critical applications.', 'mentor_take': 'John D. says: "Real-time decision making requires edge capabilities."'},
    {'id': 39, 'title': 'Commercial Satellite Constellations', 'sector': 'Defense & Aerospace', 'content': 'Low Earth Orbit (LEO) satellites are providing global broadband coverage.', 'mentor_take': 'Gen. Robert K. says: "Information dominance is shifting to space."'},
    {'id': 40, 'title': 'Central Bank Digital Currencies (CBDCs)', 'sector': 'Finance & Banking', 'content': 'Nations are exploring state-backed digital currencies to modernize payments.', 'mentor_take': 'John D. says: "A paradigm shift in national monetary policy."'},
    {'id': 41, 'title': 'AI-Generated Art Copyrights', 'sector': 'Law & Legal Services', 'content': 'Legal debates intensify over who owns the rights to AI-created works.', 'mentor_take': 'Judge M. R. says: "Intellectual property laws face unprecedented challenges."'},
    {'id': 42, 'title': 'Gamification of Learning', 'sector': 'Education & Academia', 'content': 'Interactive game-based learning is increasing student engagement metrics.', 'mentor_take': 'Prof. S. L. says: "Play is the highest form of research."'},
    {'id': 43, 'title': 'Green Hydrogen Production', 'sector': 'Engineering', 'content': 'Advancements in electrolysis are making green hydrogen a viable energy source.', 'mentor_take': 'Dr. Alice T. says: "This could be the key to decarbonizing heavy industry."'},
    {'id': 44, 'title': 'Wearable Health Monitors', 'sector': 'Healthcare', 'content': 'Smartwatches are now capable of detecting early signs of cardiac issues.', 'mentor_take': 'Dr. Mitchell says: "Continuous monitoring is shifting medicine from reactive to proactive."'},
    {'id': 45, 'title': '5G Network Expansion', 'sector': 'Technology', 'content': 'The rollout of 5G is enabling a new generation of connected devices.', 'mentor_take': 'John D. says: "Connectivity is the backbone of the digital economy."'},
    {'id': 46, 'title': 'Cyber Warfare Tactics', 'sector': 'Defense & Aerospace', 'content': 'State-sponsored cyber attacks are targeting critical infrastructure.', 'mentor_take': 'Gen. Robert K. says: "The frontline is no longer just physical."'},
    {'id': 47, 'title': 'Algorithmic Trading Strategies', 'sector': 'Finance & Banking', 'content': 'AI is driving complex, high-frequency trading in global markets.', 'mentor_take': 'John D. says: "Speed and data are the new currencies of Wall Street."'},
    {'id': 48, 'title': 'Privacy-Preserving Technologies', 'sector': 'Technology', 'content': 'Homomorphic encryption allows data processing without revealing raw information.', 'mentor_take': 'John D. says: "We can finally have both utility and privacy."'},
    {'id': 49, 'title': 'Micro-Credentials in Higher Ed', 'sector': 'Education & Academia', 'content': 'Universities are offering bite-sized certifications for specific skills.', 'mentor_take': 'Prof. S. L. says: "Lifelong learning requires flexible, modular education."'},
    {'id': 50, 'title': 'Smart Grid Modernization', 'sector': 'Engineering', 'content': 'Intelligent energy grids are improving distribution efficiency and resilience.', 'mentor_take': 'Dr. Alice T. says: "A modernized grid is essential for renewable integration."'},
    {'id': 51, 'title': 'Precision Medicine Initiatives', 'sector': 'Healthcare', 'content': 'Genomic data is being used to tailor treatments to individual patients.', 'mentor_take': 'Dr. Mitchell says: "One-size-fits-all medicine is becoming obsolete."'},
    {'id': 52, 'title': 'Biometric Authentication in Banking', 'sector': 'Finance & Banking', 'content': 'Banks are using facial recognition and fingerprint scanning for secure access.', 'mentor_take': 'John D. says: "Your identity is your most secure password."'}
]

# List of all expanded sectors
ALL_SECTORS = ['Healthcare', 'Technology', 'Defense & Aerospace', 'Finance & Banking', 'Law & Legal Services', 'Education & Academia', 'Engineering', 'Arts & Entertainment']

# --- ROUTES ---

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('profile'))
    return render_template('landing.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email = ? AND password = ?', (email, password)).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['user_role'] = user['role']
            session['user_name'] = user['name']
            flash('Login successful!', 'success')
            
            # If they haven't verified or filled profile, send to setup
            if not user['verified']:
                return redirect(url_for('setup_profile'))
            return redirect(url_for('profile'))
        else:
            flash('Invalid email or password.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role'] # 'student' or 'retiree'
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
            
            # Auto-login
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
    user_id = session['user_id']
    role = session['user_role']
    conn = get_db()
    
    if request.method == 'POST':
        # Common
        phone = request.form.get('phone', '')
        
        # Verify Govt ID
        govt_id_file = request.files.get('govt_id')
        if govt_id_file and govt_id_file.filename != '':
            s3_link = upload_verification_docs(govt_id_file, user_id)
            conn.execute('INSERT INTO documents (user_id, doc_type, s3_link) VALUES (?, ?, ?)', (user_id, 'Govt ID', s3_link))
        
        if role == 'student':
            learning_goals = request.form.get('learning_goals', '')
            conn.execute('UPDATE users SET phone = ?, learning_goals = ?, verified = 1 WHERE id = ?', (phone, learning_goals, user_id))
        else:
            # Retiree specific fields
            sector = request.form.get('sector', '')
            legacy_bio = request.form.get('legacy_bio', '')
            achievements = request.form.get('achievements', '')
            education = request.form.get('education', '')
            
            conn.execute('UPDATE users SET phone = ?, sector = ?, legacy_bio = ?, achievements = ?, education = ?, verified = 1 WHERE id = ?', 
                         (phone, sector, legacy_bio, achievements, education, user_id))

        # Handle dynamic education uploads
        edu_levels = request.form.getlist('edu_level')
        edu_institutions = request.form.getlist('edu_institution')
        edu_certificates = request.files.getlist('edu_certificate')

        for i in range(len(edu_levels)):
            if i < len(edu_certificates) and edu_certificates[i].filename != '':
                file = edu_certificates[i]
                level = edu_levels[i]
                # Default to a generic institution string if not enough items
                inst = edu_institutions[i] if i < len(edu_institutions) else "Institution"
                s3_link = upload_verification_docs(file, user_id)
                display_type = f"{level} - {inst}"
                conn.execute('INSERT INTO documents (user_id, doc_type, s3_link) VALUES (?, ?, ?)', (user_id, display_type, s3_link))

        # Handle work experience for retirees
        if role == 'retiree':
            work_exp = request.files.get('work_exp_cert')
            if work_exp and work_exp.filename != '':
                s3_link = upload_verification_docs(work_exp, user_id)
                conn.execute('INSERT INTO documents (user_id, doc_type, s3_link) VALUES (?, ?, ?)', (user_id, 'Work Experience Proof', s3_link))
                    
        conn.commit()
        conn.close()
        flash('Profile and Verification Vault updated successfully!', 'success')
        return redirect(url_for('profile'))
        
    conn.close()
    return render_template('setup_profile.html', role=role, sectors=ALL_SECTORS)

@app.route('/profile')
@login_required
def profile():
    user_id = session['user_id']
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    documents = conn.execute('SELECT * FROM documents WHERE user_id = ?', (user_id,)).fetchall()
    conn.close()
    
    # Process goals/achievements into lists for the template
    learning_goals = user['learning_goals'].split('\n') if user['learning_goals'] else []
    achievements = user['achievements'].split('\n') if user['achievements'] else []
    
    return render_template('profile.html', user=user, documents=documents, 
                           learning_goals=learning_goals, achievements=achievements)

def check_and_complete_expired_sessions():
    from datetime import datetime
    conn = get_db()
    now = datetime.now()
    
    # Get all accepted sessions
    sessions = conn.execute("SELECT id, date, time FROM sessions WHERE status = 'accepted'").fetchall()
    
    for session in sessions:
        # Parse session datetime
        date_str = session['date']
        time_str = session['time']
        
        # Convert time to 24-hour format
        if 'AM' in time_str or 'PM' in time_str:
            time_obj = datetime.strptime(time_str, '%I:%M %p')
            time_24 = time_obj.strftime('%H:%M')
        else:
            time_24 = time_str
        
        session_datetime_str = f"{date_str} {time_24}"
        session_datetime = datetime.strptime(session_datetime_str, '%Y-%m-%d %H:%M')
        
        if session_datetime < now:
            conn.execute("UPDATE sessions SET status = 'completed' WHERE id = ?", (session['id'],))
    
    conn.commit()
    conn.close()

@app.route('/tracker')
@login_required
def tracker():
    check_and_complete_expired_sessions()  # Check and complete expired sessions
    
    user_id = session['user_id']
    role = session['user_role']
    conn = get_db()
    
    if role == 'student':
        # Fetch sessions for student
        user = conn.execute('SELECT reverse_mentor_mode FROM users WHERE id = ?', (user_id,)).fetchone()
        sessions = conn.execute('''
            SELECT s.*, u.name as retiree_name, u.avg_rating, u.review_count 
            FROM sessions s JOIN users u ON s.retiree_id = u.id 
            WHERE s.student_id = ? ORDER BY s.date DESC
        ''', (user_id,)).fetchall()
        conn.close()
        user_data = {
            'type': role,
            'reverse_mentor_mode': user['reverse_mentor_mode'] if user else 0,
            'sessions_attended': len([s for s in sessions if s['status'] in ['accepted', 'completed']]),
            'sessions': sessions,
            'badges': [
                {'name': 'Critical Thinking', 'icon': 'bi-lightbulb'},
                {'name': 'Active Listener', 'icon': 'bi-laptop'}
            ]
        }
        return render_template('tracker.html', user=user_data)
    else:
        # Fetch sessions for retiree
        user = conn.execute('SELECT mentor_mode, reverse_mentor_mode FROM users WHERE id = ?', (user_id,)).fetchone()
        sessions = conn.execute('''
            SELECT s.*, u.name as student_name, u.avg_rating, u.review_count 
            FROM sessions s JOIN users u ON s.student_id = u.id 
            WHERE s.retiree_id = ? ORDER BY s.date ASC
        ''', (user_id,)).fetchall()
        conn.close()
        
        user_data = {
            'type': role,
            'mentor_mode': user['mentor_mode'],
            'reverse_mentor_mode': user['reverse_mentor_mode'],
            'pending_sessions': [s for s in sessions if s['status'] == 'pending'],
            'upcoming_sessions': [s for s in sessions if s['status'] == 'accepted'],
            'completed_sessions': [s for s in sessions if s['status'] == 'completed']
        }
        return render_template('tracker.html', user=user_data)

@app.route('/news')
@login_required
def news():
    sector_filter = request.args.get('sector')
    filtered_news = NEWS_ARTICLES
    if sector_filter:
        filtered_news = [n for n in NEWS_ARTICLES if n['sector'] == sector_filter]
    
    return render_template('news.html', articles=filtered_news, sectors=ALL_SECTORS, current_filter=sector_filter, user_role=session['user_role'])

@app.route('/post_news', methods=['GET', 'POST'])
@login_required
def post_news():
    if session['user_role'] != 'retiree':
        flash('Only retirees can post news.', 'warning')
        return redirect(url_for('news'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        sector = request.form.get('sector')
        content = request.form.get('content')
        mentor_take = request.form.get('mentor_take')
        
        # Get user name
        conn = get_db()
        user = conn.execute('SELECT name FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()
        
        new_article = {
            'id': len(NEWS_ARTICLES) + 1,
            'title': title,
            'sector': sector,
            'content': content,
            'mentor_take': f"{user['name']} says: \"{mentor_take}\""
        }
        NEWS_ARTICLES.append(new_article)
        
        flash('News article posted successfully!', 'success')
        return redirect(url_for('news'))
    
    return render_template('post_news.html', sectors=ALL_SECTORS)

@app.route('/booking')
@login_required
def booking():
    sector_filter = request.args.get('sector')
    user_id = session['user_id']
    user_role = session['user_role']
    conn = get_db()
    
    # Get current user quiz answers
    user_data = conn.execute("SELECT quiz_answers FROM users WHERE id = ?", (user_id,)).fetchone()
    import json
    user_quiz = json.loads(user_data['quiz_answers']) if user_data and user_data['quiz_answers'] else {}
    
    def calculate_match(target_quiz_str):
        if not target_quiz_str or not user_quiz: return 0
        target_quiz = json.loads(target_quiz_str)
        score = 0
        if user_quiz.get('q1') == target_quiz.get('q1'): score += 33
        if user_quiz.get('q2') == target_quiz.get('q2'): score += 33
        if user_quiz.get('q3') == target_quiz.get('q3'): score += 34
        return score

    if user_role == 'student':
        query = 'SELECT id, name, sector, legacy_bio as role, avg_rating, review_count, quiz_answers FROM users WHERE role="retiree" AND verified=1 AND mentor_mode=1'
        if sector_filter:
            query += ' AND sector = ?'
            db_targets = conn.execute(query, (sector_filter,)).fetchall()
        else:
            db_targets = conn.execute(query).fetchall()
    else:
        # Retiree looking at Students for Reverse Mentorship
        query = 'SELECT id, name, "Technology" as sector, "Reverse Mentor" as role, avg_rating, review_count, quiz_answers FROM users WHERE role="student" AND verified=1 AND reverse_mentor_mode=1'
        db_targets = conn.execute(query).fetchall()

    targets = []
    for r in db_targets:
        r_dict = dict(r)
        r_dict['match_percent'] = calculate_match(r_dict['quiz_answers'])
        targets.append(r_dict)
        
    # Get booked times for each target to disable them on frontend
    booked_times = {}
    sessions = conn.execute("SELECT retiree_id, date, time FROM sessions WHERE status IN ('pending', 'accepted')").fetchall()
    for s in sessions:
        rid = s['retiree_id']
        if rid not in booked_times:
            booked_times[rid] = []
        booked_times[rid].append(f"{s['date']}_{s['time']}")

    conn.close()
    
    return render_template('booking.html', retirees=targets, sectors=ALL_SECTORS, 
                           current_filter=sector_filter, user_role=user_role,
                           booked_times=booked_times)

@app.route('/book_session/<int:target_id>', methods=['POST'])
@login_required
def book_session(target_id):
    date = request.form.get('date')
    time = request.form.get('time')
    subject = request.form.get('subject')
    
    conn = get_db()
    
    if session['user_role'] == 'retiree':
        student_id = target_id
        retiree_id = session['user_id']
        flash_msg = 'Successfully requested a reverse mentorship session!'
    else:
        student_id = session['user_id']
        retiree_id = target_id
        flash_msg = 'Successfully requested a 30-minute session! Waiting for mentor approval.'
    
    initiator_role = session['user_role']
    
    # Check if time is already booked for either party
    existing = conn.execute("SELECT id FROM sessions WHERE (retiree_id = ? OR student_id = ?) AND date = ? AND time = ? AND status IN ('pending', 'accepted')", 
                            (retiree_id, student_id, date, time)).fetchone()
    if existing:
        flash('This time slot has already been requested or booked. Please choose another.', 'danger')
    else:
        conn.execute('INSERT INTO sessions (student_id, retiree_id, date, time, subject, initiator_role) VALUES (?, ?, ?, ?, ?, ?)',
                     (student_id, retiree_id, date, time, subject, initiator_role))
        conn.commit()
        flash(flash_msg, 'success')
        
    conn.close()
    return redirect(url_for('booking'))

@app.route('/accept_session/<int:session_id>', methods=['POST'])
@login_required
def accept_session(session_id):
    conn = get_db()
    if session['user_role'] == 'retiree':
        conn.execute("UPDATE sessions SET status = 'accepted' WHERE id = ? AND retiree_id = ?", (session_id, session['user_id']))
    else:
        conn.execute("UPDATE sessions SET status = 'accepted' WHERE id = ? AND student_id = ?", (session_id, session['user_id']))
    conn.commit()
    conn.close()
    publish_notification(f"Your session (ID: {session_id}) has been accepted!")
    flash('Session accepted. An AWS SNS notification has been sent.', 'success')
    return redirect(url_for('tracker'))

@app.route('/deny_session/<int:session_id>', methods=['POST'])
@login_required
def deny_session(session_id):
    conn = get_db()
    if session['user_role'] == 'retiree':
        conn.execute("UPDATE sessions SET status = 'denied' WHERE id = ? AND retiree_id = ?", (session_id, session['user_id']))
    else:
        conn.execute("UPDATE sessions SET status = 'denied' WHERE id = ? AND student_id = ?", (session_id, session['user_id']))
    conn.commit()
    conn.close()
    flash('Session denied.', 'warning')
    return redirect(url_for('tracker'))

@app.route('/toggle_mentor_mode', methods=['POST'])
@login_required
def toggle_mentor_mode():
    conn = get_db()
    current = conn.execute("SELECT mentor_mode FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    new_mode = 0 if current['mentor_mode'] else 1
    conn.execute("UPDATE users SET mentor_mode = ? WHERE id = ?", (new_mode, session['user_id']))
    conn.commit()
    conn.close()
    flash(f"Mentor mode is now {'ON' if new_mode else 'OFF'}.", 'info')
    return redirect(url_for('tracker'))

@app.route('/toggle_reverse_mentor_mode', methods=['POST'])
@login_required
def toggle_reverse_mentor_mode():
    conn = get_db()
    current = conn.execute("SELECT reverse_mentor_mode FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    new_mode = 0 if current['reverse_mentor_mode'] else 1
    conn.execute("UPDATE users SET reverse_mentor_mode = ? WHERE id = ?", (new_mode, session['user_id']))
    conn.commit()
    conn.close()
    flash(f"Reverse Mentor mode is now {'ON' if new_mode else 'OFF'}.", 'info')
    return redirect(url_for('tracker'))

@app.route('/cancel_session', methods=['POST'])
@login_required
def cancel_session():
    publish_notification(f"A session has been cancelled.")
    flash('Session cancelled successfully. Notification emails sent via AWS SNS.', 'warning')
    return redirect(url_for('tracker'))

@app.route('/masterclass')
@login_required
def masterclass():
    meeting_id = "masterclass-chime-id-9999"
    return render_template('masterclass.html', meeting_id=meeting_id, user_role=session['user_role'])

@app.route('/host_masterclass', methods=['GET', 'POST'])
@login_required
def host_masterclass():
    if session['user_role'] != 'retiree':
        flash('Only retirees can host masterclasses.', 'warning')
        return redirect(url_for('masterclass'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        date = request.form.get('date')
        time = request.form.get('time')
        max_students = request.form.get('max_students')
        description = request.form.get('description')
        
        # Here we would save to database, but for now just flash success
        flash(f'Masterclass "{title}" scheduled successfully!', 'success')
        return redirect(url_for('masterclass'))
    
    return render_template('host_masterclass.html')

@app.route('/toggle_tech_help', methods=['POST'])
@login_required
def toggle_tech_help():
    conn = get_db()
    current = conn.execute("SELECT tech_help_mode FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    new_mode = 0 if current['tech_help_mode'] else 1
    conn.execute("UPDATE users SET tech_help_mode = ? WHERE id = ?", (new_mode, session['user_id']))
    conn.commit()
    conn.close()
    flash(f"Tech-Help mode is now {'ON' if new_mode else 'OFF'}.", 'info')
    return redirect(url_for('profile'))

@app.route('/meeting/<int:session_id>')
@login_required
def meeting(session_id):
    conn = get_db()
    s = conn.execute("SELECT s.*, u1.name as student_name, u2.name as mentor_name FROM sessions s JOIN users u1 ON s.student_id = u1.id JOIN users u2 ON s.retiree_id = u2.id WHERE s.id = ?", (session_id,)).fetchone()
    conn.close()
    if not s:
        flash('Meeting not found.', 'danger')
        return redirect(url_for('tracker'))
    return render_template('meeting.html', session_data=s, user_role=session['user_role'])

@app.route('/api/generate_summary/<int:session_id>', methods=['POST'])
@login_required
def generate_summary(session_id):
    data = request.get_json() or {}
    transcript = data.get('transcript', "Session transcript simulation.")
    
    conn = get_db()
    s = conn.execute("SELECT subject FROM sessions WHERE id = ?", (session_id,)).fetchone()
    subject = s['subject'] if s else 'the session'
    
    summary = generate_ai_summary(session_id, transcript, subject)
    conn.execute("UPDATE sessions SET key_takeaways = ? WHERE id = ?", (summary, session_id))
    conn.commit()
    conn.close()
    return {'status': 'success', 'summary': summary}

@app.route('/api/save_homework/<int:session_id>', methods=['POST'])
@login_required
def save_homework(session_id):
    hw = request.json.get('homework')
    conn = get_db()
    conn.execute("UPDATE sessions SET homework_tasks = ? WHERE id = ?", (hw, session_id))
    conn.commit()
    conn.close()
    return {'status': 'success'}

@app.route('/rate_session/<int:session_id>', methods=['GET', 'POST'])
@login_required
def rate_session(session_id):
    user_role = session['user_role']
    conn = get_db()
    s = conn.execute("SELECT s.*, u1.name as student_name, u2.name as mentor_name FROM sessions s JOIN users u1 ON s.student_id = u1.id JOIN users u2 ON s.retiree_id = u2.id WHERE s.id = ?", (session_id,)).fetchone()
    
    if request.method == 'POST':
        rating = int(request.form.get('rating', 0))
        target_id = s['retiree_id'] if user_role == 'student' else s['student_id']
        
        if user_role == 'student':
            conn.execute("UPDATE sessions SET mentor_stars = ? WHERE id = ?", (rating, session_id))
        else:
            conn.execute("UPDATE sessions SET student_stars = ? WHERE id = ?", (rating, session_id))
            
        # Update avg rating for target
        target_user = conn.execute("SELECT avg_rating, review_count FROM users WHERE id = ?", (target_id,)).fetchone()
        rc = target_user['review_count']
        avg = target_user['avg_rating']
        new_avg = ((avg * rc) + rating) / (rc + 1) if rc > 0 else rating
        
        conn.execute("UPDATE users SET avg_rating = ?, review_count = ? WHERE id = ?", (new_avg, rc + 1, target_id))
        conn.commit()
        
        # Boto3 hook placeholder
        import boto3_services
        if hasattr(boto3_services, 'update_rating_metrics'):
            boto3_services.update_rating_metrics(target_id, new_avg, rc + 1)
        
        conn.close()
        flash('Thank you for submitting your rating! Mutual accountability keeps our community strong.', 'success')
        return redirect(url_for('tracker'))
        
    conn.close()
    return render_template('rate_session.html', session_data=s, user_role=user_role)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

import sqlite3
import os

def init_db():
    db_path = 'bridgethegap.db'
    if os.path.exists(db_path):
        os.remove(db_path)
    
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Create Users table
    c.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            verified BOOLEAN DEFAULT 0,
            mentor_mode BOOLEAN DEFAULT 1,
            reverse_mentor_mode BOOLEAN DEFAULT 0,
            tech_help_mode BOOLEAN DEFAULT 0,
            avg_rating FLOAT DEFAULT 0.0,
            review_count INTEGER DEFAULT 0,
            quiz_answers TEXT,
            profile_photo TEXT,
            phone TEXT,
            sector TEXT,
            legacy_bio TEXT,
            achievements TEXT,
            education TEXT,
            learning_goals TEXT,
            time_credits INTEGER DEFAULT 0
        )
    ''')
    
    # Create Documents table for the Verification Vault
    c.execute('''
        CREATE TABLE documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            doc_type TEXT,
            s3_link TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    # Create Sessions table
    c.execute('''
        CREATE TABLE sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            retiree_id INTEGER,
            date TEXT,
            time TEXT,
            subject TEXT,
            status TEXT DEFAULT 'pending',
            mentor_stars INTEGER,
            student_stars INTEGER,
            homework_tasks TEXT,
            key_takeaways TEXT,
            FOREIGN KEY(student_id) REFERENCES users(id),
            FOREIGN KEY(retiree_id) REFERENCES users(id)
        )
    ''')
    
    # Insert Dummy Retirees
    dummy_retirees = [
        ('Dr. Sarah Mitchell', 'sarah@example.com', 'password123', 'retiree', 1, 1, 'Healthcare', 'Former Chief Medical Officer', 4.8, 24, '{"q1":"Visual","q2":"Structured","q3":"Theory"}'),
        ('John Davis', 'john@example.com', 'password123', 'retiree', 1, 1, 'Finance & Banking', 'Retired CISO, Global Bank', 4.5, 12, '{"q1":"Auditory","q2":"Flexible","q3":"Practical"}'),
        ('Alice Thompson', 'alice@example.com', 'password123', 'retiree', 1, 1, 'Technology', 'Ex-Senior Cloud Architect', 5.0, 8, '{"q1":"Visual","q2":"Flexible","q3":"Practical"}'),
        ('Gen. Robert King', 'robert@example.com', 'password123', 'retiree', 1, 1, 'Defense & Aerospace', 'Retired Four-Star General', 4.2, 30, '{"q1":"Auditory","q2":"Structured","q3":"Theory"}')
    ]
    
    c.executemany('''
        INSERT INTO users (name, email, password, role, verified, mentor_mode, sector, legacy_bio, avg_rating, review_count, quiz_answers)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', dummy_retirees)
    
    # Insert Dummy Student
    c.execute('''
        INSERT INTO users (name, email, password, role, verified, learning_goals, avg_rating, review_count, quiz_answers)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', ('Test Student', 'student@example.com', 'password123', 'student', 1, 'Learn Healthcare\\nLearn AI', 4.9, 5, '{"q1":"Visual","q2":"Structured","q3":"Practical"}'))
    
    conn.commit()
    conn.close()
    print("Database 'bridgethegap.db' initialized successfully with dummy data.")

if __name__ == '__main__':
    init_db()

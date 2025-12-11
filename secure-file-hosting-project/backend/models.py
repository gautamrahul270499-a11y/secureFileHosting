from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Initialize SQLAlchemy
db = SQLAlchemy()

# --- User Model (Authentication Information) ---
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)                 # id [cite: 39]
    username = db.Column(db.String(80), unique=True, nullable=False) # username [cite: 39]
    email = db.Column(db.String(120), unique=True, nullable=False)   # email [cite: 39]
    hashed_password = db.Column(db.String(128), nullable=False)      # hashed password [cite: 39]
    created_at = db.Column(db.DateTime, default=datetime.utcnow)     # created_at [cite: 39]
    
    # Relationship to files uploaded by this user
    files = db.relationship('File', backref='uploader', lazy=True)

    def __repr__(self):
        return f'<User {self.username}>'

# --- File Metadata Model ---
class File(db.Model):
    __tablename__ = 'files'
    id = db.Column(db.Integer, primary_key=True)                 # id [cite: 40]
    filename = db.Column(db.String(255), nullable=False)         # filename [cite: 40]
    path = db.Column(db.String(255), unique=True, nullable=False) # path [cite: 40]
    size = db.Column(db.Integer, nullable=False)                 # size [cite: 40]
    privacy = db.Column(db.String(10), default='private', nullable=False) # privacy (public/private) [cite: 40, 7]
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow) # uploaded_at [cite: 40]
    
    # Foreign key to the User table
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False) # uploaded_by [cite: 40]

    def __repr__(self):
        return f'<File {self.filename}>'
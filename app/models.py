from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.String(20), default='citizen')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    complaints = db.relationship(
        'Complaint',
        backref='submitter',
        foreign_keys='Complaint.user_id',
        lazy=True,
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    complaint_type = db.Column(db.String(50))
    status = db.Column(db.String(20), default='pending')
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    assignee = db.relationship('User', foreign_keys=[assigned_to])

    evidence = db.relationship(
        'Evidence',
        backref='complaint',
        lazy=True,
        cascade='all, delete-orphan',
    )
    assignee = db.relationship(
        'User',
        foreign_keys=[assigned_to],
        backref='assigned_complaints',
    )


class Evidence(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(300))
    original_filename = db.Column(db.String(300))
    file_type = db.Column(db.String(50))
    file_hash = db.Column(db.String(64))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaint.id'), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    tx_hash = db.Column(db.String(66), nullable=True)
    ipfs_cid = db.Column(db.String(100), nullable=True) 
    blockchain_stored = db.Column(db.Boolean, default=False)

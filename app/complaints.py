import hashlib
import os
import uuid

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from . import db
from .models import Complaint, Evidence
from .blockchain import store_evidence_on_chain
from .ipfs_storage import upload_to_ipfs

complaints = Blueprint('complaints', __name__, url_prefix='/complaints')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'txt', 'eml', 'msg', 'csv'}

COMPLAINT_TYPES = [
    'phishing', 'fraud', 'hacking', 'identity_theft',
    'cyberbullying', 'ransomware', 'other',
]

STAFF_ROLES = {'investigator', 'officer', 'admin'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_file_type(extension):
    if extension in {'png', 'jpg', 'jpeg', 'gif'}:
        return 'image'
    if extension in {'pdf', 'txt', 'csv'}:
        return 'document'
    if extension in {'eml', 'msg'}:
        return 'email'
    return 'other'


def can_submit(role):
    return role == 'citizen'


def can_view_all(role):
    return role in STAFF_ROLES


def can_view_complaint(complaint):
    if current_user.role in STAFF_ROLES:
        return True
    return complaint.user_id == current_user.id


@complaints.route('/submit', methods=['GET', 'POST'])
@login_required
def submit():
    if not can_submit(current_user.role):
        flash('You do not have permission to submit complaints.', 'error')
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        complaint_type = request.form.get('complaint_type', '').strip()
        files = request.files.getlist('evidence')

        if not title or not description or not complaint_type:
            flash('Title, description, and complaint type are required.', 'error')
            return render_template('complaints/submit.html', complaint_types=COMPLAINT_TYPES)

        if complaint_type not in COMPLAINT_TYPES:
            flash('Invalid complaint type.', 'error')
            return render_template('complaints/submit.html', complaint_types=COMPLAINT_TYPES)

        uploaded_files = [f for f in files if f and f.filename]
        for file in uploaded_files:
            if not allowed_file(file.filename):
                flash(
                    f'File type not allowed: {file.filename}. '
                    f'Allowed types: {", ".join(sorted(ALLOWED_EXTENSIONS))}',
                    'error',
                )
                return render_template('complaints/submit.html', complaint_types=COMPLAINT_TYPES)

        complaint = Complaint(
            title=title,
            description=description,
            complaint_type=complaint_type,
            user_id=current_user.id,
        )
        db.session.add(complaint)
        db.session.flush()

        upload_folder = current_app.config['UPLOAD_FOLDER']
        for file in uploaded_files:
            original_filename = secure_filename(file.filename)
            extension = original_filename.rsplit('.', 1)[1].lower()
            unique_filename = f'{uuid.uuid4().hex}_{original_filename}'
            file_path = os.path.join(upload_folder, unique_filename)

            file_contents = file.read()
            file_hash = hashlib.sha256(file_contents).hexdigest()

            with open(file_path, 'wb') as saved_file:
                saved_file.write(file_contents)

            ipfs_cid = upload_to_ipfs(file_contents, original_filename)

            evidence = Evidence(
                filename=unique_filename,
                original_filename=original_filename,
                file_type=get_file_type(extension),
                file_hash=file_hash,
                complaint_id=complaint.id,
                ipfs_cid=ipfs_cid,
            )
            db.session.add(evidence)
            db.session.flush()

            tx = store_evidence_on_chain(file_hash, original_filename, complaint.id)
            if tx:
                evidence.tx_hash = tx
                evidence.blockchain_stored = True

        db.session.commit()
        flash('Complaint submitted successfully', 'success')
        return redirect(url_for('complaints.my_complaints'))

    return render_template('complaints/submit.html', complaint_types=COMPLAINT_TYPES)


@complaints.route('/my')
@login_required
def my_complaints():
    user_complaints = (
        Complaint.query.filter_by(user_id=current_user.id)
        .order_by(Complaint.submitted_at.desc())
        .all()
    )
    return render_template('complaints/my_complaints.html', complaints=user_complaints)


@complaints.route('/<int:id>')
@login_required
def detail(id):
    complaint = Complaint.query.get_or_404(id)
    if not can_view_complaint(complaint):
        flash('You do not have permission to view this complaint.', 'error')
        return redirect(url_for('complaints.my_complaints'))
    return render_template('complaints/detail.html', complaint=complaint)


@complaints.route('/all')
@login_required
def all_complaints():
    if not can_view_all(current_user.role):
        return redirect(url_for('complaints.my_complaints'))
    all_items = Complaint.query.order_by(Complaint.submitted_at.desc()).all()
    return render_template('complaints/all_complaints.html', complaints=all_items)
# app.py
"""
Single-file Flask app containing:
- User registration (OTP via Gmail SMTP), login, KYC upload (Aadhaar/PAN), claims
- Agent register/login/dashboard; full policy management (add/edit/delete) and claim review
- Admin manual dashboard: KYC requests, approve/reject, user suspend/activate, audit log
- SQLite DB in instance/insurance.db and uploads in uploads/
"""
from flask import Flask, render_template, redirect, url_for, flash, session, request, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Email, Length, Regexp
from flask_mail import Mail, Message
from datetime import datetime, timedelta
import os, random, string,threading,time
from functools import wraps

# dotenv optional
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# ---------------------
# App config
# ---------------------
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'replace-this-secret')

# Use an instance DB folder to avoid stray DBs
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
os.makedirs(INSTANCE_DIR, exist_ok=True)
DB_PATH = os.path.join(INSTANCE_DIR, 'insurance.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Uploads
UPLOADS = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOADS, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOADS

# Flask-Mail (Gmail SMTP). Make sure MAIL_USERNAME and MAIL_PASSWORD are set (app password).
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = app.config['MAIL_USERNAME']

mail = Mail(app)

# quick debug print (console)
print("MAIL_USERNAME:", app.config['MAIL_USERNAME'])
print("MAIL_DEFAULT_SENDER:", app.config['MAIL_DEFAULT_SENDER'])
print("DB used:", DB_PATH)

# ---------------------
# DB
# ---------------------
db = SQLAlchemy(app)

# ---------------------
# Models
# ---------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    claims = db.relationship('Claim', backref='user', lazy=True)
    purchases = db.relationship('UserPolicy', backref='user', lazy=True)

    # KYC
    kyc_status = db.Column(db.String(20), default='NotSubmitted')  # NotSubmitted / Pending / Verified / Rejected
    aadhar_number = db.Column(db.String(32))
    pan_number = db.Column(db.String(32))
    kyc_document = db.Column(db.String(200))
    active = db.Column(db.Boolean, default=True)

class Agent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    company_name = db.Column(db.String(120), nullable=False)
    agent_code = db.Column(db.String(20), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Policy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    premium = db.Column(db.Float, nullable=False)
    coverage_amount = db.Column(db.Float, nullable=False)

class Claim(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference_id = db.Column(db.String(30), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    policy_type = db.Column(db.String(100), nullable=False)
    claim_amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=False)
    document_path = db.Column(db.String(200))
    status = db.Column(db.String(20), default='Pending')  # Pending/Approved/Rejected
    reviewed_by = db.Column(db.Integer, db.ForeignKey('agent.id'), nullable=True)
    review_notes = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_role = db.Column(db.String(20))  # user/agent/admin
    actor_id = db.Column(db.Integer, nullable=True)
    action = db.Column(db.String(400))
    target_user_id = db.Column(db.Integer, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# ---------------------
# Forms
# ---------------------
class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=80)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

class AgentRegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=80)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    company_name = StringField('Company Name', validators=[DataRequired(), Length(min=3)])
    agent_code = StringField('Agent Code', validators=[DataRequired(), Length(min=5, max=20)])

class ClaimForm(FlaskForm):
    policy_type = SelectField('Policy Type', choices=[], validators=[DataRequired()])
    claim_amount = StringField('Claim Amount', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=10)])

class ClaimReviewForm(FlaskForm):
    action = SelectField('Action', choices=[('', 'Select Action'), ('Approved', 'Approve'), ('Rejected', 'Reject')], validators=[DataRequired()])
    review_notes = TextAreaField('Review Notes', validators=[DataRequired(), Length(min=5)])

class AgentPolicyForm(FlaskForm):
    name = StringField('Policy Name', validators=[DataRequired(), Length(min=3, max=100)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=10)])
    premium = StringField('Premium', validators=[DataRequired()])
    coverage_amount = StringField('Coverage Amount', validators=[DataRequired()])

class AdminLoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

class KYCForm(FlaskForm):
    aadhar_number = StringField(
        'Aadhar Number',
        validators=[
            DataRequired(),
            Regexp(r'^\d{12}$', message="Aadhaar must be exactly 12 digits.")
        ]
    )
    pan_number = StringField(
        'PAN Number',
        validators=[
            DataRequired(),
            Regexp(r'^[A-Za-z]{5}\d{4}[A-Za-z]$', message="PAN must be 5 letters, 4 digits, and 1 letter (e.g. ABCDE1234F).")
        ]
    )

# ---------------------
# Helpers & Decorators
# ---------------------
def log_action(role, actor_id, action, target_user_id=None):
    entry = AuditLog(actor_role=role, actor_id=actor_id, action=action, target_user_id=target_user_id)
    db.session.add(entry)
    db.session.commit()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('login', next=request.path))
        u = User.query.get(session['user_id'])
        if not u or not u.active:
            flash('Account suspended or invalid. Contact admin.', 'danger')
            session.clear()
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def agent_login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'agent_id' not in session:
            flash('Please login as an agent first.', 'warning')
            return redirect(url_for('agent_login', next=request.path))
        return f(*args, **kwargs)
    return decorated

def admin_login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please login as admin first.', 'warning')
            return redirect(url_for('admin_login', next=request.path))
        return f(*args, **kwargs)
    return decorated

def gen_ref():
    ts = datetime.utcnow().strftime('%Y%m%d')
    rand = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"CLM-{ts}-{rand}"

def gen_otp(n=6):
    return ''.join(random.choices(string.digits, k=n))

# ---------------------
# Public / User Routes
# ---------------------
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if 'agent_id' in session:
        return redirect(url_for('agent_dashboard'))
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter((User.email == form.email.data) | (User.username == form.username.data)).first():
            flash('User already exists.', 'danger')
        else:
            # start OTP flow (registration only)
            session['pending_registration'] = {
                'email': form.email.data, 'username': form.username.data, 'password': form.password.data
            }
            otp = gen_otp()
            session['registration_otp'] = otp
            session['registration_otp_expiry'] = (datetime.utcnow() + timedelta(minutes=10)).isoformat()
            try:
                msg = Message("Your Registration OTP", recipients=[form.email.data])
                msg.body = f"Your OTP for registration is: {otp}. It expires in 10 minutes."
                mail.send(msg)
                flash('OTP sent to your email. Enter it to complete registration.', 'info')
                return redirect(url_for('verify_otp'))
            except Exception as e:
                flash('Failed to send OTP email. Check mail settings. Error: ' + str(e), 'danger')
    return render_template('register.html', form=form)

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        otp_input = request.form.get('otp', '').strip()
        pending = session.get('pending_registration')
        saved = session.get('registration_otp')
        expiry_iso = session.get('registration_otp_expiry')
        expiry = None
        if expiry_iso:
            expiry = datetime.fromisoformat(expiry_iso)
        if not pending:
            flash('No pending registration. Please register.', 'warning')
            return redirect(url_for('register'))
        if not saved or (expiry and datetime.utcnow() > expiry):
            flash('OTP expired. Register again to get a new OTP.', 'danger')
            session.pop('registration_otp', None)
            session.pop('registration_otp_expiry', None)
            session.pop('pending_registration', None)
            return redirect(url_for('register'))
        if otp_input == saved:
            new_user = User(email=pending['email'], username=pending['username'], password=pending['password'])
            db.session.add(new_user)
            db.session.commit()
            log_action('user', new_user.id, 'Registered (OTP verified)', target_user_id=new_user.id)
            session.pop('registration_otp', None)
            session.pop('registration_otp_expiry', None)
            session.pop('pending_registration', None)
            flash('Registration successful. Please login and complete KYC.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Invalid OTP. Try again.', 'danger')
    return render_template('verify_otp.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        u = User.query.filter_by(username=form.username.data).first()
        if u and u.password == form.password.data:
            if not u.active:
                flash('Account suspended. Contact admin.', 'danger')
                return render_template('login.html', form=form)
            session.clear()
            session['user_id'] = u.id
            session['username'] = u.username
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    u = User.query.get(session['user_id'])
    claims = Claim.query.filter_by(user_id=u.id).order_by(Claim.submitted_at.desc()).all()
    return render_template('dashboard.html', user=u, claims=claims)

@app.route('/submit-claim', methods=['GET', 'POST'])
@login_required
def submit_claim():
    form = ClaimForm()
    user = User.query.get(session['user_id'])
    purchased_ids = [p.policy_id for p in UserPolicy.query.filter_by(user_id=user.id).all()]

    if not purchased_ids:
        flash('You must purchase a policy before submitting a claim.', 'warning')
        return redirect(url_for('browse_policies'))

    policies = Policy.query.filter(Policy.id.in_(purchased_ids)).order_by(Policy.name).all()
    form.policy_type.choices = [(str(p.id), p.name) for p in policies]

    selected_policy = None
    policy_id = request.args.get('policy_id')
    if policy_id and policy_id.isdigit():
        pid = int(policy_id)
        if pid in purchased_ids:
            selected_policy = Policy.query.get(pid)

    if user.kyc_status != 'Verified':
        flash('Please complete and verify your KYC before submitting claims.', 'warning')
        return redirect(url_for('kyc_upload'))

    if form.validate_on_submit():
        try:
            policy_choice_id = int(form.policy_type.data)
            if policy_choice_id not in purchased_ids:
                flash('You can only submit claims for purchased policies.', 'danger')
                return redirect(url_for('submit_claim'))

            claim_amount = float(form.claim_amount.data)
            doc = request.files.get('document')
            doc_name = None
            if doc and doc.filename:
                doc_name = f"{gen_ref()}_{doc.filename}"
                doc.save(os.path.join(app.config['UPLOAD_FOLDER'], doc_name))

            claim = Claim(
                reference_id=gen_ref(),
                user_id=user.id,
                policy_type=Policy.query.get(policy_choice_id).name,
                claim_amount=claim_amount,
                description=form.description.data,
                document_path=doc_name
            )
            db.session.add(claim)
            db.session.commit()
            log_action('user', user.id, f'Submitted claim {claim.reference_id}', target_user_id=user.id)
            flash(f"Claim submitted successfully! Reference ID: {claim.reference_id}", "success")
            return redirect(url_for('dashboard'))
        except ValueError:
            flash('Invalid claim amount.', 'danger')

    return render_template('submit_claim.html', form=form, policies=policies, selected_policy=selected_policy)

@app.route('/claim/<reference_id>')
@login_required
def view_claim(reference_id):
    cl = Claim.query.filter_by(reference_id=reference_id, user_id=session['user_id']).first()
    if not cl:
        flash('Claim not found.', 'danger')
        return redirect(url_for('dashboard'))
    return render_template('view_claim.html', claim=cl)

@app.route('/kyc-upload', methods=['GET', 'POST'])
@login_required
def kyc_upload():
    form = KYCForm()
    user = User.query.get(session['user_id'])
    if form.validate_on_submit():
        f = request.files.get('kyc_document')
        fname = None
        if f and f.filename:
            fname = f"{user.id}_kyc_{int(datetime.utcnow().timestamp())}_{f.filename}"
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], fname))

        aadhar = form.aadhar_number.data.strip()
        pan = form.pan_number.data.strip().upper()

        # Double-check validity server-side (extra safe)
        import re
        if not re.fullmatch(r'\d{12}', aadhar):
            flash('Aadhaar must be exactly 12 digits.', 'danger')
            return render_template('kyc_upload.html', form=form, user=user)
        if not re.fullmatch(r'^[A-Z]{5}\d{4}[A-Z]$', pan):
            flash('PAN must be in format: 5 letters, 4 digits, 1 letter (e.g. ABCDE1234F).', 'danger')
            return render_template('kyc_upload.html', form=form, user=user)

        user.aadhar_number = aadhar
        user.pan_number = pan
        user.kyc_document = fname
        user.kyc_status = 'Pending'
        db.session.commit()
        log_action('user', user.id, 'Uploaded KYC (Pending review)', target_user_id=user.id)
        flash('KYC submitted and is pending admin review.', 'info')
        return redirect(url_for('dashboard'))

    # Prefill previous data if exists
    if user.aadhar_number:
        form.aadhar_number.data = user.aadhar_number
    if user.pan_number:
        form.pan_number.data = user.pan_number
    return render_template('kyc_upload.html', form=form, user=user)

# ---------------------
# Agent routes
# ---------------------
@app.route('/agent/register', methods=['GET', 'POST'])
def agent_register():
    form = AgentRegistrationForm()
    if form.validate_on_submit():
        if Agent.query.filter((Agent.email == form.email.data) | (Agent.username == form.username.data) | (Agent.agent_code == form.agent_code.data)).first():
            flash('Agent already exists.', 'danger')
        else:
            a = Agent(email=form.email.data, username=form.username.data, password=form.password.data,
                      company_name=form.company_name.data, agent_code=form.agent_code.data)
            db.session.add(a)
            db.session.commit()
            log_action('agent', a.id, 'Registered agent', target_user_id=a.id)
            flash('Agent registered successfully. Please login.', 'success')
            return redirect(url_for('agent_login'))
    return render_template('agent_register.html', form=form)

@app.route('/agent/login', methods=['GET', 'POST'])
def agent_login():
    form = LoginForm()
    if form.validate_on_submit():
        a = Agent.query.filter_by(username=form.username.data).first()
        if a and a.password == form.password.data:
            session.clear()
            session['agent_id'] = a.id
            session['agent_username'] = a.username
            session['agent_company'] = a.company_name
            flash('Agent logged in successfully!', 'success')
            return redirect(url_for('agent_dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('agent_login.html', form=form)

@app.route('/agent/logout')
def agent_logout():
    session.clear()
    flash('Agent logged out.', 'info')
    return redirect(url_for('agent_login'))

@app.route('/agent/dashboard')
@agent_login_required
def agent_dashboard():
    agent_id = session.get('agent_id')
    if not agent_id:
        flash('Please login as an agent.', 'warning')
        return redirect(url_for('agent_login'))

    agent = Agent.query.get(agent_id)
    if not agent:
        session.clear()
        flash('Agent not found. Please login again.', 'danger')
        return redirect(url_for('agent_login'))

    pending_claims = Claim.query.filter_by(status='Pending').count()
    approved_claims = Claim.query.filter_by(reviewed_by=agent.id, status='Approved').count()
    rejected_claims = Claim.query.filter_by(reviewed_by=agent.id, status='Rejected').count()
    claims = Claim.query.order_by(Claim.submitted_at.desc()).all()
    return render_template('agent_dashboard.html', agent=agent, claims=claims,
                           pending_claims=pending_claims, approved_claims=approved_claims, rejected_claims=rejected_claims)

@app.route('/agent/claim/<reference_id>', methods=['GET', 'POST'])
@agent_login_required
def agent_review_claim(reference_id):
    cl = Claim.query.filter_by(reference_id=reference_id).first()
    if not cl:
        flash('Claim not found.', 'danger')
        return redirect(url_for('agent_dashboard'))
    form = ClaimReviewForm()
    if form.validate_on_submit():
        cl.status = form.action.data
        cl.review_notes = form.review_notes.data
        cl.reviewed_by = session['agent_id']
        cl.updated_at = datetime.utcnow()
        db.session.commit()
        log_action('agent', session['agent_id'], f'{form.action.data} claim {reference_id}', target_user_id=cl.user_id)
        flash(f'Claim {reference_id} has been {form.action.data.lower()}!', 'success')
        return redirect(url_for('agent_dashboard'))
    return render_template('agent_review_claim.html', claim=cl, form=form)

# Policy management for agents
@app.route('/agent/policies')
@agent_login_required
def agent_policies():
    policies = Policy.query.order_by(Policy.name).all()
    return render_template('agent_policies.html', policies=policies)

@app.route('/agent/policies/add', methods=['GET', 'POST'])
@agent_login_required
def agent_add_policy():
    form = AgentPolicyForm()
    if form.validate_on_submit():
        try:
            premium = float(form.premium.data)
            coverage = float(form.coverage_amount.data)
            p = Policy(name=form.name.data.strip(), description=form.description.data.strip(),
                       premium=premium, coverage_amount=coverage)
            db.session.add(p)
            db.session.commit()
            log_action('agent', session['agent_id'], f'Added policy {p.name}')
            flash('Policy added successfully.', 'success')
            return redirect(url_for('agent_policies'))
        except ValueError:
            flash('Premium and coverage must be numbers.', 'danger')
    return render_template('agent_add_policy.html', form=form)

@app.route('/agent/policies/<int:policy_id>/edit', methods=['GET', 'POST'])
@agent_login_required
def agent_edit_policy(policy_id):
    p = Policy.query.get_or_404(policy_id)
    form = AgentPolicyForm(obj=p)
    if form.validate_on_submit():
        try:
            p.name = form.name.data.strip()
            p.description = form.description.data.strip()
            p.premium = float(form.premium.data)
            p.coverage_amount = float(form.coverage_amount.data)
            db.session.commit()
            log_action('agent', session['agent_id'], f'Edited policy {p.id}')
            flash('Policy updated.', 'success')
            return redirect(url_for('agent_policies'))
        except ValueError:
            flash('Premium/coverage must be numeric.', 'danger')
    return render_template('agent_add_policy.html', form=form, editing=True, policy=p)

@app.route('/agent/policies/<int:policy_id>/delete', methods=['POST'])
@agent_login_required
def agent_delete_policy(policy_id):
    p = Policy.query.get_or_404(policy_id)
    db.session.delete(p)
    db.session.commit()
    log_action('agent', session['agent_id'], f'Deleted policy {policy_id}')
    flash('Policy deleted.', 'info')
    return redirect(url_for('agent_policies'))

# ---------------------
# Browse policies (user-facing)
# ---------------------
@app.route('/policies')
def browse_policies():
    policies = Policy.query.order_by(Policy.name).all()
    return render_template('policies.html', policies=policies)
@app.route('/compare')
def compare_policies():
    ids = request.args.getlist('policy_ids')
    if not ids or len(ids) < 2:
        flash('Select at least two policies to compare.', 'warning')
        return redirect(url_for('browse_policies'))
    policies = Policy.query.filter(Policy.id.in_(ids)).all()
    return render_template('compare_policies.html', policies=policies)

# ---------------------
# Admin routes
# ---------------------
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    form = AdminLoginForm()
    if form.validate_on_submit():
        a = Admin.query.filter_by(username=form.username.data).first()
        if a and a.password == form.password.data:
            session.clear()
            session['admin_id'] = a.id
            session['admin_username'] = a.username
            flash('Logged in as admin.', 'success')
            return redirect(url_for('admin_dashboard'))
        flash('Invalid admin credentials.', 'danger')
    return render_template('admin_login.html', form=form)

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('Admin logged out.', 'info')
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
@admin_login_required
def admin_dashboard():
    total_users = User.query.count()
    pending_kyc_count = User.query.filter_by(kyc_status='Pending').count()
    audit_count = AuditLog.query.count()
    return render_template('admin_dashboard.html', total_users=total_users, pending_kyc_count=pending_kyc_count, audit_count=audit_count)

@app.route('/admin/kyc_requests')
@admin_login_required
def admin_kyc_requests():
    reqs = User.query.filter_by(kyc_status='Pending').order_by(User.created_at.asc()).all()
    return render_template('admin_kyc_requests.html', requests=reqs)

@app.route('/admin/kyc/<int:user_id>/approve', methods=['POST'])
@admin_login_required
def admin_kyc_approve(user_id):
    u = User.query.get_or_404(user_id)
    u.kyc_status = 'Verified'
    db.session.commit()
    log_action('admin', session['admin_id'], f'Approved KYC for user {u.id}', target_user_id=u.id)
    flash('KYC approved.', 'success')
    return redirect(url_for('admin_kyc_requests'))

@app.route('/admin/kyc/<int:user_id>/reject', methods=['POST'])
@admin_login_required
def admin_kyc_reject(user_id):
    u = User.query.get_or_404(user_id)
    u.kyc_status = 'Rejected'
    db.session.commit()
    log_action('admin', session['admin_id'], f'Rejected KYC for user {u.id}', target_user_id=u.id)
    flash('KYC rejected.', 'info')
    return redirect(url_for('admin_kyc_requests'))

@app.route('/admin/users')
@admin_login_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/user/<int:user_id>/suspend', methods=['POST'])
@admin_login_required
def admin_user_suspend(user_id):
    u = User.query.get_or_404(user_id)
    u.active = False
    db.session.commit()
    log_action('admin', session['admin_id'], f'Suspended user {u.id}', target_user_id=u.id)
    flash('User suspended.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/user/<int:user_id>/activate', methods=['POST'])
@admin_login_required
def admin_user_activate(user_id):
    u = User.query.get_or_404(user_id)
    u.active = True
    db.session.commit()
    log_action('admin', session['admin_id'], f'Activated user {u.id}', target_user_id=u.id)
    flash('User activated.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/audit_log')
@admin_login_required
def admin_audit_log():
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(500).all()
    return render_template('admin_audit_log.html', logs=logs)
# ---------------------
# 🧾 DUMMY PAYMENT SYSTEM
# ---------------------
class UserPolicy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    policy_id = db.Column(db.Integer, db.ForeignKey('policy.id'), nullable=False)
    purchase_date = db.Column(db.DateTime, default=datetime.utcnow)

    policy = db.relationship('Policy', backref='user_policies', lazy=True) 

@app.route('/buy/<int:policy_id>')
@login_required
def buy_policy(policy_id):
    policy = Policy.query.get_or_404(policy_id)
    return render_template('buy_policy.html', policy=policy)


active_reminders = {}
def send_purchase_emails(user_id, policy_id, interval_seconds=60, duration_minutes=60):
    """Send emails every minute to the buyer for a set duration after purchase."""
    reminder_key = f"{user_id}_{policy_id}_{datetime.utcnow().timestamp()}"
    
    with app.app_context():
        end_time = datetime.utcnow() + timedelta(minutes=duration_minutes) if duration_minutes else None
        user = User.query.get(user_id)
        policy = Policy.query.get(policy_id)
        
        if not user or not policy:
            print(f"[Purchase Reminder] Invalid user_id={user_id} or policy_id={policy_id}")
            return
        
        if not app.config.get('MAIL_USERNAME'):
            print(f"[Purchase Reminder] ERROR: MAIL_USERNAME not configured. Cannot send emails.")
            return

        print(f"[Purchase Reminder] Starting for {user.email} - Policy: {policy.name}")
        print(f"[Purchase Reminder] Will send emails every {interval_seconds}s for {duration_minutes} minutes")
        
        email_count = 0
        while True:
            if end_time and datetime.utcnow() > end_time:
                print(f"[Purchase Reminder] Completed for {user.email}. Sent {email_count} emails total.")
                break
            
            try:
                msg = Message(
                    subject=f"Purchase Confirmation: {policy.name}",
                    recipients=[user.email],
                    body=f"""Hi {user.username},

Thank you for purchasing {policy.name}!

Policy Details:
- Premium: ₹{policy.premium}
- Coverage: ₹{policy.coverage_amount}
- Purchase Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}

This is automated notification #{email_count + 1}.

Regards,
Insurance Portal Team
"""
                )
                mail.send(msg)
                email_count += 1
                print(f"[Purchase Reminder #{email_count}] Email sent to {user.email} at {datetime.utcnow().strftime('%H:%M:%S')}")
            except Exception as e:
                print(f"[Purchase Reminder] ERROR sending email: {str(e)}")
                print(f"[Purchase Reminder] Check your MAIL_USERNAME and MAIL_PASSWORD environment variables")
            
            time.sleep(interval_seconds)
        
        # Clean up thread reference
        if reminder_key in active_reminders:
            del active_reminders[reminder_key]

@app.route('/pay/<int:policy_id>', methods=['POST'])
@login_required

def pay_policy(policy_id):
    policy = Policy.query.get_or_404(policy_id)
    purchased = UserPolicy(user_id=session['user_id'], policy_id=policy.id)
    db.session.add(purchased)
    db.session.commit()
    print("This is the user : ",session['user_id'])
    reminder_key = f"{session['user_id']}_{policy.id}_{datetime.utcnow().timestamp()}"
    
    print(f"[Payment] Creating thread with key: {reminder_key}")

    reminder_thread = threading.Thread(
    target=send_purchase_emails,
    args=(session['user_id'], policy.id),
    kwargs={'interval_seconds': 10, 'duration_minutes': 5},  # TEST: faster intervals
    daemon=True,
    name=f"EmailReminder-{reminder_key}"
)
    active_reminders[reminder_key] = reminder_thread
    reminder_thread.start()

    print(f"[Payment] Thread started: {reminder_thread.name}")
    print(f"[Payment] Thread alive: {reminder_thread.is_alive()}")
    print(f"[Payment] Active reminder threads: {len(active_reminders)}")
    print(f"{'='*60}\n")
    
    flash(f"Payment successful! You purchased {policy.name}.", "success")
    return redirect(url_for('payment_success', policy_id=policy.id))

@app.route('/payment/success/<int:policy_id>')
@login_required
def payment_success(policy_id):
    policy = Policy.query.get_or_404(policy_id)
    return render_template('payment_success.html', policy=policy)

@app.route('/payment/cancel/<int:policy_id>')
@login_required
def payment_cancel(policy_id):
    policy = Policy.query.get_or_404(policy_id)
    return render_template('payment_cancel.html', policy=policy)
@app.route('/my-policies')
@login_required
def my_policies():
    user = User.query.get(session['user_id'])
    return render_template('my_policies.html', purchases=user.purchases)

    


# ---------------------
# Serve uploads
# ---------------------
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ---------------------
# Initialize DB & seed defaults
# ---------------------
with app.app_context():
    db.create_all()
    # seed policies if none
    if not Policy.query.first():
        defaults = [
            Policy(name="2-Wheeler Insurance", description="Covers accidental and theft losses for two-wheelers.", premium=4000, coverage_amount=100000),
            Policy(name="4-Wheeler Insurance", description="Protects your car from accidents, theft, and damage.", premium=8000, coverage_amount=300000),
            Policy(name="Healthcare Insurance", description="Covers hospitalization, surgeries, and medical expenses.", premium=12000, coverage_amount=500000)
        ]
        db.session.add_all(defaults)
        db.session.commit()
    # ensure at least one admin exists
    if not Admin.query.first():
        db.session.add(Admin(username=os.getenv('ADMIN_USERNAME', 'admin'), password=os.getenv('ADMIN_PASSWORD', 'StrongAdminPassword')))
        db.session.commit()

# ---------------------
# Run
# ---------------------
if __name__ == '__main__':
    app.run(debug=True)

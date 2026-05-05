from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Doctor
import logging

# Create blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- LOGIN ----------------
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():

    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':

        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Email and password are required.', 'error')
            return render_template('auth/login.html')

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):

            login_user(user, remember=True)

            # ✅ handle next page (important)
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)

            # 🔥 role-based redirect
            if user.role == "doctor":
                return redirect(url_for('doctor.dashboard'))

            elif user.role == "admin":
                return redirect(url_for('admin.dashboard'))

            elif user.role == "staff":
                return redirect(url_for('staff.dashboard'))

            # fallback
            return redirect(url_for('main.index'))

        else:
            flash('Invalid email or password.', 'error')

    return render_template('auth/login.html')


# ---------------- REGISTER ----------------
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():

    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        role = request.form.get('role', 'staff')

        errors = []

        # validation
        if not name:
            errors.append('Name is required.')
        if not email:
            errors.append('Email is required.')
        elif '@' not in email:
            errors.append('Enter valid email.')
        if not password:
            errors.append('Password required.')
        elif len(password) < 8:
            errors.append('Password must be 8+ characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')

        if User.query.filter_by(email=email).first():
            errors.append('Email already exists.')

        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                # ✅ create user
                new_user = User(
                    name=name,
                    email=email,
                    role=role
                )
                new_user.set_password(password)

                db.session.add(new_user)
                db.session.flush()  # 👈 get ID without commit

                # 🔥 create doctor profile if needed
                if role == "doctor":
                    doctor = Doctor(
                        user_id=new_user.id,
                        availability="available"
                    )
                    db.session.add(doctor)

                db.session.commit()

                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('auth.login'))

            except Exception as e:
                db.session.rollback()
                logging.error(f"Registration error: {e}")
                flash('Registration failed. Try again.', 'error')

    return render_template('auth/register.html')


# ---------------- LOGOUT ----------------
@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('main.index'))
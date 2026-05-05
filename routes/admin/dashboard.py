from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, User, Doctor, Patient, Queue
from datetime import datetime
import logging

# Create blueprint
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.before_request
@login_required
def check_admin():
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))


# ================= DASHBOARD =================
@admin_bp.route('/dashboard')
def dashboard():
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    available_doctors = Doctor.query.filter_by(availability='available').count()
    waiting_patients = Patient.query.filter_by(status='waiting').count()
    in_progress_patients = Patient.query.filter_by(status='in_progress').count()

    completed_today = Patient.query.filter(
        Patient.status == 'completed',
        Patient.updated_at >= datetime.utcnow().date()
    ).count()

    recent_patients = Patient.query.order_by(Patient.created_at.desc()).limit(10).all()

    queue_stats = db.session.query(
        Queue.status,
        db.func.count(Queue.id).label('count')
    ).group_by(Queue.status).all()

    queue_dict = {status: count for status, count in queue_stats}

    return render_template(
        'admin/dashboard.html',
        total_patients=total_patients,
        total_doctors=total_doctors,
        available_doctors=available_doctors,
        waiting_patients=waiting_patients,
        in_progress_patients=in_progress_patients,
        completed_today=completed_today,
        recent_patients=recent_patients,
        queue_stats=queue_dict
    )


# ================= DOCTORS =================
@admin_bp.route('/doctors')
def manage_doctors():
    doctors = Doctor.query.all()
    return render_template('admin/doctors.html', doctors=doctors)


@admin_bp.route('/doctors/add', methods=['GET', 'POST'])
def add_doctor():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        specialization = request.form.get('specialization')
        availability = request.form.get('availability', 'available')

        # ✅ Check password
        if not password:
            flash('Password is required', 'error')
            return redirect(request.url)

        # ✅ Check duplicate email
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already exists', 'error')
            return redirect(request.url)

        try:
            user = User(name=name, email=email, role='doctor')
            user.set_password(password)

            db.session.add(user)
            db.session.flush()   # ✅ get user.id safely

            doctor = Doctor(
                name=name,
                specialization=specialization,
                availability=availability,
                user_id=user.id
            )

            db.session.add(doctor)
            db.session.commit()

            flash('Doctor added successfully!', 'success')
            return redirect(url_for('admin.manage_doctors'))

        except Exception as e:
            db.session.rollback()
            print("ERROR:", e)   # ✅ IMPORTANT
            flash('Error adding doctor', 'error')

    return render_template('admin/add_doctor.html')


@admin_bp.route('/doctors/edit/<int:doctor_id>', methods=['GET', 'POST'])
def edit_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)

    if request.method == 'POST':
        doctor.name = request.form.get('name', '').strip()
        doctor.specialization = request.form.get('specialization', '').strip()
        doctor.availability = request.form.get('availability', 'available')

        try:
            db.session.commit()
            flash('Doctor updated successfully!', 'success')
            return redirect(url_for('admin.manage_doctors'))
        except Exception as e:
            db.session.rollback()
            logging.error(e)
            flash('Error updating doctor', 'error')

    return render_template('admin/edit_doctor.html', doctor=doctor)


@admin_bp.route('/doctors/delete/<int:doctor_id>', methods=['POST'])
def delete_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)

    try:
        db.session.delete(doctor)
        db.session.commit()
        flash('Doctor deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        logging.error(e)
        flash('Error deleting doctor', 'error')

    return redirect(url_for('admin.manage_doctors'))


# ================= PATIENTS =================
@admin_bp.route('/patients')
def manage_patients():
    page = request.args.get('page', 1, type=int)
    patients = Patient.query.order_by(Patient.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )

    return render_template('admin/patients.html', patients=patients)


# ================= QUEUE =================
@admin_bp.route('/queue')
def manage_queue():
    queue_entries = db.session.query(Patient, Queue, Doctor).join(
        Queue, Patient.id == Queue.patient_id
    ).outerjoin(
        Doctor, Queue.doctor_id == Doctor.id
    ).all()

    return render_template('admin/queue.html', queue_entries=queue_entries)


# ================= API =================
@admin_bp.route('/api/assign-doctor', methods=['POST'])
def assign_doctor():
    data = request.get_json()

    queue_entry = Queue.query.get_or_404(data.get('queue_id'))
    queue_entry.doctor_id = data.get('doctor_id')
    queue_entry.status = 'assigned'
    queue_entry.updated_at = datetime.utcnow()

    db.session.commit()
    return jsonify({'success': True})


@admin_bp.route('/api/complete-patient', methods=['POST'])
def complete_patient():
    data = request.get_json()

    queue_entry = Queue.query.get_or_404(data.get('queue_id'))
    patient = Patient.query.get(queue_entry.patient_id)

    queue_entry.status = 'completed'
    patient.status = 'completed'

    db.session.commit()
    return jsonify({'success': True})


# ================= ADD NURSE =================
@admin_bp.route('/add_nurse', methods=['GET', 'POST'])
def add_nurse():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        if not password:
            flash('Password is required', 'error')
            return redirect(request.url)

        # ✅ Check duplicate email
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already exists', 'error')
            return redirect(request.url)

        user = User(name=name, email=email, role='staff')
        user.set_password(password)

        try:
            db.session.add(user)
            db.session.commit()
            flash('Nurse added successfully!', 'success')
            return redirect(url_for('admin.dashboard'))
        except Exception as e:
            db.session.rollback()
            print("ERROR:", e)
            flash('Error adding nurse', 'error')

    return render_template('admin/add_nurse.html')
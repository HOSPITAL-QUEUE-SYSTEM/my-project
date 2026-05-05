from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, User, Doctor, Patient, Queue
from services.priority_service import PriorityService
from datetime import datetime, timedelta
import logging

# Create blueprint
staff_bp = Blueprint('staff', __name__, url_prefix='/staff')

@staff_bp.before_request
@login_required
def check_staff():
    """Ensure only staff users can access staff routes"""
    if not current_user.is_staff():
        flash('Access denied. Staff privileges required.', 'error')
        return redirect(url_for('main.index'))

@staff_bp.route('/dashboard')
def dashboard():
    """Staff dashboard overview"""
    # Get statistics for staff view
    waiting_patients = Patient.query.filter_by(status='waiting').count()
    in_progress_patients = Patient.query.filter_by(status='in_progress').count()
    completed_today = Patient.query.filter(
        Patient.status == 'completed',
        Patient.updated_at >= datetime.utcnow().date()
    ).count()
    my_assigned = Queue.query.join(Patient).filter(
        Queue.status.in_(['assigned', 'in_progress']),
        Patient.status.in_(['waiting', 'in_progress'])
    ).count()

    # Get queue entries for staff view (patients waiting or assigned)
    queue_entries = db.session.query(Patient, Queue, Doctor).join(
        Queue, Patient.id == Queue.patient_id
    ).outerjoin(
        Doctor, Queue.doctor_id == Doctor.id
    ).filter(
        Patient.status.in_(['waiting', 'in_progress']),
        Queue.status.in_(['waiting', 'assigned', 'in_progress'])
    ).order_by(
        Patient.priority_score.desc(),
        Queue.created_at.asc()
    ).limit(20).all()

    # Get available doctors for assignment
    available_doctors = Doctor.query.filter_by(availability='available').all()

    return render_template(
    'staff/dashboard.html',
    queue_entries=queue_entries,   # ✅ THIS MUST BE PRESENT
    available_doctors=available_doctors,
    waiting_patients=waiting_patients,
    in_progress_patients=in_progress_patients,
    completed_today=completed_today,
    my_assigned=my_assigned
)

@staff_bp.route('/queue')
def queue_view():
    """View full queue"""
    page = request.args.get('page', 1, type=int)
    per_page = 20

    # Get queue entries with patient and doctor info
    queue_entries = db.session.query(Patient, Queue, Doctor).join(
        Queue, Patient.id == Queue.patient_id
    ).outerjoin(
        Doctor, Queue.doctor_id == Doctor.id
    ).filter(
        Patient.status.in_(['waiting', 'in_progress']),
        Queue.status.in_(['waiting', 'assigned', 'in_progress'])
    ).order_by(
        Patient.priority_score.desc(),
        Queue.created_at.asc()
    ).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return render_template('staff/queue.html', queue_entries=queue_entries)

@staff_bp.route('/patients')
def patients_view():
    """View patients"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    status_filter = request.args.get('status', 'all')
    search = request.args.get('search', '').strip()

    # Build query
    query = Patient.query

    if status_filter != 'all':
        query = query.filter(Patient.status == status_filter)

    if search:
        query = query.filter(
            db.or_(
                Patient.name.contains(search),
                Patient.token.contains(search),
                Patient.symptoms.contains(search)
            )
        )

    patients = query.order_by(Patient.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return render_template('staff/patients.html',
                         patients=patients,
                         status_filter=status_filter,
                         search=search)

@staff_bp.route('/api/assign-patient', methods=['POST'])
def assign_patient():
    """API endpoint to assign doctor to patient from staff view"""
    data = request.get_json()
    queue_id = data.get('queue_id')
    doctor_id = data.get('doctor_id')

    queue_entry = Queue.query.get_or_404(queue_id)
    doctor = Doctor.query.get(doctor_id) if doctor_id else None

    if doctor and doctor.availability != 'available':
        return jsonify({'success': False, 'message': 'Selected doctor is not available'}), 400

    queue_entry.doctor_id = doctor_id if doctor else None
    queue_entry.status = 'assigned' if doctor else 'waiting'
    queue_entry.updated_at = datetime.utcnow()

    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Doctor assigned successfully'})
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error assigning doctor: {e}")
        return jsonify({'success': False, 'message': 'Error assigning doctor'}), 500

@staff_bp.route('/api/call-patient', methods=['POST'])
def call_patient():
    """API endpoint to call patient for consultation"""
    data = request.get_json()
    queue_id = data.get('queue_id')

    queue_entry = Queue.query.get_or_404(queue_id)
    queue_entry.status = 'in_progress'
    queue_entry.updated_at = datetime.utcnow()

    patient = Patient.query.get(queue_entry.patient_id)
    patient.status = 'in_progress'
    patient.updated_at = datetime.utcnow()

    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Patient called for consultation'})
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error calling patient: {e}")
        return jsonify({'success': False, 'message': 'Error calling patient'}), 500

@staff_bp.route('/api/complete-patient', methods=['POST'])
def complete_patient():
    """API endpoint to mark patient as completed"""
    data = request.get_json()
    queue_id = data.get('queue_id')

    queue_entry = Queue.query.get_or_404(queue_id)
    queue_entry.status = 'completed'
    queue_entry.updated_at = datetime.utcnow()

    patient = Patient.query.get(queue_entry.patient_id)
    patient.status = 'completed'
    patient.updated_at = datetime.utcnow()

    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Patient treatment completed'})
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error completing patient: {e}")
        return jsonify({'success': False, 'message': 'Error completing patient'}), 500
    

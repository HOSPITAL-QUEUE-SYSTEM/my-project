from flask import Blueprint, render_template, jsonify, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, Patient, Queue, Doctor
from datetime import datetime

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')


# Restrict access to doctor only
@doctor_bp.before_request
@login_required
def check_doctor():
    if not current_user.is_doctor():
        return "Access Denied", 403


# Doctor dashboard
@doctor_bp.route('/dashboard')
def dashboard():

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()

    # ❗ important check
    if not doctor:
        return "Doctor profile not found", 404

    availability = doctor.availability

    queue_entries = db.session.query(Patient, Queue).join(
        Queue, Patient.id == Queue.patient_id
    ).filter(
        Queue.doctor_id == doctor.id,
        Queue.status.in_(['assigned', 'in_progress'])
    ).order_by(
        Patient.priority_score.desc()
    ).all()

    total_patients = len(queue_entries)

    if total_patients > 0:
        total_wait_time = sum(
            int((datetime.utcnow() - entry[1].created_at).total_seconds() / 60)
            for entry in queue_entries
        )
        avg_wait_time = total_wait_time / total_patients
    else:
        avg_wait_time = 0

    return render_template(
        'doctor/dashboard.html',
        queue_entries=queue_entries,
        availability=availability,
        total_patients=total_patients,
        avg_wait_time=avg_wait_time
    )


# Start treatment
@doctor_bp.route('/start/<int:queue_id>', methods=['POST'])
def start_treatment(queue_id):
    queue_entry = Queue.query.get_or_404(queue_id)
    patient = Patient.query.get(queue_entry.patient_id)

    queue_entry.status = 'in_progress'
    patient.status = 'in_progress'
    queue_entry.updated_at = datetime.utcnow()

    db.session.commit()

    return jsonify({'success': True})


# Complete treatment
@doctor_bp.route('/complete/<int:queue_id>', methods=['POST'])
def complete_treatment(queue_id):
    queue_entry = Queue.query.get_or_404(queue_id)
    patient = Patient.query.get(queue_entry.patient_id)

    queue_entry.status = 'completed'
    patient.status = 'completed'
    queue_entry.updated_at = datetime.utcnow()
    patient.updated_at = datetime.utcnow()

    db.session.commit()

    return jsonify({'success': True})
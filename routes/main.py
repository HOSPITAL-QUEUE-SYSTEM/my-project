from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user
from models import db, Doctor, Patient, Queue
from services.priority_service import PriorityService
from datetime import datetime
import logging
import uuid

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Landing page"""
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin.dashboard'))
        else:
            return redirect(url_for('staff.dashboard'))

    total_patients = Patient.query.count()
    total_doctors = Doctor.query.filter_by(availability='available').count()
    waiting_patients = Patient.query.filter_by(status='waiting').count()

    return render_template('index.html',
        total_patients=total_patients,
        total_doctors=total_doctors,
        waiting_patients=waiting_patients
    )

@main_bp.route('/about')
def about():
    return render_template('about.html')

@main_bp.route('/faq')
def faq():
    return render_template('faq.html')

@main_bp.route('/contact')
def contact():
    return render_template('contact.html')

@main_bp.route('/register-patient', methods=['GET', 'POST'])
def register_patient():
    """Patient registration"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        age = request.form.get('age', type=int)
        symptoms = request.form.get('symptoms', '').strip()

        errors = []
        if not name:
            errors.append('Name is required.')
        if not age or age < 0 or age > 150:
            errors.append('Enter valid age.')
        if not symptoms:
            errors.append('Symptoms required.')

        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            token = f"HQ{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"

            priority = PriorityService.calculate_priority(Patient(symptoms=symptoms, age=age, created_at=datetime.utcnow()), doctor_available=True)

            new_patient = Patient(
                token=token,
                name=name,
                age=age,
                symptoms=symptoms,
                priority_score=priority['priority_score']
            )

            try:
                db.session.add(new_patient)
                db.session.flush()

                queue_entry = Queue(
                    patient_id=new_patient.id,
                    status='waiting',
                    estimated_wait_time=priority['estimated_wait_time']
                )

                db.session.add(queue_entry)
                db.session.commit()

                # ✅ FIX: pass full patient object
                return render_template('patient_registration_success.html',
                    patient=new_patient,
                    priority_score=priority['priority_score'],
                    priority_level=priority['priority_level'],
                    estimated_wait_time=priority['estimated_wait_time']
                )

            except Exception as e:
                db.session.rollback()
                logging.error(f"Error: {e}")
                flash('Registration failed.', 'error')

    return render_template('register_patient.html')


@main_bp.route('/api/queue-status')
def api_queue_status():
    """Queue API"""
    waiting_queue = db.session.query(Patient, Queue).join(Queue).filter(
        Queue.status == 'waiting',
        Patient.status == 'waiting'
    ).order_by(
        Patient.priority_score.desc(),
        Queue.created_at.asc()
    ).all()

    queue_data = []
    for patient, queue_entry in waiting_queue:
        waiting_time = int((datetime.utcnow() - queue_entry.created_at).total_seconds() / 60)

        queue_data.append({
            'token': patient.token,
            'name': patient.name,
            'age': patient.age,
            'priority_score': patient.priority_score,
            'estimated_wait_time': queue_entry.estimated_wait_time,
            'waiting_time': waiting_time
        })

    return jsonify({'queue': queue_data})


@main_bp.route('/api/patient/<token>')
def api_patient_info(token):
    """Patient API"""
    patient = Patient.query.filter_by(token=token).first_or_404()
    queue_entry = Queue.query.filter_by(patient_id=patient.id, status='waiting').first()

    if not queue_entry:
        return jsonify({'error': 'Not in queue'}), 404

    waiting_time = int((datetime.utcnow() - queue_entry.created_at).total_seconds() / 60)

    return jsonify({
        'token': patient.token,
        'name': patient.name,
        'age': patient.age,
        'priority_score': patient.priority_score,
        'estimated_wait_time': queue_entry.estimated_wait_time,
        'waiting_time': waiting_time
    })
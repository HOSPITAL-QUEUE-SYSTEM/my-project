from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

# ================= USER =================
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    # Roles: admin, staff, doctor
    role = db.Column(db.Enum('admin', 'staff', 'doctor'), nullable=False, default='staff')

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 🔗 Relationship with Doctor (1-to-1)
    doctor_profile = db.relationship('Doctor', backref='user', uselist=False)

    # 🔐 Password methods
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # ✅ Role helpers
    def is_admin(self):
        return self.role == 'admin'

    def is_staff(self):
        return self.role == 'staff'

    def is_doctor(self):
        return self.role == 'doctor'

    def __repr__(self):
        return f'<User {self.email}>'


# ================= DOCTOR =================
class Doctor(db.Model):
    __tablename__ = 'doctors'

    id = db.Column(db.Integer, primary_key=True)

    # ✅ Made optional to avoid registration crash
    name = db.Column(db.String(100), nullable=True)
    specialization = db.Column(db.String(100), nullable=True)

    availability = db.Column(
        db.Enum('available', 'busy', 'offline'),
        default='available'
    )

    # 🔗 Link doctor with user
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 🔗 Relationship
    queue_entries = db.relationship('Queue', backref='doctor', lazy=True)

    def __repr__(self):
        return f'<Doctor {self.name}>'


# ================= PATIENT =================
class Patient(db.Model):
    __tablename__ = 'patients'

    id = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    symptoms = db.Column(db.Text, nullable=False)

    priority_score = db.Column(db.Float, default=0.0)

    status = db.Column(
        db.Enum('waiting', 'in_progress', 'completed', 'cancelled'),
        default='waiting'
    )

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 🔗 Relationship
    queue_entries = db.relationship('Queue', backref='patient', lazy=True)

    def __repr__(self):
        return f'<Patient {self.token}>'


# ================= QUEUE =================
class Queue(db.Model):
    __tablename__ = 'queue'

    id = db.Column(db.Integer, primary_key=True)

    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=True)

    status = db.Column(
        db.Enum('waiting', 'assigned', 'in_progress', 'completed', 'cancelled'),
        default='waiting'
    )

    position = db.Column(db.Integer, default=0)
    estimated_wait_time = db.Column(db.Integer, default=0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<Queue {self.id} - Patient {self.patient_id}>'
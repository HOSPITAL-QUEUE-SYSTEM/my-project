from flask import Flask, jsonify
from flask_login import LoginManager
from datetime import datetime
import logging
from routes.auth import auth_bp
from routes.main import main_bp
from routes.admin.dashboard import admin_bp
from routes.staff.dashboard import staff_bp
from routes.doctor import doctor_bp
from models import db, User, Doctor, Patient, Queue
from config import Config

@main_bp.route('/api/stats')
def get_stats():

    total_patients = Patient.query.count()
    completed = Patient.query.filter_by(status='completed').count()

    # ✅ satisfaction (example logic)
    satisfaction = int((completed / total_patients) * 100) if total_patients > 0 else 0

    # ✅ wait time calculation
    queue_entries = Queue.query.filter(
        Queue.status.in_(['waiting', 'assigned'])
    ).all()

    if queue_entries:
        total_wait = sum(
            int((datetime.utcnow() - q.created_at).total_seconds() / 60)
            for q in queue_entries
        )
        avg_wait = int(total_wait / len(queue_entries))
    else:
        avg_wait = 0

    # ✅ doctors count
    total_doctors = Doctor.query.count()

    return jsonify({
        "wait_reduction": max(0, 100 - avg_wait),  # example logic
        "satisfaction": satisfaction,
        "features": 15,
        "cost_saving": 30
    })

def create_app(config_class=Config):

    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize DB
    db.init_app(app)

    # Login manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    @login_manager.user_loader
    def load_user(user_id):
        from models import User
        return User.query.get(int(user_id))

    # Inject current time
    @app.context_processor
    def inject_now():
        return {'now': datetime.utcnow()}

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(doctor_bp)

    # Create DB & default users
    with app.app_context():
        db.create_all()

        from models import User

        if not User.query.filter_by(email='admin@hospital.com').first():
            admin = User(name='Admin User', email='admin@hospital.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)

        if not User.query.filter_by(email='staff@hospital.com').first():
            staff = User(name='Staff User', email='staff@hospital.com', role='staff')
            staff.set_password('staff123')
            db.session.add(staff)

        db.session.commit()

    logging.basicConfig(level=logging.INFO)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
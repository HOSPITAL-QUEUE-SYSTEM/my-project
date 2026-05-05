from datetime import datetime
from config import Config
from models import Patient   # ✅ added import

class PriorityService:

    SYMPTOM_KEYWORDS = {
        'emergency': [
            'chest pain','heart attack','stroke','difficulty breathing',
            'unconscious','severe bleeding','accident','seizure'
        ],
        'severe': [
            'high fever','severe pain','fracture','burn','infection'
        ],
        'moderate': [
            'fever','headache','cough','pain','fatigue'
        ],
        'normal': [
            'checkup','routine','consultation'
        ]
    }

    # -------------------------------
    # 🔥 MAIN PRIORITY CALCULATION
    # -------------------------------
    @classmethod
    def calculate_priority(cls, patient, doctor_available=True):

        symptoms = patient.symptoms.lower()
        age = patient.age
        created_at = patient.created_at

        # ⏳ Waiting time in minutes
        waiting_time = (datetime.utcnow() - created_at).total_seconds() / 60

        base_score = cls._analyze_symptoms(symptoms)

        # 👶 Age factor
        age_factor = 0.1 if age <= 2 or age >= 65 else 0.05 if age <= 12 else 0

        # ⏳ Waiting boost
        waiting_factor = min(waiting_time * 0.002, 0.3)

        # 👨‍⚕️ Doctor availability
        doctor_factor = 0 if doctor_available else -0.2

        # 🚨 Emergency override
        emergency_bonus = 0.5 if any(
            word in symptoms for word in cls.SYMPTOM_KEYWORDS['emergency']
        ) else 0

        final_score = base_score + age_factor + waiting_factor + doctor_factor + emergency_bonus

        # Normalize
        final_score = max(0, min(final_score, 1))

        return round(final_score, 3)


    # -------------------------------
    # 🔍 SYMPTOM ANALYSIS
    # -------------------------------
    @classmethod
    def _analyze_symptoms(cls, symptoms):

        for level, keywords in cls.SYMPTOM_KEYWORDS.items():
            for word in keywords:
                if word in symptoms:
                    return Config.PRIORITY_WEIGHTS[level]

        return Config.PRIORITY_WEIGHTS['normal']


    # -------------------------------
    # 🧠 PRIORITY LEVEL
    # -------------------------------
    @staticmethod
    def get_priority_level(score):

        if score >= 0.85:
            return "emergency"
        elif score >= 0.65:
            return "severe"
        elif score >= 0.4:
            return "moderate"
        return "normal"


    # -------------------------------
    # ⏱ ESTIMATED WAIT TIME
    # -------------------------------
    @staticmethod
    def estimate_wait_time(position, avg_time=10):
        return position * avg_time


    # -------------------------------
    # 🔥 PRIORITY SCORE HELPER
    # -------------------------------
    @classmethod
    def calculate_priority_score(cls, symptoms, age):
        patient = Patient(symptoms=symptoms, age=age, created_at=datetime.utcnow())
        return cls.calculate_priority(patient, doctor_available=True)


    # -------------------------------
    # 🔥 SORT FUNCTION (FIXED)
    # -------------------------------
    @classmethod
    def sort_key(cls, p):
        score = cls.calculate_priority(p)
        waiting_time = (datetime.utcnow() - p.created_at).total_seconds()
        return (-score, -waiting_time)
from models import Doctor

class QueueService:

    @staticmethod
    def assign_doctor(patient, doctors):

        # Sort doctors by least load
        doctors_sorted = sorted(doctors, key=lambda d: len(d.patients))

        return doctors_sorted[0]
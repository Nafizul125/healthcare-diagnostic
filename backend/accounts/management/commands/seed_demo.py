import os
from datetime import date, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Branch, Role, User
from appointments.models import Doctor, Session
from lab.models import TestType
from patients.models import Patient

STAFF = [
    ("admin", "Ayesha", "Rahman", Role.ADMIN),
    ("reception", "Karim", "Hossain", Role.RECEPTIONIST),
    ("doctor", "Nusrat", "Jahan", Role.DOCTOR),
    ("labtech", "Sajid", "Ahmed", Role.LAB_TECHNICIAN),
    ("pathologist", "Farzana", "Islam", Role.PATHOLOGIST),
    ("patient", "Tanvir", "Hasan", Role.PATIENT),
]


class Command(BaseCommand):
    help = "Create fictional demo data. Safe to run more than once."

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.environ.get("DEMO_PASSWORD", "Demo@12345")
        main, _ = Branch.objects.get_or_create(
            name="Dhanmondi Branch", defaults={"address": "Dhanmondi, Dhaka", "phone": "01700000001"}
        )
        Branch.objects.get_or_create(
            name="Uttara Branch", defaults={"address": "Uttara, Dhaka", "phone": "01700000002"}
        )
        for username, first, last, role in STAFF:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first, "last_name": last, "role": role, "branch": main,
                    "is_staff": role == Role.ADMIN, "is_superuser": role == Role.ADMIN,
                },
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
        Patient.objects.get_or_create(
            user=User.objects.get(username="patient"),
            defaults={
                "full_name": "Tanvir Hasan", "phone": "01900000001",
                "date_of_birth": date(1995, 3, 12), "gender": "M", "registered_branch": main,
            },
        )
        doctor, _ = Doctor.objects.get_or_create(
            user=User.objects.get(username="doctor"),
            defaults={"specialization": "Internal Medicine", "consultation_fee": 800},
        )
        for offset in range(45):
            Session.objects.get_or_create(
                doctor=doctor, date=timezone.localdate() + timedelta(days=offset), start_time=time(9),
                defaults={"branch": main, "end_time": time(23), "slot_minutes": 15},
            )
        for name, sample, price in [
            ("Complete Blood Count", "Blood", 400),
            ("Fasting Blood Sugar", "Blood", 200),
            ("Lipid Profile", "Blood", 900),
            ("Urine Routine", "Urine", 250),
        ]:
            TestType.objects.get_or_create(name=name, defaults={"sample_type": sample, "price": price})
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))

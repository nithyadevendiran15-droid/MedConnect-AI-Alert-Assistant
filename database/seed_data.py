
from datetime import date, datetime, timedelta

from database.connection import Base, engine, SessionLocal
from database.models import Account, HCP, Brand, Alert, Interaction


def seed_database():
    # Recreate tables for a clean demo database
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # 1. Create three fictional hospital accounts
        accounts = [
            Account(name="Apollo City Hospital", city="Chennai", territory="Chennai Central"),
            Account(name="Green Valley Medical Centre", city="Coimbatore", territory="Coimbatore"),
            Account(name="Sunrise Specialty Hospital", city="Madurai", territory="Madurai"),
        ]

        db.add_all(accounts)
        db.flush()

        # 2. Create five fictional doctors
        doctors = [
            HCP(name="Dr. Arjun Kumar", specialty="Cardiology", phone="9000000001", account_id=accounts[0].id),
            HCP(name="Dr. Meera Shah", specialty="Diabetology", phone="9000000002", account_id=accounts[0].id),
            HCP(name="Dr. Ravi Menon", specialty="Cardiology", phone="9000000003", account_id=accounts[1].id),
            HCP(name="Dr. Priya Nair", specialty="Endocrinology", phone="9000000004", account_id=accounts[2].id),
            HCP(name="Dr. Karthik Rao", specialty="Diabetology", phone="9000000005", account_id=accounts[2].id),
        ]

        db.add_all(doctors)
        db.flush()

        # 3. Create three fictional pharmaceutical brands
        brands = [
            Brand(name="CardioCare", therapeutic_area="Cardiology"),
            Brand(name="GlucoBalance", therapeutic_area="Diabetes"),
            Brand(name="VascuWell", therapeutic_area="Cardiovascular Health"),
        ]

        db.add_all(brands)
        db.flush()

        # 4. Create ten CRM alerts
        alert_records = [
            ("ALT-1001", "Prescription Decline", "Prescription volume declined", "Recent prescription trend shows a decline.", 0, 0),
            ("ALT-1002", "Barriers", "Access barrier reported", "A hospital access concern was recorded.", 1, 1),
            ("ALT-1003", "Predicted MCE", "Engagement risk predicted", "Recent engagement signals indicate possible disengagement.", 2, 2),
            ("ALT-1004", "Prescription Decline", "Brand prescription decline", "Prescription activity has reduced.", 2, 0),
            ("ALT-1005", "Barriers", "Product availability concern", "A product availability concern was reported.", 3, 1),
            ("ALT-1006", "Predicted MCE", "Follow-up may be needed", "Engagement activity has reduced.", 4, 2),
            ("ALT-1007", "Prescription Decline", "Prescription trend warning", "A downward trend was identified.", 0, 2),
            ("ALT-1008", "Barriers", "Clinical information request", "A request for additional product information was noted.", 1, 0),
            ("ALT-1009", "Predicted MCE", "Engagement warning", "Recent interaction history suggests a follow-up may be useful.", 3, 1),
            ("ALT-1010", "Prescription Decline", "Prescription activity warning", "A prescription decline signal was recorded.", 4, 0),
        ]

        alerts = []

        for alert_id, alert_type, title, description, doctor_index, brand_index in alert_records:
            doctor = doctors[doctor_index]

            alerts.append(
                Alert(
                    alert_id=alert_id,
                    alert_type=alert_type,
                    title=title,
                    description=description,
                    created_at=datetime.now(),
                    status="Open",
                    is_done=False,
                    doctor_id=doctor.id,
                    account_id=doctor.account_id,
                    brand_id=brands[brand_index].id,
                )
            )

        db.add_all(alerts)

        # 5. Create supporting interaction evidence
        today = date.today()

        interactions = [
            Interaction(doctor_id=doctors[0].id, brand_id=brands[0].id, interaction_date=today - timedelta(days=10), interaction_type="Doctor Visit", notes="Doctor reported reduced patient follow-up attendance.", outcome="Follow-up discussion requested."),
            Interaction(doctor_id=doctors[0].id, brand_id=brands[0].id, interaction_date=today - timedelta(days=25), interaction_type="Phone Call", notes="Doctor discussed prescription trend concerns.", outcome="Review requested."),
            Interaction(doctor_id=doctors[1].id, brand_id=brands[1].id, interaction_date=today - timedelta(days=15), interaction_type="Doctor Visit", notes="Hospital access approval is pending.", outcome="Awaiting hospital response."),
            Interaction(doctor_id=doctors[2].id, brand_id=brands[2].id, interaction_date=today - timedelta(days=120), interaction_type="Doctor Visit", notes="Doctor requested additional product information.", outcome="Information shared."),
            Interaction(doctor_id=doctors[3].id, brand_id=brands[1].id, interaction_date=today - timedelta(days=20), interaction_type="Doctor Visit", notes="Doctor reported stock availability concerns.", outcome="Availability check requested."),
            Interaction(doctor_id=doctors[4].id, brand_id=brands[2].id, interaction_date=today - timedelta(days=150), interaction_type="Phone Call", notes="No recent engagement discussion was completed.", outcome="No confirmed follow-up."),
            Interaction(doctor_id=doctors[0].id, brand_id=brands[2].id, interaction_date=today - timedelta(days=8), interaction_type="Doctor Visit", notes="Doctor requested a follow-up discussion.", outcome="Follow-up planned."),
            Interaction(doctor_id=doctors[1].id, brand_id=brands[0].id, interaction_date=today - timedelta(days=12), interaction_type="Phone Call", notes="Doctor asked for additional clinical product information.", outcome="Information request recorded."),
            Interaction(doctor_id=doctors[3].id, brand_id=brands[1].id, interaction_date=today - timedelta(days=110), interaction_type="Doctor Visit", notes="Previous discussion covered product availability.", outcome="No recent confirmation."),
            Interaction(doctor_id=doctors[4].id, brand_id=brands[0].id, interaction_date=today - timedelta(days=5), interaction_type="Doctor Visit", notes="Recent discussion recorded; no prescription figures supplied.", outcome="Further data needed."),
        ]

        db.add_all(interactions)
        db.commit()

        print("MedConnect database seeded successfully!")
        print(f"Doctors: {db.query(HCP).count()}")
        print(f"Accounts: {db.query(Account).count()}")
        print(f"Brands: {db.query(Brand).count()}")
        print(f"Alerts: {db.query(Alert).count()}")
        print(f"Interactions: {db.query(Interaction).count()}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()

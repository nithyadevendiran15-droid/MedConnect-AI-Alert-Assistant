
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.connection import Base
from database.models import Account, HCP, Brand, Alert


def test_mark_alert_as_done_persists_in_database(tmp_path):
    # Create a separate temporary database for this test.
    database_file = tmp_path / "test_crm.db"
    database_url = f"sqlite:///{database_file}"

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    TestSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    # Create the required database tables.
    Base.metadata.create_all(bind=engine)

    db = TestSession()

    try:
        # Create the related records needed by an alert.
        account = Account(
            name="Test Hospital",
            city="Chennai",
            territory="South",
        )
        db.add(account)
        db.flush()

        doctor = HCP(
            name="Dr. Test Kumar",
            specialty="Cardiology",
            phone="9000000000",
            account_id=account.id,
        )
        db.add(doctor)

        brand = Brand(
            name="TestBrand",
            therapeutic_area="Cardiology",
        )
        db.add(brand)
        db.flush()

        # Create an open CRM alert.
        alert = Alert(
            alert_id="TEST-1001",
            alert_type="Prescription Decline",
            title="Test prescription decline",
            description="Test alert for database verification.",
            status="Open",
            is_done=False,
            doctor_id=doctor.id,
            account_id=account.id,
            brand_id=brand.id,
        )

        db.add(alert)
        db.commit()

        alert_id = alert.id

        # Perform the same database updates as the app's
        # Mark as Done action.
        alert.is_done = True
        alert.status = "Completed"
        db.commit()

    finally:
        db.close()

    # Open a new database session to verify persistence.
    verification_db = TestSession()

    try:
        saved_alert = (
            verification_db.query(Alert)
            .filter(Alert.id == alert_id)
            .first()
        )

        assert saved_alert is not None
        assert saved_alert.is_done is True
        assert saved_alert.status == "Completed"

    finally:
        verification_db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()

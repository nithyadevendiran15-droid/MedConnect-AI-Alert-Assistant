
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.connection import Base


# 1. Doctors / Healthcare Professionals
class HCP(Base):
    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    specialty: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=True)

    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id"), nullable=False
    )

    account = relationship("Account", back_populates="doctors")
    alerts = relationship("Alert", back_populates="doctor")
    interactions = relationship("Interaction", back_populates="doctor")


# 2. Hospitals / Accounts
class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    territory: Mapped[str] = mapped_column(String(100), nullable=True)

    doctors = relationship("HCP", back_populates="account")
    alerts = relationship("Alert", back_populates="account")


# 3. Pharmaceutical Brands
class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    therapeutic_area: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    alerts = relationship("Alert", back_populates="brand")
    interactions = relationship("Interaction", back_populates="brand")


# 4. CRM Alerts
class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alert_id: Mapped[str] = mapped_column(
        String(30), unique=True, nullable=False
    )
    alert_type: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now
    )

    status: Mapped[str] = mapped_column(
        String(30), default="Open"
    )
    is_done: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    doctor_id: Mapped[int] = mapped_column(
        ForeignKey("doctors.id"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id"), nullable=False
    )
    brand_id: Mapped[int] = mapped_column(
        ForeignKey("brands.id"), nullable=False
    )

    doctor = relationship("HCP", back_populates="alerts")
    account = relationship("Account", back_populates="alerts")
    brand = relationship("Brand", back_populates="alerts")


# 5. Doctor Interactions / Supporting Evidence
class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    interaction_date: Mapped[date] = mapped_column(
        Date, default=date.today
    )
    interaction_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=True)

    doctor_id: Mapped[int] = mapped_column(
        ForeignKey("doctors.id"), nullable=False
    )
    brand_id: Mapped[int] = mapped_column(
        ForeignKey("brands.id"), nullable=False
    )

    doctor = relationship("HCP", back_populates="interactions")
    brand = relationship("Brand", back_populates="interactions")

from datetime import datetime
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from database import Base


class Facility(Base):
    """Sports complex or venue in the SportFlow network."""

    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True)
    location_area = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    is_partner_network = Column(Boolean, default=True, nullable=False)
    amenity_score = Column(Float, default=4.0, nullable=False)

    courts = relationship("Court", back_populates="facility", cascade="all, delete-orphan")
    disruptions = relationship("Disruption", back_populates="facility", cascade="all, delete-orphan")


class Court(Base):
    """Individual court or turf belonging to a facility."""

    __tablename__ = "courts"

    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    sport_type = Column(String(50), nullable=False)  # Badminton, Futsal, Basketball, Tennis
    capacity = Column(Integer, nullable=False)
    hourly_rate_lkr = Column(Float, nullable=False)
    status = Column(String(30), default="AVAILABLE", nullable=False)  # AVAILABLE, DISRUPTED

    facility = relationship("Facility", back_populates="courts")
    bookings = relationship("Booking", back_populates="court", cascade="all, delete-orphan")
    disruptions = relationship("Disruption", back_populates="court")
    recovery_offers = relationship("RecoveryOffer", back_populates="target_court")


class Customer(Base):
    """Customer booking sports courts across the network."""

    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(150), nullable=False, unique=True)
    phone = Column(String(30), nullable=False)
    preferred_time_window = Column(String(50), nullable=False)
    preferred_area = Column(String(100), nullable=False)

    bookings = relationship("Booking", back_populates="customer", cascade="all, delete-orphan")


class Booking(Base):
    """Court reservation, including recovered replacement bookings."""

    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    court_id = Column(Integer, ForeignKey("courts.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    sport_type = Column(String(50), nullable=False)
    start_time = Column(DateTime, nullable=False, index=True)
    end_time = Column(DateTime, nullable=False)
    player_count = Column(Integer, nullable=False)
    status = Column(String(30), default="CONFIRMED", nullable=False)  # CONFIRMED, DISRUPTED, RECOVERED, CANCELLED
    original_booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True)

    court = relationship("Court", back_populates="bookings")
    customer = relationship("Customer", back_populates="bookings")
    original_booking = relationship("Booking", remote_side=[id], uselist=False)
    recovery_offers = relationship(
        "RecoveryOffer",
        back_populates="original_booking",
        foreign_keys="RecoveryOffer.original_booking_id",
    )


class Disruption(Base):
    """Reported operational disruption on a court or entire facility."""

    __tablename__ = "disruptions"

    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id"), nullable=False, index=True)
    court_id = Column(Integer, ForeignKey("courts.id"), nullable=True, index=True)
    disruption_type = Column(String(60), nullable=False)  # Lighting Failure, Roof Leak, Rainout, Equipment Failure
    description = Column(Text, nullable=False)
    reported_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(30), default="OPEN", nullable=False)  # OPEN, IN_RECOVERY, RESOLVED

    facility = relationship("Facility", back_populates="disruptions")
    court = relationship("Court", back_populates="disruptions")
    recovery_offers = relationship(
        "RecoveryOffer",
        back_populates="disruption",
        cascade="all, delete-orphan",
    )


class RecoveryOffer(Base):
    """AI-ranked recovery proposal managed by the BPM workflow engine."""

    __tablename__ = "recovery_offers"

    id = Column(Integer, primary_key=True, index=True)
    disruption_id = Column(Integer, ForeignKey("disruptions.id"), nullable=False, index=True)
    original_booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, index=True)
    target_court_id = Column(Integer, ForeignKey("courts.id"), nullable=False, index=True)
    proposed_start_time = Column(DateTime, nullable=False)
    proposed_end_time = Column(DateTime, nullable=False)
    ai_score = Column(Float, nullable=False)
    score_breakdown = Column(JSON, nullable=False)
    recovery_mode = Column(String(30), nullable=False)  # INTERNAL_COURT, PARTNER_FACILITY
    bpm_state = Column(String(30), default="PENDING_APPROVAL", nullable=False)  # PENDING_APPROVAL, OFFER_SENT, ACCEPTED, DECLINED, EXPIRED
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    disruption = relationship("Disruption", back_populates="recovery_offers")
    original_booking = relationship(
        "Booking",
        back_populates="recovery_offers",
        foreign_keys=[original_booking_id],
    )
    target_court = relationship("Court", back_populates="recovery_offers")

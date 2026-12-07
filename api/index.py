import os
import sys

sys.path.append(os.path.dirname(__file__))

from contextlib import asynccontextmanager
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import bpm_engine
from database import Base, SessionLocal, engine, get_db
from models import Booking, Court, Customer, Disruption, Facility, RecoveryOffer
from recommender import calibrate_weights
from schemas import (
    AIWeightsStatusOut,
    BookingCreate,
    BookingGroupedOffersOut,
    BookingOut,
    CourtOut,
    CustomerOut,
    DisruptionCreate,
    DisruptionOffersGroupedOut,
    DisruptionOut,
    FacilityOut,
    KPIMetricsOut,
    OfferRespondRequest,
    OfferRespondResponse,
    OverviewOut,
    RecoveryOfferOut,
)
from seed import reset_database, seed_database

_db_initialized = False


def init_db_and_seed() -> None:
    """Create tables if missing and run idempotent seeding once per process."""
    global _db_initialized
    if _db_initialized:
        return
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        _db_initialized = True
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db_and_seed()
    yield


app = FastAPI(
    title="SportFlow AI API",
    description="AI-Powered Sports Facility Disruption & BPMN 2.0 Recovery Orchestration Engine",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _serialize_offer(offer: RecoveryOffer) -> RecoveryOfferOut:
    orig_booking = offer.original_booking
    orig_court = orig_booking.court if orig_booking else None
    orig_facility = orig_court.facility if orig_court else None
    customer = orig_booking.customer if orig_booking else None
    target_court = offer.target_court
    target_facility = target_court.facility if target_court else None

    return RecoveryOfferOut(
        id=offer.id,
        disruption_id=offer.disruption_id,
        original_booking_id=offer.original_booking_id,
        target_court_id=offer.target_court_id,
        proposed_start_time=offer.proposed_start_time,
        proposed_end_time=offer.proposed_end_time,
        ai_score=offer.ai_score,
        score_breakdown=offer.score_breakdown,
        recovery_mode=offer.recovery_mode,
        bpm_state=offer.bpm_state,
        created_at=offer.created_at,
        resolved_at=offer.resolved_at,
        target_court_name=target_court.name if target_court else None,
        target_facility_id=target_facility.id if target_facility else None,
        target_facility_name=target_facility.name if target_facility else None,
        target_facility_area=target_facility.location_area if target_facility else None,
        target_hourly_rate_lkr=target_court.hourly_rate_lkr if target_court else None,
        customer_name=customer.name if customer else None,
        customer_phone=customer.phone if customer else None,
        original_start_time=orig_booking.start_time if orig_booking else None,
        original_end_time=orig_booking.end_time if orig_booking else None,
        original_court_name=orig_court.name if orig_court else None,
        original_facility_name=orig_facility.name if orig_facility else None,
        sport_type=orig_booking.sport_type if orig_booking else None,
    )


def _serialize_booking(booking: Booking) -> BookingOut:
    court = booking.court
    facility = court.facility if court else None
    customer = booking.customer
    return BookingOut(
        id=booking.id,
        court_id=booking.court_id,
        customer_id=booking.customer_id,
        sport_type=booking.sport_type,
        start_time=booking.start_time,
        end_time=booking.end_time,
        player_count=booking.player_count,
        status=booking.status,
        original_booking_id=booking.original_booking_id,
        court_name=court.name if court else None,
        facility_id=facility.id if facility else None,
        facility_name=facility.name if facility else None,
        facility_area=facility.location_area if facility else None,
        hourly_rate_lkr=court.hourly_rate_lkr if court else None,
        customer_name=customer.name if customer else None,
        customer_phone=customer.phone if customer else None,
    )


def _serialize_disruption(disruption: Disruption) -> DisruptionOut:
    sorted_offers = sorted(
        disruption.recovery_offers,
        key=lambda o: (o.original_booking_id, -o.ai_score),
    )
    offers = [_serialize_offer(o) for o in sorted_offers]
    affected_ids = {o.original_booking_id for o in disruption.recovery_offers}
    return DisruptionOut(
        id=disruption.id,
        facility_id=disruption.facility_id,
        court_id=disruption.court_id,
        disruption_type=disruption.disruption_type,
        description=disruption.description,
        reported_at=disruption.reported_at,
        status=disruption.status,
        facility_name=disruption.facility.name if disruption.facility else None,
        court_name=disruption.court.name if disruption.court else "All Courts (Full Venue)",
        affected_bookings_count=len(affected_ids),
        recovery_offers=offers,
    )


def _compute_kpis(db: Session) -> KPIMetricsOut:
    all_bookings = db.query(Booking).all()
    all_offers = db.query(RecoveryOffer).all()
    available_courts = db.query(Court).filter(Court.status == "AVAILABLE").all()

    disrupted_open = sum(1 for b in all_bookings if b.status == "DISRUPTED")
    recovered_count = sum(1 for b in all_bookings if b.status == "RECOVERED")
    total_impacted = disrupted_open + recovered_count

    booking_recovery_rate = (
        round((recovered_count / total_impacted) * 100.0, 1)
        if total_impacted > 0
        else 0.0
    )
    unrecovered_disruption_rate = (
        round((disrupted_open / total_impacted) * 100.0, 1)
        if total_impacted > 0
        else 0.0
    )

    accepted_offers = [o for o in all_offers if o.bpm_state == "ACCEPTED"]
    declined_offers = [o for o in all_offers if o.bpm_state == "DECLINED"]

    responded_count = len(accepted_offers) + len(declined_offers)
    customer_acceptance_rate = (
        round((len(accepted_offers) / responded_count) * 100.0, 1)
        if responded_count > 0
        else 0.0
    )

    resolution_minutes = [
        max(0.0, (o.resolved_at - o.created_at).total_seconds() / 60.0)
        for o in accepted_offers
        if o.resolved_at is not None and o.created_at is not None
    ]
    avg_resolution_mins = (
        round(sum(resolution_minutes) / len(resolution_minutes), 1)
        if resolution_minutes
        else 0.0
    )

    # Alternative Capacity Utilization: % of available courts absorbing recovered bookings
    recovered_court_ids = {o.target_court_id for o in accepted_offers}
    alt_capacity_util = (
        round((len(recovered_court_ids) / len(available_courts)) * 100.0, 1)
        if available_courts
        else 0.0
    )

    net_revenue_retained = 0.0
    for offer in accepted_offers:
        if offer.target_court:
            duration_hrs = max(
                1.0,
                (offer.proposed_end_time - offer.proposed_start_time).total_seconds() / 3600.0,
            )
            net_revenue_retained += offer.target_court.hourly_rate_lkr * duration_hrs

    return KPIMetricsOut(
        booking_recovery_rate_pct=booking_recovery_rate,
        average_resolution_time_mins=avg_resolution_mins,
        customer_offer_acceptance_rate_pct=customer_acceptance_rate,
        alternative_capacity_utilization_pct=alt_capacity_util,
        net_revenue_retained_lkr=round(net_revenue_retained, 2),
        unrecovered_disruption_rate_pct=unrecovered_disruption_rate,
    )


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "SportFlow AI API"}


@app.get("/api/overview", response_model=OverviewOut)
def get_overview(db: Session = Depends(get_db)):
    init_db_and_seed()
    facilities = db.query(Facility).order_by(Facility.id.asc()).all()
    courts = (
        db.query(Court)
        .join(Facility, Court.facility_id == Facility.id)
        .order_by(Court.facility_id.asc(), Court.id.asc())
        .all()
    )
    customers = db.query(Customer).order_by(Customer.id.asc()).all()
    bookings = db.query(Booking).order_by(Booking.start_time.asc()).all()
    disruptions = db.query(Disruption).order_by(Disruption.reported_at.desc()).all()
    offers = (
        db.query(RecoveryOffer)
        .order_by(RecoveryOffer.created_at.desc(), RecoveryOffer.ai_score.desc())
        .all()
    )

    weight_status = calibrate_weights(db)
    kpis = _compute_kpis(db)

    return OverviewOut(
        facilities=facilities,
        courts=[
            CourtOut(
                id=c.id,
                facility_id=c.facility_id,
                name=c.name,
                sport_type=c.sport_type,
                capacity=c.capacity,
                hourly_rate_lkr=c.hourly_rate_lkr,
                status=c.status,
                facility_name=c.facility.name if c.facility else None,
                facility_area=c.facility.location_area if c.facility else None,
            )
            for c in courts
        ],
        customers=customers,
        bookings=[_serialize_booking(b) for b in bookings],
        disruptions=[_serialize_disruption(d) for d in disruptions],
        recovery_offers=[_serialize_offer(o) for o in offers],
        ai_weights=AIWeightsStatusOut(**weight_status),
        kpis=kpis,
    )


@app.get("/api/facilities", response_model=List[FacilityOut])
def list_facilities(db: Session = Depends(get_db)):
    init_db_and_seed()
    return db.query(Facility).order_by(Facility.id.asc()).all()


@app.get("/api/customers", response_model=List[CustomerOut])
def list_customers(db: Session = Depends(get_db)):
    return db.query(Customer).order_by(Customer.id.asc()).all()


@app.get("/api/bookings", response_model=List[BookingOut])
def list_bookings(
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Booking)
    if status:
        query = query.filter(Booking.status == status)
    return [_serialize_booking(b) for b in query.order_by(Booking.start_time.asc()).all()]


@app.post("/api/bookings", response_model=BookingOut, status_code=201)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    court = db.query(Court).filter(Court.id == payload.court_id).first()
    if not court:
        raise HTTPException(status_code=404, detail="Court not found.")
    if court.status != "AVAILABLE":
        raise HTTPException(status_code=400, detail="Court is currently disrupted.")
    customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")
    if payload.end_time <= payload.start_time:
        raise HTTPException(status_code=400, detail="end_time must be after start_time.")

    conflict = (
        db.query(Booking)
        .filter(
            Booking.court_id == payload.court_id,
            Booking.status == "CONFIRMED",
            Booking.start_time < payload.end_time,
            Booking.end_time > payload.start_time,
        )
        .first()
    )
    if conflict:
        raise HTTPException(status_code=409, detail="Time slot already booked on this court.")

    booking = Booking(
        court_id=payload.court_id,
        customer_id=payload.customer_id,
        sport_type=payload.sport_type,
        start_time=payload.start_time,
        end_time=payload.end_time,
        player_count=payload.player_count,
        status="CONFIRMED",
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return _serialize_booking(booking)


@app.get("/api/disruptions", response_model=List[DisruptionOut])
def list_disruptions(db: Session = Depends(get_db)):
    disruptions = db.query(Disruption).order_by(Disruption.reported_at.desc()).all()
    return [_serialize_disruption(d) for d in disruptions]


@app.post("/api/disruptions", response_model=DisruptionOut, status_code=201)
def create_disruption(payload: DisruptionCreate, db: Session = Depends(get_db)):
    init_db_and_seed()
    disruption = bpm_engine.report_disruption(db, payload)
    return _serialize_disruption(disruption)


@app.get("/api/disruptions/{disruption_id}/offers", response_model=DisruptionOffersGroupedOut)
def get_disruption_offers_grouped(disruption_id: int, db: Session = Depends(get_db)):
    disruption = db.query(Disruption).filter(Disruption.id == disruption_id).first()
    if not disruption:
        raise HTTPException(status_code=404, detail="Disruption not found.")

    offers = (
        db.query(RecoveryOffer)
        .filter(RecoveryOffer.disruption_id == disruption_id)
        .order_by(RecoveryOffer.original_booking_id.asc(), RecoveryOffer.ai_score.desc())
        .all()
    )

    grouped_map: Dict[int, List[RecoveryOffer]] = {}
    for offer in offers:
        grouped_map.setdefault(offer.original_booking_id, []).append(offer)

    grouped_list: List[BookingGroupedOffersOut] = []
    for booking_id, booking_offers in grouped_map.items():
        orig_booking = booking_offers[0].original_booking
        grouped_list.append(
            BookingGroupedOffersOut(
                original_booking_id=booking_id,
                booking=_serialize_booking(orig_booking),
                offers=[_serialize_offer(o) for o in booking_offers],
            )
        )

    return DisruptionOffersGroupedOut(
        disruption_id=disruption.id,
        disruption_status=disruption.status,
        facility_name=disruption.facility.name if disruption.facility else "",
        court_name=disruption.court.name if disruption.court else "All Courts (Full Venue)",
        grouped_offers=grouped_list,
    )


@app.post("/api/disruptions/{disruption_id}/resolve", response_model=DisruptionOut)
def resolve_disruption_endpoint(disruption_id: int, db: Session = Depends(get_db)):
    disruption = bpm_engine.resolve_disruption(db, disruption_id)
    return _serialize_disruption(disruption)


@app.post("/api/offers/{offer_id}/approve", response_model=RecoveryOfferOut)
def approve_offer_endpoint(offer_id: int, db: Session = Depends(get_db)):
    offer = bpm_engine.approve_offer(db, offer_id)
    return _serialize_offer(offer)


@app.post("/api/offers/{offer_id}/respond", response_model=OfferRespondResponse)
def respond_offer_endpoint(
    offer_id: int,
    payload: OfferRespondRequest,
    db: Session = Depends(get_db),
):
    result = bpm_engine.respond_to_offer(db, offer_id, payload.decision)
    return OfferRespondResponse(
        decision=result["decision"],
        updated_offer=_serialize_offer(result["updated_offer"]),
        next_best_offer=(
            _serialize_offer(result["next_best_offer"])
            if result["next_best_offer"]
            else None
        ),
        created_booking=(
            _serialize_booking(result["created_booking"])
            if result["created_booking"]
            else None
        ),
        disruption_status=result["disruption_status"],
    )


@app.post("/api/offers/{offer_id}/expire", response_model=RecoveryOfferOut)
def expire_offer_endpoint(offer_id: int, db: Session = Depends(get_db)):
    offer = bpm_engine.expire_offer(db, offer_id)
    return _serialize_offer(offer)


@app.post("/api/reset-demo")
def reset_demo_endpoint(db: Session = Depends(get_db)):
    summary = reset_database(db)
    return {"status": "reset_complete", **summary}

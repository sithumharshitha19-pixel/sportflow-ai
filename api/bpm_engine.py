from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import Booking, Court, Disruption, Facility, RecoveryOffer
from recommender import generate_top_recommendations
from schemas import DisruptionCreate


VALID_TRANSITIONS = {
    "PENDING_APPROVAL": {"OFFER_SENT", "EXPIRED"},
    "OFFER_SENT": {"ACCEPTED", "DECLINED", "EXPIRED"},
    "ACCEPTED": set(),
    "DECLINED": set(),
    "EXPIRED": set(),
}


def _sync_disruption_status(db: Session, disruption: Disruption) -> None:
    """Mark disruption RESOLVED once all affected bookings have no pending/sent offers."""
    remaining_active_offers = (
        db.query(RecoveryOffer)
        .filter(
            RecoveryOffer.disruption_id == disruption.id,
            RecoveryOffer.bpm_state.in_(["PENDING_APPROVAL", "OFFER_SENT"]),
        )
        .count()
    )
    if remaining_active_offers == 0:
        disruption.status = "RESOLVED"
    else:
        disruption.status = "IN_RECOVERY"


def report_disruption(db: Session, payload: DisruptionCreate) -> Disruption:
    """
    BPMN Start Event: Log disruption, set affected court(s) to DISRUPTED,
    flag overlapping CONFIRMED bookings as DISRUPTED, generate top 3 AI-ranked
    RecoveryOffers per booking in PENDING_APPROVAL state, and set status IN_RECOVERY.
    """
    facility = db.query(Facility).filter(Facility.id == payload.facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found.")

    if payload.court_id is not None:
        court = (
            db.query(Court)
            .filter(Court.id == payload.court_id, Court.facility_id == payload.facility_id)
            .first()
        )
        if not court:
            raise HTTPException(
                status_code=404,
                detail="Court not found in the specified facility.",
            )
        affected_courts = [court]
    else:
        affected_courts = db.query(Court).filter(Court.facility_id == payload.facility_id).all()

    if not affected_courts:
        raise HTTPException(status_code=400, detail="No courts found for this facility.")

    disruption = Disruption(
        facility_id=payload.facility_id,
        court_id=payload.court_id,
        disruption_type=payload.disruption_type,
        description=payload.description,
        reported_at=datetime.utcnow(),
        status="IN_RECOVERY",
    )
    db.add(disruption)
    db.flush()

    affected_court_ids = [c.id for c in affected_courts]
    for court in affected_courts:
        court.status = "DISRUPTED"

    affected_bookings: List[Booking] = (
        db.query(Booking)
        .filter(
            Booking.court_id.in_(affected_court_ids),
            Booking.status == "CONFIRMED",
        )
        .order_by(Booking.start_time.asc())
        .all()
    )

    reserved_primary_slots: Set[Tuple[int, str]] = set()
    for booking in affected_bookings:
        booking.status = "DISRUPTED"
        top_candidates = generate_top_recommendations(
            db=db,
            original_booking=booking,
            disruption=disruption,
            limit=3,
            reserved_primary_slots=reserved_primary_slots,
        )
        for idx, cand in enumerate(top_candidates):
            target_court = cand["target_court"]
            prop_start = cand["proposed_start_time"]
            if idx == 0:
                reserved_primary_slots.add((target_court.id, prop_start.isoformat()))

            offer = RecoveryOffer(
                disruption_id=disruption.id,
                original_booking_id=booking.id,
                target_court_id=target_court.id,
                proposed_start_time=prop_start,
                proposed_end_time=cand["proposed_end_time"],
                ai_score=cand["ai_score"],
                score_breakdown=cand["score_breakdown"],
                recovery_mode=cand["recovery_mode"],
                bpm_state="PENDING_APPROVAL",
                created_at=datetime.utcnow(),
            )
            db.add(offer)

    db.commit()
    db.refresh(disruption)
    return disruption


def _get_offer_or_404(db: Session, offer_id: int) -> RecoveryOffer:
    offer = db.query(RecoveryOffer).filter(RecoveryOffer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Recovery offer not found.")
    return offer


def _assert_transition(current_state: str, target_state: str) -> None:
    allowed = VALID_TRANSITIONS.get(current_state, set())
    if target_state not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid BPM transition: {current_state} -> {target_state}.",
        )


def approve_offer(db: Session, offer_id: int) -> RecoveryOffer:
    """BPMN Task: Operator approves recovery offer -> transition PENDING_APPROVAL -> OFFER_SENT."""
    offer = _get_offer_or_404(db, offer_id)
    _assert_transition(offer.bpm_state, "OFFER_SENT")

    offer.bpm_state = "OFFER_SENT"
    disruption = db.query(Disruption).filter(Disruption.id == offer.disruption_id).first()
    if disruption and disruption.status == "OPEN":
        disruption.status = "IN_RECOVERY"

    db.commit()
    db.refresh(offer)
    return offer


def respond_to_offer(db: Session, offer_id: int, decision: str) -> Dict:
    """
    BPMN Gateway: Process customer decision (ACCEPTED | DECLINED) on an OFFER_SENT proposal.
    """
    offer = _get_offer_or_404(db, offer_id)
    if decision not in ("ACCEPTED", "DECLINED"):
        raise HTTPException(status_code=400, detail="decision must be ACCEPTED or DECLINED.")

    _assert_transition(offer.bpm_state, decision)

    disruption = db.query(Disruption).filter(Disruption.id == offer.disruption_id).first()
    original_booking = (
        db.query(Booking).filter(Booking.id == offer.original_booking_id).first()
    )
    if not original_booking:
        raise HTTPException(status_code=404, detail="Original booking not found.")

    now = datetime.utcnow()

    if decision == "ACCEPTED":
        # Atomic verification: ensure target court is AVAILABLE & slot has no overlapping CONFIRMED booking
        target_court = (
            db.query(Court)
            .filter(Court.id == offer.target_court_id)
            .with_for_update(nowait=False)
            .first()
        )
        if not target_court or target_court.status != "AVAILABLE":
            raise HTTPException(
                status_code=409,
                detail="Target court is no longer available.",
            )

        overlapping_confirmed = (
            db.query(Booking)
            .filter(
                Booking.court_id == offer.target_court_id,
                Booking.status == "CONFIRMED",
                Booking.start_time < offer.proposed_end_time,
                Booking.end_time > offer.proposed_start_time,
            )
            .first()
        )
        if overlapping_confirmed:
            raise HTTPException(
                status_code=409,
                detail="Target time slot was already claimed by another confirmed booking.",
            )

        offer.bpm_state = "ACCEPTED"
        offer.resolved_at = now
        original_booking.status = "RECOVERED"

        recovered_booking = Booking(
            court_id=offer.target_court_id,
            customer_id=original_booking.customer_id,
            sport_type=original_booking.sport_type,
            start_time=offer.proposed_start_time,
            end_time=offer.proposed_end_time,
            player_count=original_booking.player_count,
            status="CONFIRMED",
            original_booking_id=original_booking.id,
        )
        db.add(recovered_booking)

        # Mark competing offers for the same original booking as EXPIRED
        competing_offers = (
            db.query(RecoveryOffer)
            .filter(
                RecoveryOffer.original_booking_id == original_booking.id,
                RecoveryOffer.id != offer.id,
                RecoveryOffer.bpm_state.in_(["PENDING_APPROVAL", "OFFER_SENT"]),
            )
            .all()
        )
        for comp in competing_offers:
            comp.bpm_state = "EXPIRED"
            comp.resolved_at = now

        db.flush()
        if disruption:
            _sync_disruption_status(db, disruption)

        db.commit()
        db.refresh(offer)
        db.refresh(recovered_booking)
        if disruption:
            db.refresh(disruption)

        return {
            "decision": "ACCEPTED",
            "updated_offer": offer,
            "next_best_offer": None,
            "created_booking": recovered_booking,
            "disruption_status": disruption.status if disruption else "RESOLVED",
        }

    # decision == "DECLINED"
    offer.bpm_state = "DECLINED"
    offer.resolved_at = now

    # Surface next best ranked PENDING_APPROVAL option already generated for this booking
    next_best: Optional[RecoveryOffer] = (
        db.query(RecoveryOffer)
        .filter(
            RecoveryOffer.original_booking_id == original_booking.id,
            RecoveryOffer.id != offer.id,
            RecoveryOffer.bpm_state == "PENDING_APPROVAL",
        )
        .order_by(RecoveryOffer.ai_score.desc())
        .first()
    )

    # If none left in PENDING_APPROVAL, run AI recommender excluding previously offered slots
    if not next_best and disruption:
        prior_offers = (
            db.query(RecoveryOffer)
            .filter(RecoveryOffer.original_booking_id == original_booking.id)
            .all()
        )
        excluded_pairs = {
            (o.target_court_id, o.proposed_start_time.isoformat()) for o in prior_offers
        }
        fresh = generate_top_recommendations(
            db=db,
            original_booking=original_booking,
            disruption=disruption,
            limit=1,
            excluded_pairs=excluded_pairs,
        )
        if fresh:
            cand = fresh[0]
            next_best = RecoveryOffer(
                disruption_id=disruption.id,
                original_booking_id=original_booking.id,
                target_court_id=cand["target_court"].id,
                proposed_start_time=cand["proposed_start_time"],
                proposed_end_time=cand["proposed_end_time"],
                ai_score=cand["ai_score"],
                score_breakdown=cand["score_breakdown"],
                recovery_mode=cand["recovery_mode"],
                bpm_state="PENDING_APPROVAL",
                created_at=now,
            )
            db.add(next_best)

    db.flush()
    if disruption:
        _sync_disruption_status(db, disruption)

    db.commit()
    db.refresh(offer)
    if next_best:
        db.refresh(next_best)
    if disruption:
        db.refresh(disruption)

    return {
        "decision": "DECLINED",
        "updated_offer": offer,
        "next_best_offer": next_best,
        "created_booking": None,
        "disruption_status": disruption.status if disruption else "IN_RECOVERY",
    }


def expire_offer(db: Session, offer_id: int) -> RecoveryOffer:
    """Transition an active offer to EXPIRED."""
    offer = _get_offer_or_404(db, offer_id)
    _assert_transition(offer.bpm_state, "EXPIRED")

    offer.bpm_state = "EXPIRED"
    offer.resolved_at = datetime.utcnow()

    db.flush()
    disruption = db.query(Disruption).filter(Disruption.id == offer.disruption_id).first()
    if disruption:
        _sync_disruption_status(db, disruption)

    db.commit()
    db.refresh(offer)
    return offer


def resolve_disruption(db: Session, disruption_id: int) -> Disruption:
    """Resolve a disruption, restore court availability, and expire open offers."""
    disruption = db.query(Disruption).filter(Disruption.id == disruption_id).first()
    if not disruption:
        raise HTTPException(status_code=404, detail="Disruption not found.")

    now = datetime.utcnow()
    disruption.status = "RESOLVED"

    open_offers = (
        db.query(RecoveryOffer)
        .filter(
            RecoveryOffer.disruption_id == disruption.id,
            RecoveryOffer.bpm_state.in_(["PENDING_APPROVAL", "OFFER_SENT"]),
        )
        .all()
    )
    for offer in open_offers:
        offer.bpm_state = "EXPIRED"
        offer.resolved_at = now

    if disruption.court_id is not None:
        courts_to_check = db.query(Court).filter(Court.id == disruption.court_id).all()
    else:
        courts_to_check = db.query(Court).filter(Court.facility_id == disruption.facility_id).all()

    for court in courts_to_check:
        still_disrupted = (
            db.query(Disruption)
            .filter(
                Disruption.id != disruption.id,
                Disruption.status.in_(["OPEN", "IN_RECOVERY"]),
                Disruption.facility_id == court.facility_id,
                (Disruption.court_id == court.id) | (Disruption.court_id.is_(None)),
            )
            .first()
        )
        if not still_disrupted:
            court.status = "AVAILABLE"

    db.commit()
    db.refresh(disruption)
    return disruption

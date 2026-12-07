import math
import re
from datetime import timedelta
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from models import Booking, Court, Customer, Disruption, Facility, RecoveryOffer

DEFAULT_WEIGHTS = {
    "time_proximity": 0.35,
    "geographic_distance": 0.30,
    "facility_quality": 0.20,
    "customer_preference": 0.15,
}
MIN_FEEDBACK_FOR_CALIBRATION = 5


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    earth_radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2.0 * earth_radius_km * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _fit_logistic_regression_pure(
    x_rows: List[List[float]],
    y_labels: List[int],
    reg_c: float = 1.0,
    max_iter: int = 500,
    learning_rate: float = 0.5,
) -> List[float]:
    """Fit L2-regularized logistic regression using pure Python math.exp."""
    n_samples = len(x_rows)
    n_features = len(x_rows[0])
    weights = [0.0] * n_features
    bias = 0.0
    reg_strength = 1.0 / max(reg_c, 1e-6)

    for _ in range(max_iter):
        grad_w = [0.0] * n_features
        grad_b = 0.0
        for row, label in zip(x_rows, y_labels):
            z = bias + sum(weights[j] * row[j] for j in range(n_features))
            z = max(-30.0, min(30.0, z))
            prob = 1.0 / (1.0 + math.exp(-z))
            err = prob - float(label)
            grad_b += err
            for j in range(n_features):
                grad_w[j] += err * row[j]

        bias -= learning_rate * (grad_b / n_samples)
        for j in range(n_features):
            step = (grad_w[j] + reg_strength * weights[j]) / n_samples
            weights[j] -= learning_rate * step

    return weights


def calibrate_weights(db: Session) -> Dict:
    """
    Train pure-Python L2 logistic regression on historical ACCEPTED vs DECLINED
    RecoveryOffers when at least 5 resolved feedback samples exist, returning active weights.
    """
    feedback_offers = (
        db.query(RecoveryOffer)
        .filter(RecoveryOffer.bpm_state.in_(["ACCEPTED", "DECLINED"]))
        .all()
    )
    accepted_count = sum(1 for o in feedback_offers if o.bpm_state == "ACCEPTED")
    declined_count = sum(1 for o in feedback_offers if o.bpm_state == "DECLINED")
    sample_count = len(feedback_offers)

    if sample_count < MIN_FEEDBACK_FOR_CALIBRATION:
        return {
            "calibrated": False,
            "status": "DEFAULT_HEURISTIC",
            "sample_count": sample_count,
            "accepted_count": accepted_count,
            "declined_count": declined_count,
            "min_required": MIN_FEEDBACK_FOR_CALIBRATION,
            "weights": dict(DEFAULT_WEIGHTS),
        }

    if accepted_count == 0 or declined_count == 0:
        return {
            "calibrated": False,
            "status": "AWAITING_MIXED_FEEDBACK",
            "sample_count": sample_count,
            "accepted_count": accepted_count,
            "declined_count": declined_count,
            "min_required": MIN_FEEDBACK_FOR_CALIBRATION,
            "weights": dict(DEFAULT_WEIGHTS),
        }

    x_rows: List[List[float]] = []
    y_labels: List[int] = []
    for offer in feedback_offers:
        bd = offer.score_breakdown or {}
        x_rows.append(
            [
                float(bd.get("time_proximity_score", 50.0)) / 100.0,
                float(bd.get("geographic_distance_score", 50.0)) / 100.0,
                float(bd.get("facility_quality_score", 50.0)) / 100.0,
                float(bd.get("customer_preference_score", 50.0)) / 100.0,
            ]
        )
        y_labels.append(1 if offer.bpm_state == "ACCEPTED" else 0)

    learned_coefs = _fit_logistic_regression_pure(x_rows, y_labels)
    raw_coefs = [max(c, 0.02) for c in learned_coefs]
    coef_sum = sum(raw_coefs)
    learned_norm = [c / coef_sum for c in raw_coefs]

    prior_vec = [
        DEFAULT_WEIGHTS["time_proximity"],
        DEFAULT_WEIGHTS["geographic_distance"],
        DEFAULT_WEIGHTS["facility_quality"],
        DEFAULT_WEIGHTS["customer_preference"],
    ]
    blended = [0.65 * p + 0.35 * l for p, l in zip(prior_vec, learned_norm)]
    blended_sum = sum(blended)
    blended = [v / blended_sum for v in blended]

    active_weights = {
        "time_proximity": round(blended[0], 4),
        "geographic_distance": round(blended[1], 4),
        "facility_quality": round(blended[2], 4),
        "customer_preference": round(blended[3], 4),
    }

    return {
        "calibrated": True,
        "status": "CALIBRATED_ML",
        "sample_count": sample_count,
        "accepted_count": accepted_count,
        "declined_count": declined_count,
        "min_required": MIN_FEEDBACK_FOR_CALIBRATION,
        "weights": active_weights,
    }


def _parse_time_window_hours(preferred_window: str) -> Tuple[int, int]:
    """Extract preferred hour range from strings like 'Evening (17:00-21:00)'."""
    matches = re.findall(r"(\d{1,2}):\d{2}", preferred_window or "")
    if len(matches) >= 2:
        return int(matches[0]), int(matches[1])
    lower = (preferred_window or "").lower()
    if "morning" in lower:
        return 6, 12
    if "afternoon" in lower:
        return 12, 17
    if "evening" in lower or "night" in lower:
        return 17, 22
    return 8, 22


def _has_confirmed_overlap(
    db: Session,
    court_id: int,
    start_time,
    end_time,
) -> bool:
    """Return True if any CONFIRMED booking overlaps the candidate time window."""
    overlapping = (
        db.query(Booking)
        .filter(
            Booking.court_id == court_id,
            Booking.status == "CONFIRMED",
            Booking.start_time < end_time,
            Booking.end_time > start_time,
        )
        .first()
    )
    return overlapping is not None


def _score_candidate(
    orig_facility: Facility,
    cand_facility: Facility,
    cand_court: Court,
    customer: Customer,
    proposed_start,
    offset_hours: int,
    weights: Dict[str, float],
) -> Dict:
    """Score a valid candidate court/slot from 0 to 100 across the 4 weighted criteria."""
    is_internal = cand_facility.id == orig_facility.id
    distance_km = 0.0 if is_internal else round(
        haversine_km(
            orig_facility.latitude,
            orig_facility.longitude,
            cand_facility.latitude,
            cand_facility.longitude,
        ),
        2,
    )

    # 1. Time Slot Proximity (35%): 100 if exact same time, decaying by 15 points per hour offset
    time_proximity_score = round(max(0.0, 100.0 - 15.0 * abs(offset_hours)), 1)

    # 2. Geographic Distance (30%): 100 if same venue (0 km), decaying smoothly up to 15 km
    if is_internal or distance_km <= 0.0:
        geographic_distance_score = 100.0
    elif distance_km >= 15.0:
        geographic_distance_score = 0.0
    else:
        ratio = distance_km / 15.0
        geographic_distance_score = round(50.0 * (1.0 + math.cos(math.pi * ratio)), 1)

    # 3. Facility Quality & Amenity Match (20%): normalized amenity_score + internal continuity bonus
    base_quality = (cand_facility.amenity_score / 5.0) * 85.0
    continuity_bonus = 15.0 if is_internal else 0.0
    facility_quality_score = round(min(100.0, base_quality + continuity_bonus), 1)

    # 4. Customer Preference Match (15%): alignment with preferred_area & preferred_time_window
    pref_area = (customer.preferred_area or "").strip().lower()
    cand_area = (cand_facility.location_area or "").strip().lower()
    if pref_area and (pref_area == cand_area or pref_area in cand_area or cand_area in pref_area):
        area_pts = 50.0
    else:
        area_pts = 15.0

    win_start, win_end = _parse_time_window_hours(customer.preferred_time_window)
    cand_hr = proposed_start.hour
    if win_start <= cand_hr < win_end:
        window_pts = 50.0
    elif (win_start - 1) <= cand_hr <= win_end:
        window_pts = 28.0
    else:
        window_pts = 10.0
    customer_preference_score = round(area_pts + window_pts, 1)

    ai_score = round(
        weights["time_proximity"] * time_proximity_score
        + weights["geographic_distance"] * geographic_distance_score
        + weights["facility_quality"] * facility_quality_score
        + weights["customer_preference"] * customer_preference_score,
        1,
    )

    recovery_mode = "INTERNAL_COURT" if is_internal else "PARTNER_FACILITY"
    if is_internal and offset_hours == 0:
        explanation = (
            f"Same-venue {cand_court.name} free at the exact original time slot "
            f"(0 km travel, internal continuity bonus)."
        )
    elif is_internal:
        explanation = (
            f"Same-venue {cand_court.name} available {offset_hours:+d}h from original time "
            f"at {cand_facility.name}."
        )
    elif offset_hours == 0:
        explanation = (
            f"Partner venue {cand_facility.name} ({distance_km:.1f} km away) has "
            f"{cand_court.name} open at the exact original slot."
        )
    else:
        explanation = (
            f"Partner venue {cand_facility.name} ({distance_km:.1f} km away) has "
            f"{cand_court.name} open at a {offset_hours:+d}h shifted slot."
        )

    return {
        "ai_score": ai_score,
        "recovery_mode": recovery_mode,
        "score_breakdown": {
            "time_proximity_score": time_proximity_score,
            "geographic_distance_score": geographic_distance_score,
            "facility_quality_score": facility_quality_score,
            "customer_preference_score": customer_preference_score,
            "distance_km": distance_km,
            "time_shift_minutes": offset_hours * 60,
            "weights_used": weights,
            "explanation": explanation,
        },
    }


def generate_top_recommendations(
    db: Session,
    original_booking: Booking,
    disruption: Disruption,
    limit: int = 3,
    excluded_pairs: Optional[Set[Tuple[int, str]]] = None,
    reserved_primary_slots: Optional[Set[Tuple[int, str]]] = None,
) -> List[Dict]:
    """
    Filter hard-rule candidates across all facilities and return the top N ranked
    recovery options for a disrupted booking.
    """
    excluded = excluded_pairs or set()
    reserved = reserved_primary_slots or set()

    orig_court = db.query(Court).filter(Court.id == original_booking.court_id).first()
    orig_facility = db.query(Facility).filter(Facility.id == orig_court.facility_id).first()
    customer = db.query(Customer).filter(Customer.id == original_booking.customer_id).first()

    weight_status = calibrate_weights(db)
    weights = weight_status["weights"]

    # Hard rules: exact sport_type match, AVAILABLE court, adequate capacity
    candidate_courts = (
        db.query(Court)
        .join(Facility, Court.facility_id == Facility.id)
        .filter(
            Court.sport_type == original_booking.sport_type,
            Court.status == "AVAILABLE",
            Court.capacity >= original_booking.player_count,
            Court.id != orig_court.id,
        )
        .all()
    )

    duration = original_booking.end_time - original_booking.start_time
    time_offsets = [0, 1, -1, 2, -2]

    ranked: List[Dict] = []
    for cand_court in candidate_courts:
        cand_facility = cand_court.facility
        if cand_facility.id != orig_facility.id and not cand_facility.is_partner_network:
            continue
        if disruption.court_id is None and cand_facility.id == disruption.facility_id:
            continue

        for offset_hr in time_offsets:
            prop_start = original_booking.start_time + timedelta(hours=offset_hr)
            prop_end = prop_start + duration

            if prop_start.hour < 6 or prop_end.hour > 23 or (prop_end.hour == 23 and prop_end.minute > 0):
                continue

            pair_key = (cand_court.id, prop_start.isoformat())
            if pair_key in excluded or pair_key in reserved:
                continue

            if _has_confirmed_overlap(db, cand_court.id, prop_start, prop_end):
                continue

            scored = _score_candidate(
                orig_facility=orig_facility,
                cand_facility=cand_facility,
                cand_court=cand_court,
                customer=customer,
                proposed_start=prop_start,
                offset_hours=offset_hr,
                weights=weights,
            )

            ranked.append(
                {
                    "target_court": cand_court,
                    "target_facility": cand_facility,
                    "proposed_start_time": prop_start,
                    "proposed_end_time": prop_end,
                    "ai_score": scored["ai_score"],
                    "recovery_mode": scored["recovery_mode"],
                    "score_breakdown": scored["score_breakdown"],
                }
            )

    ranked.sort(key=lambda item: item["ai_score"], reverse=True)
    top_n = ranked[:limit]
    for idx, item in enumerate(top_n, start=1):
        item["score_breakdown"]["rank"] = idx
    return top_n

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class CourtSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    facility_id: int
    name: str
    sport_type: str
    capacity: int
    hourly_rate_lkr: float
    status: str


class FacilityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    location_area: str
    latitude: float
    longitude: float
    is_partner_network: bool
    amenity_score: float
    courts: List[CourtSummary] = []


class CourtOut(CourtSummary):
    facility_name: Optional[str] = None
    facility_area: Optional[str] = None


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str
    preferred_time_window: str
    preferred_area: str


class BookingCreate(BaseModel):
    court_id: int
    customer_id: int
    sport_type: str
    start_time: datetime
    end_time: datetime
    player_count: int = Field(ge=1, le=30)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    court_id: int
    customer_id: int
    sport_type: str
    start_time: datetime
    end_time: datetime
    player_count: int
    status: str
    original_booking_id: Optional[int] = None
    court_name: Optional[str] = None
    facility_id: Optional[int] = None
    facility_name: Optional[str] = None
    facility_area: Optional[str] = None
    hourly_rate_lkr: Optional[float] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None


class DisruptionCreate(BaseModel):
    facility_id: int
    court_id: Optional[int] = None
    disruption_type: str = Field(
        ...,
        pattern="^(Lighting Failure|Roof Leak|Rainout|Equipment Failure)$",
    )
    description: str = Field(..., min_length=3, max_length=1000)


class RecoveryOfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    disruption_id: int
    original_booking_id: int
    target_court_id: int
    proposed_start_time: datetime
    proposed_end_time: datetime
    ai_score: float
    score_breakdown: Dict[str, Any]
    recovery_mode: str
    bpm_state: str
    created_at: datetime
    resolved_at: Optional[datetime] = None

    target_court_name: Optional[str] = None
    target_facility_id: Optional[int] = None
    target_facility_name: Optional[str] = None
    target_facility_area: Optional[str] = None
    target_hourly_rate_lkr: Optional[float] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    original_start_time: Optional[datetime] = None
    original_end_time: Optional[datetime] = None
    original_court_name: Optional[str] = None
    original_facility_name: Optional[str] = None
    sport_type: Optional[str] = None


class DisruptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    facility_id: int
    court_id: Optional[int] = None
    disruption_type: str
    description: str
    reported_at: datetime
    status: str

    facility_name: Optional[str] = None
    court_name: Optional[str] = None
    affected_bookings_count: int = 0
    recovery_offers: List[RecoveryOfferOut] = []


class BookingGroupedOffersOut(BaseModel):
    original_booking_id: int
    booking: BookingOut
    offers: List[RecoveryOfferOut]


class DisruptionOffersGroupedOut(BaseModel):
    disruption_id: int
    disruption_status: str
    facility_name: str
    court_name: str
    grouped_offers: List[BookingGroupedOffersOut]


class OfferRespondRequest(BaseModel):
    decision: Literal["ACCEPTED", "DECLINED"]


class OfferRespondResponse(BaseModel):
    decision: str
    updated_offer: RecoveryOfferOut
    next_best_offer: Optional[RecoveryOfferOut] = None
    created_booking: Optional[BookingOut] = None
    disruption_status: str


class AIWeightsStatusOut(BaseModel):
    calibrated: bool
    status: str
    sample_count: int
    accepted_count: int
    declined_count: int
    min_required: int
    weights: Dict[str, float]


class KPIMetricsOut(BaseModel):
    booking_recovery_rate_pct: float
    average_resolution_time_mins: float
    customer_offer_acceptance_rate_pct: float
    alternative_capacity_utilization_pct: float
    net_revenue_retained_lkr: float
    unrecovered_disruption_rate_pct: float


class OverviewOut(BaseModel):
    facilities: List[FacilityOut]
    courts: List[CourtOut]
    customers: List[CustomerOut]
    bookings: List[BookingOut]
    disruptions: List[DisruptionOut]
    recovery_offers: List[RecoveryOfferOut]
    ai_weights: AIWeightsStatusOut
    kpis: KPIMetricsOut

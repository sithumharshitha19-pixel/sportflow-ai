from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from models import Booking, Court, Customer, Disruption, Facility, RecoveryOffer


def seed_database(db: Session) -> dict:
    """Populate initial Sri Lankan facilities, courts, customers, and upcoming bookings if empty."""
    existing_count = db.query(Facility).count()
    if existing_count > 0:
        return {"seeded": False, "facilities": existing_count}

    # 1. Facilities
    colombo = Facility(
        name="Colombo Indoor Arena",
        location_area="Colombo 07",
        latitude=6.9147,
        longitude=79.8612,
        is_partner_network=True,
        amenity_score=4.8,
    )
    moratuwa = Facility(
        name="Moratuwa Smash & Turf Hub",
        location_area="Moratuwa",
        latitude=6.7951,
        longitude=79.9009,
        is_partner_network=True,
        amenity_score=4.5,
    )
    mount_lavinia = Facility(
        name="Mount Lavinia Sports Complex",
        location_area="Mount Lavinia",
        latitude=6.8390,
        longitude=79.8653,
        is_partner_network=True,
        amenity_score=4.6,
    )
    db.add_all([colombo, moratuwa, mount_lavinia])
    db.flush()

    # 2. Courts
    # Facility 1: Colombo Indoor Arena (4 Badminton, 1 Basketball)
    c_bad_1 = Court(
        facility_id=colombo.id,
        name="Badminton Court 1",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2800.0,
        status="AVAILABLE",
    )
    c_bad_2 = Court(
        facility_id=colombo.id,
        name="Badminton Court 2",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2800.0,
        status="AVAILABLE",
    )
    c_bad_3 = Court(
        facility_id=colombo.id,
        name="Badminton Court 3",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2600.0,
        status="AVAILABLE",
    )
    c_bad_4 = Court(
        facility_id=colombo.id,
        name="Badminton Court 4",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2600.0,
        status="AVAILABLE",
    )
    c_bball_1 = Court(
        facility_id=colombo.id,
        name="Basketball Arena 1",
        sport_type="Basketball",
        capacity=10,
        hourly_rate_lkr=6500.0,
        status="AVAILABLE",
    )

    # Facility 2: Moratuwa Smash & Turf Hub (3 Badminton, 2 Futsal)
    m_bad_1 = Court(
        facility_id=moratuwa.id,
        name="Badminton Court 1",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2200.0,
        status="AVAILABLE",
    )
    m_bad_2 = Court(
        facility_id=moratuwa.id,
        name="Badminton Court 2",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2200.0,
        status="AVAILABLE",
    )
    m_bad_3 = Court(
        facility_id=moratuwa.id,
        name="Badminton Court 3",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2000.0,
        status="AVAILABLE",
    )
    m_fut_1 = Court(
        facility_id=moratuwa.id,
        name="Futsal Turf 1",
        sport_type="Futsal",
        capacity=12,
        hourly_rate_lkr=7500.0,
        status="AVAILABLE",
    )
    m_fut_2 = Court(
        facility_id=moratuwa.id,
        name="Futsal Turf 2",
        sport_type="Futsal",
        capacity=12,
        hourly_rate_lkr=7500.0,
        status="AVAILABLE",
    )

    # Facility 3: Mount Lavinia Sports Complex (2 Futsal, 2 Badminton)
    ml_fut_1 = Court(
        facility_id=mount_lavinia.id,
        name="Futsal Turf 1",
        sport_type="Futsal",
        capacity=12,
        hourly_rate_lkr=7800.0,
        status="AVAILABLE",
    )
    ml_fut_2 = Court(
        facility_id=mount_lavinia.id,
        name="Futsal Turf 2",
        sport_type="Futsal",
        capacity=12,
        hourly_rate_lkr=7600.0,
        status="AVAILABLE",
    )
    ml_bad_1 = Court(
        facility_id=mount_lavinia.id,
        name="Badminton Court 1",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2500.0,
        status="AVAILABLE",
    )
    ml_bad_2 = Court(
        facility_id=mount_lavinia.id,
        name="Badminton Court 2",
        sport_type="Badminton",
        capacity=4,
        hourly_rate_lkr=2500.0,
        status="AVAILABLE",
    )

    courts = [
        c_bad_1, c_bad_2, c_bad_3, c_bad_4, c_bball_1,
        m_bad_1, m_bad_2, m_bad_3, m_fut_1, m_fut_2,
        ml_fut_1, ml_fut_2, ml_bad_1, ml_bad_2,
    ]
    db.add_all(courts)
    db.flush()

    # 3. Customers (8 realistic Sri Lankan players/organizers)
    customers_data = [
        ("Kasun Perera", "kasun.perera@sportmail.lk", "+94 77 412 8890", "Evening (17:00-21:00)", "Colombo 07"),
        ("Nethmi Silva", "nethmi.silva@sportmail.lk", "+94 71 890 3421", "Evening (17:00-21:00)", "Colombo 07"),
        ("Dilan Fernando", "dilan.fernando@sportmail.lk", "+94 76 334 9912", "Evening (18:00-22:00)", "Moratuwa"),
        ("Tharindu Jayawardena", "tharindu.j@sportmail.lk", "+94 77 551 0293", "Evening (18:00-22:00)", "Mount Lavinia"),
        ("Shenali De Mel", "shenali.demel@sportmail.lk", "+94 72 645 7710", "Morning (07:00-11:00)", "Colombo 07"),
        ("Ravindu Wickramasinghe", "ravindu.w@sportmail.lk", "+94 77 908 1145", "Evening (17:00-21:00)", "Moratuwa"),
        ("Amaya Wijesekera", "amaya.w@sportmail.lk", "+94 71 224 6589", "Afternoon (14:00-18:00)", "Mount Lavinia"),
        ("Sajith Rajapaksa", "sajith.r@sportmail.lk", "+94 75 783 4401", "Evening (18:00-22:00)", "Moratuwa"),
    ]
    customers = [
        Customer(
            name=name,
            email=email,
            phone=phone,
            preferred_time_window=window,
            preferred_area=area,
        )
        for name, email, phone, window, area in customers_data
    ]
    db.add_all(customers)
    db.flush()

    # 4. 12 Upcoming Bookings across today and tomorrow
    today_base = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_base = today_base + timedelta(days=1)

    def slot(base: datetime, start_hr: int, duration_hrs: int = 1):
        s = base + timedelta(hours=start_hr)
        return s, s + timedelta(hours=duration_hrs)

    # Carefully designed schedule:
    # - Colombo Indoor Arena Badminton Court 1 has bookings today 18:00 & tomorrow 18:00;
    #   Badminton Courts 2, 3, 4 are open at 18:00 today for immediate INTERNAL_COURT recovery!
    # - Moratuwa Smash & Turf Hub Futsal Turf 1 has bookings today 19:00 & tomorrow 19:00;
    #   Futsal Turf 2 is ALSO booked at 19:00 today so disrupting Turf 1 triggers cross-facility
    #   PARTNER_FACILITY recommendations to Mount Lavinia Sports Complex (open at 19:00)!
    bookings_spec = [
        # Today (6 bookings)
        (c_bad_1, customers[0], "Badminton", *slot(today_base, 18), 4),
        (c_bad_1, customers[1], "Badminton", *slot(today_base, 20), 2),
        (c_bball_1, customers[4], "Basketball", *slot(today_base, 17), 10),
        (m_fut_1, customers[2], "Futsal", *slot(today_base, 19), 10),
        (m_fut_2, customers[5], "Futsal", *slot(today_base, 19), 12),
        (m_bad_1, customers[7], "Badminton", *slot(today_base, 18), 4),

        # Tomorrow (6 bookings)
        (c_bad_1, customers[1], "Badminton", *slot(tomorrow_base, 18), 4),
        (c_bad_2, customers[0], "Badminton", *slot(tomorrow_base, 19), 2),
        (m_fut_1, customers[3], "Futsal", *slot(tomorrow_base, 19), 10),
        (m_bad_2, customers[5], "Badminton", *slot(tomorrow_base, 17), 4),
        (ml_fut_1, customers[6], "Futsal", *slot(tomorrow_base, 17), 10),
        (ml_bad_1, customers[7], "Badminton", *slot(tomorrow_base, 10), 4),
    ]

    bookings = [
        Booking(
            court_id=court.id,
            customer_id=customer.id,
            sport_type=sport,
            start_time=start_dt,
            end_time=end_dt,
            player_count=players,
            status="CONFIRMED",
        )
        for court, customer, sport, start_dt, end_dt, players in bookings_spec
    ]
    db.add_all(bookings)
    db.commit()

    return {
        "seeded": True,
        "facilities": 3,
        "courts": len(courts),
        "customers": len(customers),
        "bookings": len(bookings),
    }


def reset_database(db: Session) -> dict:
    """Clear all rows in dependency order and re-seed fresh demo data."""
    db.query(RecoveryOffer).delete()
    db.query(Disruption).delete()
    db.query(Booking).delete()
    db.query(Court).delete()
    db.query(Customer).delete()
    db.query(Facility).delete()
    db.commit()
    return seed_database(db)

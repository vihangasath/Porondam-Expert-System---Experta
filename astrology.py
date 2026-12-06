"""Pure-Python sidereal Moon and birth-place calculation for Porondam.

Computes the Moon's sidereal longitude using Jean Meeus's Chapter 47
truncated ELP-2000/82 lunar theory and the Lahiri (Chitra Paksha)
ayanamsha, using only the Python standard library (`datetime`, `math`,
`zoneinfo`). From the birth date, birth time, and birth place, this
derives the Nakshatra, Pada, Rashi, Gana, Nadi, and Rajju.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone, tzinfo
import math
import re
from typing import Dict, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# Ordered 27 Nakshatras (0 = 0°00'–13°20', ..., 26 = 346°40'–360°00').
NAKSHATRA_ORDER: Tuple[str, ...] = (
    "Ashwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigashira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Ashlesha",
    "Magha",
    "Purva Phalguni",
    "Uttara Phalguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Vishakha",
    "Anuradha",
    "Jyeshtha",
    "Mula",
    "Purva Ashadha",
    "Uttara Ashadha",
    "Shravana",
    "Dhanishta",
    "Shatabhisha",
    "Purva Bhadrapada",
    "Uttara Bhadrapada",
    "Revati",
)

# Ordered 12 Rashis (each spanning 30° of sidereal ecliptic longitude).
RASHI_ORDER: Tuple[str, ...] = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)

# Birth place catalog: canonical name -> (IANA timezone, latitude, longitude).
# Sri Lankan districts/major towns plus major international cities.
BIRTH_PLACES: Dict[str, Tuple[str, float, float]] = {
    "Colombo": ("Asia/Colombo", 6.9271, 79.8612),
    "Kandy": ("Asia/Colombo", 7.2906, 80.6337),
    "Galle": ("Asia/Colombo", 6.0535, 80.2210),
    "Jaffna": ("Asia/Colombo", 9.6615, 80.0255),
    "Negombo": ("Asia/Colombo", 7.2008, 79.8737),
    "Gampaha": ("Asia/Colombo", 7.0840, 80.0098),
    "Kalutara": ("Asia/Colombo", 6.5854, 79.9607),
    "Kurunegala": ("Asia/Colombo", 7.4863, 80.3647),
    "Matara": ("Asia/Colombo", 5.9549, 80.5550),
    "Anuradhapura": ("Asia/Colombo", 8.3114, 80.4037),
    "Ratnapura": ("Asia/Colombo", 6.6828, 80.3992),
    "Badulla": ("Asia/Colombo", 6.9934, 81.0550),
    "Batticaloa": ("Asia/Colombo", 7.7310, 81.6747),
    "Trincomalee": ("Asia/Colombo", 8.5874, 81.2152),
    "Kegalle": ("Asia/Colombo", 7.2513, 80.3464),
    "Matale": ("Asia/Colombo", 7.4675, 80.6234),
    "Nuwara Eliya": ("Asia/Colombo", 6.9497, 80.7891),
    "Polonnaruwa": ("Asia/Colombo", 7.9403, 81.0188),
    "Hambantota": ("Asia/Colombo", 6.1429, 81.1212),
    "Puttalam": ("Asia/Colombo", 8.0408, 79.8394),
    "Chilaw": ("Asia/Colombo", 7.5758, 79.7953),
    "Vavuniya": ("Asia/Colombo", 8.7514, 80.4971),
    "Mannar": ("Asia/Colombo", 8.9810, 79.9044),
    "Ampara": ("Asia/Colombo", 7.2975, 81.6820),
    "Monaragala": ("Asia/Colombo", 6.8728, 81.3507),
    "Kilinochchi": ("Asia/Colombo", 9.3803, 80.3770),
    "Mullaitivu": ("Asia/Colombo", 9.2671, 80.8142),
    "Sri Jayawardenepura Kotte": ("Asia/Colombo", 6.8941, 79.9025),
    "Moratuwa": ("Asia/Colombo", 6.7730, 79.8816),
    "Panadura": ("Asia/Colombo", 6.7132, 79.9026),
    "Maharagama": ("Asia/Colombo", 6.8480, 79.9265),
    "Dehiwala": ("Asia/Colombo", 6.8301, 79.8801),
    "Dambulla": ("Asia/Colombo", 7.8742, 80.6511),
    "Tangalle": ("Asia/Colombo", 6.0240, 80.7911),
    "Bandarawela": ("Asia/Colombo", 6.8328, 80.9853),
    "Hatton": ("Asia/Colombo", 6.8917, 80.5955),
    "Kalmunai": ("Asia/Colombo", 7.4167, 81.8167),
    "Point Pedro": ("Asia/Colombo", 9.8167, 80.2333),
    "Sri Lanka": ("Asia/Colombo", 7.8731, 80.7718),
    "Chennai": ("Asia/Kolkata", 13.0827, 80.2707),
    "Mumbai": ("Asia/Kolkata", 19.0760, 72.8777),
    "Bengaluru": ("Asia/Kolkata", 12.9716, 77.5946),
    "New Delhi": ("Asia/Kolkata", 28.6139, 77.2090),
    "Singapore": ("Asia/Singapore", 1.3521, 103.8198),
    "Kuala Lumpur": ("Asia/Kuala_Lumpur", 3.1390, 101.6869),
    "Dubai": ("Asia/Dubai", 25.2048, 55.2708),
    "Abu Dhabi": ("Asia/Dubai", 24.4539, 54.3773),
    "Doha": ("Asia/Qatar", 25.2854, 51.5310),
    "London": ("Europe/London", 51.5072, -0.1276),
    "Paris": ("Europe/Paris", 48.8566, 2.3522),
    "Berlin": ("Europe/Berlin", 52.5200, 13.4050),
    "New York": ("America/New_York", 40.7128, -74.0060),
    "Los Angeles": ("America/Los_Angeles", 34.0522, -118.2437),
    "Toronto": ("America/Toronto", 43.6532, -79.3832),
    "Sydney": ("Australia/Sydney", -33.8688, 151.2093),
    "Melbourne": ("Australia/Melbourne", -37.8136, 144.9631),
    "Auckland": ("Pacific/Auckland", -36.8509, 174.7645),
    "Tokyo": ("Asia/Tokyo", 35.6762, 139.6503),
}

_PLACE_LOOKUP: Dict[str, str] = {name.lower(): name for name in BIRTH_PLACES}
_PLACE_LOOKUP.update({
    "kotte": "Sri Jayawardenepura Kotte",
    "bangalore": "Bengaluru",
    "delhi": "New Delhi",
    "madras": "Chennai",
    "bombay": "Mumbai",
})

_UTC_OFFSET_RE = re.compile(r"^(?:UTC|GMT)?\s*([+-])\s*(\d{1,2})(?::?(\d{2}))?$", re.IGNORECASE)

# Meeus Chapter 47 Table 47.A: periodic terms for the Moon's ecliptic longitude.
# Each tuple is (D, M, M', F, coefficient_in_1e-6_degrees).
_LUNAR_LONGITUDE_TERMS: Tuple[Tuple[int, int, int, int, int], ...] = (
    (0, 0, 1, 0, 6288774),
    (2, 0, -1, 0, 1274027),
    (2, 0, 0, 0, 658314),
    (0, 0, 2, 0, 213618),
    (0, 1, 0, 0, -185116),
    (0, 0, 0, 2, -114332),
    (2, 0, -2, 0, 58793),
    (2, -1, -1, 0, 57066),
    (2, 0, 1, 0, 53322),
    (2, -1, 0, 0, 45758),
    (0, 1, -1, 0, -40923),
    (1, 0, 0, 0, -34720),
    (0, 1, 1, 0, -30383),
    (2, 0, 0, -2, 15327),
    (0, 0, 1, 2, -12528),
    (0, 0, 1, -2, 10980),
    (4, 0, -1, 0, 10675),
    (0, 0, 3, 0, 10034),
    (4, 0, -2, 0, 8548),
    (2, 1, -1, 0, -7888),
    (2, 1, 0, 0, -6766),
    (1, 0, -1, 0, -5163),
    (1, 1, 0, 0, 4987),
    (2, -1, 1, 0, 4036),
    (2, 0, 2, 0, 3994),
    (4, 0, 0, 0, 3861),
    (2, 0, -3, 0, 3665),
    (0, 1, -2, 0, -2689),
    (2, 0, -1, 2, -2602),
    (2, -1, -2, 0, 2390),
    (1, 0, 1, 0, -2348),
    (2, -2, 0, 0, 2236),
    (0, 1, 2, 0, -2120),
    (0, 2, 0, 0, -2069),
    (2, -2, -1, 0, 2048),
    (2, 0, 1, -2, -1773),
    (2, 0, 0, 2, -1595),
    (4, -1, -1, 0, 1215),
    (0, 0, 2, 2, -1110),
    (3, 0, -1, 0, -892),
    (2, 1, 1, 0, -810),
    (4, -1, -2, 0, 759),
    (0, 2, -1, 0, -713),
    (2, 2, -1, 0, -700),
    (2, 1, -2, 0, 691),
    (2, -1, 0, -2, 596),
    (4, 0, 1, 0, 549),
    (0, 0, 4, 0, 537),
    (4, -1, 0, 0, 520),
    (1, 0, -2, 0, -487),
    (2, 1, 0, -2, -399),
    (0, 0, 2, -2, -381),
    (1, 1, 1, 0, 351),
    (3, 0, -2, 0, -340),
    (4, 0, -3, 0, 330),
    (2, -1, 2, 0, 327),
    (0, 2, 1, 0, -323),
    (1, 1, -1, 0, 299),
    (2, 0, 3, 0, 294),
)

# Nakshatra -> (Sinhala name, Gana, Nadi, Rajju). Rashi is not listed because
# several Nakshatras span two zodiac signs; Rashi comes from the Moon longitude.
NAKSHATRA_DATA: Dict[str, Tuple[str, str, str, str]] = {
    "Ashwini": ("Asvida", "Deva", "Adi", "Pada"),
    "Bharani": ("Berana", "Manusha", "Madhya", "Kati"),
    "Krittika": ("Kethi", "Rakshasa", "Antya", "Udara"),
    "Rohini": ("Rehena", "Manusha", "Antya", "Kantha"),
    "Mrigashira": ("Muwasirasa", "Deva", "Madhya", "Shira"),
    "Ardra": ("Ada", "Manusha", "Adi", "Kantha"),
    "Punarvasu": ("Punavasa", "Deva", "Adi", "Udara"),
    "Pushya": ("Pusha", "Deva", "Madhya", "Kati"),
    "Ashlesha": ("Aslisa", "Rakshasa", "Antya", "Pada"),
    "Magha": ("Maa", "Rakshasa", "Antya", "Pada"),
    "Purva Phalguni": ("Puwapal", "Manusha", "Madhya", "Kati"),
    "Uttara Phalguni": ("Uthrapal", "Manusha", "Adi", "Udara"),
    "Hasta": ("Hatha", "Deva", "Adi", "Kantha"),
    "Chitra": ("Sitha", "Rakshasa", "Madhya", "Shira"),
    "Swati": ("Saa", "Deva", "Antya", "Kantha"),
    "Vishakha": ("Visa", "Rakshasa", "Antya", "Udara"),
    "Anuradha": ("Anura", "Deva", "Madhya", "Kati"),
    "Jyeshtha": ("Deta", "Rakshasa", "Adi", "Pada"),
    "Mula": ("Mula", "Rakshasa", "Adi", "Pada"),
    "Purva Ashadha": ("Puwasala", "Manusha", "Madhya", "Kati"),
    "Uttara Ashadha": ("Uthrasala", "Manusha", "Antya", "Udara"),
    "Shravana": ("Suvana", "Deva", "Antya", "Kantha"),
    "Dhanishta": ("Denata", "Rakshasa", "Madhya", "Shira"),
    "Shatabhisha": ("Siyawasa", "Rakshasa", "Adi", "Kantha"),
    "Purva Bhadrapada": ("Puwaputupa", "Manusha", "Adi", "Udara"),
    "Uttara Bhadrapada": ("Uthraputupa", "Manusha", "Madhya", "Kati"),
    "Revati": ("Revathi", "Deva", "Antya", "Pada"),
}


@dataclass(frozen=True)
class PlaceInfo:
    """Normalized birth place and its timezone."""

    display_name: str
    timezone_name: str
    tz: tzinfo
    latitude: Optional[float] = None
    longitude: Optional[float] = None


@dataclass(frozen=True)
class BirthProfile:
    """Astrological profile calculated from birth date, time, and place."""

    birth_date: str
    birth_time: str
    birth_place: str
    timezone_name: str
    utc_iso: str
    sidereal_longitude: float
    nakshatra: str
    sinhala_nakshatra: str
    pada: int
    rashi: str
    gana: str
    nadi: str
    rajju: str


def resolve_place(place: str) -> PlaceInfo:
    """Resolve a city name, IANA timezone, or UTC offset to PlaceInfo."""
    cleaned = " ".join((place or "").split())
    if not cleaned:
        raise ValueError("Birth place is required.")

    # Match full string or city before comma (e.g. "Colombo, Sri Lanka").
    candidates = [cleaned, cleaned.split(",", 1)[0].strip()]
    for candidate in candidates:
        canonical = _PLACE_LOOKUP.get(candidate.lower())
        if canonical:
            tz_name, lat, lon = BIRTH_PLACES[canonical]
            return PlaceInfo(canonical, tz_name, ZoneInfo(tz_name), lat, lon)

    # Check if the string (or suffix after a comma) is an IANA timezone or UTC offset.
    tail = cleaned.split(",", 1)[-1].strip() if "," in cleaned else cleaned
    for token in (cleaned, tail):
        match = _UTC_OFFSET_RE.match(token)
        if match:
            sign = 1 if match.group(1) == "+" else -1
            hours = int(match.group(2))
            minutes = int(match.group(3) or 0)
            if hours > 14 or minutes >= 60:
                raise ValueError(f"Invalid UTC offset in birth place '{place}'.")
            delta = timedelta(hours=hours, minutes=minutes) * sign
            label = f"UTC{match.group(1)}{hours:02d}:{minutes:02d}"
            return PlaceInfo(cleaned, label, timezone(delta))
        try:
            tz = ZoneInfo(token)
            return PlaceInfo(cleaned, token, tz)
        except ZoneInfoNotFoundError:
            continue

    raise ValueError(
        f"Unrecognized birth place '{place}'. Choose a listed city (e.g. Colombo, Kandy, "
        "London) or add a timezone such as 'MyTown, Asia/Colombo' or 'MyTown, UTC+05:30'."
    )


def parse_birth_date(date_str: str) -> Tuple[int, int, int]:
    """Validate YYYY-MM-DD birth date."""
    cleaned = (date_str or "").strip()
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError:
        raise ValueError(
            f"Invalid birth date '{date_str}'. Use YYYY-MM-DD (for example 1998-05-14)."
        ) from None
    if not 1850 <= parsed.year <= 2100:
        raise ValueError("Birth year must be between 1850 and 2100.")
    return parsed.year, parsed.month, parsed.day


def parse_birth_time(time_str: str) -> Tuple[int, int, int]:
    """Validate HH:MM or HH:MM:SS (24-hour) birth time."""
    cleaned = (time_str or "").strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            parsed = datetime.strptime(cleaned, fmt)
            return parsed.hour, parsed.minute, parsed.second
        except ValueError:
            continue
    raise ValueError(
        f"Invalid birth time '{time_str}'. Use 24-hour HH:MM (for example 14:30)."
    )


def _julian_day_utc(dt_utc: datetime) -> float:
    """Convert a UTC datetime to Julian Day (UT)."""
    y, m = dt_utc.year, dt_utc.month
    day_frac = (
        dt_utc.day
        + (dt_utc.hour + (dt_utc.minute + (dt_utc.second + dt_utc.microsecond / 1e6) / 60.0) / 60.0)
        / 24.0
    )
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + (a // 4)
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + day_frac + b - 1524.5


def _delta_t_seconds(year: float) -> float:
    """Polynomial approximation of Delta-T (TT - UT) in seconds for 1850–2100."""
    # Espenak & Meeus polynomial approximations.
    if year < 1900:
        t = (year - 1860) / 100.0
        return 7.62 + 57.37 * t - 251.75 * t**2 + 168.06 * t**3 - 44.73 * t**4
    if year < 1986:
        t = year - 1900
        return -0.02 + 0.000297 * t**2 + 0.000018 * t**3 if year < 1941 else 29.07 + 0.407 * (year - 1950)
    if year < 2005:
        t = year - 2000
        return 63.86 + 0.3345 * t - 0.060374 * t**2 + 0.0017275 * t**3
    if year < 2050:
        t = year - 2000
        return 62.92 + 0.32217 * t + 0.005589 * t**2
    t = (year - 1820) / 100.0
    return -20 + 32 * t**2 - 0.5628 * (2150 - year)


def sidereal_moon_longitude(dt_utc: datetime) -> float:
    """Compute the Moon's geocentric sidereal longitude (Lahiri) in degrees [0, 360)."""
    jd_ut = _julian_day_utc(dt_utc)
    decimal_year = dt_utc.year + (dt_utc.timetuple().tm_yday - 1) / 365.25
    jde = jd_ut + _delta_t_seconds(decimal_year) / 86400.0

    t = (jde - 2451545.0) / 36525.0
    t2 = t * t
    t3 = t2 * t
    t4 = t3 * t

    # Meeus Ch. 47 mean arguments (degrees).
    l_prime = (218.3164477 + 481267.88123421 * t - 0.0015786 * t2 + t3 / 538841.0 - t4 / 65194000.0) % 360.0
    d_mean = (297.8501921 + 445267.1114034 * t - 0.0018819 * t2 + t3 / 545868.0 - t4 / 113065000.0) % 360.0
    m_sun = (357.5291092 + 35999.0502909 * t - 0.0001536 * t2 + t3 / 24490000.0) % 360.0
    m_moon = (134.9633964 + 477198.8675055 * t + 0.0087414 * t2 + t3 / 69699.0 - t4 / 14712000.0) % 360.0
    f_arg = (93.2720950 + 483202.0175233 * t - 0.0036539 * t2 - t3 / 3526000.0 + t4 / 863310000.0) % 360.0

    a1 = (119.75 + 131.849 * t) % 360.0
    a2 = (53.09 + 479264.290 * t) % 360.0
    e_ecc = 1.0 - 0.002516 * t - 0.0000074 * t2

    sum_l = 0.0
    for d, m, mp, f, coeff in _LUNAR_LONGITUDE_TERMS:
        arg = math.radians(d * d_mean + m * m_sun + mp * m_moon + f * f_arg)
        term = coeff * math.sin(arg)
        if abs(m) == 1:
            term *= e_ecc
        elif abs(m) == 2:
            term *= e_ecc * e_ecc
        sum_l += term

    sum_l += (
        3958.0 * math.sin(math.radians(a1))
        + 1962.0 * math.sin(math.radians(l_prime - f_arg))
        + 318.0 * math.sin(math.radians(a2))
    )
    mean_tropical_longitude = (l_prime + sum_l / 1_000_000.0) % 360.0

    # Mean Lahiri (Chitra Paksha) ayanamsha at J2000.0 = 23°51'25.394" (23.8570539°)
    # with IAU precession (nutation cancels between mean tropical and mean ayanamsha).
    lahiri_ayanamsha = 23.8570539 + 1.3969713 * t + 0.0003088 * t2
    return (mean_tropical_longitude - lahiri_ayanamsha) % 360.0


def calculate_birth_profile(birth_date: str, birth_time: str, birth_place: str) -> BirthProfile:
    """Compute Nakshatra, Pada, Rashi, Gana, Nadi, and Rajju from birth details."""
    year, month, day = parse_birth_date(birth_date)
    hour, minute, second = parse_birth_time(birth_time)
    place = resolve_place(birth_place)

    local_dt = datetime(year, month, day, hour, minute, second, tzinfo=place.tz)
    dt_utc = local_dt.astimezone(timezone.utc)
    lon = sidereal_moon_longitude(dt_utc)

    nak_span = 360.0 / 27.0
    pada_span = 360.0 / 108.0
    nak_index = int(lon // nak_span) % 27
    pada = int((lon % nak_span) // pada_span) + 1
    rashi_index = int(lon // 30.0) % 12

    nakshatra = NAKSHATRA_ORDER[nak_index]
    rashi = RASHI_ORDER[rashi_index]
    sinhala, gana, nadi, rajju = NAKSHATRA_DATA[nakshatra]

    return BirthProfile(
        birth_date=f"{year:04d}-{month:02d}-{day:02d}",
        birth_time=f"{hour:02d}:{minute:02d}" + (f":{second:02d}" if second else ""),
        birth_place=place.display_name,
        timezone_name=place.timezone_name,
        utc_iso=dt_utc.strftime("%Y-%m-%d %H:%M UTC"),
        sidereal_longitude=lon,
        nakshatra=nakshatra,
        sinhala_nakshatra=sinhala,
        pada=pada,
        rashi=rashi,
        gana=gana,
        nadi=nadi,
        rajju=rajju,
    )

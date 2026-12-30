"""Point a dish at a geostationary satellite and work out if the signal is strong enough.

    python satlink.py                       Mansoura to Nilesat, 80 cm dish
    python satlink.py --city aswan --dish 60 --rain 3
    python satlink.py --lat 30.1 --lon 31.3 --sat 26
"""
import argparse
from dataclasses import dataclass
from math import atan2, cos, degrees, log10, pi, radians, sin, sqrt, tan

R_EARTH = 6378.137          # km, equator
R_ORBIT = 42164.0           # km, from the centre of the Earth
C = 299_792_458.0           # m/s
BOLTZMANN = -228.6          # dBW per K per Hz

# Degrees, north and east positive.
CITIES = {
    "mansoura": (31.04, 31.38), "cairo": (30.04, 31.24), "alexandria": (31.20, 29.92),
    "luxor": (25.69, 32.64), "aswan": (24.09, 32.90), "khartoum": (15.50, 32.56),
    "riyadh": (24.71, 46.68), "amman": (31.95, 35.93), "casablanca": (33.57, -7.59),
}
SATELLITES = {"nilesat": -7.0, "hotbird": 13.0, "badr": 26.0}


@dataclass(frozen=True)
class Look:
    azimuth: float      # degrees clockwise from true north
    elevation: float    # degrees above the horizon, negative means out of sight
    distance: float     # km
    skew: float         # degrees to turn the LNB from vertical


def look(lat, lon, sat_lon):
    """Where the satellite is in the sky, on a spherical Earth."""
    la, d = radians(lat), radians(sat_lon - lon)
    cos_g = cos(la) * cos(d)                        # angle at the Earth's centre
    sin_g = sqrt(1 - cos_g ** 2)
    azimuth = degrees(atan2(sin(d), -sin(la) * cos(d))) % 360
    elevation = degrees(atan2(cos_g - R_EARTH / R_ORBIT, sin_g))
    distance = sqrt(R_EARTH ** 2 + R_ORBIT ** 2 - 2 * R_EARTH * R_ORBIT * cos_g)
    skew = degrees(atan2(-sin(d), tan(la))) if lat else 90.0
    return Look(azimuth, elevation, distance, skew)


def path_loss(f_ghz, km):
    """Free-space path loss in dB."""
    return 20 * log10(4 * pi * km * 1e3 * f_ghz * 1e9 / C)


def dish_gain(f_ghz, dish_cm, efficiency=0.65):
    """Gain of a dish in dBi."""
    return 10 * log10(efficiency * (pi * dish_cm / 100 * f_ghz * 1e9 / C) ** 2)


def beamwidth(f_ghz, dish_cm):
    """Approximate half-power beamwidth in degrees."""
    return 70 * C / (f_ghz * 1e9) / (dish_cm / 100)


def noise_temperature(rain_db=0.0, clear_sky=120.0):
    """System noise in kelvin. Rain also glows, so it adds noise as it absorbs signal."""
    return clear_sky + 275 * (1 - 10 ** (-rain_db / 10))


def budget(km, eirp=48.0, f_ghz=11.9, dish_cm=80.0, rain_db=0.0, other_db=1.0,
           symbol_rate=27.5e6, need_db=7.91):
    """Downlink budget. `need_db` is the Es/N0 the receiver needs."""
    loss = path_loss(f_ghz, km)
    gain = dish_gain(f_ghz, dish_cm)
    temp = noise_temperature(rain_db)
    c = eirp - loss - rain_db - other_db + gain
    n = BOLTZMANN + 10 * log10(temp) + 10 * log10(symbol_rate)
    return {"eirp": eirp, "path_loss": loss, "rain": rain_db, "other": other_db, "gain": gain,
            "temperature": temp, "carrier": c, "noise": n, "es_n0": c - n, "margin": c - n - need_db}


def smallest_dish(km, **kw):
    """Smallest dish in whole centimetres with a margin of zero or more, up to 5 m."""
    return next((d for d in range(20, 501) if budget(km, dish_cm=d, **kw)["margin"] >= 0), None)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--city", choices=CITIES, default="mansoura")
    p.add_argument("--lat", type=float)
    p.add_argument("--lon", type=float)
    p.add_argument("--sat", default="nilesat", help="name or longitude, east positive")
    p.add_argument("--dish", type=float, default=80, help="cm")
    p.add_argument("--eirp", type=float, default=48, help="dBW, from the satellite's footprint map")
    p.add_argument("--rain", type=float, default=0, help="dB")
    a = p.parse_args(argv)
    if (a.lat is None) != (a.lon is None):
        p.error("--lat and --lon go together")
    lat, lon = CITIES[a.city] if a.lat is None else (a.lat, a.lon)
    try:
        sat = SATELLITES[a.sat] if a.sat in SATELLITES else float(a.sat)
    except ValueError:
        p.error(f"--sat: use a longitude or one of {', '.join(SATELLITES)}")
    v = look(lat, lon, sat)
    print(f"From {lat:.2f}, {lon:.2f} to a satellite at {abs(sat):.1f} {'W' if sat < 0 else 'E'}\n")
    if v.elevation <= 0:
        print(f"Below the horizon ({v.elevation:.1f} degrees). No signal from here.")
        return
    print(f"  azimuth    {v.azimuth:8.1f} deg from true north")
    print(f"  elevation  {v.elevation:8.1f} deg")
    print(f"  LNB skew   {v.skew:8.1f} deg")
    print(f"  distance   {v.distance:8.0f} km\n")
    b = budget(v.distance, eirp=a.eirp, dish_cm=a.dish, rain_db=a.rain)
    for name, value, unit in [("satellite EIRP", b["eirp"], "dBW"), ("path loss", -b["path_loss"], "dB"),
                              ("rain", -b["rain"], "dB"), ("other losses", -b["other"], "dB"),
                              (f"{a.dish:.0f} cm dish", b["gain"], "dBi"), ("carrier", b["carrier"], "dBW"),
                              ("noise", b["noise"], "dBW"), ("Es/N0", b["es_n0"], "dB"), ("margin", b["margin"], "dB")]:
        print(f"  {name:15}{value:8.1f} {unit}")
    print("\n  " + ("Picture." if b["margin"] >= 0 else "No picture.") +
          f" Smallest dish that works: {smallest_dish(v.distance, eirp=a.eirp, rain_db=a.rain) or 'over 500'} cm")


if __name__ == "__main__":
    main()

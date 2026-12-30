from math import log10

import pytest

from satlink import (CITIES, R_EARTH, R_ORBIT, SATELLITES, beamwidth, budget, dish_gain, look, main,
                     noise_temperature, path_loss, smallest_dish)


def test_against_a_published_value():
    """LyngSat lists 99.10 and 1.99 degrees for Nilesat 301 seen from Columbus, Ohio."""
    v = look(39.96, -83.00, -7)
    assert v.azimuth == pytest.approx(99.10, abs=0.05)
    assert v.elevation == pytest.approx(1.99, abs=0.05)


def test_right_under_the_satellite():
    v = look(0, 20, 20)
    assert v.elevation == pytest.approx(90)
    assert v.distance == pytest.approx(R_ORBIT - R_EARTH)


@pytest.mark.parametrize("lat, azimuth", [(30, 180), (-30, 0)])
def test_same_longitude_points_to_the_equator(lat, azimuth):
    assert look(lat, 10, 10).azimuth == pytest.approx(azimuth)


def test_east_and_west_mirror_each_other():
    east, west = look(30, 0, 25), look(30, 0, -25)
    assert east.azimuth + west.azimuth == pytest.approx(360)
    assert east.elevation == pytest.approx(west.elevation)
    assert east.skew == pytest.approx(-west.skew)


def test_far_side_of_the_earth_is_below_the_horizon():
    assert look(30, 31, -149).elevation < 0


def test_path_loss_matches_the_textbook_shortcut():
    assert path_loss(12, 38000) == pytest.approx(92.45 + 20 * log10(12) + 20 * log10(38000), abs=0.01)


def test_twice_the_dish_is_six_decibels_and_half_the_beam():
    assert dish_gain(12, 120) - dish_gain(12, 60) == pytest.approx(6.02, abs=0.01)
    assert beamwidth(12, 60) == pytest.approx(2 * beamwidth(12, 120))


def test_rain_hurts_twice():
    dry, wet = budget(38000), budget(38000, rain_db=3)
    assert noise_temperature(3) > noise_temperature(0) == 120
    assert dry["margin"] - wet["margin"] > 3


def test_budget_adds_up():
    b = budget(38000, rain_db=2)
    assert b["carrier"] == pytest.approx(b["eirp"] - b["path_loss"] - b["rain"] - b["other"] + b["gain"])
    assert b["es_n0"] == pytest.approx(b["carrier"] - b["noise"])


def test_smallest_dish_is_the_first_that_works():
    d = smallest_dish(38000)
    assert budget(38000, dish_cm=d)["margin"] >= 0 > budget(38000, dish_cm=d - 1)["margin"]
    assert smallest_dish(38000, eirp=0) is None


@pytest.mark.parametrize("city", CITIES)
def test_every_city_sees_nilesat(city):
    assert look(*CITIES[city], SATELLITES["nilesat"]).elevation > 10


def test_command_line(capsys):
    main(["--city", "cairo", "--dish", "60"])
    assert "Picture." in capsys.readouterr().out
    main(["--lat", "30", "--lon", "31", "--sat", "-149"])
    assert "Below the horizon" in capsys.readouterr().out

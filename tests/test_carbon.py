import pytest

from app.services.carbon import calculate_trip_impact, get_transport_mode
from app.services.maps import haversine_km


def test_walk_trip_has_zero_emissions_and_high_score():
    impact = calculate_trip_impact("walking", 3.5)

    assert impact["emissions_kg"] == 0
    assert impact["eco_score"] == 100
    assert impact["savings_vs_petrol_kg"] > 0


def test_plane_trip_scores_lower_than_petrol_for_same_distance():
    petrol = calculate_trip_impact("petrol_car", 100)
    plane = calculate_trip_impact("plane", 100)

    assert plane["emissions_kg"] > petrol["emissions_kg"]
    assert plane["eco_score"] < petrol["eco_score"]


def test_invalid_distance_is_rejected():
    with pytest.raises(ValueError):
        calculate_trip_impact("bus", 0)


def test_transport_mode_lookup_rejects_unknown_modes():
    with pytest.raises(ValueError):
        get_transport_mode("scooter")


def test_haversine_is_symmetric():
    birmingham_to_london = haversine_km(52.4862, -1.8904, 51.5072, -0.1276)
    london_to_birmingham = haversine_km(51.5072, -0.1276, 52.4862, -1.8904)

    assert round(birmingham_to_london, 2) == round(london_to_birmingham, 2)

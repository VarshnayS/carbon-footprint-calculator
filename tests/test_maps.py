import requests

from app.services.maps import MapService, MapServiceError


def test_resolve_trip_uses_osrm_geometry_when_available(monkeypatch):
    service = MapService("test-agent")

    origin = {"display_name": "Warwick", "lat": 52.281, "lon": -1.584}
    destination = {"display_name": "Birmingham", "lat": 52.4862, "lon": -1.8904}

    def fake_geocode(query):
        return origin if query == "Warwick" else destination

    monkeypatch.setattr(service, "geocode", fake_geocode)
    monkeypatch.setattr(
        service,
        "_fetch_osrm_route",
        lambda *_args: {
            "distance_km": 41.7,
            "path": [[52.281, -1.584], [52.39, -1.72], [52.4862, -1.8904]],
        },
    )

    trip = service.resolve_trip("Warwick", "Birmingham", "bus")

    assert trip["distance_source"] == "OSRM route distance"
    assert trip["map"]["has_route_geometry"] is True
    assert trip["map"]["is_estimated"] is False
    assert trip["map"]["path_source"] == "OSRM route geometry"


def test_resolve_trip_falls_back_to_straight_line_when_osrm_fails(monkeypatch):
    service = MapService("test-agent")

    origin = {"display_name": "Warwick", "lat": 52.281, "lon": -1.584}
    destination = {"display_name": "Birmingham", "lat": 52.4862, "lon": -1.8904}

    def fake_geocode(query):
        return origin if query == "Warwick" else destination

    monkeypatch.setattr(service, "geocode", fake_geocode)

    def fail_route(*_args):
        raise MapServiceError("OSRM unavailable")

    monkeypatch.setattr(service, "_fetch_osrm_route", fail_route)

    trip = service.resolve_trip("Warwick", "Birmingham", "bus")

    assert trip["distance_source"] == "Estimated from straight-line distance"
    assert trip["map"]["has_route_geometry"] is False
    assert trip["map"]["is_estimated"] is True
    assert trip["map"]["path"] == [[52.281, -1.584], [52.4862, -1.8904]]


def test_geocode_uses_curated_fallback_when_nominatim_fails(monkeypatch):
    service = MapService("test-agent")

    def fail_get(*_args, **_kwargs):
        raise requests.RequestException("blocked")

    monkeypatch.setattr(service.session, "get", fail_get)

    location = service.geocode("Warwick")

    assert location["source"] == "Curated demo fallback"
    assert location["display_name"].startswith("Warwick")


def test_geocode_falls_back_to_photon_when_nominatim_is_blocked(monkeypatch):
    service = MapService("test-agent")

    class FakeResponse:
        def __init__(self, payload):
            self.payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self.payload

    def fake_get(url, *_args, **_kwargs):
        if "nominatim" in url:
            raise requests.HTTPError("blocked")

        return FakeResponse(
            {
                "features": [
                    {
                        "properties": {
                            "name": "Paris",
                            "state": "Ile-de-France",
                            "country": "France",
                        },
                        "geometry": {"coordinates": [2.3483915, 48.8534951]},
                    }
                ]
            }
        )

    monkeypatch.setattr(service.session, "get", fake_get)

    location = service.geocode("Paris")

    assert location["source"] == "Photon geocoder"
    assert location["display_name"] == "Paris, Ile-de-France, France"
    assert location["lat"] == 48.8534951
    assert location["lon"] == 2.3483915


def test_geocode_raises_map_error_when_all_providers_fail(monkeypatch):
    service = MapService("test-agent")

    def fail_get(*_args, **_kwargs):
        raise requests.RequestException("offline")

    monkeypatch.setattr(service.session, "get", fail_get)

    try:
        service.geocode("not in curated fallback")
    except MapServiceError as exc:
        assert "Location lookup is unavailable" in str(exc)
    else:
        raise AssertionError("Expected MapServiceError")

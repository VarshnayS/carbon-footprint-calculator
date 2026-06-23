from app.services.maps import MapServiceError


def test_home_page_loads(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Carbon footprint calculator" in response.data
    assert b"Quick routes" in response.data
    assert response.headers["Cache-Control"] == "no-store, max-age=0"


def test_register_login_and_dashboard_flow(client):
    register_response = client.post(
        "/register",
        data={
            "username": "astonhack",
            "password": "securepass123",
            "confirm_password": "securepass123",
        },
        follow_redirects=True,
    )

    assert register_response.status_code == 200
    assert b"trip garden" in register_response.data

    client.post("/logout", follow_redirects=True)

    login_response = client.post(
        "/login",
        data={"username": "astonhack", "password": "securepass123"},
        follow_redirects=True,
    )
    assert login_response.status_code == 200
    assert b"Signed in successfully." in login_response.data


def test_dashboard_calculation_saves_trip(monkeypatch, client):
    client.post(
        "/register",
        data={
            "username": "demo",
            "password": "securepass123",
            "confirm_password": "securepass123",
        },
        follow_redirects=True,
    )

    class StubMapService:
        def resolve_trip(self, origin, destination, mode):
            if mode == "plane":
                raise MapServiceError("Unsupported in stub")
            return {
                "origin": {"display_name": "Birmingham", "lat": 52.4862, "lon": -1.8904},
                "destination": {"display_name": "London", "lat": 51.5072, "lon": -0.1276},
                "distance_km": 190.0,
                "distance_source": "OSRM route distance",
                "distance_note": "Stubbed route.",
                "map": {
                    "origin": {"label": "Birmingham", "lat": 52.4862, "lon": -1.8904},
                    "destination": {"label": "London", "lat": 51.5072, "lon": -0.1276},
                    "path": [[52.4862, -1.8904], [51.5072, -0.1276]],
                    "path_source": "Estimated straight-line path",
                    "is_estimated": True,
                    "has_route_geometry": False,
                    "note": "Stubbed preview.",
                },
            }

    monkeypatch.setattr("app.routes.get_map_service", lambda: StubMapService())

    response = client.post(
        "/dashboard/calculate",
        data={"mode": "train", "origin": "Birmingham", "destination": "London"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Trip summary" in response.data
    assert b"Saved trips" in response.data
    assert b"190.0 km" in response.data
    assert b"Journey map" in response.data


def test_calculate_validation_feedback(client):
    response = client.post(
        "/calculate",
        data={"mode": "train", "origin": "Same place", "destination": "Same place"},
    )

    assert response.status_code == 200
    assert b"Choose two different places to compare a trip." in response.data


def test_results_page_handles_missing_map_data_without_crashing(monkeypatch, client):
    class StubMapService:
        def resolve_trip(self, origin, destination, mode):
            return {
                "origin": {"display_name": "Warwick"},
                "destination": {"display_name": "Birmingham"},
                "distance_km": 41.7,
                "distance_source": "Estimated from straight-line distance",
                "distance_note": "Stubbed fallback.",
            }

    monkeypatch.setattr("app.routes.get_map_service", lambda: StubMapService())

    response = client.post(
        "/calculate",
        data={"mode": "train", "origin": "Warwick", "destination": "Birmingham"},
    )

    assert response.status_code == 200
    assert b"Map unavailable" in response.data


def test_methodology_page_loads(client):
    response = client.get("/methodology")

    assert response.status_code == 200
    assert b"How the journey estimate is built" in response.data

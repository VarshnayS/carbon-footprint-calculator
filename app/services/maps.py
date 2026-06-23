import math

import requests


NOMINATIM_GEOCODER_URL = "https://nominatim.openstreetmap.org/search"
PHOTON_GEOCODER_URL = "https://photon.komoot.io/api/"

CURATED_LOCATIONS = {
    "warwick": {"display_name": "Warwick, Warwickshire, England, United Kingdom", "lat": 52.281, "lon": -1.584},
    "birmingham": {"display_name": "Birmingham, West Midlands, England, United Kingdom", "lat": 52.4862, "lon": -1.8904},
    "coventry": {"display_name": "Coventry, West Midlands, England, United Kingdom", "lat": 52.4068, "lon": -1.5197},
    "london": {"display_name": "London, England, United Kingdom", "lat": 51.5072, "lon": -0.1276},
    "manchester": {"display_name": "Manchester, England, United Kingdom", "lat": 53.4808, "lon": -2.2426},
    "birmingham new street": {"display_name": "Birmingham New Street, Birmingham, England, United Kingdom", "lat": 52.4778, "lon": -1.8987},
    "london euston": {"display_name": "London Euston, London, England, United Kingdom", "lat": 51.5282, "lon": -0.1337},
    "manchester piccadilly": {"display_name": "Manchester Piccadilly, Manchester, England, United Kingdom", "lat": 53.4774, "lon": -2.2308},
    "aston university": {"display_name": "Aston University, Birmingham, England, United Kingdom", "lat": 52.4867, "lon": -1.8874},
}


class MapServiceError(Exception):
    pass


class MapService:
    PROFILE_BY_MODE = {
        "walking": "foot",
        "cycling": "bike",
        "bus": "driving",
        "electric_car": "driving",
        "petrol_car": "driving",
        "diesel_car": "driving",
    }

    ESTIMATE_MULTIPLIER_BY_MODE = {
        "walking": 1.2,
        "cycling": 1.15,
        "train": 1.2,
        "electric_car": 1.18,
        "bus": 1.18,
        "petrol_car": 1.18,
        "diesel_car": 1.18,
        "plane": 1.1,
    }

    def __init__(self, user_agent: str, timeout_seconds: float = 8) -> None:
        self.timeout_seconds = timeout_seconds
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

    def geocode(self, location_query: str) -> dict:
        if not location_query.strip():
            raise MapServiceError("Enter a start point or destination.")

        provider_errors = []
        for provider in (self._geocode_with_nominatim, self._geocode_with_photon):
            try:
                match = provider(location_query)
            except (KeyError, TypeError, ValueError, requests.RequestException) as exc:
                provider_errors.append(exc)
                continue

            if match:
                return match

        fallback_match = lookup_curated_location(location_query)
        if fallback_match:
            return fallback_match

        if provider_errors:
            raise MapServiceError(
                f'Location lookup is unavailable for "{location_query}". '
                "Try a more specific place name or try again in a moment."
            )

        raise MapServiceError(f'Location not found: "{location_query}".')

    def _geocode_with_nominatim(self, location_query: str) -> dict | None:
        response = self.session.get(
            NOMINATIM_GEOCODER_URL,
            params={"q": location_query, "format": "jsonv2", "limit": 1},
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        matches = response.json()

        if not matches:
            return None

        match = matches[0]
        return {
            "query": location_query,
            "display_name": match["display_name"],
            "lat": float(match["lat"]),
            "lon": float(match["lon"]),
            "source": "OpenStreetMap Nominatim",
        }

    def _geocode_with_photon(self, location_query: str) -> dict | None:
        response = self.session.get(
            PHOTON_GEOCODER_URL,
            params={"q": location_query, "limit": 1},
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        features = payload.get("features", [])

        if not features:
            return None

        feature = features[0]
        lon, lat = feature["geometry"]["coordinates"]
        properties = feature.get("properties", {})
        return {
            "query": location_query,
            "display_name": build_photon_display_name(properties, location_query),
            "lat": float(lat),
            "lon": float(lon),
            "source": "Photon geocoder",
        }

    def resolve_trip(self, origin_query: str, destination_query: str, mode_key: str) -> dict:
        origin = self.geocode(origin_query)
        destination = self.geocode(destination_query)
        direct_distance_km = haversine_km(
            origin["lat"],
            origin["lon"],
            destination["lat"],
            destination["lon"],
        )

        if direct_distance_km < 0.2:
            raise MapServiceError("Origin and destination are too close to compare meaningfully.")

        fallback_path = build_straight_line_path(origin, destination)

        if mode_key in {"train", "plane"}:
            distance_km = round(
                direct_distance_km * self.ESTIMATE_MULTIPLIER_BY_MODE[mode_key],
                2,
            )
            source = "Estimated from straight-line distance"
            note = (
                "Train and flight distances are estimated because the public OSRM service "
                "does not provide rail or aviation routing."
            )
            map_data = {
                "origin": build_point(origin),
                "destination": build_point(destination),
                "path": fallback_path,
                "path_source": "Estimated straight-line path",
                "is_estimated": True,
                "has_route_geometry": False,
                "note": "The map preview uses a straight line because public OSRM routing does not cover rail or aviation journeys.",
            }
        else:
            try:
                osrm_route = self._fetch_osrm_route(origin, destination, mode_key)
                distance_km = round(osrm_route["distance_km"], 2)
                source = "OSRM route distance"
                note = "Distance is based on the routed path returned by the public OSRM demo service."
                map_data = {
                    "origin": build_point(origin),
                    "destination": build_point(destination),
                    "path": osrm_route["path"] or fallback_path,
                    "path_source": (
                        "OSRM route geometry"
                        if osrm_route["path"]
                        else "Estimated straight-line path"
                    ),
                    "is_estimated": not bool(osrm_route["path"]),
                    "has_route_geometry": bool(osrm_route["path"]),
                    "note": (
                        "The preview shows the routed path returned by OSRM."
                        if osrm_route["path"]
                        else "OSRM returned a distance but no geometry, so the preview falls back to a straight line."
                    ),
                }
            except (requests.RequestException, MapServiceError):
                distance_km = round(
                    direct_distance_km * self.ESTIMATE_MULTIPLIER_BY_MODE[mode_key],
                    2,
                )
                source = "Estimated from straight-line distance"
                note = (
                    "Routing was unavailable, so the trip uses a fallback estimate based on "
                    "straight-line distance."
                )
                map_data = {
                    "origin": build_point(origin),
                    "destination": build_point(destination),
                    "path": fallback_path,
                    "path_source": "Estimated straight-line path",
                    "is_estimated": True,
                    "has_route_geometry": False,
                    "note": "OSRM routing was unavailable, so the preview falls back to a straight line between the two places.",
                }

        return {
            "origin": origin,
            "destination": destination,
            "distance_km": distance_km,
            "distance_source": source,
            "distance_note": note,
            "map": map_data,
        }

    def _fetch_osrm_route(self, origin: dict, destination: dict, mode_key: str) -> dict:
        profile = self.PROFILE_BY_MODE[mode_key]
        response = self.session.get(
            (
                f"https://router.project-osrm.org/route/v1/{profile}/"
                f"{origin['lon']},{origin['lat']};{destination['lon']},{destination['lat']}"
            ),
            params={"overview": "full", "geometries": "geojson"},
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()

        routes = payload.get("routes", [])
        if not routes:
            raise MapServiceError("No route returned by OSRM.")

        route = routes[0]
        geometry = route.get("geometry", {})
        coordinates = geometry.get("coordinates", [])

        return {
            "distance_km": route["distance"] / 1000,
            "path": [
                [lat, lon]
                for lon, lat in coordinates
            ] if coordinates else [],
        }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)

    delta_lat = lat2_rad - lat1_rad
    delta_lon = lon2_rad - lon1_rad

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_km * c


def lookup_curated_location(location_query: str) -> dict | None:
    normalized_query = " ".join(location_query.lower().replace(",", " ").split())
    match = CURATED_LOCATIONS.get(normalized_query)
    if not match:
        return None

    return {
        "query": location_query,
        "display_name": match["display_name"],
        "lat": match["lat"],
        "lon": match["lon"],
        "source": "Curated demo fallback",
    }


def build_point(location: dict) -> dict:
    return {
        "label": location["display_name"],
        "lat": location["lat"],
        "lon": location["lon"],
    }


def build_photon_display_name(properties: dict, fallback: str) -> str:
    parts = []
    for key in ("name", "street", "city", "county", "state", "country"):
        value = properties.get(key)
        if value and value not in parts:
            parts.append(value)

    return ", ".join(parts) if parts else fallback


def build_straight_line_path(origin: dict, destination: dict) -> list[list[float]]:
    return [
        [origin["lat"], origin["lon"]],
        [destination["lat"], destination["lon"]],
    ]

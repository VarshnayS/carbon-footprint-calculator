# Carbon Footprint Calculator

A compact Flask app for estimating the carbon impact of a trip. Enter an origin, destination, and transport mode to see distance, estimated emissions, petrol-car comparison, eco score, and a route preview.

## Demo Flow

1. Open the calculator.
2. Pick a quick route or enter two places.
3. Choose a transport mode.
4. Calculate the trip impact.
5. Sign in only if you want recent trips saved locally.

## Features

- Carbon estimate in `kg CO2e`
- Walking, cycling, train, bus, electric car, petrol car, diesel car, and plane modes
- Savings comparison against a petrol-car baseline
- Eco score for quick comparison
- Leaflet route preview with OSRM geometry where available
- Straight-line fallback when routed geometry is unavailable
- Optional local JSON-backed accounts for saved trips
- Responsive app-style interface
- Pytest coverage for core routes, carbon logic, and map fallback behavior

## Project Notes

- [Recruiter brief](docs/recruiter-brief.md)
- [Personal website integration checklist](docs/website-integration.md)

## Model Notes

The calculator uses a lightweight emissions-factor model in `kg CO2e per passenger-km`.

- Place names are resolved with OpenStreetMap Nominatim, then Photon if Nominatim is unavailable.
- Walking, cycling, and road-based modes use OSRM route distance when possible.
- Train and plane trips use a straight-line estimate with a mode-specific distance multiplier.
- Every result is compared against the same trip by petrol car.
- The eco score is interpretive and intended for comparison inside this app.

This is not a formal climate accounting tool.

## Tech Stack

- Python
- Flask
- Jinja2
- Requests
- Leaflet
- OpenStreetMap Nominatim
- Photon geocoder
- OSRM routing
- Pytest

## Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 server.py
```

The app runs at `http://127.0.0.1:5000`.

Set a descriptive `NOMINATIM_USER_AGENT` in `.env` before using the live APIs heavily.

## Testing

```bash
./.venv/bin/python -m pytest
```

## Project Structure

```text
.
├── app
│   ├── __init__.py
│   ├── config.py
│   ├── routes.py
│   ├── services
│   │   ├── carbon.py
│   │   ├── maps.py
│   │   └── storage.py
│   ├── static
│   │   ├── css/styles.css
│   │   ├── img/logo.svg
│   │   └── js/app.js
│   └── templates
│       ├── base.html
│       ├── dashboard.html
│       ├── home.html
│       ├── methodology.html
│       ├── login.html
│       ├── register.html
│       └── partials
├── data/users.json
├── docs/screenshots
├── server.py
└── tests
```

## Screenshots

Current screenshot placeholders live in:

- [docs/screenshots/home-placeholder.svg](/Users/varshnaysinha/Downloads/Login/docs/screenshots/home-placeholder.svg:1)
- [docs/screenshots/dashboard-placeholder.svg](/Users/varshnaysinha/Downloads/Login/docs/screenshots/dashboard-placeholder.svg:1)

Recommended captures:

1. Calculator empty state.
2. Completed trip result with map.
3. Saved trips dashboard.

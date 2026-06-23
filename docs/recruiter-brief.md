# Recruiter Brief

## Project Summary

Carbon Footprint Calculator is a Flask web app that estimates trip emissions from an origin, destination, and transport mode. It combines geocoding, routing, fallback handling, carbon calculations, local account storage, and a responsive app-style interface.

## Technologies In Use

- Python 3.13
- Flask
- Jinja2 templates
- HTML5
- CSS3
- Vanilla JavaScript
- Leaflet.js for map rendering
- OpenStreetMap Nominatim for primary geocoding
- Photon geocoder as a fallback geocoding provider
- OSRM public routing service for route distances and route geometry
- Requests for outbound API calls
- python-dotenv for local environment variables
- Werkzeug password hashing for local demo accounts
- Local JSON file storage for saved trips
- Pytest for automated tests
- Git and GitHub for source control

## Architecture

- `app/routes.py` handles page routes, form submission, auth flow, and result storage.
- `app/services/carbon.py` contains transport mode emissions factors, petrol-car comparison, and eco score logic.
- `app/services/maps.py` resolves locations, requests route distances, builds map paths, and handles API fallbacks.
- `app/services/storage.py` manages local JSON-backed accounts and saved journeys.
- `app/templates/` contains Jinja templates for the calculator, dashboard, auth, and model notes.
- `app/static/` contains the app styling, logo, and client-side interactions.
- `tests/` covers calculation logic, map fallback behavior, and core route flows.

## API And Data Flow

1. User submits origin, destination, and transport mode.
2. The app geocodes both places with Nominatim.
3. If Nominatim is blocked or unavailable, the app tries Photon.
4. If both geocoders fail, a small curated local fallback covers common demo routes.
5. For road, walking, and cycling modes, OSRM provides route distance and geometry.
6. For train and plane, the app uses straight-line distance with a mode-specific multiplier.
7. Emissions are calculated from distance and mode factor.
8. The result is rendered with emissions, distance, petrol-car comparison, eco score, and map preview.

## What A Recruiter May Ask

- Why Flask was chosen for the project scope.
- How third-party API failures are handled.
- Why Nominatim, Photon, and OSRM are used.
- What the app does when route geometry is unavailable.
- How the carbon model works and what its limitations are.
- How local auth is stored and why it is demo-grade.
- What would change for production persistence.
- How the app is tested.
- How the frontend was simplified from a website aesthetic into an app-style tool.
- How this could be deployed and embedded into a portfolio site.

## Current Limitations

- Carbon factors are simplified and should not be treated as formal climate accounting.
- Public geocoding and routing services may rate-limit requests.
- Local JSON storage is suitable for a portfolio demo, not multi-user production.
- Train and plane routes are estimated rather than based on timetable or aviation data.

## Production Improvements

- Move saved trips from local JSON to SQLite or Postgres.
- Add proper production auth or remove accounts entirely for a public calculator.
- Add rate limiting and request caching for geocoding/routing.
- Add location autocomplete.
- Add deployment monitoring and error logging.
- Add cited emissions-factor sources in the UI or docs.

# Personal Website Integration Checklist

## Fastest Integration

Deploy this Flask app as its own small web service, then link to it from your personal website as a featured project.

This is the cleanest path because the calculator depends on server-side Python, outbound geocoding requests, routing requests, and local/server-side configuration.

## What You Need

- GitHub repository for this project.
- A production host that supports Python web apps, such as Render, Railway, Fly.io, PythonAnywhere, or a VPS.
- Public app URL, for example `https://carbon-calculator.example.com`.
- Personal website project updated with a project card, live demo link, GitHub link, and screenshots.
- Environment variables configured on the host:
  - `SECRET_KEY`
  - `NOMINATIM_USER_AGENT`
  - `REQUEST_TIMEOUT_SECONDS`
  - `USERS_DATA_FILE`
- Production start command, usually a WSGI server command such as `gunicorn server:app`.
- Runtime data strategy:
  - Keep local JSON only for a private demo.
  - Use SQLite or Postgres if users will create accounts publicly.
- A privacy decision:
  - Remove account creation for a public portfolio demo, or clearly label local demo accounts.
  - Do not publish `data/users.json`.
- Screenshots or a short screen recording for the personal website.
- Optional custom domain or subdomain.

## Recommended Website Section

Add this project as a compact case-study card:

- Title: Carbon Footprint Calculator
- One-line description: App-style Flask calculator for estimating journey emissions from real place names and route data.
- Tech tags: Flask, Python, Jinja, JavaScript, Leaflet, OpenStreetMap, OSRM, Pytest
- Links: Live Demo, GitHub, Model Notes
- Visual: screenshot of the calculator result state with map

## Efficient Embed Options

- Best: normal project card linking to the deployed calculator.
- Acceptable: iframe embed if your website layout supports it.
- Avoid: copying the Flask app into a static website, because the server-side geocoding and routing flow will not run there.

## Deployment Notes

Before deployment:

1. Make sure `.env` is not committed.
2. Make sure `data/users.json` is not committed.
3. Install production dependencies on the host.
4. Set environment variables in the host dashboard.
5. Run tests with `python -m pytest`.
6. Start the app with a production WSGI server.
7. Add the deployed URL to your personal website.

## Recruiter Talking Points

- The project demonstrates API integration under failure conditions.
- The geocoder has layered fallbacks, so the calculator is not limited to demo routes.
- The app separates routing, carbon calculation, storage, and template concerns.
- The UI was intentionally reduced from explanatory website copy into a focused app workflow.
- Tests cover both service logic and route rendering.

from datetime import UTC, datetime

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.services.carbon import calculate_trip_impact, get_transport_options
from app.services.maps import MapService, MapServiceError
from app.services.storage import UserStore

bp = Blueprint("main", __name__)

DEMO_EXAMPLES = [
    {"label": "Warwick to Birmingham", "origin": "Warwick", "destination": "Birmingham", "mode": "train"},
    {"label": "London to Manchester", "origin": "London", "destination": "Manchester", "mode": "train"},
    {"label": "Coventry to London", "origin": "Coventry", "destination": "London", "mode": "train"},
]


def get_user_store() -> UserStore:
    return UserStore(current_app.config["USERS_DATA_FILE"])


def get_map_service() -> MapService:
    return MapService(
        current_app.config["NOMINATIM_USER_AGENT"],
        current_app.config["REQUEST_TIMEOUT_SECONDS"],
    )


def get_current_user() -> dict | None:
    username = session.get("username")
    if not username:
        return None
    return get_user_store().get_user(username)


def default_form_data() -> dict:
    return {"mode": "train", "origin": "", "destination": ""}


def validate_auth_form(username: str, password: str) -> str | None:
    if len(username.strip()) < 3:
        return "Username must be at least 3 characters."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    return None


def run_calculation(form_data: dict) -> tuple[dict | None, str | None]:
    if not form_data["origin"].strip() or not form_data["destination"].strip():
        return None, "Origin and destination are required."

    if form_data["origin"].strip().lower() == form_data["destination"].strip().lower():
        return None, "Choose two different places to compare a trip."

    try:
        trip = get_map_service().resolve_trip(
            form_data["origin"].strip(),
            form_data["destination"].strip(),
            form_data["mode"],
        )
        impact = calculate_trip_impact(form_data["mode"], trip["distance_km"])
    except ValueError as exc:
        return None, str(exc)
    except MapServiceError as exc:
        return None, str(exc)
    except Exception:
        return None, "The map service is unavailable right now. Please try again in a moment."

    result = {
        "mode_label": impact["mode"].label,
        "origin_label": trip["origin"]["display_name"],
        "destination_label": trip["destination"]["display_name"],
        "distance_km": impact["distance_km"],
        "distance_miles": impact["distance_miles"],
        "distance_source": trip["distance_source"],
        "distance_note": trip["distance_note"],
        "emissions_kg": impact["emissions_kg"],
        "petrol_baseline_kg": impact["petrol_baseline_kg"],
        "savings_vs_petrol_kg": impact["savings_vs_petrol_kg"],
        "eco_score": impact["eco_score"],
        "impact_band": impact["impact_band"],
        "journey_note": impact["mode"].journey_note,
        "calculated_at": datetime.now(UTC).strftime("%d %b %Y, %H:%M UTC"),
        "map": trip.get("map"),
    }
    return result, None


def maybe_store_result(result: dict, form_data: dict) -> None:
    user = get_current_user()
    if not user:
        return

    journey_record = {
        "origin": result["origin_label"],
        "destination": result["destination_label"],
        "mode": result["mode_label"],
        "distance_km": result["distance_km"],
        "emissions_kg": result["emissions_kg"],
        "savings_vs_petrol_kg": result["savings_vs_petrol_kg"],
        "eco_score": result["eco_score"],
        "impact_band": result["impact_band"],
        "distance_source": result["distance_source"],
        "submitted_mode": form_data["mode"],
        "created_at": result["calculated_at"],
    }
    get_user_store().record_journey(user["username"], journey_record)


@bp.context_processor
def inject_template_globals() -> dict:
    return {
        "transport_options": get_transport_options(),
        "current_user": get_current_user(),
        "current_year": datetime.now().year,
        "demo_examples": DEMO_EXAMPLES,
    }


@bp.route("/", methods=["GET"])
def home():
    return render_template("home.html", form_data=default_form_data(), result=None, error=None)


@bp.route("/methodology", methods=["GET"])
def methodology():
    return render_template("methodology.html")


@bp.route("/calculate", methods=["POST"])
def calculate():
    form_data = {
        "mode": request.form.get("mode", "train"),
        "origin": request.form.get("origin", "").strip(),
        "destination": request.form.get("destination", "").strip(),
    }
    result, error = run_calculation(form_data)

    if result:
        maybe_store_result(result, form_data)

    return render_template("home.html", form_data=form_data, result=result, error=error)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if get_user_store().authenticate(username, password):
            session["username"] = username.strip().lower()
            flash("Signed in successfully.", "success")
            return redirect(url_for("main.dashboard"))

        flash("Invalid username or password.", "error")

    return render_template("login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        validation_error = validate_auth_form(username, password)
        if validation_error:
            flash(validation_error, "error")
        elif password != confirm_password:
            flash("Passwords do not match.", "error")
        else:
            try:
                get_user_store().create_user(username, password)
            except ValueError as exc:
                flash(str(exc), "error")
            else:
                session["username"] = username.strip().lower()
                flash("Account created. Your journey history will now be saved locally.", "success")
                return redirect(url_for("main.dashboard"))

    return render_template("register.html")


@bp.route("/dashboard", methods=["GET"])
def dashboard():
    user = get_current_user()
    if not user:
        flash("Sign in to view your saved trips.", "error")
        return redirect(url_for("main.login"))

    summary = get_user_store().build_dashboard_summary(user["username"])
    return render_template(
        "dashboard.html",
        form_data=default_form_data(),
        result=None,
        error=None,
        summary=summary,
    )


@bp.route("/dashboard/calculate", methods=["POST"])
def dashboard_calculate():
    user = get_current_user()
    if not user:
        flash("Sign in to save calculations.", "error")
        return redirect(url_for("main.login"))

    form_data = {
        "mode": request.form.get("mode", "train"),
        "origin": request.form.get("origin", "").strip(),
        "destination": request.form.get("destination", "").strip(),
    }
    result, error = run_calculation(form_data)
    if result:
        maybe_store_result(result, form_data)

    summary = get_user_store().build_dashboard_summary(user["username"])
    return render_template(
        "dashboard.html",
        form_data=form_data,
        result=result,
        error=error,
        summary=summary,
    )


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.home"))

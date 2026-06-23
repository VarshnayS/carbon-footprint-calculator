import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from werkzeug.security import check_password_hash, generate_password_hash


class UserStore:
    def __init__(self, data_file: Path) -> None:
        self.data_file = Path(data_file)
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file()

    def _ensure_file(self) -> None:
        if self.data_file.exists():
            return
        self._write_data({"users": {}})

    def _read_data(self) -> dict:
        self._ensure_file()
        with self.data_file.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _write_data(self, payload: dict) -> None:
        with NamedTemporaryFile("w", delete=False, dir=self.data_file.parent, encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            temp_path = Path(handle.name)
        temp_path.replace(self.data_file)

    def create_user(self, username: str, password: str) -> None:
        data = self._read_data()
        normalized_username = username.strip().lower()

        if normalized_username in data["users"]:
            raise ValueError("That username is already taken.")

        data["users"][normalized_username] = {
            "username": normalized_username,
            "password_hash": generate_password_hash(password),
            "created_at": datetime.now(UTC).isoformat(),
            "journeys": [],
        }
        self._write_data(data)

    def authenticate(self, username: str, password: str) -> bool:
        user = self.get_user(username)
        if not user:
            return False
        return check_password_hash(user["password_hash"], password)

    def get_user(self, username: str) -> dict | None:
        data = self._read_data()
        return data["users"].get(username.strip().lower())

    def record_journey(self, username: str, journey: dict) -> None:
        data = self._read_data()
        normalized_username = username.strip().lower()
        user = data["users"].get(normalized_username)

        if not user:
            raise ValueError("User not found.")

        user["journeys"].insert(0, journey)
        user["journeys"] = user["journeys"][:10]
        self._write_data(data)

    def build_dashboard_summary(self, username: str) -> dict:
        user = self.get_user(username)
        if not user:
            raise ValueError("User not found.")

        journeys = user.get("journeys", [])
        total_emissions = round(sum(item["emissions_kg"] for item in journeys), 2)
        total_savings = round(sum(item["savings_vs_petrol_kg"] for item in journeys), 2)
        average_score = round(
            sum(item["eco_score"] for item in journeys) / len(journeys),
            1,
        ) if journeys else 0

        return {
            "username": user["username"],
            "trip_count": len(journeys),
            "total_emissions_kg": total_emissions,
            "total_savings_vs_petrol_kg": total_savings,
            "average_score": average_score,
            "recent_journeys": journeys[:5],
        }

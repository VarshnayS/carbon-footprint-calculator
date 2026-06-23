from dataclasses import dataclass


@dataclass(frozen=True)
class TransportMode:
    key: str
    label: str
    emission_factor_kg_per_km: float
    score_bonus: int
    journey_note: str


TRANSPORT_MODES = {
    "walking": TransportMode(
        key="walking",
        label="Walking",
        emission_factor_kg_per_km=0.0,
        score_bonus=10,
        journey_note="Best for short trips and daily routines.",
    ),
    "cycling": TransportMode(
        key="cycling",
        label="Cycling",
        emission_factor_kg_per_km=0.0,
        score_bonus=8,
        journey_note="Low-impact travel with strong health benefits.",
    ),
    "train": TransportMode(
        key="train",
        label="Train",
        emission_factor_kg_per_km=0.041,
        score_bonus=6,
        journey_note="Efficient for longer intercity travel.",
    ),
    "electric_car": TransportMode(
        key="electric_car",
        label="Electric car",
        emission_factor_kg_per_km=0.053,
        score_bonus=4,
        journey_note="Cleaner than petrol or diesel, especially on greener grids.",
    ),
    "bus": TransportMode(
        key="bus",
        label="Bus",
        emission_factor_kg_per_km=0.105,
        score_bonus=2,
        journey_note="Shared travel usually beats solo driving.",
    ),
    "petrol_car": TransportMode(
        key="petrol_car",
        label="Petrol car",
        emission_factor_kg_per_km=0.192,
        score_bonus=-5,
        journey_note="Used as the baseline for comparison in this app.",
    ),
    "diesel_car": TransportMode(
        key="diesel_car",
        label="Diesel car",
        emission_factor_kg_per_km=0.171,
        score_bonus=-4,
        journey_note="Slightly lower CO2 than petrol in this model, but still high-impact.",
    ),
    "plane": TransportMode(
        key="plane",
        label="Plane",
        emission_factor_kg_per_km=0.255,
        score_bonus=-12,
        journey_note="Highest impact in this prototype model.",
    ),
}

PETROL_BASELINE_FACTOR = TRANSPORT_MODES["petrol_car"].emission_factor_kg_per_km


def get_transport_mode(mode_key: str) -> TransportMode:
    try:
        return TRANSPORT_MODES[mode_key]
    except KeyError as exc:
        raise ValueError("Unsupported transport mode.") from exc


def calculate_trip_impact(mode_key: str, distance_km: float) -> dict:
    if distance_km <= 0:
        raise ValueError("Distance must be greater than zero.")

    mode = get_transport_mode(mode_key)
    emissions_kg = round(distance_km * mode.emission_factor_kg_per_km, 2)
    petrol_baseline_kg = round(distance_km * PETROL_BASELINE_FACTOR, 2)
    savings_vs_petrol_kg = round(petrol_baseline_kg - emissions_kg, 2)

    relative_impact = 0 if petrol_baseline_kg == 0 else emissions_kg / petrol_baseline_kg
    eco_score = round(max(0, min(100, 100 - (relative_impact * 55) + mode.score_bonus)))

    if eco_score >= 85:
        impact_band = "Excellent"
    elif eco_score >= 65:
        impact_band = "Strong"
    elif eco_score >= 45:
        impact_band = "Moderate"
    else:
        impact_band = "High impact"

    return {
        "mode": mode,
        "distance_km": round(distance_km, 2),
        "distance_miles": round(distance_km * 0.621371, 2),
        "emissions_kg": emissions_kg,
        "petrol_baseline_kg": petrol_baseline_kg,
        "savings_vs_petrol_kg": savings_vs_petrol_kg,
        "eco_score": eco_score,
        "impact_band": impact_band,
    }


def get_transport_options() -> list[TransportMode]:
    return list(TRANSPORT_MODES.values())

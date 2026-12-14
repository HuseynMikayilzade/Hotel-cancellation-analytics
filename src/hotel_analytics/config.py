"""Project-wide constants: paths, random seed, modelling choices, palette and fonts."""

from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
RAW_CSV = DATA_RAW / "hotel_bookings.csv"
CLEAN_PARQUET = DATA_PROCESSED / "bookings_clean.parquet"

REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"          # titled figures for README / notebook
DECK_FIGURES = FIGURES / "deck"        # untitled figures sized for slide boxes
METRICS_JSON = REPORTS / "metrics.json"
CLEANING_LOG_JSON = REPORTS / "cleaning_log.json"

PRESENTATION = ROOT / "presentation"
DECK_OUTPUT = PRESENTATION / "output"
DECK_PPTX = DECK_OUTPUT / "Bos-otagin-qiymeti.pptx"
DECK_PDF = DECK_OUTPUT / "Bos-otagin-qiymeti.pdf"

REPO_URL = "https://github.com/HuseynMikayilzade/Hotel-cancellation-analytics"

# --------------------------------------------------------------------------- reproducibility
RANDOM_SEED = 42

# --------------------------------------------------------------------------- cleaning thresholds
ADR_OUTLIER_THRESHOLD = 1_000.0      # EUR per night; the only value above is 5 400 (next: 510)
MAX_CHILDREN_OR_BABIES = 8           # 9-10 children/babies in a single room is a data-entry error

# --------------------------------------------------------------------------- modelling
TARGET = "is_canceled"
TEST_START_DATE = "2017-05-01"       # time-based split: train < date <= test (May-Aug 2017)
RANDOM_TEST_SIZE = 0.20
TOP_AGENTS = 10                      # agent IDs kept as categories (learned on train only)
TOP_COUNTRIES = 15
POLICY_TARGET_SHARE = 0.20           # operating point of the capture curve

# Columns that encode or follow the outcome -> never used as model inputs.
LEAKAGE_COLUMNS = ["reservation_status", "reservation_status_date"]
POST_BOOKING_COLUMNS = [
    "assigned_room_type",            # assigned at check-in
    "room_type_changed",             # derived from assigned_room_type
    "booking_changes",               # keeps changing until arrival / cancellation
    "required_car_parking_spaces",   # recorded at arrival (0% cancellations when > 0)
]

NUMERIC_FEATURES = [
    "lead_time",
    "arrival_date_week_number",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "children",
    "babies",
    "is_repeated_guest",
    "previous_cancellations",
    "previous_bookings_not_canceled",
    "days_in_waiting_list",
    "adr",
    "total_of_special_requests",
    "has_agent",
    "has_company",
]
CATEGORICAL_FEATURES = [
    "hotel",
    "arrival_date_month",
    "meal",
    "country",
    "market_segment",
    "distribution_channel",
    "reserved_room_type",
    "deposit_type",
    "customer_type",
    "agent_id",
]

# --------------------------------------------------------------------------- design system
PALETTE = {
    "paper": "#F3EEE4",
    "ink": "#17161A",
    "lost": "#C2452D",      # canceled / lost - burnt vermilion
    "kept": "#2E4F43",      # kept / arrived - deep forest green
    "brass": "#A8834A",     # detail / highlight
    "stone": "#8C857A",     # neutral, secondary text
    "sand": "#D9D1C3",      # neutral, hairlines and light fills
}

# Verified with fontTools against C:\Windows\Fonts (see scripts/check_fonts.py).
FONT_SERIF = "Palatino Linotype"     # headlines, hero numbers
FONT_SANS = "Segoe UI"               # body text
FONT_SANS_SEMIBOLD = "Segoe UI Semibold"
FONT_MONO = "Consolas"               # small data labels

FONT_FILES = {
    FONT_SERIF: ["pala.ttf", "palab.ttf", "palai.ttf", "palabi.ttf"],
    FONT_SANS: ["segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf"],
    FONT_SANS_SEMIBOLD: ["seguisb.ttf"],
    FONT_MONO: ["consola.ttf", "consolab.ttf"],
}
REQUIRED_GLYPHS = "əƏğĞıİöÖüÜçÇşŞ№º€"

FIG_DPI = 300

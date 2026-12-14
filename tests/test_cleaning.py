import numpy as np
import pandas as pd
import pytest

from hotel_analytics import cleaning
from hotel_analytics.features import build_features


def make_df(n=6, **overrides):
    base = {
        "hotel": ["City Hotel"] * n,
        "is_canceled": [0, 1] * (n // 2),
        "lead_time": list(range(n)),
        "arrival_date_year": [2016] * n,
        "arrival_date_month": ["July"] * n,
        "arrival_date_week_number": [27] * n,
        "arrival_date_day_of_month": list(range(1, n + 1)),
        "stays_in_weekend_nights": [1] * n,
        "stays_in_week_nights": [2] * n,
        "adults": [2] * n,
        "children": [0.0] * n,
        "babies": [0] * n,
        "meal": ["BB"] * n,
        "country": ["PRT"] * n,
        "market_segment": ["Online TA"] * n,
        "distribution_channel": ["TA/TO"] * n,
        "is_repeated_guest": [0] * n,
        "previous_cancellations": [0] * n,
        "previous_bookings_not_canceled": [0] * n,
        "reserved_room_type": ["A"] * n,
        "assigned_room_type": ["A"] * n,
        "booking_changes": [0] * n,
        "deposit_type": ["No Deposit"] * n,
        "agent": [9.0] * n,
        "company": [np.nan] * n,
        "days_in_waiting_list": [0] * n,
        "customer_type": ["Transient"] * n,
        "adr": [100.0] * n,
        "required_car_parking_spaces": [0] * n,
        "total_of_special_requests": [0] * n,
        "reservation_status": ["Check-Out"] * n,
        "reservation_status_date": ["2016-07-05"] * n,
    }
    base.update(overrides)
    return pd.DataFrame(base)


def test_missing_value_report_counts_and_share():
    df = make_df(company=[np.nan, 1.0, np.nan, np.nan, 2.0, np.nan])
    report = cleaning.missing_value_report(df)
    assert report == [{"column": "company", "missing": 4, "missing_pct": pytest.approx(4 / 6)}]


def test_flag_company_creates_flag_and_drops_id():
    df = make_df(company=[np.nan, 40.0, np.nan, np.nan, np.nan, np.nan])
    out, rec = cleaning.flag_company(df)
    assert "company" not in out.columns
    assert out["has_company"].tolist() == [0, 1, 0, 0, 0, 0]
    assert rec["cells_affected"] == 5


def test_flag_agent_keeps_id_as_category_with_none():
    df = make_df(agent=[9.0, np.nan, 240.0, np.nan, 9.0, 9.0])
    out, rec = cleaning.flag_agent(df)
    assert "agent" not in out.columns
    assert out["has_agent"].tolist() == [1, 0, 1, 0, 1, 1]
    assert out["agent_id"].tolist() == ["9", "none", "240", "none", "9", "9"]
    assert rec["cells_affected"] == 2


def test_fill_country_and_children():
    df = make_df(country=["PRT", None, "GBR", None, "ESP", "PRT"],
                 children=[0.0, np.nan, 1.0, 0.0, 0.0, 2.0])
    out, rec = cleaning.fill_country_unknown(df)
    assert out["country"].tolist().count("Unknown") == 2 and rec["cells_affected"] == 2
    out, rec = cleaning.fill_children_zero(out)
    assert out["children"].tolist() == [0, 0, 1, 0, 0, 2]
    assert out["children"].dtype == "int64"


def test_merge_meal_undefined():
    out, rec = cleaning.merge_meal_undefined(make_df(meal=["BB", "Undefined", "SC", "HB", "Undefined", "FB"]))
    assert out["meal"].tolist() == ["BB", "SC", "SC", "HB", "SC", "FB"]
    assert rec["cells_affected"] == 2


def test_drop_undefined_channel():
    df = make_df(market_segment=["Undefined", "Direct", "Direct", "Direct", "Direct", "Direct"],
                 distribution_channel=["TA/TO", "Undefined", "TA/TO", "TA/TO", "TA/TO", "TA/TO"])
    out, rec = cleaning.drop_undefined_channel(df)
    assert len(out) == 4 and rec["rows_removed"] == 2


def test_drop_zero_guests_counts_children_nan_as_zero():
    df = make_df(adults=[0, 2, 0, 2, 2, 2], children=[0.0, 0.0, np.nan, 0.0, 0.0, 0.0],
                 babies=[0, 0, 1, 0, 0, 0])
    out, rec = cleaning.drop_zero_guests(df)
    assert rec["rows_removed"] == 1
    assert 0 not in out.index


def test_drop_negative_and_outlier_adr():
    df = make_df(adr=[-6.38, 100.0, 5400.0, 510.0, 0.0, 80.0])
    out, rec = cleaning.drop_negative_adr(df)
    assert rec["rows_removed"] == 1
    out, rec = cleaning.drop_adr_outliers(out, threshold=1000)
    assert rec["rows_removed"] == 1
    assert rec["details"]["removed_values"] == [5400.0]
    assert rec["details"]["next_highest"] == 510.0


def test_drop_implausible_children():
    out, rec = cleaning.drop_implausible_children(make_df(children=[10.0, 0, 0, 0, 0, 0],
                                                          babies=[0, 9, 0, 0, 0, 0]), limit=8)
    assert rec["rows_removed"] == 2


def test_review_steps_keep_all_rows():
    df = make_df()
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    out, rec = cleaning.review_duplicates(df)
    assert len(out) == len(df) and rec["details"]["n_duplicates"] == 1
    df.loc[0, ["stays_in_weekend_nights", "stays_in_week_nights", "adr"]] = [0, 0, 0.0]
    out, rec = cleaning.review_zero_night_stays(df)
    assert len(out) == len(df) and rec["details"]["n_rows"] == 1


def test_build_features():
    out = build_features(make_df(assigned_room_type=["A", "D", "A", "A", "A", "A"], children=[0, 1, 0, 0, 0, 0]))
    assert out["total_nights"].eq(3).all()
    assert out.loc[1, "total_guests"] == 3
    assert out["room_type_changed"].tolist() == [0, 1, 0, 0, 0, 0]
    assert out["booking_revenue"].eq(300.0).all()
    assert out.loc[0, "arrival_date"] == pd.Timestamp("2016-07-01")


def test_clean_removes_leakage_and_logs_every_step():
    out, log = cleaning.clean(make_df())
    for col in ("reservation_status", "reservation_status_date", "company", "agent"):
        assert col not in out.columns
    assert len(log["steps"]) == len(cleaning.STEPS)
    assert log["rows_before"] == log["rows_after"] == 6
    assert out.isna().sum().sum() == 0

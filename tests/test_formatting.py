import pytest

from hotel_analytics.formatting import (
    NBSP, fmt_eur, fmt_eur_words, fmt_float, fmt_int, fmt_pct, month_az, ordinal, suffix,
    year_range,
)


def test_fmt_int_uses_non_breaking_space():
    assert fmt_int(119390) == f"119{NBSP}390"
    assert fmt_int(4_250_000) == f"4{NBSP}250{NBSP}000"
    assert fmt_int(999) == "999"


def test_fmt_float_comma_decimal():
    assert fmt_float(0.8712, 2) == "0,87"
    assert fmt_float(0.5, 1) == "0,5"
    assert fmt_float(1234.5, 2) == f"1{NBSP}234,50"


@pytest.mark.parametrize("ratio, decimals, expected", [
    (0.3704, 1, "37,0%"), (0.371, 1, "37,1%"), (0.3704, 0, "37%"), (1.0, 0, "100%"),
])
def test_fmt_pct(ratio, decimals, expected):
    assert fmt_pct(ratio, decimals) == expected


def test_fmt_eur():
    assert fmt_eur(4_250_000) == f"4,25{NBSP}mln{NBSP}€"
    assert fmt_eur(4250) == f"€4{NBSP}250"
    assert fmt_eur_words(4_250_000) == "4,25 milyon avro"


def test_month_az():
    assert month_az(1) == "yanvar"
    assert month_az("August") == "avqust"
    assert month_az(9, capitalize=True) == "Sentyabr"


@pytest.mark.parametrize("n, expected", [
    (1, "1-ci"), (2, "2-ci"), (3, "3-cü"), (4, "4-cü"), (6, "6-cı"), (9, "9-cu"),
    (10, "10-cu"), (40, "40-cı"), (100, "100-cü"), (1000, "1000-ci"), (2017, "2017-ci"),
    (2016, "2016-cı"), (2015, "2015-ci"),
])
def test_ordinal(n, expected):
    assert ordinal(n) == expected


def test_year_range():
    assert year_range(2015, 2017) == "2015-2017-ci illər"


@pytest.mark.parametrize("token, case, expected", [
    ("20%", "poss", "20%-i"),        # iyirmi faiz -> faizi
    ("37%", "acc", "37%-i"),
    ("ROC-AUC", "acc", "ROC-AUC-ni"),  # ...si -> ni
    ("XGBoost", "gen", "XGBoost-un"),
    ("2016", "loc", "2016-da"),      # altı -> da
    ("2017", "loc", "2017-də"),      # yeddi -> də
    ("2017", "abl", "2017-dən"),
    ("119 390", "acc", "119 390-ı"),  # doxsan -> ı
    ("0,87", "dat", "0,87-yə"),      # səksən yeddi -> yə
    ("F1", "acc", "F1-i"),           # ef bir -> i
    ("20%", "poss_acc", "20%-ni"),   # ləğvlərin iyirmi faizini
    ("54%", "poss_dat", "54%-nə"),   # faizinə
    ("2016", "poss_loc", "2016-nda"),  # altısında -> ...nda
])
def test_suffix_vowel_harmony(token, case, expected):
    assert suffix(token, case) == expected


def test_suffix_tail_override():
    assert suffix("Random Forest", "gen", tail="forest") == "Random Forest-in"


def test_unknown_case_raises():
    with pytest.raises(ValueError):
        suffix("20%", "xyz")

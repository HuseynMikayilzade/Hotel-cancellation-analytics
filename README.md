# Boş otağın qiyməti

*The Price of an Empty Room: Predicting Hotel Booking Cancellations with Machine Learning*

More than a third of hotel bookings in the public Hotel Booking Demand dataset are canceled: 37.1% of
119,200 cleaned bookings, which is €16.72M of booked room revenue put at risk. This project
cleans the data with every decision logged, explores what drives cancellations, and trains three classifiers.
They are evaluated the way a hotel would use them: trained on the past and tested on the following months.
The project then turns the predictions into an economic decision rule. The best model (XGBoost) reaches
**ROC-AUC 0.870** on unseen months. Flagging the riskiest 20% of bookings catches **41.7%** of all
cancellations, and 84.7% of the flagged bookings really do cancel.

Everything (figures, numbers and the PowerPoint deck) is reproduced by one command.
Every number in this README and in the deck is read from [`reports/metrics.json`](reports/metrics.json).

**Deliverables:** [presentation (.pptx)](presentation/output/Bos-otagin-qiymeti.pptx) ·
[PDF backup](presentation/output/Bos-otagin-qiymeti.pdf) · [notebook](notebooks/analysis.ipynb)

---

## Problem

A canceled booking leaves an empty room that is hard to resell at short notice. It also distorts staffing,
purchasing and pricing plans. The research question is:

> Can we predict, at the moment a booking is made, whether it will be canceled, and what is that worth to the hotel?

## Dataset

| | |
|---|---|
| Source | Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets*. **Data in Brief, 22**, 41-49. [doi:10.1016/j.dib.2018.11.126](https://doi.org/10.1016/j.dib.2018.11.126) (also on [Kaggle](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)) |
| License | **CC BY 4.0**: redistribution is allowed with attribution, so the raw CSV is committed in [`data/raw/`](data/raw/hotel_bookings.csv) |
| Size | 119,390 bookings × 32 columns |
| Scope | 2 hotels in Portugal (City Hotel: 79,330 bookings, Resort Hotel: 40,060 bookings), arrivals July 2015 - August 2017 (26 months), guests from 177 countries |
| Target | `is_canceled` (1 = canceled) |

All of these facts were checked against the file itself (see `metrics.json → dataset`).

## Project structure

```
├── data/raw/hotel_bookings.csv      original data (CC BY 4.0)
├── data/processed/                  cleaned parquet (generated, git-ignored)
├── notebooks/analysis.ipynb         the story, top to bottom; calls src/
├── src/hotel_analytics/
│   ├── config.py                    paths, seed, thresholds, feature lists, palette, fonts
│   ├── data_loading.py              raw CSV / parquet I/O, dataset overview
│   ├── cleaning.py                  one small, logged, tested function per cleaning step
│   ├── features.py                  arrival_date, total_nights, total_guests, booking_revenue, ...
│   ├── eda.py                       summary statistics + one function per chart
│   ├── modeling.py                  pipelines, time-based / random split, tuning, importance
│   ├── economics.py                 revenue at risk, capture curve (policy simulation)
│   ├── plotting_style.py            shared matplotlib style matching the deck
│   ├── labels_az.py                 Azerbaijani chart vocabulary
│   └── formatting.py                Azerbaijani number / date / suffix formatting
├── presentation/
│   ├── build_deck.py                python-pptx layout engine (no template, no SmartArt)
│   ├── content_az.py                every slide text and speaker note in Azerbaijani
│   ├── glossary_az.md               term → Azerbaijani explanation (single source of truth)
│   ├── proofreading_notes.md        language edits and open questions
│   ├── render_preview.ps1           PowerPoint COM → PNG previews + PDF backup
│   └── output/                      Bos-otagin-qiymeti.pptx / .pdf
├── scripts/
│   ├── run_pipeline.py              raw → cleaned → figures → models → metrics.json → deck
│   ├── check_fonts.py               glyph coverage check (fontTools)
│   └── check_numbers.py             every number in deck + README must come from metrics.json
├── reports/
│   ├── metrics.json                 all numbers used anywhere
│   ├── cleaning_log.json            rows / cells affected by every cleaning step
│   └── figures/                     300 dpi PNGs (deck/ = slide-sized, untitled variants)
└── tests/                           pytest: cleaning + Azerbaijani formatting
```

## How to run (Windows, PowerShell)

Requires Python 3.11+ (developed on 3.14) and, for the PNG/PDF preview, Microsoft PowerPoint
(it falls back to LibreOffice if PowerPoint is missing).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .

python scripts/check_fonts.py                 # verify fonts render ə Ə ğ ı İ ö ü ç ş Nº €
python scripts/run_pipeline.py                # ~4 min: data → figures → models → metrics.json → .pptx
powershell -ExecutionPolicy Bypass -File presentation\render_preview.ps1   # PNG previews + PDF
python scripts/check_numbers.py               # every number in deck/README traceable to metrics.json
pytest -q                                     # cleaning + formatting tests

jupyter nbconvert --to notebook --execute --inplace notebooks/analysis.ipynb
```

A fixed random seed is used everywhere, so a rerun reproduces every figure, number and the deck.

## Data cleaning decisions

Every step is a function in [`cleaning.py`](src/hotel_analytics/cleaning.py) and is logged to
[`reports/cleaning_log.json`](reports/cleaning_log.json). 119,390 → 119,200 rows (190 removed).

| Issue | Found | Decision | Why |
|---|---|---|---|
| `company` missing | 112,593 cells (94.3%) | `has_company` flag, ID dropped | Missing means "no company booked it"; a fake ID would invent information |
| `agent` missing | 16,340 cells (13.7%) | `has_agent` flag + `agent_id` category (`none`); the model keeps the top 10 IDs learned on train, the rest become "other" | Missing means "no travel agent"; the 333 raw IDs are too many to one-hot encode |
| `country` missing | 488 cells | `"Unknown"` | Keeps the rows without guessing a nationality |
| `children` missing | 4 cells | 0 | The mode; 4 rows cannot bias anything |
| `meal == "Undefined"` | 1,169 cells | merged into `SC` | Same meaning per the dataset documentation |
| `Undefined` sales channel | 5 rows | dropped | No meaningful category |
| 0 adults + 0 children + 0 babies | 180 rows | dropped | Not a real stay |
| negative ADR | 1 row | dropped | A price cannot be negative |
| ADR outlier | 1 row (€5,400; next highest €510) | dropped (threshold €1,000) | Data-entry error |
| 9-10 children or babies in one room | 3 rows | dropped | Data-entry error |
| 0-night bookings | 645 rows | **kept** | Day-use / complimentary, ADR is 0 for all of them, so there is no revenue effect |
| Exact duplicates | 31,984 rows (26.8%) | **kept** | No booking ID exists; 72.0% of duplicated rows are group or tour-operator blocks, i.e. separate rooms booked together |
| **Leakage** `reservation_status`, `reservation_status_date` | | dropped | They *are* the outcome and its date |
| **Post-booking** `assigned_room_type`, `room_type_changed`, `booking_changes`, `required_car_parking_spaces` | | excluded from the model (kept for EDA) | Written at or near arrival. Bookings that requested parking cancel 0.0% of the time, a clear sign that the field is filled at check-in |

**Duplicate sensitivity.** If exact duplicates of the modelling table are removed (32,243 rows), the
cancellation rate falls to 27.3% and the time-split ROC-AUC of XGBoost to 0.828 (0.877 on a random split).
The conclusions do not change. Removing duplicates would understate how often group blocks are released.

## Key results

### What drives cancellations

* **Lead time**: 9.6% of bookings made within a week cancel, compared with 67.7% of those made more than a year ahead.
* **The Non Refund paradox**: 99.4% of non-refundable bookings are canceled. These are not ordinary
  guests: 97.2% are from Portugal, 62.9% are *Groups* and 34.3% *Offline TA/TO*, and the median lead time is
  183 days (57 for the rest). They are tour-operator room blocks released in bulk. The deposit type marks *who* booked, it does not
  *cause* the cancellation.
* **Seasonality**: the cancellation rate peaks in June (41.5%) and is lowest in January (30.5%).
* **Guest behaviour**: guests with at least one special request cancel far less (22.0% with one request
  compared with 47.8% with none). A single previous cancellation predicts another (94.4%).

![Lead time](reports/figures/lead_time.png)
![Deposit type](reports/figures/deposit.png)

### Models (time-based split: train on arrivals up to 2017-04-30, test on 2017-05-01 - 2017-08-31)

| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.847 | 0.808 | 0.785 | 0.550 | 0.647 |
| Random Forest | 0.858 | 0.815 | 0.807 | 0.564 | 0.664 |
| **XGBoost** (tuned: small randomized search, time-series CV on train only) | **0.870** | **0.824** | 0.800 | 0.580 | **0.672** |

A stratified random split gives higher scores (Random Forest 0.948, XGBoost 0.924). This is mostly because
identical rows land in both train and test. The time-based split is the honest estimate.
Accuracy is not reported as a headline metric: predicting "no cancellation" for every test booking
already scores 59.4%.

Top features by permutation importance on the test set (drop in ROC-AUC): guest country (0.097),
agent (0.070), deposit type (0.067), number of special requests (0.048), lead time (0.033).

![ROC curves](reports/figures/roc.png)

## Economic interpretation

* Booked room revenue of canceled bookings: **€16.72M** (39.2% of the €42.71M booked),
  of which €10.88M is at the City Hotel and €5.84M at the Resort Hotel.
* **Policy simulation (capture curve).** Rank the bookings of the test months by predicted probability
  and act only on the riskiest 20% (ask for a deposit, send a reminder, or plan controlled overbooking).
  That captures **41.7% of cancellations** and 35.2% of the revenue at risk, or €1.75M in the
  four test months. That is 2.1× better than random targeting.
* This is **revenue at risk that can be targeted**, not money saved: the effect of the measure itself is not observed.

![Capture curve](reports/figures/capture.png)

**Assumptions:** booking revenue = ADR × nights (no taxes, extras or cancellation fees); nominal EUR;
canceled revenue counts as *at risk* rather than lost, since rooms may be resold and deposits kept; duplicates
are separate rooms; the policy curve measures targeting, not the causal effect of an intervention.

## Limitations

* Two hotels in one country, 2015-2017: patterns may not transfer to other markets or to post-2020 travel.
* There is no booking ID, so duplicates cannot be resolved with certainty (see the sensitivity check above).
* `country` may be completed or corrected at check-in for guests who arrive. It is kept because it is
  normally known at booking, but it may carry a little post-booking information.
* The revenue calculation ignores extras, taxes, resale of canceled rooms and kept deposits.

## Presentation

The deck has 8 slides plus 3 backup slides. It is generated entirely by
[`build_deck.py`](presentation/build_deck.py) from `metrics.json` and the figures. The design is
editorial, in the style of hotel stationery: paper background, brass hairline frame, "Nº" key-tag slide
numbers, native tables and an Azerbaijani speaker note on every slide. All runs are tagged `az-Latn-AZ`.

**Fonts.** Only fonts that ship with Windows and Office are used: *Palatino Linotype* for headlines,
*Segoe UI* for body text and *Consolas* for data labels. `scripts/check_fonts.py` verified with fontTools
that each one contains ə Ə ğ Ğ ı İ ö Ö ü Ü ç Ç ş Ş № º €. Georgia and Sitka were rejected because they
lack ə/Ə. To use a non-system font later, embed it in PowerPoint
(*File → Options → Save → Embed fonts in the file*) before sharing the deck.

## Azərbaycanca qısa xülasə

Bu layihədə Portuqaliyadakı iki otelin 119 390 rezervasiyasını (2015-2017-ci illər) təhlil etdik.
Təmizləmədən sonra 119 200 rezervasiya qaldı. Onların 37,1%-i ləğv olunub və ləğv olunan
rezervasiyaların ümumi dəyəri 16,72 milyon avroya çatır: bu, risk altında olan gəlirdir. Məlumatların təmizlənməsində
hər qərarı əsaslandırdıq. Nəticəni əvvəlcədən göstərən sütunları (data leakage, məlumat sızması) modeldən
çıxardıq. Təkrarlanan qeydləri isə saxladıq, çünki rezervasiya nömrəsi yoxdur.

Üç model sınadıq. Zamana görə bölmədə (keçmişlə öyrədib, gələcək aylarla yoxlamaq) ən yaxşı nəticəni
XGBoost verdi: ROC-AUC 0,870. Ləğvi ən çox qonağın ölkəsi, agent və depozit növü müəyyən edir. Ən riskli
20% rezervasiyanı hədəfə almaqla ləğvlərin 42%-ni əvvəlcədən müəyyən etmək olur. Otelə tövsiyəmiz:
hər yeni rezervasiyaya risk balı vermək və tədbirləri (depozit, xatırlatma, ehtiyatlı overbooking)
yalnız ən riskli rezervasiyalara tətbiq etmək.

## License

Code: [MIT](LICENSE). Data: CC BY 4.0, © Antonio, de Almeida & Nunes (2019).

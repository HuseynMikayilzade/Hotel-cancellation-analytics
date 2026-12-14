"""ALL Azerbaijani slide text and speaker notes, in one place for proofreading.

Rules (see glossary_az.md and the language section of the brief):
* every number is taken from metrics.json / cleaning_log.json and formatted only through
  ``hotel_analytics.formatting`` (comma decimals, non-breaking thousands space, hyphenated suffixes);
* an English professional term gets its short Azerbaijani explanation in parentheses on first use;
* slides: short phrases; notes: spoken sentences, about 20-25 seconds each.

``**text**`` marks emphasis; build_deck.py renders it in the semibold face or the accent colour.
"""

from __future__ import annotations

from datetime import date

from hotel_analytics import labels_az as L
from hotel_analytics.formatting import (fmt_eur, fmt_eur_words, fmt_float, fmt_int, fmt_pct,
                                        month_az, ordinal, suffix, suffix_for, year_range)

AUTHOR = "Hüseyn Mikayılzadə"
DOC_TITLE = "Boş otağın qiyməti"
DOC_SUBJECT = "Hotel rezervasiyalarının ləğvinin maşın öyrənməsi (Machine Learning) ilə proqnozlaşdırılması"
DOC_KEYWORDS = "otel; rezervasiya; ləğv; maşın öyrənməsi; XGBoost; Portuqaliya"

SOURCE = ("Mənbə: Antonio, N., de Almeida, A., Nunes, L. (2019). Hotel booking demand datasets. "
          "Data in Brief, 22, 41-49  ·  Lisenziya: CC BY 4.0")

# How a feature is said in a sentence (lowercase, used in lists).
FEATURE_SPOKEN = {
    "country": "qonağın ölkəsi",
    "agent_id": "agent",
    "deposit_type": "depozit növü",
    "total_of_special_requests": "xüsusi istəklərin sayı",
    "lead_time": "lead time",
    "market_segment": "bazar seqmenti",
    "customer_type": "müştəri növü",
    "previous_bookings_not_canceled": "əvvəlki baş tutmuş rezervasiyalar",
    "previous_cancellations": "əvvəlki ləğvlər",
    "adr": "ADR",
    "arrival_date_week_number": "gəliş həftəsi",
    "hotel": "otelin növü",
}

DATA_DICTIONARY = [
    ("lead_time", "rezervasiyadan gəlişə qədər günlər"),
    ("arrival_date_month", "gəliş ayı"),
    ("arrival_date_week_number", "gəlişin il üzrə həftə nömrəsi"),
    ("stays_in_weekend_nights", "şənbə və bazar gecələrinin sayı"),
    ("stays_in_week_nights", "həftəiçi gecələrin sayı"),
    ("adults", "böyüklərin sayı"),
    ("children", "uşaqların sayı"),
    ("babies", "körpələrin sayı"),
    ("meal", "qidalanma paketi (BB, HB, FB, SC)"),
    ("adr", "orta gündəlik qiymət, avro"),
    ("total_of_special_requests", "xüsusi istəklərin sayı"),
    ("days_in_waiting_list", "gözləmə siyahısında keçən günlər"),
    ("is_repeated_guest", "qonaq əvvəllər də gəlibmi (1 / 0)"),
    ("previous_cancellations", "qonağın əvvəlki ləğvləri"),
    ("previous_bookings_not_canceled", "qonağın əvvəlki baş tutmuş rezervasiyaları"),
    ("hotel", "şəhər və ya kurort oteli"),
    ("country", "qonağın ölkəsi (ən çox rast gələn {top_countries} ölkə + «digər»)"),
    ("market_segment", "bazar seqmenti (qrup, onlayn agentlik və s.)"),
    ("distribution_channel", "satış kanalı (agentlik, birbaşa, korporativ)"),
    ("customer_type", "müştəri növü (fərdi, müqavilə, qrup)"),
    ("reserved_room_type", "sifariş edilən otaq növü (kodlaşdırılıb)"),
    ("deposit_type", "depozit növü"),
    ("agent_id", "agentin nömrəsi (ən çox rast gələn {top_agents} agent + «digər»)"),
    ("has_agent", "rezervasiya agent vasitəsilə edilib (1 / 0)"),
    ("has_company", "rezervasiyanı şirkət edib (1 / 0)"),
]


# =========================================================================== helpers
def pct0(x: float) -> str:
    return fmt_pct(x, 0)


def auc(x: float) -> str:
    return fmt_float(x, 3)


def _step(log: dict, prefix: str) -> dict:
    return next(s for s in log["steps"] if s["step"].startswith(prefix))


def _month_poss(month: int) -> str:
    """'iyul' -> 'iyulu' (possessive, written without a hyphen because it is a word)."""
    name = month_az(month)
    return name + suffix_for(name, "poss", tail=name)


def _join_az(items: list[str]) -> str:
    return ", ".join(items[:-1]) + " və " + items[-1] if len(items) > 1 else items[0]


# =========================================================================== slides
def build_slides(m: dict, log: dict) -> list[dict]:
    ds, eda, mod = m["dataset"], m["eda"], m["model"]
    rev, pol = m["economics"]["revenue"], m["economics"]["policy"]
    best = mod["best_model"]
    best_name = L.MODEL[best]
    ts = mod["time_split"]["models"]
    rs = mod["random_split"]["models"]
    cfg = m["config"]

    rate = eda["cancel_rate"]
    assert 0.30 < rate < 0.42, "slide 2 says 'about one in three' - check the wording"
    lost = rev["lost_revenue"]

    dup = _step(log, "duplicate rows")["details"]
    outlier = _step(log, "drop ADR >")["details"]
    zero_n = _step(log, "0-night")["details"]
    kids = _step(log, "drop children or babies")
    leak_cols = len(m["model"]["features"]["excluded_leakage"]) + len(m["model"]["features"]["excluded_post_booking"])
    parking_rate = eda["parking_cancel_rate"]["1"]
    changed_rate = eda["room_type_changed_cancel_rate"]["1"]

    lead = eda["cancel_rate_by_lead_time"]
    nr = eda["nonrefund"]
    peak_m, low_m = eda["peak_cancel_month"], eda["low_cancel_month"]

    start = date.fromisoformat(ds["arrival_start"])
    end = date.fromisoformat(ds["arrival_end"])
    test_start = date.fromisoformat(mod["test_period"][0])
    test_end = date.fromisoformat(mod["test_period"][1])
    test_months = (test_end.year - test_start.year) * 12 + test_end.month - test_start.month + 1
    test_span = (f"{ordinal(test_end.year)} ilin {month_az(test_start.month)}-{month_az(test_end.month)} "
                 f"aylarına düşən gəlişlər")

    imp = [r["feature"] for r in mod["permutation_importance"]]
    top3 = [FEATURE_SPOKEN[f] for f in imp[:3]]
    next2 = [FEATURE_SPOKEN[f] for f in imp[3:5]]

    target = pol["target_share"]
    caught = pol["cancellations_captured"]
    majority = mod["majority_class_accuracy"]
    dd = mod["dedup_sensitivity"]

    slides: list[dict] = []

    # ------------------------------------------------------------------ 1. title
    slides.append(dict(
        layout="title",
        kicker="Kurs işi · məlumat təhlili və maşın öyrənməsi",
        tag_top="Nº",
        tag_number="01",
        title=DOC_TITLE,
        subtitle=DOC_SUBJECT,
        author=AUTHOR,
        placeholders=["Kurs: [kursun adı]", "Müəllim: [müəllimin adı]", "Tarix: [tarix]"],
        notes=f"""
Hörmətli müəllim, hamıya salam. Mən {AUTHOR}yəm. Layihəm «Boş otağın qiyməti» adlanır.

Otellərdə rezervasiyaların xeyli hissəsi ləğv olunur və otaq boş qalır. Bu işdə maşın
öyrənməsi, yəni Machine Learning ilə ləğvi əvvəlcədən proqnozlaşdırmağa çalışdıq və bunun otel
üçün iqtisadi mənasını qiymətləndirdik.
""",
    ))

    # ------------------------------------------------------------------ 2. problem 1/2 (dark)
    slides.append(dict(
        layout="hook", number="Nº 02",
        kicker="Problem · 1/2",
        hero=pct0(rate),
        hero_caption="rezervasiya ləğv olunub",
        headline="Hər üç rezervasiyadan təxminən biri ləğv olunur",
        consequences=[
            ("Boş otaq", "son anda boşalan otağı satmaq çətindir"),
            ("Gəlir", f"**{fmt_eur(lost)}** risk altında"),
            ("Planlaşdırma", "planlar real tələbə uyğun gəlmir"),
        ],
        statement="Otel ləğvi əvvəlcədən görmür və bunun əvəzini **boş otaqla** ödəyir.",
        notes=f"""
Əvvəlcə problemin miqyasına baxaq. Məlumat dəstindəki {fmt_int(eda['n_bookings'])} rezervasiyanın
{suffix(pct0(rate), 'poss')} ləğv olunub, yəni hər üç rezervasiyadan təxminən biri.

Son anda boşalan otağı yenidən satmaq çətindir. Ləğv olunan rezervasiyaların ümumi dəyəri
{fmt_eur_words(lost)}ya çatır. Bunu itirilmiş pul yox, risk altında olan gəlir adlandırırıq.
Problem budur: otel hansı rezervasiyanın ləğv olunacağını əvvəlcədən bilmir.
""",
    ))

    # ------------------------------------------------------------------ 3. problem 2/2
    slides.append(dict(
        layout="question", number="Nº 03", footer=SOURCE,
        kicker="Problem · 2/2 · tədqiqat sualı",
        question=("Rezervasiya edildiyi anda onun **ləğv olunacağını** proqnozlaşdırmaq mümkündürmü "
                  "və bu, otelə nə qazandırır?"),
        facts_title="Dataset (məlumat dəsti)",
        facts=[
            (fmt_int(ds["rows"]), f"rezervasiya, {ds['columns']} sütun"),
            (str(ds["n_hotels"]), "otel, Portuqaliya: şəhər və kurort oteli"),
            (f"{ds['n_months']} ay",
             f"{ordinal(start.year)} ilin {_month_poss(start.month)} - {ordinal(end.year)} ilin {_month_poss(end.month)}"),
            (fmt_int(ds["n_countries"]), "ölkədən qonaqlar"),
        ],
        notes=f"""
Tədqiqat sualımız belədir: rezervasiya edildiyi anda onun ləğv olunacağını proqnozlaşdırmaq
mümkündürmü və bu, otelə nə qazandırır?

Açıq məlumat dəstindən istifadə etdik: Portuqaliyadakı iki otelin {fmt_int(ds['rows'])}
rezervasiyası, {year_range(ds['year_start'], ds['year_end'])}. Target, yəni hədəf dəyişən,
rezervasiyanın ləğv olunub-olunmamasıdır. Deməli, bu, classification, yəni təsnifat məsələsidir.
""",
    ))

    # ------------------------------------------------------------------ 4. cleaning
    removed = m["cleaning"]["rows_removed"]
    slides.append(dict(
        layout="cleaning", number="Nº 04",
        kicker="Data cleaning (məlumatların təmizlənməsi)",
        headline="Nəyi sildik, nəyi saxladıq və niyə",
        rows_label="Sətirlərin sayı",
        rows_before=fmt_int(m["cleaning"]["rows_before"]),
        rows_after=fmt_int(m["cleaning"]["rows_after"]),
        items=[
            ("Boş dəyərlər", "boşluq «yoxdur» deməkdir → «var / yox» əlaməti; ölkə → «Naməlum»"),
            ("Səhv qeydlər", f"{fmt_int(removed)} sətir silindi: 0 qonaq, mənfi və ya absurd ADR "
                             f"(otağın orta gündəlik qiyməti, maks. {fmt_eur(outlier['removed_values'][0])}) və s."),
            ("Dublikatlar", f"{fmt_int(dup['n_duplicates'])} təkrarlanan sətri saxladıq: rezervasiya "
                            "ID-si yoxdur, bunlar əsasən qrup və agentlik bloklarıdır"),
        ],
        leak_title="Data leakage (məlumat sızması)",
        leak_text=(f"Nəticəni və ya gəlişdə yazılan məlumatı daşıyan **{leak_cols} sütunu** modelə vermədik: "
                   f"reservation_status, otaq təyinatı, parkinq və s. (parkinq istəyənlərin "
                   f"{suffix(pct0(parking_rate), 'poss')} ləğv edib)."),
        notes=f"""
Təmizləmənin hər addımını jurnala yazdıq. Boş dəyərlərin çoxu səhv deyil: şirkət və ya agent
boşdursa, rezervasiya şirkətsiz və ya agentsiz edilib. Ona görə bunu «var, yox» əlamətinə çevirdik.

{fmt_int(removed)} sətir açıq-aşkar səhv idi: sıfır qonaq, mənfi qiymət, bir gecəyə
{fmt_eur_words(outlier['removed_values'][0])}. Dublikatları saxladıq, çünki rezervasiya nömrəsi
yoxdur. Ən vacibi isə data leakage-dir: nəticəni əvvəlcədən göstərən sütunları modelə vermədik.
""",
    ))

    # ------------------------------------------------------------------ 5. EDA
    slides.append(dict(
        layout="eda", number="Nº 05",
        kicker="EDA (kəşfiyyat xarakterli təhlil)",
        headline="Ləğvi nə qabaqcadan xəbər verir?",
        panels=[
            ("lead_time", f"Lead time (rezervasiyadan gəlişə qədər müddət) uzandıqca ləğv artır: "
                          f"**{pct0(lead['0-7'])} → {pct0(lead['365+'])}**"),
            ("deposit", f"Paradoks: Non Refund (geri qaytarılmayan ödəniş) rezervasiyaların "
                        f"**{suffix(pct0(nr['cancel_rate']), 'poss')}** ləğv olunur"),
            ("seasonality", f"Ləğv payı {month_az(peak_m)} ayında ən yüksəkdir "
                            f"(**{pct0(eda['peak_cancel_month_rate'])}**), {month_az(low_m)} ayında ən aşağı"),
        ],
        caption=(f"Paradoksun izahı: Non Refund rezervasiyalarının {suffix(pct0(nr['share_portugal']), 'poss')} "
                 f"Portuqaliyadan olan qonaqlara, {suffix(pct0(nr['share_groups']), 'poss')} qrup satışına aiddir; "
                 f"median lead time {fmt_int(nr['median_lead_time'])} gündür (qalanlarında "
                 f"{fmt_int(nr['median_lead_time_rest'])}). Bunlar agentliklərin əvvəlcədən tutduğu otaq bloklarıdır."),
        notes=f"""
Üç əsas müşahidə. Birincisi, rezervasiya nə qədər tez edilirsə, ləğv ehtimalı bir o qədər yüksəkdir:
bir həftə qalmış edilənlərin {suffix(pct0(lead['0-7']), 'poss')}, bir ildən çox qalmış edilənlərin
isə {suffix(pct0(lead['365+']), 'poss')} ləğv olunur.

İkincisi, paradoks: pulu geri qaytarılmayan rezervasiyaların demək olar ki, hamısı ləğv olunur.
Çünki bunlar fərdi qonaqlar deyil, agentliklərin Portuqaliyadan tutduğu qrup bloklarıdır.
Üçüncüsü, mövsümilik: ləğv payı {month_az(peak_m)} ayında ən yüksək, {month_az(low_m)} ayında ən aşağıdır.
""",
    ))

    # ------------------------------------------------------------------ 6. model
    rows = [["Model", "ROC-AUC", "PR-AUC", "F1"]]
    order = ["logreg", "random_forest", "xgboost"]
    for name in order:
        label = L.MODEL[name] + {"logreg": " (baseline)", "random_forest": " (təsadüfi meşə)",
                                 "xgboost": " (qradiyent gücləndirmə)"}[name]
        rows.append([label, auc(ts[name]["roc_auc"]), auc(ts[name]["pr_auc"]), auc(ts[name]["f1"])])
    slides.append(dict(
        layout="model", number="Nº 06",
        kicker="Machine Learning (maşın öyrənməsi) · 3 model",
        headline=f"{best_name} yeni aylardakı ləğvləri ən yaxşı ayırd edir",
        table=rows,
        highlight_rows=[order.index(best) + 1],
        notes_on_slide=[
            f"**Time-based split** (zamana görə bölmə): keçmişlə öyrətdik, son {test_months} ayla "
            f"({fmt_int(mod['time_split']['n_test'])} rezervasiya) yoxladıq.",
            "**ROC-AUC** (ayırd etmə gücü): 0,5 - təsadüfi, 1 - mükəmməl. Baseline - müqayisə üçün sadə model.",
            f"Accuracy (düzgünlük) əsas göstərici deyil: hamısına «gələcək» desək belə, {pct0(majority)} alınır.",
        ],
        notes=f"""
Üç modeli sınadıq: başlanğıc nöqtə kimi logistik reqressiya, sonra Random Forest, yəni təsadüfi
meşə, və XGBoost, yəni qradiyent gücləndirmə. Modelləri təsadüfi yox, zamana görə yoxladıq: keçmiş
rezervasiyalarla öyrədib,
{test_span}lə yoxladıq, çünki otel modeli məhz belə istifadə edəcək.

Ən yaxşı nəticəni {best_name} verdi: ROC-AUC {auc(ts[best]['roc_auc'])}. Yəni model ləğv olunan və
olunmayan rezervasiyaları yaxşı ayırd edir.
""",
    ))

    # ------------------------------------------------------------------ 7. drivers + economics
    slides.append(dict(
        layout="drivers", number="Nº 07",
        kicker="Feature importance (əlamətlərin əhəmiyyəti) · iqtisadi dəyər",
        headline=(f"Ən riskli {pct0(target)} rezervasiyanı hədəfə almaqla ləğvlərin "
                  f"{suffix(pct0(caught), 'poss_acc')} əvvəlcədən müəyyən edirik"),
        left_title="Ləğvi ən çox nə müəyyən edir?",
        right_title="Capture curve (hədəfləmə əyrisi)",
        notes=f"""
Solda modelin nəyə baxdığını görürük. Ən güclü əlamətlər bunlardır: {_join_az(top3)}; sonra
{_join_az(next2)} gəlir.

Sağda isə iqtisadi nəticə. Model ən riskli {pct0(target)} rezervasiyanı seçəndə ləğvlərin
{suffix(pct0(caught), 'poss_acc')} tutur və seçilənlərin {suffix(pct0(pol['precision_at_target']), 'poss')}
həqiqətən ləğv olunur. Yoxlama dövründə bu, {fmt_eur_words(pol['test_revenue_at_risk_targeted'])}
risk altında olan gəliri əvvəlcədən hədəfə almaq deməkdir.
""",
    ))

    # ------------------------------------------------------------------ 8. conclusion
    slides.append(dict(
        layout="conclusion", number="Nº 08",
        kicker="Nəticə",
        headline="Ləğv təsadüf deyil: onu əvvəlcədən görmək olar",
        takeaways=[
            f"Rezervasiyaların **{suffix(pct0(rate), 'poss')}** ləğv olunur: {fmt_eur(lost)} gəlir risk altındadır.",
            f"Ən güclü əlamətlər: {_join_az(top3)}.",
            f"{best_name} yeni aylarda ROC-AUC **{auc(ts[best]['roc_auc'])}** göstərir; ən riskli "
            f"{pct0(target)} ləğvlərin {suffix(pct0(caught), 'poss_acc')} tutur.",
        ],
        reco_title="Otelə tövsiyə",
        recommendation=(f"Hər yeni rezervasiyaya risk balı verin: ən riskli {suffix(pct0(target), 'dat')} "
                        "depozit və ya xatırlatma, qalanlarına ehtiyatlı overbooking (otaqların tutumdan artıq satılması)."),
        qr_title="Kod və məlumatlar GitHub-da",
        repo_display=cfg["repo_url"].replace("https://", "").replace("/Hotel", "/\nHotel"),
        notes=f"""
Nəticəyə gəlirik. Ləğv təsadüfi deyil, onu rezervasiya anında proqnozlaşdırmaq olar.

Otelə tövsiyəmiz: hər yeni rezervasiyaya risk balı versin. Ən riskli rezervasiyalardan depozit
istəsin və ya onlara xatırlatma göndərsin, qalan riski isə ehtiyatlı overbooking ilə, yəni otaqları
tutumdan bir qədər artıq sataraq azaltsın. Kod və bütün nəticələr GitHub-dadır. Diqqətiniz üçün
təşəkkür edirəm, suallarınızı cavablandırmağa hazıram.
""",
    ))

    # ------------------------------------------------------------------ divider
    slides.append(dict(
        layout="divider",
        title="Əlavə slaydlar",
        subtitle="Sual olarsa: tam metriklər, məlumat lüğəti və təmizləmə qərarları",
        notes="""
Bu slaydlar üç dəqiqəlik təqdimata daxil deyil. Onları yalnız sual olduqda açıram.
""",
    ))

    # ------------------------------------------------------------------ A1 metrics
    table = [["Bölmə", "Model", "ROC-AUC", "PR-AUC", "Precision", "Recall", "F1"]]
    for split_label, models in (("Zamana görə", ts), ("Təsadüfi", rs)):
        for name in order:
            r = models[name]
            table.append([split_label if name == order[0] else "", L.MODEL[name], auc(r["roc_auc"]),
                          auc(r["pr_auc"]), auc(r["precision"]), auc(r["recall"]), auc(r["f1"])])
    best_random = max(order, key=lambda n: rs[n]["roc_auc"])
    slides.append(dict(
        layout="appendix_metrics", number="Nº A1",
        kicker="Əlavə · bütün metriklər",
        headline="3 model × 2 bölmə üsulu",
        table=table,
        highlight_rows=[order.index(best) + 1],
        notes_on_slide=[
            "Precision (dəqiqlik) və recall (əhatə) 0,5 ehtimal həddində hesablanıb.",
            "Təsadüfi bölmədə nəticələr süni olaraq yüksəkdir: eyni sətirlər həm öyrətmə, həm yoxlama hissəsinə düşür.",
        ],
        cm_title=f"Confusion matrix (qarışıqlıq matrisi) · {best_name}",
        notes=f"""
Niyə accuracy göstərmirik? Yoxlama dövründə rezervasiyaların {suffix(pct0(majority), 'poss')} baş
tutub. Heç bir model qurmadan hamısına «gələcək» desək belə, düzgünlük {pct0(majority)} olardı.
ROC-AUC isə həddən asılı deyil və ayırd etmə gücünü ölçür.

Təsadüfi bölmədə ən yüksək nəticəni {L.MODEL[best_random]} göstərir
({auc(rs[best_random]['roc_auc'])}), amma bu, təkrarlanan sətirlərin hər iki hissəyə düşməsindən
irəli gəlir. Real istifadəni zamana görə bölmə əks etdirir.
""",
    ))

    # ------------------------------------------------------------------ A2 data dictionary
    slides.append(dict(
        layout="appendix_dictionary", number="Nº A2",
        kicker="Əlavə · data dictionary (məlumat lüğəti)",
        headline=f"Modelin {fmt_int(mod['features']['n_features'])} əlaməti: hamısı rezervasiya anında məlumdur",
        header=["Sütun", "Təsviri"],
        rows=[[col, desc.format(top_agents=cfg["top_agents"], top_countries=cfg["top_countries"])]
              for col, desc in DATA_DICTIONARY],
        notes=f"""
Modelə yalnız rezervasiya edilən anda məlum olan sütunları verdik. Otaq təyinatı, rezervasiyada
dəyişikliklərin sayı və parkinq kimi sütunlar gəlişə yaxın və ya gəlişdə yazılır, ona görə onları
çıxardıq. Agent və ölkə sütunlarında yüzlərlə dəyər var: yalnız ən çox rast gələnləri saxladıq,
qalanlarını «digər» qrupuna yığdıq. Bu seçimi yalnız öyrətmə hissəsində etdik.
""",
    ))

    # ------------------------------------------------------------------ A3 cleaning decisions
    slides.append(dict(
        layout="appendix_decisions", number="Nº A3",
        kicker="Əlavə · təmizləmə qərarları",
        headline="Hər qərarın əsaslandırması və təsiri",
        table=[
            ["Mövzu", "Qərar", "Əsaslandırma və təsiri"],
            ["Duplicate (təkrarlanan qeyd)", f"{fmt_int(dup['n_duplicates'])} sətir saxlanıldı",
             f"Silinsəydi, ləğv payı {pct0(dd['cancel_rate'])} olardı; {best_name} ROC-AUC: "
             f"{auc(dd['time_split']['roc_auc'])} (zamana görə), {auc(dd['random_split']['roc_auc'])} (təsadüfi)"],
            ["Data leakage", "reservation_status, reservation_status_date silindi",
             "Birincisi nəticənin özüdür, ikincisi onun tarixidir"],
            ["Gəlişdə yazılan sütunlar", "assigned_room_type, booking_changes, parkinq modelə verilmədi",
             f"Parkinq istəyənlərin {suffix(pct0(parking_rate), 'poss')}, otağı dəyişənlərin "
             f"{suffix(pct0(changed_rate), 'poss')} ləğv edib: bu məlumat gəlişdə yaranır"],
            ["Outlier (kənar dəyər)", f"ADR > {fmt_eur(cfg['adr_outlier_threshold'])}: 1 sətir "
                                      f"({fmt_eur(outlier['removed_values'][0])})",
             f"Növbəti ən yüksək qiymət {fmt_eur(outlier['next_highest'])}; "
             f"{suffix(str(cfg['max_children_or_babies']), 'abl')} çox uşaq və ya körpə olan {kids['rows_removed']} sətir də silindi"],
            ["Missing values (boş dəyərlər)", "company, agent → «var / yox»; country → «Unknown»; children → 0",
             "Boşluq «yoxdur» deməkdir; uydurma ID yazmadıq"],
            ["0 gecəlik qalış", f"{fmt_int(zero_n['n_rows'])} sətir saxlanıldı",
             "Hamısında ADR 0-dır: gəlir hesabına təsir etmir"],
        ],
        notes=f"""
Niyə dublikatları silmədik? Məlumat dəstində rezervasiya nömrəsi yoxdur, ona görə eyni sətirlər
çox vaxt bir qrupun ayrı-ayrı otaqlarıdır. Silsəydik, ləğv payı {pct0(dd['cancel_rate'])}
olardı, yəni ləğvlər az göstərilərdi. Model baxımından isə zamana görə bölmədə ROC-AUC
{auc(dd['time_split']['roc_auc'])} olur: nəticə bir qədər aşağı düşür, amma əsas qənaətlər dəyişmir.
""",
    ))
    return slides

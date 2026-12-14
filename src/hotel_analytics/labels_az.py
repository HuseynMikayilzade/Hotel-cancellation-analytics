"""Azerbaijani chart vocabulary: category names, feature names, axis labels and finding titles.

Slide text lives in presentation/content_az.py; this module holds only the text that is drawn
inside charts, so both files are proofread together (see presentation/proofreading_notes.md).
"""

from __future__ import annotations

MONTH_ABBR_AZ = ["yan", "fev", "mar", "apr", "may", "iyn", "iyl", "avq", "sen", "okt", "noy", "dek"]

HOTEL = {"City Hotel": "Şəhər oteli", "Resort Hotel": "Kurort oteli"}

DEPOSIT = {
    "No Deposit": "Depozitsiz",
    "Non Refund": "Geri qaytarılmayan",
    "Refundable": "Geri qaytarılan",
}

SEGMENT = {
    "Online TA": "Onlayn agentlik",
    "Offline TA/TO": "Oflayn agentlik",
    "Groups": "Qrup satışı",
    "Direct": "Birbaşa",
    "Corporate": "Korporativ",
    "Complementary": "Ödənişsiz",
    "Aviation": "Aviaşirkət",
}

MISSING_COLUMNS = {
    "company": ("Şirkət", "şirkət var / yox əlaməti"),
    "agent": ("Agent", "agent var / yox + ən çox rast gələn 10 agent"),
    "country": ("Ölkə", "«Naməlum» ilə dolduruldu"),
    "children": ("Uşaqlar", "0 ilə dolduruldu"),
}

FEATURE = {
    "lead_time": "Rezervasiyadan gəlişə qədər müddət",
    "arrival_date_week_number": "Gəliş həftəsi",
    "stays_in_weekend_nights": "Həftəsonu gecələr",
    "stays_in_week_nights": "Həftəiçi gecələr",
    "adults": "Böyüklərin sayı",
    "children": "Uşaqların sayı",
    "babies": "Körpələrin sayı",
    "is_repeated_guest": "Təkrar gələn qonaq",
    "previous_cancellations": "Əvvəlki ləğvlər",
    "previous_bookings_not_canceled": "Əvvəlki baş tutmuş rezervasiyalar",
    "days_in_waiting_list": "Gözləmə siyahısında keçən günlər",
    "adr": "Orta gündəlik qiymət (ADR)",
    "total_of_special_requests": "Xüsusi istəklərin sayı",
    "has_agent": "Agent vasitəsilə rezervasiya",
    "has_company": "Şirkət vasitəsilə rezervasiya",
    "hotel": "Otelin növü",
    "arrival_date_month": "Gəliş ayı",
    "meal": "Qidalanma paketi",
    "country": "Qonağın ölkəsi",
    "market_segment": "Bazar seqmenti",
    "distribution_channel": "Satış kanalı",
    "reserved_room_type": "Sifariş edilən otaq növü",
    "deposit_type": "Depozit növü",
    "customer_type": "Müştəri növü",
    "agent_id": "Agent",
}

MODEL = {
    "logreg": "Logistik reqressiya",
    "random_forest": "Random Forest",
    "xgboost": "XGBoost",
}

AXIS = {
    "cancel_rate": "Ləğv payı",
    "lead_time_days": "Rezervasiyadan gəlişə qədər (gün)",
    "bookings_per_month": "Ayda orta rezervasiya sayı",
    "missing_share": "Boş dəyərlərin payı",
    "fpr": "Səhv həyəcan payı (FPR)",
    "tpr": "Tutulan ləğvlərin payı (TPR)",
    "targeted_share": "Hədəfə alınan rezervasiyaların payı",
    "captured_share": "Əhatə olunan pay",
    "importance": "ROC-AUC-də azalma (əhəmiyyət)",
    "predicted": "Proqnoz",
    "actual": "Fakt",
    "lost_revenue_month": "Ləğv olunan gəlir (mln €)",
    "special_requests": "Xüsusi istəklərin sayı",
    "previous_cancellations": "Əvvəlki ləğvlərin sayı",
}

LEGEND = {
    "canceled": "Ləğv olunub",
    "arrived": "Gəlib",
    "average": "orta",
    "random": "Təsadüfi seçim",
    "cancellations": "Ləğvlər",
    "revenue_at_risk": "Risk altında olan gəlir",
    "days": "gün",
    "rows": "sətir",
    "bookings": "rezervasiya",
}

CONFUSION_LABELS = ["Gəlib", "Ləğv olunub"]

# Finding-style titles (README / notebook variants of the charts).
TITLES = {
    "missing": "Boş dəyərlər dörd sütunda var, ən çoxu «şirkət» sütununda",
    "lead_time": "Rezervasiya nə qədər tez edilirsə, ləğv ehtimalı bir o qədər yüksək olur",
    "seasonality": "Ləğvlər aprel-iyun aylarında pik həddə çatır, qışda isə azalır",
    "deposit": "Geri qaytarılmayan ödənişli rezervasiyalar demək olar ki, hamısı ləğv olunur",
    "segment": "Qrup satışlarında ləğv payı ən yüksəkdir, birbaşa və korporativ satışlarda isə aşağıdır",
    "requests_history": "Xüsusi istəyi olan qonaq daha az ləğv edir, keçmişdə ləğv edən isə yenə edir",
    "lost_revenue": "Ləğvlər hər ay yüz minlərlə avro gəliri risk altına qoyur",
    "roc": "XGBoost ləğvləri digər modellərdən daha yaxşı ayırd edir",
    "confusion": "Ən yaxşı modelin düzgün və səhv proqnozları",
    "importance": "Ləğvi ən çox qonağın ölkəsi, agent və depozit növü müəyyən edir",
    "capture": "Riskə görə sıralanmış rezervasiyalar təsadüfi seçimdən iki dəfə çox ləğv tutur",
}

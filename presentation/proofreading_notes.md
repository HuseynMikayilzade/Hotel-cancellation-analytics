# Proofreading notes (Azerbaijani text)

A native-speaker editing pass over `presentation/content_az.py` (slides + speaker notes) and
`src/hotel_analytics/labels_az.py` (all chart text). It checked grammar, suffix harmony,
Turkish and Russian calques, consistency with `glossary_az.md`, and the special letters (ə, ı, İ, ğ, ö, ü, ç, ş).

## Fixed

| Where | Before | After | Why |
|---|---|---|---|
| Slide 4 | `ADR (gecəlik qiymət)` | `ADR (otağın orta gündəlik qiyməti)` | Glossary consistency: one term = one explanation |
| Slide 4 | `bunlar əsasən qrup bloklarıdır` | `… qrup və agentlik bloklarıdır` | Accuracy: 72% of duplicated rows are *Groups* or *Offline TA/TO* |
| Slide 4 | `… Bu 6 sütunu modelə vermədik.` (only 3 named) | `Nəticəni və ya gəlişdə yazılan məlumatı daşıyan 6 sütunu …` | The count referred to columns that were not named |
| Slide 5 | `Lead time (gəlişə qədər müddət)` | `Lead time (rezervasiyadan gəlişə qədər müddət)` | Glossary consistency |
| Slide 5 | `Non Refund … olsa da, 99% ləğv olunur` | `Non Refund … rezervasiyaların 99%-i ləğv olunur` | The sentence had no subject; a possessive form is needed |
| Slide 5 caption | `97%-i Portuqaliyadan, 97%-i qrup və agentlik satışıdır` | `97%-i Portuqaliyadan olan qonaqlara, 63%-i qrup satışına aiddir` | The two equal figures looked like a mistake. "Portuqaliyadan" had no predicate |
| Slide 5 caption | `orta hesabla 183 gün` | `median lead time 183 gündür` | The figure is a median, not a mean |
| Slide 5 notes | `Səbəb budur ki, …` | `Çünki …` | Calque of Russian «причина в том, что» |
| Slide 6 | `Accuracy … göstərmirik … alınar` | `Accuracy … əsas göstərici deyil … alınır` | Present tense reads more naturally on a slide |
| Slide 6 | model names without explanation | `Random Forest (təsadüfi meşə)`, `XGBoost (qradiyent gücləndirmə)`, `Baseline - müqayisə üçün sadə model` | Term rule: explanation on first use |
| Slide 6 notes | `Üç model müqayisə etdik: müqayisə üçün …` | `Üç modeli sınadıq: başlanğıc nöqtə kimi …` | Repetition of «müqayisə». A definite object needs the accusative «modeli» |
| Slide 8 | `overbooking (tutumdan artıq satış)` | `overbooking (otaqların tutumdan artıq satılması)` | Glossary consistency |
| Slide 8 notes | `qalan riski … bağlasın` | `qalan riski … azaltsın` | «riski bağlamaq» is a calque of Russian «закрыть риск» |
| A1 | `nəticələr şişir` | `nəticələr süni olaraq yüksəkdir` | «şişir» is colloquial |
| Chart: segments | `… birbaşa rezervasiyalarda ən aşağı` | `… birbaşa və korporativ satışlarda isə aşağıdır` | Factually wrong: the lowest rate is *Complementary* |
| Chart: capture | `kiçik bir hissəsi ləğvlərin böyük hissəsini …` | `… təsadüfi seçimdən iki dəfə çox ləğv tutur` | Overstated: the top 20% catch 42%, which is about twice random (lift 2.1) |
| Chart: importance | `depozit növü, ölkə və rezervasiya müddəti` | `qonağın ölkəsi, agent və depozit növü` | The title had to match the actual permutation-importance ranking |
| All slides | `42%-` + line break + `ni` | non-breaking hyphen (U+2011) | PowerPoint broke lines at the suffix hyphen |
| Slide 4 | `→` in Palatino Linotype | `→` in Segoe UI | Palatino has no U+2192, so PowerPoint would substitute a fallback font |

## Please double-check (I am not fully certain)

1. **`20%-ni` vs `20%-ini`.** For "ləğvlərin 20%-ni" (possessive + accusative of *faiz*), the brief's
   example writes the short form `-ni`, as in common press usage. The full literary form is `20%-ini`.
   I followed the brief (`suffix(..., "poss_acc")`). If your instructor prefers `-ini`, change one
   line in `formatting.py`.
2. **Subtitle wording, "Hotel rezervasiyalarının …".** This text is from the brief, so it was kept.
   Elsewhere the deck uses *otel* (the standard Azerbaijani word). Consider "Otel rezervasiyalarının …"
   for consistency.
3. **Month abbreviations on the seasonality chart** (`yan, fev, mar, apr, may, iyn, iyl, avq, sen, okt, noy, dek`).
   There is no single official 3-letter standard. `iyn` / `iyl` are used to tell June and July apart.
4. **`Həftəsonu gecələr` / `Həftəiçi gecələr`** (chart feature names). These are written as one word, as in
   current usage. Some style guides prefer `həftə sonu`.
5. **`Səhv həyəcan payı (FPR)`** on the ROC chart's x axis. "False alarm rate" is an intuitive rendering
   of *false positive rate*. A stricter alternative is `Yalançı pozitiv payı`.
6. **`Aviaşirkət`** for the *Aviation* market segment (bookings by airline crews). An alternative is `Aviasiya`.
7. **`Kurort oteli`** for *Resort Hotel*. `Kurort oteli` is standard; `istirahət oteli` is also used.
8. **«…» quotation marks.** Azerbaijani typography normally uses guillemets, and they are used throughout.
   If your course template uses "…", swap them.
9. **Speaker-note length.** The notes run about 45-70 words each (about 20-28 seconds at a calm pace). Slides 4
   and 7 are the longest, so rehearse those with a timer.

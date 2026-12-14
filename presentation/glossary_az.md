# Glossary: one term = one Azerbaijani explanation

Single source of truth for terminology in the deck, speaker notes, chart text and the README's
Azerbaijani summary. On a term's **first use in the deck** the short explanation is given in
parentheses. When a term is central to a later slide, the short form is repeated once on that slide.

| Term (as written on slides) | Short explanation (for parentheses, 2-6 words) | Longer explanation (speaker notes) |
|---|---|---|
| Dataset | məlumat dəsti | təhlil üçün toplanmış cədvəl şəklində məlumatlar |
| Data cleaning | məlumatların təmizlənməsi | boş, səhv və təkrarlanan qeydlərin aşkarlanıb düzəldilməsi |
| Missing values | boş (çatışmayan) dəyərlər | cədvəldə doldurulmamış xanalar |
| Imputation | boş dəyərlərin doldurulması | boş xanaya əsaslandırılmış dəyər yazmaq |
| Outlier | kənar dəyər | ümumi paylanmadan kəskin fərqlənən qiymət |
| Duplicate | təkrarlanan qeyd | bütün sütunları eyni olan sətir |
| Data leakage | məlumat sızması | modelə nəticəni əvvəlcədən göstərən məlumat; real proqnoz anında olmayan sütun |
| EDA (Exploratory Data Analysis) | kəşfiyyat xarakterli təhlil | qanunauyğunluqları qrafiklərlə ilkin axtarış |
| Feature | əlamət | modelin giriş dəyişəni |
| Target | hədəf dəyişən | modelin proqnozlaşdırdığı nəticə (burada: ləğv olunub, ya yox) |
| Machine Learning | maşın öyrənməsi | qaydaları əl ilə yazmadan, keçmiş məlumatdan öyrənən alqoritmlər |
| Classification | təsnifat | nəticəni kateqoriyalardan birinə aid etmək |
| Logistic Regression | logistik reqressiya | ehtimalı xətti düsturla hesablayan sadə model |
| Random Forest | təsadüfi meşə | çoxlu qərar ağacının səsverməsi |
| XGBoost (Gradient Boosting) | qradiyent gücləndirmə | hər yeni ağacın əvvəlkilərin səhvini düzəltdiyi ardıcıl ağaclar |
| Baseline | müqayisə üçün sadə model | digər modellərin üstünlüyünü ölçmək üçün başlanğıc nöqtə |
| Train / test split | öyrətmə və yoxlama hissələri | modeli bir hissədə öyrədib, görmədiyi hissədə yoxlamaq |
| Time-based split | zamana görə bölmə | keçmişlə öyrədib, gələcəklə yoxlamaq |
| Cross-validation | çarpaz yoxlama | öyrətmə hissəsini bir neçə dəfə bölüb parametr seçmək |
| ROC-AUC | ayırd etmə gücü | ləğv olunan və olunmayan rezervasiyaları ayırd etmə gücü (0,5 - təsadüfi, 1 - mükəmməl) |
| PR-AUC | dəqiqlik-əhatə balansı | dəqiqlik-əhatə əyrisinin altındakı sahə |
| Accuracy | düzgünlük | bütün düzgün proqnozların payı; siniflər balanslı olmayanda aldadıcıdır |
| Precision | dəqiqlik | "ləğv olunacaq" dediklərimizin neçəsi həqiqətən ləğv olunub |
| Recall | əhatə | real ləğvlərin neçəsini tuta bilmişik |
| F1-score | dəqiqlik və əhatənin ortası | dəqiqlik və əhatənin balanslaşdırılmış (harmonik) ortası |
| Confusion matrix | qarışıqlıq matrisi | düzgün və səhv proqnozların cədvəli |
| Feature importance | əlamətlərin əhəmiyyəti | hansı əlamətin proqnoza nə qədər təsir etdiyi |
| Permutation importance | qarışdırma üsulu ilə əhəmiyyət | bir sütunu təsadüfi qarışdıranda ROC-AUC nə qədər düşür |
| Lead time | rezervasiyadan gəlişə qədər müddət | rezervasiya ilə gəliş arasındakı günlərin sayı |
| ADR (Average Daily Rate) | otağın orta gündəlik qiyməti | bir gecə üçün ödənilən orta məbləğ (avro) |
| Deposit / Non Refund | depozit (ilkin ödəniş) / geri qaytarılmayan ödəniş | rezervasiya zamanı alınan və ləğvdə qaytarılmayan məbləğ |
| Market segment | bazar seqmenti | rezervasiyanın gəldiyi müştəri qrupu (qrup, onlayn agentlik və s.) |
| Group booking | qrup rezervasiyası | bir sifarişlə birdən çox otağın tutulması |
| Overbooking | otaqların tutumdan artıq satılması | gözlənilən ləğvləri nəzərə alıb otaqları real tutumdan artıq satmaq |
| Revenue at risk | risk altında olan gəlir | ləğv olunan rezervasiyaların dəyəri; itirilməsi mümkün olan, amma mütləq itirilməyən gəlir |
| Capture curve | hədəfləmə əyrisi | ən riskli X% rezervasiya ilə ləğvlərin neçə faizinin tutulduğunu göstərən əyri |
| Pipeline | emal ardıcıllığı | təmizləmə, kodlaşdırma və modelin bir zəncirdə icrası |
| Hyperparameter tuning | parametrlərin sazlanması | modelin ayarlarını çarpaz yoxlama ilə seçmək |

## Fixed Azerbaijani vocabulary (no synonyms)

| Concept | Use | Avoid |
|---|---|---|
| booking | rezervasiya | rezervasyon, sifariş (except "sifariş edilən otaq növü") |
| cancellation | ləğv | iptal, imtina |
| data | məlumat | veri, data (as a standalone word) |
| prediction | proqnoz | tahmin |
| result | nəticə | sonuç |
| feature | əlamət | özellik, xüsusiyyət |
| hotel | otel | hotel (except in the subtitle "Hotel rezervasiyaları", kept as given) |
| guest | qonaq | müştəri (customer_type only: "müştəri növü") |
| revenue | gəlir | qazanc (profit is a different concept) |
| analysis | təhlil | analiz etmək |
| to determine | müəyyən etmək | belirlemek |

## Number conventions (implemented in `src/hotel_analytics/formatting.py`)

`0,87` · `37,1%` · `119 390` (non-breaking space) · `16,72 mln €` · `20%-i` · `2017-ci il` · `2015-2017-ci illər` · lowercase month names.

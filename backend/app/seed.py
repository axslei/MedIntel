"""
MedIntel — Seed script: import services catalog + demo clinics
Run once after `init_db()`: python -m app.seed
"""

import json
import sys
from pathlib import Path

from .database import init_db, db_session
from .models import Service, Clinic

# ─────────────────────────────────────────────
# Demo clinic data (8 clinics)
# ─────────────────────────────────────────────
DEMO_CLINICS = [
    {
        "clinic_id": "clinic_01",
        "name": "Клиника 1 (Медицина)",
        "city": "Алматы",
        "address": "ул. Абая 42, Алматы",
        "phone": "+7 (727) 100-01-01",
        "working_hours": "Пн-Пт 08:00–20:00, Сб 09:00–15:00",
        "lat": 43.2220,
        "lon": 76.8512,
        "website": None,
    },
    {
        "clinic_id": "clinic_02",
        "name": "Клиника 2 (Семейный доктор)",
        "city": "Алматы",
        "address": "пр. Достык 128, Алматы",
        "phone": "+7 (727) 100-02-02",
        "working_hours": "Пн-Пт 08:00–20:00",
        "lat": 43.2340,
        "lon": 76.9422,
        "website": None,
    },
    {
        "clinic_id": "clinic_03",
        "name": "Клиника 3 (Астана Мед)",
        "city": "Астана",
        "address": "пр. Нур-Жол 5, Астана",
        "phone": "+7 (717) 100-03-03",
        "working_hours": "Пн-Пт 08:00–19:00, Сб 09:00–14:00",
        "lat": 51.1605,
        "lon": 71.4705,
        "website": None,
    },
    {
        "clinic_id": "clinic_04",
        "name": "Клиника 4 (ЦентрМед)",
        "city": "Астана",
        "address": "ул. Сейткали 12, Астана",
        "phone": "+7 (717) 100-04-04",
        "working_hours": "Круглосуточно",
        "lat": 51.1800,
        "lon": 71.4460,
        "website": None,
    },
    {
        "clinic_id": "clinic_05",
        "name": "Клиника 5 (Шымкент Здоровье)",
        "city": "Шымкент",
        "address": "ул. Тауке хана 18, Шымкент",
        "phone": "+7 (725) 100-05-05",
        "working_hours": "Пн-Сб 08:00–20:00",
        "lat": 42.3417,
        "lon": 69.5901,
        "website": None,
    },
    {
        "clinic_id": "clinic_06",
        "name": "Клиника 6 (Лаборатория Плюс)",
        "city": "Алматы",
        "address": "ул. Толе би 59, Алматы",
        "phone": "+7 (727) 100-06-06",
        "working_hours": "Пн-Пт 07:30–20:00, Сб-Вс 08:00–16:00",
        "lat": 43.2565,
        "lon": 76.9285,
        "website": None,
    },
    {
        "clinic_id": "clinic_07",
        "name": "Клиника 7 (МедЛаб)",
        "city": "Алматы",
        "address": "ул. Байзакова 280, Алматы",
        "phone": "+7 (727) 100-07-07",
        "working_hours": "Пн-Пт 08:00–19:00",
        "lat": 43.2480,
        "lon": 76.9100,
        "website": None,
    },
    {
        "clinic_id": "clinic_08",
        "name": "Клиника 8 (КазМедСервис)",
        "city": "Алматы",
        "address": "пр. Аль-Фараби 17, Алматы",
        "phone": "+7 (727) 100-08-08",
        "working_hours": "Пн-Пт 08:00–20:00, Сб 09:00–15:00",
        "lat": 43.2100,
        "lon": 76.8900,
        "website": None,
    },
    {
        "clinic_id": "invitro_kz",
        "name": "Invitro Казахстан",
        "city": "Алматы",
        "address": "Сеть лабораторий по всему Казахстану",
        "phone": "+7 (727) 258-88-88",
        "working_hours": "Пн-Пт 07:00–21:00, Сб-Вс 08:00–20:00",
        "lat": 43.2360,
        "lon": 76.9100,
        "website": "https://www.invitro.kz",
    },
]

# ─────────────────────────────────────────────
# Demo services catalog (50+ entries)
# ─────────────────────────────────────────────
DEMO_SERVICES = [
    # Лаборатория
    {"id": "svc_001", "name_ru": "Общий анализ крови (ОАК)", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["ОАК", "клинический анализ крови", "общий анализ крови", "CBC", "анализ крови общий"]},
    {"id": "svc_002", "name_ru": "Биохимический анализ крови", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["БАК", "биохимия крови", "биохимия", "биохимический анализ"]},
    {"id": "svc_003", "name_ru": "Анализ мочи общий", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["ОАМ", "общий анализ мочи", "моча общий", "анализ мочи"]},
    {"id": "svc_004", "name_ru": "Глюкоза крови", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["сахар крови", "глюкоза", "glucose", "гликемия"]},
    {"id": "svc_005", "name_ru": "Холестерин общий", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["холестерол", "холестерин", "total cholesterol"]},
    {"id": "svc_006", "name_ru": "ТТГ (тиреотропный гормон)", "category": "лаборатория", "specialty": "эндокринология",
     "synonyms": ["ТТГ", "тиреотропный гормон", "TSH"]},
    {"id": "svc_007", "name_ru": "АЛТ (аланинаминотрансфераза)", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["АЛТ", "аланинаминотрансфераза", "ALT", "АЛАТ"]},
    {"id": "svc_008", "name_ru": "АСТ (аспартатаминотрансфераза)", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["АСТ", "аспартатаминотрансфераза", "AST", "АСАТ"]},
    {"id": "svc_009", "name_ru": "Билирубин общий", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["билирубин", "bilirubin", "билирубин прямой"]},
    {"id": "svc_010", "name_ru": "Гемоглобин A1c", "category": "лаборатория", "specialty": "эндокринология",
     "synonyms": ["HbA1c", "гликированный гемоглобин", "гликогемоглобин"]},
    {"id": "svc_011", "name_ru": "Группа крови и резус-фактор", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["группа крови", "резус фактор", "ABO", "группа и резус"]},
    {"id": "svc_012", "name_ru": "СРБ (С-реактивный белок)", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["СРБ", "СРП", "C-реактивный белок", "CRP"]},
    {"id": "svc_013", "name_ru": "Ферритин", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["ferritin", "ферритин сыворотки"]},
    {"id": "svc_014", "name_ru": "Витамин D (25-OH)", "category": "лаборатория", "specialty": "эндокринология",
     "synonyms": ["витамин Д", "25-OH витамин D", "vitamin D", "25-гидроксивитамин"]},
    {"id": "svc_015", "name_ru": "Прогестерон", "category": "лаборатория", "specialty": "гинекология",
     "synonyms": ["прогестерон", "progesterone"]},
    {"id": "svc_016", "name_ru": "ЛГ (лютеинизирующий гормон)", "category": "лаборатория", "specialty": "гинекология",
     "synonyms": ["ЛГ", "LH", "лютеинизирующий гормон"]},
    {"id": "svc_017", "name_ru": "ФСГ (фолликулостимулирующий гормон)", "category": "лаборатория", "specialty": "гинекология",
     "synonyms": ["ФСГ", "FSH", "фолликулостимулирующий гормон"]},
    {"id": "svc_018", "name_ru": "Эстрадиол", "category": "лаборатория", "specialty": "гинекология",
     "synonyms": ["эстрадиол", "E2", "estradiol"]},
    {"id": "svc_019", "name_ru": "Пролактин", "category": "лаборатория", "specialty": "гинекология",
     "synonyms": ["пролактин", "prolactin", "PRL"]},
    {"id": "svc_020", "name_ru": "Тестостерон общий", "category": "лаборатория", "specialty": "урология",
     "synonyms": ["тестостерон", "testosterone", "тестостерон общий"]},
    {"id": "svc_021", "name_ru": "ПСА (простатоспецифический антиген)", "category": "лаборатория", "specialty": "урология",
     "synonyms": ["ПСА", "PSA", "простатспецифический антиген"]},
    {"id": "svc_022", "name_ru": "Кальций общий", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["кальций", "Ca", "calcium"]},
    {"id": "svc_023", "name_ru": "Мочевина", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["мочевина", "urea", "BUN"]},
    {"id": "svc_024", "name_ru": "Креатинин", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["креатинин", "creatinine"]},
    {"id": "svc_025", "name_ru": "Мочевая кислота", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["мочевая кислота", "uric acid", "урикемия"]},
    {"id": "svc_026", "name_ru": "СОЭ (скорость оседания эритроцитов)", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["СОЭ", "ESR", "скорость оседания"]},
    {"id": "svc_027", "name_ru": "Коагулограмма базовая", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["коагулограмма", "гемостаз", "свертываемость крови", "МНО", "протромбин"]},
    {"id": "svc_028", "name_ru": "Железо сывороточное", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["железо", "Fe", "сывороточное железо", "serum iron"]},
    {"id": "svc_029", "name_ru": "Витамин B12", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["B12", "кобаламин", "vitamin B12", "цианокобаламин"]},
    {"id": "svc_030", "name_ru": "Фолиевая кислота", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["фолиевая", "фолат", "vitamin B9", "folate"]},
    # Диагностика
    {"id": "svc_031", "name_ru": "УЗИ брюшной полости", "category": "диагностика", "specialty": "диагностика",
     "synonyms": ["УЗИ живота", "ультразвук брюшная полость", "эхография брюшная полость"]},
    {"id": "svc_032", "name_ru": "УЗИ щитовидной железы", "category": "диагностика", "specialty": "диагностика",
     "synonyms": ["УЗИ щитовидки", "ультразвук щитовидной железы"]},
    {"id": "svc_033", "name_ru": "УЗИ малого таза (женский)", "category": "диагностика", "specialty": "диагностика",
     "synonyms": ["УЗИ малого таза", "ультразвук малый таз", "УЗИ матки яичников"]},
    {"id": "svc_034", "name_ru": "ЭКГ (электрокардиограмма)", "category": "диагностика", "specialty": "кардиология",
     "synonyms": ["ЭКГ", "электрокардиограмма", "ECG", "EKG"]},
    {"id": "svc_035", "name_ru": "Флюорография", "category": "диагностика", "specialty": "диагностика",
     "synonyms": ["флюорография", "ФЛГ", "рентген лёгких", "рентгенография грудной клетки"]},
    {"id": "svc_036", "name_ru": "МРТ головного мозга", "category": "диагностика", "specialty": "диагностика",
     "synonyms": ["МРТ мозга", "МРТ головы", "MRI brain"]},
    {"id": "svc_037", "name_ru": "КТ грудной клетки", "category": "диагностика", "specialty": "диагностика",
     "synonyms": ["КТ лёгких", "компьютерная томография грудная клетка", "CT chest"]},
    {"id": "svc_038", "name_ru": "ФГДС (гастроскопия)", "category": "диагностика", "specialty": "гастроэнтерология",
     "synonyms": ["ФГДС", "гастроскопия", "эзофагогастродуоденоскопия", "ЭГДС"]},
    {"id": "svc_039", "name_ru": "Суточное мониторирование АД", "category": "диагностика", "specialty": "кардиология",
     "synonyms": ["СМАД", "суточный монитор давления", "холтер АД"]},
    {"id": "svc_040", "name_ru": "ЭхоКГ (эхокардиография)", "category": "диагностика", "specialty": "кардиология",
     "synonyms": ["ЭхоКГ", "ЭХОКГ", "эхокардиограмма", "УЗИ сердца"]},
    # Приёмы
    {"id": "svc_041", "name_ru": "Приём терапевта первичный", "category": "приём", "specialty": "терапия",
     "synonyms": ["терапевт", "приём терапевта", "консультация терапевта", "осмотр терапевта"]},
    {"id": "svc_042", "name_ru": "Приём педиатра первичный", "category": "приём", "specialty": "педиатрия",
     "synonyms": ["педиатр", "детский врач", "консультация педиатра"]},
    {"id": "svc_043", "name_ru": "Приём гинеколога первичный", "category": "приём", "specialty": "гинекология",
     "synonyms": ["гинеколог", "консультация гинеколога", "женский врач"]},
    {"id": "svc_044", "name_ru": "Приём кардиолога первичный", "category": "приём", "specialty": "кардиология",
     "synonyms": ["кардиолог", "консультация кардиолога"]},
    {"id": "svc_045", "name_ru": "Приём эндокринолога первичный", "category": "приём", "specialty": "эндокринология",
     "synonyms": ["эндокринолог", "консультация эндокринолога"]},
    {"id": "svc_046", "name_ru": "Приём невролога первичный", "category": "приём", "specialty": "неврология",
     "synonyms": ["невролог", "консультация невролога", "нейролог"]},
    {"id": "svc_047", "name_ru": "Приём уролога первичный", "category": "приём", "specialty": "урология",
     "synonyms": ["уролог", "консультация уролога"]},
    {"id": "svc_048", "name_ru": "Приём хирурга первичный", "category": "приём", "specialty": "хирургия",
     "synonyms": ["хирург", "консультация хирурга"]},
    {"id": "svc_049", "name_ru": "Приём дерматолога первичный", "category": "приём", "specialty": "дерматология",
     "synonyms": ["дерматолог", "консультация дерматолога", "кожный врач"]},
    {"id": "svc_050", "name_ru": "Приём офтальмолога первичный", "category": "приём", "specialty": "офтальмология",
     "synonyms": ["офтальмолог", "окулист", "консультация офтальмолога"]},
    # Additional
    {"id": "svc_051", "name_ru": "Тироксин свободный (Т4 св.)", "category": "лаборатория", "specialty": "эндокринология",
     "synonyms": ["Т4", "T4", "свободный тироксин", "FT4"]},
    {"id": "svc_052", "name_ru": "Трийодтиронин свободный (Т3 св.)", "category": "лаборатория", "specialty": "эндокринология",
     "synonyms": ["Т3", "T3", "свободный трийодтиронин", "FT3"]},
    {"id": "svc_053", "name_ru": "Антитела к ТПО", "category": "лаборатория", "specialty": "эндокринология",
     "synonyms": ["АТ-ТПО", "антиТПО", "anti-TPO", "тиреопероксидаза"]},
    {"id": "svc_054", "name_ru": "Инсулин базальный", "category": "лаборатория", "specialty": "эндокринология",
     "synonyms": ["инсулин", "insulin", "инсулин натощак"]},
    {"id": "svc_055", "name_ru": "ЛПНП холестерин", "category": "лаборатория", "specialty": "кардиология",
     "synonyms": ["ЛПНП", "LDL", "холестерин низкой плотности", "плохой холестерин"]},
    {"id": "svc_056", "name_ru": "ЛПВП холестерин", "category": "лаборатория", "specialty": "кардиология",
     "synonyms": ["ЛПВП", "HDL", "хороший холестерин", "холестерин высокой плотности"]},
    {"id": "svc_057", "name_ru": "Триглицериды", "category": "лаборатория", "specialty": "кардиология",
     "synonyms": ["ТГ", "TG", "triglycerides", "триглицеролы"]},
    {"id": "svc_058", "name_ru": "Лейкоцитарная формула", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["лейкоформула", "дифференциальный подсчёт лейкоцитов", "WBC differential"]},
    {"id": "svc_059", "name_ru": "ОЖСС (общая железосвязывающая способность)", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["ОЖСС", "TIBC", "железосвязывающая способность"]},
    {"id": "svc_060", "name_ru": "Щелочная фосфатаза", "category": "лаборатория", "specialty": "лаборатория",
     "synonyms": ["ЩФ", "ALP", "alkaline phosphatase", "щелочная фосфотаза"]},
]

# ─────────────────────────────────────────────
# Demo price data (history + current)
# ─────────────────────────────────────────────
DEMO_PRICES_2024 = [
    # clinic_01 historical (2024 Word doc prices)
    {"clinic_id": "clinic_01", "service_id": "svc_001", "price": 2800},
    {"clinic_id": "clinic_01", "service_id": "svc_002", "price": 7200},
    {"clinic_id": "clinic_01", "service_id": "svc_003", "price": 1100},
    {"clinic_id": "clinic_01", "service_id": "svc_031", "price": 10500},
    {"clinic_id": "clinic_01", "service_id": "svc_034", "price": 4500},
    {"clinic_id": "clinic_01", "service_id": "svc_041", "price": 5000},
    # clinic_02 historical
    {"clinic_id": "clinic_02", "service_id": "svc_001", "price": 2600},
    {"clinic_id": "clinic_02", "service_id": "svc_002", "price": 6800},
    {"clinic_id": "clinic_02", "service_id": "svc_003", "price": 1000},
    {"clinic_id": "clinic_02", "service_id": "svc_041", "price": 4500},
]

DEMO_PRICES_2026 = [
    # clinic_01 — 2026 current
    {"clinic_id": "clinic_01", "service_id": "svc_001", "price": 3500, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_002", "price": 8500, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_003", "price": 1400, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_004", "price": 850, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_005", "price": 950, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_006", "price": 3400, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_007", "price": 650, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_008", "price": 650, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_031", "price": 12000, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_034", "price": 5500, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_035", "price": 6000, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_041", "price": 6500, "score": 100},
    {"clinic_id": "clinic_01", "service_id": "svc_042", "price": 6000, "score": 100},
    # clinic_02
    {"clinic_id": "clinic_02", "service_id": "svc_001", "price": 3200, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_002", "price": 7800, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_003", "price": 1250, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_004", "price": 800, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_005", "price": 880, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_006", "price": 3200, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_031", "price": 11500, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_034", "price": 5000, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_041", "price": 5800, "score": 100},
    {"clinic_id": "clinic_02", "service_id": "svc_043", "price": 6500, "score": 100},
    # clinic_03 (Астана)
    {"clinic_id": "clinic_03", "service_id": "svc_001", "price": 3000, "score": 100},
    {"clinic_id": "clinic_03", "service_id": "svc_002", "price": 7500, "score": 100},
    {"clinic_id": "clinic_03", "service_id": "svc_003", "price": 1150, "score": 100},
    {"clinic_id": "clinic_03", "service_id": "svc_006", "price": 3100, "score": 100},
    {"clinic_id": "clinic_03", "service_id": "svc_014", "price": 5500, "score": 100},
    {"clinic_id": "clinic_03", "service_id": "svc_031", "price": 10800, "score": 100},
    {"clinic_id": "clinic_03", "service_id": "svc_034", "price": 5200, "score": 100},
    {"clinic_id": "clinic_03", "service_id": "svc_041", "price": 6000, "score": 100},
    # clinic_04 (Астана)
    {"clinic_id": "clinic_04", "service_id": "svc_001", "price": 3100, "score": 100},
    {"clinic_id": "clinic_04", "service_id": "svc_002", "price": 8000, "score": 100},
    {"clinic_id": "clinic_04", "service_id": "svc_003", "price": 1300, "score": 100},
    {"clinic_id": "clinic_04", "service_id": "svc_034", "price": 4800, "score": 100},
    {"clinic_id": "clinic_04", "service_id": "svc_041", "price": 5500, "score": 100},
    # clinic_05 (Шымкент)
    {"clinic_id": "clinic_05", "service_id": "svc_001", "price": 2900, "score": 100},
    {"clinic_id": "clinic_05", "service_id": "svc_002", "price": 7000, "score": 100},
    {"clinic_id": "clinic_05", "service_id": "svc_003", "price": 1100, "score": 100},
    {"clinic_id": "clinic_05", "service_id": "svc_034", "price": 4600, "score": 100},
    {"clinic_id": "clinic_05", "service_id": "svc_041", "price": 5000, "score": 100},
    # clinic_06 (Лаб Плюс — самая дешёвая для демо)
    {"clinic_id": "clinic_06", "service_id": "svc_001", "price": 2800, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_002", "price": 7200, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_003", "price": 1050, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_004", "price": 750, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_005", "price": 850, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_006", "price": 2900, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_007", "price": 580, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_008", "price": 580, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_009", "price": 520, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_010", "price": 2600, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_011", "price": 1300, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_012", "price": 1600, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_013", "price": 3200, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_014", "price": 4800, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_026", "price": 380, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_027", "price": 3800, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_028", "price": 620, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_031", "price": 9800, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_032", "price": 6500, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_034", "price": 4200, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_035", "price": 5000, "score": 100},
    {"clinic_id": "clinic_06", "service_id": "svc_041", "price": 5500, "score": 100},
    # clinic_07
    {"clinic_id": "clinic_07", "service_id": "svc_001", "price": 3100, "score": 100},
    {"clinic_id": "clinic_07", "service_id": "svc_002", "price": 7600, "score": 100},
    {"clinic_id": "clinic_07", "service_id": "svc_003", "price": 1200, "score": 100},
    {"clinic_id": "clinic_07", "service_id": "svc_004", "price": 820, "score": 100},
    {"clinic_id": "clinic_07", "service_id": "svc_014", "price": 5100, "score": 100},
    {"clinic_id": "clinic_07", "service_id": "svc_031", "price": 10500, "score": 100},
    {"clinic_id": "clinic_07", "service_id": "svc_034", "price": 4900, "score": 100},
    {"clinic_id": "clinic_07", "service_id": "svc_041", "price": 5800, "score": 100},
    # clinic_08
    {"clinic_id": "clinic_08", "service_id": "svc_001", "price": 3100, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_002", "price": 7800, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_003", "price": 1350, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_004", "price": 900, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_006", "price": 3300, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_014", "price": 5300, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_031", "price": 10500, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_034", "price": 5000, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_041", "price": 6200, "score": 100},
    {"clinic_id": "clinic_08", "service_id": "svc_043", "price": 7000, "score": 100},
]


def seed():
    """Populate database with demo data."""
    from datetime import datetime

    init_db()
    print("[*] Seeding MedIntel database...")

    with db_session() as db:
        # Insert clinics
        for c in DEMO_CLINICS:
            if not db.query(Clinic).filter(Clinic.clinic_id == c["clinic_id"]).first():
                db.add(Clinic(**c))
        print(f"  [+] {len(DEMO_CLINICS)} clinics added")

        # Insert services
        for s in DEMO_SERVICES:
            synonyms = s.pop("synonyms", [])
            if not db.query(Service).filter(Service.id == s["id"]).first():
                db.add(Service(**s, synonyms=json.dumps(synonyms, ensure_ascii=False)))
        print(f"  [+] {len(DEMO_SERVICES)} services added")

        # Insert 2024 historical prices
        from .models import PriceHistory
        for p in DEMO_PRICES_2024:
            db.add(PriceHistory(
                service_id=p["service_id"],
                clinic_id=p["clinic_id"],
                price_kzt=p["price"],
                effective_date=datetime(2024, 1, 1),
                source_year=2024,
                source_file="demo_seed_2024",
                source_type="document",
            ))
        print(f"  [+] {len(DEMO_PRICES_2024)} historical prices (2024) added")

        # Insert current prices
        from .models import Price
        from datetime import timezone
        for p in DEMO_PRICES_2026:
            existing = db.query(Price).filter_by(
                service_id=p["service_id"],
                clinic_id=p["clinic_id"],
            ).first()
            if not existing:
                db.add(Price(
                    service_id=p["service_id"],
                    clinic_id=p["clinic_id"],
                    price_kzt=p["price"],
                    source_type="document",
                    source_file="demo_seed_2026",
                    source_year=2026,
                    match_score=p.get("score", 100.0),
                    match_method="exact",
                    raw_name=None,
                ))
        print(f"  [+] {len(DEMO_PRICES_2026)} current prices (2026) added")

    print("\n[OK] Seed complete! Run: uvicorn app.main:app --reload")


if __name__ == "__main__":
    seed()

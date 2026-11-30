import json
import math
from pathlib import Path
from typing import Dict, Any

import streamlit as st


# -----------------------------
# Page configuration and styling
# -----------------------------
st.set_page_config(
    page_title="Health Age | العمر الصحي",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def tr(ar: str, en: str) -> str:
    return ar if st.session_state.get("lang", "en") == "ar" else en


def inject_css() -> None:
    direction = "rtl" if st.session_state.get("lang", "en") == "ar" else "ltr"
    st.markdown(
        f"""
        <style>
        :root {{ --primary:#2563eb; --primary-dark:#123b78; --ink:#172033; --muted:#64748b; --soft:#eff6ff; --line:#dbe5f3; }}
        .stApp {{ background: radial-gradient(circle at 8% 0%,#eaf3ff 0,#f8fbff 30%,#ffffff 62%); color:var(--ink); }}
        .block-container {{ max-width: 1180px; padding-top: 1.25rem; padding-bottom: 3rem; }}
        [data-testid="stSidebar"] {{ display:none; }}
        .hero {{ direction:{direction}; position:relative; overflow:hidden; background:linear-gradient(125deg,#0c3268 0%,#1454a4 48%,#2c6df2 100%); color:white; border-radius:26px; padding:32px 36px; margin-bottom:18px; box-shadow:0 18px 45px rgba(22,76,151,.22); }}
        .hero:after {{ content:""; position:absolute; width:230px; height:230px; border:1px solid rgba(255,255,255,.16); border-radius:50%; right:-62px; top:-92px; box-shadow:0 0 0 22px rgba(255,255,255,.04),0 0 0 45px rgba(255,255,255,.03); }}
        .hero h1 {{ margin:0 0 8px 0; font-size:2.35rem; letter-spacing:-.03em; position:relative; z-index:1; }}
        .hero p {{ margin:0; opacity:.9; font-size:1.05rem; position:relative; z-index:1; }}
        .step-card {{ direction:{direction}; background:white; border:1px solid var(--line); border-radius:18px; padding:18px 22px; margin:12px 0; box-shadow:0 4px 16px rgba(15,23,42,.04); }}
        .stepper-shell {{ direction:ltr; background:rgba(255,255,255,.92); border:1px solid var(--line); border-radius:20px; padding:13px 15px 10px; margin:8px 0 26px; box-shadow:0 8px 22px rgba(30,64,125,.07); position:sticky; top:8px; z-index:20; backdrop-filter:blur(12px); }}
        .stepper {{ display:flex; align-items:flex-start; justify-content:space-between; gap:8px; }}
        .step-item {{ flex:1; min-width:0; text-align:center; position:relative; color:#94a3b8; font-size:.78rem; font-weight:600; }}
        .step-item:not(:last-child):after {{ content:""; position:absolute; height:3px; background:#e2e8f0; top:16px; left:58%; right:-50%; z-index:0; border-radius:8px; }}
        .step-item.done:not(:last-child):after {{ background:#60a5fa; }}
        .step-dot {{ width:34px; height:34px; display:flex; align-items:center; justify-content:center; margin:0 auto 7px; border-radius:50%; background:#f1f5f9; border:2px solid #d8e2ef; position:relative; z-index:1; color:#64748b; font-weight:800; }}
        .step-item.active {{ color:#1d4ed8; }}
        .step-item.active .step-dot {{ background:#2563eb; border-color:#2563eb; color:white; box-shadow:0 0 0 5px #dbeafe; }}
        .step-item.done {{ color:#2563eb; }}
        .step-item.done .step-dot {{ background:#dbeafe; border-color:#60a5fa; color:#1d4ed8; }}
        .step-label {{ display:block; direction:{direction}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
        .metric-card {{ direction:{direction}; background:#fff; border:1px solid #dbeafe; border-radius:18px; padding:20px; text-align:center; height:100%; }}
        .metric-value {{ font-size:2.2rem; font-weight:800; color:#1d4ed8; }}
        .metric-label {{ color:#64748b; font-size:.95rem; }}
        .scenario-card {{ direction:{direction}; background:#f8fbff; border:1px solid #dbeafe; border-radius:16px; padding:15px 18px; margin:8px 0 15px; }}
        .scenario-card strong {{ color:#1e3a8a; }}
        .number-ltr {{ direction:ltr; unicode-bidi:isolate; display:inline-block; }}
        .notice {{ direction:{direction}; background:#eff6ff; border-right:4px solid #2563eb; border-left:0; border-radius:10px; padding:12px 16px; color:#1e3a8a; margin:12px 0; }}
        .warning {{ direction:{direction}; background:#fff7ed; border-right:4px solid #f97316; border-left:0; border-radius:10px; padding:12px 16px; color:#9a3412; margin:12px 0; }}
        .slider-range {{ direction:ltr; display:flex; justify-content:space-between; color:#64748b; font-size:.78rem; margin-top:-10px; margin-bottom:12px; padding:0 8px; }}
        .footer {{ direction:{direction}; color:#64748b; font-size:.85rem; text-align:center; margin-top:28px; padding:12px; }}
        .rtl {{ direction:{direction}; text-align:{"right" if direction == "rtl" else "left"}; }}
        div[data-testid="stProgress"] {{ display:none; }}
        .stApp, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ color:var(--ink); }}
        .hero, .hero h1, .hero p {{ color:white !important; }}
        div[data-testid="stWidgetLabel"],
        div[data-testid="stWidgetLabel"] p,
        div[data-testid="stWidgetLabel"] span,
        div[data-testid="stRadio"] label,
        div[data-testid="stRadio"] label p,
        div[data-testid="stRadio"] label span,
        div[data-testid="stCheckbox"] label,
        div[data-testid="stCheckbox"] label p,
        div[data-testid="stCheckbox"] label span {{ color:var(--ink) !important; }}
        .stButton > button,
        .stDownloadButton > button {{
            min-height:46px; border-radius:12px; border:1px solid #cbdcf5;
            background:#ffffff !important; color:var(--ink) !important;
            font-weight:700; transition:all .18s ease;
        }}
        .stButton > button p,
        .stDownloadButton > button p {{ color:inherit !important; }}
        .stButton > button:hover,
        .stDownloadButton > button:hover {{
            transform:translateY(-1px); border-color:#2563eb;
            background:#f8fbff !important; color:var(--primary-dark) !important;
            box-shadow:0 6px 15px rgba(37,99,235,.14);
        }}
        .stButton > button[kind="primary"],
        .stButton > button[data-testid="stBaseButton-primary"] {{
            background:linear-gradient(135deg,#1d4ed8,#2563eb) !important;
            color:white !important; border:0 !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stButton > button[data-testid="stBaseButton-primary"]:hover {{
            background:linear-gradient(135deg,#1e40af,#1d4ed8) !important;
            color:white !important;
        }}
        div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {{
            border-radius:12px; border-color:#cbd5e1;
            background:#ffffff !important; color:var(--ink) !important;
        }}
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] svg,
        div[data-baseweb="input"] input {{ color:var(--ink) !important; fill:var(--ink) !important; }}
        div[data-testid="stNumberInput"] button {{
            background:#f8fbff !important; color:var(--ink) !important; border-color:#cbd5e1 !important;
        }}
        div[data-testid="stSlider"] {{ padding-top:8px; padding-bottom:4px; direction:ltr !important; }}
        div[data-testid="stSlider"] > div {{ direction:ltr !important; }}
        div[data-testid="stSlider"] [data-baseweb="slider"] {{ direction:ltr !important; }}
        div[data-testid="stSlider"] [data-baseweb="slider"] > div {{ direction:ltr !important; }}
        div[data-testid="stSlider"] [role="slider"] {{ direction:ltr !important; }}
        div[data-testid="stSlider"] label {{ direction:{direction}; text-align:{"right" if direction == "rtl" else "left"}; font-weight:650; }}
        @media (max-width: 700px) {{
            .block-container {{ padding-left:1rem; padding-right:1rem; }}
            .hero {{ padding:25px 22px; }}
            .hero h1 {{ font-size:1.75rem; }}
            .stepper-shell {{ position:relative; top:0; padding-left:7px; padding-right:7px; }}
            .step-label {{ font-size:.66rem; }}
            .step-dot {{ width:29px; height:29px; font-size:.75rem; }}
            .step-item:not(:last-child):after {{ top:14px; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# -----------------------------
# State and prediction adapter
# -----------------------------
def init_state() -> None:
    defaults = {
        "lang": "en",
        "step": 1,
        "profile": {},
        "prediction": None,
        "simulation": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def activity_score(frequency: str, duration: str, intensity: str) -> int:
    return {"none": 0, "once": 1, "two_three": 2, "daily": 3}[frequency] + {
        "short": 0, "long": 1
    }[duration] + {"easy": 0, "moderate": 1, "hard": 2}[intensity]


def activity_level(score: int) -> str:
    if score <= 1:
        return "Low"
    if score <= 4:
        return "Moderate"
    return "High"


def bmi_category(bmi: float) -> str:
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25:
        return "Normal"
    if bmi < 30:
        return "Overweight"
    return "Obesity"


def demo_predict(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Fallback predictor used until the trained model/preprocessor is supplied.

    This is intentionally marked as a demo estimate. Replace this function with
    the real FT-Transformer inference pipeline in model_adapter.py.
    """
    age = float(profile.get("chronological_age", 35))
    bmi = float(profile.get("bmi", 23))
    score = int(profile.get("activity_score", 2))
    value = age
    if bmi >= 30:
        value += 2.2
    elif bmi >= 25:
        value += 0.8
    elif bmi < 18.5:
        value += 0.5
    value += {"Low": 1.4, "Moderate": 0.0, "High": -1.1}.get(profile.get("activity_level", "Moderate"), 0)
    value += {"Insomnia": 1.3, "Excessive": 0.7, "Normal": 0.0}.get(profile.get("sleep", "Normal"), 0)
    value += {"High": 1.2, "Moderate": 0.4, "Low": 0.0}.get(profile.get("stress", "Low"), 0)
    value += {"Current": 1.5, "Former": 0.5, "Never": 0.0}.get(profile.get("smoking", "Never"), 0)
    if profile.get("diet") == "High-Fat":
        value += 0.8
    elif profile.get("diet") in ("Balanced", "Vegetarian"):
        value -= 0.3
    value = max(18.0, min(90.0, value))
    factors = []
    if bmi >= 25:
        factors.append((tr("مؤشر كتلة الجسم", "BMI"), 0.28))
    if profile.get("activity_level") == "Low":
        factors.append((tr("النشاط البدني", "Physical activity"), 0.24))
    if profile.get("sleep") != "Normal":
        factors.append((tr("جودة النوم", "Sleep quality"), 0.20))
    if profile.get("stress") == "High":
        factors.append((tr("مستوى التوتر", "Stress level"), 0.16))
    if profile.get("smoking") == "Current":
        factors.append((tr("التدخين", "Smoking"), 0.12))
    if not factors:
        factors = [(tr("النشاط البدني", "Physical activity"), 0.28), (tr("النوم", "Sleep"), 0.22), (tr("BMI", "BMI"), 0.18)]
    return {"predicted_age": round(value, 1), "factors": factors[:5], "demo": True}


def predict(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Try the real adapter first; otherwise provide a clearly-labelled demo result."""
    try:
        from model_adapter import predict_with_model
        result = predict_with_model(profile)
        if result is not None:
            result["demo"] = False
            return result
    except Exception:
        pass
    return demo_predict(profile)


def recommendations(profile: Dict[str, Any]) -> list[str]:
    result = []
    if profile.get("activity_level") == "Low":
        result.append(tr("زد النشاط تدريجيًا، وابدأ بمشي خفيف عدة مرات أسبوعيًا.", "Gradually increase activity, starting with light walking several times per week."))
    if profile.get("sleep") != "Normal":
        result.append(tr("حاول تثبيت وقت النوم وتقليل المنبهات قبل النوم.", "Keep a consistent sleep schedule and reduce stimulants before bedtime."))
    if profile.get("stress") == "High":
        result.append(tr("جرّب تمارين التنفس أو فترات راحة قصيرة، واستشر مختصًا عند استمرار الضغط.", "Try breathing exercises or short breaks, and seek professional support if stress persists."))
    if profile.get("smoking") == "Current":
        result.append(tr("الإقلاع عن التدخين من أهم الخطوات القابلة للتعديل لصحة أفضل.", "Quitting smoking is one of the most important modifiable steps for better health."))
    if profile.get("bmi", 0) >= 25:
        result.append(tr("ناقش خطة مناسبة للنشاط والغذاء مع مختص صحي بدل اتباع حمية قاسية.", "Discuss an appropriate activity and nutrition plan with a health professional instead of using extreme diets."))
    if not result:
        result.append(tr("استمر على عاداتك المتوازنة، وراجع مؤشراتك الصحية بشكل دوري.", "Maintain your balanced habits and review your health indicators periodically."))
    return result


# -----------------------------
# UI helpers
# -----------------------------
def header() -> None:
    c1, c2 = st.columns([5, 1])
    with c1:
        st.markdown(
            f'<div class="hero"><h1>{tr("العمر الصحي التقديري", "Estimated Health Age")}</h1><p>{tr("نظام تعليمي لدعم فهم أثر نمط الحياة على المؤشرات الصحية.", "An educational system for understanding how lifestyle relates to health indicators.")}</p></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.write(" ")
        if st.button("English" if st.session_state.lang == "ar" else "العربية", use_container_width=True):
            st.session_state.lang = "en" if st.session_state.lang == "ar" else "ar"
            st.rerun()


def step_nav() -> None:
    labels = [
        tr("البيانات الأساسية", "Basics"),
        tr("القياسات الجسدية", "Body metrics"),
        tr("النشاط واللياقة", "Activity"),
        tr("العادات اليومية", "Lifestyle"),
        tr("المؤشرات الحيوية", "Vitals"),
    ]
    icons = ["♙", "◈", "↗", "☼", "♥"]
    items = []
    for index, label in enumerate(labels, start=1):
        state = "active" if index == st.session_state.step else ("done" if index < st.session_state.step else "")
        mark = "✓" if index < st.session_state.step else icons[index - 1]
        items.append(f'<div class="step-item {state}"><div class="step-dot">{mark}</div><span class="step-label">{label}</span></div>')
    st.markdown(f'<div class="stepper-shell"><div class="stepper">{"".join(items)}</div><div style="text-align:center;color:#64748b;font-size:.82rem;margin-top:11px">{tr(f"الخطوة {st.session_state.step} من 5 — {labels[st.session_state.step - 1]}", f"Step {st.session_state.step} of 5 — {labels[st.session_state.step - 1]}")}</div></div>', unsafe_allow_html=True)


def next_button() -> bool:
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.session_state.step > 1 and st.button(tr("السابق", "Back"), use_container_width=True):
            st.session_state.step -= 1
            st.rerun()
    with col2:
        label = tr("عرض النتيجة", "Show result") if st.session_state.step == 5 else tr("التالي", "Next")
        if st.button(label, type="primary", use_container_width=True):
            if st.session_state.step < 5:
                st.session_state.step += 1
            else:
                st.session_state.prediction = predict(st.session_state.profile)
                st.session_state.simulation = None
                for sim_key in [k for k in list(st.session_state.keys()) if k.startswith("simulation_")]:
                    del st.session_state[sim_key]
                st.session_state.step = 6
            st.rerun()
    return True


# -----------------------------
# Screens
# -----------------------------
def screen_basics() -> None:
    st.markdown(f"### {tr('1. البيانات الأساسية', '1. Basic information')}")
    st.markdown(f'<div class="notice">{tr("لن نُدخل عمرك في معادلة التنبؤ؛ سنستخدمه فقط لمقارنة النتيجة بأقرانك في العمر نفسه.", "Your chronological age is not used as a model input; it is used only to compare your result with peers of the same age.")}</div>', unsafe_allow_html=True)
    p = st.session_state.profile
    gender_options = {"Female": tr("أنثى", "Female"), "Male": tr("ذكر", "Male")}
    selected = st.selectbox(tr("الجنس", "Gender"), list(gender_options), format_func=lambda x: gender_options[x], index=0 if p.get("gender", "Female") == "Female" else 1)
    st.session_state.setdefault("input_chronological_age", int(p.get("chronological_age", 30)))
    age = st.slider(tr("العمر الزمني", "Chronological age"), 18, 85, key="input_chronological_age")
    st.markdown(f'<div class="slider-range"><span>18</span><span>{tr("العمر الحالي", "Current age")}: <b>{age}</b></span><span>85</span></div>', unsafe_allow_html=True)
    p.update(gender=selected, chronological_age=age)
    st.session_state.profile = p
    next_button()


def screen_body() -> None:
    st.markdown(f"### {tr('2. القياسات الجسدية', '2. Body measurements')}")
    p = st.session_state.profile
    st.session_state.setdefault("input_height", int(p.get("height", 170)))
    height = st.slider(tr("الطول (سم)", "Height (cm)"), 140, 210, key="input_height")
    st.markdown(f'<div class="slider-range"><span>140 cm</span><span>{tr("الطول الحالي", "Current height")}: <b>{height} cm</b></span><span>210 cm</span></div>', unsafe_allow_html=True)
    st.session_state.setdefault("input_weight", int(p.get("weight", 70)))
    weight = st.slider(tr("الوزن (كجم)", "Weight (kg)"), 35, 160, key="input_weight")
    st.markdown(f'<div class="slider-range"><span>35 kg</span><span>{tr("الوزن الحالي", "Current weight")}: <b>{weight} kg</b></span><span>160 kg</span></div>', unsafe_allow_html=True)
    bmi = weight / ((height / 100) ** 2)
    p.update(height=height, weight=weight, bmi=round(bmi, 1), bmi_category=bmi_category(bmi))
    st.session_state.profile = p
    a, b = st.columns(2)
    with a:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{bmi:.1f}</div><div class="metric-label">BMI / {tr("مؤشر كتلة الجسم", "Body Mass Index")}</div></div>', unsafe_allow_html=True)
    with b:
        st.markdown(f'<div class="metric-card"><div class="metric-value" style="font-size:1.55rem">{tr(bmi_category(bmi), bmi_category(bmi))}</div><div class="metric-label">{tr("التصنيف التقريبي", "Approximate category")}</div></div>', unsafe_allow_html=True)
    next_button()


def screen_activity() -> None:
    st.markdown(f"### {tr('3. النشاط البدني واللياقة', '3. Physical activity and fitness')}")
    p = st.session_state.profile
    freq = st.radio(tr("كم مرة تتمرن أسبوعيًا؟", "How often do you exercise per week?"), ["none", "once", "two_three", "daily"], format_func=lambda x: {"none": tr("غالبًا لا أتمرن", "Rarely or never"), "once": tr("مرة واحدة", "Once"), "two_three": tr("مرتان إلى ثلاث", "Two to three times"), "daily": tr("تقريبًا يوميًا", "Almost daily")}[x], horizontal=True, index=["none", "once", "two_three", "daily"].index(p.get("frequency", "two_three")))
    duration = st.radio(tr("مدة الجلسة غالبًا", "Typical session duration"), ["short", "long"], format_func=lambda x: {"short": tr("أقل من 30 دقيقة", "Less than 30 minutes"), "long": tr("30 دقيقة أو أكثر", "30 minutes or more")}[x], horizontal=True, index=0 if p.get("duration", "long") == "short" else 1)
    intensity = st.radio(tr("شدة التمرين المعتادة", "Typical exercise intensity"), ["easy", "moderate", "hard"], format_func=lambda x: {"easy": tr("خفيفة", "Easy"), "moderate": tr("متوسطة", "Moderate"), "hard": tr("بكامل الطاقة", "Hard")}[x], horizontal=True, index=["easy", "moderate", "hard"].index(p.get("intensity", "moderate")))
    score = activity_score(freq, duration, intensity)
    level = activity_level(score)
    p.update(frequency=freq, duration=duration, intensity=intensity, activity_score=score, activity_level=level)
    st.session_state.profile = p
    st.markdown(f'<div class="notice">{tr("مستوى النشاط المحسوب: ", "Calculated activity level: ")}<b>{level}</b> ({score}/6)</div>', unsafe_allow_html=True)
    next_button()


def screen_lifestyle() -> None:
    st.markdown(f"### {tr('4. العادات اليومية ونمط الحياة', '4. Daily habits and lifestyle')}")
    p = st.session_state.profile
    def radio(key, ar, en, options, labels):
        current = p.get(key, options[0])
        value = st.radio(tr(ar, en), options, format_func=lambda x: labels[x], horizontal=True, index=options.index(current))
        p[key] = value
    radio("sleep", "كيف تصف جودة نومك؟", "How would you describe your sleep?", ["Normal", "Insomnia", "Excessive"], {"Normal": tr("منتظم ومريح", "Regular and restful"), "Insomnia": tr("متقطع أو أرق", "Interrupted or insomnia"), "Excessive": tr("طويل مع خمول", "Long with fatigue")})
    radio("stress", "ما مستوى التوتر غالبًا؟", "Typical stress level", ["Low", "Moderate", "High"], {"Low": tr("منخفض", "Low"), "Moderate": tr("متوسط", "Moderate"), "High": tr("مرتفع", "High")})
    radio("diet", "كيف تصف نظامك الغذائي؟", "Typical diet", ["Balanced", "High-Fat", "Low-Carb", "Vegetarian"], {"Balanced": tr("متوازن", "Balanced"), "High-Fat": tr("غني بالدهون والوجبات السريعة", "High-fat / fast food"), "Low-Carb": tr("قليل الكربوهيدرات", "Low-carb"), "Vegetarian": tr("نباتي", "Vegetarian")})
    radio("smoking", "ما علاقتك بالتدخين؟", "Smoking status", ["Never", "Former", "Current"], {"Never": tr("لم أدخن", "Never"), "Former": tr("مدخن سابق", "Former smoker"), "Current": tr("مدخن حاليًا", "Current smoker")})
    radio("alcohol", "استهلاك الكحول (اختياري)", "Alcohol consumption (optional)", ["None", "Occasional", "Frequent"], {"None": tr("لا أستهلك", "None"), "Occasional": tr("نادرًا", "Occasional"), "Frequent": tr("بانتظام", "Frequent")})
    st.session_state.profile = p
    next_button()


def screen_vitals() -> None:
    st.markdown(f"### {tr('5. المؤشرات الحيوية والفحوصات', '5. Vitals and optional tests')}")
   
    p = st.session_state.profile
    bp_mode = st.selectbox(
        tr("كيف تريد إدخال ضغط الدم؟", "How would you like to enter blood pressure?"),
        ["unknown", "normal", "manual"],
        index=["unknown", "normal", "manual"].index(p.get("bp_mode", "manual")),
        format_func=lambda x: {
            "unknown": tr("لا أعرف القراءة", "I do not know the reading"),
            "normal": tr("قراءة طبيعية تقريبًا (120/80)", "Approximately normal (120/80)"),
            "manual": tr("إدخال القراءة يدويًا", "Enter the reading manually"),
        }[x],
    )
    if bp_mode == "normal":
        systolic, diastolic = 120, 80
        st.info(tr("سيتم استخدام 120/80 كقيمة تقريبية للمعالجة، وليست قراءة طبية فعلية.", "120/80 will be used as an approximate input, not as an actual medical reading."))
    elif bp_mode == "unknown":
        systolic, diastolic = None, None
        st.info(tr("سيتم ترك القيم ناقصة ليعالجها KNNImputer في حزمة النموذج الجديدة.", "The values will remain missing for KNNImputer in the updated model bundle."))
    else:
        c1, c2 = st.columns(2)
        with c1:
            systolic = st.number_input(tr("الضغط الانقباضي", "Systolic blood pressure"), min_value=70, max_value=250, value=int(p.get("systolic_bp") or 120), step=1)
        with c2:
            diastolic = st.number_input(tr("الضغط الانبساطي", "Diastolic blood pressure"), min_value=40, max_value=150, value=int(p.get("diastolic_bp") or 80), step=1)
    p.update(systolic_bp=systolic, diastolic_bp=diastolic)
    p["bp_mode"] = bp_mode
    if systolic is not None and diastolic is not None and systolic <= diastolic:
        st.error(tr("تحقق من أن الضغط الانقباضي أكبر من الضغط الانبساطي.", "Check that systolic pressure is greater than diastolic pressure."))
    elif systolic is not None and diastolic is not None and (systolic >= 180 or diastolic >= 120):
        st.error(tr("تنبيه عاجل: القراءة مرتفعة جدًا. اطلب تقييمًا طبيًا عاجلًا ولا تعتمد على هذه الأداة وحدها.", "Urgent warning: the reading is very high. Seek prompt medical evaluation and do not rely on this tool alone."))
    elif systolic is not None and diastolic is not None and (systolic >= 140 or diastolic >= 90):
        st.warning(tr("تنبيه: القراءة مرتفعة نسبيًا. يُفضّل مراجعة مختص صحي.", "Warning: the reading is relatively high. Consider consulting a health professional."))
    st.session_state.profile = p
    next_button()


def _simulation_controls(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Render hypothetical lifestyle, weight, and blood-pressure inputs for simulation."""
    options_map = {
        "activity_level": (
            tr("مستوى النشاط في السيناريو الجديد", "Activity level in the new scenario"),
            ["Low", "Moderate", "High"],
            {"Low": tr("منخفض", "Low"), "Moderate": tr("متوسط", "Moderate"), "High": tr("مرتفع", "High")},
            "Moderate",
        ),
        "sleep": (
            tr("جودة النوم في السيناريو الجديد", "Sleep quality in the new scenario"),
            ["Insomnia", "Normal", "Excessive"],
            {"Insomnia": tr("أرق/متقطع", "Insomnia"), "Normal": tr("منتظم", "Normal"), "Excessive": tr("طويل مع خمول", "Excessive")},
            "Normal",
        ),
        "stress": (
            tr("مستوى التوتر في السيناريو الجديد", "Stress level in the new scenario"),
            ["Low", "Moderate", "High"],
            {"Low": tr("منخفض", "Low"), "Moderate": tr("متوسط", "Moderate"), "High": tr("مرتفع", "High")},
            "Low",
        ),
        "diet": (
            tr("النظام الغذائي في السيناريو الجديد", "Diet in the new scenario"),
            ["Balanced", "High-Fat", "Low-Carb", "Vegetarian"],
            {"Balanced": tr("متوازن", "Balanced"), "High-Fat": tr("غني بالدهون والوجبات السريعة", "High-fat / fast food"), "Low-Carb": tr("قليل الكربوهيدرات", "Low-carb"), "Vegetarian": tr("نباتي", "Vegetarian")},
            "Balanced",
        ),
        "smoking": (
            tr("حالة التدخين في السيناريو الجديد", "Smoking status in the new scenario"),
            ["Never", "Former", "Current"],
            {"Never": tr("لم أدخن", "Never"), "Former": tr("مدخن سابق", "Former smoker"), "Current": tr("مدخن حاليًا", "Current smoker")},
            "Never",
        ),
        "alcohol": (
            tr("استهلاك الكحول في السيناريو الجديد", "Alcohol consumption in the new scenario"),
            ["None", "Occasional", "Frequent"],
            {"None": tr("لا أستهلك", "None"), "Occasional": tr("نادرًا", "Occasional"), "Frequent": tr("بانتظام", "Frequent")},
            "None",
        ),
    }

    simulated = dict(profile)
    selected_labels = {}
    keys = list(options_map.keys())
    for i in range(0, len(keys), 2):
        cols = st.columns(2)
        for col, key in zip(cols, keys[i : i + 2]):
            label, choices, labels, default_val = options_map[key]
            current = profile.get(key, default_val)
            idx = choices.index(current) if current in choices else 0
            with col:
                chosen = st.radio(
                    label,
                    choices,
                    index=idx,
                    format_func=lambda x, lbl=labels: lbl[x],
                    horizontal=True,
                    key=f"simulation_{key}_choice",
                )
            simulated[key] = chosen
            selected_labels[key] = labels[chosen]

    height_cm = float(profile.get("height") or 170)
    st.session_state.setdefault("simulation_weight_choice", int(round(float(profile.get("weight") or 70))))
    sim_weight = st.slider(
        tr("الوزن المستهدف في السيناريو (كجم)", "Target weight in scenario (kg)"),
        35,
        160,
        key="simulation_weight_choice",
    )
    sim_bmi = round(sim_weight / ((height_cm / 100.0) ** 2), 1)
    simulated["weight"] = sim_weight
    simulated["bmi"] = sim_bmi
    st.markdown(
        f'<div class="slider-range"><span>35 kg</span><span>{tr("الوزن", "Weight")}: <b>{sim_weight} kg</b> · BMI: <b>{sim_bmi:.1f}</b> ({bmi_category(sim_bmi)})</span><span>160 kg</span></div>',
        unsafe_allow_html=True,
    )

    if st.checkbox(tr("تعديل قراءة ضغط الدم في السيناريو", "Adjust blood pressure in scenario"), value=False, key="simulation_bp_toggle"):
        bp1, bp2 = st.columns(2)
        with bp1:
            simulated["systolic_bp"] = st.number_input(
                tr("الضغط الانقباضي (السيناريو)", "Systolic BP (scenario)"),
                min_value=70,
                max_value=250,
                value=int(profile.get("systolic_bp") or 120),
                step=1,
                key="simulation_sys_bp",
            )
        with bp2:
            simulated["diastolic_bp"] = st.number_input(
                tr("الضغط الانبساطي (السيناريو)", "Diastolic BP (scenario)"),
                min_value=40,
                max_value=150,
                value=int(profile.get("diastolic_bp") or 80),
                step=1,
                key="simulation_dia_bp",
            )

    bp_text = (
        f"{simulated['systolic_bp']}/{simulated['diastolic_bp']}"
        if simulated.get("systolic_bp") is not None and simulated.get("diastolic_bp") is not None
        else tr("غير معروف (KNN)", "Unknown (KNN)")
    )
    st.markdown(
        f'<div class="notice">{tr("القيم المختارة:", "Selected values:")} '
        f'{tr("النشاط", "Activity")}=<b>{selected_labels["activity_level"]}</b> · '
        f'{tr("النوم", "Sleep")}=<b>{selected_labels["sleep"]}</b> · '
        f'{tr("التوتر", "Stress")}=<b>{selected_labels["stress"]}</b> · '
        f'{tr("الغذاء", "Diet")}=<b>{selected_labels["diet"]}</b> · '
        f'{tr("التدخين", "Smoking")}=<b>{selected_labels["smoking"]}</b> · '
        f'{tr("الكحول", "Alcohol")}=<b>{selected_labels["alcohol"]}</b> · '
        f'BMI=<b>{sim_bmi:.1f}</b> · '
        f'{tr("الضغط", "BP")}=<b>{bp_text}</b></div>',
        unsafe_allow_html=True,
    )
    return simulated


def render_lifestyle_simulation(profile: Dict[str, Any], predicted: float, direction: str) -> None:
    st.divider()
    st.markdown(f"### {tr('محاكاة تغيير العادات', 'Lifestyle simulation')}")
    st.markdown(f'<div class="scenario-card">{tr("عدّل ما تشاء من العادات أو الوزن وضغط الدم ثم شغّل المحاكاة. بياناتك الأصلية لا تتغير.", "Adjust any lifestyle habits, weight, or blood pressure and run the simulation. Your original data will not change.")}</div>', unsafe_allow_html=True)
    simulated = _simulation_controls(profile)
    if st.button(tr("تشغيل المحاكاة", "Run simulation"), type="primary"):
        st.session_state.simulation = predict(simulated)
    if st.session_state.simulation:
        sim_age = st.session_state.simulation["predicted_age"]
        sim_delta = sim_age - predicted
        delta_color = "#16a34a" if sim_delta <= 0 else "#ea580c"
        st.markdown(
            f'<div class="scenario-card"><div style="display:flex;gap:14px;flex-wrap:wrap;direction:{direction}">'
            f'<div class="metric-card" style="flex:1;min-width:190px"><div class="metric-value">{predicted:.1f}</div><div class="metric-label">{tr("النتيجة الأصلية", "Original result")}</div></div>'
            f'<div class="metric-card" style="flex:1;min-width:190px"><div class="metric-value">{sim_age:.1f}</div><div class="metric-label">{tr("نتيجة السيناريو الجديد", "New scenario result")}</div></div>'
            f'<div class="metric-card" style="flex:1;min-width:190px"><div class="metric-value number-ltr" style="color:{delta_color}">{sim_delta:+.1f}</div><div class="metric-label">{tr("التغير في تقدير النموذج", "Change in model estimate")}</div></div>'
            f'</div><div style="margin-top:12px;color:#475569;font-size:.9rem">{tr("هذه مقارنة افتراضية لخرج النموذج وليست تغيرًا حقيقيًا في العمر.", "This is a hypothetical comparison of model output, not a real change in age.")}</div></div>',
            unsafe_allow_html=True,
        )


def result_screen() -> None:
    p = st.session_state.profile
    result = st.session_state.prediction or predict(p)
    direction = "rtl" if st.session_state.get("lang", "en") == "ar" else "ltr"
    predicted = float(result["predicted_age"])
    chronological = float(p.get("chronological_age", 30))
    difference = predicted - chronological
    st.markdown(f"### {tr('النتيجة والتوصيات', 'Result and recommendations')}")
    if result.get("demo"):
        st.markdown(f'<div class="warning">{tr("هذه نتيجة تجريبية للواجهة فقط. لم يتم ربط ملف نموذج FT-Transformer الحقيقي بعد.", "This is a UI demo estimate. The real FT-Transformer model file is not connected yet.")}</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{predicted:.1f}</div><div class="metric-label">{tr("العمر الصحي التقديري", "Estimated health age")}</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{chronological:.0f}</div><div class="metric-label">{tr("العمر الزمني", "Chronological age")}</div></div>', unsafe_allow_html=True)
    with c3:
        color = "#16a34a" if difference <= 0 else "#ea580c"
        st.markdown(f'<div class="metric-card"><div class="metric-value" style="color:{color}">{difference:+.1f}</div><div class="metric-label">{tr("الفرق عن العمر الزمني", "Difference from chronological age")}</div></div>', unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        st.markdown(f"#### {tr('العوامل المؤثرة', 'Influential factors')}")
        factor_labels = {
            "BMI": tr("مؤشر كتلة الجسم", "BMI"),
            "Physical activity": tr("النشاط البدني", "Physical activity"),
            "Sleep quality": tr("جودة النوم", "Sleep quality"),
            "Stress level": tr("مستوى التوتر", "Stress level"),
            "Smoking": tr("التدخين", "Smoking"),
            "Diet": tr("النظام الغذائي", "Diet"),
        }
        if not result.get("factors"):
            st.info(tr("لم يتمكن النموذج من استخراج فرق واضح لهذا الملف.", "The model did not produce a clear sensitivity difference for this profile."))
        for name, value in result.get("factors", []):
            st.write(f"**{factor_labels.get(name, name)}**")
            st.progress(float(value), text=f"{value:.0%}")
    with right:
        st.markdown(f"#### {tr('توصيات عامة', 'General recommendations')}")
        for rec in recommendations(p):
            st.markdown(f"- {rec}")
    st.markdown(f'<div class="warning">{tr("هذه الأداة تعليمية وليست تشخيصًا طبيًا. لا تغيّر علاجًا أو قرارًا صحيًا اعتمادًا على النتيجة وحدها.", "This educational tool is not a medical diagnosis. Do not change treatment or make health decisions based on this result alone.")}</div>', unsafe_allow_html=True)
    render_lifestyle_simulation(p, predicted, direction)
    c1, c2 = st.columns(2)
    with c1:
        if st.button(tr("إعادة تعبئة النموذج", "Start over"), use_container_width=True):
            st.session_state.step = 1
            st.session_state.profile = {}
            st.session_state.prediction = None
            st.session_state.simulation = None
            for widget_key in [k for k in list(st.session_state.keys()) if k.startswith(("simulation_", "input_"))]:
                del st.session_state[widget_key]
            st.rerun()
    with c2:
        st.download_button(tr("تنزيل بيانات النتيجة JSON", "Download result JSON"), data=json.dumps({"profile": p, "prediction": result}, ensure_ascii=False, indent=2), file_name="health_age_result.json", mime="application/json", use_container_width=True)


# -----------------------------
# Main
# -----------------------------
init_state()
inject_css()
header()

if st.session_state.step <= 5:
    step_nav()
    screens = {1: screen_basics, 2: screen_body, 3: screen_activity, 4: screen_lifestyle, 5: screen_vitals}
    screens[st.session_state.step]()
else:
    result_screen()

st.markdown(f'<div class="footer">{tr("مشروع مقرر الشبكات العصبية والتعلم العميق · نسخة واجهات أولية", "Neural Networks and Deep Learning course project · UI prototype")}</div>', unsafe_allow_html=True)

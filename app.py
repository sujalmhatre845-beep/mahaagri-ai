import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import time
from gtts import gTTS
import io
import base64
import requests
from google import genai
from google.genai import types

@st.cache_resource
def get_shared_state():
    return {
        "pump_on": False,
        "moisture": 18.0,
        "vwc_val": 18.0
    }
shared = get_shared_state()

# Page Configuration
st.set_page_config(
    page_title="महाकृषी AI एजंट | MahaAgri AI Agent",
    page_icon="🌾",
    layout="wide"
)

# Shared Styles for Mascot Component
MASCOT_CSS = """
<style>
    @keyframes bounce-robot { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-7px); } }
    @keyframes blink { 0%, 90%, 100% { transform: scaleY(1); } 95% { transform: scaleY(0.1); } }
    @keyframes point-arm { 0%, 100% { transform: rotate(0deg); } 50% { transform: rotate(-25deg); } }
    body { margin: 0; background: transparent; }
    .mascot-container {
        display: flex;
        align-items: center;
        background: linear-gradient(135deg, rgba(27, 94, 32, 0.35), rgba(15, 23, 42, 0.85));
        border: 1px solid rgba(76, 175, 80, 0.45);
        padding: 14px 20px;
        border-radius: 16px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35), inset 0 0 12px rgba(76, 175, 80, 0.1);
        font-family: 'Segoe UI', sans-serif;
    }
    .robot-svg-container { width: 95px; height: 115px; margin-right: 18px; animation: bounce-robot 2.2s infinite ease-in-out; filter: drop-shadow(0 4px 10px rgba(0,0,0,0.4)); }
    .robot-eye { transform-origin: center; animation: blink 4s infinite; }
    .pointing-animation { animation: point-arm 1s infinite ease-in-out; transform-origin: 25px 70px; }
    .speech-bubble {
        background: rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(8px);
        padding: 12px 18px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.15);
        position: relative;
        font-size: 1.05rem;
        color: #e8f5e9;
        font-weight: 500;
        width: 100%;
    }
    .speech-bubble::after {
        content: '';
        position: absolute;
        left: -10px;
        top: 20px;
        border-top: 8px solid transparent;
        border-bottom: 8px solid transparent;
        border-right: 10px solid rgba(255, 255, 255, 0.15);
    }
</style>
"""
st.markdown("""
<style>
    @keyframes pulse-warn {
        0%, 100% { box-shadow: 0 0 0 0 rgba(230, 81, 0, 0.5); }
        50% { box-shadow: 0 0 15px 4px rgba(230, 81, 0, 0.7); }
    }
    @keyframes shake-crit {
        0%, 100% { transform: translateX(0); }
        25% { transform: translateX(-4px); }
        75% { transform: translateX(4px); }
    }
   /* Rich Dark Agri-Tech Background */
    .stApp {
        background: radial-gradient(circle at top right, #0f291e 0%, #0b1117 55%, #070a0f 100%);
    }
    /* Glowing Header */
    .main-header {
        background: linear-gradient(135deg, #1b5e20 0%, #2e7d32 60%, #1b4332 100%);
        color: #ffffff;
        padding: 22px;
        border-radius: 18px;
        text-align: center;
        margin-bottom: 20px;
        border: 1px solid rgba(129, 199, 132, 0.35);
        box-shadow: 0 10px 30px rgba(27, 94, 32, 0.4);
    }
    /* Sleek Sidebar Buttons */
    section[data-testid="stSidebar"] .stButton > button {
        width: 100%;
        border-radius: 10px;
        border: 1px solid rgba(129, 199, 132, 0.4);
        background: linear-gradient(135deg, #1b5e20, #2e7d32);
        color: white;
        font-weight: 600;
        padding: 10px 12px;
        transition: all 0.25s ease;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(76, 175, 80, 0.4);
        border-color: #a5d6a7;
    }
    .status-normal {
        background-color: #e8f5e9;
        color: #1b5e20;
        padding: 10px 20px;
        border-radius: 30px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
        border: 2px solid #a5d6a7;
        margin-bottom: 30px;
    }
    .status-warning {
        background-color: #fff3e0;
        color: #e65100;
        padding: 10px 20px;
        border-radius: 30px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
        border: 2px solid #ffcc80;
        margin-bottom: 30px;
        animation: pulse-warn 1.5s infinite;
    }
    .status-critical {
        background-color: #ffebee;
        color: #b71c1c;
        padding: 10px 20px;
        border-radius: 30px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
        border: 2px solid #ef9a9a;
        margin-bottom: 30px;
        animation: shake-crit 0.8s infinite;
    }
    .status-normal {
        background-color: #e8f5e9;
        color: #1b5e20;
        padding: 10px 20px;
        border-radius: 30px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
        border: 2px solid #a5d6a7;
        margin-bottom: 30px; /* Increased spacing to prevent overlap with Gauge title */
    }

    @keyframes pulse-warn {
        0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(230, 81, 0, 0.4); }
        70% { transform: scale(1.02); box-shadow: 0 0 0 10px rgba(230, 81, 0, 0); }
        100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(230, 81, 0, 0); }
    }

    @keyframes pulse-critical {
        0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(183, 28, 28, 0.6); }
        70% { transform: scale(1.02); box-shadow: 0 0 0 12px rgba(183, 28, 28, 0); }
        100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(183, 28, 28, 0); }
    }

    @keyframes shake-crit {
        0%, 100% { transform: translateX(0); }
        20%, 60% { transform: translateX(-4px); }
        40%, 80% { transform: translateX(4px); }
    }

    /* AI Advice Card with Glow/Shake for Warnings */
    .ai-advice-box {
        background: linear-gradient(135deg, #f1f8e9 0%, #dcedc8 100%);
        border-left: 6px solid #2e7d32;
        padding: 20px;
        border-radius: 12px;
        font-size: 1.1rem;
        color: #1b5e20;
        box-shadow: 0 4px 10px rgba(0,0,0,0.05);
        margin-top: 15px;
    }

    .ai-advice-warning {
        background: linear-gradient(135deg, #fff3e0 0%, #ffe0b2 100%);
        border-left: 6px solid #e65100;
        animation: pulse-warn 1.5s infinite;
    }

    .ai-advice-critical {
        background: linear-gradient(135deg, #ffebee 0%, #ffcdd2 100%);
        border-left: 6px solid #b71c1c;
        animation: shake-crit 0.8s infinite, pulse-critical 1.5s infinite;
    }

    /* Kisan Robot Mascot CSS Animation */
    @keyframes bounce-robot {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-8px); }
    }

    @keyframes blink {
        0%, 90%, 100% { transform: scaleY(1); }
        95% { transform: scaleY(0.1); }
    }

    @keyframes point-arm {
        0%, 100% { transform: rotate(0deg); }
        50% { transform: rotate(-25deg); }
    }

    .robot-svg-container {
        width: 100px;
        height: 120px;
        margin-right: 15px;
        animation: bounce-robot 2s infinite ease-in-out;
    }

    .robot-eye {
        transform-origin: center;
        animation: blink 4s infinite;
    }

    .robot-arm-left {
        transform-origin: 25px 70px;
    }

    .pointing-animation {
        animation: point-arm 1s infinite ease-in-out;
    }

    .mascot-container {
        display: flex;
        align-items: center;
        background: #e8f5e9;
        border: 2px dashed #2e7d32;
        padding: 15px;
        border-radius: 15px;
        margin-bottom: 20px;
        box-shadow: 0 4px 8px rgba(0,0,0,0.05);
    }

    .speech-bubble {
        background: white;
        padding: 12px 18px;
        border-radius: 12px;
        border: 1px solid #c8e6c9;
        position: relative;
        font-size: 1.05rem;
        color: #1b5e20;
        font-weight: 600;
        width: 100%;
        box-shadow: 0 2px 5px rgba(0,0,0,0.05);
    }

    .speech-bubble::after {
        content: '';
        position: absolute;
        left: -10px;
        top: 20px;
        width: 0;
        height: 0;
        border-top: 10px solid transparent;
        border-bottom: 10px solid transparent;
        border-right: 10px solid white;
    }

    /* Button Polish */
    .stButton>button {
        background-color: #2e7d32;
        color: white;
        font-size: 0.95rem; /* Slightly smaller to fit text */
        font-weight: 600;
        padding: 10px 5px; /* Reduced side padding */
        border-radius: 10px;
        border: none;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
        width: 100%;
        margin-bottom: 8px;
        white-space: normal; /* Allow text wrapping */
        height: auto;
        min-height: 3.5rem;
        display: flex;
        align-items: center;
        justify-content: center;
        line-height: 1.2;
    }
    .stButton>button:hover {
        background-color: #1b5e20;
        transform: scale(1.02);
    }
    /* Fixing the status-normal overlap if it wasn't caught above */
    .status-normal {
        background-color: #e8f5e9;
        color: #1b5e20;
        padding: 10px 20px;
        border-radius: 30px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
        border: 2px solid #a5d6a7;
        margin-bottom: 30px;
    }
</style>
""", unsafe_allow_html=True)

# Multilingual Dictionary for Farmers
LANG = {
    "English": {
        "title": "🌾 MahaAgri AI Live Agent",
        "subtitle": "Real-time Smart Farming & Soil Hydration Assistant for Maharashtra",
        "select_region": "📍 Select District / Region",
        "water_action": "💧 Field Irrigation Controls",
        "add_50": "💦 Light Irrigation (+15% VWC)",
        "add_200": "🌊 Heavy Irrigation (+30% VWC)",
        "heat_dry": "☀️ Heat / Dry (-8% VWC)",
        "ai_advice": "🤖 AI Expert Recommendation",
        "tabs": ["🌱 Soil & Nutrients", "💧 Water & Irrigation", "🌤️ Weather & Climate", "🌿 Crop Health", "🪱 Bio-Inputs"],
        "history": "📜 Action & Sensor History Timeline",
        "vwc_title": "Soil Moisture (VWC %)",
        "robot_normal": "Namaste Kisan ji! Soil moisture is optimal. Crops are growing healthy.",
        "robot_dry": "Alert! Soil is dry. Please turn on water pump immediately to save crops!",
        "robot_wet": "Warning! Too much water in soil. Stop irrigation and check drainage."
    },
    "मराठी": {
        "title": "🌾 महाकृषी लाईव्ह एआय एजंट",
        "subtitle": "महाराष्ट्रातील शेतकऱ्यांसाठी थेट शेतजमीन व ओलावा मोजणी यंत्रणा",
        "select_region": "📍 तुमचा जिल्हा / भाग निवडा",
        "water_action": "💧 शेतात पाणी देण्याचे नियंत्रण",
        "add_50": "💦 हलके सिंचन (+१५% ओलावा)",
        "add_200": "🌊भरपूर पाणी (+३०% ओलावा)",
        "heat_dry": "☀️ कडक ऊन / बाष्पीभवन (-८%)",
        "ai_advice": "🤖 कृषी तज्ज्ञ AI सल्ला",
        "tabs": ["🌱 माती आणि पोषण", "💧 पाणी व सिंचन", "🌤️ हवामान", "🌿 पिकांची तब्बेत", "🪱 जैविक घटक"],
        "history": "📜 मागील घटनांचा इतिहास (Timeline)",
        "vwc_title": "जमिनीतील ओलावा (VWC %)",
        "robot_normal": "राम राम शेतकरी राजा! मातीतील ओलावा एकदम उत्तम आहे. पिके जोमात वाढत आहेत!",
        "robot_dry": "सावधान! माती कोरडी पडत आहे. पिकांना वाचवण्यासाठी लवकरात लवकर पाणी सोडा!",
        "robot_wet": "इशारा! जमिनीत पाणी जास्त झाले आहे. पाण्याचा निचरा करा."
    },
    "हिंदी": {
        "title": "🌾 महाकृषि लाइव AI एजेंट",
        "subtitle": "महाराष्ट्र के किसानों के लिए स्मार्ट खेत और मिट्टी की नमी मॉनिटरिंग सिस्टम",
        "select_region": "📍 अपना जिला / क्षेत्र चुनें",
        "water_action": "💧 खेत में सिंचाई नियंत्रण",
        "add_50": "💦 हल्का पानी (+15% नमी)",
        "add_200": "🌊 भारी सिंचाई (+30% नमी)",
        "heat_dry": "☀️ तेज धूप / सूखा (-8%)",
        "ai_advice": "🤖 कृषि विशेषज्ञ AI सलाह",
        "tabs": ["🌱 मिट्टी और पोषक तत्व", "💧 पानी और सिंचाई", "🌤️ मौसम", "🌿 फसल स्वास्थ्य", "🪱 जैविक खाद व जीव"],
        "history": "📜 हालिया गतिविधियों का इतिहास",
        "vwc_title": "मिट्टी की नमी (VWC %)",
        "robot_normal": "नमस्ते किसान भाई! खेत की मिट्टी में नमी बिल्कुल सही है। फसल स्वस्थ है।",
        "robot_dry": "चेतावनी! मिट्टी सूख रही है। फसल को बचाने के लिए तुरंत पानी दें!",
        "robot_wet": "सावधान! खेत में बहुत अधिक पानी भर गया है। जल निकासी करें।"
    },
    "ਪੰਜਾਬੀ": {
        "title": "🌾 ਮਹਾ-ਐਗਰੀ AI ਲਾਈਵ ਏਜੰਟ",
        "subtitle": "ਮਹਾਰਾਸ਼ਟਰ ਲਈ ਰੀਅਲ-ਟਾਈਮ ਸਮਾਰਟ ਖੇਤੀ ਅਤੇ ਮਿੱਟੀ ਨਮੀ ਸਹਾਇਕ",
        "select_region": "📍 ਜ਼ਿਲ੍ਹਾ / ਖੇਤਰ ਚੁਣੋ",
        "water_action": "💧 ਖੇਤ ਸਿੰਚਾਈ ਕੰਟਰੋਲ",
        "add_50": "💦 ਹਲਕੀ ਸਿੰਚਾਈ (+15% VWC)",
        "add_200": "🌊 ਭਾਰੀ ਸਿੰਚਾਈ (+30% VWC)",
        "heat_dry": "☀️ ਗਰਮੀ / ਸੁੱਕਾ (-8% VWC)",
        "ai_advice": "🤖 AI ਮਾਹਿਰ ਸਲਾਹ",
        "tabs": ["🌱 ਮਿੱਟੀ ਅਤੇ ਪੋਸ਼ਕ ਤੱਤ", "💧 ਪਾਣੀ ਅਤੇ ਸਿੰਚਾਈ", "🌤️ ਮੌਸਮ ਅਤੇ ਜਲਵਾਯੂ", "🌿 ਫ਼ਸਲ ਦੀ ਸਿਹਤ", "🪱 ਜੈਵਿਕ ਖਾਦ"],
        "history": "📜 ਐਕਸ਼ਨ ਅਤੇ ਸੈਂਸਰ ਇਤਿਹਾਸ ਟਾਈਮਲਾਈਨ",
        "vwc_title": "ਮਿੱਟੀ ਦੀ ਨਮੀ (VWC %)",
        "robot_normal": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ ਕਿਸਾਨ ਜੀ! ਮਿੱਟੀ ਦੀ ਨਮੀ ਬਿਲਕੁਲ ਸਹੀ ਹੈ। ਫ਼ਸਲ ਵਧੀਆ ਵਧ ਰਹੀ ਹੈ।",
        "robot_dry": "ਚੇਤਾਵਨੀ! ਮਿੱਟੀ ਸੁੱਕੀ ਹੈ। ਫ਼ਸਲ ਨੂੰ ਬਚਾਉਣ ਲਈ ਤੁਰੰਤ ਪਾਣੀ ਦਾ ਪੰਪ ਚਾਲੂ ਕਰੋ!",
        "robot_wet": "ਸਾਵਧਾਨ! ਮਿੱਟੀ ਵਿੱਚ ਪਾਣੀ ਜ਼ਿਆਦਾ ਹੈ। ਸਿੰਚਾਈ ਬੰਦ ਕਰੋ ਅਤੇ ਪਾਣੀ ਦੀ ਨਿਕਾਸੀ ਚੈੱਕ ਕਰੋ।"
    }
}

# Maharashtra Regions & Data
REGION_DATA = {
    "Vidarbha (Nagpur/Amravati / विदर्भ)": {
        "soil_type": {"English": "Deep Black Cotton Soil", "मराठी": "काळी कापसाची माती", "हिंदी": "गहरी काली मिट्टी"},
        "crops": ["Soybean (सोयाबीन)", "Cotton (कापूस)", "Orange (संत्रा)"],
        "vwc": 18.0, "soil_temp": 32.5, "ph": 7.8, "ec": 0.45,
        "npk": {"N": 120, "P": 45, "K": 210}, "soc": 0.52,
        "ambient_temp": 34.0, "rh": 45.0, "vpd": 2.1, "gdd": 1450, "solar": 22.5,
        "ndvi": 0.58, "ndwi": -0.15, "lai": 2.1
    },
    "Marathwada (Latur/Nanded / मराठवाडा)": {
        "soil_type": {"English": "Medium Black Soil", "मराठी": "मध्यम काळी माती", "हिंदी": "मध्यम काली मिट्टी"},
        "crops": ["Sugarcane (ऊस)", "Pulses (कडधान्य)", "Soybean (सोयाबीन)"],
        "vwc": 15.0, "soil_temp": 33.0, "ph": 8.1, "ec": 0.60,
        "npk": {"N": 110, "P": 38, "K": 190}, "soc": 0.48,
        "ambient_temp": 35.0, "rh": 40.0, "vpd": 2.4, "gdd": 1520, "solar": 23.0,
        "ndvi": 0.52, "ndwi": -0.22, "lai": 1.8
    },
    "Konkan (Ratnagiri/Sindhudurg / कोकण)": {
        "soil_type": {"English": "Laterite Red Soil", "मराठी": "जांभई (लाल) माती", "हिंदी": "लैटेराइट लाल मिट्टी"},
        "crops": ["Alphonso Mango (हापूस आंबा)", "Rice (भात)", "Cashew (काजू)"],
        "vwc": 35.0, "soil_temp": 28.0, "ph": 5.8, "ec": 0.25,
        "npk": {"N": 140, "P": 50, "K": 160}, "soc": 0.85,
        "ambient_temp": 29.5, "rh": 78.0, "vpd": 0.9, "gdd": 1280, "solar": 19.5,
        "ndvi": 0.78, "ndwi": 0.12, "lai": 3.4
    },
    "Western Maharashtra (Nashik/Pune / पश्चिम महाराष्ट्र)": {
        "soil_type": {"English": "Fertile Alluvial Soil", "मराठी": "सुपीक गाळाची माती", "हिंदी": "उपजाऊ दोमट मिट्टी"},
        "crops": ["Grapes (द्रेक्ष)", "Sugarcane (ऊस)", "Onion (कांदा)"],
        "vwc": 28.0, "soil_temp": 27.5, "ph": 7.2, "ec": 0.40,
        "npk": {"N": 160, "P": 60, "K": 240}, "soc": 0.68,
        "ambient_temp": 28.0, "rh": 60.0, "vpd": 1.4, "gdd": 1360, "solar": 21.0,
        "ndvi": 0.72, "ndwi": 0.05, "lai": 2.9
    }
}

# Initialize Session State
if "lang" not in st.session_state:
    st.session_state.lang = "मराठी"

if "history" not in st.session_state:
    st.session_state.history = []

if "selected_region" not in st.session_state:
    st.session_state.selected_region = list(REGION_DATA.keys())[0]

if "vwc" not in st.session_state:
    st.session_state.vwc = REGION_DATA[st.session_state.selected_region]["vwc"]

if "vwc_history" not in st.session_state:
    st.session_state.vwc_history = [st.session_state.vwc]

if "weather_anim" not in st.session_state:
    st.session_state.weather_anim = None

if st.button("Pump ON / OFF"):
    shared["pump_on"] = not shared["pump_on"]
    st.rerun()

if "esp_status" not in st.session_state:
    st.session_state.esp_status = "🧪 Demo Mode Active"

if "last_spoken" not in st.session_state:
    st.session_state.last_spoken = ""

t = LANG.get(st.session_state.lang, LANG["English"])

# 2. Live Weather Fetcher (Open-Meteo Free API - Cached for 10 mins)
@st.cache_data(ttl=600)
def get_live_weather(region_name):
    coords = {
        "Vidarbha": (21.1458, 79.0882),      # Nagpur
        "Konkan": (16.9902, 73.3120),        # Ratnagiri
        "Western": (18.5204, 73.8567),       # Pune
        "Pune": (18.5204, 73.8567),
        "Marathwada": (19.8762, 75.3433),    # Chhatrapati Sambhajinagar
        "North": (19.9975, 73.7898),         # Nashik
        "Nashik": (19.9975, 73.7898),
    }
    lat, lon = 19.0760, 72.8777  # Default: Maharashtra
    for key, val in coords.items():
        if key.lower() in region_name.lower():
            lat, lon = val
            break

    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m,rain"
            f"&hourly=precipitation_probability&forecast_days=1"
        )
        res = requests.get(url, timeout=4).json()
        curr = res.get("current", {})
        rain_probs = res.get("hourly", {}).get("precipitation_probability", [0])
        return {
            "temp": curr.get("temperature_2m", "--"),
            "humidity": curr.get("relative_humidity_2m", "--"),
            "rain_now": curr.get("rain", 0.0),
            "rain_prob": max(rain_probs[:12]) if rain_probs else 0,
            "ok": True
        }
    except Exception:
        return {"temp": "--", "humidity": "--", "rain_now": 0.0, "rain_prob": 0, "ok": False}

# Sidebar Controls
st.sidebar.markdown("### 🌐 भाषा / Language")
selected_lang = st.sidebar.selectbox(
    "Choose Language",
    ["मराठी", "English", "हिंदी", "ਪੰਜਾਬੀ"],
    index=["मराठी", "English", "हिंदी", "ਪੰਜਾਬੀ"].index(st.session_state.lang)
)
if selected_lang != st.session_state.lang:
    st.session_state.lang = selected_lang
    st.rerun()

t = LANG[st.session_state.lang]

st.sidebar.markdown("---")
st.sidebar.header(t["select_region"])
region = st.sidebar.selectbox("", list(REGION_DATA.keys()))

if region != st.session_state.selected_region:
    st.session_state.selected_region = region
    st.session_state.vwc = REGION_DATA[region]["vwc"]
    st.session_state.vwc_history = [REGION_DATA[region]["vwc"]]
    st.session_state.history = []

reg_info = REGION_DATA[region]

st.sidebar.markdown("---")

# Crop-Wise Smart Moisture Thresholds
CROP_THRESHOLDS = {
    "🌾 Soybean (सोयाबीन)": {"min": 20.0, "max": 60.0},
    "☁️ Cotton (कापूस)": {"min": 18.0, "max": 55.0},
    "🎋 Sugarcane (ऊस)": {"min": 30.0, "max": 75.0},
    "🧅 Onion (कांदा)": {"min": 22.0, "max": 55.0},
    "🍚 Rice / Paddy (भात)": {"min": 40.0, "max": 85.0},
    "🍊 Orange (संत्रा)": {"min": 20.0, "max": 60.0},
}

st.sidebar.markdown("---")
st.sidebar.subheader("🌱 पीक निवडा (Select Crop)")
selected_crop = st.sidebar.selectbox("तुमचे पीक / Your Crop:", list(CROP_THRESHOLDS.keys()))
min_vwc = CROP_THRESHOLDS[selected_crop]["min"]
max_vwc = CROP_THRESHOLDS[selected_crop]["max"]
st.sidebar.caption(f"🎯 Ideal Range: **{min_vwc}% – {max_vwc}%** (Pump ON < {min_vwc}%, OFF ≥ {max_vwc}%)")

# Hardware Mode & Pump Control
st.sidebar.markdown("---")
st.sidebar.subheader("📡 हार्डवेअर आणि पंप कंट्रोल")

sensor_mode = st.sidebar.radio(
    "डेटा स्रोत निवडा / Data Source:",
    ["🧪 Demo Mode (Simulation)", "📡 Live ESP32 Sensor"],
    index=0
)

esp_base_url = "http://192.168.1.50"
if sensor_mode == "📡 Live ESP32 Sensor":
    esp_base_url = st.sidebar.text_input("ESP32 Base URL", value="http://192.168.1.50").rstrip("/")

auto_pump = st.sidebar.toggle(f"💧 Auto-Irrigation ({int(min_vwc)}% ON / {int(max_vwc)}% OFF)", value=True)

# Agar Auto OFF ho to Manual Pump switch dikhao
if not auto_pump:
    manual_state = st.sidebar.toggle("🚰 Manual Pump ON/OFF", value=shared["pump_on"])
    if manual_state != shared["pump_on"]:
        shared["pump_on"] = manual_state
        if sensor_mode == "📡 Live ESP32 Sensor":
            try:
                cmd = "on" if manual_state else "off"
                requests.get(f"{esp_base_url}/pump?state={cmd}", timeout=2)
            except Exception:
                passst.sidebar.header(t["water_action"])

col_b1, col_b2 = st.sidebar.columns(2)
with col_b1:
    if st.button(t["add_50"]):
        with st.spinner("💦 Watering soil..."):
            time.sleep(0.6)
        st.session_state.vwc = min(90.0, round(st.session_state.vwc + 15.0, 2))
        st.session_state.vwc_history.append(st.session_state.vwc)
        st.session_state.history.insert(0, {"time": datetime.now().strftime("%H:%M:%S"), "event": "+ 50L Water Added (पाणी सोडले)"})
        st.session_state.weather_anim = "rain"   # <-- YE LINE ADD KARO

with col_b2:
    if st.button(t["add_200"]):
        with st.spinner("🌊 Heavy Irrigation..."):
            time.sleep(0.6)
        st.session_state.vwc = min(95.0, round(st.session_state.vwc + 30.0, 2))
        st.session_state.vwc_history.append(st.session_state.vwc)
        st.session_state.history.insert(0, {"time": datetime.now().strftime("%H:%M:%S"), "event": "+ 200L Heavy Irrigation (जास्त पाणी)"})
        st.session_state.weather_anim = "rain"   # <-- YE LINE ADD KARO

if st.sidebar.button(t["heat_dry"]):
    with st.spinner("☀️ Simulating Heat..."):
        time.sleep(0.6)
    st.session_state.vwc = max(5.0, round(st.session_state.vwc - 8.0, 2))
    st.session_state.vwc_history.append(st.session_state.vwc)
    st.session_state.history.insert(0, {"time": datetime.now().strftime("%H:%M:%S"), "event": "☀️ Heat Dry / Evaporation (उष्णता वाढली)"})
    st.session_state.weather_anim = "sun"        # <-- YE LINE ADD KARO)

# Instant Mobile Alerts (ntfy.sh - 100% Free & Reliable)
st.sidebar.markdown("---")
st.sidebar.subheader("📲 Mobile Alerts (ntfy)")
wp_enabled = st.sidebar.toggle("Mobile Alerts ON/OFF", value=True)
ntfy_topic = st.sidebar.text_input("ntfy Topic Name", value="mahaagri_MVEMS")

def send_whatsapp_alert(message_text):
    if wp_enabled and ntfy_topic:
        try:
            requests.post(
                f"https://ntfy.sh/{ntfy_topic.strip()}",
                data=message_text.encode("utf-8"),
                headers={"Title": "MahaAgri AI Alert", "Priority": "high"},
                timeout=4
            )
        except Exception:
            pass

if wp_enabled and st.sidebar.button("📨 Test Mobile Alert"):
    send_whatsapp_alert(f"🌿 MahaAgri AI Test!\nCrop: {selected_crop}\nSoil Moisture: {st.session_state.vwc}%")
    st.sidebar.success("Alert phone par bhej diya!")

# 3. 1-Click Farm Report Download (CSV)
import csv

st.sidebar.markdown("---")
st.sidebar.subheader("📥 शेत अहवाल (Farm Report)")

csv_buffer = io.StringIO()
writer = csv.writer(csv_buffer)

# Summary Header
writer.writerow(["MahaAgri AI Agent - Smart Farm Report"])
writer.writerow(["Date & Time", datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")])
writer.writerow(["Region / District", st.session_state.selected_region])
writer.writerow(["Current Soil Moisture (VWC %)", f"{st.session_state.vwc}%"])
writer.writerow(["Relay Pump Status", "ON" if shared["pump_on"] else "OFF"])
writer.writerow([])

# Moisture History Table
writer.writerow(["Reading No.", "Soil Moisture (VWC %)"])
for idx, val in enumerate(st.session_state.vwc_history, start=1):
    writer.writerow([f"#{idx}", val])
writer.writerow([])

# Event / Irrigation Log Table
writer.writerow(["Time", "Farm Activity / Event"])
if st.session_state.history:
    for item in st.session_state.history:
        writer.writerow([item.get("time", ""), item.get("event", "")])
else:
    writer.writerow(["--", "No watering events logged yet"])

csv_bytes = csv_buffer.getvalue().encode("utf-8-sig")

st.sidebar.download_button(
    label="📥 Download Farm Report (CSV)",
    data=csv_bytes,
    file_name=f"MahaAgri_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
    mime="text/csv",
    use_container_width=True
)

# Main Header
st.markdown(f"""
<div class="main-header">
    <h1>{t["title"]}</h1>
    <p style="font-size: 1.15rem; margin-bottom: 0;">{t["subtitle"]}</p>
</div>
""", unsafe_allow_html=True)

# Auto-Relay Control Function (ESP32 ko signal bhejne ke liye)
# Auto-Relay Control + Automatic Mobile Alert
def send_pump_signal(turn_on):
    shared["pump_on"] = turn_on
    if sensor_mode == "📡 Live ESP32 Sensor":
        try:
            cmd = "on" if turn_on else "off"
            requests.get(f"{esp_base_url}/pump?state={cmd}", timeout=2)
        except Exception:
            pass

    if turn_on:
        send_whatsapp_alert(f"🚨 MahaAgri Alert!\nपीक: {selected_crop}\nओलावा: {st.session_state.vwc}% (कमी)\n💧 पंप चालू केला आहे (PUMP ON)!")
    else:
        send_whatsapp_alert(f"✅ MahaAgri Update!\nपीक: {selected_crop}\nओलावा: {st.session_state.vwc}% (पूर्ण)\n⚪ पंप बंद केला आहे (PUMP OFF).")
# Auto-Irrigation Logic: # Auto-Irrigation Logic (Crop-Wise Smart Thresholds)
if auto_pump:
    if st.session_state.vwc < min_vwc and not shared["pump_on"]:
        send_pump_signal(True)
    elif st.session_state.vwc >= max_vwc and shared["pump_on"]:
        send_pump_signal(False)

# Live Polling Fragment (Sirf Live ESP32 Mode mein har 3 second par chalega)
poll_interval = 3 if sensor_mode == "📡 Live ESP32 Sensor" else None

@st.fragment(run_every=poll_interval)
def live_hardware_status_bar():
    if sensor_mode == "📡 Live ESP32 Sensor":
        try:
            res = requests.get(f"{esp_base_url}/data", timeout=2)
            if res.status_code == 200:
                data = res.json()
                live_vwc = max(0.0, min(100.0, round(float(data.get("vwc", st.session_state.vwc)), 2)))
                st.session_state.esp_status = f"🟢 ESP32 Connected | Last Sync: {datetime.now().strftime('%I:%M:%S %p')}"
                if live_vwc != st.session_state.vwc:
                    st.session_state.vwc = live_vwc
                    st.session_state.vwc_history.append(live_vwc)
                    st.rerun()
            else:
                st.session_state.esp_status = "🔴 Sensor Offline (Invalid Response)"
        except Exception:
            st.session_state.esp_status = "🔴 Sensor Offline"
    else:
        st.session_state.esp_status = "🧪 Demo Mode Active"

    mode_tag = "Auto" if auto_pump else "Manual"
    pump_badge = (
        f"🟢 PUMP ON ({mode_tag} - पाणी चालू)"
        if shared["pump_on"]
        else f"⚪ PUMP OFF ({mode_tag} - बंद)"
    )

    st.markdown(f"""
    <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(255,255,255,0.06); border:1px solid rgba(129,199,132,0.35); padding:10px 18px; border-radius:12px; margin-bottom:15px; font-size:0.95rem;">
        <span><b>📡 Hardware:</b> {st.session_state.esp_status}</span>
        <span><b>⚙️ Relay Pump:</b> {pump_badge}</span>
    </div>
    """, unsafe_allow_html=True)

live_hardware_status_bar()

vwc_val = st.session_state.vwc

# Live Weather & Smart Rain Skip Banner
weather = get_live_weather(st.session_state.selected_region)
rain_skip_active = weather["rain_prob"] >= 50 or weather["rain_now"] > 0

if rain_skip_active:
    rain_badge = "🌧️ पाऊस शक्यता जास्त! पंप बंद ठेवा (Smart Rain Skip ON)"
    rain_border = "rgba(30, 136, 229, 0.6)"
else:
    rain_badge = "☀️ हवामान स्वच्छ आहे (Normal Irrigation)"
    rain_border = "rgba(129, 199, 132, 0.35)"

st.markdown(f"""
<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; background:linear-gradient(135deg, rgba(15,23,42,0.85), rgba(27,94,32,0.22)); border:1px solid {rain_border}; padding:12px 18px; border-radius:12px; margin-bottom:16px; font-size:0.95rem;">
    <span><b>🌡️ तापमान (Temp):</b> {weather['temp']}°C</span>
    <span><b>💧 आर्द्रता (Humidity):</b> {weather['humidity']}%</span>
    <span><b>🌦️ पावसाची शक्यता (Rain):</b> {weather['rain_prob']}%</span>
    <span style="color:#90caf9; font-weight:600;">{rain_badge}</span>
</div>
""", unsafe_allow_html=True)

# Determine status and mascot speech & expression
if vwc_val < 18.0:
    status_class = "status-critical"
    if st.session_state.lang == "मराठी":
        status_text = "🚨 कोरडी जमीन (पाण्याची तातडीची गरज!)"
    elif st.session_state.lang == "हिंदी":
        status_text = "🚨 सूखी मिट्टी (तुरंत सिंचाई करें!)"
    else:
        status_text = "🚨 DRY / WATER STRESS (Urgent Irrigation Needed)"
    robot_speech = t["robot_dry"]
    # Tense face / pointing arm
    robot_svg = f"""
    <svg class="robot-svg-container" viewBox="0 0 100 120" xmlns="http://www.w3.org/2000/svg">
      <!-- Antenna & Signal -->
      <line x1="50" y1="18" x2="50" y2="8" stroke="#d32f2f" stroke-width="2.5" stroke-linecap="round"/>
      <circle cx="50" cy="6" r="3.5" fill="#f44336" class="robot-eye"/>

      <!-- Pagdi / Kisan Topi (Orange/Gold) -->
      <path d="M 28 22 Q 50 12 72 22 Q 80 28 75 34 Q 50 28 25 34 Q 20 28 28 22 Z" fill="#e65100"/>
      <path d="M 32 18 Q 50 10 68 18 Q 50 15 32 18 Z" fill="#ffa726"/>

      <!-- Head (Body silver/green metallic) -->
      <rect x="30" y="32" width="40" height="32" rx="10" fill="#cfd8dc" stroke="#37474f" stroke-width="2"/>

      <!-- Tense Eyes (slanted eyebrows for worry) -->
      <g class="robot-eye">
        <circle cx="42" cy="45" r="4" fill="#f44336"/>
        <circle cx="58" cy="45" r="4" fill="#f44336"/>
        <line x1="38" y1="40" x2="46" y2="42" stroke="#b71c1c" stroke-width="2.5" stroke-linecap="round"/>
        <line x1="54" y1="42" x2="62" y2="40" stroke="#b71c1c" stroke-width="2.5" stroke-linecap="round"/>
      </g>

      <!-- Worried Mouth (Zigzag / Frown) -->
      <path d="M 43 55 Q 50 50 57 55" fill="none" stroke="#d32f2f" stroke-width="2" stroke-linecap="round"/>

      <!-- Torso -->
      <rect x="34" y="66" width="32" height="36" rx="8" fill="#2e7d32" stroke="#1b5e20" stroke-width="2"/>
      <rect x="42" y="72" width="16" height="16" rx="3" fill="#a5d6a7"/>

      <!-- Left Arm pointing urgently -->
      <g class="robot-arm-left pointing-animation">
        <rect x="12" y="68" width="20" height="7" rx="3.5" fill="#b0bec5" stroke="#37474f" stroke-width="1.5"/>
        <circle cx="10" cy="71.5" r="4" fill="#f44336"/>
      </g>

      <!-- Right Arm -->
      <rect x="68" y="68" width="18" height="7" rx="3.5" fill="#b0bec5" stroke="#37474f" stroke-width="1.5"/>
    </svg>
    """
elif 18.0 <= vwc_val <= 60.0:
    status_class = "status-normal"
    if st.session_state.lang == "मराठी":
        status_text = "✅ ओलावा योग्य आहे (उत्तम स्थिती)"
    elif st.session_state.lang == "हिंदी":
        status_text = "✅ नमी बिल्कुल सही है (उत्तम स्थिति)"
    else:
        status_text = "✅ OPTIMAL MOISTURE (Healthy Crops)"
    robot_speech = t["robot_normal"]
    # Happy face, waving arm
    robot_svg = f"""
    <svg class="robot-svg-container" viewBox="0 0 100 120" xmlns="http://www.w3.org/2000/svg">
      <!-- Antenna & Signal -->
      <line x1="50" y1="18" x2="50" y2="8" stroke="#2e7d32" stroke-width="2.5" stroke-linecap="round"/>
      <circle cx="50" cy="6" r="3.5" fill="#4caf50" class="robot-eye"/>

      <!-- Pagdi / Kisan Topi -->
      <path d="M 28 22 Q 50 12 72 22 Q 80 28 75 34 Q 50 28 25 34 Q 20 28 28 22 Z" fill="#2e7d32"/>
      <path d="M 32 18 Q 50 10 68 18 Q 50 15 32 18 Z" fill="#81c784"/>

      <!-- Head -->
      <rect x="30" y="32" width="40" height="32" rx="10" fill="#e8f5e9" stroke="#2e7d32" stroke-width="2"/>

      <!-- Happy Eyes -->
      <g class="robot-eye">
        <circle cx="42" cy="45" r="4" fill="#2e7d32"/>
        <circle cx="58" cy="45" r="4" fill="#2e7d32"/>
      </g>

      <!-- Happy Smile -->
      <path d="M 43 52 Q 50 58 57 52" fill="none" stroke="#2e7d32" stroke-width="2" stroke-linecap="round"/>

      <!-- Torso -->
      <rect x="34" y="66" width="32" height="36" rx="8" fill="#1b5e20" stroke="#000" stroke-width="1"/>
      <circle cx="50" cy="80" r="5" fill="#c9a84c"/>

      <!-- Left Arm (Waving) -->
      <rect x="15" y="68" width="18" height="7" rx="3.5" fill="#a5d6a7" stroke="#2e7d32" stroke-width="1.5"/>

      <!-- Right Arm -->
      <rect x="67" y="68" width="18" height="7" rx="3.5" fill="#a5d6a7" stroke="#2e7d32" stroke-width="1.5"/>
    </svg>
    """
else:
    status_class = "status-warning"
    if st.session_state.lang == "मराठी":
        status_text = "⚠️ अति ओलावा (पाण्याचा निचरा करा)"
    elif st.session_state.lang == "हिंदी":
        status_text = "⚠️ अत्यधिक नमी (जल निकासी करें)"
    else:
        status_text = "⚠️ HIGH SATURATION (Check Drainage)"
    robot_speech = t["robot_wet"]
    # Warning face, pointing arm
    robot_svg = f"""
    <svg class="robot-svg-container" viewBox="0 0 100 120" xmlns="http://www.w3.org/2000/svg">
      <!-- Antenna & Signal -->
      <line x1="50" y1="18" x2="50" y2="8" stroke="#ef6c00" stroke-width="2.5" stroke-linecap="round"/>
      <circle cx="50" cy="6" r="3.5" fill="#ffa726" class="robot-eye"/>

      <!-- Pagdi / Kisan Topi -->
      <path d="M 28 22 Q 50 12 72 22 Q 80 28 75 34 Q 50 28 25 34 Q 20 28 28 22 Z" fill="#f57c00"/>
      <path d="M 32 18 Q 50 10 68 18 Q 50 15 32 18 Z" fill="#ffe082"/>

      <!-- Head -->
      <rect x="30" y="32" width="40" height="32" rx="10" fill="#fff3e0" stroke="#e65100" stroke-width="2"/>

      <!-- Surprised Eyes -->
      <g class="robot-eye">
        <circle cx="42" cy="45" r="4.5" fill="#e65100"/>
        <circle cx="58" cy="45" r="4.5" fill="#e65100"/>
      </g>

      <!-- O Mouth -->
      <circle cx="50" cy="55" r="3.5" fill="none" stroke="#e65100" stroke-width="2"/>

      <!-- Torso -->
      <rect x="34" y="66" width="32" height="36" rx="8" fill="#e65100" stroke="#bf360c" stroke-width="2"/>
      <rect x="42" y="72" width="16" height="16" rx="3" fill="#ffe0b2"/>

      <!-- Left Arm Pointing -->
      <g class="robot-arm-left pointing-animation">
        <rect x="12" y="68" width="20" height="7" rx="3.5" fill="#ffcc80" stroke="#e65100" stroke-width="1.5"/>
        <circle cx="10" cy="71.5" r="4" fill="#e65100"/>
      </g>

      <!-- Right Arm -->
      <rect x="68" y="68" width="18" height="7" rx="3.5" fill="#ffcc80" stroke="#e65100" stroke-width="1.5"/>
    </svg>
    """

# Animated Kisan Robot Mascot Banner with SVG
robot_component_html = f"{MASCOT_CSS}<div class=\"mascot-container\">{robot_svg.strip()}<div style=\"flex-grow: 1;\"><div style=\"font-size: 0.85rem; font-weight: 700; color: #2e7d32; margin-bottom: 3px;\">MAHAGRI AI ASSISTANT (महाकृषी रोबो)</div><div class=\"speech-bubble\">\"{robot_speech}\"</div></div></div>"
components.html(robot_component_html, height=170)
# 1. Bolne Wala Kisan Robot (Voice Assistant - Marathi / Hindi / English)
lang_now = st.session_state.lang

if vwc_val < 18.0:
    if lang_now == "मराठी":
        voice_text = f"इशारा! जमिनीतील ओलावा फक्त {vwc_val} टक्के आहे. पिकाला ताबडतोब पाणी द्या."
        voice_code, btn_label = "mr-IN", "🔊 रोबोचा सल्ला ऐका (मराठी)"
    elif lang_now == "हिंदी":
        voice_text = f"चेतावनी! मिट्टी की नमी सिर्फ {vwc_val} प्रतिशत है। फसल को तुरंत पानी दें।"
        voice_code, btn_label = "hi-IN", "🔊 रोबो की सलाह सुनें (हिंदी)"
    else:
        voice_text = f"Alert! Soil moisture is only {vwc_val} percent. Please irrigate the field immediately."
        voice_code, btn_label = "en-IN", "🔊 Listen to Robot Advice"
elif vwc_val <= 60.0:
    if lang_now == "मराठी":
        voice_text = f"खूप छान! जमिनीतील ओलावा {vwc_val} टक्के आहे. सध्या पाण्याची गरज नाही."
        voice_code, btn_label = "mr-IN", "🔊 रोबोचा सल्ला ऐका (मराठी)"
    elif lang_now == "हिंदी":
        voice_text = f"बहुत बढ़िया! मिट्टी की नमी {vwc_val} प्रतिशत है। अभी पानी की ज़रूरत नहीं है।"
        voice_code, btn_label = "hi-IN", "🔊 रोबो की सलाह सुनें (हिंदी)"
    else:
        voice_text = f"Great! Soil moisture is optimal at {vwc_val} percent. No watering needed right now."
        voice_code, btn_label = "en-IN", "🔊 Listen to Robot Advice"
else:
    if lang_now == "मराठी":
        voice_text = f"इशारा! जमिनीत पाणी जास्त झाले आहे, ओलावा {vwc_val} टक्के आहे. पाण्याचा निचरा करा."
        voice_code, btn_label = "mr-IN", "🔊 रोबोचा सल्ला ऐका (मराठी)"
    elif lang_now == "हिंदी":
        voice_text = f"चेतावनी! मिट्टी में पानी ज़्यादा हो गया है, नमी {vwc_val} प्रतिशत है। पानी बाहर निकालें।"
        voice_code, btn_label = "hi-IN", "🔊 रोबो की सलाह सुनें (हिंदी)"
    else:
        voice_text = f"Warning! Soil is overwatered at {vwc_val} percent. Please drain excess water."
        voice_code, btn_label = "en-IN", "🔊 Listen to Robot Advice"

gtts_lang = "mr" if lang_now == "मराठी" else ("hi" if lang_now == "हिंदी" else "en")

# Sidebar mein Auto-Voice ON/OFF ka chhota toggle (zarurat pade to mute karne ke liye)
auto_voice = st.sidebar.toggle("🔊 Robot Auto-Voice", value=True)

if auto_voice and st.session_state.last_spoken != voice_text:
    st.session_state.last_spoken = voice_text
    tts = gTTS(text=voice_text, lang=gtts_lang, slow=False)
    audio_bytes = io.BytesIO()
    tts.write_to_fp(audio_bytes)
    audio_bytes.seek(0)
    b64_audio = base64.b64encode(audio_bytes.read()).decode()

    # Hidden Autoplay Audio + Robot Speaking Sound Wave
    components.html(f"""
    <div id="wave-box" style="display:flex; align-items:center; gap:8px; padding:4px 12px; font-family:'Segoe UI',sans-serif; color:#81c784; font-size:0.88rem; font-weight:600;">
        <div class="wave"><span></span><span></span><span></span><span></span></div>
        <span>🤖 रोबो बोलत आहे...</span>
    </div>
    <audio id="roboAudio" autoplay>
        <source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3">
    </audio>
    <style>
        body {{ margin:0; background:transparent; }}
        .wave {{ display:flex; align-items:center; gap:3px; height:18px; }}
        .wave span {{ width:4px; height:6px; background:#4caf50; border-radius:4px; animation: eq 0.6s infinite ease-in-out alternate; }}
        .wave span:nth-child(2) {{ animation-delay: 0.15s; }}
        .wave span:nth-child(3) {{ animation-delay: 0.3s; }}
        .wave span:nth-child(4) {{ animation-delay: 0.45s; }}
        @keyframes eq {{ from {{ height:5px; }} to {{ height:18px; }} }}
    </style>
    <script>
        const audio = document.getElementById("roboAudio");
        audio.onended = () => {{ document.getElementById("wave-box").style.display = "none"; }};
    </script>
    """, height=34)

# Layout: Gauge & Trend Graph on Left, AI Advice on Right
col_main1, col_main2 = st.columns([1.3, 1])

with col_main1:
    st.markdown(f"### 📊 {region}")
    st.write(f"**मातीचा प्रकार (Soil Type):** {reg_info['soil_type'][st.session_state.lang]}")
    st.write(f"**प्रमुख पिके (Major Crops):** {', '.join(reg_info['crops'])}")

    st.markdown(f"<div style='margin-top: 10px;'><span class='{status_class}'>{status_text}</span></div>", unsafe_allow_html=True)

    # Animated Gauge
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = vwc_val,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': t["vwc_title"], 'font': {'size': 16}},
        gauge = {
            'axis': {'range': [0, 100], 'tickwidth': 1},
            'bar': {'color': "#2e7d32" if 18 <= vwc_val <= 60 else ("#c62828" if vwc_val < 18 else "#f57c00")},
            'bgcolor': "white",
            'steps': [
                {'range': [0, 18], 'color': '#ffebee'},
                {'range': [18, 60], 'color': '#e8f5e9'},
                {'range': [60, 100], 'color': '#fff3e0'}
            ],
            'threshold': {'line': {'color': "red", 'width': 4}, 'value': 18.0}
        }
    ))
    fig.update_layout(height=230, margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig, use_container_width=True)

    # Live VWC Trend Area Graph
    st.markdown("##### 📈 ओलावा बदल रेखाचित्र (Moisture Trend)")
    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(
        y=st.session_state.vwc_history,
        mode='lines+markers',
        name='VWC %',
        line=dict(color='#2e7d32', width=3),
        fill='tozeroy',
        fillcolor='rgba(46, 125, 50, 0.15)'
    ))
    fig_trend.update_layout(height=160, margin=dict(l=10, r=10, t=10, b=10), yaxis=dict(range=[0, 100]))
    st.plotly_chart(fig_trend, use_container_width=True)

with col_main2:
    st.markdown(f"### {t['ai_advice']}")

# Live Color-Coded Moisture History Graph
    hist_vals = st.session_state.vwc_history[-15:]
    hist_steps = [f"#{i+1}" for i in range(len(hist_vals))]

    if vwc_val < 18.0:
        line_color, fill_color = "#e53935", "rgba(229, 57, 53, 0.25)"
    elif vwc_val <= 60.0:
        line_color, fill_color = "#43a047", "rgba(67, 160, 71, 0.25)"
    else:
        line_color, fill_color = "#1e88e5", "rgba(30, 136, 229, 0.25)"

    trend_fig = go.Figure()
    trend_fig.add_hrect(y0=0, y1=18, fillcolor="rgba(229,57,53,0.08)", line_width=0)
    trend_fig.add_hrect(y0=18, y1=60, fillcolor="rgba(67,160,71,0.08)", line_width=0)
    trend_fig.add_hrect(y0=60, y1=100, fillcolor="rgba(30,136,229,0.08)", line_width=0)

    trend_fig.add_trace(go.Scatter(
        x=hist_steps,
        y=hist_vals,
        mode="lines+markers",
        line=dict(color=line_color, width=3, shape="spline"),
        marker=dict(size=8, color=line_color),
        fill="tozeroy",
        fillcolor=fill_color,
        name="मिट्टी की नमी (%)"
    ))

    trend_fig.update_layout(
        title="📈 मिट्टी की नमी का लाइव ग्राफ (लाल=सूखा | हरा=सही | नीला=ज़्यादा पानी)",
        yaxis=dict(range=[0, 100], title="नमी (%)"),
        xaxis=dict(title="रीडिंग"),
        height=260,
        margin=dict(l=20, r=20, t=40, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white")
    )

    st.plotly_chart(trend_fig, use_container_width=True)

    # Generate Clean AI Advice (No Raw Markdown Stars)
    if vwc_val < 18.0:
        advice_class = "ai-advice-critical"
        if st.session_state.lang == "मराठी":
            advice_title = "शेतकऱ्यांसाठी तातडीची सूचना"
            advice_body = f"तुमच्या शेतातील जमिनीचा ओलावा खूप कमी ({vwc_val}%) झाला आहे. पिकांना तातडीने पाणी द्या, अन्यथा मूळ सुकून जाऊ शकते."
        elif st.session_state.lang == "हिंदी":
            advice_title = "किसान के लिए चेतावनी"
            advice_body = f"मिट्टी में नमी कम ({vwc_val}%) है। फसलों को तुरंत पानी दें ताकि सूखा न पड़े।"
        else:
            advice_title = "Urgent Farmer Alert"
            advice_body = f"Soil moisture dropped to {vwc_val}%. Immediate irrigation required to protect crops."
    elif 18.0 <= vwc_val <= 60.0:
        advice_class = ""
        if st.session_state.lang == "मराठी":
            advice_title = "उत्कृष्ट कृषी सल्ला"
            advice_body = f"ओलावा {vwc_val}% वर अगदी योग्य आहे! खतांची मात्रा (NPK) आणि जैविक घटक प्रभावीपणे शोषले जात आहेत."
        elif st.session_state.lang == "हिंदी":
            advice_title = "विशेषज्ञ कृषि सलाह"
            advice_body = f"नमी {vwc_val}% पर सही है। पोषक तत्व (NPK) पौधों को आसानी से मिल रहे हैं।"
        else:
            advice_title = "Optimal Growth Advice"
            advice_body = f"Moisture at {vwc_val}% is ideal. Nutrient absorption is currently at its peak."
    else:
        advice_class = "ai-advice-warning"
        if st.session_state.lang == "मराठी":
            advice_title = "अति ओलावा इशारा"
            advice_body = f"जमिनीत पाण्याचा साठा जास्त ({vwc_val}%) झाला आहे. पाण्याचा निचरा करा जेणेकरून मुले कुजणार नाहीत."
        elif st.session_state.lang == "हिंदी":
            advice_title = "अतिरिक्त नमी सलाह"
            advice_body = f"मिट्टी में पानी बहुत ({vwc_val}%) है। जल निकासी की व्यवस्था करें।"
        else:
            advice_title = "High Saturation Warning"
            advice_body = f"Soil is heavily saturated ({vwc_val}%). Check drainage to prevent root rot."

    st.markdown(f"""
    <div class='ai-advice-box {advice_class}'>
        <div style="font-weight: 700; font-size: 1.2rem; margin-bottom: 8px; color: #1b5e20;">✨ {advice_title}</div>
        <div>{advice_body}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.info("💡 **टीप:** शेतात पाणी सोडल्यावर किंवा पाऊस पडल्यावर ही प्रणाली ऑटोमॅटिक अपडेट होते." if st.session_state.lang == "मराठी" else ("💡 **Tip:** System updates automatically on watering or rainfall."))

# Tabs for All Core Parameters
st.markdown("---")
@st.fragment(run_every=2)
def live_dashboard():
    # Shared memory se latest value uthao
    vwc_val = shared["vwc_val"]
    tab1, tab2, tab3, tab4, tab5 = st.tabs(t["tabs"])

    with tab1:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Volumetric Water Content", f"{vwc_val}%")
        c2.metric("Soil Temperature", f"{reg_info['soil_temp']} °C")
        c3.metric("Soil pH (अम्लता)", f"{reg_info['ph']}")
        c4.metric("Electrical Conductivity", f"{reg_info['ec']} dS/m")

        n1, n2, n3 = st.columns(3)
        n1.metric("Nitrogen (नत्र - N)", f"{reg_info['npk']['N']} kg/ha")
        n2.metric("Phosphorus (स्फुरद - P)", f"{reg_info['npk']['P']} kg/ha")
        n3.metric("Potassium (पालाश - K)", f"{reg_info['npk']['K']} kg/ha")

    with tab2:
        w1, w2, w3, w4 = st.columns(4)
        w1.metric("Evapotranspiration", "4.2 mm/day")
        w2.metric("Water Use Efficiency", "88% (High)")
        w3.metric("Water pH & TDS", "7.1 pH / 280 ppm")
        w4.metric("Precipitation / Runoff", "0.0 mm")

    with tab3:
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Ambient Temp", f"{reg_info['ambient_temp']} °C")
        m2.metric("Relative Humidity", f"{reg_info['rh']}%")
        m3.metric("Vapor Pressure Deficit", f"{reg_info['vpd']} kPa")
        m4.metric("Growing Degree Days", f"{reg_info['gdd']}")
        m5.metric("Solar Radiation", f"{reg_info['solar']} MJ/m²")

    with tab4:
        cr1, cr2, cr3, cr4 = st.columns(4)
        cr1.metric("NDVI (फसल हरियाली)", f"{reg_info['ndvi']}")
        cr2.metric("NDWI (पत्ती का पानी)", f"{reg_info['ndwi']}")
        cr3.metric("Leaf Area Index", f"{reg_info['lai']}")
        cr4.metric("Pest & Disease Risk", "Low (सुरक्षित)")

    with tab5:
        b1, b2, b3 = st.columns(3)
        b1.metric("Earthworm Density", "14 / sq.m (सक्रिय)")
        b2.metric("Soil Microbial Activity", "Medium-High")
        b3.metric("Bio-Input Log", "Jeevamrit (जिवामृत) applied 4d ago")

live_dashboard()

# ==========================================
# DASHBOARD UPGRADE: WEATHER + 3-ZONE + REPORT
# ==========================================
st.markdown("---")
st.subheader("🌦️ Live Mausam, 3-Zone Sensors & Kheti Report")

# 1. FREE LIVE WEATHER (Open-Meteo - No API Key Needed)
REGION_COORDS = {
    "Vidarbha": (21.1458, 79.0882),
    "Marathwada": (19.8762, 75.3433),
    "Konkan": (16.9902, 73.3120),
    "Western Maharashtra": (18.5204, 73.8567),
    "North Maharashtra": (19.9975, 73.7898),
}

@st.cache_data(ttl=600)
def get_live_weather(region_name):
    lat, lon = 19.0760, 72.8777  # Default Maharashtra
    for key, coords in REGION_COORDS.items():
        if key.lower() in str(region_name).lower():
            lat, lon = coords
            break
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m,precipitation"
            f"&daily=precipitation_probability_max&timezone=Asia%2FKolkata&forecast_days=1"
        )
        r = requests.get(url, timeout=4).json()
        curr = r.get("current", {})
        daily = r.get("daily", {})
        return {
            "temp": curr.get("temperature_2m", 30.0),
            "humidity": curr.get("relative_humidity_2m", 55),
            "rain_prob": daily.get("precipitation_probability_max", [10])[0],
            "ok": True
        }
    except Exception:
        return {"temp": 31.5, "humidity": 58, "rain_prob": 15, "ok": False}

weather = get_live_weather(region)

w1, w2, w3 = st.columns(3)
w1.metric("🌡️ Temperature", f"{weather['temp']} °C")
w2.metric("💧 Air Humidity", f"{weather['humidity']} %")
w3.metric("🌧️ Rain Chance (Today)", f"{weather['rain_prob']} %")

if weather["rain_prob"] >= 60:
    st.info("🌧️ **Smart Weather Alert:** Aaj barish ka chance zyada hai — pani bachane ke liye pump band rakhna behtar rahega.")

# 2. 3-SENSOR ZONE BREAKDOWN (Zone 1, Zone 2, Zone 3)
base_vwc = float(st.session_state.get("vwc", 0.0))
z1_val = float(st.session_state.get("z1_vwc", max(0.0, min(100.0, round(base_vwc - 2.1, 1)))))
z2_val = float(st.session_state.get("z2_vwc", max(0.0, min(100.0, round(base_vwc + 1.4, 1)))))
z3_val = float(st.session_state.get("z3_vwc", max(0.0, min(100.0, round(base_vwc + 0.7, 1)))))
avg_zone = round((z1_val + z2_val + z3_val) / 3, 1)

st.markdown("#### 📡 3-Zone Soil Moisture Breakdown")
zc1, zc2, zc3, zc4 = st.columns(4)
zc1.metric("Zone 1 (North)", f"{z1_val}%", delta=f"{round(z1_val - avg_zone, 1)}%")
zc2.metric("Zone 2 (Center)", f"{z2_val}%", delta=f"{round(z2_val - avg_zone, 1)}%")
zc3.metric("Zone 3 (South)", f"{z3_val}%", delta=f"{round(z3_val - avg_zone, 1)}%")
zc4.metric("⚖️ Field Average", f"{avg_zone}%", delta="Live Sync" if "Live" in str(sensor_mode) else "Simulated")

# 3. ONE-CLICK KHETI REPORT DOWNLOAD
pump_text = "ON" if shared.get("pump_on", False) else "OFF"
report_time = datetime.now().strftime("%d-%m-%Y %I:%M %p")
crop_limits = CROP_THRESHOLDS.get(selected_crop, {})

kheti_report = f"""========================================
        MAHAAGRI AI - KHETI REPORT
========================================
Date & Time     : {report_time}
Region / Zila   : {region}
Selected Crop   : {selected_crop}
Ideal Moisture  : {crop_limits}

--- LIVE WEATHER ---
Temperature     : {weather['temp']} C
Air Humidity    : {weather['humidity']} %
Rain Chance     : {weather['rain_prob']} %

--- 3-ZONE SOIL MOISTURE ---
Zone 1 (North)  : {z1_val} %
Zone 2 (Center) : {z2_val} %
Zone 3 (South)  : {z3_val} %
Field Average   : {avg_zone} %

--- HARDWARE STATUS ---
Sensor Mode     : {sensor_mode}
Water Pump      : {pump_text}
ESP32 Status    : {st.session_state.get('esp_status', 'N/A')}
========================================
Generated by MahaAgri AI Smart Farming System
"""

st.download_button(
    label="📄 Download Today's Kheti Report (.txt)",
    data=kheti_report,
    file_name=f"MahaAgri_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
    mime="text/plain",
    use_container_width=True
)

# Timeline History
if st.session_state.history:
    st.markdown("---")
    st.subheader(t["history"])
    df_hist = pd.DataFrame(st.session_state.history)
    st.dataframe(df_hist, use_container_width=True)

st.markdown("---")
st.subheader("🤖 MahaAgri AI Krishi Sahayak (Chatbot)")

# API Key load karo (Streamlit Cloud Secrets se)
api_key = st.secrets.get("GEMINI_API_KEY", "")

if not api_key:
    st.warning("Chatbot chalane ke liye Streamlit Secrets mein GEMINI_API_KEY add karein.")
else:
    import io
    import re
    import os
    import json
    import uuid
    try:
        from gtts import gTTS
        TTS_AVAILABLE = True
    except ImportError:
        TTS_AVAILABLE = False

    client = genai.Client(api_key=api_key)
    CHAT_DB_FILE = "chat_history.json"

    # --- CUSTOM CHATBOT CSS ---
    st.markdown("""
    <style>
    div[data-testid="stChatMessage"] {
        border-radius: 14px;
        padding: 12px 16px;
        margin-bottom: 10px;
        border: 1px solid rgba(76, 175, 80, 0.25);
        background-color: rgba(20, 35, 25, 0.45);
    }
    div[data-testid="stChatMessage"]:has(div[data-testid="chatAvatarIcon-user"]) {
        background-color: rgba(35, 55, 45, 0.65);
        border: 1px solid rgba(129, 199, 132, 0.35);
    }
    </style>
    """, unsafe_allow_html=True)

    def load_chats():
        if os.path.exists(CHAT_DB_FILE):
            try:
                with open(CHAT_DB_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict) and data:
                        return data
            except Exception:
                pass
        first_id = str(uuid.uuid4())[:8]
        return {first_id: {"title": "New Chat", "messages": []}}

    def save_chats(chats_dict):
        try:
            clean_data = {}
            for cid, cdata in chats_dict.items():
                clean_msgs = [
                    {"role": m["role"], "content": m["content"]}
                    for m in cdata.get("messages", [])
                ]
                clean_data[cid] = {
                    "title": cdata.get("title", "New Chat"),
                    "messages": clean_msgs
                }
            with open(CHAT_DB_FILE, "w", encoding="utf-8") as f:
                json.dump(clean_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    if "all_chats" not in st.session_state:
        st.session_state.all_chats = load_chats()
    if "current_chat_id" not in st.session_state or st.session_state.current_chat_id not in st.session_state.all_chats:
        st.session_state.current_chat_id = list(st.session_state.all_chats.keys())[-1]
    if "last_audio_bytes" not in st.session_state:
        st.session_state.last_audio_bytes = None
    if "last_image_bytes" not in st.session_state:
        st.session_state.last_image_bytes = None
    if "autoplay_msg_id" not in st.session_state:
        st.session_state.autoplay_msg_id = None

    # --- SIDEBAR: GEMINI-STYLE CHAT HISTORY ---
    with st.sidebar:
        st.markdown("---")
        st.subheader("💬 Chat History")
        if st.button("➕ New Chat", use_container_width=True):
            new_id = str(uuid.uuid4())[:8]
            st.session_state.all_chats[new_id] = {"title": "New Chat", "messages": []}
            st.session_state.current_chat_id = new_id
            save_chats(st.session_state.all_chats)
            st.rerun()

        for cid, cdata in reversed(list(st.session_state.all_chats.items())):
            col_chat, col_del = st.columns([5, 1])
            is_active = (cid == st.session_state.current_chat_id)
            label = f"🟢 {cdata['title']}" if is_active else f"💬 {cdata['title']}"
            with col_chat:
                if st.button(label, key=f"open_{cid}", use_container_width=True):
                    st.session_state.current_chat_id = cid
                    st.rerun()
            with col_del:
                if st.button("🗑️", key=f"del_{cid}"):
                    del st.session_state.all_chats[cid]
                    if not st.session_state.all_chats:
                        new_id = str(uuid.uuid4())[:8]
                        st.session_state.all_chats[new_id] = {"title": "New Chat", "messages": []}
                        st.session_state.current_chat_id = new_id
                    elif st.session_state.current_chat_id == cid:
                        st.session_state.current_chat_id = list(st.session_state.all_chats.keys())[-1]
                    save_chats(st.session_state.all_chats)
                    st.rerun()

    current_chat = st.session_state.all_chats[st.session_state.current_chat_id]
    current_messages = current_chat["messages"]

    # --- QUICK ACTION CHIPS (ONE-CLICK DEMO BUTTONS) ---
    q1, q2, q3, q4 = st.columns(4)
    quick_prompt = None
    if q1.button("🌱 Fasal ka Haal", use_container_width=True):
        quick_prompt = "Mere kheti aur fasal ka abhi ka live haal batao — kya sahi hai aur kya karna chahiye?"
    if q2.button("💧 Pump ON Karo", use_container_width=True):
        quick_prompt = "Water pump abhi ON kar do."
    if q3.button("🛑 Pump OFF Karo", use_container_width=True):
        quick_prompt = "Water pump abhi OFF kar do."
    if q4.button("📡 Live Moisture", use_container_width=True):
        quick_prompt = "ESP32 sensor se abhi ka live soil moisture detect karke batao."

    # --- SCROLLABLE CHAT WINDOW ---
    chat_box = st.container(height=450, border=True)
    with chat_box:
        if not current_messages:
            st.info(
                f"👋 **Namaste!** Main **MahaAgri AI** hoon.\n\n"
                f"Abhi **{region}** mein **{selected_crop}** selected hai (Moisture: **{st.session_state.get('vwc', 0)}%**). "
                f"Upar ke quick buttons dabao, mic se bolo, ya patte ki photo scan karo!"
            )
        for idx, msg in enumerate(current_messages):
            avatar = "👨‍🌾" if msg["role"] == "user" else "🤖"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])
                if msg.get("image"):
                    st.image(msg["image"], width=220)
                if msg.get("audio"):
                    should_autoplay = (idx == st.session_state.autoplay_msg_id)
                    st.audio(msg["audio"], format="audio/mp3", autoplay=should_autoplay)
                    if should_autoplay:
                        st.session_state.autoplay_msg_id = None

    # --- MIC + LEAF PHOTO SCANNER + TEXT INPUT ---
    col_mic, col_scan = st.columns([3, 1.5])
    with col_mic:
        audio_value = st.audio_input("🎤 Bol kar puchein (Marathi / Hindi / English)")
    with col_scan:
        st.write("")
        with st.popover("📸 Leaf Disease Scan", use_container_width=True):
            scan_mode = st.radio("Photo source:", ["Upload Photo", "Use Camera"], horizontal=True)
            uploaded_img = (
                st.file_uploader("Patte ki photo upload karein", type=["jpg", "jpeg", "png"])
                if scan_mode == "Upload Photo"
                else st.camera_input("Patte ki photo khinchein")
            )

    text_prompt = st.chat_input("Ya yahan type karein (Kheti, fasal, moisture, pump control)...")

    # Check Naya Audio ya Nayi Image
    user_audio = None
    if audio_value is not None:
        audio_bytes = audio_value.getvalue()
        if audio_bytes != st.session_state.last_audio_bytes:
            st.session_state.last_audio_bytes = audio_bytes
            user_audio = audio_bytes

    user_image = None
    user_image_mime = "image/jpeg"
    if uploaded_img is not None:
        img_bytes = uploaded_img.getvalue()
        if img_bytes != st.session_state.last_image_bytes:
            st.session_state.last_image_bytes = img_bytes
            user_image = img_bytes
            user_image_mime = getattr(uploaded_img, "type", "image/jpeg") or "image/jpeg"

    active_prompt = quick_prompt or text_prompt

    if active_prompt or user_audio or user_image:
        # Auto-title set karo
        if current_chat["title"] == "New Chat":
            if user_image:
                current_chat["title"] = f"📸 Leaf Scan ({selected_crop[:10]})"
            elif user_audio:
                current_chat["title"] = f"🎤 Voice ({selected_crop[:12]})"
            else:
                current_chat["title"] = active_prompt[:24] + ("..." if len(active_prompt) > 24 else "")

        if user_image:
            current_messages.append({
                "role": "user",
                "content": "📸 *(Patte ki photo scan karne ke liye bheji gayi)*",
                "image": user_image
            })
        elif user_audio:
            current_messages.append({"role": "user", "content": "🎤 *(Voice Message bheja gaya)*"})
        else:
            current_messages.append({"role": "user", "content": active_prompt})

        with chat_box:
            with st.chat_message("assistant", avatar="🤖"):
                spinner_text = (
                    "Patte ki bimari scan kar raha hun..." if user_image
                    else ("Sun kar soch raha hun..." if user_audio else "Soch raha hun...")
                )
                with st.spinner(spinner_text):
                    pump_status = "ON" if shared.get("pump_on", False) else "OFF"
                    current_vwc = st.session_state.get("vwc", 0)
                    esp_status = st.session_state.get("esp_status", "Unknown")
                    crop_info = CROP_THRESHOLDS.get(selected_crop, {})
                    region_info = REGION_DATA.get(region, {})
                    system_prompt = f"""
                  

Tum MahaAgri AI ke smart farming AI Agent ho. Tum is dashboard se direct connected ho.
User se dobara zila, fasal, mausam ya moisture mat pucho — neeche diya gaya LIVE DATA use karke seedha, practical aur exact jawaab do.

--- LIVE DASHBOARD DATA ---
- Selected Region / Zila: {region}
- Region Details: {region_info}
- Selected Crop / Fasal: {selected_crop}
- Crop Ideal Thresholds: {crop_info}
- Current Soil Moisture (VWC): {current_vwc}% (Zone 1: {z1_val}%, Zone 2: {z2_val}%, Zone 3: {z3_val}%)
- Live Weather: Temp {weather['temp']}°C | Humidity {weather['humidity']}% | Rain Chance Today: {weather['rain_prob']}%
- Water Pump (Relay) Status: {pump_status}
- Sensor Mode: {sensor_mode}
- ESP32 Connection Status: {esp_status}
- App Language: {selected_lang}
---------------------------

RULES:
1. User jis bhasha (Marathi, Hindi, Punjabi, Hinglish, ya English) mein bole ya likhe, usi bhasha mein short (2-5 lines) aur clear jawaab do taaki voice mein sunne mein aasaan lage.2. Agar patte (leaf) ki photo aayi hai, to bimari/keeda identify karo, uska kaaran batao, aur 1 desi (organic) + 1 dawai (chemical) upaay batao.
3. Agar user apni kheti ka haal ya "pump chalau kya?" puche, to LIVE DATA (moisture %, 3 zones, aur aaj ka Rain Chance %) dekh kar smart salah do — agar Rain Chance >= 60% hai to barish ka alert do aur pani bachane ke liye pump band rakhne ki salah do (jab tak user zabardasti ON karne na bole).
4. ACTION COMMANDS (sirf tabhi lagao jab user pump chalane, band karne, ya live moisture detect/check karne bole):
   - Pump ON karne bole -> jawaab ke end mein likho: [ACTION:PUMP_ON]
   - Pump OFF karne bole -> jawaab ke end mein likho: [ACTION:PUMP_OFF]
   - Live sensor se moisture detect/refresh karne bole -> jawaab ke end mein likho: [ACTION:DETECT_MOISTURE]
5. LANGUAGE TAG (har jawaab ke bilkul end mein zaroor likho):
   - Marathi jawaab ho to: [LANG:mr]
   - Hindi ya Hinglish jawaab ho to: [LANG:hi]
   - Punjabi jawaab ho to: [LANG:pa]
   - English jawaab ho to: [LANG:en]
"""
                    recent_chat = "\n".join(
                        f"{m['role']}: {m['content']}" for m in current_messages[-6:]
                    )

                    if user_image:
                        api_contents = [
                            types.Part.from_bytes(data=user_image, mime_type=user_image_mime),
                            f"Ye {selected_crop} fasal ke patte ki photo hai. Isme koi bimari, fungal infection, ya keeda hai kya? {selected_lang} bhasha mein short aur practical ilaj batao aur end mein LANG tag lagao."
                        ]
                    elif user_audio:
                        api_contents = [
                            f"Recent chat context:\n{recent_chat}",
                            types.Part.from_bytes(data=user_audio, mime_type="audio/wav"),
                            "Kisan ka ye voice message dhyan se suno aur unki hi bhasha mein short jawaab do. Zaroorat ho to ACTION command aur end mein LANG tag lagao."
                        ]
                    else:
                        api_contents = recent_chat

                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=api_contents,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt
                        )
                    )
                    reply = response.text or ""

                    # Language detect karo TTS ke liye
                    tts_lang = "hi"
                    if "[LANG:mr]" in reply:
                        tts_lang = "mr"
                        reply = reply.replace("[LANG:mr]", "").strip()
                    elif "[LANG:hi]" in reply:
                        tts_lang = "hi"
                        reply = reply.replace("[LANG:hi]", "").strip()
                    elif "[LANG:en]" in reply:
                        tts_lang = "en"
                        reply = reply.replace("[LANG:en]", "").strip()
                    elif "मराठी" in selected_lang:
                        tts_lang = "mr"
                    elif "ਪੰਜਾਬੀ" in selected_lang:
                        tts_lang = "pa"
                    elif "English" in selected_lang:
                        tts_lang = "en"

                    # AI Action Execution
                    if "[ACTION:PUMP_ON]" in reply:
                        reply = reply.replace("[ACTION:PUMP_ON]", "").strip()
                        send_pump_signal(True)
                        reply += "\n\n✅ **Action Done:** Water Pump **ON** kar diya gaya hai."

                    elif "[ACTION:PUMP_OFF]" in reply:
                        reply = reply.replace("[ACTION:PUMP_OFF]", "").strip()
                        send_pump_signal(False)
                        reply += "\n\n🛑 **Action Done:** Water Pump **OFF** kar diya gaya hai."

                    elif "[ACTION:DETECT_MOISTURE]" in reply:
                        reply = reply.replace("[ACTION:DETECT_MOISTURE]", "").strip()
                        try:
                            res = requests.get(f"{esp_base_url}/data", timeout=2)
                            if res.status_code == 200:
                                data = res.json()
                                live_vwc = max(0.0, min(100.0, round(float(data.get("vwc", current_vwc)), 2)))
                                st.session_state.vwc = live_vwc
                                st.session_state.vwc_history.append(live_vwc)
                                st.session_state.esp_status = f"🟢 ESP32 Connected | Last Sync: {datetime.now().strftime('%I:%M:%S %p')}"
                                reply += f"\n\n📡 **Live ESP32 Reading:** Current Soil Moisture **{live_vwc}%** detect hua hai."
                            else:
                                reply += f"\n\n⚠️ ESP32 se valid response nahi mila. Current dashboard moisture **{current_vwc}%** hai."
                        except Exception:
                            reply += f"\n\n⚠️ ESP32 abhi offline/simulation mode mein hai. Current dashboard moisture **{current_vwc}%** hai."

                    # Text ko Voice (MP3) mein convert karo
                    reply_audio = None
                    if TTS_AVAILABLE and reply.strip():
                        try:
                            clean_text = re.sub(r"[^a-zA-Z0-9\u0900-\u097F\u0A00-\u0A7F\s.,?!%।-]", " ", reply)
                            clean_text = re.sub(r"\s+", " ", clean_text).strip()
                            if clean_text:
                                tts_kwargs = {"text": clean_text, "lang": tts_lang, "slow": False}
                                if tts_lang == "en":
                                    tts_kwargs["tld"] = "co.in"
                                mp3_fp = io.BytesIO()
                                gTTS(**tts_kwargs).write_to_fp(mp3_fp)
                                mp3_fp.seek(0)
                                reply_audio = mp3_fp.read()
                        except Exception:
                            reply_audio = None

                    current_messages.append({
                        "role": "assistant",
                        "content": reply,
                        "audio": reply_audio
                    })
                    save_chats(st.session_state.all_chats)
                    st.session_state.autoplay_msg_id = len(current_messages) - 1
                    st.rerun()
import streamlit as st
import cv2
import numpy as np
import easyocr
import asyncio
import edge_tts
import base64
import tempfile
import os
import json
from pathlib import Path
from streamlit_echarts import st_echarts
from knowledge_engine import DrugKnowledgeEngine

# ==========================================
# 1. 의학적 근거 기반 지식베이스 (Knowledge Base - 폴백용)
# ==========================================
# CSV 엔진이 없을 때를 대비한 최소 하드코딩 데이터
MEDICAL_KNOWLEDGE = {
    "아스피린": {
        "contra": ["와파린", "이부프로펜", "나프록센", "클로피도그렐"],
        "reason": "혈액 응고 억제 효과가 과해져 위장 출혈이나 내출혈 위험이 매우 높아집니다."
    },
    "타이레놀": {
        "contra": ["음주", "술", "항경련제"],
        "reason": "간 독성이 급격히 증가하여 간부전이나 심각한 장기 손상을 초래할 수 있습니다."
    },
    "실데나필": {
        "contra": ["니트로글리세린", "질산염 제제", "협심증약"],
        "reason": "혈압이 급격하게 떨어져 심장마비나 쇼크가 발생할 수 있는 치명적 조합입니다."
    },
    "이부프로펜": {
        "contra": ["아스피린", "고혈압약", "이뇨제"],
        "reason": "신장 기능을 저하시키고 혈압 조절 효과를 방해할 수 있습니다."
    }
}

# ==========================================
# 2. CSV 기반 DrugKnowledgeEngine 초기화
# ==========================================
_CSV_FILE = "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"

@st.cache_resource
def init_knowledge_engine():
    if Path(_CSV_FILE).exists():
        try:
            return DrugKnowledgeEngine(_CSV_FILE)
        except Exception as e:
            st.warning(f"병용금기 데이터 로드 실패: {e}")
            return None
    return None

drug_engine = init_knowledge_engine()

# ==========================================
# 3. 페이지 테마 및 스타일 설정 (시니어 최적화)
# ==========================================
st.set_page_config(page_title="Pill-Safe AI", layout="wide")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&display=swap');
    html, body, [class*="css"] { font-family: 'Noto Sans KR', sans-serif; font-size: 24px; }
    .main-title { font-size: 55px; font-weight: 900; color: #1A365D; text-align: center; padding: 20px; background: #EBF8FF; border-radius: 20px; }
    .sub-title { font-size: 36px; font-weight: 700; color: #2D3748; margin-top: 30px; border-left: 12px solid #3182CE; padding-left: 15px; }
    .report-card { background: white; padding: 40px; border-radius: 30px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); border: 4px solid #4299E1; }
    .danger-card { background: #FFF5F5; padding: 40px; border-radius: 30px; border: 8px solid #E53E3E; animation: blink 1.5s infinite; }
    @keyframes blink { 0% { border-color: #E53E3E; } 50% { border-color: #742A2A; } 100% { border-color: #E53E3E; } }
    .stButton>button { width: 100%; height: 100px; font-size: 34px !important; font-weight: 800; border-radius: 25px; background: #3182CE; color: white; }
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# 4. 핵심 로직: 약물 인식 및 매칭 알고리즘
# ==========================================
@st.cache_resource
def init_resources():
    reader = easyocr.Reader(['ko', 'en'])
    # 데이터셋 로드
    db = []
    if os.path.exists("drug_multimodal_dataset.jsonl"):
        with open("drug_multimodal_dataset.jsonl", "r", encoding="utf-8") as f:
            for line in f: db.append(json.loads(line))
    return reader, db

reader, drug_db = init_resources()

def get_standard_name(text):
    """약물 명칭 정규화 알고리즘"""
    text = text.lower().strip()
    # 1. 지식베이스 키워드 매칭
    for key in MEDICAL_KNOWLEDGE.keys():
        if key in text: return key
    # 2. 데이터셋 검색
    for item in drug_db:
        if text in item["text_prompt"].lower():
            return item["structured_data"]["ingredient"]
    return text

# ==========================================
# 5. 멀티모달 기능: 음성 및 그래프
# ==========================================
async def text_to_speech(text, voice):
    communicate = edge_tts.Communicate(text, voice)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        await communicate.save(tmp.name)
        return tmp.name

def play_audio(text, gender="여성"):
    v_model = "ko-KR-SunHiNeural" if gender == "여성" else "ko-KR-InJoonNeural"
    tmp_path = asyncio.run(text_to_speech(text, v_model))
    with open(tmp_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
        st.markdown(f'<audio autoplay="true"><source src="data:audio/mp3;base64,{b64}"></audio>', unsafe_allow_html=True)
    os.unlink(tmp_path)

# ==========================================
# 6. 메인 UI 및 분석 실행
# ==========================================
st.markdown("<div class='main-title'>💊 Pill-Safe AI 스마트 약사</div>", unsafe_allow_html=True)

if 'drugs' not in st.session_state: st.session_state.drugs = []

col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.markdown("<p class='sub-title'>1. 약 등록 (사진/입력)</p>", unsafe_allow_html=True)
    choice = st.radio("방법 선택", ["📷 사진 찍기", "⌨️ 이름 쓰기"], horizontal=True)
    
    if choice == "📷 사진 찍기":
        img = st.camera_input("약 봉투를 카메라에 비춰주세요")
        if img:
            file_bytes = np.asarray(bytearray(img.read()), dtype=np.uint8)
            res = reader.readtext(cv2.imdecode(file_bytes, 1))
            for (_, t, _) in res:
                if len(t) > 1:
                    name = get_standard_name(t)
                    if name not in st.session_state.drugs: st.session_state.drugs.append(name)
            st.rerun()
    else:
        u_input = st.text_input("약 이름을 입력하세요")
        if st.button("추가하기"):
            name = get_standard_name(u_input)
            st.session_state.drugs.append(name)
            st.rerun()

    for i, d in enumerate(st.session_state.drugs):
        c_l, c_r = st.columns([4, 1])
        c_l.info(f"**{d}**")
        if c_r.button("삭제", key=i):
            st.session_state.drugs.pop(i)
            st.rerun()

with col2:
    st.markdown("<p class='sub-title'>2. AI 분석 리포트</p>", unsafe_allow_html=True)
    if not st.session_state.drugs:
        st.write("약을 등록하면 분석이 시작됩니다.")
    else:
        # 위험 분석 알고리즘 실행
        found_conflicts = []
        checked_pairs: set = set()

        if drug_engine is not None:
            # CSV 기반 DrugKnowledgeEngine으로 병용금기 검색
            for drug in st.session_state.drugs:
                result = drug_engine.search_relation(drug)
                for edge in result["edges"]:
                    contra_name = edge["to"].replace(" ", "")
                    for other in st.session_state.drugs:
                        if other != drug and contra_name in other.replace(" ", ""):
                            pair = tuple(sorted([drug, other]))
                            if pair not in checked_pairs:
                                checked_pairs.add(pair)
                                found_conflicts.append({"f": drug, "t": other, "r": edge["label"]})
        else:
            # Fallback: 하드코딩 MEDICAL_KNOWLEDGE 사용
            for drug in st.session_state.drugs:
                if drug in MEDICAL_KNOWLEDGE:
                    for target in MEDICAL_KNOWLEDGE[drug]["contra"]:
                        if any(target in d for d in st.session_state.drugs):
                            found_conflicts.append({"f": drug, "t": target, "r": MEDICAL_KNOWLEDGE[drug]["reason"]})
        
        t1, t2 = st.tabs(["📊 위험 분석", "🔊 음성 가이드"])
        with t1:
            if found_conflicts:
                for c in found_conflicts:
                    st.markdown(f"""<div class="danger-card">
                        <p style="font-size:32px; font-weight:900;">⚠️ 병용 금기 발견!</p>
                        <p><strong>{c['f']}</strong> + <strong>{c['t']}</strong></p>
                        <hr><p>{c['r']}</p></div>""", unsafe_allow_html=True)
            else:
                st.markdown("<div class='report-card'>✅ 현재 복용 약물 간의 위험이 없습니다.</div>", unsafe_allow_html=True)
        
        with t2:
            st.markdown("<div class='report-card'>", unsafe_allow_html=True)
            g = st.radio("목소리 선택", ["여성 (선희)", "남성 (인준)"], horizontal=True)
            msg = f"현재 등록된 약은 {', '.join(st.session_state.drugs)}입니다. "
            msg += f"주의하세요! 위험 조합이 있습니다." if found_conflicts else "모두 안전합니다."
            if st.button("📢 분석 결과 듣기"): play_audio(msg, "여성" if "여성" in g else "남성")
            st.markdown("</div>", unsafe_allow_html=True)
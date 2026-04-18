# 💊 Pill-Safe AI 스마트 약사
시니어를 위한 AI 기반 약물 상호작용 분석 및 음성 안내 서비스입니다.

## 주요 기능
- **OCR 약물 인식**: 사진 촬영을 통한 자동 약물 등록
- **지능형 매칭**: 영문/약어를 표준 한국어 성분명으로 변환
- **병용 금기 분석**: 의학적 근거 기반 실시간 위험 감지
- **멀티모달 TTS**: 고품질 남/여 신경망 음성 안내
- **지식 그래프**: CSV 데이터 기반 병용 금기 관계 시각화

## 설치 방법

```bash
# 1. 저장소 클론
git clone https://github.com/KimTaek-Su/pill-safe-ai-assistant.git
cd pill-safe-ai-assistant

# 2. 의존성 설치
pip install -r requirements.txt
```

## 실행 방법

```bash
streamlit run app_dashboard.py
```

브라우저에서 `http://localhost:8501` 로 접속합니다.

## 필요 데이터 파일 (선택)

| 파일명 | 설명 | 출처 |
|--------|------|------|
| `한국의약품안전관리원_병용금기약물_20240625_utf8.csv` | 병용 금기 약물 목록 (CSV) | 한국의약품안전관리원 공공데이터 |
| `drug_multimodal_dataset.jsonl` | 약물 멀티모달 데이터셋 | `make_multimodal_dataset.py` 실행으로 생성 |

> CSV 파일이 없어도 앱이 실행되며, 하드코딩된 4개 약물(아스피린·타이레놀·실데나필·이부프로펜)에 대한 병용 금기 분석이 제공됩니다.
> CSV 파일이 있으면 전체 데이터 기반 검색과 지식 그래프 시각화가 활성화됩니다.

## 환경 변수 (선택)

`.env` 파일을 생성하거나 환경 변수를 설정합니다:

```
DATA_GO_KR_KEY=<공공데이터포털 API 키>
```

## 프로젝트 구조

```
pill-safe-ai-assistant/
├── app_dashboard.py       # Streamlit 메인 앱
├── app_logic.py           # 지식 그래프 조회 로직
├── knowledge_engine.py    # CSV 기반 DrugKnowledgeEngine
├── requirements.txt       # Python 의존성 목록
├── crawling/              # 공공데이터 크롤링 스크립트
└── README.md
```
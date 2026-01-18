import argparse
import json
from pathlib import Path

import cv2
import pandas as pd
import requests
import os
from typing import List, Tuple


WORKSPACE_DIR = Path(__file__).resolve().parent
ANNOTATIONS_DIR = WORKSPACE_DIR / "라벨링 데이터(VL1)" / "result" / "medicine" / "annotations"
IMAGES_DIR = WORKSPACE_DIR / "원천데이터(VS1)" / "result" / "medicine" / "images"
CSV_PATH = WORKSPACE_DIR / "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"


def normalize_identifier(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return raw
    if raw.startswith("medicine_"):
        return raw
    if raw.isdigit():
        return f"medicine_{raw.zfill(5)}"
    return raw


def resolve_json_path(identifier: str) -> Path:
    identifier = normalize_identifier(identifier)
    return ANNOTATIONS_DIR / f"{identifier}.json"


def resolve_image_path(identifier: str) -> Path:
    identifier = normalize_identifier(identifier)
    candidates = [
        IMAGES_DIR / f"{identifier}.jpg",
        IMAGES_DIR / f"{identifier}.jpeg",
        IMAGES_DIR / f"{identifier}.JPG",
        IMAGES_DIR / f"{identifier}.JPEG",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"이미지를 찾을 수 없습니다: {identifier} (검색: {IMAGES_DIR} / .jpg/.jpeg/.JPG/.JPEG)"
    )


def pick_any_json() -> Path:
    if not ANNOTATIONS_DIR.exists():
        raise FileNotFoundError(f"라벨링 폴더를 찾을 수 없습니다: {ANNOTATIONS_DIR}")
    json_files = sorted(ANNOTATIONS_DIR.glob("medicine_*.json"))
    if not json_files:
        raise FileNotFoundError(f"JSON 파일을 찾을 수 없습니다: {ANNOTATIONS_DIR}")
    return json_files[0]


def extract_bboxes(data: dict) -> list[tuple[int, int, int, int]]:
    boxes: list[tuple[int, int, int, int]] = []
    annotations = data.get("annotations", [])

    # New schema: annotations: [ { bbox: [ {x,y,width,height}, ... ], polygons: [...] } ]
    if isinstance(annotations, list):
        for entry in annotations:
            if not isinstance(entry, dict):
                continue
            bbox = entry.get("bbox")
            if isinstance(bbox, list) and bbox:
                if isinstance(bbox[0], dict):
                    for bb in bbox:
                        try:
                            x = int(round(float(bb["x"])))
                            y = int(round(float(bb["y"])))
                            w = int(round(float(bb["width"])))
                            h = int(round(float(bb["height"])))
                            boxes.append((x, y, w, h))
                        except Exception:
                            continue
                elif len(bbox) == 4:
                    try:
                        x, y, w, h = bbox
                        boxes.append((int(x), int(y), int(w), int(h)))
                    except Exception:
                        pass

    # Legacy schema fallback: annotations: [ { bbox: [x,y,w,h], ... }, ... ]
    if not boxes and isinstance(annotations, list):
        for ann in annotations:
            if not isinstance(ann, dict):
                continue
            bbox = ann.get("bbox")
            if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
                try:
                    x, y, w, h = bbox
                    boxes.append((int(x), int(y), int(w), int(h)))
                except Exception:
                    continue

    return boxes


def load_prohibited_df() -> pd.DataFrame:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV 파일을 찾을 수 없습니다: {CSV_PATH}")
    return pd.read_csv(CSV_PATH, encoding="utf-8")


def annotate_image(image_path: Path, boxes: list[tuple[int, int, int, int]]) -> "cv2.typing.MatLike":
    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"이미지를 열 수 없습니다: {image_path}")
    for x, y, w, h in boxes:
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 3)
    return img


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", help="예: medicine_00004 또는 00004")
    parser.add_argument("--json", help="특정 JSON 경로 지정")
    parser.add_argument("--show", action="store_true", help="OpenCV 창으로 표시")
    parser.add_argument("--out", help="결과 이미지 저장 경로(예: out.jpg)")
    args = parser.parse_args()

    if args.json:
        json_path = Path(args.json)
    elif args.id:
        json_path = resolve_json_path(args.id)
    else:
        json_path = pick_any_json()

    if not json_path.exists():
        raise FileNotFoundError(f"JSON 파일을 찾을 수 없습니다: {json_path}")

    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    identifier = data.get("Identifier") or json_path.stem
    image_path = resolve_image_path(identifier)

    drug_name = (data.get("images") or [{}])[0].get("product_name", "(제품명 없음)")
    print(f"JSON: {json_path}")
    print(f"IMG : {image_path}")
    print(f"제품명: {drug_name}")
    
    # [로직 추가] 제품명에서 성분명 추출하기(괄호 안의 글자 가져오기)
    ingredient_name=""
    if "(" in drug_name:
        # "디아릴정(글리메피리드)" -> "(" 기준으로 자름 -> 뒤쪽 "글리메피리드)" -> ")" 제거
        ingredient_name = drug_name.split("(")[1].replace(")", "")
    else:
        ingredient_name = drug_name # 괄호가 없으면 그냥 제품명으로 검색
        
    print(f"추출된 성분명: {ingredient_name}")
    
    # [로직 추가] 금기 정보 조회 함수 호출
    # API 키가 없으면 None을 넣어도 CSV 검색은 작동하도록 수정했습니다.
    warning_text = get_dur_info(None, ingredient_name)

    boxes = extract_bboxes(data)
    if not boxes:
        print("경고: bbox를 찾지 못했습니다(스키마 확인 필요).")

    img = annotate_image(image_path, boxes)
    
    # [로직 추가] 경고 메시지가 있으면 이미지 하단에 빨간 글씨 쓰기
    if warning_text:
        # 위치: (50, 100), 폰트크기: 1, 색상: (0, 0, 255) -> 빨간색
        cv2.putText(img, warning_text, (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out_path), img)
        print(f"저장: {out_path}")

    if args.show:
        cv2.imshow("Medicine Check", img)
        cv2.waitKey(0)


# 1. 재료 준비 (CSV: 금기 약물)
prohibited_data = None
try:
    prohibited_data = load_prohibited_df()
except Exception:
    prohibited_data = None

SERVICE_KEY = os.getenv("DATA_GO_KR_KEY")
def get_drug_image(service_key, item_name):
    params = {
        'serviceKey': service_key,
        'item_name': item_name,
        'type': 'json'
    }

    response = requests.get(url, params=params, timeout=5)
    response.raise_for_status()
    # 결과 중 'ITEM_iMAGE' 필드에 이미지 주소가 포함되어 있습니다.
    return response.json()

# def get_drung_info(my_key, product_name):
#     # 의약품 제품 허가 정보 조회 서비스 API (예시 URL)
#     url = "http://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService05h"

#     params = {
#         'serviceKey': service_key,
#         'item_name': item_name, # 예: '타이레놀'
#         'type': 'json'
#     }

#     response = requests.get(url, params=params)
#     if response.status_code == 200:
#         return response.json()
#     else:
#         return None
    
# 사용 예시: API 키는 공공데이터포털에서 발급받아야 합니다.
# info = get_derug_info('Your_API_KEY', '타이레놀정500밀리그람')

def get_dur_info(service_key, ingredient_name):
    # 1. CSV 데이터 로드(없으면 로드)
    df = prohibited_data if prohibited_data is not None else load_prohibited_df()
    
    # 2. 성분명 검색
    # na=False: 빈칸이 있어도 에러 안 나게 처리, regex=False: 특수문자 오류 방지
    result = df[df["성분명"].astype(str).str.contains(str(ingredient_name), na=False, regex=False)]
    
    warning_msg = None # 기본값은 '없음'
    
    if not result.empty:
        # 3. 결과 추출: '병용금기성분명' 컴럼을 가져옵니다. (CSV 헤더 이름 확인 필요!)
        # 만약 CSV 헤더가 '금기사유'라면 그것을 가져와도 됩니다.
        bad_ingredient = result.iloc[0]['금기사유']
        
        # 4. 문장 만들기
        warning_msg = f"WARNING: Do not take with {bad_ingredient}!"
        print(f"[경고] {ingredient_name}은(는) {bad_ingredient}와(과) 병용 금기입니다.")  
              
    return warning_msg # 만든 문장을 밖으로 던져줍니다!
    
    url = "http://apis.data.go.kr/1471000/DURPrdtInfoService03/getDurPrdtItemList03"

    params = {
        'serviceKey': service_key,
        'itemName': ingredient_name,
        'type': 'json'
    }

if __name__ == "__main__":
    main()
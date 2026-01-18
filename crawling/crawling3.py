import argparse
import json
from pathlib import Path
import cv2
import pandas as pd
import requests
import os
from typing import Optional

# 1. 경로 설정
WORKSPACE_DIR = Path(__file__).resolve().parent
ANNOTATIONS_DIR = WORKSPACE_DIR / "라벨링 데이터(VL1)" / "result" / "medicine" / "annotations"
IMAGES_DIR = WORKSPACE_DIR / "원천데이터(VS1)" / "result" / "medicine" / "images"
CSV_PATH = WORKSPACE_DIR / "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"

# 전역 변수로 CSV 데이터 로드
prohibited_data = None

# --- [유틸리티 함수] ---
def normalize_identifier(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw: return raw
    if raw.startswith("medicine_"): return raw
    if raw.isdigit(): return f"medicine_{raw.zfill(5)}"
    return raw

def resolve_image_path(identifier: str) -> Path:
    identifier = normalize_identifier(identifier)
    candidates = [IMAGES_DIR / f"{identifier}{ext}" for ext in [".jpg", ".jpeg", ".JPG", ".JPEG"]]
    for candidate in candidates:
        if candidate.exists(): return candidate
    raise FileNotFoundError(f"이미지를 찾을 수 없습니다: {identifier}")

def pick_any_json() -> Optional[Path]:
    if not ANNOTATIONS_DIR.exists(): return None
    json_files = sorted(ANNOTATIONS_DIR.glob("medicine_*.json"))
    return json_files[0] if json_files else None

# [핵심 추가] 제품명으로 ID를 찾는 기능
def find_id_by_name(search_name: str) -> Optional[str]:
    if not ANNOTATIONS_DIR.exists():
        print(f"오류: 폴더가 없습니다. {ANNOTATIONS_DIR}")
        return None
    
    print(f"'{search_name}' 검색 중...")
    # 모든 JSON 파일을 순회하며 제품명을 확인
    for p in ANNOTATIONS_DIR.glob("medicine_*.json"):
        try:
            with p.open("r", encoding="utf-8") as f:
                data = json.load(f)
                product_name = data['images'][0].get("product_name", "")
                if search_name in product_name:
                    print(f"검색 성공: {product_name} (ID: {p.stem})")
                    return p.stem # medicine_04281 형식 반환
        except Exception:
            continue
    return None

def extract_bboxes(data: dict) -> list[tuple[int, int, int, int]]:
    boxes = []
    annotations = data.get("annotations", [])
    if isinstance(annotations, list):
        for entry in annotations:
            bbox = entry.get("bbox")
            if isinstance(bbox, list) and len(bbox) > 0:
                if isinstance(bbox[0], dict): # New schema
                    for bb in bbox:
                        boxes.append((int(bb['x']), int(bb['y']), int(bb['width']), int(bb['height'])))
                elif len(bbox) == 4: # Standard schema
                    boxes.append((int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])))
    return boxes

def load_prohibited_df():
    if not CSV_PATH.exists(): return None
    return pd.read_csv(CSV_PATH, encoding="utf-8")

def get_dur_info(ingredient_name):
    global prohibited_data
    if prohibited_data is None:        
        prohibited_data = load_prohibited_df()
    if prohibited_data is None: return None

    # CSV 열 이름에 맞춰 검색(성분명)
    result = prohibited_data[prohibited_data["성분명"].astype(str).str.contains(str(ingredient_name), na=False)]    
    if not result.empty:
        bad_drug = result.iloc[0].get('병용금기성분명', 'Unknown')
        print(f"\n[!!!경고!!!] '{ingredient_name}'은(는) '{bad_drug}'와(과) 병용 금기입니다!")
        return f"WARNING: Do NOT mix with {bad_drug}!"
    return None

def annotate_image(image_path, boxes):
    img = cv2.imread(str(image_path))
    if img is None: return None
    for x, y, w, h in boxes:
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 3)
    return img

# --- [메인 로직] ---
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", help="약품 ID(예: 04281)")
    parser.add_argument("--name", help="제품명 검색(예: 디아릴)") # 이름 검색 인자 추가
    parser.add_argument("--show", action="store_true", help="OpenCV 창으로 표시")    
    args = parser.parse_args()
    
    # 1. 대상 결정(이름 검색 우선)
    target_id = None
    if args.name:
        target_id = find_id_by_name(args.name)
        if not target_id:
            print(f"'{args.name}'을 포함한 제품을 찾을 수 없습니다.")
            return
    elif args.id:
        target_id = normalize_identifier(args.id)        
    else:
        # 인자가 없으면 아무거나 하나 선택
        any_json = pick_any_json()
        if any_json: target_id = any_json.stem

    if not target_id:
        print("대상을 지정해주세요. (--id 또는 --name)")
        return
    
    # 2. 데이터 로드
    json_path = ANNOTATIONS_DIR / f"{target_id}.json"
    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # 3. 정보 추출 및 이미지 처리
    product_name = data['images'][0].get("product_name", target_id)
    ingredient = product_name.split("(")[1].replace(")", "") if "(" in product_name else product_name
    
    print(f"\n-- 분석 보고서 ---")
    print(f"제품명: {product_name}")
    print(f"성분명: {ingredient}")
    
    warning_text = get_dur_info(ingredient)
    image_path = resolve_image_path(data.get("Identifier") or target_id)
    boxes = extract_bboxes(data)
    img = annotate_image(image_path, boxes)
    
    if img is not None:
        if warning_text:
            cv2.putText(img, warning_text, (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)                              

        if args.show:
            cv2.imshow("Medicine Check", img)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
            
    else:
        print("이미지를 불러올 수 없습니다.")

if __name__ == "__main__":
    main()
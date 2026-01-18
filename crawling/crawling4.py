import argparse
import json
from pathlib import Path
import cv2
import pandas as pd
import os
from typing import Optional

# 1. 경로 설정 (사용자님의 환경에 맞춤)
WORKSPACE_DIR = Path(__file__).resolve().parent
ANNOTATIONS_DIR = WORKSPACE_DIR / "라벨링 데이터(VL1)" / "result" / "medicine" / "annotations"
IMAGES_DIR = WORKSPACE_DIR / "원천데이터(VS1)" / "result" / "medicine" / "images"
CSV_PATH = WORKSPACE_DIR / "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"

def normalize_identifier(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw: return raw
    if raw.startswith("medicine_"): return raw
    if raw.isdigit(): return f"medicine_{raw.zfill(5)}"
    return raw

def resolve_image_path(identifier: str) -> Path:
    identifier = normalize_identifier(identifier)
    for ext in [".jpg", ".jpeg", ".JPG", ".JPEG"]:
        candidate = IMAGES_DIR / f"{identifier}{ext}"
        if candidate.exists(): return candidate
    raise FileNotFoundError(f"이미지 없음: {identifier}")

# [핵심] 제품명으로 ID 찾기 함수
def find_id_by_name(search_name: str) -> Optional[str]:
    if not ANNOTATIONS_DIR.exists(): return None
    print(f"'{search_name}' 검색 중...")
    for p in ANNOTATIONS_DIR.glob("medicine_*.json"):
        try:
            with p.open("r", encoding="utf-8") as f:
                data = json.load(f)
                prod_name = data['images'][0].get("product_name", "")
                if search_name in prod_name:
                    print(f"성공: {prod_name} (ID: {p.stem})")
                    return p.stem
        except: continue
    return None

def main() -> None:
    # 에러의 원인: 여기서 --name이 정의되어 있어야 합니다!
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", help="약품 ID")
    parser.add_argument("--name", help="제품명 검색") 
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()

    target_id = None
    if args.name:
        target_id = find_id_by_name(args.name)
    elif args.id:
        target_id = normalize_identifier(args.id)

    if not target_id:
        print("대상을 찾을 수 없습니다. (ID나 이름을 확인하세요)")
        return

    # 데이터 로드 및 시각화
    json_path = ANNOTATIONS_DIR / f"{target_id}.json"
    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # 제품명 및 이미지 경로
    drug_name = data['images'][0].get("product_name", "알 수 없음")
    img_path = resolve_image_path(data.get("Identifier") or target_id)
    
    # 이미지 읽기 및 박스 그리기
    img = cv2.imread(str(img_path))
    ann = data.get("annotations", [])
    for a in ann:
        bbox = a.get("bbox", [])
        if len(bbox) == 4:
            x, y, w, h = map(int, bbox)
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 3)

    print(f"분석 완료: {drug_name}")
    if args.show:
        cv2.imshow("Check", img)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
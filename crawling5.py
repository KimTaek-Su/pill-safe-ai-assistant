import argparse
import json
import cv2
import pandas as pd
from pathlib import Path
from typing import Optional, Dict

# --- 설정부 ---
WORKSPACE_DIR = Path(__file__).resolve().parent
ANNOTATIONS_DIR = WORKSPACE_DIR / "라벨링 데이터(VL1)" / "result" / "medicine" / "annotations"
IMAGES_DIR = WORKSPACE_DIR / "원천데이터(VS1)" / "result" / "medicine" / "images"
CSV_PATH = WORKSPACE_DIR / "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"

# 전역 캐시: {제품명: ID} 구조로 메모리에 저장
drug_index_cache: Dict[str, str] = {}

def build_index():
    """모든 JSON을 읽어 제품명 인덱스를 생성 (최초 1회 실행)"""
    global drug_index_cache
    if not ANNOTATIONS_DIR.exists(): return
    
    print("데이터 인덱싱 중... (최초 1회)")
    for p in ANNOTATIONS_DIR.glob("medicine_*.json"):
        try:
            with p.open("r", encoding="utf-8") as f:
                data = json.load(f)
                name = data['images'][0].get("product_name", "")
                if name: drug_index_cache[name] = p.stem
        except: continue
    print(f"인덱싱 완료: {len(drug_index_cache)}개의 의약품 로드됨.")

def find_id_by_name(search_query: str) -> Optional[str]:
    """메모리 내 인덱스에서 부분 일치 검색"""
    for name, drug_id in drug_index_cache.items():
        if search_query in name:
            print(f"매칭 성공: {name} -> {drug_id}")
            return drug_id
    return None

def main():
    # 1. 인덱스 생성
    build_index()

    # 2. 인자 처리
    parser = argparse.ArgumentParser(description="의약품 식별 및 병용금기 조회 서비스")
    parser.add_argument("--id", help="약품 ID (예: 04270)")
    parser.add_argument("--name", help="제품명 검색 (예: 두타론)")
    parser.add_argument("--show", action="store_true", help="결과 이미지 표시")
    args = parser.parse_args()

    # 3. 대상 식별
    target_id = None
    if args.name:
        target_id = find_id_by_name(args.name)
    elif args.id:
        target_id = f"medicine_{args.id.zfill(5)}" if args.id.isdigit() else args.id

    if not target_id:
        print("검색 결과가 없습니다.")
        return

    # 4. 시각화 및 정보 연동 (기존 로직 수행)
    # ... (생략: 기존의 cv2 및 병용금기 조회 로직) ...
    print(f"실행 ID: {target_id}")

if __name__ == "__main__":
    main()
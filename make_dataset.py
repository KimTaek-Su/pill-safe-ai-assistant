import json
from pathlib import Path

def create_multimodal_dataset(output_file="drug_multimodal_train.jsonl"):
    dataset = []
    # 1. 모든 라벨링 데이터 순회
    for json_p in ANNOTATIONS_DIR.glob("medicine_*.json"):
        with json_p.open("r", encoding="utf-8") as f:
            data = json.load(f)
            
        drug_name = data['images'][0].get("product_name", "")
        ingredient = drug_name.split("(")[1].replace(")", "") if "(" in drug_name else drug_name
        
        # 2. CSV에서 금기 정보 미리 매칭 (get_dur_info 함수 활용)
        warning_msg = get_dur_info(ingredient) or "병용 금기 정보 없음"
        
        # 3. 멀티모달 쌍 구성
        entry = {
            "image_path": str(IMAGES_DIR / f"{json_p.stem}.jpg"),
            "text_description": f"이 약은 {drug_name}이며, 주성분은 {ingredient}입니다. {warning_msg}",
            "label": {
                "product_name": drug_name,
                "ingredient": ingredient,
                "warning": warning_msg
            }
        }
        dataset.append(entry)

    # 4. JSONL 파일로 저장 (한 줄에 하나의 데이터)
    with open(output_file, "w", encoding="utf-8") as f:
        for item in dataset:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"멀티모달 데이터셋 생성 완료: {len(dataset)}건")
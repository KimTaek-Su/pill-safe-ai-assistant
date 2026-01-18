import json
import pandas as pd
from pathlib import Path

# 경로 설정
WORKSPACE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = WORKSPACE_DIR / "standardized_images"
ANNOTATIONS_DIR = WORKSPACE_DIR / "라벨링 데이터(VL1)" / "result" / "medicine" / "annotations"
CSV_PATH = WORKSPACE_DIR / "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"

def load_prohibited_map():
    """성분명을 키로, 금기 성분 리스트를 값으로 갖는 사전 생성"""
    if not CSV_PATH.exists(): return {}
    
    # utf-8-sig로 읽어야 한글 헤더의 깨짐을 방지할 수 있습니다.
    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
    
    # 실제 컬럼명을 확인하여 매칭 (유연하게 대처)
    cols = df.columns.tolist()
    name_col = next((c for c in cols if "성분명" in c and "병용" not in c), None) # '성분명' 혹은 '성분명1'
    prohib_col = next((c for c in cols if "병용금기성분명" in c or "성분명2" in c), None)
    
    if not name_col or not prohib_col:
        print(f"경고: 예상되는 컬럼명을 찾을 수 없습니다. 현재 컬럼: {cols}")
        # 컬럼명을 못 찾으면 첫 번째와 두 번째 열을 강제로 할당
        name_col, prohib_col = cols[0], cols[1]

    print(f"사용되는 컬럼: '{name_col}' -> '{prohib_col}'")
    
    memo = {}
    for _, row in df.iterrows():
        s1, s2 = str(row[name_col]), str(row[prohib_col])
        if s1 != "nan" and s2 != "nan":
            memo.setdefault(s1, []).append(s2)
    return memo

def generate_dataset():
    prohibited_map = load_prohibited_map()
    output_file = WORKSPACE_DIR / "drug_multimodal_dataset.jsonl"
    
    with open(output_file, "w", encoding="utf-8") as f:
        # 정규화된 이미지 기준으로 루프
        for img_p in IMAGES_DIR.glob("*.jpg"):
            json_p = ANNOTATIONS_DIR / f"{img_p.stem}.json"
            if not json_p.exists(): continue
            
            with open(json_p, "r", encoding="utf-8") as jf:
                data = json.load(jf)
            
            prod_name = data['images'][0].get("product_name", "")
            ingredient = prod_name.split("(")[1].replace(")", "") if "(" in prod_name else prod_name
            
            # 지식 그래프 연계: 금기 성분 가져오기
            danger_list = prohibited_map.get(ingredient, [])
            warning_text = f"주의: {', '.join(danger_list)}와(과) 함께 복용하지 마세요." if danger_list else "알려진 병용 금기 성분 없음."

            # 멀티모달 페이로드
            payload = {
                "image_path": str(img_p.relative_to(WORKSPACE_DIR)),
                "text_prompt": f"이 약은 {prod_name}입니다. 성분은 {ingredient}이며, {warning_text}",
                "structured_data": {
                    "ingredient": ingredient,
                    "contraindications": danger_list
                }
            }
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")

    print(f"멀티모달 데이터셋 생성 완료: {output_file}")

if __name__ == "__main__":
    generate_dataset()
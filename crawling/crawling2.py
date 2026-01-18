import json
 
def transform_pill_data(json_data):
    # 1. 제품명 추출 (images 정보 활용)
    product_info = json_data.get("images", [{}])[0]
    pill_name = product_info.get("product_name", "이름 없음")
    # 2. 본문 내용 추출
    # - 데이터셋 스키마: annotations[0].polygons[*].text
    # - 호환 스키마: annotations[*].text
    text_segments = []
    annotations = json_data.get("annotations", [])
    if isinstance(annotations, list) and annotations and isinstance(annotations[0], dict):
        polygons = annotations[0].get("polygons")
        if isinstance(polygons, list):
            text_segments = [p.get("text", "") for p in polygons if isinstance(p, dict)]

    if not text_segments and isinstance(annotations, list):
        text_segments = [ann.get("text", "") for ann in annotations if isinstance(ann, dict)]

    full_content = " ".join([t for t in text_segments if t]).strip()
    # 3. 결과물 구성
    return {
        "pill_name": pill_name,
        "source": "공공데이터 (의약품 OCR 데이터)",
        "content": full_content
    }
 
# 파일 로드 및 실행 예시
# with open('medicine_24317.json', 'r', encoding='utf-8') as f:
#    raw_data = json.load(f)
#    result = transform_pill_data(raw_data)
#    print(result)
import cv2
import numpy as np
from pathlib import Path
from tqdm import tqdm # 진행률 표시를 위해 필요 (pip install tqdm)

# 경로 설정
WORKSPACE_DIR = Path(__file__).resolve().parent
INPUT_IMG_DIR = WORKSPACE_DIR / "원천데이터(VS1)" / "result" / "medicine" / "images"
OUTPUT_IMG_DIR = WORKSPACE_DIR / "processed_images" # 결과물이 저장될 새 폴더

def process_medicine_image(img_path, size=(224, 224)):
    img = cv2.imread(str(img_path))
    if img is None: return False

    # 1. 배경 제거 (GrabCut) - 약품 인식률 향상의 핵심
    mask = np.zeros(img.shape[:2], np.uint8)
    bgdModel = np.zeros((1, 65), np.float64)
    fgdModel = np.zeros((1, 65), np.float64)
    h, w = img.shape[:2]
    # 중앙 80% 영역을 전경으로 가정
    rect = (int(w*0.1), int(h*0.1), int(w*0.8), int(h*0.8))
    
    try:
        cv2.grabCut(img, mask, rect, bgdModel, fgdModel, 3, cv2.GC_INIT_WITH_RECT)
        mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
        img = img * mask2[:, :, np.newaxis]
    except:
        pass # GrabCut 실패 시 원본 그대로 진행

    # 2. 리사이즈 (표준화)
    img_resized = cv2.resize(img, size, interpolation=cv2.INTER_AREA)

    # 3. 저장
    save_path = OUTPUT_IMG_DIR / img_path.name
    cv2.imwrite(str(save_path), img_resized)
    return True

def main():
    OUTPUT_IMG_DIR.mkdir(parents=True, exist_ok=True)
    image_files = list(INPUT_IMG_DIR.glob("*.jpg")) + list(INPUT_IMG_DIR.glob("*.png"))
    
    print(f"총 {len(image_files)}장의 이미지 처리를 시작합니다...")
    
    success_count = 0
    for img_p in tqdm(image_files):
        if process_medicine_image(img_p):
            success_count += 1
            
    print(f"전처리 완료! 저장 위치: {OUTPUT_IMG_DIR}")
    print(f"성공: {success_count} / 실패: {len(image_files) - success_count}")

if __name__ == "__main__":
    main()
import cv2
import numpy as np
from pathlib import Path

try:
    from tqdm import tqdm
except ModuleNotFoundError:
    # tqdm가 설치되지 않은 환경에서도 동작하도록 폴백 처리
    def tqdm(iterable, *args, **kwargs):
        return iterable

# 경로 설정
WORKSPACE_DIR = Path(__file__).resolve().parent
INPUT_DIR = WORKSPACE_DIR / "원천데이터(VS1)" / "result" / "medicine" / "images"
OUTPUT_DIR = WORKSPACE_DIR / "standardized_images" # 정규화된 이미지 저장 폴더

def letterbox_image(image, size=(512, 512), color=(0, 0, 0)):
    """이미지 비율을 유지하며 패딩을 추가하여 규격을 맞춤"""
    ih, iw = image.shape[:2]
    w, h = size
    scale = min(w/iw, h/ih)
    nw = int(iw * scale)
    nh = int(ih * scale)

    # 리사이즈
    image_resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_CUBIC)
    
    # 캔버스 생성 및 이미지 중앙 배치
    new_image = np.full((h, w, 3), color, dtype=np.uint8)
    top = (h - nh) // 2
    left = (w - nw) // 2
    new_image[top:top+nh, left:left+nw, :] = image_resized
    
    return new_image

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    image_files = list(INPUT_DIR.glob("*.jpg")) + list(INPUT_DIR.glob("*.png"))
    
    print(f"총 {len(image_files)}장의 최소 정규화를 시작합니다...")
    
    for img_p in tqdm(image_files):
        img = cv2.imread(str(img_p))
        if img is None: continue

        # 1. 비율 유지 리사이즈 및 패딩 (Letterboxing)
        # 고해상도 정보 보존을 위해 512x512 추천
        standardized_img = letterbox_image(img, size=(512, 512))

        # 2. 저장 (수치 정규화 0~1은 학습 코드 내에서 수행하는 것이 효율적임)
        save_path = OUTPUT_DIR / img_p.name
        cv2.imwrite(str(save_path), standardized_img)

    print(f"정규화 완료! 저장 위치: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
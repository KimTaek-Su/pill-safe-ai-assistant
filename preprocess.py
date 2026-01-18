def preprocess_for_mobile(image_path: Path, output_dir: Path):
    img = cv2.imread(str(image_path))
    if img is None: return

    # 1. GrabCut을 이용한 배경 제거 (약 영역 중심 추출)
    mask = np.zeros(img.shape[:2], np.uint8)
    bgdModel = np.zeros((1, 65), np.float64)
    fgdModel = np.zeros((1, 65), np.float64)
    
    # 이미지 중앙부 위주로 ROI 설정
    h, w = img.shape[:2]
    rect = (int(w*0.1), int(h*0.1), int(w*0.8), int(h*0.8))
    
    cv2.grabCut(img, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
    mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
    img = img * mask2[:, :, np.newaxis]

    # 2. 해상도 표준화 (224x224)
    img_resized = cv2.resize(img, (224, 224), interpolation=cv2.INTER_AREA)

    # 3. 저장
    output_dir.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_dir / image_path.name), img_resized)
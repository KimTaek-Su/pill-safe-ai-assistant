import pandas as pd
import json
from pathlib import Path
from typing import Dict, List, Any

FOOD_INTERACTIONS = {
    "sildenafil": [
        {"food": "자몽쥬스", "reason": "약물의 혈중 농도를 높여 부작용 위험을 증가시킬 수 있습니다."},
        {"food": "고지방 식사", "reason": "약효가 나타나는 시간을 지연시킬 수 있습니다."}
    ],
    "clarithromycin": [
        {"food": "자몽쥬스", "reason": "심각한 심부정맥 위험이 있을 수 있습니다."}
    ],
    "caffeine": [
        {"food": "감기약/진통제", "reason": "심장 두근거림이나 불면증을 유발할 수 있습니다."}
    ]
}

class DrugKnowledgeEngine:
    def __init__(self, csv_path: str):
        self.csv_path = Path(csv_path)
        self.df = self._load_csv()
        self._prepare_data() # 검색용 정규화 데이터 생성

    def _load_csv(self) -> pd.DataFrame:
        # CSV 파일이 없으면 빈 DataFrame 반환 (graceful fallback)
        if not self.csv_path.exists():
            return pd.DataFrame(columns=["성분명", "병용금기성분명", "금기사유"])
        # utf-8-sig뿐만 아니라 cp949(EUC-KR)도 시도하여 한글 깨짐 방지
        try:
            return pd.read_csv(self.csv_path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            try:
                return pd.read_csv(self.csv_path, encoding="cp949")
            except (UnicodeDecodeError, Exception):
                return pd.DataFrame(columns=["성분명", "병용금기성분명", "금기사유"])

    def _prepare_data(self):
        if self.df.empty:
            self.name_c = "성분명"
            self.prohib_c = "병용금기성분명"
            self.reason_c = "금기사유"
            return

        cols = self.df.columns.tolist()
        self.name_c = next((c for c in cols if "성분명" in c and "병용" not in c), cols[0])
        self.prohib_c = next((c for c in cols if "병용금기성분명" in c or "성분명2" in c), cols[1])
        self.reason_c = next((c for c in cols if "금기사유" in c or "사유" in c), None)

        # [중요] 모든 데이터의 공백을 제거한 검색용 컬럼 추가
        self.df['search_name'] = self.df[self.name_c].astype(str).str.replace(" ", "")
        self.df['search_prohib'] = self.df[self.prohib_c].astype(str).str.replace(" ", "")

    def search_relation(self, ingredient: str) -> Dict[str, Any]:
        query = ingredient.replace(" ", "") # 검색어도 공백 제거

        nodes = [{"id": query, "label": query, "type": "target"}]
        edges = []
        seen = set()

        if self.df.empty:
            return {"center": query, "nodes": nodes, "edges": edges, "total_count": 0}

        # 양방향 부분 일치 검색
        mask = (self.df['search_name'].str.contains(query, na=False, case=False)) | \
               (self.df['search_prohib'].str.contains(query, na=False, case=False))
        results = self.df[mask]

        nodes = [{"id": query, "label": query, "type": "target"}]
        edges = []
        seen = set()

        for _, row in results.iterrows():
            side_a = str(row[self.name_c])
            side_b = str(row[self.prohib_c])
            
            # 검색어가 A에 있으면 상대방인 B를 타겟으로 함
            target_node = side_b if query in side_a.replace(" ", "") else side_a
            reason = str(row[self.reason_c]) if self.reason_c and pd.notna(row[self.reason_c]) else "병용 금기"

            if target_node != query and target_node not in seen:
                nodes.append({"id": target_node, "label": target_node, "type": "contraindication"})
                seen.add(target_node)
                edges.append({"from": query, "to": target_node, "label": reason})

        return {"center": query, "nodes": nodes, "edges": edges, "total_count": len(seen)}

if __name__ == "__main__":
    CSV_FILE = "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"
    engine = DrugKnowledgeEngine(CSV_FILE)
    
    # 1단계 테스트: 영문 성분명으로 검색 (데이터에 있는 것이 확인됨)
    search_term = "sildenafil" # '실데나필' 대신 영문 입력
    result = engine.search_relation(search_term)
    
    # 만약 sildenafil로도 안 나온다면, 샘플에 있는 이름을 넣어보세요.
    if result['total_count'] == 0:
        search_term = "clarithromycin"
        result = engine.search_relation(search_term)

    print(f"\n['{search_term}'] 검색 결과 건수: {result['total_count']}")
    print(json.dumps(result, indent=2, ensure_ascii=False))
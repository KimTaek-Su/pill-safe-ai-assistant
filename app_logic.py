import os
from knowledge_engine import DrugKnowledgeEngine

_CSV_PATH = "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"
_engine = None


def _get_engine() -> DrugKnowledgeEngine:
    """DrugKnowledgeEngine 싱글톤 인스턴스를 반환합니다.
    CSV 파일이 없으면 빈 엔진(graceful fallback)을 반환합니다."""
    global _engine
    if _engine is None:
        _engine = DrugKnowledgeEngine(_CSV_PATH)
    return _engine


def get_knowledge_graph(ingredient_name: str) -> dict:
    """성분명으로 병용금기 지식 그래프를 조회합니다."""
    engine = _get_engine()
    if engine.df.empty:
        return {}

    result = engine.search_relation(ingredient_name)
    return {
        "target_ingredient": ingredient_name,
        "contraindications": [
            {
                "forbidden_with": e["to"],
                "reason": e["label"],
                "severity": "High"
            }
            for e in result["edges"]
        ]
    }
import pandas as pd
from pathlib import Path
from knowledge_engine import DrugKnowledgeEngine

_CSV_FILE = "한국의약품안전관리원_병용금기약물_20240625_utf8.csv"
_engine: DrugKnowledgeEngine | None = None
prohibited_data: pd.DataFrame | None = None

if Path(_CSV_FILE).exists():
    try:
        _engine = DrugKnowledgeEngine(_CSV_FILE)
        prohibited_data = _engine.df
    except Exception as e:
        print(f"[app_logic] DrugKnowledgeEngine 초기화 실패: {e}")


def get_knowledge_graph(ingredient_name):
    # CSV에서 해당 성분이 포함된 모든 금기 조합을 가져옴
    if _engine is not None:
        result = _engine.search_relation(ingredient_name)
        graph = {
            "target_ingredient": ingredient_name,
            "contraindications": []
        }
        for edge in result["edges"]:
            graph["contraindications"].append({
                "forbidden_with": edge["to"],
                "reason": edge["label"],
                "severity": "High"
            })
        return graph

    # Fallback: pandas DataFrame 직접 사용
    if prohibited_data is None:
        return {}

    related_prohibitions = prohibited_data[
        prohibited_data["성분명"].str.contains(ingredient_name, na=False)
    ]

    graph = {
        "target_ingredient": ingredient_name,
        "contraindications": []
    }

    for _, row in related_prohibitions.iterrows():
        graph["contraindications"].append({
            "forbidden_with": row["병용금기성분명"],
            "reason": row.get("금기사유", "심각한 부작용 위험"),
            "severity": "High"
        })

    return graph
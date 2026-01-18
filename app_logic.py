def get_knowledge_graph(ingredient_name):
    # CSV에서 해당 성분이 포함된 모든 금기 조합을 가져옴
    if prohibited_data is None: return {}
    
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
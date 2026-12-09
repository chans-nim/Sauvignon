"""Apply the scoped 2026-12-09 robot review without refreshing market data."""
from __future__ import annotations

import copy
import json
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data/theme/theme_major_middle_stock_classification_dup_allowed.json"
AS_OF = "2026-12-09"
PRESS = "https://www.hankyung.com/article/2026120874641"
# Media-reported relationships are deliberately distinct from announced agreements.
REVIEW = {
    "277810": ("삼성 로봇 생태계", "삼성전자 중심 로봇 공급망", "ecosystem_reported"),
    "058610": ("정밀 감속기", "삼성전자 접촉·LG전자 협력 논의 보도", "discussion_reported"),
    "264850": ("감속기·감속모터", "삼성전자 접촉 보도", "discussion_reported"),
    "389500": ("정밀 감속기", "현대차 로봇 공급망 협력 보도", "cooperation_reported"),
    "101170": ("정밀 감속기", "현대차 로봇 공급망 협력 보도", "cooperation_reported"),
    "012330": ("로봇 액추에이터", "보스턴다이내믹스 아틀라스 액추에이터 공급 협력 발표", "agreement_announced"),
    "204320": ("로봇 액추에이터", "현대차 로봇 부품 전략 관련 보도; HL그룹 소속", "cooperation_reported"),
    "190510": ("로봇 비전·카메라", "현대차 로봇 카메라 공급망 협력 보도", "cooperation_reported"),
    "307180": ("로봇 비전·카메라 관련", "현대차 로봇 카메라 공급망 협력 보도; 개별 공급 품목·계약은 별도 확인 필요", "cooperation_reported"),
}
ROBOT = {"majorCategory": "기계", "middleCategory": "로봇/자동화"}


def update(data: dict) -> dict:
    result = copy.deepcopy(data)
    stocks = result["stock_to_sectors"]
    codes = [s["stockCode"] for s in stocks]
    if len(codes) != len(set(codes)) or not set(REVIEW).issubset(codes):
        raise ValueError("Expected unique canonical stocks and all nine reviewed codes")
    for stock in stocks:
        if stock["stockCode"] not in REVIEW:
            continue
        theme, relationship, status = REVIEW[stock["stockCode"]]
        if ROBOT not in stock["sectors"]:
            stock["sectors"].append(dict(ROBOT))
        sources = [{"url": PRESS, "publishedDate": "2026-12-08", "evidenceLevel": "press_report"}]
        if stock["stockCode"] == "012330":
            sources.append({"url": "https://www.mobis.com/kr/aboutus/press.do?category=press&idx=6158", "publishedDate": "2026-01-08", "evidenceLevel": "official"})
        if stock["stockCode"] == "204320":
            sources.append({"url": "https://www.hlmando.com/ko/solution/open-innovation/robot-actuator.do", "accessedDate": AS_OF, "evidenceLevel": "official", "scope": "액추에이터 사업 확인; 특정 고객 공급 계약 확인 근거가 아님"})
        if stock["stockCode"] == "277810":
            sources.append({"url": "https://kind.krx.co.kr/external/2026/08/14/002335/20260814008101/11012.htm", "publishedDate": "2026-08-14", "evidenceLevel": "official", "scope": "2026-06-30 기준 삼성전자 지분 35%"})
        stock["robotTheme"] = {"reviewedAsOf": AS_OF, "subThemes": [theme], "relationship": relationship, "relationshipStatus": status, "sources": sources, "note": "테마 편입은 양산 공급·독점 계약·매출 발생 확정을 의미하지 않음"}

    # Rebuild every mirror from the canonical records, preserving category order.
    groups = {(m["majorCategory"], sub["middleCategory"]): [] for m in result["major_categories"] for sub in m["subCategories"]}
    for stock in stocks:
        for sector in stock["sectors"]:
            groups.setdefault((sector["majorCategory"], sector["middleCategory"]), []).append(stock)
    majors = []
    for major in dict.fromkeys(path[0] for path in groups):
        subs = []
        for (name, middle), members in groups.items():
            if name == major:
                members.sort(key=lambda s: (-float(s.get("marketCap") or 0), s["stockName"], s["stockCode"]))
                subs.append({"middleCategory": middle, "count": len(members), "stocks": members})
        majors.append({"majorCategory": major, "count": sum(s["count"] for s in subs), "subCategories": subs})
    result["major_categories"] = majors
    result["extracted_stock_count"] = sum(len(s["sectors"]) for s in stocks)
    result["unique_stock_count"] = len(stocks)
    result["actual_multi_sector_stock_count_in_source"] = sum(len(s["sectors"]) > 1 for s in stocks)
    result["major_category_count"] = len(majors)
    result["middle_category_count"] = len(groups)
    # Keep the original full-universe review date; this update reviews only nine.
    result["robot_theme_review_as_of"] = AS_OF
    note = "2026-12-09 지정 9종목의 로봇 테마 보완. 공식 발표와 언론의 협력·접촉 보도를 robotTheme에서 구분. 기존 업종 및 시세 스냅샷 유지."
    if note not in result.setdefault("classification_notes", []):
        result["classification_notes"].append(note)
    return result


if __name__ == "__main__":
    data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
    DEFAULT_PATH.write_text(json.dumps(update(data), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

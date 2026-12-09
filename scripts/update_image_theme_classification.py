"""Reconcile five user-supplied theme images with canonical stock identities.

This is a dated theme review, not a market-data refresh or a CPO supplier list.
Run with ``python -m scripts.update_image_theme_classification``.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "data/theme/theme_major_middle_stock_classification_dup_allowed.json"
REPORT_PATH = ROOT / "data/theme/image_theme_review_20261209.json"
AS_OF = "2026-12-09"
REVIEW_ID = "image-themes-20261209"
IMAGES = {
    "image_6g": "첨부 1: 6G 통신 관련주 총정리",
    "image_optical": "첨부 2: 광통신 부품·광소재 / 장비·네트워크 / 관련 장비",
    "image_quantum": "첨부 3: 양자내성암호·양자보안·네트워크 보안 분류표",
    "image_quotes": "첨부 4: 양자암호/양자컴퓨팅 시세 화면 (촬영일 미상)",
    "image_ai": "첨부 5: AI 에이전트 관련주 분류표",
}
SOURCES = {
    "lig_rename": {"url": "https://kind.krx.co.kr/external/2026/03/26/003520/20260318003333/70659.htm", "level": "official", "scope": "이노와이어리스에서 엘아이지아큐버로 상호 변경"},
    "lig_business": {"url": "https://www.ligaccuver.com/pages/kor/main.asp", "level": "official", "scope": "5G/6G 무선망 시험·품질 검증 사업"},
    "gan": {"url": "https://ettrends.etri.re.kr/ettrends/215/0905215001/0905215001.html", "level": "research", "scope": "RFHIC·웨이비스의 GaN 산업 위치 및 RF·5G/6G 응용"},
    "rf_package": {"url": "https://samara.kr/disclosure/20250814002851", "level": "filing_mirror", "scope": "RF머트리얼즈 무선·광통신용 반도체 패키지"},
    "light": {"url": "https://kind.krx.co.kr/external/2026/03/16/002010/20260316005805/11011.htm", "level": "official", "scope": "빛샘전자 광통신 선로부품·네트워크 사업"},
    "tmc": {"url": "https://kwcomp.fnguide.com/CompanyInfo/Snapshot?cmp_cd=217590", "level": "company_profile", "scope": "선박·해양 케이블 및 광케이블 사업"},
    "fiber": {"url": "https://fiberpro.com/product_upload/FD3000_TS3000_Distributed_Temperature_Sensing_Fiber_Optic_Repeater.pdf", "level": "official", "scope": "광섬유 센서·광학 측정 기술; CPO 공급 확인 자료가 아님"},
    "quantum_chain": {"url": "https://www.hanaw.com/download/research/FileServer/WEB/info/small_cap/2025/02/25/2025_Theme.pdf", "level": "research", "scope": "아이씨티케이·엑스게이트·우리로·코위버·한국첨단소재의 양자보안 연관 기술"},
    "advanced": {"url": "https://kind.krx.co.kr/external/2026/01/09/000328/20260109001038/10001.htm", "level": "official", "scope": "한국첨단소재 QKD용 광부품·모듈 개발·공급; 완제품 장비 업체와 구분"},
    "dream": {"url": "https://www.dreamsecurity.com/", "level": "official", "scope": "PQC 암호모듈 및 양자키관리 솔루션"},
    "raon": {"url": "https://www.raon.com/ko/about/news_list/view/558", "level": "official", "scope": "양자내성암호 보안 체계 공급 발표"},
    "aton": {"url": "https://www.atoncorp.com/press-view/117", "level": "official", "scope": "Quantum Safe 인증·보안 솔루션"},
    "genians": {"url": "https://www.genians.co.kr/pr-room/press/20261022?hs_amp=true", "level": "official", "scope": "ZTNA 게이트웨이 인증·키 교환 단계 PQC 적용"},
    "kica": {"url": "https://www.market-ink.co.kr/news/articleView.html?idxno=16419", "level": "press_report", "scope": "한국정보인증 공동인증서용 PQC 솔루션 상용화 보도"},
    "crosscert": {"url": "https://patents.google.com/patent/KR102978859B1/ko", "level": "patent", "scope": "한국전자인증 PQC 기반 월렛 특허; 상용 매출 증거가 아님"},
    "ksign": {"url": "https://zdnet.co.kr/view/?no=20260430080052", "level": "press_report", "scope": "양자내성암호 전환 핵심기술 개발 과제 협약 보도"},
    "ranix": {"url": "https://www.ranix.co.kr/kr/ir/data.php?bgu=view&idx=476", "level": "official", "scope": "하이브리드 PQC 보안칩 개발 및 TRNG IP 검증 발표"},
    "konan": {"url": "https://www.konantech.com/company/news/974", "level": "official", "scope": "기업용 AI Agent 플랫폼 Agent-X 출시"},
    "polaris": {"url": "https://api.polarisoffice.com/ko/ai-agent", "level": "official", "scope": "AI 오피스 에이전트 서비스"},
    "ai_applications": {"url": "https://kind.krx.co.kr/external/2024/03/13/002632/20240313006210/00591.htm", "level": "official", "scope": "마음AI 플랫폼 및 셀바스AI·바이브컴퍼니·플리토의 AI 응용 사업 분야; 최신 에이전트 출시 여부와 구분"},
    "daquv": {"url": "https://daquv.com/ko/news", "level": "official", "scope": "다큐브의 기업용 AI 사업; 첨부 광통신 종목의 정체를 확정하는 자료는 아님"},
    "daquv_listing": {"url": "https://thevc.kr/daquv", "level": "company_profile", "scope": "동명 다큐브는 비상장으로 안내됨"},
}

# code, current name, image subtheme. These are thematic memberships, not orders.
GROUPS = [
    ("6g", "인프라", "6G 통신", ["image_6g"], [
        ("218410", "RFHIC", "RF 반도체·전력증폭기"),
        ("289930", "웨이비스", "RF 반도체·전력증폭기"),
        ("327260", "RF머트리얼즈", "RF 반도체 패키지"),
        ("032500", "케이엠더블유", "기지국 안테나·필터"),
        ("088800", "에이스테크", "기지국 안테나·필터"),
        ("050890", "쏠리드", "이동통신 장비"),
        ("073490", "LIG아큐버", "통신망 시험·검증 / 이동통신 장비"),
        ("138080", "오이솔루션", "광통신 부품"),
        ("380540", "옵티코어", "광통신 부품"),
        ("010170", "대한광통신", "광섬유·광케이블"),
        ("039560", "다산네트웍스", "네트워크 장비"),
        ("264450", "유비쿼스", "네트워크 장비"),
        ("005930", "삼성전자", "6G 통신 기술·인프라"),
        ("030200", "KT", "6G 통신 기술·인프라"),
    ]),
    ("optical", "인프라", "광통신/광부품", ["image_optical"], [
        ("138080", "오이솔루션", "광통신 부품"),
        ("380540", "옵티코어", "광통신 부품"),
        ("010170", "대한광통신", "광섬유·광케이블"),
        ("072950", "빛샘전자", "광통신 선로부품·광분배"),
        ("109080", "옵티시스", "디지털 광링크"),
        ("046970", "우리로", "광분배기·광소자"),
        ("050890", "쏠리드", "통신 중계기·네트워크 장비"),
        ("217590", "티엠씨", "광케이블·통신 인프라"),
        ("056360", "코위버", "광전송 장비"),
        ("062970", "한국첨단소재", "PLC 광소자·광모듈"),
    ]),
    ("quantum", "IT/플랫폼", "양자보안", ["image_quantum", "image_quotes"], [
        ("203650", "드림시큐리티", "양자내성암호(PQC)"),
        ("042510", "라온시큐어", "양자내성암호(PQC)"),
        ("158430", "아톤", "양자내성암호(PQC)"),
        ("456010", "아이씨티케이", "양자보안 반도체·PUF"),
        ("115500", "케이씨에스", "양자보안 하드웨어"),
        ("115440", "우리넷", "양자암호통신·전송 장비"),
        ("046970", "우리로", "양자암호통신·단일광자 검출"),
        ("056360", "코위버", "양자암호통신·전송 장비"),
        ("356680", "엑스게이트", "양자보안 VPN"),
        ("263860", "지니언스", "PQC 적용 네트워크 보안"),
        ("054920", "한컴위드", "암호·인증 보안 / PQC 관련"),
        ("053300", "한국정보인증", "PQC 인증서"),
        ("041460", "한국전자인증", "PQC 인증·월렛 연구·특허"),
        ("192250", "케이사인", "PQC 전환·암호화"),
        ("317120", "라닉스", "PQC 보안 반도체"),
        ("062970", "한국첨단소재", "QKD 광부품·모듈"),
    ]),
    ("security", "IT/플랫폼", "정보보안", ["image_quantum", "image_quotes"], [
        ("203650", "드림시큐리티", "암호·인증 보안"),
        ("042510", "라온시큐어", "인증·접근 보안"),
        ("158430", "아톤", "인증·핀테크 보안"),
        ("456010", "아이씨티케이", "보안칩·PUF"),
        ("115500", "케이씨에스", "보안 하드웨어"),
        ("356680", "엑스게이트", "VPN·네트워크 보안"),
        ("263860", "지니언스", "NAC·네트워크 접근제어"),
        ("054920", "한컴위드", "데이터·인증 보안"),
        ("053300", "한국정보인증", "전자서명·인증"),
        ("041460", "한국전자인증", "전자서명·인증"),
        ("192250", "케이사인", "데이터 암호화"),
        ("317120", "라닉스", "하드웨어 보안"),
    ]),
    ("ai", "IT/플랫폼", "AI 에이전트/응용AI", ["image_ai"], [
        ("402030", "코난테크놀로지", "기업용 AI·에이전트"),
        ("304100", "솔트룩스", "AI 에이전트 플랫폼"),
        ("108860", "셀바스AI", "음성인식·음성합성"),
        ("377480", "마음AI", "생성형 AI·업무 자동화"),
        ("041020", "폴라리스오피스", "AI 오피스"),
        ("301300", "바이브컴퍼니", "AI 데이터·분석"),
        ("300080", "플리토", "AI 언어 데이터·번역"),
    ]),
]

EVIDENCE = {
    "218410": ["gan"], "289930": ["gan"], "327260": ["rf_package"],
    "073490": ["lig_rename", "lig_business"], "072950": ["light"],
    "217590": ["tmc"], "046970": ["quantum_chain"], "056360": ["quantum_chain"],
    "062970": ["advanced", "quantum_chain"], "456010": ["quantum_chain"],
    "356680": ["quantum_chain"], "203650": ["dream"], "042510": ["raon"],
    "158430": ["aton"], "263860": ["genians"], "053300": ["kica"],
    "041460": ["crosscert"], "192250": ["ksign"], "317120": ["ranix"],
    "402030": ["konan"], "041020": ["polaris"], "108860": ["ai_applications"],
    "377480": ["ai_applications"], "301300": ["ai_applications"], "300080": ["ai_applications"],
}
NOTES = {
    "073490": "이노와이어리스·LIG아큐버는 동일 코드 073490. 별개 종목으로 중복 등록하지 않음.",
    "005930": "통신 사업의 연관 테마이며 삼성전자 전체 매출이 6G 매출임을 의미하지 않음.",
    "017900": "광반도체 사업과 데이터센터 CPO 공급은 별개. 직접 광통신/CPO 공급 근거 확인 전 추가 편입 보류.",
    "368770": "광섬유 센서·광계측 기술을 보유하지만, 이미지도 CPO 직접 연관은 별도 확인 대상으로 명시. 광통신 직접 편입 보류.",
    "007660": "네트워크 장비용 고다층 PCB는 관련 인프라. 광트랜시버·CPO 반도체 업체로 분류하지 않음.",
    "041460": "특허·연구 근거와 상용 공급·매출 발생을 구분.",
    "062970": "QKD 완제품 장비가 아닌 광부품·모듈. 양산 규모 및 실적 기여는 별도 확인.",
    "108860": "음성 AI 응용 분야. 범용 자율 에이전트 플랫폼의 출시·매출을 확정하는 분류가 아님.",
    "301300": "AI 분석 응용 분야를 함께 묶음. 에이전트 전용 매출 비중을 가정하지 않음.",
    "300080": "AI 언어 데이터·번역 응용 분야를 함께 묶음. 에이전트 플랫폼 업체와 구분.",
}
HELD = [
    {"stockName": "다큐브", "stockCode": None, "imageIds": ["image_optical"], "status": "identity_unresolved", "reason": "기존 상장 유니버스에 일치 종목 없음. 검색되는 동명 기업은 비상장 AI 기업으로 광통신 종목과 동일시할 수 없어 보류.", "sourceIds": ["daquv", "daquv_listing"]},
    {"stockName": "파이버프로", "stockCode": "368770", "imageIds": ["image_optical"], "status": "direct_link_unverified", "reason": NOTES["368770"], "sourceIds": ["fiber"]},
    {"stockName": "광전자", "stockCode": "017900", "imageIds": ["image_optical"], "status": "direct_link_unverified", "reason": NOTES["017900"], "sourceIds": []},
    {"stockName": "이수페타시스", "stockCode": "007660", "imageIds": ["image_optical"], "status": "related_infrastructure_only", "reason": NOTES["007660"], "sourceIds": []},
]

IMAGE_CODES = {
    "image_6g": {m[0] for m in GROUPS[0][4]},
    "image_optical": {"072950", "109080", "046970", "368770", "050890", "017900", "217590", "056360", "007660"},
    "image_quantum": {"203650", "042510", "158430", "456010", "115500", "115440", "046970", "056360", "356680", "263860", "054920"},
    "image_quotes": {"053300", "263860", "041460", "158430", "192250", "317120", "456010", "115500", "203650", "115440", "356680", "056360", "062970", "046970"},
    "image_ai": {m[0] for m in GROUPS[-1][4]},
}


def rebuild_categories(data: dict) -> None:
    groups = {(m["majorCategory"], sub["middleCategory"]): [] for m in data["major_categories"] for sub in m["subCategories"]}
    for stock in data["stock_to_sectors"]:
        paths = [(s["majorCategory"], s["middleCategory"]) for s in stock["sectors"]]
        if len(paths) != len(set(paths)):
            raise ValueError(f"Duplicate sector assignments: {stock['stockCode']}")
        for path in paths:
            groups.setdefault(path, []).append(stock)
    majors = []
    for major in dict.fromkeys(p[0] for p in groups):
        subs = []
        for (name, middle), members in groups.items():
            if name != major:
                continue
            members.sort(key=lambda s: (-float(s.get("marketCap") or 0), s["stockName"], s["stockCode"]))
            subs.append({"middleCategory": middle, "count": len(members), "stocks": members})
        majors.append({"majorCategory": major, "count": sum(s["count"] for s in subs), "subCategories": subs})
    stocks = data["stock_to_sectors"]
    data.update(major_categories=majors, extracted_stock_count=sum(len(s["sectors"]) for s in stocks), unique_stock_count=len(stocks), actual_multi_sector_stock_count_in_source=sum(len(s["sectors"]) > 1 for s in stocks), major_category_count=len(majors), middle_category_count=len(groups))


def update(data: dict) -> tuple[dict, dict]:
    result = copy.deepcopy(data)
    stocks = {s["stockCode"]: s for s in result["stock_to_sectors"]}
    if len(stocks) != len(result["stock_to_sectors"]):
        raise ValueError("Duplicate canonical stock codes")
    report = {"reviewId": REVIEW_ID, "reviewedAsOf": AS_OF, "sourceImages": IMAGES, "sources": SOURCES, "policy": ["첨부 자료는 종목·테마 후보의 출처이며 공식 사업·계약 검증과 구분한다.", "6G 편입은 차세대 통신 연관성을 뜻하며 6G 상용화 매출 확정을 뜻하지 않는다.", "PQC·QKD·PUF·네트워크 보안을 세부 태그로 구분하며 양자컴퓨터 제조 테마와 구분한다.", "광통신 편입은 CPO 공급망 확정을 뜻하지 않는다.", "AI 에이전트와 음성·데이터·번역 응용 AI를 세부 태그로 구분한다.", "시세 화면은 종목 식별에만 사용. 날짜 미상 가격·등락률·거래량은 반영하지 않는다.", "현재 검토일은 과거 전략 신호 시점의 테마 공개일이 아님. 과거 백테스트에 소급 확정 테마로 사용하지 않는다."], "groups": [], "heldForReview": copy.deepcopy(HELD)}
    rows_by_code: dict[str, list[dict]] = {}
    for key, major, middle, _image_ids, members in GROUPS:
        report["groups"].append({"themeKey": key, "majorCategory": major, "middleCategory": middle, "count": len(members), "stockCodes": [m[0] for m in members], "members": [{"stockCode": code, "stockName": name, "subTheme": subtheme} for code, name, subtheme in members]})
        for code, name, subtheme in members:
            if code not in stocks or stocks[code]["stockName"] != name:
                raise ValueError(f"Unknown stock or name mismatch: {code} {name}")
            sector = {"majorCategory": major, "middleCategory": middle}
            if sector not in stocks[code]["sectors"]:
                stocks[code]["sectors"].append(sector)
            # Optical components from image 1, and Korean advanced materials from
            # image 4, are deliberately carried across the relevant themes.
            actual_images = [image_id for image_id, codes in IMAGE_CODES.items() if code in codes]
            source_ids = EVIDENCE.get(code, [])
            row = {"themeKey": key, "subTheme": subtheme, "imageIds": actual_images, "membershipBasis": "user_supplied_image", "supplementaryEvidence": "external_source_available" if source_ids else "image_only_not_independently_verified", "sourceIds": source_ids}
            # Keep provenance machine-readable; evidence scopes are in SOURCES.
            row["note"] = NOTES.get(code, "테마 연관성 분류이며 수주·매출 확정을 의미하지 않음.")
            rows_by_code.setdefault(code, []).append(row)
    for held in HELD:
        code = held["stockCode"]
        if code is None:
            continue
        if code not in stocks or stocks[code]["stockName"] != held["stockName"]:
            raise ValueError(f"Unknown held stock: {code}")
        rows_by_code.setdefault(code, []).append({"themeKey": "optical", "subTheme": "관련 기술·인프라 (직접 편입 보류)", "imageIds": held["imageIds"], "membershipBasis": "held_for_review", "sourceIds": held["sourceIds"], "note": held["reason"]})
    for code, rows in rows_by_code.items():
        reviews = [r for r in stocks[code].get("themeReviews", []) if r.get("reviewId") != REVIEW_ID]
        reviews.append({"reviewId": REVIEW_ID, "reviewedAsOf": AS_OF, "memberships": rows})
        stocks[code]["themeReviews"] = reviews
    result["image_theme_review"] = {"reviewId": REVIEW_ID, "reviewedAsOf": AS_OF, "reportPath": REPORT_PATH.relative_to(ROOT).as_posix(), "sourceImages": IMAGES, "sources": SOURCES, "policy": report["policy"], "heldForReview": copy.deepcopy(HELD)}
    note = "2026-12-09 첨부 이미지 5건 기반 6G·광통신·양자보안·정보보안·AI 응용 테마 추가. 이미지 후보와 외부 근거를 구분하고 세부 검토 보류 사유를 themeReviews 및 image_theme_review에 기록. 기존 업종·로봇 검토·수치 스냅샷 유지."
    if note not in result.setdefault("classification_notes", []):
        result["classification_notes"].append(note)
    rebuild_categories(result)
    report["reviewedStockCount"] = len(rows_by_code)
    report["activeStockCount"] = len({m[0] for g in GROUPS for m in g[4]})
    report["membershipCount"] = sum(len(g[4]) for g in GROUPS)
    return result, report


def main() -> None:
    updated, report = update(json.loads(DEFAULT_PATH.read_text(encoding="utf-8")))
    DEFAULT_PATH.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Reviewed {report['reviewedStockCount']} stocks; active {report['activeStockCount']}; memberships {report['membershipCount']}; held {len(HELD)}")


if __name__ == "__main__":
    main()

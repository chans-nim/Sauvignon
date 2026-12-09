import copy
import json

import pytest

from scripts.collect_thema_sector_data import _build_group_blueprints, _validate_classification_data
from scripts.update_image_theme_classification import (
    DEFAULT_PATH, GROUPS, HELD, IMAGE_CODES, REVIEW_ID, SOURCES, update,
)


@pytest.fixture
def baseline():
    data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
    new_paths = {(g[1], g[2]) for g in GROUPS}
    for stock in data["stock_to_sectors"]:
        stock["sectors"] = [s for s in stock["sectors"] if (s["majorCategory"], s["middleCategory"]) not in new_paths]
        stock["themeReviews"] = [r for r in stock.get("themeReviews", []) if r["reviewId"] != REVIEW_ID]
    return data


def test_all_image_codes_accounted_for_and_alias_not_duplicated(baseline):
    result, report = update(baseline)
    reviewed = {s["stockCode"] for s in result["stock_to_sectors"] if any(r["reviewId"] == REVIEW_ID for r in s.get("themeReviews", []))}
    assert reviewed == set.union(*IMAGE_CODES.values())
    assert report["reviewedStockCount"] == 43
    assert report["activeStockCount"] == 40
    assert sum(s["stockCode"] == "073490" for s in result["stock_to_sectors"]) == 1
    assert not any(s["stockName"] == "다큐브" for s in result["stock_to_sectors"])


def test_preserves_financial_fields_robot_reviews_and_existing_sectors(baseline):
    saved = copy.deepcopy(baseline)
    result, _ = update(baseline)
    assert baseline == saved
    for before, after in zip(baseline["stock_to_sectors"], result["stock_to_sectors"]):
        for key, value in before.items():
            if key not in {"sectors", "themeReviews"}:
                assert after[key] == value
        assert all(sector in after["sectors"] for sector in before["sectors"])
        assert all(review in after["themeReviews"] for review in before["themeReviews"])
    assert result["classification_as_of"] == baseline["classification_as_of"]
    assert result["listing_validation"] == baseline["listing_validation"]


def test_new_memberships_reach_scanner_and_all_mirrors_match(baseline):
    result, _ = update(baseline)
    assert _validate_classification_data(result) == []
    _, rows = _build_group_blueprints(result)
    for _, major, middle, _, members in GROUPS:
        row = next(r for r in rows if r["major_category"] == major and r["middle_category"] == middle)
        assert {s["symbol"] for s in row["stocks"]} == {m[0] for m in members}
        assert row["member_count"] == len(members)
    canonical = {s["stockCode"]: s for s in result["stock_to_sectors"]}
    count = 0
    for major in result["major_categories"]:
        for sub in major["subCategories"]:
            for stock in sub["stocks"]:
                assert stock == canonical[stock["stockCode"]]
                count += 1
    assert count == result["extracted_stock_count"]


def test_hold_decisions_do_not_become_direct_optical_memberships(baseline):
    result, report = update(baseline)
    canonical = {s["stockCode"]: s for s in result["stock_to_sectors"]}
    for held in HELD:
        code = held["stockCode"]
        if code:
            assert canonical[code]["sectors"] == next(s["sectors"] for s in baseline["stock_to_sectors"] if s["stockCode"] == code)
    assert len(report["heldForReview"]) == 4


def test_provenance_is_resolvable_and_does_not_treat_images_as_official(baseline):
    result, _ = update(baseline)
    for stock in result["stock_to_sectors"]:
        for review in stock.get("themeReviews", []):
            if review["reviewId"] != REVIEW_ID:
                continue
            for row in review["memberships"]:
                assert all(stock["stockCode"] in IMAGE_CODES[i] for i in row["imageIds"])
                assert set(row["sourceIds"]) <= SOURCES.keys()
                assert row["membershipBasis"] in {"user_supplied_image", "held_for_review"}


def test_reapplication_is_idempotent(baseline):
    result, report = update(baseline)
    repeated, repeated_report = update(result)
    assert repeated == result
    assert repeated_report == report


def test_unknown_stock_fails_without_mutating_input(baseline):
    baseline["stock_to_sectors"] = [s for s in baseline["stock_to_sectors"] if s["stockCode"] != "073490"]
    saved = copy.deepcopy(baseline)
    with pytest.raises(ValueError, match="073490"):
        update(baseline)
    assert baseline == saved

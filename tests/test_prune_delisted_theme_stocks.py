import json
from datetime import date

from scripts.prune_delisted_theme_stocks import confirmed_delisted_codes
from scripts.prune_delisted_theme_stocks import classification_codes, prune_unlisted


def test_confirmed_delisting_closes_stale_master_gap(tmp_path):
    path = tmp_path / "lifecycle.json"
    path.write_text(json.dumps([
        {
            "symbol": "097780",
            "delisting_date": "2026-11-12",
            "source_url": "https://example.test/official-disclosure",
        },
        {
            "symbol": "999999",
            "delisting_date": "2026-11-19",
            "source_url": "https://example.test/future-disclosure",
        },
    ]), encoding="utf-8")

    assert confirmed_delisted_codes(as_of=date(2026, 11, 18), path=path) == {"097780"}


def test_moda_innochips_removed_from_stale_master_on_effective_date():
    import copy
    from scripts.collect_thema_sector_data import _validate_classification_data

    stale_master = {"080420", "033290"}
    def stock(code):
        return {"stockCode": code, "sectors": [{"majorCategory": "A", "middleCategory": "B"}]}
    data = {
        "stock_to_sectors": [stock(code) for code in sorted(stale_master)],
        "major_categories": [{"majorCategory": "A", "subCategories": [{"middleCategory": "B", "stocks": [stock(code) for code in sorted(stale_master)]}]}],
    }
    before = copy.deepcopy(data)
    assert prune_unlisted(before, stale_master - confirmed_delisted_codes(as_of=date(2026, 12, 20)), as_of="2026-12-20") == []
    assert prune_unlisted(data, stale_master - confirmed_delisted_codes(as_of=date(2026, 12, 21)), as_of="2026-12-21") == ["080420"]
    assert classification_codes(data) == {"033290"}
    assert [s["stockCode"] for s in data["stock_to_sectors"]] == ["033290"]
    assert _validate_classification_data(data) == []

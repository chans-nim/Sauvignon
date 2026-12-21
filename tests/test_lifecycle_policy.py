from datetime import date

import duckdb
import pandas as pd

from src.master.lifecycle_policy import apply_lifecycle_overrides
from src.master.universe_policy import collectible_universe_sql


def _universe():
    return pd.DataFrame([
        {"symbol": "084180", "std_code": "KR7084180009", "market": "KOSDAQ", "is_active": True, "is_trading_halt": False},
        {"symbol": "005930", "std_code": "KR7005930003", "market": "KOSPI", "is_active": True, "is_trading_halt": False},
    ])


def test_delisted_listing_excluded_from_shared_collection_and_validation_scope():
    result = apply_lifecycle_overrides(_universe(), as_of=date(2026, 10, 6))
    with duckdb.connect() as con:
        con.register("universe", result)
        assert con.execute(f"SELECT symbol FROM universe WHERE {collectible_universe_sql()}").fetchall() == [("005930",)]
    assert len(result) == 2


def test_delisting_applies_on_effective_date_not_final_trading_date():
    assert apply_lifecycle_overrides(_universe(), as_of=date(2026, 9, 30))["is_active"].all()
    assert not apply_lifecycle_overrides(_universe(), as_of=date(2026, 10, 1)).iloc[0]["is_active"]


def test_short_code_reuse_does_not_exclude_different_listing():
    universe = _universe()
    universe.loc[0, "std_code"] = "KR7084180017"
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 10, 6))["is_active"].all()


def test_da_technology_final_trading_day_and_delisting_date():
    universe = pd.DataFrame([{
        "symbol": "196490", "std_code": "KR7196490007", "market": "KOSDAQ",
        "is_active": True, "is_trading_halt": False,
    }])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 10, 6)).iloc[0]["is_active"]
    assert not apply_lifecycle_overrides(universe, as_of=date(2026, 10, 7)).iloc[0]["is_active"]


def test_busan_cast_iron_excluded_on_delisting_date():
    universe = pd.DataFrame([{
        "symbol": "005030", "std_code": "KR7005030002", "market": "KOSPI",
        "is_active": True, "is_trading_halt": False,
    }])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 10, 8)).iloc[0]["is_active"]
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 10, 11)).iloc[0]["is_active"]
    result = apply_lifecycle_overrides(universe, as_of=date(2026, 10, 12))
    assert not result.iloc[0]["is_active"]
    with duckdb.connect() as con:
        con.register("universe", result)
        assert con.execute(f"SELECT symbol FROM universe WHERE {collectible_universe_sql()}").fetchall() == []


def test_busan_cast_iron_code_reuse_is_not_excluded():
    universe = pd.DataFrame([{
        "symbol": "005030", "std_code": "DIFFERENT_ISIN", "market": "KOSPI",
        "is_active": True, "is_trading_halt": False,
    }])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 10, 12)).iloc[0]["is_active"]


def test_hanchang_excluded_on_delisting_date():
    universe = pd.DataFrame([{
        "symbol": "005110", "std_code": "KR7005110002", "market": "KOSPI",
        "is_active": True, "is_trading_halt": False,
    }])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 10, 14)).iloc[0]["is_active"]
    result = apply_lifecycle_overrides(universe, as_of=date(2026, 10, 15))
    assert not result.iloc[0]["is_active"]
    assert len(result) == 1
    with duckdb.connect() as con:
        con.register("universe", result)
        assert con.execute(f"SELECT symbol FROM universe WHERE {collectible_universe_sql()}").fetchall() == []


def test_hanchang_override_matches_listing_identity():
    universe = pd.DataFrame([
        {"symbol": "005110", "std_code": "DIFFERENT_ISIN", "market": "KOSPI", "is_active": True},
        {"symbol": "005110", "std_code": "KR7005110002", "market": "KOSDAQ", "is_active": True},
    ])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 10, 15))["is_active"].all()


def test_ecovolt_excluded_after_absorption_merger():
    universe = pd.DataFrame([{
        "symbol": "097780", "std_code": "KR7097780001", "market": "KOSDAQ",
        "is_active": True, "is_trading_halt": False,
    }])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 11, 11)).iloc[0]["is_active"]
    assert not apply_lifecycle_overrides(universe, as_of=date(2026, 11, 12)).iloc[0]["is_active"]


def test_koramco_the_one_reit_excluded_on_delisting_date():
    universe = pd.DataFrame([{
        "symbol": "417310", "std_code": "KR7417310000", "market": "KOSPI",
        "is_active": True, "is_trading_halt": True,
    }])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 11, 19)).iloc[0]["is_active"]
    assert not apply_lifecycle_overrides(universe, as_of=date(2026, 11, 20)).iloc[0]["is_active"]


def test_moda_innochips_merger_exclusion_is_dated_and_identity_checked():
    universe = pd.DataFrame([
        {"symbol": "080420", "std_code": "KR7080420003", "market": "KOSDAQ", "is_active": True},
        {"symbol": "080420", "std_code": "DIFFERENT_ISIN", "market": "KOSDAQ", "is_active": True},
        {"symbol": "080420", "std_code": "KR7080420003", "market": "KOSPI", "is_active": True},
    ])
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 12, 20))["is_active"].all()
    assert apply_lifecycle_overrides(universe, as_of=date(2026, 12, 21))["is_active"].tolist() == [False, True, True]

# backend/test_free_llm.py
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dataset_catalog import match_curated_dataset, search_world_data, ALL_COUNTRIES
from main import app, COUNTRY_CODES_SET


def test_curated_matching_precision():
    # "gdp per capita" must match GDP Per Capita, NOT Nominal GDP
    gdppc = match_curated_dataset("gdp per capita")
    assert gdppc is not None and "Per Capita" in gdppc[0]["label"]

    # Word boundary: "education" must NOT match "cat"
    assert match_curated_dataset("education") is None
    assert match_curated_dataset("poverty") is None

    # Olympics uses ISO-3 codes (DNK, GRC, ZAF)
    olympics = match_curated_dataset("summer olympics")
    assert olympics is not None
    codes = {item["country_code"] for item in olympics}
    assert {"DNK", "GRC", "ZAF"}.issubset(codes)
    print("[PASS] Curated dataset precision tests passed.")


def test_fallback_engine():
    queries = [
        "GDP per capita in Europe",
        "Population density",
        "Renewable energy share",
        "Coffee consumption",
    ]
    for q in queries:
        result = search_world_data(q)
        assert isinstance(result, list) and len(result) >= 20
        for item in result:
            assert item["country_code"] in ALL_COUNTRIES
            assert isinstance(item["value"], (int, float))
            assert item["label"]
    print(f"[PASS] Fallback engine passed across {len(queries)} query topics.")


def test_root_and_query_endpoints():
    from fastapi.testclient import TestClient

    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "llm_providers" in data

    resp = client.post("/api/query/", json={"query": "coffee consumption"})
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list) and len(items) > 20
    assert items[0]["country_code"] in COUNTRY_CODES_SET
    print(f"[PASS] API endpoints passed (returned {len(items)} countries).")


if __name__ == "__main__":
    print("Running DataMap backend tests...")
    test_curated_matching_precision()
    test_fallback_engine()
    test_root_and_query_endpoints()
    print("\nALL BACKEND TESTS PASSED SUCCESSFULLY!")

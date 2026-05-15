"""Tests for the RAG retrieval pipeline."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def products():
    path = Path(__file__).parent.parent / "data" / "products.json"
    if not path.exists():
        pytest.skip("products.json not found")
    with open(path) as f:
        return json.load(f)


def test_products_loaded(products):
    assert len(products) >= 100
    assert all("sku" in p for p in products)
    assert all("name" in p for p in products)
    assert all("description" in p for p in products)


def test_products_have_categories(products):
    categories = {p["category"] for p in products}
    expected = {"Safety & PPE", "Power Tools", "HVAC", "Plumbing", "Electrical", "Fasteners & Hardware"}
    assert categories == expected


def test_products_have_valid_prices(products):
    for p in products:
        assert isinstance(p["price"], (int, float))
        assert p["price"] > 0


def test_product_skus_unique(products):
    skus = [p["sku"] for p in products]
    assert len(skus) == len(set(skus))


def test_safety_sheets_exist(products):
    products_with_sds = [p for p in products if p.get("safety_sheet_id")]
    assert len(products_with_sds) >= 10

    sds_dir = Path(__file__).parent.parent / "data" / "safety_sheets"
    if sds_dir.exists():
        sds_files = list(sds_dir.glob("SDS-*.md"))
        assert len(sds_files) >= 5

"""Tests for the restocking recommendations endpoint and POST /api/orders."""
from datetime import date, timedelta


class TestRestockingRecommendations:
    def test_within_budget_returns_subset(self, client):
        response = client.get("/api/restocking/recommendations?budget=5000")
        assert response.status_code == 200
        data = response.json()
        assert data["budget"] == 5000
        assert data["total_cost"] <= 5000
        assert data["remaining_budget"] == data["budget"] - data["total_cost"]
        assert isinstance(data["recommendations"], list)
        # Each line_total matches qty * unit_cost (rounded to 2dp like the endpoint).
        for r in data["recommendations"]:
            assert round(r["recommended_quantity"] * r["unit_cost"], 2) == r["line_total"]

    def test_trend_priority_increasing_first(self, client):
        # With $20K, multiple increasing items should fit; they must come first.
        response = client.get("/api/restocking/recommendations?budget=20000")
        data = response.json()
        recs = data["recommendations"]
        assert len(recs) > 0
        # All "increasing" items in the response should appear before any "stable"
        # or "decreasing" — that is the contract of the trend-priority greedy.
        order_seen = ["increasing", "stable", "decreasing"]
        last_rank = -1
        for r in recs:
            rank = order_seen.index(r["trend"])
            assert rank >= last_rank, f"Trend order violated by {r['sku']} ({r['trend']})"
            last_rank = rank

    def test_zero_budget_returns_empty(self, client):
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200
        data = response.json()
        assert data["recommendations"] == []
        assert data["total_cost"] == 0
        assert data["remaining_budget"] == 0

    def test_negative_budget_returns_empty(self, client):
        response = client.get("/api/restocking/recommendations?budget=-100")
        assert response.status_code == 200
        data = response.json()
        assert data["recommendations"] == []
        assert data["total_cost"] == 0

    def test_huge_budget_includes_all_items(self, client):
        # Total cost of every forecast item is well under $1M.
        response = client.get("/api/restocking/recommendations?budget=1000000")
        data = response.json()
        # 9 demand forecast items in the fixture.
        assert len(data["recommendations"]) == 9
        assert data["total_cost"] > 0
        assert data["remaining_budget"] == round(1000000 - data["total_cost"], 2)


class TestCreateOrder:
    def test_creates_submitted_order_with_lead_time(self, client):
        payload = {
            "items": [
                {"sku": "WDG-001", "name": "Industrial Widget", "quantity": 100, "unit_cost": 3.50},
                {"sku": "GSK-203", "name": "Gasket", "quantity": 50, "unit_cost": 2.50},
            ]
        }
        response = client.post("/api/orders", json=payload)
        assert response.status_code == 200
        order = response.json()
        assert order["status"] == "Submitted"
        assert order["customer"] == "Internal Restock"
        assert order["lead_time_days"] == 7
        assert order["id"].startswith("ord-")
        # expected_delivery is order_date + 7 days.
        expected = (date.fromisoformat(order["order_date"]) + timedelta(days=7)).isoformat()
        assert order["expected_delivery"] == expected

    def test_total_value_matches_line_sum(self, client):
        payload = {
            "items": [
                {"sku": "A", "name": "A", "quantity": 10, "unit_cost": 1.25},
                {"sku": "B", "name": "B", "quantity": 4, "unit_cost": 8.00},
            ]
        }
        response = client.post("/api/orders", json=payload)
        assert response.status_code == 200
        # 10 * 1.25 + 4 * 8.00 = 44.50
        assert response.json()["total_value"] == 44.50

    def test_custom_customer_and_warehouse(self, client):
        payload = {
            "items": [{"sku": "X", "name": "X", "quantity": 1, "unit_cost": 9.99}],
            "customer": "Acme Corp",
            "warehouse": "Chicago",
        }
        response = client.post("/api/orders", json=payload)
        order = response.json()
        assert order["customer"] == "Acme Corp"
        assert order["warehouse"] == "Chicago"

    def test_empty_items_rejected(self, client):
        response = client.post("/api/orders", json={"items": []})
        assert response.status_code == 400

    def test_submitted_order_appears_in_get_orders(self, client):
        payload = {"items": [{"sku": "Z", "name": "Z", "quantity": 1, "unit_cost": 1.00}]}
        created = client.post("/api/orders", json=payload).json()
        # GET /api/orders is unfiltered → should contain the new id.
        all_orders = client.get("/api/orders").json()
        assert any(o["id"] == created["id"] for o in all_orders)
        # And status filter for Submitted finds it.
        submitted = client.get("/api/orders?status=Submitted").json()
        assert any(o["id"] == created["id"] for o in submitted)

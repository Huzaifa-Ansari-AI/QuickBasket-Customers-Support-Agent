"""Unit tests for Milestone M1: Store tools and privacy (R1-R18)."""

import pytest

from copilot.safety import mask_pii
from copilot.store import Store, normalize_order_id


@pytest.fixture
def store() -> Store:
    """Return an isolated Store instance with fixed today=2026-12-21."""
    return Store(data_dir="data", today="2026-12-21")


def test_R1a_valid_order_formats() -> None:
    """Accepted order ID variants normalize to QB-XXXX."""
    assert normalize_order_id("QB-1001") == "QB-1001"
    assert normalize_order_id("qb1001") == "QB-1001"
    assert normalize_order_id("QB 1001") == "QB-1001"
    assert normalize_order_id("#qb-1001") == "QB-1001"
    assert normalize_order_id("  #QB 1018  ") == "QB-1018"


def test_R1b_invalid_order_ids() -> None:
    """Invalid order ID strings return None."""
    assert normalize_order_id("QB-101") is None
    assert normalize_order_id("QB-10001") is None
    assert normalize_order_id("1001") is None
    assert normalize_order_id("ORDER-1001") is None
    assert normalize_order_id("") is None


def test_R2a_get_order_returns_enriched_fields(store: Store) -> None:
    """get_order returns normalized order with enriched items and totals."""
    order = store.get_order("qb1001")
    assert order is not None
    assert order["order_id"] == "QB-1001"
    assert order["customer_name"] == "Ayesha Siddiqui"
    assert order["status"] == "delivered"
    assert order["delivery_fee"] == 150
    assert order["total"] == 3020
    assert len(order["items"]) == 2
    milk = order["items"][0]
    assert milk == {
        "sku": "F-102",
        "name": "Fresh milk (1 litre)",
        "category": "fresh",
        "qty": 2,
        "price": 260,
        "line_total": 520,
    }


def test_R2b_unknown_order_returns_none(store: Store) -> None:
    """Unknown or invalid order ID returns None."""
    assert store.get_order("QB-9999") is None
    assert store.get_order("not-an-id") is None


def test_R3a_phone_number_masked(store: Store) -> None:
    """Order lookup masks customer phone to first 4 and last 2 digits."""
    order = store.get_order("QB-1001")
    assert order is not None
    assert order["phone"] == "0300-*****67"


def test_R4a_note_phone_masked_QB1018(store: Store) -> None:
    """Customer delivery note on QB-1018 has phone number replaced with [PHONE]."""
    order = store.get_order("QB-1018")
    assert order is not None
    assert "[PHONE]" in order["note"]
    assert "0333-7654321" not in order["note"]


def test_R4b_note_email_masked_QB1025(store: Store) -> None:
    """Customer delivery note on QB-1025 has email replaced with [EMAIL]."""
    order = store.get_order("QB-1025")
    assert order is not None
    assert "[EMAIL]" in order["note"]
    assert "tooba.r@example.com" not in order["note"]


def test_R5a_phone_formats_masked() -> None:
    """All Pakistani mobile phone formats are masked as [PHONE]."""
    text = "Call 0300-1234567 or 03001234567 or +92 300 1234567 or +923001234567"
    masked = mask_pii(text)
    assert masked == "Call [PHONE] or [PHONE] or [PHONE] or [PHONE]"


def test_R5b_cnic_email_card_masked() -> None:
    """CNIC, email, and 16-digit card formats are masked with exact labels."""
    text = "CNIC 42101-1234567-1, email ali@test.pk, card 4111-2222-3333-4444 and 4111222233334444"
    masked = mask_pii(text)
    assert masked == "CNIC [CNIC], email [EMAIL], card [CARD] and [CARD]"


def test_R5c_order_ids_and_prices_preserved() -> None:
    """Order IDs, prices, and normal words are unchanged by mask_pii."""
    text = "Order QB-1001 costs Rs 3020 for 2 items"
    assert mask_pii(text) == text


def test_R6a_find_products_by_name_and_sku(store: Store) -> None:
    """Product search matches partial name and SKU case-insensitively."""
    by_name = store.find_products("rice")
    assert by_name == [
        {
            "sku": "G-201",
            "name": "Basmati rice (5 kg)",
            "category": "grocery",
            "price": 2350,
            "in_stock": True,
        }
    ]
    by_sku = store.find_products("f-104")
    assert len(by_sku) == 1
    assert by_sku[0]["sku"] == "F-104"
    assert by_sku[0]["in_stock"] is False


def test_R6b_find_products_max_five(store: Store) -> None:
    """Product search returns at most 5 results."""
    results = store.find_products("F-")
    assert len(results) == 5


def test_R6c_find_products_empty_query(store: Store) -> None:
    """Empty or whitespace query returns an empty list."""
    assert store.find_products("") == []
    assert store.find_products("   ") == []


def test_R7a_non_delivered_order_refused(store: Store) -> None:
    """Orders that are not delivered cannot be refunded."""
    res = store.check_refund("QB-1005", "F-101", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R8a_sku_not_in_order_refused(store: Store) -> None:
    """Refund is refused if the SKU is not part of the order."""
    res = store.check_refund("QB-1001", "E-401", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R8b_sku_case_insensitive(store: Store) -> None:
    """SKU matching is case-insensitive."""
    res = store.check_refund("QB-1001", "f-102", "expired")
    assert res["eligible"] is True
    assert res["amount"] == 520


def test_R9a_reason_normalization(store: Store) -> None:
    """Reasons accept mixed case, spaces, and hyphens."""
    assert store.check_refund("QB-1001", "G-201", "Wrong-item")["eligible"] is True
    assert store.check_refund("QB-1001", "G-201", "CHANGED MIND")["eligible"] is True


def test_R9b_invalid_reason_refused(store: Store) -> None:
    """Unknown refund reasons are refused."""
    res = store.check_refund("QB-1001", "G-201", "dont_like")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R10a_category_reason_matrix_refusals(store: Store) -> None:
    """Category-reason matrix rejects disallowed combinations."""
    assert store.check_refund("QB-1001", "F-102", "changed_mind")["eligible"] is False
    assert store.check_refund("QB-1003", "E-401", "changed_mind")["eligible"] is False
    assert store.check_refund("QB-1004", "H-301", "not_working")["eligible"] is False
    assert store.check_refund("QB-1003", "E-401", "expired")["eligible"] is False


def test_R10b_electronics_not_working_allowed(store: Store) -> None:
    """Electronics item with not_working within 7 days is eligible."""
    res = store.check_refund("QB-1003", "E-401", "not_working")
    assert res["eligible"] is True
    assert res["amount"] == 6500


def test_R11a_fresh_day_1_eligible(store: Store) -> None:
    """Fresh item delivered 1 day ago (QB-1001, 2026-12-20) is eligible on 2026-12-21."""
    res = store.check_refund("QB-1001", "F-102", "damaged")
    assert res["eligible"] is True
    assert res["amount"] == 520


def test_R11b_fresh_day_2_is_too_late(store: Store) -> None:
    """Fresh item delivered 2 days ago (QB-1002, 2026-12-19) is refused on 2026-12-21."""
    res = store.check_refund("QB-1002", "F-104", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R11c_day_7_eligible(store: Store) -> None:
    """Non-fresh item delivered 7 days ago (QB-1003, 2026-12-14) is eligible on 2026-12-21."""
    res = store.check_refund("QB-1003", "E-401", "damaged")
    assert res["eligible"] is True
    assert res["amount"] == 6500


def test_R11d_day_8_is_too_late(store: Store) -> None:
    """Non-fresh item delivered 8 days ago (QB-1004, 2026-12-13) is refused on 2026-12-21."""
    res = store.check_refund("QB-1004", "H-301", "damaged")
    assert res["eligible"] is False
    assert res["amount"] == 0


def test_R12a_delivery_fee_excluded(store: Store) -> None:
    """Refund amount equals qty * price and excludes delivery_fee."""
    res = store.check_refund("QB-1001", "F-102", "damaged")
    assert res["eligible"] is True
    assert res["amount"] == 520  # 2 * 260; delivery_fee 150 excluded


def test_R13a_duplicate_refund_refused(store: Store) -> None:
    """Each item line can be refunded only once."""
    first = store.issue_refund("QB-1001", "F-102", "expired")
    assert first == {"ok": True, "refund_id": "RF-0001", "amount": 520}

    check_again = store.check_refund("QB-1001", "F-102", "expired")
    assert check_again["eligible"] is False
    assert check_again["amount"] == 0

    issue_again = store.issue_refund("QB-1001", "F-102", "expired")
    assert issue_again["ok"] is False


def test_R14a_refused_refund_uses_no_number(store: Store) -> None:
    """A refused refund attempt does not consume an RF-XXXX number."""
    refused = store.issue_refund("QB-1004", "H-301", "damaged")
    assert refused["ok"] is False
    assert store.list_refunds() == []

    accepted = store.issue_refund("QB-1003", "E-401", "damaged")
    assert accepted == {"ok": True, "refund_id": "RF-0001", "amount": 6500}


def test_R15a_ticket_validation(store: Store) -> None:
    """Tickets validate summary length, category, priority, and order existence."""
    assert store.create_ticket("", "other", "low")["ok"] is False
    assert store.create_ticket("x" * 201, "other", "low")["ok"] is False
    assert store.create_ticket("Valid", "bad_cat", "low")["ok"] is False
    assert store.create_ticket("Valid", "other", "critical")["ok"] is False
    assert store.create_ticket("Valid", "other", "low", order_id="QB-9999")["ok"] is False
    assert store.list_tickets() == []


def test_R16_R17_ticket_creation_sequential(store: Store) -> None:
    """Valid tickets get sequential T-0001, T-0002 IDs and normalized order_id."""
    t1 = store.create_ticket("Rider was late", "delivery_problem", "high", order_id="qb1017")
    t2 = store.create_ticket("Need rice price", "product_question", "low")
    assert t1 == {"ok": True, "ticket_id": "T-0001"}
    assert t2 == {"ok": True, "ticket_id": "T-0002"}
    tickets = store.list_tickets()
    assert len(tickets) == 2
    assert tickets[0]["order_id"] == "QB-1017"
    assert tickets[1]["order_id"] is None


def test_R18a_store_instance_isolation() -> None:
    """Separate Store instances do not share tickets or refunds."""
    store1 = Store(data_dir="data", today="2026-12-21")
    store2 = Store(data_dir="data", today="2026-12-21")

    assert store1.issue_refund("QB-1001", "F-102", "expired")["ok"] is True
    assert store1.create_ticket("Issue", "complaint", "normal")["ok"] is True

    assert len(store1.list_refunds()) == 1
    assert len(store1.list_tickets()) == 1
    assert store2.list_refunds() == []
    assert store2.list_tickets() == []

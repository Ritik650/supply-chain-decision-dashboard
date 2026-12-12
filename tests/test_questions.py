"""Each file in sql/questions/ answers one business question. Its numbers must equal the ones the notebooks
wrote to outputs/findings/, which the README, the memo and the dashboard cite."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scdd.db import DB_PATH, connect  # noqa: E402

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="warehouse not built")
QUESTIONS = ROOT / "sql" / "questions"
FINDINGS = ROOT / "outputs" / "findings"


def answer(name: str) -> list[dict]:
    con = connect()
    try:
        cur = con.execute((QUESTIONS / f"{name}.sql").read_text(encoding="utf-8"))
        columns = [d[0] for d in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]
    finally:
        con.close()


def findings(q: int) -> dict:
    return json.loads((FINDINGS / f"q{q}.json").read_text(encoding="utf-8"))


def by(rows: list[dict], key: str) -> dict[str, dict]:
    return {row[key]: row for row in rows}


def test_every_question_file_has_a_header_and_is_tested():
    tested = {name for name in globals() if name.startswith("test_q")}
    for path in sorted(QUESTIONS.glob("*.sql")):
        text = path.read_text(encoding="utf-8")
        for field in ("-- Question:", "-- Answer:", "-- Grain:", "-- Scope:"):
            assert field in text, f"{path.name} has no {field} line"
        assert any(name.startswith(f"test_{path.stem[:4]}_") for name in tested), f"{path.name} has no test"


def test_q1_1_late_rate_by_mode():
    f, rows = findings(1), by(answer("q1_1_which_shipping_modes_miss_their_promise"), "shipping_mode")
    for mode, rate in f["late_rate_by_mode"].items():
        assert rows[mode]["late_rate"] == pytest.approx(rate)
        assert rows[mode]["order_items"] == f["items_by_mode"][mode]
        assert rows[mode]["promised_days"] == f["promised_days_by_mode"][mode]
        assert rows[mode]["avg_actual_days"] == pytest.approx(f["avg_actual_days_by_mode"][mode])
    assert rows["All modes"]["late_rate"] == pytest.approx(f["overall_late_rate"])
    assert rows["All modes"]["order_items"] == f["valid_items"]


def test_q1_2_repromise_scenarios():
    f, rates = findings(1), [r["late_rate"] for r in answer("q1_2_what_if_each_mode_promised_what_it_delivers")]
    assert rates == pytest.approx([f["late_rate_current"], f["late_rate_first_class_2d"], f["late_rate_first2_second4"]])


def test_q2_1_volume_and_margin_either_side_of_10pct():
    f, rows = findings(2), by(answer("q2_1_do_deeper_discounts_buy_more_volume"), "discount_side")
    assert rows["At or below 10%"]["units_per_line"] == pytest.approx(f["qty_at_or_below_10"])
    assert rows["Above 10%"]["units_per_line"] == pytest.approx(f["qty_above_10"])
    assert rows["At or below 10%"]["profit_margin"] == pytest.approx(f["margin_at_or_below_10"])
    assert rows["Above 10%"]["profit_margin"] == pytest.approx(f["margin_above_10"])


def test_q2_2_discount_cap():
    f, (row,) = findings(2), answer("q2_2_what_would_a_10pct_discount_cap_recover")
    assert row["items_above_cap"] == f["cap10_items_above"]
    assert row["share_of_items"] == pytest.approx(f["cap10_share_items"])
    assert row["discount_above_cap_window"] == pytest.approx(f["cap10_discount_above_cap_window"])
    assert row["profit_recovered_per_year"] == pytest.approx(f["cap10_high_per_year"])
    assert row["breakeven_volume_loss"] == pytest.approx(f["cap10_breakeven_volume_loss"])


def test_q3_1_segments():
    f, rows = findings(3), by(answer("q3_1_who_are_the_valuable_customers"), "rfm_segment")
    assert sum(r["customers"] for r in rows.values()) == f["customers"]
    for seg in f["segments"]:
        row = rows[seg["rfm_segment"]]
        assert row["customers"] == seg["customers"]
        assert row["revenue_share"] == pytest.approx(seg["revenue_share"])
        assert row["median_recency_days"] == pytest.approx(seg["median_recency_days"])


def test_q3_2_rfm_does_not_predict_reorders():
    f, rows = findings(3), by(answer("q3_2_does_rfm_predict_who_orders_again"), "rfm_segment")
    for segment, share in f["next6m_share_by_segment"].items():
        assert rows[segment]["share_ordering_next_6m"] == pytest.approx(share)


def test_q3_3_month3_retention():
    f, (row,) = findings(3), answer("q3_3_do_new_customers_come_back_in_month_3")
    assert row["cohort_customers"] == f["month3_customers"]
    assert row["month3_retention"] == pytest.approx(f["month3_retention"])


def test_q4_1_profit_concentration():
    f, (row,) = findings(4), answer("q4_1_how_concentrated_is_profit")
    assert row["products"] == f["products"]
    assert row["top_20pct_profit_share"] == pytest.approx(f["top20_profit_share"])
    assert row["top_20pct_revenue_share"] == pytest.approx(f["top20_revenue_share"])
    assert row["a_class_products"] == f["a_class_products"]
    assert row["a_class_profit_share"] == pytest.approx(f["a_class_profit_share"])
    assert row["loss_making_products"] == f["loss_making_products"]


def test_q4_2_loss_making_products():
    f, rows = findings(4), by(answer("q4_2_which_products_lose_money"), "product_name")
    expected = {p["product_name"]: p for p in f["loss_making_products_detail"]}
    assert rows.keys() == expected.keys()
    for name, product in expected.items():
        assert rows[name]["profit"] == pytest.approx(product["profit"])
        assert rows[name]["order_items"] == product["order_items"]

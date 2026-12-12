"""Draw the star schema as an SVG from the built warehouse, so the diagram always shows the real tables.

    python scripts/draw_schema.py          writes docs/star_schema.svg

Tables, columns, types and row counts come from DuckDB's catalog. The joins are listed here, because the warehouse
declares no foreign keys; rule T02 (sql/tests/t02_referential_integrity.sql) checks every one of them on each build.
tests/test_schema_diagram.py fails if the committed SVG no longer matches the warehouse.
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scdd.db import connect  # noqa: E402

OUT = ROOT / "docs" / "star_schema.svg"
FACT = "fact_order_items"
# fact column -> (dimension, key column, label on the line)
JOINS = {
    "order_date_key": ("dim_date", "date_key", "order date"),
    "ship_date_key": ("dim_date", "date_key", "ship date"),
    "customer_key": ("dim_customer", "customer_key", ""),
    "product_key": ("dim_product", "product_key", ""),
    "geo_key": ("dim_geography", "geo_key", ""),
    "shipping_key": ("dim_shipping", "shipping_key", ""),
}
DIM_KEYS = {dim: key for dim, key, _ in JOINS.values()}
LEFT = ["dim_date", "dim_customer"]
RIGHT = ["dim_product", "dim_geography", "dim_shipping"]
GRAIN = {
    FACT: "one row per order item",
    "dim_date": "one row per calendar day",
    "dim_customer": "one row per customer",
    "dim_product": "one row per product",
    "dim_geography": "one row per destination",
    "dim_shipping": "one row per shipping mode and payment type",
}
NUMERIC = {"DOUBLE", "SMALLINT", "INTEGER", "BIGINT", "DECIMAL"}
NOT_MEASURES = {"order_id", "late_delivery_risk_src"}  # an identifier, and the source's own late flag

WIDTH, TOP, ROW, HEAD, GAP = 1200, 96, 17, 46, 28
FACT_X, FACT_W, LEFT_X, RIGHT_X, DIM_W = 445, 310, 30, 870, 300
INK, MUTED, LINE, FACT_HEAD, DIM_HEAD = "#1f2933", "#52606d", "#9aa5b1", "#0b6e4f", "#334e68"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS = "system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif"


def catalog() -> dict[str, dict]:
    con = connect()
    try:
        tables = {}
        for name in [FACT, *LEFT, *RIGHT]:
            columns = con.execute(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = 'main' AND table_name = ? ORDER BY ordinal_position", [name]).fetchall()
            if not columns:
                raise SystemExit(f"{name} is not in the warehouse. Run `python scripts/build.py` first.")
            rows = con.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
            tables[name] = {"columns": columns, "rows": rows}
    finally:
        con.close()
    for fact_column, (dim, key, _) in JOINS.items():
        if fact_column not in dict(tables[FACT]["columns"]) or key not in dict(tables[dim]["columns"]):
            raise SystemExit(f"join {FACT}.{fact_column} -> {dim}.{key} names a column that does not exist")
    return tables


def role(table: str, column: str, data_type: str) -> str:
    if table == FACT:
        if column == "order_item_id":
            return "PK"
        if column in JOINS:
            return "FK"
        if data_type in NUMERIC and column not in NOT_MEASURES:
            return "measure"
        return ""
    return "PK" if column == DIM_KEYS[table] else ""


def box(table: str, info: dict, x: int, y: int, width: int) -> tuple[list[str], dict[str, int]]:
    """One table: a header with name, grain and row count, then a row per column. Returns SVG and each row's y."""
    fact = table == FACT
    height = HEAD + ROW * len(info["columns"]) + 8
    out = [
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="6" fill="#ffffff" '
        f'stroke="{FACT_HEAD if fact else DIM_HEAD}" stroke-width="{2 if fact else 1.2}"/>',
        f'<path d="M{x},{y + 6} a6,6 0 0 1 6,-6 h{width - 12} a6,6 0 0 1 6,6 v{HEAD - 8} h-{width} z" '
        f'fill="{FACT_HEAD if fact else DIM_HEAD}"/>',
        f'<text x="{x + 12}" y="{y + 20}" font-family="{MONO}" font-size="14" font-weight="700" fill="#ffffff">'
        f'{escape(table)}</text>',
        f'<text x="{x + width - 12}" y="{y + 20}" font-family="{SANS}" font-size="11" fill="#ffffff" '
        f'text-anchor="end">{info["rows"]:,} rows</text>',
        f'<text x="{x + 12}" y="{y + 36}" font-family="{SANS}" font-size="11" fill="#d9e2ec">'
        f'grain: {escape(GRAIN[table])}</text>',
    ]
    rows = {}
    for i, (column, data_type) in enumerate(info["columns"]):
        cy = y + HEAD + 4 + ROW * i
        rows[column] = cy + ROW // 2
        tag = role(table, column, data_type)
        if i % 2:
            out.append(f'<rect x="{x + 1}" y="{cy}" width="{width - 2}" height="{ROW}" fill="#f5f7fa"/>')
        colour = {"PK": "#b44d12", "FK": "#2680c2", "measure": FACT_HEAD}.get(tag, INK)
        weight = "700" if tag in ("PK", "FK") else "400"
        out.append(f'<text x="{x + 12}" y="{cy + 12.5}" font-family="{MONO}" font-size="11.5" font-weight="{weight}" '
                   f'fill="{colour}">{escape(column)}</text>')
        out.append(f'<text x="{x + width - 12}" y="{cy + 12.5}" font-family="{MONO}" font-size="10.5" fill="{MUTED}" '
                   f'text-anchor="end">{escape(data_type.lower())}{"  " + tag if tag else ""}</text>')
    return out, rows | {"_height": height}


def join_line(x1: int, y1: int, x2: int, y2: int, label: str, lane: int) -> list[str]:
    """An elbow line from the fact's foreign key (many) to the dimension's key (one). Each line on a side gets its
    own vertical lane, so lines that run past each other stay apart."""
    step = 1 if x2 > x1 else -1
    mid = x1 + step * (34 + 16 * lane)
    out = [f'<path d="M{x1},{y1} H{mid} V{y2} H{x2}" fill="none" stroke="{LINE}" stroke-width="1.4"/>']
    # crow's foot at the fact end, a bar at the dimension end
    for dy in (-5, 0, 5):
        out.append(f'<line x1="{x1 + step * 10}" y1="{y1}" x2="{x1}" y2="{y1 + dy}" stroke="{LINE}" stroke-width="1.4"/>')
    out.append(f'<line x1="{x2 - step * 8}" y1="{y2 - 6}" x2="{x2 - step * 8}" y2="{y2 + 6}" stroke="{LINE}" stroke-width="1.4"/>')
    if label:
        out.append(f'<text x="{x2 - step * 14}" y="{y2 + (-6 if "order" in label else 14)}" font-family="{SANS}" '
                   f'font-size="10.5" fill="{MUTED}" text-anchor="{"end" if step > 0 else "start"}">{escape(label)}</text>')
    return out


def render(tables: dict[str, dict]) -> str:
    body: list[str] = []
    fact_svg, fact_rows = box(FACT, tables[FACT], FACT_X, TOP, FACT_W)
    positions = {}
    for names, x in ((LEFT, LEFT_X), (RIGHT, RIGHT_X)):
        y = TOP
        for name in names:
            svg, rows = box(name, tables[name], x, y, DIM_W)
            positions[name] = (x, rows)
            body += svg
            y += rows["_height"] + GAP
    lines = []
    lanes = {"left": 0, "right": 0}
    for fact_column, (dim, key, label) in JOINS.items():
        x, rows = positions[dim]
        side = "left" if x < FACT_X else "right"
        start, end = (FACT_X, x + DIM_W) if side == "left" else (FACT_X + FACT_W, x)
        lines += join_line(start, fact_rows[fact_column], end, rows[key], label, lanes[side])
        lanes[side] += 1
    bottom = max(TOP + fact_rows["_height"], *(TOP + sum(positions[n][1]["_height"] + GAP for n in group) - GAP
                                               for group in (LEFT, RIGHT)))
    height = bottom + 56
    legend_y = bottom + 34
    legend = [
        f'<text x="{LEFT_X}" y="{legend_y}" font-family="{SANS}" font-size="11.5" fill="{MUTED}">'
        f'<tspan fill="#b44d12" font-weight="700">PK</tspan> key of the table  ·  '
        f'<tspan fill="#2680c2" font-weight="700">FK</tspan> joins to a dimension, many to one  ·  '
        f'<tspan fill="{FACT_HEAD}">measure</tspan> a number the KPIs sum or average  ·  '
        f'dim_date is joined twice, as the order date and the ship date</text>',
    ]
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" '
        f'role="img" aria-labelledby="title">',
        '<title id="title">Star schema of the supply chain warehouse</title>',
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
        f'<text x="{LEFT_X}" y="40" font-family="{SANS}" font-size="20" font-weight="700" fill="{INK}">'
        'Star schema: data/warehouse/supply_chain.duckdb</text>',
        f'<text x="{LEFT_X}" y="64" font-family="{SANS}" font-size="12.5" fill="{MUTED}">One fact table at order-item '
        'grain and five dimensions. Drawn from the built warehouse by scripts/draw_schema.py.</text>',
    ]
    return "\n".join(head + lines + fact_svg + body + legend + ["</svg>"]) + "\n"


def main() -> None:
    OUT.write_text(render(catalog()), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

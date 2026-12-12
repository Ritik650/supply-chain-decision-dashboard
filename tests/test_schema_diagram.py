"""docs/star_schema.svg is drawn from the warehouse. If a table or column changes, redraw it:
python scripts/draw_schema.py"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scdd.db import DB_PATH  # noqa: E402

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="warehouse not built")


def test_committed_diagram_matches_the_warehouse():
    import draw_schema

    assert draw_schema.OUT.read_text(encoding="utf-8") == draw_schema.render(draw_schema.catalog()), (
        "docs/star_schema.svg is out of date: run python scripts/draw_schema.py")

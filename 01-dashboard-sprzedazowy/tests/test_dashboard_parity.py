"""Dashboard liczy KPI w przeglądarce (JS). Ten test uruchamia funkcje slice() i kpis() z dashboard/index.html
w Node.js i porównuje wynik z kpi_block() z src/kpis.py dla ostatniego tygodnia – liczby muszą być identyczne."""
import json
import re
import shutil
import subprocess

import pytest

from config import CHANNEL_ORDER, DASHBOARD_DIR
from kpis import kpi_block, load, weeks_available

NODE = shutil.which("node")


def js_function(src: str, name: str) -> str:
    start = src.index(f"function {name}(")
    depth, i = 0, src.index("{", start)
    while True:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
        if depth == 0:
            return src[start:i]


@pytest.mark.skipif(NODE is None, reason="brak Node.js")
def test_dashboard_kpis_match_python(tmp_path):
    html = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    data = re.search(r"const DATA = (\{.*?\});\n", html, re.S).group(1)
    script = f"""
const DATA = {data};
const R = {{ day: 0, hour: 1, ch: 2, prod: 3, qty: 4, rev: 5, margin: 6, ret: 7, isNew: 8, order: 9, cust: 10, ful: 11 }};
const state = {{ channels: new Set([0, 1, 2]), cat: -1 }};
{js_function(html, "slice")}
{js_function(html, "kpis")}
const last = Math.max(...DATA.rows.map(r => r[0]));
const out = {{ total: kpis(slice(last - 6, last)) }};
for (let c = 0; c < 3; c++) {{ state.channels = new Set([c]); out[c] = kpis(slice(last - 6, last)); }}
console.log(JSON.stringify(out));
"""
    f = tmp_path / "parity.js"
    f.write_text(script, encoding="utf-8")
    js = json.loads(subprocess.run([NODE, str(f)], capture_output=True, text=True, check=True).stdout)

    o, m = load()
    week = weeks_available(o)[-1]
    pairs = [("total", o[o.iso_week == week], m[m.iso_week == week])]
    pairs += [(str(i), o[(o.iso_week == week) & (o.channel == ch)], m[(m.iso_week == week) & (m.channel == ch)])
              for i, ch in enumerate(CHANNEL_ORDER)]
    for key, oo, mm in pairs:
        py, j = kpi_block(oo, mm), js[key]
        for py_k, js_k in [("revenue", "rev"), ("orders", "orders"), ("aov", "aov"), ("gross_margin_pct", "marginPct"),
                           ("logistics", "logistics"), ("ad_spend", "spend"), ("mer", "mer"),
                           ("contribution", "contribution"), ("return_rate_pct", "retPct")]:
            assert py[py_k] == pytest.approx(j[js_k], abs=0.05), f"{key}: {py_k} {py[py_k]} vs JS {j[js_k]}"

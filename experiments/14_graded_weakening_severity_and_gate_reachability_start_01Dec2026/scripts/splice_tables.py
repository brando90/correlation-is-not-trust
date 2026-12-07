#!/usr/bin/env python3
"""Insert results/tables.md (generated) into results.md between TABLES markers (2026-12-01)."""
import re
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
md = (EXP / "results.md").read_text(encoding="utf-8")
tables = (EXP / "results" / "tables.md").read_text(encoding="utf-8").split("\n", 1)[1].strip()
tables = tables.replace("## Table", "### Table").replace("## Verdicts", "### Verdicts (machine summary)")
block = "<!-- TABLES_BEGIN -->\n## Tables (generated from `results/summary.json`; every design configuration listed)\n\n" + tables + "\n<!-- TABLES_END -->"
if "<!-- TABLES -->" in md:
    md = md.replace("<!-- TABLES -->", block)
else:
    md = re.sub(r"<!-- TABLES_BEGIN -->.*?<!-- TABLES_END -->", lambda m: block, md, flags=re.DOTALL)
(EXP / "results.md").write_text(md, encoding="utf-8")
print("spliced", len(tables), "chars")

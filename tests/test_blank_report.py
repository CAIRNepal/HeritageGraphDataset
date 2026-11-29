"""tools/sync/blank_report.py: values left blank because the prose is silent, counted per builder rule."""
import os
import sys

from conftest import MONUMENTS, REPO

sys.path.insert(0, os.path.join(REPO, "tools", "sync"))
import blank_report  # noqa: E402


def test_blank_counts_per_rule(graph):
    rows = {r["value"]: r for r in blank_report.report(graph, MONUMENTS, n=1)}
    assert (rows["crm:P4_has_time-span"]["written"], rows["crm:P4_has_time-span"]["blank"]) == (345, 4753)
    assert rows["crm:P108_has_produced"]["written"] == 281 and rows["crm:P31_has_modified"]["blank"] == 38
    assert rows["hg:existenceStatus"]["written"] == 42
    assert rows["hg:hasArchitecturalStyle"]["blank"] == 203  # temples DANAM gives no Pagoda/Shikhara/Dome style
    assert all(r["candidates"] == r["written"] + r["blank"] for r in rows.values())

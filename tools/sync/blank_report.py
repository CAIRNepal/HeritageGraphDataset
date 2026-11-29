"""Values the 1.1.0 builder leaves blank because the DANAM prose is silent, with counts and samples.

Usage:
  python tools/sync/blank_report.py [--graph build/kg/heritage_graph.nt] [--out docs/migration-1.1.0-blanks] [--samples 3]

Each row is one rule of the builder that writes a value only when the source states it ("blank beats guessed",
AGENTS.md): how many nodes could carry the value, how many got it, how many were left blank, and sample blanks with
the text the rule read. Writes <out>.json and <out>.md when --out is given.
"""
import argparse
import csv
import gzip
import json
import os
import sys

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF, RDFS

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HG = Namespace("https://cair-nepal.org/heritagegraph/")
CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
CRMSCI = Namespace("http://www.cidoc-crm.org/extensions/crmsci/")
csv.field_size_limit(10**9)


def load(path):
    g = Graph()
    g.parse(gzip.open(path), format="nt") if path.endswith(".gz") else g.parse(path)
    return g


def text(g, e):
    return f"{g.value(e, RDFS.label)} | {str(g.value(e, DCTERMS.description) or '')[:160]}"


def row(rule, value, candidates, filled, samples_of, g, n):
    blank = sorted(candidates - filled)
    return {"rule": rule, "value": value, "candidates": len(candidates), "written": len(candidates & filled),
            "blank": len(blank), "samples": [samples_of(g, x) for x in blank[:n]]}


def report(g: Graph, monuments_csv: str, n: int = 3) -> list[dict]:
    typed = lambda c: set(g.subjects(RDF.type, c))
    events = typed(CRM["E5_Event"])
    monuments = typed(HG.ArchitecturalStructure)
    rows = [
        row("event_dates.stated_year: a CE year in a sentence of the event's own action, exactly one", "crm:P4_has_time-span",
            events, set(g.subjects(CRM["P4_has_time-span"], None)), text, g, n),
        row("event_typing.produces_monument: the name says the monument itself was built", "crm:P108_has_produced",
            typed(CRM["E12_Production"]), set(g.subjects(CRM["P108_has_produced"], None)), text, g, n),
        row("event_typing.modifies_structure: not only a movable object named", "crm:P31_has_modified",
            typed(CRM["E11_Modification"]), set(g.subjects(CRM["P31_has_modified"], None)), text, g, n),
        row("event_typing.existence_status: a whole-structure loss with a rebuilding, or 'never rebuilt'",
            "hg:existenceStatus", monuments, set(g.subjects(HG.existenceStatus, None)),
            lambda g_, m: str(g_.value(m, RDFS.label)), g, 0),
        row("religion -> tradition concept (vocab/hgn.ttl); 'Unspecified' and empty give none", "hg:hasReligiousTradition",
            monuments, set(g.subjects(HG.hasReligiousTradition, None)), lambda g_, m: str(g_.value(m, RDFS.label)), g, n),
        row("aat_style -> one ontology style value (Pagoda, Shikhara, Dome)", "hg:hasArchitecturalStyle",
            typed(HG.Temple), set(g.subjects(HG.hasArchitecturalStyle, None)),
            lambda g_, m: str(g_.value(m, RDFS.label)), g, n),
        row("coordinates -> the monument's place with a WKT point", "crm:P168_place_is_defined_by (via crm:P53)",
            monuments, {m for m in monuments if any((p, CRM["P168_place_is_defined_by"], None) in g
                                                    for p in g.objects(m, CRM["P53_has_former_or_current_location"]))},
            lambda g_, m: str(g_.value(m, RDFS.label)), g, n),
    ]
    # damage events: of those the name types as damage, how many stayed destructions (the rest are not destructions)
    damage = typed(CRM["E6_Destruction"]) | typed(CRMSCI.S18_Alteration) | {
        e for e in typed(HG.HistoricalEvent) if any(w in str(g.value(e, RDFS.label)).lower()
                                                    for w in ("destr", "collaps", "damage", "demolish", "fire", "dismantl"))}
    rows.append(row("event_typing.refine_damage: destruction only for a whole structure, not rebuilt",
                    "crm:E6_Destruction + crm:P13_destroyed", damage, typed(CRM["E6_Destruction"]), text, g, n))
    # DANAM religion values with no concept
    unspecified = sum(1 for m in csv.DictReader(open(monuments_csv, encoding="utf-8-sig"))
                      if m.get("religion", "").strip() in ("", "Unspecified"))
    rows[4]["note"] = f"{unspecified} monuments have religion empty or 'Unspecified' in DANAM"
    return rows


def markdown(rows):
    L = ["| value | rule | could carry it | written | left blank | sample blanks |", "|---|---|---:|---:|---:|---|"]
    for r in rows:
        s = "<br>".join(x.replace("|", "/") for x in r["samples"])
        L.append(f"| `{r['value']}` | {r['rule']} | {r['candidates']:,} | {r['written']:,} | {r['blank']:,} | {s} |")
    notes = [f"- `{r['value']}`: {r['note']}" for r in rows if r.get("note")]
    return "\n".join(L + ([""] + notes if notes else [])) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--graph", default=os.path.join(REPO, "build", "kg", "heritage_graph.nt"))
    ap.add_argument("--monuments", default=os.path.join(REPO, "staging", "monuments.csv"))
    ap.add_argument("--out")
    ap.add_argument("--samples", type=int, default=3)
    a = ap.parse_args(argv)
    rows = report(load(a.graph), a.monuments, a.samples)
    md = markdown(rows)
    print(md)
    if a.out:
        json.dump(rows, open(a.out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(a.out + ".md", "w", encoding="utf-8").write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())

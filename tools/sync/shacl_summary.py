"""Group the results of a pySHACL validation report by severity, constraint component and path.

Usage:
  pyshacl -s ontology/HeritageGraph.shacl.ttl -e ontology/HeritageGraph.ttl -i none -f turtle -o report.ttl data.nt
  python tools/sync/shacl_summary.py report.ttl [--json out.json] [--samples 3]

Prints whether the data conforms (with and without warnings allowed), the number of results per severity, and one row
per (severity, constraint component, path) with its count, the shape's message or description and sample focus nodes.
The report must be the RDF (turtle) output of pyshacl (-f turtle), not the human-readable text.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict

from rdflib import Graph, Literal
from rdflib.namespace import RDF, SH

PREFIX = {"https://cair-nepal.org/heritagegraph/": "hg:", "https://w3id.org/heritagegraph-nepal/vocab#": "hgn:",
          "http://www.cidoc-crm.org/cidoc-crm/": "crm:", "http://www.w3.org/ns/prov#": "prov:",
          "http://www.w3.org/2000/01/rdf-schema#": "rdfs:", "http://purl.org/dc/terms/": "dcterms:",
          "http://www.w3.org/ns/shacl#": "sh:", "http://www.w3.org/2004/02/skos/core#": "skos:",
          "https://data.cairnepal.org/heritage/resource/": "res:", "http://www.opengis.net/ont/geosparql#": "geo:"}


def short(term) -> str:
    if term is None:
        return "-"
    s = str(term)
    for ns, p in PREFIX.items():
        if s.startswith(ns):
            return p + s[len(ns):]
    return s if not isinstance(term, Literal) else repr(s)


def summarise(report: Graph, samples: int = 3) -> dict:
    results = list(report.subjects(RDF.type, SH.ValidationResult))
    groups = defaultdict(list)
    for r in results:
        key = (short(report.value(r, SH.resultSeverity)), short(report.value(r, SH.sourceConstraintComponent)),
               short(report.value(r, SH.resultPath)))
        groups[key].append(r)
    rows = []
    for (sev, comp, path), rs in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        msgs = Counter(str(report.value(r, SH.resultMessage)) for r in rs)
        rows.append({"severity": sev, "component": comp, "path": path, "count": len(rs),
                     "message": msgs.most_common(1)[0][0],
                     "focus_samples": sorted({short(report.value(r, SH.focusNode)) for r in rs})[:samples],
                     "value_samples": sorted({short(report.value(r, SH.value)) for r in rs
                                              if report.value(r, SH.value) is not None})[:samples]})
    by_sev = Counter(short(report.value(r, SH.resultSeverity)) for r in results)
    return {"results": len(results), "by_severity": dict(by_sev),
            "conforms": not results,
            "conforms_allowing_warnings": all(s != "sh:Violation" for s in by_sev),
            "groups": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("report", help="pyshacl report in turtle (-f turtle)")
    ap.add_argument("--json", help="also write the summary as JSON here")
    ap.add_argument("--samples", type=int, default=3)
    args = ap.parse_args(argv)
    summary = summarise(Graph().parse(args.report), args.samples)
    print(f"results: {summary['results']}  by severity: {summary['by_severity'] or '{}'}")
    print(f"conforms: {summary['conforms']}  conforms with --allow-warnings: {summary['conforms_allowing_warnings']}")
    print("| severity | constraint component | path | results | message (most frequent) | sample focus nodes |")
    print("|---|---|---|---:|---|---|")
    for g in summary["groups"]:
        print(f"| {g['severity']} | {g['component']} | {g['path']} | {g['count']:,} | {g['message'][:90]} | "
              f"{', '.join(g['focus_samples'])} |")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

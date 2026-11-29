"""Run the HeritageGraph ontology's 32 competency questions over the dataset graph and count the answers.

Usage:
  python tools/sync/run_cqs.py [--graph build/kg/heritage_graph.nt] [--out docs/migration-1.1.0-cq] [--samples 2]

The queries are queries/cq/cq-abox-32.rq, an unchanged copy of examples/queries/cq-abox-32.rq in the ontology repository
(see queries/cq/SOURCE.md). As in the ontology's own runner (evaluation/run_abox_cq32.py), the graph is queried together
with the ontology (ontology/HeritageGraph.ttl) so that the rdfs:subClassOf* paths of CQ5, CQ8 and CQ18 can be followed,
and with the extension vocabulary (vocab/hgn.ttl), whose classes are subclasses of ontology classes. No inference is
run. The ontology's expected answers (evaluation/cq_expected.json) describe its demonstrator, not DANAM, so this script
counts distinct answer rows per question; it does not compare them with an oracle.

Themes are the ontology's four dimensions: CQ1-6 Structural, CQ7-18 Ritual/Festival, CQ19-25 Institutional/Syncretic,
CQ26-32 Living Goddess. Writes <out>.json and <out>.md when --out is given.
"""
import argparse
import gzip
import json
import os
import re
import sys
import time

from rdflib import Graph, URIRef

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QUERIES = os.path.join(REPO, "queries", "cq", "cq-abox-32.rq")
THEMES = [(range(1, 7), "Structural"), (range(7, 19), "Ritual/Festival"), (range(19, 26), "Institutional/Syncretic"),
          (range(26, 33), "Living Goddess")]
PAIRS = {6: ("a", "b"), 22: ("group1", "group2"), 23: ("tradition1", "tradition2")}  # symmetric pairs, as upstream


def theme(cq: int) -> str:
    return next(name for r, name in THEMES if cq in r)


def load_queries(path: str = QUERIES) -> list[tuple[int, str, str]]:
    """(number, question, SPARQL) for each '# CQn: question' block."""
    text = open(path, encoding="utf-8").read()
    return [(int(m.group(1)), m.group(2).strip(), m.group(3).strip())
            for m in re.finditer(r"^# CQ(\d+): (.*?)\n(.*?)(?=^# CQ\d+:|\Z)", text, re.M | re.S)]


def load_graph(path: str, with_ontology: bool = True) -> Graph:
    g = Graph()
    if path.endswith(".gz"):
        g.parse(gzip.open(path), format="nt")
    else:
        g.parse(path)
    if with_ontology:
        g.parse(os.path.join(REPO, "ontology", "HeritageGraph.ttl"))
        g.parse(os.path.join(REPO, "vocab", "hgn.ttl"))
    return g


def answers(g: Graph, cq: int, sparql: str) -> list[tuple]:
    """Distinct answer rows; a symmetric pair counts once and a pair of one resource with itself not at all."""
    res = g.query(sparql)
    names = [str(v) for v in res.vars]
    out = set()
    for row in res:
        vals = [None if row[v] is None else str(row[v]) for v in res.vars]
        if cq in PAIRS:
            i, j = names.index(PAIRS[cq][0]), names.index(PAIRS[cq][1])
            if vals[i] == vals[j]:
                continue
            if (vals[i] or "") > (vals[j] or ""):
                vals[i], vals[j] = vals[j], vals[i]
        out.add(tuple(vals))
    return sorted(out, key=lambda t: [x or "" for x in t])


def run(g: Graph, samples: int = 2) -> dict:
    rows = []
    for cq, question, sparql in load_queries():
        t = time.time()
        found = answers(g, cq, sparql)
        rows.append({"cq": cq, "theme": theme(cq), "question": question, "rows": len(found),
                     "seconds": round(time.time() - t, 1), "samples": [list(r) for r in found[:samples]]})
    per_theme = {}
    for _, name in THEMES:
        mine = [r for r in rows if r["theme"] == name]
        per_theme[name] = {"answered": sum(1 for r in mine if r["rows"]), "of": len(mine)}
    return {"answered": sum(1 for r in rows if r["rows"]), "of": len(rows), "per_theme": per_theme, "cqs": rows}


def markdown(result: dict, graph_path: str) -> str:
    short = lambda s: s.replace("https://data.cairnepal.org/heritage/resource/", "res:").replace(
        "https://cair-nepal.org/heritagegraph/", "hg:")
    lines = [f"Competency questions over `{graph_path}`: **{result['answered']} of {result['of']}** have at least one answer.",
             "", "| theme | answered |", "|---|---:|"]
    lines += [f"| {k} | {v['answered']} of {v['of']} |" for k, v in result["per_theme"].items()]
    lines += ["", "| CQ | theme | rows | question | sample answer |", "|---:|---|---:|---|---|"]
    for r in result["cqs"]:
        sample = "; ".join(short(x or "") for x in r["samples"][0]) if r["samples"] else ""
        lines.append(f"| {r['cq']} | {r['theme']} | {r['rows']:,} | {r['question']} | {sample[:120]} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--graph", default=os.path.join(REPO, "build", "kg", "heritage_graph.nt"))
    ap.add_argument("--out", help="write <out>.json and <out>.md")
    ap.add_argument("--samples", type=int, default=2)
    args = ap.parse_args(argv)
    result = run(load_graph(args.graph), args.samples)
    md = markdown(result, os.path.relpath(args.graph, REPO) if args.graph.startswith(REPO) else args.graph)
    print(md)
    if args.out:
        with open(args.out + ".json", "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        with open(args.out + ".md", "w", encoding="utf-8") as f:
            f.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())

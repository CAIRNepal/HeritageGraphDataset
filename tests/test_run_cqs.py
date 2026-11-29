"""tools/sync/run_cqs.py runs the ontology's 32 competency questions and counts distinct answers."""
import os
import sys

from rdflib import Graph

from conftest import REPO

sys.path.insert(0, os.path.join(REPO, "tools", "sync"))
import run_cqs  # noqa: E402


def test_all_32_queries_are_read_with_their_theme():
    qs = run_cqs.load_queries()
    assert [n for n, _, _ in qs] == list(range(1, 33))
    assert [run_cqs.theme(n) for n in (1, 6, 7, 18, 19, 25, 26, 32)] == [
        "Structural", "Structural", "Ritual/Festival", "Ritual/Festival", "Institutional/Syncretic",
        "Institutional/Syncretic", "Living Goddess", "Living Goddess"]


def test_symmetric_pairs_count_once():
    g = Graph().parse(data="""@prefix hg: <https://cair-nepal.org/heritagegraph/> . @prefix ex: <http://example.org/> .
        ex:a hg:hasArchitecturalStyle ex:s . ex:b hg:hasArchitecturalStyle ex:s . ex:c hg:hasArchitecturalStyle ex:s .""",
                      format="turtle")
    sparql = dict((n, q) for n, _, q in run_cqs.load_queries())[6]
    assert len(run_cqs.answers(g, 6, sparql)) == 3  # ab, ac, bc


def test_dataset_graph_answers(graph):
    g = Graph()
    for t in graph:
        g.add(t)
    g.parse(os.path.join(REPO, "ontology", "HeritageGraph.ttl"))
    g.parse(os.path.join(REPO, "vocab", "hgn.ttl"))
    result = run_cqs.run(g, samples=0)
    answered = {r["cq"] for r in result["cqs"] if r["rows"]}
    assert answered == {1, 2, 4, 5, 6, 23}, answered

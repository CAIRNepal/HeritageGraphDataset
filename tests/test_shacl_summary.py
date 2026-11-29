"""tools/sync/shacl_summary.py groups a pySHACL report by severity, constraint component and path."""
import os
import sys

from pyshacl import validate
from rdflib import Graph

from conftest import REPO

sys.path.insert(0, os.path.join(REPO, "tools", "sync"))
import shacl_summary  # noqa: E402

SHAPES = """
@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix ex: <http://example.org/> .
ex:S a sh:NodeShape ; sh:targetClass ex:C ;
  sh:property [ sh:path ex:p ; sh:minCount 1 ] ;
  sh:property [ sh:path ex:q ; sh:maxCount 1 ; sh:severity sh:Warning ] .
"""
DATA = """
@prefix ex: <http://example.org/> .
ex:a a ex:C .  ex:b a ex:C .  ex:c a ex:C ; ex:p 1 ; ex:q 1, 2 .
"""


def report(data=DATA):
    _, g, _ = validate(Graph().parse(data=data, format="turtle"),
                       shacl_graph=Graph().parse(data=SHAPES, format="turtle"), inference="none")
    return g


def test_groups_by_severity_component_and_path():
    s = shacl_summary.summarise(report())
    assert s["results"] == 3 and s["by_severity"] == {"sh:Violation": 2, "sh:Warning": 1}
    assert not s["conforms"] and not s["conforms_allowing_warnings"]
    top = s["groups"][0]
    assert (top["severity"], top["component"], top["path"], top["count"]) == \
        ("sh:Violation", "sh:MinCountConstraintComponent", "http://example.org/p", 2)
    assert top["focus_samples"] == ["http://example.org/a", "http://example.org/b"]


def test_warnings_alone_conform_when_allowed():
    s = shacl_summary.summarise(report("@prefix ex: <http://example.org/> . ex:c a ex:C ; ex:p 1 ; ex:q 1, 2 ."))
    assert s["by_severity"] == {"sh:Warning": 1}
    assert not s["conforms"] and s["conforms_allowing_warnings"]

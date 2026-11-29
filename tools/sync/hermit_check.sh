#!/usr/bin/env bash
# Logical consistency of the built graph with HermiT, through ROBOT.
#
# Usage:
#   tools/sync/hermit_check.sh <graph.nt> [imports_dir]
#
#   core:      the graph merged with ontology/HeritageGraph.ttl and vocab/hgn.ttl (the check the 1.1.0 migration asks for)
#   extended:  run only when imports_dir is given; adds the CRM-PROV bridge (ontology/HeritageGraph-crm-prov-bridge.ttl)
#              and the reference vocabularies from imports_dir: prov-o.ttl, CIDOC_CRM_v7.1.3.rdf, CRMinf_v1.0.rdf
#              (copies from the ontology repository's ontology/imports/) and crmsci.rdf (CRMsci; the ontology
#              repository's evaluation/results/.vocab_cache copy). CRMinf and CRMsci declare owl:imports of CIDOC-CRM 7.1.2,
#              CRMsci 2.0 and CRMarchaeo 2.0; nothing is downloaded: a ROBOT catalog maps the three IRIs to an empty
#              ontology, CIDOC-CRM and CRMsci being given as inputs (CRM 7.1.3 for 7.1.2) and CRMarchaeo left out.
#
# `robot reason` stops with an error when the merged ontology is inconsistent or has an unsatisfiable class; exit 0
# means HermiT found it consistent. ROBOT is taken from $ROBOT_JAR (default: the ontology repository's
# .tools/robot-1.9.8.jar next to this repository), Java from $JAVA (default: java on PATH).
set -euo pipefail
here="$(cd "$(dirname "$0")/../.." && pwd)"
graph="${1:?usage: hermit_check.sh <graph.nt> [imports_dir]}"
imports="${2:-}"
robot_jar="${ROBOT_JAR:-$here/../heritagegraphontology/.tools/robot-1.9.8.jar}"
java="${JAVA:-java}"
out="$(mktemp -d)"
printf '%s\n' '<?xml version="1.0"?>' '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:owl="http://www.w3.org/2002/07/owl#"><owl:Ontology rdf:about="urn:empty"/></rdf:RDF>' > "$out/empty.owl"
cat > "$out/catalog-v001.xml" <<CAT
<?xml version="1.0" encoding="UTF-8"?>
<catalog xmlns="urn:oasis:names:tc:entity:xmlns:xml:catalog" prefer="public">
  <uri name="http://www.cidoc-crm.org/cidoc-crm/7.1.2/" uri="empty.owl"/>
  <uri name="http://www.cidoc-crm.org/extensions/crmsci/2.0/" uri="empty.owl"/>
  <uri name="http://www.cidoc-crm.org/extensions/crmarchaeo/2.0/" uri="empty.owl"/>
</catalog>
CAT

run() {
  local name="$1"; shift
  local start=$SECONDS
  if "$java" -Xmx12g -jar "$robot_jar" --catalog "$out/catalog-v001.xml" merge "$@" --input "$graph" reason --reasoner hermit \
       --output "$out/$name.owl" > "$out/$name.log" 2>&1; then
    echo "$name: consistent (HermiT, $((SECONDS - start)) s)"
  else
    echo "$name: NOT consistent or failed (HermiT, $((SECONDS - start)) s); ROBOT output:"
    grep -v '^WARNING' "$out/$name.log" | tail -40
    return 1
  fi
}

run core --input "$here/ontology/HeritageGraph.ttl" --input "$here/vocab/hgn.ttl"
if [ -n "$imports" ]; then
  run extended --input "$here/ontology/HeritageGraph.ttl" --input "$here/ontology/HeritageGraph-crm-prov-bridge.ttl" \
    --input "$imports/prov-o.ttl" --input "$imports/CIDOC_CRM_v7.1.3.rdf" --input "$imports/CRMinf_v1.0.rdf" \
    --input "$imports/crmsci.rdf" --input "$here/vocab/hgn.ttl"
fi
rm -rf "$out"

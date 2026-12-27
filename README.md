# HeritageGraph-Nepal

A knowledge graph of 1,652 monuments of Nepal (temples, rest houses, water structures, Buddhist monastic
buildings and others), built from the monument records of the
[Digital Archive of Nepalese Arts and Monuments (DANAM)](https://danam.cats.uni-heidelberg.de), Heidelberg University.
The graph uses the [HeritageGraph ontology](https://github.com/CAIRNepal/heritagegraphontology) (CAIR-Nepal), which is
aligned with CIDOC-CRM and PROV-O, and is validated against the ontology's SHACL shapes. This repository holds the data,
the pipeline that builds it, and the checks that measure its conformance.

> **Status.** The published release is **v1.0.0** (`releases/v1.0.0/`, mirrored in `latest/`), built against ontology
> 1.0.0. The builder in this repository targets **HeritageGraph ontology 1.1.0**; its output is the candidate for the next
> release, which has not been published (see [RELEASES.md](RELEASES.md)). Numbers in this README refer to that build
> unless marked v1.0.0; how each was produced is in [`docs/migration-1.1.0.md`](docs/migration-1.1.0.md).

> **Türkiye.** A second dataset, **HeritageGraph Türkiye v1.0.0** (118,702 records from ten open sources, mapped to
> ontology 2.0.0), is in [`turkey/`](turkey/README.md), with its own releases, licences per graph and provenance
> manifests. Everything else in this README is about the Nepal graph.

> **Nepal, more sources.** Three datasets mapped to ontology 2.0.0 have their own releases in the same layout:
> [`nepal-manuscripts/`](nepal-manuscripts/README.md) (15,832 catalogue entries for manuscripts, University of Hamburg),
> [`nepal-museums/`](nepal-museums/README.md) (843 objects in four museums) and
> [`nepal-heritage/`](nepal-heritage/README.md) (living heritage, places, inscriptions, archives and references, one graph per source). They are not part of the Nepal graph described below.

---

## Contents

1. [What the graph contains](#1-what-the-graph-contains)
2. [Data model](#2-data-model)
3. [Conformance with the ontology](#3-conformance-with-the-ontology)
4. [Files and downloads](#4-files-and-downloads)
5. [Quick start](#5-quick-start)
6. [How the graph is built](#6-how-the-graph-is-built)
7. [Repository layout](#7-repository-layout)
8. [Limitations](#8-limitations)
9. [Licence and source rights](#9-licence-and-source-rights)
10. [Citation](#10-citation)

---

## 1. What the graph contains

| | count | notes |
|---|---|---|
| Triples | 251,319 | `build_kg.py --dir staging`; release v1.0.0 has 221,364 |
| Monuments | 1,652 | 730 temples, 273 patis (rest houses), 215 Buddhist monastic buildings, 132 water structures (dhunge dhara), 101 sattals, 71 chaityas; a monument can have more than one type |
| Events | 5,098 | 1,338 historical events, 981 productions, 1,280 modifications, 750 acquisitions, 245 transfers of custody, 229 alterations (damage survived, natural cause), 7 destructions, 34 guṭhī formations, 276 ritual events (122 consecrations, 74 enshrinements), 16 condition assessments; an event can have two classes. 345 have a time-span (a CE year their own text states) |
| Objects | 7,160 | 3,120 iconographic objects (1,543 murtis, 6 paubhas), 292 architectural elements, 3,748 other human-made objects |
| Condition assessments | 1,577 | one per monument that DANAM assesses |
| Places | 2,800 | 1,174 administrative places (province, district, municipality, tola) and 1,626 monument sites with a point |
| Deities | 355 | main deities named by DANAM |
| Point locations | 1,626 | WGS84 coordinates; a WKT point on the monument's own place (`crm:P168_place_is_defined_by`) |

Source: DANAM's monument records, collected on 16 March 2026. Of 1,947 listed record IDs, 1,937 records were collected;
285 of them are empty and are listed in `staging/skipped_rows.csv`, leaving 1,652 monuments.

## 2. Data model

Each DANAM record becomes one monument with its names, identifiers, location, architectural attributes, condition,
events and objects. Every monument, event and object cites the DANAM page that describes it.

| DANAM content | Modelled as |
|---|---|
| monument | `hg:ArchitecturalStructure` and its subclasses (`hg:Temple`, `hg:Pati`, `hg:Sattal`, `hg:Chaitya`, `hg:Stupa`, `hg:DhungeDhara` …); also `crm:E22_Human-Made_Object` |
| names | `rdfs:label` (one English label as a plain string), `skos:prefLabel` (`@en`, `@ne`), `schema:alternateName` |
| DANAM resource ID, DANAM code, object number | `crm:P1_is_identified_by` → `crm:E42_Identifier` with `crm:P190_has_symbolic_content`; the kind of identifier on `crm:P2_has_type` |
| location | `crm:P55_has_current_location` → `crm:E53_Place`; places nest through `crm:P89_falls_within`, with `hg:placeType` (province, district, municipality, tola); each place names its structures with `crm:P53i_is_former_or_current_location_of` |
| coordinates | `geo:lat`, `geo:long`; `crm:P53_has_former_or_current_location` → the monument's own place (`hg:placeType` "site") with `crm:P168_place_is_defined_by` → WKT point |
| architectural style | `hg:hasArchitecturalStyle` → Pagoda, Shikhara or Dome (one per monument); the Getty AAT concept on `crm:P2_has_type`; AAT chaitya / stupa give the class `hg:Chaitya` / `hg:Stupa` |
| roof type, brick type, ground-plan shape | `crm:P2_has_type` → `crm:E55_Type` concepts, one per value DANAM lists |
| storeys, roofs | `hgn:numberOfStoreys`, `hgn:numberOfRoofs` |
| condition | `crm:P34i_was_assessed_by` → `crm:E14_Condition_Assessment` → `crm:P35_has_identified` → `crm:E3_Condition_State` with `hg:hasConditionType`; threats on `hgn:identifiedThreats` |
| events | `crm:E5_Event` and its subclasses, linked by `crm:P12_occurred_in_the_presence_of` / `crm:P12i_was_present_at`; what the event did to the monument where the prose says so: `crm:P108_has_produced` (construction), `crm:P31_has_modified` (renovation, rebuilding), `crm:P13_destroyed` (destruction of the whole structure), `crmsci:O18_altered` (damage survived); `hg:architecturalStructures` on historical events; `hg:participatesInRitual` from the monument to its rituals |
| event dates | `crm:P4_has_time-span` → `crm:E52_Time-Span` (calendar year, `crm:P82a` / `crm:P82b`) with the date as written (`hg:recordedDate`), only where the event's own text states one CE year; era years are never converted |
| existence | `hg:existenceStatus` Reconstructed or Destroyed only where the prose says the structure was rebuilt, or never rebuilt; otherwise none |
| objects | architectural parts by `crm:P46_is_composed_of`; other objects housed in the monument by `hgn:containsObject` |
| main deity | `hgn:hasMainDeity` → `hg:Deity` |
| religious tradition | `hg:hasReligiousTradition` → concept of class `hg:ReligiousTradition` (`hgn:tradition-…`), one per value DANAM lists; DANAM's "Unspecified" gives none |
| provenance | `hg:mentionedInSource` → the DANAM page (`hg:DataSource` with `hg:sourceUrl`, `hg:sourceCreator`, `hg:sourceCitation`; attributed to DANAM); `prov:generatedAtTime` (collection time) |

**Namespaces**

```turtle
@prefix hg:   <https://cair-nepal.org/heritagegraph/> .                 # HeritageGraph ontology
@prefix hgn:  <https://w3id.org/heritagegraph-nepal/vocab#> .           # this dataset's extension vocabulary (provisional IRI)
@prefix res:  <https://data.cairnepal.org/heritage/resource/> .         # instances
@prefix crm:  <http://www.cidoc-crm.org/cidoc-crm/> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix aat:  <http://vocab.getty.edu/aat/> .
@prefix geo:  <http://www.w3.org/2003/01/geo/wgs84_pos#> .
@prefix crmsci: <http://www.cidoc-crm.org/extensions/crmsci/> .
@prefix geosparql: <http://www.opengis.net/ont/geosparql#> .                 # only for the wktLiteral datatype
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix schema: <https://schema.org/> .
```

## 3. Conformance with the ontology

The dataset ships the exact files of the ontology version it targets, **HeritageGraph 1.1.0** (`ontology/`; source commit
and SHA-256 in [`ontology/SOURCE.md`](ontology/SOURCE.md)). Each figure below was measured on the graph built from this
repository (251,319 triples) with the command shown; the migration from 1.0.1, with before/after numbers, is in
[`docs/migration-1.1.0.md`](docs/migration-1.1.0.md).

| check | result | command |
|---|---|---|
| Undeclared `hg:` / `hgn:` terms | **0** | `tools/sync/check_alignment.py --graph build/kg/heritage_graph.nt --skip-shacl` |
| SHACL, the ontology's normative recipe | **conforms: 0 results**, no violations and no warnings (also without `--allow-warnings`) | `pyshacl -s ontology/HeritageGraph.shacl.ttl -e ontology/HeritageGraph.ttl -i none --allow-warnings -f human <graph + vocab/hgn.ttl>` |
| Logical consistency (HermiT, through ROBOT) | **consistent**: with the ontology and `vocab/hgn.ttl`, and also with the CRM-PROV bridge, PROV-O, CIDOC-CRM, CRMinf and CRMsci loaded | `tools/sync/hermit_check.sh build/kg/heritage_graph.nt [imports_dir]` |
| Competency questions (the ontology's 32) | **6 of 32** answered: Structural 5 of 6, Ritual/Festival 0 of 12, Institutional/Syncretic 1 of 7, Living Goddess 0 of 7 | `tools/sync/run_cqs.py --graph build/kg/heritage_graph.nt` |

The 1.0.1 shapes required a style on every temple (200 results); 1.1.0 does not. 203 temples have no style value: the
200 DANAM gives none, and 3 whose only DANAM style is chaitya, now typed `hg:Chaitya` instead of the deprecated value.
None is given a guessed style.

What the ontology does not have is defined in the dataset's extension vocabulary [`vocab/hgn.ttl`](vocab/hgn.ttl), each
term with the closest CIDOC-CRM or HeritageGraph term (`rdfs:subClassOf`, `rdfs:subPropertyOf` or `skos:closeMatch`),
including the 9 religious traditions DANAM records, as concepts of class `hg:ReligiousTradition` (the ontology declares
the class but no values). The competency questions DANAM cannot answer ask for things it does not record (Kumari
tenures, syncretic claims, guthi mandates, ritual sequences, patrons); the reason for each is in the migration report.

The alignment with 1.0.1 is logged in [`docs/sync/SYNC_LOG.md`](docs/sync/SYNC_LOG.md).

## 4. Files and downloads

Each release directory (`releases/<version>/`, the latest mirrored in `latest/`) contains:

| file | content |
|---|---|
| `heritagegraph-nepal.ttl` | Turtle |
| `heritagegraph-nepal.jsonld` | JSON-LD |
| `heritagegraph-nepal.nt.gz` | gzipped N-Triples, for bulk loading into a triplestore |
| `metadata.json` | DCAT / Schema.org description of the release |
| `checksums.sha256` | SHA-256 of each file |

```bash
cd releases/v1.0.0 && sha256sum -c checksums.sha256   # macOS: shasum -a 256 -c checksums.sha256
```

Release policy and history: [RELEASES.md](RELEASES.md).

## 5. Quick start

Requirements: Python 3.11+ and [uv](https://github.com/astral-sh/uv) (or pip). The commands below use uv with the pinned
versions in `tools/sync/requirements.txt` (rdflib 7.6.0, pySHACL 0.40.1).

```bash
RUN="uv run --no-project --with-requirements tools/sync/requirements.txt python"

# Build the graph from the source tables into a scratch directory
$RUN build_kg.py --dir staging --outdir build/kg --formats turtle,nt

# Run the example SPARQL queries in queries/ (written for the 1.1.0 build; v1.0.0 uses older terms)
$RUN query_kg.py --graph build/kg/heritage_graph.ttl --all
$RUN query_kg.py --graph build/kg/heritage_graph.ttl --query queries/03_spatial_geosparql.rq --format csv

# Check a built graph against the ontology: undeclared terms, SHACL (normative recipe, with vocab/hgn.ttl), HermiT,
# competency questions, values left blank
$RUN tools/sync/check_alignment.py --graph build/kg/heritage_graph.nt --out build/kg/alignment --skip-shacl
cat build/kg/heritage_graph.nt > build/kg/data.nt && $RUN -c "import rdflib,sys; sys.stdout.write(rdflib.Graph().parse('vocab/hgn.ttl').serialize(format='nt'))" >> build/kg/data.nt
uv run --no-project --with-requirements tools/sync/requirements.txt pyshacl -s ontology/HeritageGraph.shacl.ttl \
  -e ontology/HeritageGraph.ttl -i none -f turtle -o build/kg/shacl.ttl build/kg/data.nt   # about 20 minutes
$RUN tools/sync/shacl_summary.py build/kg/shacl.ttl
tools/sync/hermit_check.sh build/kg/heritage_graph.nt        # needs Java and ROBOT (see the script)
$RUN tools/sync/run_cqs.py --graph build/kg/heritage_graph.nt
$RUN tools/sync/blank_report.py --graph build/kg/heritage_graph.nt

# Tests
$RUN -m pytest -q
```

Example queries (`queries/`):

| query | what it returns |
|---|---|
| `01_monuments_by_aat_style.rq` | monuments with their Getty AAT style concept and DANAM code |
| `02_historical_timeline.rq` | events with a time-span, in date order, with type and the date as written |
| `03_spatial_geosparql.rq` | coordinates, WKT point, and district / municipality / tola |
| `04_monument_sacred_objects.rq` | objects per monument with class, DANAM number, material and position |
| `05_provenance_audit.rq` | monument, event, the DANAM page that mentions it (with its citation), attributed agent |
| `06_condition_threats.rq` | condition values, threats and assessment text |
| `07_deities_traditions.rq` | main deity and religious tradition per monument |

## 6. How the graph is built

```mermaid
flowchart LR
    A["DANAM record IDs<br/>data_collection/resourceids.csv"] --> B["Collection<br/>danam_scraper_v2.py"]
    B --> C["DANAM tables<br/>data_collection/data/exports/"]
    C --> D["Staging<br/>prepare.py → staging/monuments.csv"]
    D --> E["Graph<br/>build_kg.py"]
    C -- "events, objects" --> E
    E --> F["Checks<br/>check_alignment.py, tests"]
    F --> G["Release<br/>publish_release.py"]
```

1. **Collection** (`data_collection/`). A Playwright scraper reads each DANAM record page (2–4 s between requests) and
   writes one JSON file per record, then exports three tables: `monuments.csv` (46 fields), `events.csv` and
   `objects.csv`.
   ```bash
   cd data_collection
   python danam_scraper_v2.py --csv resourceids.csv --out data/raw --limit 5                 # collect
   python danam_scraper_v2.py --csv resourceids.csv --out data/raw --export-only --export-dir data/exports
   ```
2. **Staging** (`.agents/skills/danam-to-heritagegraph/scripts/prepare.py`). Keeps the 46 DANAM fields unchanged and adds
   derived columns: DANAM code, Nepali name, ontology class, Getty AAT style, normalised condition values. Empty records go
   to `staging/skipped_rows.csv`. Events and objects are taken from DANAM's own tables
   (`data_collection/data/exports/`); the builder uses them when `staging/` has no `events.csv` / `objects.csv`.
3. **Graph** (`build_kg.py`). Turns the tables into RDF as described in [§2](#2-data-model). Values are written as DANAM
   gives them; a value DANAM does not give is left out. Where the ontology allows one value but DANAM lists several (an
   architectural style, a condition type), the first is used and the others are kept in a note.
4. **Checks.** `tools/sync/check_alignment.py` (undeclared terms), the ontology's SHACL recipe (summarised by
   `tools/sync/shacl_summary.py`), `tools/sync/hermit_check.sh` (HermiT), `tools/sync/run_cqs.py` (competency questions),
   `tools/sync/blank_report.py` (values left blank) and the tests in `tests/`.
5. **Release** (`publish_release.py`). Writes the serialisations, `metadata.json` and checksums to `releases/<version>/`
   and mirrors them to `latest/`.

The same pipeline is packaged as an agent skill in `.agents/skills/danam-to-heritagegraph/` (runbook in `SKILL.md`; the
scripts there are kept identical to the ones at the repository root).

## 7. Repository layout

```text
├── ontology/                HeritageGraph ontology 1.1.0: OWL, SHACL shapes, LinkML source, CRM-PROV bridge; SOURCE.md; archive/ (1.0.0, 1.0.1)
├── vocab/hgn.ttl            extension vocabulary for terms the ontology does not declare
├── releases/v1.0.0/         published release (immutable)
├── latest/                  copy of the latest release
├── data_collection/         scraper, DANAM record IDs, collected records (data/raw/) and tables (data/exports/)
├── staging/                 staged monument table, skipped records, candidate sentences
├── queries/                 example SPARQL queries; cq/ the ontology's 32 competency queries
├── build_kg.py              graph builder (event_typing.py: event classes; event_dates.py: dates from the prose)
├── query_kg.py              SPARQL runner
├── publish_release.py       release writer
├── tools/sync/              conformance checks (terms, SHACL summary, HermiT, competency questions, blanks), pinned requirements
├── tests/                   tests (pytest)
├── docs/sync/               alignment plan, change log and reports (1.0.1)
├── docs/migration-1.1.0.md  migration to ontology 1.1.0: changes, numbers, blanks, proposals
├── .agents/skills/danam-to-heritagegraph/   the pipeline as an agent skill (runbook, references, scripts)
├── RELEASES.md              release policy
└── AGENTS.md                rules for automated agents working in this repository
```

## 8. Limitations

- **Few event dates.** DANAM's event tables, as collected, carry no dates. A time-span is written only where an event's
  own text states one CE year (345 of 5,098 events, `event_dates.py`); era years (NS, VS, ŚS) are not converted, and
  ranges, bounds and hedged years are left out.
- **Event and object types, and what an event did to the monument, are assigned by keyword rules** (`event_typing.py`,
  `classify_object` in `build_kg.py`), not by hand. They have not been evaluated against a manual sample; the rules and
  the cases they leave blank are documented in the migration report.
- **Place names are not normalised.** The same municipality can appear under two spellings (e.g. "Lalitpur" and "Lalitpur
  Metropolitan City"), and records that omit a level (often the district) give separate place nodes.
- **Source quirks are kept, not corrected.** Two records share the DANAM code `NWK0410` (they get no code alias, which
  would make them one individual); DANAM reuses six object numbers for two objects each (each object keeps its own
  node); 24 half-storey values (1.5, 2.5, 4.5) are not written.
- **Coverage follows DANAM**, which documents mainly the Kathmandu Valley (1,433 of the 1,652 records are in Province 3).
- **Instance IRIs** (`https://data.cairnepal.org/heritage/resource/…`) do not yet resolve, and the extension vocabulary's
  IRI is provisional.
- **`metadata.json` of v1.0.0** counts monuments among the objects and lists a licence that differs from the one in the
  graph; this will be corrected in the next release.

## 9. Licence and source rights

> **TODO (authors):** choose and state the licence of the data (e.g. CC BY-SA 4.0, matching DANAM's deposit) and of the
> code (e.g. Apache-2.0), add a `LICENSE` file, and state the permission obtained from DANAM.

The monument records, descriptions and images are the work of DANAM, Heidelberg University
(<https://danam.cats.uni-heidelberg.de>). Every monument in the graph links to the DANAM page it was derived from.
Users should credit DANAM as the source of the content.

## 10. Citation

> **TODO (authors):** add the dataset DOI (e.g. Zenodo), the author list and a `CITATION.cff`.

If you use the ontology, cite it as given in the
[ontology repository](https://github.com/CAIRNepal/heritagegraphontology/blob/main/CITATION.cff).

---

Maintained by [CAIR-Nepal](https://cair-nepal.org). Issues and questions: use the repository's issue tracker.

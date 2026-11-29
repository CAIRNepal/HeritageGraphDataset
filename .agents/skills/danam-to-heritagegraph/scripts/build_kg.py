#!/usr/bin/env python3
"""Build Knowledge Graph (KG) RDFs for Linked Open Data (LOD) and SPARQL querying.

Transforms staging / export CSVs (monuments.csv, events.csv, objects.csv) into
standards-compliant RDF Knowledge Graphs serialized in Turtle (.ttl), N-Triples (.nt),
and JSON-LD (.jsonld), aligned with:
- CAIR-Nepal CulturalHeritageOntology (heritageGraph, v0.1.0-alpha.2)
- CIDOC-CRM (v7.1.2)
- W3C PROV-O (Provenance Ontology)
- Getty Art & Architecture Thesaurus (AAT)
- GeoSPARQL & WGS84 Geo
- W3C VoID & DCAT (Linked Open Data dataset description)

Usage:
    uv run --with rdflib python .agents/skills/danam-to-heritagegraph/scripts/build_kg.py
    python build_kg.py --help
"""

import argparse
import csv
import os
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime

# Reconfigure Windows console to handle UTF-8 / IAST diacritics
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import rdflib
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, OWL, RDF, RDFS, SKOS, VOID, XSD

csv.field_size_limit(10**9)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from event_dates import stated_year  # noqa: E402  dates from the prose: a CE year the event's own text states
# all event-typing rules live in event_typing.py
from event_typing import (classify_event, existence_status, modifies_structure, produces_monument,  # noqa: E402
                          rebuilt_monuments, refine_damage)

# ── Namespaces ────────────────────────────────────────────────────────────────
HG = Namespace("https://cair-nepal.org/heritagegraph/")
CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
CRMSCI = Namespace("http://www.cidoc-crm.org/extensions/crmsci/")
PROV = Namespace("http://www.w3.org/ns/prov#")
GEO = Namespace("http://www.w3.org/2003/01/geo/wgs84_pos#")
GEOSPARQL = Namespace("http://www.opengis.net/ont/geosparql#")
AAT = Namespace("http://vocab.getty.edu/aat/")
SCHEMA = Namespace("https://schema.org/")
RES = Namespace("https://data.cairnepal.org/heritage/resource/")
# Extension vocabulary (vocab/hgn.ttl) for terms the HeritageGraph ontology does not declare. Temporary base IRI.
HGN_BASE = "https://w3id.org/heritagegraph-nepal/vocab#"
HGN = Namespace(HGN_BASE)

# Provenance agents. DANAM is named as its site names itself; the site presents it as the database of the Nepal Heritage
# Documentation Project (NHDP), Heidelberg.
DANAM_SITE = "https://danam.cats.uni-heidelberg.de"
DANAM_NAME = "Digital Archive of Nepalese Arts and Monuments (DANAM)"
DANAM_NOTE = "Database of the Nepal Heritage Documentation Project (NHDP), Heidelberg Academy of Sciences and Humanities and Heidelberg University."
PIPELINE_NAME = "HeritageGraph-Nepal pipeline (build_kg.py, danam-to-heritagegraph)"
PIPELINE_REPO = "https://github.com/CAIRNepal/HeritageGraphDataset"


def pipeline_commit() -> str | None:
    """Git commit of the pipeline code that builds the graph ('-dirty' if tracked files have uncommitted changes); None
    outside a git checkout."""
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=here, capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=here,
                               capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return sha + ("-dirty" if dirty else "") if sha else None


AAT_STYLE_TO_HG = {
    "300004829": "Pagoda",
    "300446671": "Shikhara",
    "300001285": "Dome",
}
# HeritageGraph 1.1.0 deprecates the ArchitecturalStyle values Chaitya and Stupa in favour of the classes hg:Chaitya and
# hg:Stupa: these AAT concepts type the structure instead of giving it a style value.
AAT_CLASS_TO_HG = {
    "300007562": "Chaitya",
    "300007576": "Stupa",
}

# Class names (from ontology_class cells) that are not written as hg:<name>: the ontology publishes most of these under
# a CIDOC-CRM IRI (LinkML class_uri) and does not declare the hg: IRI; the rest are extension classes (vocab/hgn.ttl).
CRM_CLASS_FOR = {
    "BuddhistMonument": HGN.BuddhistMonument,  # not in the ontology: extension class (vocab/hgn.ttl)
    "HumanMadeObject": CRM["E22_Human-Made_Object"],
    "Production": CRM["E12_Production"],
    "ConditionAssessment": CRM["E14_Condition_Assessment"],
    "Place": CRM["E53_Place"],
    "DestructionEvent": CRM["E6_Destruction"],
    "Alteration": CRMSCI["S18_Alteration"],  # damage a structure survived, natural cause stated (event_typing.py, 1.1.0)
    "Modification": CRM["E11_Modification"],  # renovation, restoration, rebuilding, repair (event_typing.py)
    "Acquisition": CRM["E8_Acquisition"],  # donation (event_typing.py)
    "Formation": CRM["E66_Formation"],  # formation of a guṭhī (event_typing.py)
    "TransferOfCustody": CRM["E10_Transfer_of_Custody"],
}


def hg_class(name: str) -> URIRef:
    """IRI of an ontology class given by its local name (e.g. from an ontology_class cell)."""
    return CRM_CLASS_FOR.get(name, HG[name])


def add_identifier(g: Graph, node: URIRef, kind_slug: str, value: str, kind: URIRef) -> None:
    """Identifier as a crm:E42_Identifier node with its string and kind. (The ontology's shapes require
    dcterms:identifier to be an xsd:anyURI, so DANAM's identifier strings are not written there.)"""
    ident = RES[f"identifier/{kind_slug}/{slugify(value)}"]
    g.add((node, CRM["P1_is_identified_by"], ident))
    g.add((ident, RDF.type, CRM["E42_Identifier"]))
    g.add((ident, CRM["P190_has_symbolic_content"], Literal(value)))
    g.add((ident, CRM["P2_has_type"], kind))


BUILDING_CATEGORIES = [  # (DANAM column, concept scheme slug, scheme label)
    ("roof_type", "roof-type", "Roof types"),
    ("monument_shape", "shape", "Ground-plan shapes"),
    ("brick_type", "brick-type", "Brick and masonry types"),
]


def split_listed(text: str) -> list[str]:
    """Values of a comma-separated DANAM cell; commas inside parentheses do not split ('kaccī apā (unbaked, sun-dried brick)')."""
    return [v.strip() for v in re.split(r",(?![^()]*\))", text or "") if v.strip()]


def type_concept(g: Graph, scheme_slug: str, scheme_label: str, value: str) -> URIRef:
    """A crm:E55_Type / skos:Concept for a DANAM category value, in a concept scheme per category (created once)."""
    scheme = RES[f"scheme/{scheme_slug}"]
    concept = RES[f"type/{scheme_slug}/{slugify(value)}"]
    if (concept, RDF.type, CRM["E55_Type"]) not in g:
        g.add((scheme, RDF.type, SKOS.ConceptScheme))
        g.add((scheme, RDFS.label, Literal(f"{scheme_label} (DANAM)", lang="en")))
        g.add((concept, RDF.type, CRM["E55_Type"]))
        g.add((concept, RDF.type, SKOS.Concept))
        g.add((concept, SKOS.inScheme, scheme))
        g.add((concept, RDFS.label, Literal(value, lang="en")))
    return concept


# DANAM religion value -> extension concept (vocab/hgn.ttl, typed hg:ReligiousTradition). "Unspecified" has no concept.
RELIGIOUS_TRADITIONS = {
    "Buddhist": "Buddhist", "Shaiva": "Shaiva", "Shakta": "Shakta", "Hindu-Buddhist": "HinduBuddhist", "Hindu": "Hindu",
    "Vaishnava": "Vaishnava", "Sikh": "Sikh", "Folk": "Folk", "Shamanistic": "Shamanistic",
}
NOT_A_TRADITION = {"Unspecified"}


def tradition_concepts(g: Graph, text: str) -> list[URIRef]:
    """Concepts for the religion values DANAM lists ('Hindu, Buddhist' -> two). 'Unspecified' gives none. A value with no
    mapping is left out and reported, never guessed."""
    out = []
    for value in split_listed(text):
        if value in NOT_A_TRADITION:
            continue
        local = RELIGIOUS_TRADITIONS.get(value)
        if local is None:
            print(f"[!] religion value not mapped, left out: {value!r}")
            continue
        concept = HGN[f"tradition-{local}"]
        if (concept, RDF.type, HG.ReligiousTradition) not in g:
            g.add((concept, RDF.type, HG.ReligiousTradition))
            g.add((concept, RDF.type, SKOS.Concept))
            g.add((concept, SKOS.inScheme, HGN.ReligiousTraditionScheme))
            g.add((concept, RDFS.label, Literal(value, lang="en")))
        if concept not in out:
            out.append(concept)
    return out


def split_labels(g: Graph) -> None:
    """The ontology's shapes require rdfs:label to be one plain xsd:string. Each language-tagged label moves to
    skos:prefLabel (unconstrained), and the English one is also kept as the plain rdfs:label."""
    for s, lit in list(g.subject_objects(RDFS.label)):
        if lit.language:
            g.remove((s, RDFS.label, lit))
            g.add((s, SKOS.prefLabel, lit))
            if lit.language == "en":
                g.add((s, RDFS.label, Literal(str(lit))))


# ── Classification Helpers ───────────────────────────────────────────────────
def slugify(text: str) -> str:
    """Create a URL-safe IRI slug."""
    if not text:
        return "unknown"
    normalized = unicodedata.normalize("NFKD", text)
    cleaned = "".join(c for c in normalized if not unicodedata.combining(c))
    slug = re.sub(r"[^a-zA-Z0-9_\-]+", "_", cleaned).strip("_").lower()
    return slug or "unknown"


def classify_object(name: str, otype: str) -> str:
    """Map object name and type to CulturalHeritageOntology class."""
    combined = f"{name} {otype}".lower()
    if re.search(r"\b(murti|statue|deity|viṣṇu|visnu|shiva|śiva|buddha|ganesh|gaṇeśa|bhairava|devi|tārā|tara|image of)", combined):
        return "Murti"
    if re.search(r"\b(paubhā|paubha|thangka|painting|mural|fresco)", combined):
        return "Paubha"
    if re.search(r"\b(toraṇa|torana|gajūra|gajura|pinnacle|finial|door|window|strut|pillar|stele|roof|plinth|lintel|bracket)", combined):
        return "ArchitecturalElement"
    if re.search(r"\b(lion|dhvaja|lamp|bell|caitya|chaitya|vessel|urn|movable|sacred|trident)", combined):
        return "IconographicObject"
    return "HumanMadeObject"


def clean_clean_aat(style_str: str) -> list[str]:
    """Extract valid AAT IDs from string like 'aat:300004829|aat:300446671'."""
    if not style_str:
        return []
    matches = re.findall(r"aat:(\d+)", style_str)
    return matches


# ── KG Builder ────────────────────────────────────────────────────────────────
def build_knowledge_graph(
    monuments_path: str,
    events_path: str,
    objects_path: str,
    limit: int | None = None,
) -> tuple[Graph, dict]:
    """Construct the RDF Knowledge Graph from input staging / export CSV files."""
    g = Graph()

    # Bind namespaces
    g.bind("hg", HG)
    g.bind("crm", CRM)
    g.bind("crmsci", CRMSCI)
    g.bind("prov", PROV)
    g.bind("geo", GEO)
    g.bind("geosparql", GEOSPARQL)
    g.bind("aat", AAT)
    g.bind("schema", SCHEMA)
    g.bind("void", VOID)
    g.bind("skos", SKOS)
    g.bind("hgn", HGN)
    g.bind("dcat", DCAT)
    g.bind("dcterms", DCTERMS)
    g.bind("res", RES)

    # ── 1. VoID Dataset & LOD Description ─────────────────────────────────────
    dataset_uri = RES["dataset"]
    g.add((dataset_uri, RDF.type, VOID.Dataset))
    g.add((dataset_uri, RDF.type, DCAT.Dataset))
    g.add((dataset_uri, DCTERMS.title, Literal("CAIR-Nepal HeritageGraph Linked Open Dataset", lang="en")))
    g.add((
        dataset_uri,
        DCTERMS.description,
        Literal(
            "Event-centric cultural heritage knowledge graph of Nepal derived from DANAM "
            "(Digital Archive of Nepalese Arts and Monuments) and aligned with the "
            "CAIR-Nepal CulturalHeritageOntology, CIDOC-CRM, PROV-O, and Getty AAT.",
            lang="en",
        ),
    ))
    g.add((dataset_uri, DCTERMS.publisher, URIRef("https://cairnepal.org")))
    g.add((dataset_uri, DCTERMS.license, URIRef("https://creativecommons.org/licenses/by-sa/4.0/")))
    g.add((dataset_uri, DCTERMS.source, URIRef("https://danam.cats.uni-heidelberg.de")))
    g.add((dataset_uri, DCTERMS.issued, Literal(datetime.now().strftime("%Y-%m-%d"), datatype=XSD.date)))
    g.add((dataset_uri, VOID.sparqlEndpoint, URIRef("https://data.cairnepal.org/sparql")))
    g.add((dataset_uri, VOID.vocabulary, URIRef(str(HG))))
    g.add((dataset_uri, VOID.vocabulary, URIRef(str(CRM))))
    g.add((dataset_uri, VOID.vocabulary, URIRef(str(PROV))))
    g.add((dataset_uri, VOID.vocabulary, URIRef(str(AAT))))

    # ── 1.1 PROV-O Agents & Activity ──────────────────────────────────────────
    # The source (DANAM and each of its report pages) is attributed to DANAM. The graph is generated by one construction
    # activity, carried out by the pipeline software on behalf of CAIR-Nepal.
    agent_cair = RES["agent/cair_nepal"]
    g.add((agent_cair, RDF.type, PROV.Organization))
    g.add((agent_cair, RDF.type, PROV.Agent))
    g.add((agent_cair, RDFS.label, Literal("CAIR-Nepal (Center for Artificial Intelligence Research Nepal)", lang="en")))
    g.add((agent_cair, SCHEMA.url, URIRef("https://cairnepal.org")))

    agent_danam = RES["agent/danam_heidelberg"]
    g.add((agent_danam, RDF.type, PROV.Organization))
    g.add((agent_danam, RDF.type, PROV.Agent))
    g.add((agent_danam, RDF.type, CRM["E74_Group"]))  # creator of the report pages (hg:sourceCreator ranges over E39)
    g.add((agent_danam, RDFS.label, Literal(DANAM_NAME, lang="en")))
    g.add((agent_danam, RDFS.comment, Literal(DANAM_NOTE, lang="en")))
    g.add((agent_danam, SCHEMA.url, URIRef(DANAM_SITE)))
    g.add((URIRef(DANAM_SITE), RDF.type, PROV.Entity))
    g.add((URIRef(DANAM_SITE), PROV.wasAttributedTo, agent_danam))

    agent_pipeline = RES["agent/heritagegraph_pipeline"]
    g.add((agent_pipeline, RDF.type, PROV.SoftwareAgent))
    g.add((agent_pipeline, RDF.type, PROV.Agent))
    g.add((agent_pipeline, RDFS.label, Literal(PIPELINE_NAME, lang="en")))
    g.add((agent_pipeline, SCHEMA.codeRepository, URIRef(PIPELINE_REPO)))
    commit = pipeline_commit()
    if commit:
        g.add((agent_pipeline, SCHEMA.softwareVersion, Literal(commit)))
    g.add((agent_pipeline, PROV.actedOnBehalfOf, agent_cair))

    activity_kg = RES["activity/heritagegraph_kg_construction"]
    g.add((activity_kg, RDF.type, PROV.Activity))
    g.add((activity_kg, RDFS.label, Literal("HeritageGraph Knowledge Graph Construction & LOD Export Activity", lang="en")))
    g.add((activity_kg, PROV.wasAssociatedWith, agent_pipeline))
    g.add((activity_kg, PROV.used, URIRef(DANAM_SITE)))

    g.add((dataset_uri, PROV.wasAttributedTo, agent_cair))
    g.add((dataset_uri, PROV.wasGeneratedBy, activity_kg))

    def source_page(url: str, monument_name: str, code: str) -> URIRef:
        """A DANAM report page: an hg:DataSource (and prov:Entity attributed to DANAM) with its own data in the 1.1.0
        source route: hg:sourceUrl, hg:sourceCreator, hg:sourceCitation. Descriptions cite it with hg:mentionedInSource."""
        page = URIRef(url)
        title = f"DANAM report: {monument_name}" + (f" ({code})" if code else "")
        g.add((page, RDF.type, PROV.Entity))
        g.add((page, RDF.type, HG.DataSource))
        g.add((page, PROV.wasAttributedTo, agent_danam))
        g.add((page, RDFS.label, Literal(title, lang="en")))  # split into plain label + prefLabel (split_labels)
        g.add((page, HG.sourceUrl, Literal(url)))
        g.add((page, HG.sourceCreator, agent_danam))
        g.add((page, HG.sourceCitation, Literal(f"{DANAM_NAME}. {title}. {url}")))
        return page

    # ── 2. Monuments ───────────────────────────────────────────────────────────
    print(f"[*] Reading monuments from {monuments_path}...")
    monuments = {}
    with open(monuments_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for r in reader:
            monuments[r["resource_id"]] = r

    mon_count = 0
    active_mon_ids = set()
    places_cache = {}
    deities_cache = {}
    page_of = {}  # resource_id -> its DANAM report page

    # DANAM codes given to more than one record (NWK0410): no code alias, which would make the records one individual.
    code_rows = Counter(m.get("danam_code", "").strip() for m in monuments.values() if m.get("danam_code", "").strip())
    monument_classes = {}  # resource_id -> its ontology class names (event_typing.produces_monument reads them)
    for res_id, m in monuments.items():
        if limit and mon_count >= limit:
            break
        mon_count += 1
        active_mon_ids.add(res_id)

        m_uri = RES[f"monument/{res_id}"]
        g.add((m_uri, RDF.type, CRM["E22_Human-Made_Object"]))
        g.add((m_uri, RDF.type, HG.ArchitecturalStructure))

        # Assign specific ontology class
        ont_cls_str = m.get("ontology_class", "").strip()
        classes_to_add = set()
        if ont_cls_str:
            for cls_name in ont_cls_str.split("|"):
                cls_clean = cls_name.strip()
                if cls_clean:
                    classes_to_add.add(cls_clean)
        else:
            mtype = (m.get("monument_type") or "").lower()
            if "temple" in mtype or "mandir" in mtype:
                classes_to_add.add("Temple")
            elif "caitya" in mtype or "chaitya" in mtype:
                classes_to_add.add("Chaitya")
            elif "stupa" in mtype:
                classes_to_add.add("Stupa")
            elif "water architecture" in mtype or "hiti" in mtype or "dhārā" in mtype:
                classes_to_add.add("DhungeDhara")
            elif "pokhari" in mtype:
                classes_to_add.add("Pokhari")
            elif "pati" in mtype or "phalcā" in mtype:
                classes_to_add.add("Pati")
            elif "sattal" in mtype:
                classes_to_add.add("Sattal")

        monument_classes[res_id] = set(classes_to_add)
        for c_name in classes_to_add:
            g.add((m_uri, RDF.type, hg_class(c_name)))
            if c_name in ["Temple", "Chaitya", "Stupa", "KumariHouse"]:
                g.add((m_uri, RDF.type, HG.ReligiousStructure))
            elif c_name in ["Pati", "Sattal", "Dharmashala"]:
                g.add((m_uri, RDF.type, HG.RestHouse))
            elif c_name in ["DhungeDhara", "Pokhari"]:
                g.add((m_uri, RDF.type, HG.WaterStructure))

        # Names & Identifiers
        m_name = m.get("monument_name", "").strip()
        if m_name:
            g.add((m_uri, RDFS.label, Literal(m_name, lang="en")))
            g.add((m_uri, DCTERMS.title, Literal(m_name, lang="en")))

        anglicized = m.get("anglicized_name", "").strip()
        if anglicized and anglicized != m_name:
            g.add((m_uri, SCHEMA.alternateName, Literal(anglicized, lang="en")))

        name_ne = m.get("name_ne", "").strip() or m.get("name_devanagari", "").strip()
        if name_ne:
            g.add((m_uri, SCHEMA.name, Literal(name_ne, lang="ne")))
            g.add((m_uri, SKOS.prefLabel, Literal(name_ne, lang="ne")))

        add_identifier(g, m_uri, "danam-resource", res_id, HGN.DanamResourceId)

        # DANAM's descriptions, unchanged (not stripped or edited), English and Nepali.
        for column, lang in (("description_en", "en"), ("description_ne", "ne")):
            text = m.get(column) or ""
            if text.strip():
                g.add((m_uri, DCTERMS.description, Literal(text, lang=lang)))

        danam_code = m.get("danam_code", "").strip()
        if danam_code:
            add_identifier(g, m_uri, "danam-code", danam_code, HGN.DanamCode)
            if code_rows[danam_code] == 1:  # an alias IRI by code, only for a code that names one record
                code_uri = RES[f"monument/{danam_code}"]
                g.add((m_uri, OWL.sameAs, code_uri))
                g.add((code_uri, OWL.sameAs, m_uri))
            else:
                print(f"[!] DANAM code {danam_code} names {code_rows[danam_code]} records: no alias IRI for {res_id}")

        # Architectural styles: every AAT concept DANAM lists on crm:P2_has_type; one ontology style value (the ontology
        # allows one) on hg:hasArchitecturalStyle, the first DANAM lists. Further styles are recorded in a note. The AAT
        # concepts chaitya and stupa type the structure (hg:Chaitya, hg:Stupa) and give no style value (1.1.0).
        aat_styles = clean_clean_aat(m.get("aat_style", ""))
        for aat_id in aat_styles:
            g.add((m_uri, CRM["P2_has_type"], AAT[aat_id]))
            if aat_id in AAT_CLASS_TO_HG:
                g.add((m_uri, RDF.type, HG[AAT_CLASS_TO_HG[aat_id]]))
                g.add((m_uri, RDF.type, HG.ReligiousStructure))
        hg_styles = [AAT_STYLE_TO_HG[a] for a in aat_styles if a in AAT_STYLE_TO_HG]
        if hg_styles:
            g.add((m_uri, HG.hasArchitecturalStyle, HG[f"ArchitecturalStyle#{hg_styles[0]}"]))
        if len(hg_styles) > 1:
            g.add((m_uri, CRM["P3_has_note"], Literal(
                f"DANAM also lists the architectural style {', '.join(hg_styles[1:])}; "
                f"the ontology allows one style per structure, so the first listed ({hg_styles[0]}) is used.")))

        # Religion & Main Deity
        religion = m.get("religion", "").strip()
        traditions = tradition_concepts(g, religion)
        for t in traditions:
            g.add((m_uri, HG.hasReligiousTradition, t))

        main_deity = m.get("main_deity", "").strip()
        if main_deity:
            d_slug = slugify(main_deity)
            d_uri = RES[f"deity/{d_slug}"]
            g.add((m_uri, HGN.hasMainDeity, d_uri))
            if d_slug not in deities_cache:
                deities_cache[d_slug] = True
                g.add((d_uri, RDF.type, HG.Deity))
                g.add((d_uri, RDFS.label, Literal(main_deity, lang="en")))
                # No tradition for the deity: DANAM states traditions per monument, not per deity.

        # Geographic Location & Place
        district = m.get("district", "").strip()
        municipality = m.get("municipality", "").strip()
        tola = m.get("tola", "").strip()
        province = m.get("province", "").strip()

        # Places: a crm:E53_Place per administrative level the record states (province, district, municipality, tola),
        # labelled as written, typed by hg:placeType, each crm:P89_falls_within the next level up that the record gives.
        # The monument's current location is the lowest level. Names are not normalised.
        place_uri, key = None, []
        for level, name in (("province", f"Province {province}" if province else ""), ("district", district),
                            ("municipality", municipality), ("tola", tola)):
            if not name:
                continue
            key.append(f"{level}-{slugify(province if level == 'province' else name)}")  # level in the IRI: names repeat across levels
            parent, place_uri = place_uri, RES["place/" + "/".join(key)]
            if place_uri not in places_cache:
                places_cache[place_uri] = True
                g.add((place_uri, RDF.type, hg_class("Place")))
                g.add((place_uri, RDF.type, SCHEMA.Place))
                g.add((place_uri, RDFS.label, Literal(name, lang="en")))
                g.add((place_uri, HG.placeType, Literal(level)))
                if parent is not None:
                    g.add((place_uri, CRM["P89_falls_within"], parent))
        if place_uri is not None:
            g.add((m_uri, CRM["P55_has_current_location"], place_uri))
            g.add((m_uri, CRM["P53_has_former_or_current_location"], place_uri))
            g.add((place_uri, CRM["P53i_is_former_or_current_location_of"], m_uri))  # inverse written too, as P12/P12i

        # Coordinates: WGS84 lat/long on the monument, and the monument's own place (its site), defined by a WKT point
        # (crm:P168_place_is_defined_by, as HeritageGraph 1.1.0 requires; geo:asWKT is for geo:Geometry nodes). The site
        # falls within the lowest administrative place the record gives.
        lat_str = m.get("coordinates_lat", "").strip()
        lon_str = m.get("coordinates_lon", "").strip()
        if lat_str and lon_str:
            try:
                lat = float(lat_str)
                lon = float(lon_str)
                if -90 <= lat <= 90 and -180 <= lon <= 180:
                    g.add((m_uri, GEO.lat, Literal(lat, datatype=XSD.decimal)))
                    g.add((m_uri, GEO.long, Literal(lon, datatype=XSD.decimal)))

                    site = RES[f"monument/{res_id}/place"]
                    g.add((m_uri, CRM["P53_has_former_or_current_location"], site))
                    g.add((site, CRM["P53i_is_former_or_current_location_of"], m_uri))
                    g.add((site, RDF.type, hg_class("Place")))
                    g.add((site, HG.placeType, Literal("site")))
                    g.add((site, CRM["P168_place_is_defined_by"],
                           Literal(f"POINT({lon} {lat})", datatype=GEOSPARQL.wktLiteral)))
                    if place_uri is not None:
                        g.add((site, CRM["P89_falls_within"], place_uri))
            except ValueError:
                pass

        # Physical Architecture Attributes
        storeys = m.get("num_storeys", "").strip()
        if storeys and storeys.isdigit():
            g.add((m_uri, HGN.numberOfStoreys, Literal(int(storeys), datatype=XSD.integer)))

        roofs = m.get("num_roofs", "").strip()
        if roofs and roofs.isdigit():
            g.add((m_uri, HGN.numberOfRoofs, Literal(int(roofs), datatype=XSD.integer)))

        # Building categories (roof type, ground-plan shape, brick type): crm:P2_has_type -> crm:E55_Type concepts,
        # one per value DANAM lists, labelled as written.
        for column, scheme_slug, scheme_label in BUILDING_CATEGORIES:
            for value in split_listed(m.get(column, "")):
                g.add((m_uri, CRM["P2_has_type"], type_concept(g, scheme_slug, scheme_label, value)))

        # Condition Assessment & Threats
        assess = m.get("monument_assessment", "").strip()
        threats = m.get("identified_threats", "").strip()
        cond_types = m.get("condition_types", "").strip()

        if assess or threats or cond_types:
            assess_uri = RES[f"assessment/{res_id}"]
            state_uri = RES[f"condition_state/{res_id}"]
            g.add((m_uri, CRM["P44_has_condition"], state_uri))  # P44 ranges over crm:E3_Condition_State
            g.add((m_uri, CRM["P34i_was_assessed_by"], assess_uri))
            g.add((assess_uri, RDF.type, CRM["E14_Condition_Assessment"]))
            g.add((assess_uri, CRM["P34_concerned"], m_uri))
            g.add((assess_uri, CRM["P35_has_identified"], state_uri))
            g.add((state_uri, RDF.type, CRM["E3_Condition_State"]))
            g.add((assess_uri, RDFS.label, Literal(f"Condition assessment of {m_name}", lang="en")))
            if assess:
                g.add((assess_uri, RDFS.comment, Literal(assess, lang="en")))
                g.add((assess_uri, CRM["P3_has_note"], Literal(assess, lang="en")))
            if cond_types:
                listed = [c.strip() for c in cond_types.split("|") if c.strip()]
                for c_clean in listed:  # the monument-level literal keeps every value DANAM lists
                    g.add((m_uri, HGN.conditionStatus, Literal(c_clean, lang="en")))
                # The condition state takes one type (the ontology allows one): the first DANAM lists. Others go in a note.
                known = [c for c in listed if c in ["Good", "Damaged", "Ruined", "Restored"]]
                if known:
                    g.add((state_uri, HG.hasConditionType, HG[f"ConditionType#{known[0]}"]))
                if len(known) > 1:
                    g.add((state_uri, CRM["P3_has_note"], Literal(
                        f"DANAM also lists the condition {', '.join(known[1:])}; "
                        f"the ontology allows one condition type per state, so the first listed ({known[0]}) is used.")))
            if threats:
                g.add((assess_uri, HGN.identifiedThreats, Literal(threats, lang="en")))

        # Provenance: Link to original DANAM source report URL
        danam_url = m.get("url", "").strip()
        if danam_url and danam_url.startswith("http"):
            page_of[res_id] = source_page(danam_url, m_name, danam_code)
            g.add((m_uri, HG.mentionedInSource, page_of[res_id]))
            g.add((m_uri, SCHEMA.url, URIRef(danam_url)))

        scraped_at = m.get("scraped_at", "").strip()
        if scraped_at:
            try:
                g.add((m_uri, PROV.generatedAtTime, Literal(scraped_at, datatype=XSD.dateTime)))
            except Exception:
                pass

        refs = m.get("references", "").strip()
        if refs:
            g.add((m_uri, DCTERMS.references, Literal(refs, lang="en")))

    print(f"[+] Loaded {mon_count} monuments into graph.")

    # ── 3. Events ─────────────────────────────────────────────────────────────
    print(f"[*] Reading events from {events_path}...")
    ev_count = 0
    with open(events_path, encoding="utf-8-sig") as f:
        event_rows = [r for r in csv.DictReader(f) if r["resource_id"] in active_mon_ids]
    # Monuments whose record says they were rebuilt (event_typing.rebuilt_monuments; refine_damage: a collapse followed
    # by rebuilding is an alteration, not a destruction).
    rebuilt = rebuilt_monuments({rid: monuments[rid] for rid in active_mon_ids}, event_rows)
    # The calendar of the dates as written (hg:recordedDate): the Common Era, as DANAM writes it ('1719 CE'). The ontology
    # declares hg:CalendarSystem but no Gregorian value; this instance follows its demonstrator's Bikram Sambat and
    # Nepal Sambat (offset from the Gregorian year, epoch; an epoch ending in -01-01 marks a 1 January new year).
    common_era = RES["calendar/common-era"]
    g.add((common_era, RDF.type, HG.CalendarSystem))
    g.add((common_era, RDFS.label, Literal("Common Era (Gregorian calendar), as DANAM writes dates", lang="en")))
    g.add((common_era, HG.yearOffsetFromGregorian, Literal(0, datatype=XSD.integer)))
    g.add((common_era, HG.epochDateGregorian, Literal("0001-01-01", datatype=XSD.string)))
    g.add((common_era, CRM["P3_has_note"], Literal(
        "Years written CE or AD in DANAM's English descriptions; DANAM does not say whether a year before 1582 is "
        "Julian or proleptic Gregorian, and the dataset does not convert it.", lang="en")))
    statuses = {}  # resource_id -> existence statuses its events state (event_typing.existence_status)
    for r in event_rows:
        res_id = r["resource_id"]
        idx = r.get("event_index", str(ev_count))
        ev_uri = RES[f"event/{res_id}_{idx}"]
        m_uri = RES[f"monument/{res_id}"]

        ev_name = r.get("event_name", "").strip() or "Historical event"
        ev_desc = r.get("event_description", "").strip()

        # Classify event: a class given in the row, else the rules in event_typing.py (one or two classes)
        given = [c.strip() for c in r.get("ontology_class", "").split("|") if c.strip()]
        ev_class_names = given or refine_damage(classify_event(ev_name, ev_desc), ev_name, ev_desc,
                                                res_id in rebuilt)
        status = existence_status(ev_name, ev_desc, tuple(ev_class_names), res_id in rebuilt)
        if status:
            statuses.setdefault(res_id, set()).add(status)
        g.add((ev_uri, RDF.type, CRM["E5_Event"]))
        for ev_class_name in ev_class_names:
            g.add((ev_uri, RDF.type, hg_class(ev_class_name)))
            if ev_class_name in ["RitualEvent", "Consecration", "Enshrinement"]:
                g.add((ev_uri, RDF.type, HG.RitualEvent))

        g.add((ev_uri, RDFS.label, Literal(ev_name, lang="en")))
        if ev_desc:
            g.add((ev_uri, DCTERMS.description, Literal(ev_desc, lang="en")))
            g.add((ev_uri, RDFS.comment, Literal(ev_desc, lang="en")))

        # Link Event <-> Monument
        g.add((ev_uri, CRM["P12_occurred_in_the_presence_of"], m_uri))
        g.add((m_uri, CRM["P12i_was_present_at"], ev_uri))
        # A destruction names what it destroyed (crm:P13_destroyed, required by 1.1.0): the monument whose record tells
        # it. event_typing.refine_damage keeps the class only where the prose says the whole structure was destroyed.
        if "DestructionEvent" in ev_class_names:
            g.add((ev_uri, CRM["P13_destroyed"], m_uri))
        # Historical events and destructions name the structure they concern with hg:architecturalStructures (a
        # subproperty of crm:P12, whose domain is exactly these two classes; competency question CQ4 reads it).
        if {"HistoricalEvent", "DestructionEvent"} & set(ev_class_names):
            g.add((ev_uri, HG.architecturalStructures, m_uri))
        # A ritual told in a structure's record took place in its presence (crm:P12): the structure participates in it
        # (hg:participatesInRitual, domain crm:E22, range hg:RitualEvent; competency question CQ2 reads it).
        if {"RitualEvent", "Consecration", "Enshrinement"} & set(ev_class_names):
            g.add((m_uri, HG.participatesInRitual, ev_uri))
        # Damage the structure survived (or was rebuilt after): the alteration altered the monument (crmsci:O18_altered,
        # as the ontology's demonstrator records the 2015 collapse of Kasthamandap). Damage to a part alters the whole.
        if "Alteration" in ev_class_names:
            g.add((ev_uri, CRMSCI["O18_altered"], m_uri))
        # A renovation, repair or rebuilding modified the monument (crm:P31_has_modified), unless its name names only a
        # movable object (event_typing.modifies_structure). The ontology's demonstrator records a rebuilding this way.
        if "Modification" in ev_class_names and modifies_structure(ev_name):
            g.add((ev_uri, CRM["P31_has_modified"], m_uri))
        # A production produced the monument (crm:P108_has_produced) only when its name says the monument itself was
        # built (event_typing.produces_monument); otherwise what it produced is not identified.
        if "Production" in ev_class_names and produces_monument(ev_name, monument_classes.get(res_id, ())):
            g.add((ev_uri, CRM["P108_has_produced"], m_uri))


        # Time-span: DANAM's event tables carry no dates, so only a CE year the event's own text states, as a calendar
        # year, with the phrase as written (event_dates.stated_year). Era years are never converted.
        year = stated_year(ev_name, ev_desc, ev_class_names)
        if year:
            y, phrase, approximate = year
            ts = RES[f"event/{res_id}_{idx}/time-span"]
            g.add((ev_uri, CRM["P4_has_time-span"], ts))
            g.add((ts, RDF.type, CRM["E52_Time-Span"]))
            g.add((ts, CRM["P82a_begin_of_the_begin"], Literal(f"{y:04d}-01-01T00:00:00", datatype=XSD.dateTime)))
            g.add((ts, CRM["P82b_end_of_the_end"], Literal(f"{y:04d}-12-31T23:59:59", datatype=XSD.dateTime)))
            g.add((ts, HG.recordedDate, Literal(phrase)))
            g.add((ts, HG.calendarSystem, common_era))  # the shapes require the calendar of a recorded date
            g.add((ts, HG.datePrecision, HG["DatePrecision#" + ("Circa" if approximate else "Year")]))

        # Staging columns (empty in DANAM's export; filled only by a reviewed extraction). HeritageGraph 1.1.0 makes an
        # undeclared hg: property a SHACL violation, so they are written, as in the staging table, with extension
        # properties (vocab/hgn.ttl).
        date_ce = r.get("date_bce_ce", "").strip()
        if date_ce:
            g.add((ev_uri, HGN.dateCE, Literal(date_ce)))

        period = r.get("period", "").strip()
        if period:
            g.add((ev_uri, HGN.historicalPeriod, Literal(period, lang="en")))

        era_year = r.get("year_ss_ns_vs", "").strip()
        if era_year:
            g.add((ev_uri, HGN.eraDate, Literal(era_year)))

        nep_month = r.get("nepali_month", "").strip()
        if nep_month:
            g.add((ev_uri, HGN.nepaliMonth, Literal(nep_month, lang="en")))

        paksha = r.get("paksha", "").strip()
        if paksha:
            g.add((ev_uri, HGN.paksha, Literal(paksha, lang="en")))

        tithi = r.get("tithi", "").strip()
        if tithi and tithi.isdigit():
            g.add((ev_uri, HGN.tithi, Literal(int(tithi), datatype=XSD.integer)))

        # Provenance
        sources = r.get("sources", "").strip()
        if sources:
            g.add((ev_uri, DCTERMS.source, Literal(sources)))
            g.add((ev_uri, PROV.hadPrimarySource, Literal(sources)))

        evidence = r.get("evidence_text", "").strip()
        if evidence:
            g.add((ev_uri, HGN.evidenceText, Literal(evidence, lang="en")))

        if res_id in page_of:
            g.add((ev_uri, HG.mentionedInSource, page_of[res_id]))
        g.add((ev_uri, PROV.wasGeneratedBy, activity_kg))

        ev_count += 1

    # Existence status: single-valued in 1.1.0 (two different values are inconsistent), so it is written only where the
    # events of a monument agree on one; a disagreement is reported and the status left out.
    for res_id, found in sorted(statuses.items()):
        if len(found) == 1:
            g.add((RES[f"monument/{res_id}"], HG.existenceStatus, HG[f"ExistenceStatus#{next(iter(found))}"]))
        else:
            print(f"[!] existence status left out, events disagree: {res_id} {sorted(found)}")

    print(f"[+] Loaded {ev_count} events into graph.")

    # ── 4. Objects ────────────────────────────────────────────────────────────
    print(f"[*] Reading objects from {objects_path}...")
    obj_count = 0
    # DANAM occasionally gives one object number to two different objects. Each row keeps its own node: a number used
    # by more than one row gets a suffix _1, _2 … (file order) in the node IRI; the identifier keeps the number as written.
    with open(objects_path, encoding="utf-8-sig") as f:
        number_rows = Counter(slugify(r["object_id"].strip()) for r in csv.DictReader(f)
                              if r["resource_id"] in active_mon_ids and r.get("object_id", "").strip())
    number_seen = Counter()
    with open(objects_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for r in reader:
            res_id = r["resource_id"]
            if res_id not in active_mon_ids:
                continue

            obj_id = r.get("object_id", "").strip() or f"{res_id}-obj-{obj_count}"
            obj_slug = slugify(obj_id)
            if number_rows[obj_slug] > 1:
                number_seen[obj_slug] += 1
                obj_slug = f"{obj_slug}_{number_seen[obj_slug]}"
            obj_uri = RES[f"object/{obj_slug}"]
            m_uri = RES[f"monument/{res_id}"]

            obj_name = r.get("object_name", "").strip() or "Sacred Object"
            obj_type = r.get("object_type", "").strip()

            # Classify object
            obj_class_name = r.get("ontology_class", "").strip() or classify_object(obj_name, obj_type)
            g.add((obj_uri, RDF.type, hg_class(obj_class_name)))
            g.add((obj_uri, RDF.type, CRM["E22_Human-Made_Object"]))
            if obj_class_name in ["Murti", "Paubha"]:
                g.add((obj_uri, RDF.type, HG.IconographicObject))
            elif obj_class_name == "ArchitecturalElement":
                g.add((obj_uri, RDF.type, PROV.Entity))

            g.add((obj_uri, RDFS.label, Literal(obj_name, lang="en")))
            if r.get("object_id", "").strip():  # only an identifier DANAM gives
                add_identifier(g, obj_uri, "danam-object", obj_id, HGN.DanamObjectNumber)

            if obj_type:
                g.add((obj_uri, HGN.objectType, Literal(obj_type, lang="en")))

            material = r.get("object_material", "").strip()
            if material:
                g.add((obj_uri, HGN.material, Literal(material, lang="en")))

            location = r.get("object_location", "").strip()
            if location:
                g.add((obj_uri, HGN.locationInStructure, Literal(location, lang="en")))

            date_ce = r.get("date_bce_ce", "").strip()
            if date_ce:
                g.add((obj_uri, HGN.dateCE, Literal(date_ce)))

            date_vs_ns = r.get("date_vs_ns", "").strip()
            if date_vs_ns:
                g.add((obj_uri, HGN.eraDate, Literal(date_vs_ns)))

            # Link Object <-> Monument: P46 (composition) only for architectural parts, as the ontology's shapes require;
            # other objects are housed in the monument (extension property).
            if obj_class_name == "ArchitecturalElement":
                g.add((obj_uri, CRM["P46i_forms_part_of"], m_uri))
                g.add((m_uri, CRM["P46_is_composed_of"], obj_uri))
            else:
                g.add((obj_uri, HGN.isObjectOf, m_uri))
                g.add((m_uri, HGN.containsObject, obj_uri))

            # Provenance
            if res_id in page_of:
                g.add((obj_uri, HG.mentionedInSource, page_of[res_id]))
            g.add((obj_uri, PROV.wasGeneratedBy, activity_kg))

            obj_count += 1

    print(f"[+] Loaded {obj_count} objects into graph.")

    split_labels(g)

    # ── Summary & Metadata Update ─────────────────────────────────────────────
    triple_count = len(g)
    g.add((dataset_uri, VOID.triples, Literal(triple_count, datatype=XSD.integer)))
    g.add((dataset_uri, VOID.entities, Literal(mon_count + ev_count + obj_count, datatype=XSD.integer)))

    stats = {
        "monuments": mon_count,
        "events": ev_count,
        "objects": obj_count,
        "places": len(places_cache),
        "deities": len(deities_cache),
        "triples": triple_count,
    }
    return g, stats


# ── Serializers & Main Runner ─────────────────────────────────────────────────
def export_kg(
    graph: Graph,
    outdir: str,
    formats: list[str] = ["turtle", "nt"],
) -> dict[str, str]:
    """Serialize the graph to specified formats in outdir."""
    os.makedirs(outdir, exist_ok=True)
    exported_files = {}

    format_mapping = {
        "turtle": ("heritage_graph.ttl", "turtle"),
        "ttl": ("heritage_graph.ttl", "turtle"),
        "nt": ("heritage_graph.nt", "nt"),
        "ntriples": ("heritage_graph.nt", "nt"),
        "jsonld": ("heritage_graph.jsonld", "json-ld"),
        "json-ld": ("heritage_graph.jsonld", "json-ld"),
        "xml": ("heritage_graph.rdf", "xml"),
    }

    for fmt in formats:
        fmt_key = fmt.lower().strip()
        if fmt_key not in format_mapping:
            print(f"[!] Warning: format '{fmt}' not recognized, skipping.")
            continue

        filename, rdflib_fmt = format_mapping[fmt_key]
        dest_path = os.path.join(outdir, filename)
        print(f"[*] Serializing graph to {dest_path} (format: {rdflib_fmt})...")
        graph.serialize(destination=dest_path, format=rdflib_fmt, encoding="utf-8")
        size_bytes = os.path.getsize(dest_path)
        print(f"[+] Wrote {dest_path} ({size_bytes / (1024 * 1024):.2f} MB)")
        exported_files[rdflib_fmt] = dest_path

    return exported_files


def main():
    parser = argparse.ArgumentParser(
        description="Build CAIR-Nepal HeritageGraph RDF & LOD Export",
        epilog="Examples:\n"
               "  python build_kg.py --dir staging --outdir lod_export\n"
               "  python build_kg.py --monuments staging/monuments.csv --events staging/events.csv --objects staging/objects.csv\n"
               "  python build_kg.py --sample 50 --formats turtle,nt,json-ld\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--dir", "--staging-dir", dest="input_dir", default=None,
                        help="Convenience parameter: base directory containing monuments.csv, events.csv, and objects.csv")
    parser.add_argument("--monuments", default=None, help="Path to monuments.csv")
    parser.add_argument("--events", default=None, help="Path to events.csv")
    parser.add_argument("--objects", default=None, help="Path to objects.csv")
    parser.add_argument("--outdir", default="lod_export", help="Output directory for RDF/LOD exports (default: 'lod_export')")
    parser.add_argument("--formats", default="turtle,nt", help="Comma-separated RDF formats: turtle, nt, json-ld (default: 'turtle,nt')")
    parser.add_argument("--sample", type=int, default=None, help="Process only first N monuments for testing/debugging")
    parser.add_argument("--release", default=None, help="Publish versioned release layout (e.g. v1.0.0, v1.1.0) and update latest/")
    parser.add_argument("--no-latest", action="store_true", help="When using --release, do not update latest/")
    args = parser.parse_args()

    # Intelligent path resolution
    base_dir = args.input_dir

    def resolve_path(cli_val, filename, default_candidates):
        if cli_val:
            return cli_val
        if base_dir:
            cand = os.path.join(base_dir, filename)
            if os.path.exists(cand):
                return cand
        for candidate in default_candidates:
            if os.path.exists(candidate):
                return candidate
        return default_candidates[0]

    monuments_path = resolve_path(args.monuments, "monuments.csv", [
        "staging/monuments.csv",
        "data_collection/data/exports/monuments.csv"
    ])
    events_path = resolve_path(args.events, "events.csv", [
        "staging/events.csv",
        "data_collection/data/exports/events.csv"
    ])
    objects_path = resolve_path(args.objects, "objects.csv", [
        "staging/objects.csv",
        "data_collection/data/exports/objects.csv"
    ])

    # Validation
    missing = []
    for label, path in [("Monuments CSV", monuments_path), ("Events CSV", events_path), ("Objects CSV", objects_path)]:
        if not os.path.exists(path):
            missing.append(f"  - {label}: '{path}'")

    if missing:
        print("[!] Error: Required input files not found:", file=sys.stderr)
        for m in missing:
            print(m, file=sys.stderr)
        print("    Please verify paths or specify --dir <directory> / --monuments / --events / --objects", file=sys.stderr)
        sys.exit(1)

    print(f"[*] Ingesting datasets:")
    print(f"    - Monuments: {monuments_path}")
    print(f"    - Events:    {events_path}")
    print(f"    - Objects:   {objects_path}")

    start_time = datetime.now()
    graph, stats = build_knowledge_graph(
        monuments_path=monuments_path,
        events_path=events_path,
        objects_path=objects_path,
        limit=args.sample,
    )

    fmt_list = [f.strip() for f in args.formats.split(",") if f.strip()]
    exported = export_kg(graph, args.outdir, fmt_list)

    if args.release:
        try:
            import publish_release
        except ImportError:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import publish_release
        publish_release.create_release(
            version=args.release,
            graph=graph,
            update_latest=not args.no_latest,
        )

    elapsed = (datetime.now() - start_time).total_seconds()
    print("\n" + "=" * 60)
    print(" CAIR-Nepal HeritageGraph RDF Knowledge Graph Generated")
    print("=" * 60)
    print(f" Monuments Ingested:    {stats['monuments']:,}")
    print(f" Historical Events:     {stats['events']:,}")
    print(f" Sacred Objects:        {stats['objects']:,}")
    print(f" Geographic Places:     {stats['places']:,}")
    print(f" Unique Deities:        {stats['deities']:,}")
    print(f" Total RDF Triples:     {stats['triples']:,}")
    print(f" Elapsed Time:          {elapsed:.2f} seconds")
    print(" Files Created:")
    for fmt_name, path in exported.items():
        print(f"   - [{fmt_name.upper()}] {path}")
    print("=" * 60)


if __name__ == "__main__":
    main()

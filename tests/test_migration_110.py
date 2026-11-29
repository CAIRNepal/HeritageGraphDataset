"""HeritageGraph 1.1.0 migration (docs/migration-1.1.0.md): one test per builder change."""
from rdflib import RDF, Literal, Namespace, URIRef

HG = Namespace("https://cair-nepal.org/heritagegraph/")
CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
GEOSPARQL = Namespace("http://www.opengis.net/ont/geosparql#")
RES = Namespace("https://data.cairnepal.org/heritage/resource/")
JOGESVARA = "0077a8d9-2e9d-4626-8dd0-04272b780ea9"  # Jogeśvara Mandira, SKH0510


def test_m1_point_is_p168_on_the_monuments_own_place(graph):
    assert not list(graph.triples((None, GEOSPARQL.asWKT, None)))
    assert not list(graph.triples((None, GEOSPARQL.hasGeometry, None)))
    m = RES["monument/" + JOGESVARA]
    site = RES[f"monument/{JOGESVARA}/place"]
    assert (m, CRM["P53_has_former_or_current_location"], site) in graph
    assert (site, RDF.type, CRM["E53_Place"]) in graph
    assert graph.value(site, HG.placeType) == Literal("site")
    wkt = graph.value(site, CRM["P168_place_is_defined_by"])
    assert wkt.datatype == GEOSPARQL.wktLiteral and str(wkt).startswith("POINT(85.")
    # the site falls within the monument's lowest administrative place (its current location)
    assert graph.value(site, CRM["P89_falls_within"]) == graph.value(m, CRM["P55_has_current_location"])
    points = list(graph.triples((None, CRM["P168_place_is_defined_by"], None)))
    assert len(points) == len({s for s, _, _ in points}) == len(set(graph.subjects(URIRef(
        "http://www.w3.org/2003/01/geo/wgs84_pos#lat"), None)))


def test_m2_chaitya_and_stupa_are_classes_not_style_values(graph):
    styles = {str(o) for o in graph.objects(None, HG.hasArchitecturalStyle)}
    assert styles == {str(HG) + f"ArchitecturalStyle#{v}" for v in ("Pagoda", "Shikhara", "Dome")}
    aat_chaitya = set(graph.subjects(CRM["P2_has_type"], URIRef("http://vocab.getty.edu/aat/300007562")))
    assert len(aat_chaitya) == 71
    assert all((m, RDF.type, HG.Chaitya) in graph and (m, RDF.type, HG.ReligiousStructure) in graph for m in aat_chaitya)


# ── M3: damage and destruction (event_typing.refine_damage), on sentences from DANAM event tables ─────────────────
M3_CASES = [  # (name, description, rebuilding recorded for the monument, classes after the rule)
    ("Collapse of the temple", "The three-tiered temple collapsed due to the lack of timely maintenance and was never "
     "rebuilt.", False, ("DestructionEvent",)),
    ("Destruction of the  pāṭī", "In the course of the widening of the road thepāṭīwas demolished. No historic materials "
     "are known to have survived.", False, ("DestructionEvent",)),
    # damage the structure survived
    ("Damage by earthquake", "The temple suffered severe cracks in the 2015 earthquake but did not collapse.", False,
     ("Alteration",)),
    ("Roof collapse", "The roof collapsed during the 2015 earthquakes.", False, ("Alteration",)),
    ("Destruction", "The upper floor of the building was destroyed in the 2015 earthquakes.", False, ("Alteration",)),
    ("Destruction by 1934 earthquakes", "The uppermost tier collapsed in the 1934 earthquakes while also damaging other "
     "parts of the temple.", False, ("Alteration",)),
    # a whole collapse, then rebuilt: alteration (plus the modification the name reports)
    ("Collapse During the Earthquakes and Reconstruction", "The temple collapsed during the earthquakes and it was "
     "reconstructed in the following year by Prime Minister Juddha Śamśera Rāṇā.", True, ("Alteration", "Modification")),
    ("Destruction", "The Vihāra completely collapsed in the 1934 earthquake. The Saṅgha members and the surrounding Jyāpu "
     "community renovated it.", False, ("Alteration",)),
    ("Collapse of the Phalcā", "The Phalcā collapsed in the 2015 earthquakes.", True, ("Alteration",)),
    # an earlier building, a plan, no natural cause
    ("Demolishing of previous temple", "The temple named “Ṅātāpula” was demolished to build a new “Ṅātāpola” temple.",
     False, ("HistoricalEvent",)),
    ("Dismantling of phalcā", "The Government of Nepal has proposed a plan to expand the main road in Bāḍegāũ, which will "
     "require the demolition of properties.", False, ("HistoricalEvent",)),
    ("Damage by Fire", "The temple caught on fire in 2009 CE (VS 2065) due to an electric short-circuit.", False,
     ("HistoricalEvent",)),
]


def test_m3_destruction_only_for_a_whole_structure_not_rebuilt():
    from event_typing import classify_event, refine_damage
    for name, desc, rebuilt, expected in M3_CASES:
        assert refine_damage(classify_event(name, desc), name, desc, rebuilt) == expected, name


def test_m3_rebuilding_and_its_negation():
    from event_typing import states_rebuilding
    assert states_rebuilding("Destruction by earthquake", "Thebahīcollapsed in the 1934 earthquake. Members ofsaṅgha"
                             "reconstructed it about four to five years later.")
    assert not states_rebuilding("Collapsed by the 1934 earthquakes", "The Temple collapsed in the 1934 earthquakes and "
                                 "was never rebuilt thereafter.")


def test_m3_other_classes_unchanged():
    from event_typing import refine_damage
    assert refine_damage(("Modification",), "Renovation", "The temple was renovated.", False) == ("Modification",)


def test_m3_builder_applies_the_damage_rule(graph):
    S18 = URIRef("http://www.cidoc-crm.org/extensions/crmsci/S18_Alteration")
    assert len(set(graph.subjects(RDF.type, CRM["E6_Destruction"]))) == 7
    assert len(set(graph.subjects(RDF.type, S18))) == 229
    assert not set(graph.subjects(RDF.type, CRM["E6_Destruction"])) & set(graph.subjects(RDF.type, S18))
    # 'The Temple collapsed completely … during the 2015 earthquakes'; event 2 of the same monument records the
    # rebuilding, so the collapse is an alteration
    ev = RES["event/017a4a8f-b183-4e57-9ff9-54ae1145378f_1"]
    assert (ev, RDF.type, S18) in graph and (ev, RDF.type, CRM["E6_Destruction"]) not in graph
    # 'The three-tiered temple collapsed … and was never rebuilt': a destruction
    destroyed = [e for e in graph.subjects(RDF.type, CRM["E6_Destruction"])
                 if "never rebuilt" in str(graph.value(e, URIRef("http://purl.org/dc/terms/description")))]
    assert len(destroyed) == 2


def test_m4_every_destruction_names_the_monument_it_destroyed(graph):
    destr = set(graph.subjects(RDF.type, CRM["E6_Destruction"]))
    assert destr
    for e in destr:
        assert list(graph.objects(e, CRM["P13_destroyed"])) == [graph.value(e, CRM["P12_occurred_in_the_presence_of"])]
        assert (graph.value(e, CRM["P13_destroyed"]), RDF.type, HG.ArchitecturalStructure) in graph
    assert set(graph.subjects(CRM["P13_destroyed"], None)) == destr


def test_m5_every_alteration_names_the_monument_it_altered(graph):
    CRMSCI = Namespace("http://www.cidoc-crm.org/extensions/crmsci/")
    alt = set(graph.subjects(RDF.type, CRMSCI.S18_Alteration))
    assert len(alt) == 229
    for e in alt:
        assert list(graph.objects(e, CRMSCI.O18_altered)) == [graph.value(e, CRM["P12_occurred_in_the_presence_of"])]
    assert set(graph.subjects(CRMSCI.O18_altered, None)) == alt


def test_m6_places_name_the_structures_located_in_them(graph):
    P53, P53i = CRM["P53_has_former_or_current_location"], CRM["P53i_is_former_or_current_location_of"]
    assert {(s, o) for s, o in graph.subject_objects(P53)} == {(s, o) for o, s in graph.subject_objects(P53i)}
    m = RES["monument/" + JOGESVARA]
    assert (graph.value(m, CRM["P55_has_current_location"]), P53i, m) in graph
    assert (RES[f"monument/{JOGESVARA}/place"], P53i, m) in graph


def test_m7_existence_status_reconstructed_or_destroyed_as_the_prose_says(graph):
    from collections import Counter
    st = Counter(str(o).split("#")[1] for o in graph.objects(None, HG.existenceStatus))
    assert st == {"Reconstructed": 38, "Destroyed": 4}
    assert max(Counter(graph.subjects(HG.existenceStatus, None)).values()) == 1  # single-valued in 1.1.0
    # every destroyed monument has the destruction that says so; no reconstructed one has a destruction
    for m in graph.subjects(HG.existenceStatus, HG["ExistenceStatus#Destroyed"]):
        assert (None, CRM["P13_destroyed"], m) in graph
    for m in graph.subjects(HG.existenceStatus, HG["ExistenceStatus#Reconstructed"]):
        assert (None, CRM["P13_destroyed"], m) not in graph


def test_m8_modifications_name_the_monument_unless_only_an_object_is_named(graph):
    from event_typing import modifies_structure
    mods = set(graph.subjects(RDF.type, CRM["E11_Modification"]))
    with_p31 = set(graph.subjects(CRM["P31_has_modified"], None))
    assert with_p31 <= mods and len(mods) == 1280 and len(mods - with_p31) == 38
    for e in with_p31:
        assert list(graph.objects(e, CRM["P31_has_modified"])) == [graph.value(e, CRM["P12_occurred_in_the_presence_of"])]
    assert not modifies_structure("Repair of the bell (LAL1050-008)")
    assert modifies_structure("Renovation of the temple and installation of new Sūrya statue")


def test_m9_source_route_mentioned_in_source_and_the_pages_own_data(graph):
    PROV = Namespace("http://www.w3.org/ns/prov#")
    page = URIRef("https://danam.cats.uni-heidelberg.de/report/" + JOGESVARA)
    danam = RES["agent/danam_heidelberg"]
    assert not list(graph.triples((None, PROV.wasDerivedFrom, None)))  # only beliefs use it in 1.1.0; DANAM has none
    assert (page, RDF.type, HG.DataSource) in graph
    assert str(graph.value(page, HG.sourceUrl)) == str(page)
    assert graph.value(page, HG.sourceCreator) == danam and (danam, RDF.type, CRM["E74_Group"]) in graph
    assert "SKH0510" in str(graph.value(page, HG.sourceCitation))
    cited = set(graph.objects(None, HG.mentionedInSource))
    assert cited == set(graph.subjects(RDF.type, HG.DataSource))


def test_m10_no_code_alias_for_a_code_two_records_share(graph):
    from rdflib import OWL
    assert not list(graph.triples((RES["monument/NWK0410"], OWL.sameAs, None)))
    aliases = list(graph.triples((None, OWL.sameAs, None)))
    assert len(aliases) == 2 * 1625  # 1,626 distinct codes; NWK0410 (on two records) gets no alias
    assert all(str(o).startswith(str(RES)) for _, _, o in aliases)  # no external owl:sameAs (1.1.0: skos:exactMatch)


# ── M11: event dates from the prose (event_dates.stated_year), on DANAM sentences ────────────────────────────────────
M11_CASES = [  # (name, description, classes, expected)
    ("Renovation of the Plinths", "The plinths of the temple were renovated in 1719 CE.", ("Modification",),
     (1719, "1719 CE", False)),
    ("Theft of toraṇas", "Two toraṇas were stolen sometime around 2006 CE (VS 2063).", ("HistoricalEvent",),
     (2006, "around 2006 CE", True)),
    # the year is the earthquake's, in a sentence without the renovation
    ("Renovation", "This pīṭha also sustained damage during the earthquake of 2015 CE (VS 2072). The reconstruction of "
     "the pīṭha was completed by the locals.", ("Modification",), None),
    # an era year is never converted; a range or a bound is not the event's year
    ("Reconstruction as a temple", "In NS 801, King Śrīnivāsa Malla reconstructed the shrine.", ("Modification",), None),
    ("Installation of the statue", "This statue was established by Amara Malla during his reign from 1529 to 1560 CE.",
     ("Production",), None),
    ("Construction", "The temple was built before 1403 CE.", ("Production",), None),
    ("Renovation", "The phalcā was renovated in 1957–58 CE.", ("Modification",), None),
    # two different years in the action's sentences: blank
    ("Renovation", "The temple was renovated in 1934 CE and renovated again in 1990 CE.", ("Modification",), None),
    # a year in a clause about another time, or in a sentence reporting a belief, or not about the named thing
    ("Renovation", "Following the earthquakes of 1934 CE, the Temple was renovated.", ("Modification",), None),
    ("Damaged in the 2015 earthquakes", "The temple was badly damaged by the 2015 earthquake and has not been renovated "
     "as of April 2022 CE.", ("Alteration",), None),
    ("Fixing protection iron grill", "To ensure the temple’s security, iron railings were installed around the precinct "
     "through public donations. A copperplate affixed during this work records the popular belief that … his son "
     "Varadeva established Padmanātha Lokeśvara there in Kaliyuga 500 CE (3601).", ("HistoricalEvent",), None),
    ("Reconstruction of the temple", "Following the 2015 earthquake, which damaged the temple, it was reconstructed in "
     "its original form in 2018 CE (VS 2075).", ("Modification",), (2018, "2018 CE", False)),
]


def test_m11_stated_year_only_when_the_events_own_text_gives_one_ce_year():
    from event_dates import stated_year
    for name, desc, classes, expected in M11_CASES:
        assert stated_year(name, desc, classes) == expected, desc


def test_m12_events_with_a_stated_ce_year_have_a_time_span(graph):
    from rdflib import XSD
    spans = list(graph.subject_objects(CRM["P4_has_time-span"]))
    assert len(spans) == len({e for e, _ in spans}) == 345
    for e, ts in spans:
        assert (ts, RDF.type, CRM["E52_Time-Span"]) in graph
        a, b = graph.value(ts, CRM["P82a_begin_of_the_begin"]), graph.value(ts, CRM["P82b_end_of_the_end"])
        assert a.datatype == b.datatype == XSD.dateTime and str(a)[:4] == str(b)[:4]
        assert str(graph.value(ts, HG.recordedDate)).endswith(("CE", "AD", "C.E.", "A.D."))
        assert graph.value(ts, HG.calendarSystem) == RES["calendar/common-era"]  # the shapes require it with a recorded date
    assert (RES["calendar/common-era"], RDF.type, HG.CalendarSystem) in graph
    # 'The plinths of the temple were renovated in 1719 CE.'
    hit = [ts for e, ts in spans if str(graph.value(ts, HG.recordedDate)) == "1719 CE"
           and "plinths" in str(graph.value(e, URIRef("http://purl.org/dc/terms/description")))]
    assert hit and str(graph.value(hit[0], CRM["P82a_begin_of_the_begin"])) == "1719-01-01T00:00:00"


M13_CASES = [  # (event name, monument classes, produced the monument)
    ("Initial construction", [], True),
    ("Construction of a new phalcā", ["Pati"], True),
    ("Temple and rest house construction", ["Temple"], True),
    ("Construction of the phalcā?", ["Pati"], False),
    ("Demolition of the phalcā and construction of a commercial building", ["Pati"], False),
    ("Construction of capāḥ in temple premises", ["Temple"], False),
    ("Construction of plinth of the temple", ["Temple"], False),
    ("Construction of a dharmadhātujinālaya caitya (object number KAT0430-005)", ["BuddhistMonument"], False),
    ("Construction of a temple", ["Pati"], False),
    ("Selection of stone for construction", [], False),
]


def test_m13_production_names_the_monument_only_when_it_was_built(graph):
    from event_typing import produces_monument
    for name, classes, expected in M13_CASES:
        assert produces_monument(name, classes) is expected, name
    prods = set(graph.subjects(RDF.type, CRM["E12_Production"]))
    produced = set(graph.subjects(CRM["P108_has_produced"], None))
    assert produced <= prods and len(produced) == 281
    for e in produced:
        assert list(graph.objects(e, CRM["P108_has_produced"])) == [graph.value(e, CRM["P12_occurred_in_the_presence_of"])]


def test_m14_historical_events_and_destructions_name_their_structure(graph):
    concerned = set(graph.subjects(HG.architecturalStructures, None))
    kinds = set(graph.subjects(RDF.type, HG.HistoricalEvent)) | set(graph.subjects(RDF.type, CRM["E6_Destruction"]))
    assert concerned == kinds and len(concerned) > 1000
    for e in concerned:
        assert graph.value(e, HG.architecturalStructures) == graph.value(e, CRM["P12_occurred_in_the_presence_of"])


def test_m15_release_statistics_count_point_places(graph):
    import publish_release
    st = publish_release.compute_graph_stats(graph)
    assert st["geometries"] == len(set(graph.subjects(CRM["P168_place_is_defined_by"], None))) > 1500


def test_m16_structures_participate_in_the_rituals_their_record_tells(graph):
    rituals = set(graph.subjects(RDF.type, HG.RitualEvent))
    links = list(graph.subject_objects(HG.participatesInRitual))
    assert {e for _, e in links} == rituals and len(links) == len(rituals)
    for m, e in links:
        assert (e, CRM["P12_occurred_in_the_presence_of"], m) in graph


def test_m17_filled_staging_columns_use_no_undeclared_hg_property(tmp_path):
    """DANAM's export leaves the date, evidence and object-detail columns empty; when a staging table fills them, the
    builder must still write no hg: property the ontology does not declare (a SHACL violation in 1.1.0)."""
    import csv, os, rdflib, build_kg
    from conftest import MONUMENTS
    from rdflib import OWL, RDFS as R
    mon = next(csv.DictReader(open(MONUMENTS, encoding="utf-8-sig")))
    with open(tmp_path / "monuments.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(mon)); w.writeheader(); w.writerow(mon)
    ev = {"resource_id": mon["resource_id"], "monument_name": mon["monument_name"], "event_index": "0",
          "event_name": "Renovation of the temple", "event_description": "The temple was renovated.",
          "date_bce_ce": "1689 CE", "period": "Malla", "year_ss_ns_vs": "NS 809", "nepali_month": "Māgha",
          "paksha": "Śukla", "tithi": "5", "sources": "Inscription", "ontology_class": "",
          "evidence_text": "The temple was renovated.", "extraction_method": "llm_from_description", "confidence": "high"}
    ob = {"resource_id": mon["resource_id"], "monument_name": mon["monument_name"], "object_index": "0",
          "object_id": "XXX0000-001", "object_name": "Stone lion", "object_type": "Stone lion", "object_material": "stone",
          "object_location": "north of the temple", "date_bce_ce": "1689 CE", "date_vs_ns": "NS 809",
          "ontology_class": "", "evidence_text": "", "extraction_method": "", "confidence": ""}
    for name, row in (("events.csv", ev), ("objects.csv", ob)):
        with open(tmp_path / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(row)); w.writeheader(); w.writerow(row)
    g, _ = build_kg.build_knowledge_graph(str(tmp_path / "monuments.csv"), str(tmp_path / "events.csv"),
                                          str(tmp_path / "objects.csv"))
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    declared = set(rdflib.Graph().parse(os.path.join(repo, "ontology", "HeritageGraph.ttl")).subjects())
    vocab = rdflib.Graph().parse(os.path.join(repo, "vocab", "hgn.ttl"))
    used_hg = {p for p in g.predicates() if str(p).startswith(str(HG))}
    assert used_hg and used_hg <= declared, sorted(used_hg - declared)
    hgn = {p for p in g.predicates() if str(p).startswith(build_kg.HGN_BASE)}
    assert {build_kg.HGN[t] for t in ("dateCE", "eraDate", "historicalPeriod", "nepaliMonth", "paksha", "tithi",
                                      "evidenceText", "objectType", "material", "locationInStructure")} <= hgn
    assert hgn <= set(vocab.subjects())
    assert not list(g.triples((None, CRM["P45_consists_of"], None)))  # P45 takes a material node, not text


def test_m18_rebuilding_read_from_the_record_and_from_two_losses():
    from event_typing import rebuilt_monuments, states_rebuilding
    monuments = {"a": {"monument_name": "Jāvalākhela Phalcā 2 (ca. 19th cent., rebuilt in 2020 CE)", "description_en": ""},
                 "b": {"monument_name": "Sālkha Phalcā", "description_en": "The Shankhapur Municipality has already decided "
                       "to reconstruct the Phalcā but the works are yet to be started."},
                 "c": {"monument_name": "Mūchẽ Āgama", "description_en": ""}}
    events = [{"resource_id": "c", "event_name": "Destruction in earthquake",
               "event_description": "The building collapsed in the 1934 CE earthquake."},
              {"resource_id": "c", "event_name": "Destruction in earthquake",
               "event_description": "The building collapsed in the 2015 CE earthquake."}]
    assert rebuilt_monuments(monuments, events) == {"a", "c"}
    assert not states_rebuilding("", "The municipality decided to reconstruct the phalcā.")

"""One test per sync item (docs/sync/SYNC_PLAN.md). Each failed on the builder before its change and passes after."""
from rdflib import RDF, Namespace, URIRef

HG = Namespace("https://cair-nepal.org/heritagegraph/")
CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
PROV = Namespace("http://www.w3.org/ns/prov#")
RES = Namespace("https://data.cairnepal.org/heritage/resource/")


def typed(g, cls):
    return set(g.subjects(RDF.type, cls))


def uses(g, prop):
    return sum(1 for _ in g.triples((None, prop, None)))


def test_a1_human_made_object_is_crm_e22(graph):
    assert not typed(graph, HG.HumanMadeObject)
    objects = {s for s in graph.subjects(CRM["P46i_forms_part_of"], None)}
    assert objects and objects <= typed(graph, CRM["E22_Human-Made_Object"])


def test_a2_production_is_crm_e12(graph):
    assert not typed(graph, HG.Production)
    assert len(typed(graph, CRM["E12_Production"])) == 981  # 1,808 at A2; F2 1,074 (renovations to crm:E11); F9 1,075; F10 981 (donations to crm:E8)


def test_a3_condition_assessment_is_crm_e14(graph):
    assert not typed(graph, HG.ConditionAssessment)
    assert len(typed(graph, CRM["E14_Condition_Assessment"])) == 1593  # 1,577 monument assessments + 16 events (15 before F2, 18 after F2)


def test_a4_place_is_crm_e53(graph):
    assert not typed(graph, HG.Place)
    places = set(graph.objects(None, CRM["P53_has_former_or_current_location"]))
    assert places and places <= typed(graph, CRM["E53_Place"])  # 1,021 at A4; the E8 hierarchy changes the count


def test_a5_destruction_is_crm_e6(graph):
    assert not typed(graph, HG.DestructionEvent)
    assert len(typed(graph, CRM["E6_Destruction"])) == 14  # 695 at A5; F2 265 (by the event name); M3 (1.1.0) 14


def test_a6_transfer_is_crm_e10(graph):
    assert not typed(graph, HG.TransferOfCustody)
    assert len(typed(graph, CRM["E10_Transfer_of_Custody"])) == 245  # 284 at A6; F2 272; F9 270; F10 245


def test_a7_current_location_is_crm_p55(graph):
    assert uses(graph, HG.hasCurrentLocation) == 0
    assert uses(graph, CRM["P55_has_current_location"]) == 1632  # 1,631 at A7; E8 adds the one record with only a province


def test_a8_condition_assessment_link_is_crm_p34i(graph):
    assert uses(graph, HG.hasConditionAssessment) == 0
    assert uses(graph, CRM["P34i_was_assessed_by"]) == 1577


def test_a9_event_links_are_crm_p12(graph):
    assert uses(graph, HG.hasEvent) == 0 and uses(graph, HG.isEventOf) == 0
    assert uses(graph, CRM["P12_occurred_in_the_presence_of"]) == 5098
    assert uses(graph, CRM["P12i_was_present_at"]) == 5098


def test_a10_condition_type_only_on_condition_state(graph):
    assert uses(graph, HG.conditionType) == 0
    for v in ("Good", "Damaged", "Ruined", "Restored"):
        assert not any(True for _ in graph.triples((None, None, HG[v])))
    assert uses(graph, HG.hasConditionType) > 0


def test_a11_sources_are_prov_entities(graph):
    sources = set(graph.objects(None, HG.mentionedInSource)) | set(graph.objects(None, PROV.used))
    assert sources and sources <= typed(graph, PROV.Entity)


def test_v0_extension_vocabulary_matches_builder_and_declares_used_terms(graph):
    import os, rdflib, build_kg
    from rdflib import OWL, RDF as R
    vocab = rdflib.Graph().parse(os.path.join(os.path.dirname(__file__), "..", "vocab", "hgn.ttl"))
    assert str(dict(vocab.namespaces())["hgn"]) == build_kg.HGN_BASE
    declared = set(vocab.subjects(R.type, None))
    used = {t for s, p, o in graph for t in (p, o) if str(t).startswith(build_kg.HGN_BASE)}
    assert used <= declared, sorted(used - declared)
    for t in declared - set(vocab.subjects(R.type, OWL.Ontology)):
        for p in (rdflib.RDFS.label, rdflib.RDFS.comment, rdflib.RDFS.isDefinedBy):
            assert vocab.value(t, p) is not None, (t, p)


HGN = Namespace("https://w3id.org/heritagegraph-nepal/vocab#")


def test_b1_p46_only_for_architectural_elements(graph):
    parts = set(graph.objects(None, CRM["P46_is_composed_of"]))
    assert parts and parts <= typed(graph, HG.ArchitecturalElement)
    assert uses(graph, HG.containsObject) == 0 and uses(graph, HG.isObjectOf) == 0
    # one link per object row (7,160); 7,155 before R1, when reused object numbers merged nodes
    assert uses(graph, CRM["P46_is_composed_of"]) + uses(graph, HGN.containsObject) == 7160
    assert uses(graph, HGN.isObjectOf) == uses(graph, HGN.containsObject)


def test_b2_one_ontology_style_aat_on_p2(graph):
    from collections import Counter
    styles = Counter(s for s, o in graph.subject_objects(HG.hasArchitecturalStyle))
    assert styles and max(styles.values()) == 1
    assert all(str(o).startswith(str(HG) + "ArchitecturalStyle#") for o in graph.objects(None, HG.hasArchitecturalStyle))
    aat = [o for o in graph.objects(None, CRM["P2_has_type"]) if str(o).startswith("http://vocab.getty.edu/aat/")]
    assert len(aat) == 606  # all AAT concepts DANAM lists (598 monuments, 8 with two)
    # first style DANAM lists is kept; the second goes in a note (DANAM lists Dome, then Shikhara)
    m = RES["monument/168523f7-0f40-477f-87d9-820220ea2723"]
    assert graph.value(m, HG.hasArchitecturalStyle) == HG["ArchitecturalStyle#Dome"]
    assert "Shikhara" in str(graph.value(m, CRM["P3_has_note"]))


def test_b3_existence_status_only_where_the_prose_states_it(graph):
    # 0 until the 1.1.0 migration (M7): Reconstructed / Destroyed only where an event says so (event_typing.py)
    assert uses(graph, HG.existenceStatus) == 36


def test_b4_one_condition_type_per_state_rest_in_note(graph):
    from collections import Counter
    per_state = Counter(s for s, _ in graph.subject_objects(HG.hasConditionType))
    assert per_state and max(per_state.values()) == 1
    m = RES["monument/00cf6d20-71a7-4382-9746-ac988a0bd323"]  # DANAM: Ruined|Damaged
    state = RES["condition_state/00cf6d20-71a7-4382-9746-ac988a0bd323"]
    assert graph.value(state, HG.hasConditionType) == HG["ConditionType#Ruined"]
    assert "Damaged" in str(graph.value(state, CRM["P3_has_note"]))
    assert {str(o) for o in graph.objects(m, HGN.conditionStatus)} == {"Ruined", "Damaged"}  # hg: until E9


def test_c1a_plain_string_label_and_tagged_pref_labels(graph):
    from rdflib import RDFS, SKOS, Literal
    labels = list(graph.subject_objects(RDFS.label))
    assert labels and all(l.language is None and l.datatype in (None, rdflib_xsd_string()) for _, l in labels)
    for s, l in labels[:2000]:
        assert Literal(str(l), lang="en") in set(graph.objects(s, SKOS.prefLabel))
    m = RES["monument/0077a8d9-2e9d-4626-8dd0-04272b780ea9"]
    assert Literal("जोगेश्वर मन्दिर", lang="ne") in set(graph.objects(m, SKOS.prefLabel))


def rdflib_xsd_string():
    from rdflib import XSD
    return XSD.string


def identifiers(graph, node, kind):
    return {str(graph.value(i, CRM["P190_has_symbolic_content"])) for i in graph.objects(node, CRM["P1_is_identified_by"])
            if (i, CRM["P2_has_type"], kind) in graph}


def test_c1b_identifiers_are_crm_e42(graph):
    from rdflib import DCTERMS
    assert uses(graph, DCTERMS.identifier) == 0
    m = RES["monument/0077a8d9-2e9d-4626-8dd0-04272b780ea9"]
    assert identifiers(graph, m, HGN.DanamResourceId) == {"0077a8d9-2e9d-4626-8dd0-04272b780ea9"}
    o = next(graph.subjects(HGN.isObjectOf, None))
    assert len(identifiers(graph, o, HGN.DanamObjectNumber)) == 1
    ids = set(graph.objects(None, CRM["P1_is_identified_by"]))
    assert ids <= typed(graph, CRM["E42_Identifier"])


def test_r1_reused_object_numbers_give_distinct_nodes(graph):
    from rdflib import RDFS
    nodes = [RES["object/kat1150-014_1"], RES["object/kat1150-014_2"]]
    assert not any(True for _ in graph.triples((RES["object/kat1150-014"], None, None)))
    assert {str(graph.value(n, RDFS.label)) for n in nodes} == {"Garuḍanārāyaṇa", "Gaṇeśa (B)"}
    for n in nodes:
        assert len(list(graph.objects(n, RDFS.label))) == 1
        assert identifiers(graph, n, HGN.DanamObjectNumber) == {"KAT1150-014"}


def test_e1_buddhist_monument_is_extension_class(graph):
    assert not typed(graph, HG.BuddhistMonument)
    assert len(typed(graph, HGN.BuddhistMonument)) == 215


def test_e2_main_deity_is_extension_property(graph):
    assert uses(graph, HG.hasMainDeity) == 0
    assert uses(graph, HGN.hasMainDeity) == 1049
    assert set(graph.objects(None, HGN.hasMainDeity)) <= typed(graph, HG.Deity)


def test_e3_danam_code_is_an_identifier(graph):
    assert uses(graph, HG.danamCode) == 0
    m = RES["monument/0077a8d9-2e9d-4626-8dd0-04272b780ea9"]
    assert len(identifiers(graph, m, HGN.DanamCode)) == 1
    codes = set(graph.subjects(CRM["P2_has_type"], HGN.DanamCode))
    assert sum(1 for c in codes for _ in graph.subjects(CRM["P1_is_identified_by"], c)) == 1627  # one code is shared by 2 monuments


def test_e4_no_pipeline_bookkeeping_on_events(graph):
    assert uses(graph, HG.eventIndex) == 0 and uses(graph, HG.extractionMethod) == 0


def test_e5_no_skill_property(graph):
    assert uses(graph, HG.skill) == 0


def test_e6_storeys_and_roofs_are_extension_properties(graph):
    assert uses(graph, HG.numStoreys) == 0 and uses(graph, HG.numRoofs) == 0
    assert uses(graph, HGN.numberOfStoreys) == 1495 and uses(graph, HGN.numberOfRoofs) == 1304


def test_e7_building_categories_are_e55_types(graph):
    from rdflib import RDFS, SKOS
    for p in (HG.roofType, HG.brickType, HG.monumentShape):
        assert uses(graph, p) == 0
    def in_scheme(scheme):
        return {c for c in graph.subjects(SKOS.inScheme, RES[f"scheme/{scheme}"])}
    assert (len(in_scheme("roof-type")), len(in_scheme("brick-type")), len(in_scheme("shape"))) == (10, 10, 5)
    assert all((c, RDF.type, CRM["E55_Type"]) in graph for c in in_scheme("brick-type"))
    m = RES["monument/1772bbc6-e73f-11e9-8bc4-0242ac130002"]  # 'kaccī apā (unbaked, sun-dried brick), mā apā (regular fired brick)'
    bricks = {str(graph.value(t, RDFS.label)) for t in graph.objects(m, CRM["P2_has_type"]) if t in in_scheme("brick-type")}
    assert bricks == {"kaccī apā (unbaked, sun-dried brick)", "mā apā (regular fired brick)"}


def test_e8_places_are_a_p89_hierarchy(graph):
    from rdflib import RDFS, Literal
    for p in (HG.province, HG.district, HG.municipality, HG.tola):
        assert uses(graph, p) == 0
    m = RES["monument/0077a8d9-2e9d-4626-8dd0-04272b780ea9"]  # 3 / Kathmandu / Shankharapur Municipality / Gũbāhāḥ
    chain, place = [], graph.value(m, CRM["P55_has_current_location"])
    while place is not None:
        chain.append((str(graph.value(place, HG.placeType)), str(graph.value(place, RDFS.label))))
        place = graph.value(place, CRM["P89_falls_within"])
    import unicodedata
    chain = [(lvl, unicodedata.normalize("NFC", name)) for lvl, name in chain]
    assert chain == [("tola", unicodedata.normalize("NFC", "Gũbāhāḥ")), ("municipality", "Shankharapur Municipality"), ("district", "Kathmandu"), ("province", "Province 3")]
    places = typed(graph, CRM["E53_Place"])
    assert all(len(list(graph.objects(p, HG.placeType))) == 1 for p in places)


def test_e9_condition_text_and_threats_are_extension_properties(graph):
    assert uses(graph, HG.conditionStatus) == 0 and uses(graph, HG.identifiedThreats) == 0
    assert uses(graph, HGN.conditionStatus) == 1659 and uses(graph, HGN.identifiedThreats) == 572


def test_s1_release_statistics_follow_changed_terms(graph):
    import publish_release
    st = publish_release.compute_graph_stats(graph)
    flat = {k: v for d in st.values() if isinstance(d, dict) for k, v in d.items()}
    assert flat["Production"] == 981 and flat["DestructionEvent"] == 14 and flat["TransferOfCustody"] == 245  # after F2, F9, F10, M3
    assert flat["Alteration"] == 222  # M3 (1.1.0): damage survived, or rebuilt after collapse, with a natural cause
    assert flat["Acquisition"] == 750 and flat["Formation"] == 34
    assert flat["Modification"] == 1280
    assert flat["HumanMadeObject"] > 3700


TRADITIONS = {"Buddhist": "Buddhist", "Shaiva": "Shaiva", "Shakta": "Shakta", "Hindu-Buddhist": "HinduBuddhist", "Hindu": "Hindu",
              "Vaishnava": "Vaishnava", "Sikh": "Sikh", "Folk": "Folk", "Shamanistic": "Shamanistic"}


def test_b5_religious_traditions_are_concepts(graph):
    from rdflib import Literal, URIRef
    values = set(graph.objects(None, HG.hasReligiousTradition))
    assert values and all(isinstance(v, URIRef) for v in values)
    assert values <= typed(graph, HG.ReligiousTradition)
    assert values <= {HGN["tradition-" + t] for t in TRADITIONS.values()}
    assert not any("Unspecified" in str(v) for v in values)


def test_b5_unspecified_gives_no_tradition_and_combinations_keep_the_rest(graph):
    def trad(rid):
        return {str(v).rsplit("-", 1)[-1] for v in graph.objects(RES["monument/" + rid], HG.hasReligiousTradition)}
    assert trad("00fd72ab-5246-418e-b001-825a2f227a57") == set()                        # "Unspecified"
    assert trad("1d95833c-6cbe-4f96-be3c-fad253fe5f27") == {"Hindu"}                    # "Hindu, Unspecified"
    assert trad("a12441fe-e7f9-11e9-b125-0242ac130002") == {"HinduBuddhist", "Buddhist"}  # "Hindu-Buddhist, Buddhist"

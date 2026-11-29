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

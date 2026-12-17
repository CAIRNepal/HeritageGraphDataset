# HeritageGraph Türkiye

A knowledge graph of the cultural heritage of Türkiye, mapped to the
[CAIR-Nepal HeritageGraph ontology](https://cair-nepal.org/heritagegraph/) 1.1.0 (CIDOC-CRM) from ten open
sources. Release **v1.0.0**: 118,702 records, 3,171,406 quads, harvested on 2026-12-15.

The pipeline that builds it (harvest, mapping, linking, SHACL validation, packaging) lives in
[CAIRNepal/heritagegraphontology, `heritagegraph-turkey/`](https://github.com/CAIRNepal/heritagegraphontology/tree/main/heritagegraph-turkey).

## Files

```text
turkey/
├── latest/                 no data: release.json points to the most recent release's files
└── releases/v1.0.0/
    ├── graphs/<name>.nq.gz one gzipped N-Quads file per named graph
    ├── graphs/<name>.ttl.gz the same graph as gzipped Turtle
    ├── provenance/<source>/<date>/manifest.json   URL, retrieval time, HTTP status, SHA-256 of each harvested file
    ├── sources.yaml        sources, licences and namespaces the release was built with
    ├── metadata.json       schema.org / DCAT description, one distribution per graph with its licence
    └── checksums.sha256    shasum -a 256 -c checksums.sha256
```

Each graph is given in two forms holding the same triples (both were read back and compared triple by
triple). N-Quads keeps each graph's name, so the files can be loaded together into one store (Oxigraph,
Fuseki, GraphDB) and still be queried or dropped one source at a time. Turtle is easier to read and is
accepted by more tools, but has no graph names: the name of each file's graph is in `metadata.json` and
`latest/release.json`. Graph names are `https://cair-nepal.org/heritagegraph/imported/tr/<name>`.
Gzipped, the N-Quads take 24 MB and the Turtle 12 MB; uncompressed, the graph is about 400 MB.

`latest/` holds no copy of the data. The graphs are gzipped, and git cannot store a new version of them as
a small change, so a copy there would add every release's size to the repository a second time.

## Graphs, sources and licences

| Graph | Records | Source | Licence of the graph |
|---|---:|---|---|
| `ibb-envanter` | 35,897 | [İstanbul cultural property inventory](https://data.ibb.gov.tr/dataset/istanbul-kultur-varliklari-envanteri) (İBB) | CC BY 4.0 |
| `ibb-koruma-projeler` | 345 | [İBB conservation projects](https://data.ibb.gov.tr) (five lists) | CC BY 4.0 |
| `ibb-muzeler` | 48 | [İBB museums](https://data.ibb.gov.tr/dataset/ibb-muzeleri-lokasyon-calisma-gun-ve-saatleri) | CC BY 4.0 |
| `izmir-cbs` | 489 | [İzmir historic buildings, water structures, bazaars and hans, ancient city, monuments, museums](https://acikveri.bizizmir.com/dataset/tarihi-yapilar-konum-verisi) | CC BY 4.0 |
| `konya` | 268 | [Konya Büyükşehir Belediyesi open data](https://acikveri.konya.bel.tr) | CC BY 4.0 |
| `gaziantep` | 418 | [Gaziantep protected areas and historic places](https://acikveri.gaziantep.bel.tr/dataset/sit-alanlari) | CC BY 4.0 |
| `trabzon` | 19 | [Trabzon museums and baths](https://acikveri.trabzon.bel.tr) | CC BY 4.0 |
| `wikidata` | 42,161 | [Wikidata](https://www.wikidata.org/) heritage items in Türkiye | CC BY 4.0 (source CC0) |
| `wikidata-places` | 1,964 | Wikidata administrative places | CC BY 4.0 (source CC0) |
| `europeana` | 2,931 | [Europeana](https://www.europeana.eu/) records from Türkiye, metadata only | CC BY 4.0 (source CC0) |
| `kahvetabela` | 32,483 | [Kahve Tabela atlas](https://doi.org/10.5281/zenodo.21532565) | **ODbL 1.0** |
| `kahvetabela-gi` | 1,679 | TÜRKPATENT geographical indications, via Kahve Tabela | **ODbL 1.0** |
| `links-kahvetabela` | – | Kahve Tabela → Wikidata `skos:exactMatch`, from the atlas's own ids | **ODbL 1.0** |
| `links` | – | municipal → Wikidata `skos:closeMatch` candidates, il/ilçe → Wikidata `skos:exactMatch` | CC BY 4.0 |
| `places` | – | shared administrative places (il, ilçe, mahalle) and calendars | CC BY 4.0 |

ODbL is share-alike: a database derived from the three Kahve Tabela graphs must be offered under ODbL.
Leave those files out for a CC BY-only use. Each graph also states its licence, title and sources about
itself (`dcterms:license`, `dcterms:source` on the graph IRI). Each record points to the harvested file it
came from (`hg:mentionedInSource`), an `hg:DataSource` carrying that file's URL, SHA-256, retrieval time,
publisher and licence.

## Model in brief

- Structures: `hg:ArchitecturalStructure`, `hg:ReligiousStructure`, `hg:WaterStructure`. Sites:
  `crm:E53_Place` with `hg:placeType`. Museums: `crm:E74_Group`. Objects: `crm:E22_Human-Made_Object`.
  Conservation projects: `crm:E7_Activity`. Geographical indications: `crm:E99_Product_Type`.
- Dates keep the source's text in `hg:recordedDate` with its `hg:calendarSystem` (Gregorian, Julian, Hijri,
  Rumi), and Gregorian bounds in `crm:P82a`/`P82b` when the text parses.
- Condition (Wikidata P5816) uses HeritageGraph's pattern: `crm:P34i_was_assessed_by` →
  `crm:E14_Condition_Assessment` → `crm:P35_has_identified` → `crm:E3_Condition_State` →
  `hg:hasConditionType` (29,835 Good, 245 Ruined, 37 Restored, 15 Damaged).
- No blank nodes. Links between sources use SKOS, never `owl:sameAs`.

## Validation

SHACL against the HeritageGraph 1.1.0 shapes, with RDFS inference, on a sample of up to 1,500 records per
graph together with every node they reach: 0 violations in every graph.

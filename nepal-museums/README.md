# HeritageGraph Nepal Museum Objects

Objects from Nepal in four museums in the United States, mapped to the [HeritageGraph ontology](https://w3id.org/heritagegraph/)
2.0.0 (CIDOC-CRM). Release **v1.0.0**: 843 records, 26,013 quads. The layout and conventions are those of
[`turkey/`](../turkey/README.md).

| Graph | Museum | Records |
|---|---|---|
| `smithsonian-nmnh` | National Museum of Natural History, Smithsonian Institution | 420 |
| `met` | The Metropolitan Museum of Art | 264 |
| `cleveland` | Cleveland Museum of Art | 81 |
| `aic` | Art Institute of Chicago | 78 |

Graph names: `https://w3id.org/heritagegraph/imported/np/<graph>`. Record IRIs: `https://w3id.org/heritagegraph/np/<graph>/<id>`.

## Source and licence

CC0 1.0, as the museums' own data. The Met's records come from its open-access file. The other three were collected from the
museums' open data by the [Nepal Heritage Catalogue](https://github.com/prazg/Nepal_Heritage_Catalogue); the manifests in
`provenance/` give the exact version. Every record cites the museum's page for the object.

## Model in brief

- A record is a `crm:E22_Human-Made_Object`, typed with the museum's own object name, with its accession number and current keeper.
- The museum's date is kept as written in `hg:recordedDate`. 392 of 423 dated records also have Common Era bounds; the rest
  are worded too loosely to convert.
- Place of making is given only where the museum names one place in Nepal without doubt (356 records). Otherwise the museum's wording is a note.
- The Smithsonian's dates and places mostly say when and where an object was collected, not made. They are notes, not production facts.

## Left out

- 378 pages and covers of one Cleveland manuscript (1938.301), which is a single record here.
- 22 natural specimens, 20 modern photographs or prints, 9 objects whose link to Nepal is only a mention in the notes, and 9 from elsewhere.
- 6 objects at the Art Institute of Chicago with a recorded return claim, until it is decided how to describe the claims.
- The museums' credit lines, which often name private donors. Each museum's page gives them.

## Validation

SHACL against the HeritageGraph 2.0.0 shapes and the domain shapes of the
[HeritageGraph skills](https://github.com/CAIRNepal/hg-skill), with RDFS inference: all 843 records, 0 violations and 0 warnings. HermiT finds the ontology
together with a sample of 300 records consistent.

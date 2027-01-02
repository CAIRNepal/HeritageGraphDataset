# HeritageGraph Nepal Heritage

Nepal's living heritage, places, inscriptions, archives, museum objects and references, mapped to the [HeritageGraph ontology](https://w3id.org/heritagegraph/) 2.0.0 (CIDOC-CRM). Release **v1.0.0**: 49 named graphs, 314,326 quads. The layout is that of [`turkey/`](../turkey/README.md).

| Group | Graphs | Content | Quads |
|---|---|---|---|
| Living heritage | 8 | 847 sourced statements | 18,940 |
| Inscriptions and archives | 6 | 522 sourced statements and 613 records | 20,034 |
| Museum objects | 8 | 118 records | 4,430 |
| References | 14 | 5,021 records | 109,675 |
| Places and monuments | 9 | 10,958 records | 160,406 |
| Photographs and scans | 4 | 29 photographs, 7 scans, 11 category links | 841 |
| **Total** | **49** | | **314,326** |

Graph names: `https://w3id.org/heritagegraph/imported/np/<graph>`. The files are `releases/v1.0.0/graphs/<graph>.nq.gz` (N-Quads) and `.ttl.gz` (Turtle).

## Sources and licences

Each graph has one licence, so share-alike data (CC BY-SA, ODbL) can be used or left out separately. In the reference graphs the licence covers the citation facts only; each document keeps its own licence, given on its record.

### Living heritage

| Graph | Source | Licence | Quads |
|---|---|---|---|
| `kumari` | Kumari tenures and offices, from published studies and newspaper reports | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2,858 |
| `guthi` | Guthis and their duties, from published studies and newspaper reports | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 1,549 |
| `guthi-cases` | Guthi cases, from Documenta Nepalica editions (Heidelberg Academy of Sciences and Humanities) and the Regmi Research Series | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 1,551 |
| `guthi-groups` | Source rows that describe several guthis together | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 128 |
| `guthi-law` | Timeline of guthi law, from published laws and studies | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 923 |
| `endowments` | Endowments described in the Regmi Research Series | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2,709 |
| `festivals` | Festivals, roles and dated events, from published studies and newspaper reports | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 4,641 |
| `syncretism` | Shared or disputed worship, from published studies | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 4,581 |

### Inscriptions and archives

| Graph | Source | Licence | Quads |
|---|---|---|---|
| `inscriptions` | Inscriptions, from openly licensed tables | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 1,263 |
| `inscriptions-by-sa` | Inscriptions, from share-alike sources | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 8,914 |
| `siddham-epidoc` | Siddham project, inscriptions of Nepal (ed. D. Balogh), Zenodo | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 3,122 |
| `nepal-inscriptions-index` | Nepal inscriptions index by A. Bollard and S. Biondo, Zenodo | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2,636 |
| `inscription-books` | References to books of inscriptions | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 67 |
| `smithsonian-archives` | Film, photograph and sound collections, Smithsonian Institution | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 4,032 |

### Museum objects

| Graph | Source | Licence | Quads |
|---|---|---|---|
| `rijksmuseum` | Rijksmuseum | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 1,019 |
| `mia` | Minneapolis Institute of Art | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 595 |
| `joconde` | French museums, Joconde database, Ministère de la Culture | [Licence Ouverte 2.0 (Etalab)](https://www.etalab.gouv.fr/licence-ouverte-open-licence) | 1,567 |
| `wikidata-museums` | Museum objects described in Wikidata | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 288 |
| `smithsonian-nmaa` | Smithsonian National Museum of Asian Art | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 106 |
| `smithsonian-nmaa-archives` | Archives of the National Museum of Asian Art | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 153 |
| `smithsonian-hsfa` | Smithsonian Human Studies Film Archives | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 253 |
| `smithsonian-folklife` | Ralph Rinzler Folklife Archives | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 449 |

### References

| Graph | Source | Licence | Quads |
|---|---|---|---|
| `nepjol-other` | Articles in Nepal Journals Online with an open licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 295 |
| `open-articles` | Open-access articles | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 237 |
| `open-books` | Open-access book | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 46 |
| `newar-wikisource` | Newar Wikisource | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 1,145 |
| `crossref-works` | Works registered with Crossref | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 442 |
| `bibliography` | Bibliography of studies on Nepal's heritage | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 56,156 |
| `rindfleisch` | Deeds and documents, Heidelberg University Library catalogue | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 26,507 |
| `heidelberg-share-alike` | Heidelberg publications under a share-alike licence | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 9,224 |
| `heidelberg-citations` | Heidelberg publications, citations | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 4,300 |
| `documenta-nepalica` | Documenta Nepalica, Heidelberg Academy of Sciences and Humanities | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 4,979 |
| `cited-regmi` | Documents cited in the Regmi Research Series | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 2,614 |
| `cited-open-books` | Documents cited in open-access books of Heidelberg University Publishing | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 2,040 |
| `old-books` | Books on Nepal printed before 1929 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 912 |
| `zenodo` | Deposits on Zenodo | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 778 |

### Places and monuments

| Graph | Source | Licence | Quads |
|---|---|---|---|
| `osm` | OpenStreetMap, places of worship | [ODbL 1.0, © OpenStreetMap contributors](https://opendatacommons.org/licenses/odbl/1-0/) | 122,520 |
| `nlh-osm` | OpenStreetMap, water places and historic places, collected by Nepal Living Heritage | [ODbL 1.0, © OpenStreetMap contributors](https://opendatacommons.org/licenses/odbl/1-0/) | 9,466 |
| `wlm` | Lists of monuments in Nepal, English Wikipedia | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 13,603 |
| `nlh-monument-lists` | Kinds given to entries of the monument lists, Nepal Living Heritage | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 7,967 |
| `guthi-sansthan` | List of guthis of the Guthi Sansthan, Newar Wikipedia | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 2,877 |
| `nlh-wikidata` | Wikidata, collected by Nepal Living Heritage | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 2,317 |
| `nlh-unesco` | UNESCO World Heritage Centre open data | [CC BY-SA 3.0 IGO](https://creativecommons.org/licenses/by-sa/3.0/igo/) | 89 |
| `nlh` | Curated tables of Nepal Living Heritage | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 1,256 |
| `wikipedia-links` | Wikipedia articles about recorded places | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 311 |

### Photographs and scans

| Graph | Source | Licence | Quads |
|---|---|---|---|
| `commons-inscription-photos` | Photographs of inscriptions, Wikimedia Commons; licence and author on each record | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 617 |
| `newar-manuscript-scans` | Scans of Newar manuscripts, Wikimedia Commons | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 166 |
| `commons-categories-wikipedia` | Wikimedia Commons categories, through Wikipedia | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | 38 |
| `commons-categories-osm` | Wikimedia Commons categories, through OpenStreetMap | [ODbL 1.0, © OpenStreetMap contributors](https://opendatacommons.org/licenses/odbl/1-0/) | 20 |

## Mapping pipeline

Two routes lead to the same ontology and the same checks.

**Small, detailed tables** (living heritage and the two inscription tables) go through the four steps of the
[HeritageGraph skills](https://github.com/CAIRNepal/hg-skill):

1. **Ingest and extract.** Each row of a sourced table becomes records plus one assertion per source statement. A script per table replaces the language-model step, so the same table always gives the same graph.
2. **Resolve entities.** The same work, place or deity gets one identifier across the graphs. Uncertain matches are not merged.
3. **Map to RDF** with ontology 2.0.0.
4. **Validate** with SHACL.

**Large collections** (all other graphs) use one transform script per source: read the harvested file, keep its wording, build
stable record IRIs, write one named graph per source and licence, then compare every record with the source table and validate.

Dates keep the source's wording and calendar. Common Era bounds are added only where the era is stated. Sources that disagree are
kept side by side. After the build, an independent review compares samples with the sources, and its findings are corrected.

## Left out

- Documents about children.
- Sources whose holders have not given permission, among them the National Archives, the National Library, NepJOL records without an open licence, the Law Commission, the British Library, Internet Archive items, full editions of documents that name private people, and Supreme Court judgments.
- Names of private people. Managers, priests, donors and holders in deeds of the 18th century and later are "name withheld", with their office.
- Rows with low confidence, or known only from a search summary.
- Family shrines, small or unguarded shrines, statues, caves and archaeological sites, to protect them. The lists they come from are public, so a comparison can show that an entry is missing.
- Places without a name.

## Validation

SHACL against the HeritageGraph 2.0.0 shapes: every graph conforms, 0 violations. `checksums.sha256` covers every file of the release.

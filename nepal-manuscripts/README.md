# HeritageGraph Nepal Manuscripts

Manuscripts of Nepal, mapped to the [HeritageGraph ontology](https://w3id.org/heritagegraph/) 2.0.0 (CIDOC-CRM) from the
descriptive catalogue of the Nepalese-German Manuscript Cataloguing Project (NGMCP), University of Hamburg. Release
**v1.0.0**: 15,832 records, 709,989 quads, harvested on 2026-12-26. The layout and conventions are those of
[`turkey/`](../turkey/README.md).

## Files

```text
nepal-manuscripts/
├── latest/                 no data: release.json points to the most recent release's files
└── releases/v1.0.0/
    ├── graphs/ngmcp.nq.gz  gzipped N-Quads (keeps the graph name)
    ├── graphs/ngmcp.ttl.gz the same graph as gzipped Turtle
    ├── provenance/ngmcp/2026-12-26/manifest.json   URL, retrieval time, HTTP status, SHA-256 of the harvested file
    ├── sources.yaml        source, licence and namespaces
    ├── metadata.json       schema.org description
    └── checksums.sha256    shasum -a 256 -c checksums.sha256
```

Graph name: `https://w3id.org/heritagegraph/imported/np/ngmcp`. Record IRIs: `https://w3id.org/heritagegraph/np/ngmcp/<page>`.

## Source and licence

"WWW-Archiv-Backup", University of Hamburg, [doi:10.25592/uhhfdm.22318](https://doi.org/10.25592/uhhfdm.22318), file
`ngmcp.zip`: the archived pages of the project's wiki. CC BY 4.0, as declared for the deposit; this dataset has the same
licence. Attribution: NGMCP, University of Hamburg. The wiki itself is offline, so records cite the DOI and the
page's file name in the archive.

Each record points (`hg:mentionedInSource`) to its own catalogue entry, whose `hg:sourceCitation` gives the title, the
microfilm reel number, the accession number and the cataloguer's initials, and to the harvested file.

## Model in brief

- A record is a `crm:E22_Human-Made_Object` typed (`crm:P2_has_type`) as manuscript (15,812), printed book (11) or
  lithograph (9). The ontology has no manuscript class. Script, folding-book format and the catalogue's subjects are also types.
- Reel (15,830), accession (15,650) and NGMCP inventory numbers: `crm:P1_is_identified_by`, each typed by its scheme.
- Language: `schema:inLanguage`. Material: `crm:P45_consists_of`, palm leaf or paper. Holding library: `crm:P50_has_current_keeper`.
- Copying: `crm:P108i_was_produced_by`, with the scribe (2,375), the place (974) and the date (4,578).
- Author of the text, king, donor, folios, size, state and colophon are notes (`crm:P3_has_note`) in the catalogue's words.

## Dates

The date is kept as written in `hg:recordedDate`, with its calendar. 3,468 of the 4,578 also have Common Era bounds
(`crm:P82a`, `crm:P82b`). A year of a South Asian era covers parts of two CE years, so the bounds span both: NS 821 is
1 October 1700 to 30 November 1701. The windows are those of the
[HeritageGraph skills](https://github.com/CAIRNepal/hg-skill). The other 1,110 have no bounds: the era is not stated (578), two statements disagree (213), the
reading is doubtful or restored (188), the era is Lakṣmaṇa Saṃvat, whose epoch is disputed (99), the year is not plausible in
its era (16), several years are given (14), or the year is later than the microfilm (2).

## Limits

- **A record is a catalogue entry, not always one manuscript.** 478 reel numbers are shared by several entries, mostly
  different texts in one manuscript, and some manuscripts were filmed twice. Nothing is merged, so do not cite 15,832 as a
  number of manuscripts.
- Scribes are not matched between entries: the same name in two records is two nodes. Places of copying are shared by
  spelling only, and are not identified with modern places.
- "Current keeper" is the library named in the catalogue. Where the place of deposit is not a public library, the record
  says so without the holder's name.
- Openings and endings of the texts are in the source but not here.

## Validation

SHACL against the HeritageGraph 2.0.0 shapes and the domain shapes of the HeritageGraph skills, with RDFS inference: all 15,832 records with every node they reach, 0 violations and 0 warnings. HermiT finds the ontology together with a
sample of 150 records consistent.

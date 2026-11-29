# Migration of HeritageGraph-Nepal to HeritageGraph ontology 1.1.0

The DANAM knowledge graph was rebuilt against **HeritageGraph 1.1.0** and evaluated with the ontology's own shapes,
reasoner check and competency questions, the work the ontology paper lists as future work ("rebuilding the DANAM
knowledge graph against this release and evaluating it with the same shapes and questions").

- **Ontology source.** `CAIRNepal/heritagegraphontology`, `main` at commit `0dcefee0968f26a2bf771e6a8f34f0e915eded14`
  (merge of pull request #28 from `fix/ontology-v1.1.0`). There is no `v1.1.0` tag yet. Files and SHA-256:
  [`ontology/SOURCE.md`](../ontology/SOURCE.md). The ontology files were copied unchanged and are never edited here.
- **No release was published.** `releases/` and `latest/` are unchanged; the build is the candidate for dataset release
  v1.1.0 ([RELEASES.md](../RELEASES.md) §2a).
- **Every number below comes from a run made for this report**; the command and the file it read are given with it.
  The graphs measured are:

| name | what | triples (lines of the N-Triples file) |
|---|---|---:|
| *stale* | `build/kg/heritage_graph.nt` (untracked, 1 November 2026; the graph the task's baseline of 9,701 refers to) | 224,853 |
| *before* | `python build_kg.py --dir staging` before this migration (`main`, `6c2ccf5`; built at a later local commit whose builder and inputs are identical) | 229,142 |
| *after* | `python build_kg.py --dir staging` at commit `c64f25a`, the builder after this migration | 251,319 |

SHACL, HermiT and the competency questions were run on the *after* graph with `vocab/hgn.ttl` (and, for HermiT and the
competency questions, `ontology/HeritageGraph.ttl`) loaded alongside, as stated in each section.

## 1. Results before and after

| check | *stale* | *before* | *after* | command |
|---|---:|---:|---:|---|
| Triples | 224,853 | 229,142 | 251,319 | `wc -l heritage_graph.nt` |
| SHACL results, 1.1.0 shapes | 9,701 | 265 | **0** | §3 |
| … of which violations / warnings | 9,701 / 0 | 265 / 0 | 0 / 0 | §3 |
| Conforms (`--allow-warnings`) | no | no | **yes** (also without `--allow-warnings`) | §3 |
| Undeclared `hg:` / `hgn:` terms | 0 | 0 | 0 | `tools/sync/check_alignment.py --graph <graph> --skip-shacl` |
| HermiT, core (graph + ontology + `vocab/hgn.ttl`) | — | — | **consistent** (27 s) | `tools/sync/hermit_check.sh <graph>` |
| HermiT, extended (+ CRM-PROV bridge, PROV-O, CIDOC-CRM 7.1.3, CRMinf, CRMsci) | — | — | **consistent** (23 min) | `tools/sync/hermit_check.sh <graph> <imports>` |
| Competency questions answered | 1 of 32 | 2 of 32 | **6 of 32** | `tools/sync/run_cqs.py --graph <graph>` |
| … Structural (CQ1-6) | 1 of 6 | 1 of 6 | 5 of 6 | |
| … Ritual/Festival (CQ7-18) | 0 of 12 | 0 of 12 | 0 of 12 | |
| … Institutional/Syncretic (CQ19-25) | 0 of 7 | 1 of 7 | 1 of 7 | |
| … Living Goddess (CQ26-32) | 0 of 7 | 0 of 7 | 0 of 7 | |

The old reconciled DANAM bundle of the ontology repository answered 5 of 32 (the figure in the task); that bundle was
removed from the ontology repository in 1.1.0 and its RDF is not in the repository history, so it was not re-measured.
The *after* graph answers 6, with different questions: CQ1, CQ2, CQ4, CQ5, CQ6 and CQ23.

## 2. Changes, one commit each

Tests were run before each commit (`pytest`) on the working branch, where these commits sat on top of not yet merged
collection, enrichment and OSM work; the OSM-graph SHACL test (about 15 minutes, independent of the builder) was left out
of the per-commit runs and run with the full suite after the ontology update and at the end (124 passed, 1 failed: a PDF
test that needs `pypdf`, not installed, failing before this work too). The commits were then moved onto `main` without
that work (edits to files that belong to it were left out: the enrichment mapping, and in `tools/paper/stats.py` the event
class table); on `main` the full suite gives **74 passed, 0 failed**. The builder and its inputs are the same on both.

**Ontology copy**

| commit | change |
|---|---|
| `d554246` | 1.0.1 copies archived as `ontology/archive/HeritageGraph-1.0.1.*` |
| `b7494f9` | `ontology/HeritageGraph.{ttl,shacl.ttl,yaml}` replaced by 1.1.0 |
| `e4e96a7` | the TTL copied to the skill's `references/` |
| `45d2901` | `ontology/SOURCE.md`: version, commit, SHA-256 |
| `73e7743` | the optional CRM-PROV bridge module copied |

**Builder** (`build_kg.py`, `event_typing.py`, `event_dates.py`)

| commit | change (1.1.0 item) |
|---|---|
| `2fd141e` | point location: `crm:P168_place_is_defined_by` on the monument's own place, no `geo:asWKT` / `geo:Geometry` (2a.3) |
| `f55e23f` | AAT chaitya / stupa type the structure `hg:Chaitya` / `hg:Stupa`; no deprecated style value (2a.4) |
| `2145a29` | `refine_damage`: destruction only for a whole structure not rebuilt; other damage `crmsci:S18_Alteration` or `hg:HistoricalEvent` (2a.2) |
| `55ae1da` | the builder applies it: 265 destructions → 14 |
| `5c7dc9d` | a rebuilding is also read from the record's name and description, and from two losses: 14 → 7 destructions |
| `3aa916b` | `crm:P13_destroyed` → the monument on each destruction (2a.2) |
| `58a5864` | `crmsci:O18_altered` → the monument on each alteration |
| `6fef50d` | `crm:P53i_is_former_or_current_location_of` on places (CQ5) |
| `9551331` | `hg:existenceStatus` Reconstructed / Destroyed where the prose states it (2c); 38 / 4 after `5c7dc9d` |
| `3e034f4` | `crm:P31_has_modified` → the monument on modifications, unless only a movable object is named (2c, reconstructions) |
| `5e54c8b` | source route: DANAM pages are `hg:DataSource` (`hg:sourceUrl`, `hg:sourceCreator`, `hg:sourceCitation`), cited with `hg:mentionedInSource`; no `prov:wasDerivedFrom` (2c) |
| `1298870` | no `owl:sameAs` code alias for the code two records share (NWK0410) (2c, single-valued enumerations) |
| `deb9edf` | `event_dates.stated_year`: a CE year the event's own text states |
| `43e750e` | time-spans (`crm:E52`, `crm:P82a` / `P82b`, `hg:recordedDate`, `hg:datePrecision`) (CQ1, CQ4) |
| `6d8cef9` | `crm:P108_has_produced` → the monument when the name says the monument was built (CQ1) |
| `43fccb5` | `hg:architecturalStructures` on historical events and destructions (CQ4) |
| `fdd1272` | `hg:participatesInRitual` from the monument to the rituals its record tells (CQ2) |
| `ad046d2` | staging-only columns written with `hgn:` properties, so a filled staging table uses no undeclared `hg:` property (2a.5) |
| `8a686d8` | dates only from a sentence about the named event, not from another clause or a belief: 506 → 345 time-spans |
| `c64f25a` | time-spans name their calendar (`hg:calendarSystem` → `res:calendar/common-era`), which the 1.1.0 shapes require with `hg:recordedDate` |

**Vocabulary, queries, tools, documentation**

| commit | change |
|---|---|
| `b6be81c` | `vocab/hgn.ttl` checked against 1.1.0 (no term added by 1.1.0) |
| `c77147a`, `83721ed`, `8ade9e6` | queries 03 (point), 05 (source route), 02 (time-spans) |
| `938bc94` | `queries/cq/cq-abox-32.rq`: the ontology's 32 competency queries, unchanged copy |
| `cf0f480`, `47d1328`, `9dd5b58`, `9f1b535`, `d5ca0df` | tools: SHACL summary, CQ runner, `--skip-shacl`, blank report, HermiT script |
| `6f73e90`, `ca28d44` | release statistics and paper facts count the 1.1.0 terms |
| `e812c55` | the skill's copies of the builder scripts synced |
| `9851f1a`, `43e8a2e` | AGENTS.md, RELEASES.md (§2a) |
| the last commit | README.md, RELEASES.md numbers, this report |

## 3. SHACL

Recipe (the ontology README's normative one), on the *after* graph merged with `vocab/hgn.ttl`:

```bash
pyshacl -s ontology/HeritageGraph.shacl.ttl -e ontology/HeritageGraph.ttl -i none --allow-warnings -f human data.nt
pyshacl -s ontology/HeritageGraph.shacl.ttl -e ontology/HeritageGraph.ttl -i none -f turtle -o shacl.ttl data.nt
python tools/sync/shacl_summary.py shacl.ttl
```

The second run (without `--allow-warnings`) reports every result with its severity; `shacl_summary.py` groups them.

**After: 0 results.** Both runs conform: `Conforms: True` with `--allow-warnings` (`-f human`, 17 min) and without it (`-f turtle`, exit 0, 19 min); `shacl_summary.py` reports `results: 0`, so there are no warnings either. The full-graph run of the build one commit earlier (`5c7dc9d`) had 345 violations, one per time-span (`TimeSpanShape`: a recorded date needs `hg:calendarSystem`), fixed by `c64f25a`.

**Before** (*before* graph, same recipe, 1.1.0 shapes): 265 results, all violations, all one group:

| severity | constraint component | path | results | cause |
|---|---|---|---:|---|
| Violation | MinCount | `crm:P13_destroyed` | 265 | every `crm:E6_Destruction` lacked what it destroyed |

**Stale** graph (`build/kg/heritage_graph.nt`, same recipe): 9,701 results, the task's baseline, reproduced:

| severity | constraint component | path | results |
|---|---|---|---:|
| Violation | Class | `hg:hasReligiousTradition` | 4,503 |
| Violation | NodeKind | `hg:hasReligiousTradition` | 4,503 |
| Violation | MinCount | `crm:P13_destroyed` | 695 |

The religious-tradition literals (2a.1) were already fixed on `main` before this migration (sync step B5: the nine
`hgn:tradition-…` concepts); the *before* graph has none. **The 200 temple-style results reported under 1.0.1** (README and sync log; not re-measured here: a 1.0.1-shapes run
of the *before* graph was stopped after 70 CPU-minutes) **do not occur under 1.1.0**: the 1.1.0 shapes no longer require `hg:hasArchitecturalStyle` on `hg:Temple`. 203 temples have no style value (§7): the 200 DANAM
gives none, and 3 whose only DANAM style was the deprecated `ArchitecturalStyle#Chaitya` (measured on the *before*
graph), now typed `hg:Chaitya`.

**Warnings.** The 1.1.0 shapes give a warning for a deprecated *property* (the SPARQL rule
`DeprecatedPropertyShape`), not for a deprecated *value*: the *before* graph used `ArchitecturalStyle#Chaitya` 71 times
and pyshacl reported no warning for it. The *after* graph uses no deprecated term either way (§5.2a, row 4).

## 4. Logical consistency (HermiT)

`tools/sync/hermit_check.sh <after graph> <imports>` (ROBOT 1.9.8, `robot merge … reason --reasoner hermit`; `robot
reason` fails on an inconsistent ontology or an unsatisfiable class):

| check | merged with | result |
|---|---|---|
| core | `ontology/HeritageGraph.ttl`, `vocab/hgn.ttl` | **consistent**, no unsatisfiable class (27 s) |
| extended | the above plus `ontology/HeritageGraph-crm-prov-bridge.ttl`, PROV-O, CIDOC-CRM 7.1.3, CRMinf 1.0, CRMsci (copies from the ontology repository; their `owl:imports` mapped to an empty ontology, nothing downloaded) | **consistent** (1,362 s) |

The old reconciled bundle was inconsistent; the causes the ontology's CHANGELOG names are absent here: no
`prov:wasDerivedFrom` on a syncretic relationship (the graph has no `prov:wasDerivedFrom` at all), one value per
single-valued enumeration, and no `owl:sameAs` that would merge two records (none for the shared code NWK0410).

## 5. The 1.1.0 changes, item by item

### 5.2a Changes that affect the dataset

| # | change | *before* | *after* |
|---|---|---|---|
| 1 | `hg:hasReligiousTradition` → an IRI of class `hg:ReligiousTradition` | already IRIs (`hgn:tradition-…`, 1,373 statements on 1,162 monuments); the 4,503 literals were in the *stale* graph only | unchanged; a DANAM value with no concept is left out and logged (none in DANAM besides "Unspecified" and empty, 490 monuments) |
| 2 | a destruction states what it destroyed (`crm:P13_destroyed`, min 1) | 265 `crm:E6_Destruction`, none with `P13` | 7 destructions, each with `P13` → the monument; 229 `crmsci:S18_Alteration` (with `crmsci:O18_altered`), 28 `hg:HistoricalEvent`, 1 modification only (see below) |
| 3 | geometry with `crm:P168_place_is_defined_by` | 1,626 `geo:asWKT` | 0 `geo:asWKT`; 1,626 monument places with `P168` (same WKT literal); query 03 updated |
| 4 | Stupa / Chaitya are classes, not style values | 71 `ArchitecturalStyle#Chaitya` (all 71 monuments already typed `hg:Chaitya`) | 0 deprecated style values; the 71 stay `hg:Chaitya`; no DANAM record gives AAT stupa |
| 5 | an undeclared `hg:` property is a violation | 0 used; 11 latent (written only if a staging column is filled) | 0 used, 0 latent: the staging columns use `hgn:` properties (`ad046d2`) |
| 6 | no empty string as text | 0 | 0 (no `MinLength` result in §3) |

**Destruction rule** (`event_typing.refine_damage`). The 1.1.0 destruction shape says: "Damage a structure survives is
not a destruction: record it as crmsci:S18_Alteration (natural …) or crm:E11_Modification (human)"; the ontology's
demonstrator records the 2015 collapse of Kasthamandap, later rebuilt, as an alteration plus a modification (note M10).
Of the 265 events the name types as damage:

| becomes | events | when |
|---|---:|---|
| `crm:E6_Destruction` + `crm:P13_destroyed` | 7 | the name says destroyed / collapsed / demolished … without a part or an earlier building, the description says the whole structure was destroyed without hedging, and no rebuilding is recorded for the monument (in its events, its name or description, or by a second loss) |
| `crmsci:S18_Alteration` (+ `crmsci:O18_altered`) | 203 | other damage with a natural cause stated (earthquake, flood, monsoon, rain …) |
| `crmsci:S18_Alteration` + `crm:E11_Modification` | 26 | the same, where the name also reports the repair ('Collapse and reconstruction') |
| `hg:HistoricalEvent` | 28 | no natural cause stated (fires, road traffic, an earlier building, a planned demolition) |
| `crm:E11_Modification` only | 1 | |

The 7 destructions (from the *after* graph):

| monument | event | description (start) |
|---|---|---|
| Arkhu Bahī (built before 1685 CE) | Destruction in earthquakes | The Bahī collapsed in the 1934 earthquakes and remained in ruins for many years. |
| Bhavānīśaṅkara Mandira (built before 1667 CE) | Collapsed by the 1934 earthquakes | The Temple collapsed in the 1934 earthquakes and was never rebuilt thereafter. |
| Ichẽ Cibhāḥ Phalcā (1698 CE) | Dismantling of the phalcā | There was a three-bayed Phalcā exactly at the place where the concrete building has been erected today. As remains from the older phalcā, an inscripti |
| Lakṣmīnārāyaṇa Mandira | Collapse of the temple | The three-tiered temple collapsed due to the lack of timely maintenance and was never rebuilt. |
| Sālkha Phalcā | Collapse | The Phalcā collapsed in the 2015 earthquakes. Only the base of the Phlacā remains. Bricks and stones are piled up on the structure that survives. |
| Sohrakhuṭṭe Pāṭī | Destruction of the  pāṭī | In the course of the widening of the road thepāṭīwas demolished. No historic materials are known to have survived. |
| Viṣṇuvikrānta Mandira | Collapsed during the 1833 CE earthquakes | The Temple completely collapsed during the 1833 CE earthquakes, and was never restored. Its large three-layered plinths suggest that there was a big ( |

Bhavānīśaṅkara Mandira (DANAM BKT0030) differs from the ontology's demonstrator, which records it as `PartiallyExtant` with no destruction (its plinth levels survive). The DANAM prose says the temple "collapsed … and was never rebuilt", which the rule reads as a destruction (CIDOC-CRM E6 allows remains) with status `Destroyed`. Either reading is defensible; it is listed here so the two can be aligned.

### 5.2b Changes checked and not present

| change | *after* |
|---|---|
| Kumari tenure holder `hg:tenureHolder` | 0 Kumari tenures (DANAM records none) |
| endowment sustains the office | 0 endowments |
| syncretic relationship cited with `hg:mentionedInSource` | 0 syncretic relationships; 0 `prov:wasDerivedFrom` in the graph |
| GuthiType `SanaGuthi` | 0 guthi types |
| 1.0.x container slots | 0 |

### 5.2c Other rules

| rule | *after* |
|---|---|
| source route | descriptions cite with `hg:mentionedInSource` (1,652 pages, `hg:DataSource` with URL, creator, citation); no `prov:wasDerivedFrom` (the graph has no beliefs) |
| Wikidata with `skos:exactMatch` / `closeMatch`, never `owl:sameAs` | the DANAM graph has no external links; its only `owl:sameAs` are internal aliases `res:monument/{code}` ↔ `res:monument/{uuid}` (3,250 statements), none for the shared code NWK0410 |
| language-tagged text, at most one per language | no `UniqueLang` result in §3 |
| single-valued enumerations | one style, one condition type per state, one existence status per monument (tested); a monument whose events would give two statuses gets none (none in DANAM) |
| dependent nodes may be blank | not needed: time-spans, condition states and assessments have IRIs |
| reconstructions: ExistenceStatus `Reconstructed`, rebuilding as `crm:E11_Modification` | 38 monuments Reconstructed; their rebuilding events are `crm:E11_Modification` with `crm:P31_has_modified` (1,242 of 1,280 modifications have it) |

## 6. Competency questions

`tools/sync/run_cqs.py --graph <after>`: the 32 queries of `queries/cq/cq-abox-32.rq` over the graph with the ontology and
`vocab/hgn.ttl`, no inference, distinct rows (symmetric pairs once).

| CQ | theme | rows | question | why (for 0 rows) or sample |
|---:|---|---:|---|---|
| 1 | Structural | 8 | Which architectural structures were built during a time period using an architectural style? | constructions (P108) with a stated CE year, of a styled structure |
| 2 | Structural | 71 | Which architectural elements are components of structures used in a given ritual? | answered: architectural elements (P46) of structures with a ritual event in their record |
| 3 | Structural | 0 | Which iconographic objects depict a deity, and where are they currently located? | DANAM's object table has no deity field (only name, type, material, location, all but the name empty); the builder does not guess a deity from an object name |
| 4 | Structural | 71 | Which heritage structures are associated with historical events, and over what time-spans? | historical events with a time-span |
| 5 | Structural | 3,325 | Which architectural structures within a geographical area belong to a particular typology? | places and the most specific typology of the structures in them |
| 6 | Structural | 52,087 | Which heritage shares a common architectural style? | pairs of structures with the same style |
| 7 | Ritual/Festival | 0 | Which sacred structures in a place are associated with which deities? | enshrinement events do not name the enshrined deity in a field, and the builder does not take the monument's main deity as the enshrined one; no hg:enshrinedDeity / P7 |
| 8 | Ritual/Festival | 0 | Among sacred structures that conduct daily Nitya Puja, which are assessed as damaged/endangered? | DANAM has 2 daily-worship ritual events (nityapūjā), neither at a monument DANAM assesses Damaged or Ruined; not mapped (it would still give 0 rows) |
| 9 | Ritual/Festival | 0 | Which caste groups have hereditary roles in rituals critical for a festival? | DANAM records no caste groups or hereditary roles |
| 10 | Ritual/Festival | 0 | Which ritual objects are associated with rituals, and who is responsible for their use? | DANAM records no ritual objects with a responsible actor |
| 11 | Ritual/Festival | 0 | Which rituals are associated with which sites, invoke which deities, with what recurrence? | rituals carry no invoked deity or recurrence pattern in DANAM's tables |
| 12 | Ritual/Festival | 0 | What is the sequence of ritual events, and which actors are responsible for each step? | no ordering of ritual events (P183) or performers in DANAM; the event index is the order of the record, not a chronology |
| 13 | Ritual/Festival | 0 | Which rituals move sacred presences between sites, and what routes are traversed? | DANAM records no procession routes |
| 14 | Ritual/Festival | 0 | How do crises trigger extraordinary rituals outside the normal calendar? | crises motivating rituals (P17) are not recorded as links; one event names both ('rituals … after Caughrā Sataḥ caught fire'), which a keyword rule cannot split |
| 15 | Ritual/Festival | 0 | What materials and techniques are used in key ritual events? | DANAM records no materials or techniques of rituals |
| 16 | Ritual/Festival | 0 | What hereditary ritual obligations do groups hold, for which festival, under which Guthi's mandate, and how do they pass on? | DANAM records no hereditary ritual offices or guthi mandates |
| 17 | Ritual/Festival | 0 | Which rituals have source-attested assertions about them (such as documented transformations), and which sources attest them? | the graph has no beliefs (crminf:I2_Belief): DANAM gives statements, not attributed claims |
| 18 | Ritual/Festival | 0 | Which structures carry source-attested assertions about their history (such as conflicting build dates)? | as CQ17: no beliefs |
| 19 | Institutional/Syncretic | 0 | Which organisation held custody of a heritage structure when a given event took place there, and over which custody period? | DANAM records no custody periods |
| 20 | Institutional/Syncretic | 0 | Which structures were commissioned by a specific patron? | patrons are named only in the prose ('King Śrīnivāsa Malla built …'); the builder does not extract actors (would need reviewed extraction) |
| 21 | Institutional/Syncretic | 0 | Which endowments sustain which sites, rituals or sacred offices, which Guthi or state body holds them, and through which founding or nationalisation events? | DANAM records no endowments as entities (land grants appear only as events) |
| 22 | Institutional/Syncretic | 0 | Which festivals bring together multiple groups around a shared syncretic deity? | DANAM records no festivals with groups or syncretic deities |
| 23 | Institutional/Syncretic | 235 | Which places or structures function as shared or contested sites for multiple traditions? | structures with two religious traditions in DANAM (e.g. Shaiva and Buddhist) |
| 24 | Institutional/Syncretic | 0 | Which rituals at Hindu temples and Buddhist monuments invoke the same syncretic deity? | no syncretic relationships, no invoked deities, and no DANAM structure typed hg:Stupa |
| 25 | Institutional/Syncretic | 0 | How do syncretic deities link traditions, and what evidence supports these links? | no syncretic relationships in DANAM |
| 26 | Living Goddess | 0 | Which person served as Kumari, for which period, at which residence? | DANAM documents monuments, not the Kumari institution (no tenures, Kumaris, retirements) |
| 27 | Living Goddess | 0 | For a given Kumari, which deity is believed present, in which religious traditions? | DANAM documents monuments, not the Kumari institution (no tenures, Kumaris, retirements) |
| 28 | Living Goddess | 0 | How does the Kumari institution embody Hindu-Buddhist syncretism in a place and period? | DANAM documents monuments, not the Kumari institution (no tenures, Kumaris, retirements) |
| 29 | Living Goddess | 0 | What daily rituals does a Kumari perform at her residence, with what temporal pattern? | DANAM documents monuments, not the Kumari institution (no tenures, Kumaris, retirements) |
| 30 | Living Goddess | 0 | In which processions does a given Kumari participate, and in what sequence? | DANAM documents monuments, not the Kumari institution (no tenures, Kumaris, retirements) |
| 31 | Living Goddess | 0 | Which institution bears responsibility for a given Kumari during her tenure? | DANAM documents monuments, not the Kumari institution (no tenures, Kumaris, retirements) |
| 32 | Living Goddess | 0 | When and why did an individual stop being Kumari, and what event terminated the status? | DANAM documents monuments, not the Kumari institution (no tenures, Kumaris, retirements) |

## 7. Values left blank because the prose is silent

`tools/sync/blank_report.py --graph <after>` (three samples per rule; event samples are name / description):

| value | rule | could carry it | written | left blank | sample blanks |
|---|---|---:|---:|---:|---|
| `crm:P4_has_time-span` | event_dates.stated_year: a CE year in a sentence of the event's own action, exactly one | 5,098 | 345 | 4,753 | Earliest reference to Jogeśvara Mandira recording a land endowment / An inscription of Aṃśuvarman at Hā̃ḍigāũ, Kathmandu, records that the Gũ Vihāra (Jogeśvara Mandira) was allocated a grant of 6purāṇas 2paṇas from the state eq<br>Renovation of the temple / Mayā Bhāro of Sankhu commissioned the renovation of the temple.<br>Construction of the Dharmadhātujinālaya Caitya (SKH0510-009) / A donor from Calākhu Ṭola of Sankhu undertook the construction of thecaityalocated to the north of the Jogeśvara Temple complex. |
| `crm:P108_has_produced` | event_typing.produces_monument: the name says the monument itself was built | 981 | 281 | 700 | Construction of the Dharmadhātujinālaya Caitya (SKH0510-009) / A donor from Calākhu Ṭola of Sankhu undertook the construction of thecaityalocated to the north of the Jogeśvara Temple complex.<br>Theft / The temple was subjected to a break-in, resulting in the theft of three garlands made of precious metal, two copper water jars, and one plate. Subsequent to the<br>Installing door to build new temple / King Bhūpālendra Malla got the two-tiered Temple dismantled and got a door installed for constructing aśikhara-style (granthakūṭa) temple. |
| `crm:P31_has_modified` | event_typing.modifies_structure: not only a movable object named | 1,280 | 1,242 | 38 | Renovation and addition  of statues / In 2005 CE (NS 1125), the temple underwent major renovation under the Lalitpur Sub-Metropolitan City. During this process, replicas of Lakṣmī and Sarasvatī were<br>Repair of throne / Mānandhara Lakṣamana and his wife Nhuchemāyā from Ḍillībajāra renovated the lion throne of Lũmadhi Ajimā in the name of his deceased grandfather Kulamāna, gran<br>Renovation and installation of statues / Over time, thesataḥcollapsed, thehitidried up, and the pond nearly vanished. Changunarayan Municipality restored the structures, adding a Śiva statue, along wit |
| `hg:existenceStatus` | event_typing.existence_status: a whole-structure loss with a rebuilding, or 'never rebuilt' | 1,652 | 42 | 1,610 |  |
| `hg:hasReligiousTradition` | religion -> tradition concept (vocab/hgn.ttl); 'Unspecified' and empty give none | 1,652 | 1,162 | 490 | Bistabara Stone Memorial Pillar (erected in 1500 CE)<br>Pākaḥ Phalcā<br>Pīgaṃ Phalcā 4 |
| `hg:hasArchitecturalStyle` | aat_style -> one ontology style value (Pagoda, Shikhara, Dome) | 730 | 527 | 203 | Rasipatan temple and stone memorial pillar<br>Jayabali Dyaḥ<br>Viśveśvara Mahādeva (1676 CE) |
| `crm:P168_place_is_defined_by (via crm:P53)` | coordinates -> the monument's place with a WKT point | 1,652 | 1,626 | 26 | Aghāḥ Hiti<br>Puṃchẽ Bāhāḥ<br>Ram Mandir |
| `crm:E6_Destruction + crm:P13_destroyed` | event_typing.refine_damage: destruction only for a whole structure, not rebuilt | 264 | 7 | 257 | Damage by earthquake / Although the Temple did not collapse in the 2015 earthquakes, it suffered severe damages and stood on wooden supports.<br>Collapse / The Temple collapsed completely (without any casualties) during the 2015 earthquakes.<br>Damage by the 2015 earthquake / The Temple suffered damages during the 2015 earthquakes. |

- `hg:hasReligiousTradition`: 490 monuments have religion empty or 'Unspecified' in DANAM

The destruction row counts the damage events the report can find by name (264); the builder's rule saw 265 (§5.2a).

## 8. Terms proposed to the ontology repository

The dataset adds no `hg:` term. What it needs and the ontology lacks is in `vocab/hgn.ttl`; each is proposed here with its
reason and a DANAM example.

| term (here) | proposal | reason | DANAM example |
|---|---|---|---|
| `hgn:containsObject` / `hgn:isObjectOf` | a property for an object housed in a structure that is not one of its parts | the shapes reserve `crm:P46_is_composed_of` for `hg:ArchitecturalElement`; murtis, bells, stone lions in a temple have no link | Jogeśvara Mandira (SKH0510): Stone Lion (North) SKH0510-006, Caitya SKH0510-011 |
| `hgn:hasMainDeity` | structure → principal deity | the ontology links deities to enshrinements and murtis only; DANAM states a main deity for most records without an enshrinement event | 355 deities named as main deity |
| `hgn:tradition-…` (9 concepts) | a ReligiousTradition value set | the ontology declares the class but no values | Buddhist, Shaiva, Shakta, Hindu-Buddhist, Hindu, Vaishnava, Sikh, Folk, Shamanistic (1,373 statements) |
| `hgn:BuddhistMonument` | a `hg:StructureType` value (1.1.0's generic typing) rather than a class | bāhāḥ, bahī and vihāra are typed by DANAM but have no class | 215 monuments |
| `hgn:numberOfStoreys`, `hgn:numberOfRoofs` | dimension properties on structures | DANAM records them for most structures | num_storeys, num_roofs |
| `hgn:conditionStatus`, `hgn:identifiedThreats` | several condition values per structure; threats on the assessment | the ontology allows one condition type per state; DANAM lists several | 'Damaged, Restored' |
| `hgn:DanamResourceId`, `hgn:DanamCode`, `hgn:DanamObjectNumber` | identifier kinds (`crm:E55_Type`) | `dcterms:identifier` must be an `xsd:anyURI` | SKH0510, SKH0510-002 |
| `hgn:dateCE`, `hgn:eraDate`, `hgn:historicalPeriod`, `hgn:nepaliMonth`, `hgn:paksha`, `hgn:tithi` | date parts of an event as written, outside a time-span | `hg:recordedDate` allows one plain value per time-span; `hg:lunarDateTithi` is for recurring practices | staging columns (empty in DANAM's export) |
| `hgn:evidenceText`, `hgn:objectType`, `hgn:material`, `hgn:locationInStructure` | text as written for an extracted event or object | `hg:materials` and `crm:P45` need an `E57_Material` node | staging columns |
| — | declare the reuse of `crmsci:S18_Alteration` and `crmsci:O18_altered` (as 1.1.0 does for `crm:P13`) | the destruction shape tells data to use S18 for damage survived, but the core declares neither term | 222 alterations |
| — | warn on deprecated enumeration values, not only deprecated properties | the CHANGELOG says a deprecated term is a warning; `DeprecatedPropertyShape` checks properties only | 71 uses of `ArchitecturalStyle#Chaitya` gave no warning |
| `res:calendar/common-era` (an instance) | a calendar-system value for the Gregorian / Common Era | the time-span shape requires `hg:calendarSystem` with `hg:recordedDate`, and the ontology has no Gregorian value, so the dataset mints one (offset 0, epoch 0001-01-01) | '1719 CE' (345 time-spans) |

## 9. Files

Not committed (rebuild with the commands above): the graphs, SHACL reports and HermiT outputs.
Committed: `tools/sync/shacl_summary.py`, `run_cqs.py`, `blank_report.py`, `hermit_check.sh`, `queries/cq/`.

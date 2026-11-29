# Ontology files in this repository

The dataset follows the HeritageGraph ontology at
[CAIRNepal/heritagegraphontology](https://github.com/CAIRNepal/heritagegraphontology). The files here are exact copies;
they are never edited here. Changes the dataset needs are proposed to the ontology repository.

| file | ontology version | source | SHA-256 |
|---|---|---|---|
| `HeritageGraph.ttl` | 1.1.0 | `main`, commit `0dcefee` (merge of pull request #28 from `fix/ontology-v1.1.0`). 1.1.0 has **no git tag** yet. | `e21c0577e1620e1bdea5fefffc6af1fea7185ac0515630f8813c66c663e7287e` |
| `HeritageGraph.shacl.ttl` | 1.1.0 | same | `55e3160f95d4165a2a0543a6169bbaf15ee6856fef63cf683fe499b12d7d6688` |
| `HeritageGraph.yaml` | 1.1.0 (LinkML source of both files above) | same | `d8dbb24fd3790050b178013700bcba1e2be268654499b2f3cffe3e995f1343d1` |
| `HeritageGraph-crm-prov-bridge.ttl` | 1.1.0 (optional CRM–PROV bridge module; the core does not need it) | same as `HeritageGraph.ttl` | `f05ca3c3eaea9d4e4fadc7a96eed209801798b35ef63150045b38527084713e5` |
| `archive/HeritageGraph-1.0.1.ttl` | 1.0.1 | `main`, commit `f2f1780` (ontology files unchanged since `70f7995`); no git tag | `c2818dc0fc30437d013c7e8a37eb2877993961b0336a564becbf39a2bae0bc67` |
| `archive/HeritageGraph-1.0.1.shacl.ttl` | 1.0.1 | same | `80ed52cfdcef00878b930665ee8f8d685cb31c8b23a87b2e8669de872b790a5d` |
| `archive/HeritageGraph-1.0.1.yaml` | 1.0.1 | same | `2a3736bddb5a4631841424446bc2711052906e0007cf6219ac6e249a5a61b883` |
| `archive/HeritageGraph-1.0.0.ttl` | 1.0.0 | tag `v1.0.0` (`2bd4e37`); the copy dataset release v1.0.0 was built with | `52a64aa0a79f79e2936fc79f6ed8f21d7a792f74c8b46ec687d0001309888092` |
| `archive/HeritageGraph-1.0.0.shacl.ttl` | 1.0.0 | tag `v1.0.0` | `c15d9a65585a582c4da45f5bcdc36dcc53bd54d9a444d441c492817f9c05d743` |

`.agents/skills/danam-to-heritagegraph/references/HeritageGraph.ttl` is the same file as `HeritageGraph.ttl`.

**When the `v1.1.0` tag exists:** check that the three files at the tag have the SHA-256 values above, and replace
"`main`, commit `0dcefee`" with the tag. If they differ, refresh as below.

**Refresh:** download `ontology/HeritageGraph.ttl`, `ontology/HeritageGraph.shacl.ttl` and `ontology/HeritageGraph.yaml` from the ontology repository at
the new commit or tag, move the old copies to `archive/` as `HeritageGraph-<version>.*`, replace the three files, copy
the TTL to the skill's `references/`, and update this table.

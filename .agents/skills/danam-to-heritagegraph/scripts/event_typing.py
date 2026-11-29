"""Event typing rules: which ontology class(es) an event row gets.

DANAM's event tables have no event class, so every event is typed from its name and description by the keyword rules
below (RULES). Matching is case-insensitive and each keyword matches at the start of a word ('collaps' matches
'collapsed'). The rules are tried in order; the first that matches decides. "name" rules read the event name only;
"text" rules read the name and the description together. A rule with two patterns needs both in the name; the event
then gets both classes (one row reports two happenings, e.g. 'Collapse and reconstruction').

Keyword groups:
  DONATION         donation…, donated, 'offering of'
  GUTHI_FORMATION  formation…, establish…, founded, formed … followed later by guṭhī / guṭhi / guthi
  REPAIR           renovat…, restor…, rebuil…, reconstruct…, repair…, refurbish…, renew…, retrofit…
  DAMAGE           destr…, dismantl…, collaps…, burn…, demolish…, damage…, devastat…, 'washed away', earthquake, flood,
                   fire, blaze
  TRANSFER         endow…, guṭhi, guthi, handed, transfer, custody, allocated, grant… (not granth…: granthakūṭa is a
                   temple style). Donations are not transfers of custody (they are acquisitions, crm:E8).
  CONSTRUCTION     built, build…, construct…, erect…

  1. Modification + Acquisition   name: REPAIR and DONATION ('Renovation and donation') -> crm:E11 + crm:E8
  2. Acquisition                  name: DONATION ('Donation of a bell', 'Offering of a patāḥ') -> crm:E8_Acquisition.
                                  Comes before consecration and enshrinement, which also read the description.
  3. Consecration                 text: prāṇapratiṣṭhā, consecrat…
  4. Enshrinement                 text: enshrin…, 'install … image', 'installed in … sanctum'
  5. Destruction + Modification   name: DAMAGE and REPAIR ('Collapse and reconstruction') -> crm:E6 + crm:E11
  6. Destruction                  name: DAMAGE -> crm:E6_Destruction. A damage word only in the description is
                                  background ('Rebuilding of the temple … following the 1934 earthquake'), not the event.
  7. Modification + Formation     name: REPAIR and GUTHI_FORMATION ('Minor renovation and formation of a guṭhī')
                                  -> crm:E11 + crm:E66
  8. Modification + Transfer      name: REPAIR and TRANSFER ('Renovation and land endowment') -> crm:E11 + crm:E10
  9. Modification                 name: REPAIR -> crm:E11_Modification
 10. Production + Formation       name: CONSTRUCTION and GUTHI_FORMATION ('Initial Construction of the Temple and
                                  Establishment of a Guṭhī') -> crm:E12 + crm:E66
 11. Formation                    name: GUTHI_FORMATION ('Formation of a guṭhī') -> crm:E66_Formation
 12. Transfer of custody          name: TRANSFER. Comes before rule 13 so that 'Endowment of lands for daily worship'
                                  stays a transfer.
 13. Ritual event                 name: ritual…, worship…, pūjā, puja
 14. Transfer of custody          text: TRANSFER
 15. Ritual event                 text: puja, pūjā, jātrā, jatra, festival, bhajan, procession, purification, omen, blood
 16. Production                   text: built, construct…, rebuil…, renovat…, repair…, restor…, erect…, found…,
                                  'install … roof/toraṇa/door', 'offer … pinnacle/gilded' -> crm:E12_Production
 17. Condition assessment         text: assess…, survey…, document… -> crm:E14_Condition_Assessment
 18. Historical event             anything else

Rules 3, 4 and 14-18 are the builder's earlier rules, unchanged: a repair word only in the description still gives
production (rule 16), as before. The other rules come from fix round 1 (F2, F9, F10 in docs/sync/SYNC_LOG.md); they
replace the earlier destruction rule, which read the description too and typed renovations as destruction.

HeritageGraph 1.1.0: rules 5 and 6 find damage events; refine_damage() (below) keeps crm:E6_Destruction only where the
prose says the whole structure was destroyed and no rebuilding is recorded, and types the other damage events as
crmsci:S18_Alteration (natural cause stated) or hg:HistoricalEvent.
"""
import re

DONATION = r"donation|donated|offering of"
GUTHI_FORMATION = r"(formation|establish|founded|formed)\w*\b.*\bgu(ṭ|ṭ?)h(i|ī|ī)"  # composed or decomposed ṭ / ī
REPAIR = r"renovat|restor|rebuil|reconstruct|repair|refurbish|renew|retrofit"
DAMAGE = r"destr|dismantl|collaps|burnt|burn|demolish|damage|devastat|washed away|earthquake|flood|fire|blaze"
TRANSFER = r"endow|guṭhi|guthi|handed|transfer|custody|allocated|grant(?!h)"
CONSTRUCTION = r"built|build|construct|erect"

RULES = [  # (class name(s), pattern or (pattern, pattern) = both, what is searched: "name" or "text" = name + description)
    (("Modification", "Acquisition"), (REPAIR, DONATION), "name"),
    (("Acquisition",), DONATION, "name"),
    (("Consecration",), r"prāṇapratiṣṭhā|pranapratistha|consecrat", "text"),
    (("Enshrinement",), r"enshrin|install.*image|installed in.*sanctum", "text"),
    (("DestructionEvent", "Modification"), (DAMAGE, REPAIR), "name"),
    (("DestructionEvent",), DAMAGE, "name"),
    (("Modification", "Formation"), (REPAIR, GUTHI_FORMATION), "name"),
    (("Modification", "TransferOfCustody"), (REPAIR, TRANSFER), "name"),
    (("Modification",), REPAIR, "name"),
    (("Production", "Formation"), (CONSTRUCTION, GUTHI_FORMATION), "name"),
    (("Formation",), GUTHI_FORMATION, "name"),
    (("TransferOfCustody",), TRANSFER, "name"),
    (("RitualEvent",), r"ritual|worship|pūjā|puja", "name"),
    (("TransferOfCustody",), TRANSFER, "text"),
    (("RitualEvent",), r"puja|pūjā|jātrā|jatra|festival|bhajan|procession|purification|omen|blood", "text"),
    (("Production",), r"built|construct|rebuil|renovat|install.*roof|install.*toraṇa|install.*door|repair|erect|found|"
                      r"offer.*pinnacle|offer.*gilded|restor", "text"),
    (("ConditionAssessment",), r"assess|survey|document", "text"),
]


def _has(pattern: str, text: str) -> bool:
    return re.search(rf"\b({pattern})", text) is not None


def classify_event_rule(name: str, desc: str) -> tuple[tuple[str, ...], int]:
    """(class names, number of the rule that matched, 1-18)."""
    n, t = name.lower(), f"{name} {desc}".lower()
    for i, (classes, pattern, where) in enumerate(RULES, 1):
        text = n if where == "name" else t
        patterns = pattern if isinstance(pattern, tuple) else (pattern,)
        if all(_has(p, text) for p in patterns):
            return classes, i
    return ("HistoricalEvent",), len(RULES) + 1


def classify_event(name: str, desc: str) -> tuple[str, ...]:
    """Ontology class name(s) of an event (see the module docstring)."""
    return classify_event_rule(name, desc)[0]


# ── Damage and destruction under HeritageGraph 1.1.0 ─────────────────────────
# In 1.1.0 a destruction (crm:E6_Destruction) ends the structure's existence and must say what it destroyed
# (crm:P13_destroyed). Damage a structure survives is not a destruction: the ontology records natural damage as a
# crmsci:S18_Alteration, and a collapse followed by rebuilding on the same record is an alteration plus a modification,
# not a destruction (the ontology's demonstrator, note M10, Kasthamandap). The rules above still find the damage events
# (rules 5 and 6, by the event name); refine_damage() then decides, from the prose, which of them stay destructions:
#
#   destruction  the name says destroyed / collapsed / demolished / dismantled / washed away … without naming a part
#                (roof, tier, floor …) or an earlier building ('previous temple'), AND the description says the structure
#                as a whole was destroyed ('the temple collapsed', 'completely destroyed', 'the phalcā was dismantled')
#                with no hedge ('did not collapse', 'verge of collapse', 'partially', a plan not yet carried out), AND no
#                rebuilding is recorded for the monument ('rebuilt', 'reconstructed' in any of its events or in the
#                record's name or description, or two whole-structure losses; 'renovated', 'restored', 'repaired' in
#                the same event; not 'never rebuilt' or 'decided to reconstruct'; rebuilt_monuments()).
#   alteration   any other damage event whose name or description names a natural cause (earthquake, flood, monsoon,
#                rain, landslide, lightning, storm) -> crmsci:S18_Alteration.
#   historical   the rest (damage with no natural cause stated, e.g. a fire, a road widening) -> hg:HistoricalEvent.
# A modification typed with the damage (rule 5, 'Collapse and reconstruction') is kept.

WHOLE_LOSS = r"destr|collaps|demolish|washed away|dismantl|raze|pulled down|levell?ed|reduced to rubble"
PART = (r"roofs?|tiers?|floors?|storey|storeys|śikhara|sikhara|shikhara|portion|section|walls?|pinnacle|gajūra|porch|"
        r"parts?|upper|uppermost|top|spire|finial|dome|harmikā|veranda|wing|corner|façade|facade|struts?|pillars?|"
        r"āgaṃchẽ|agamche|dyaḥchẽ|dyahche")
PREDECESSOR = r"previous|preceding|predecessor|former|old|older|existing"
HEDGE = (r"did not collapse|verge of collapse|risk of collapse|danger of collapse|almost|nearly|partial|partly|"
         r"reduced to a|require the demolition|will require|proposed|plan to")
STRUCTURE = (r"temple|building|monument|structure|phalcā|phalca|phlacā|pāṭī|pati|sattal|bahī|bāhāḥ|vihāra|house|"
             r"palace|tower|complex|shrine|maṇḍapa|mandapa")
# '<the> [up to three words, none a part or 'of'] <structure> [was/had been …] [completely] <destroyed/collapsed …>'.
# DANAM runs italic words into their neighbours ('thepāṭīwas demolished'), so the spaces around the structure are optional.
_WORD = rf"(?!(?:{PART}|of)\b)[\w’'-]+"
_SUBJECT = (rf"\b(?:the|this|that|both)\s*(?:{_WORD}\s+){{0,3}}?(?:{STRUCTURE})\w*?\s*"
            rf"(?:(?:was|were|had|has|been|then)\s+)*(?:(?:completely|totally|entirely|also)\s+)?(?:{WHOLE_LOSS})")
_COMPLETE = (rf"\b(?:completely|totally|entirely)\s+(?:been\s+)?(?:{WHOLE_LOSS})|\bsuffered (?:a |complete )?collapse|"
             rf"\b(?:{WHOLE_LOSS})\w*\s+completely")
# No word boundary before the verb: DANAM runs words together ('ofsaṅghareconstructed it').
# 'never rebuilt', 'not reconstructed' and an intention ('decided to reconstruct', 'proposed to rebuild') do not count
REBUILT = r"(?<!never )(?<!not )(?<!to )(?:rebuil|reconstruct)"
REPAIRED = r"(?<!never )(?<!not )(?:renovat|restor|repair)"
NATURAL_CAUSE = r"earthquake|flood|monsoon|rain|landslide|lightning|storm"


def states_whole_destruction(name: str, desc: str) -> bool:
    """True when the event's name and description say the structure as a whole was destroyed (see above)."""
    n, d = name.lower(), desc.lower()
    if not _has(WHOLE_LOSS, n) or re.search(rf"\b({PART})\b", n) or re.search(rf"\b({PREDECESSOR})\b", n):
        return False
    if re.search(HEDGE, d):
        return False
    # 'the upper floor of the building was destroyed': a structure word right after 'of' is not the subject
    if any(d[max(0, m.start() - 3):m.start()] != "of " for m in re.finditer(_SUBJECT, d)):
        return True
    return re.search(_COMPLETE, d) is not None


def states_rebuilding(name: str, desc: str) -> bool:
    """True when the event (or the record: its name and description) says the structure was rebuilt or reconstructed
    ('never rebuilt' and 'decided to reconstruct' do not count)."""
    return re.search(REBUILT, f"{name} {desc}".lower()) is not None


def rebuilt_monuments(monuments: dict, event_rows) -> set:
    """Resource IDs of the monuments whose record says they were rebuilt: an event says so, the record's name or English
    description says so ('Jāvalākhela Phalcā 2 (ca. 19th cent., rebuilt in 2020 CE)', 'Juddha Śamśera reconstructed
    the temple from the foundation up'), or two events each say the whole structure was destroyed (it stood again in
    between: Mūchẽ Āgama 'collapsed in the 1934 CE earthquake' and 'in the 2015 CE earthquake')."""
    out = {rid for rid, m in monuments.items()
           if states_rebuilding(m.get("monument_name", ""), m.get("description_en", "") or "")}
    losses = {}
    for r in event_rows:
        name, desc = r.get("event_name", ""), r.get("event_description", "")
        if states_rebuilding(name, desc):
            out.add(r["resource_id"])
        if "DestructionEvent" in classify_event(name.strip(), desc.strip()) and states_whole_destruction(name, desc):
            losses[r["resource_id"]] = losses.get(r["resource_id"], 0) + 1
    return out | {rid for rid, n in losses.items() if n > 1}


def refine_damage(classes: tuple[str, ...], name: str, desc: str, rebuilt: bool) -> tuple[str, ...]:
    """Classes of an event after the 1.1.0 damage rule. `rebuilt`: a rebuilding is recorded for the event's monument.
    A renovation or repair told in the same event as a complete collapse also counts as rebuilding ('The Vihāra
    completely collapsed in the 1934 earthquake. The Saṅgha members … renovated it')."""
    if "DestructionEvent" not in classes:
        return classes
    rest = tuple(c for c in classes if c != "DestructionEvent")
    rebuilt = rebuilt or re.search(REPAIRED, f"{name} {desc}".lower()) is not None
    if states_whole_destruction(name, desc) and not rebuilt:
        return ("DestructionEvent",) + rest
    if _has(NATURAL_CAUSE, f"{name} {desc}".lower()):
        return ("Alteration",) + rest
    return rest or ("HistoricalEvent",)


# Existence status (1.1.0), set by the builder per monument and never guessed:
#   Reconstructed  an event says the whole structure was destroyed (states_whole_destruction) and a rebuilding is
#                  recorded (the same test refine_damage uses), so the collapse is an alteration;
#   Destroyed      a destruction that stays crm:E6_Destruction and whose text says the structure was never rebuilt or
#                  restored, or that nothing of it survived.
# Otherwise the status is left out: a collapse with no word on what followed says nothing about the present.
NEVER_REBUILT = r"never (?:been )?(?:rebuilt|restored|reconstructed)|no historic materials"


def existence_status(name: str, desc: str, classes: tuple[str, ...], rebuilt: bool) -> str | None:
    """'Reconstructed', 'Destroyed' or None for a monument, from one of its events (classes after refine_damage)."""
    if not states_whole_destruction(name, desc):
        return None
    if "DestructionEvent" in classes:
        return "Destroyed" if re.search(NEVER_REBUILT, desc.lower()) else None
    if rebuilt or re.search(REPAIRED, f"{name} {desc}".lower()):
        return "Reconstructed"
    return None


# What a modification modified (crm:P31_has_modified). Events are told in a monument's record, so a renovation, repair
# or rebuilding modifies that monument, unless its name names only a movable object ('Repair of the bell', 'Repair of the
# statue of Maitreya'): then the modified thing is the object, which the event does not identify, and P31 is left out.
MOVABLE = (r"images?|statues?|idols?|mūrti|murti|inscriptions?|stele|bells?|paintings?|chariot|masks?|lamps?|liṅga|"
           r"linga|lingam|sculptures?|icon|flag|vessel|jewel|ornaments?|throne|palanquin|khaḍga|khadga")
BUILT_PART = (rf"{STRUCTURE}|{PART}|hiti|hiṭi|dhārā|dhara|pokhari|pond|courtyard|stupa|stūpa|caitya|chaitya|sataḥ|"
              r"plinth|platform|gate|door|doors|window|windows|toraṇa|torana|complex|site")


def modifies_structure(name: str) -> bool:
    """True unless the modification's name names a movable object and no structure or part of one."""
    n = name.lower()
    return not (re.search(rf"\b({MOVABLE})\b", n) and not re.search(rf"\b({BUILT_PART})", n))


# What a production produced (crm:P108_has_produced). Only the construction of the monument itself: a name that says the
# structure was built ('Initial construction', 'Built', 'Construction') or names the monument's own kind ('Construction
# of the temple' in a temple's record, 'Construction of a new phalcā' in a pāṭī's). A part ('Construction of wall',
# 'Construction of the Entrance'), an object ('… (object number KAT0430-005)', 'Construction of a śivaliṅga'), a
# preparatory step ('Selection of stone for construction', 'Laying the foundations') or a hedged name ('Unknown event
# (probably the construction …)') gives no P108: the event is kept, but what it produced is not this monument.
KIND_WORDS = {  # monument class -> words naming that kind of structure in an event name
    "Temple": r"temple|mandira|mandir|śivālaya|sivalaya|devala|degaḥ|degah|dyaḥchẽ|dyahche",
    "Pati": r"pāṭī|pati|phalcā|phalca|phalchā|phalcha|maṇḍapa|mandapa",
    "Sattal": r"sataḥ|satah|sattal|sattala",
    "Dharmashala": r"dharmaśālā|dharmasala|dharmashala",
    "Chaitya": r"caitya|chaitya|cibhāḥ|cibhah",
    "Stupa": r"stūpa|stupa",
    "BuddhistMonument": r"bāhāḥ|bahah|bahī|bahi|vihāra|vihara|monastery|monastic building",
    "DhungeDhara": r"hiti|hiṭi|dhārā|dhara|waterspout|fountain",
    "Pokhari": r"pokhari|pond|tank",
}
GENERIC_CONSTRUCTION = (r"^(?:the\s+)?(?:initial\s+|original\s+|first\s+)?(?:construction|building|erection|built|"
                        r"establishment)(?:\s+of\s+the\s+(?:monument|structure|building|complex))?[.\s]*$")
NOT_THE_MONUMENT = (rf"\b(?:{PART}|plinths?|platform|doors?|entrance|gate|probably|possibly|unknown|unclear|selection|"
                    rf"foundations?|object number|[a-z]{{3}}\d{{4}}-\d{{3}})\b|\b(?:{MOVABLE})|liṅga|linga")


def produces_monument(name: str, monument_classes) -> bool:
    """True when a production's name says the monument itself was built (see above). The kind word must belong to the
    construction ('construction of a new phalcā', 'temple and rest house construction'), not to another clause
    ('Demolition of the phalcā and construction of a commercial building')."""
    n = name.lower().strip()
    if re.search(GENERIC_CONSTRUCTION, n):
        return True
    if re.search(NOT_THE_MONUMENT, n) or re.search(rf"\b({REPAIR})", n) or "?" in n:
        return False
    kinds = "|".join(KIND_WORDS[c] for c in monument_classes if c in KIND_WORDS)
    if not kinds:
        return False
    build = rf"(?:{CONSTRUCTION})\w*"
    gap = r"(?!(?:in|at|on|near|behind|beside|inside|within|for|of|to|and)\b)[\w’'-]+\s+"  # 'capāḥ in temple premises'
    after = rf"\b{build}\s+(?:of\s+)?(?:(?:the|a|an|new|original|this|its)\s+)*(?:{gap}){{0,2}}?(?:{kinds})"
    before = rf"\b(?:{kinds})\w*\s+(?:(?:and|&)\s+(?:[\w’'-]+\s+){{1,2}})?{build}"
    return re.search(after, n) is not None or re.search(before, n) is not None

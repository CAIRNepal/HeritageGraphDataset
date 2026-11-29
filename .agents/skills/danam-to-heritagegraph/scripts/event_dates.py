"""Event dates from DANAM prose: the CE year an event's own text states, or nothing.

DANAM's event tables carry no dates (date_bce_ce, period and the era columns are empty for all 5,098 events in the
scrape), so a date can only come from the event's description. The rule is deliberately narrow ("blank beats guessed",
AGENTS.md):

  * Only a year written with CE or AD ('1681 CE', 'around 2008 CE'). An era year (NS 801, VS 2074, ŚS 1422) is never
    converted: AGENTS.md forbids back-computing a year the source did not state. A bare number ('the 2015 earthquakes')
    is not read, and neither is a range ('1957–58 CE', 'from 1529 to 1560 CE') or a bound ('before 1403 CE',
    'after 2015 CE'), which does not place the event in that year.
  * Only from a sentence that carries the event's own action: for a renovation, a sentence with renovat/restor/repair …;
    for a construction, built/construct/erect/found …; and so on by class (ACTION). 'This pīṭha sustained damage during
    the earthquake of 2015 CE. The reconstruction …' gives the renovation no date from the first sentence. An event
    with no such class (hg:HistoricalEvent) reads every sentence. In both cases the sentence must also share a content
    word with the event's name, so that a year told about something else in the description is not taken.
  * A year in a clause about another time ('Following the earthquakes of 1934 CE, the temple was renovated') or in a
    sentence that hedges or reports a belief ('probably', 'attributed', 'belief') is not read.
  * Exactly one distinct year among those sentences; two or more years leave the date blank.

The result is a calendar year: the time-span runs from 1 January to 31 December of that year (crm:P82a / crm:P82b),
with the phrase as written in hg:recordedDate and precision Year, or Circa when the text says around / about / circa / c.
"""
import re
import unicodedata

from event_typing import CONSTRUCTION, DAMAGE, DONATION, REPAIR, TRANSFER, WHOLE_LOSS

ACTION = {  # ontology class name -> words one of which must be in the sentence that gives the year
    "Production": rf"{CONSTRUCTION}|found|establish|install|offer",
    "Modification": REPAIR,
    "DestructionEvent": rf"{DAMAGE}|{WHOLE_LOSS}",
    "Alteration": rf"{DAMAGE}|{WHOLE_LOSS}|crack|tilt|fell|fall",
    "Acquisition": rf"{DONATION}|donat|offer|gave|given|present",
    "Formation": r"formation|form|establish|found",
    "TransferOfCustody": rf"{TRANSFER}",
    "Consecration": r"prāṇapratiṣṭhā|pranapratistha|consecrat",
    "Enshrinement": r"enshrin|install",
    "RitualEvent": r"ritual|worship|pūjā|puja|jātrā|jatra|festival|procession|perform|celebrat|offer|bhajan",
    "ConditionAssessment": r"assess|survey|document",
}
QUALIFIER = r"around|about|circa|approximately|c\.|ca\."
# a year with CE/AD, not part of a range ('1957–58 CE', '1650-1700 CE') or a longer number
CE_YEAR = re.compile(rf"(?:\b({QUALIFIER})\s+)?(?<![\d–—-])(?<![\d][–—-])\b(\d{{1,4}})\s*(?:CE|AD|C\.E\.|A\.D\.)(?![\w])"
                     rf"(?!\s*[–—-]\s*\d)")
# the year closes a range ('from 1529 to 1560 CE', 'between 1650 and 1700 CE', '1957–58') or only bounds the event
# ('before 1403 CE', 'after 2015 CE', 'since', 'by', 'until'): not the event's year
_RANGE_BEFORE = re.compile(r"(?:\d\s*(?:CE|AD)?\s*(?:[–—-]|to|until|till|and|or)\s*$)|"
                           r"(?:\b(?:before|after|since|by|until|till|prior to|following|from|between|later than|"
                           r"earlier than|not later than|reign)\s+(?:(?:the|year|years|of)\s+)*$)", re.IGNORECASE)
SENTENCE = re.compile(r"(?<=[.!?।])\s+")


# the year sits in a clause that dates something before or after the event ('Following the earthquakes of 1934 CE, the
# temple was renovated', 'after the one offered in 1957 CE')
_OTHER_TIME_CLAUSE = re.compile(r"\b(?:following|after|before|since|until|till|prior to|preceding|in the wake of|as of|"
                                r"which had|that had|had been|had suffered)\b", re.IGNORECASE)
# a sentence that hedges or reports a belief or an attribution gives no date
HEDGED = re.compile(r"\b(?:if|probably|possibly|perhaps|may|might|likely|attributed|believed|belief|legend|"
                    r"tradition holds|said to|supposedly)\b", re.IGNORECASE)


def _years(sentence: str) -> list[tuple[int, str, bool]]:
    """(year, phrase as written, approximate) for each CE year in a sentence that is not part of a range, a bound, a
    clause about another time, or a hedged sentence."""
    out = []
    if HEDGED.search(sentence):
        return out
    for m in CE_YEAR.finditer(sentence):
        if _RANGE_BEFORE.search(sentence[:m.start(2)]):
            continue
        clause = re.split(r"[,;:(]", sentence[:m.start(2)])[-1]
        if _OTHER_TIME_CLAUSE.search(clause):
            continue
        out.append((int(m.group(2)), m.group(0).strip(), m.group(1) is not None))
    return out


STOP = {"with", "from", "into", "that", "this", "after", "before", "during", "their", "under", "over", "about", "were",
        "which", "event", "events", "unknown"}


def _fold(text: str) -> str:
    """Lower case without diacritics ('Gaṇeśa' -> 'ganesa')."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def _name_stems(name: str) -> set[str]:
    """First five letters of each content word (four letters or more) of the event name."""
    return {w[:5] for w in re.findall(r"[a-z]{4,}", _fold(name)) if w not in STOP}


def _shares_name_word(sentence: str, stems: set[str]) -> bool:
    return any(w[:5] in stems for w in re.findall(r"[a-z]{4,}", _fold(sentence)))


def stated_year(name: str, desc: str, classes) -> tuple[int, str, bool] | None:
    """(year, phrase as written, approximate) when the event's own text states exactly one CE year, else None.
    A sentence counts only if it carries the event's action (by class) and shares a content word with the event's name
    ('The plinths of the temple were renovated in 1719 CE' for 'Renovation of the Plinths'); a year told about something
    else in the same description ('a copperplate … records the belief that … in 500 CE') gives no date."""
    actions = [ACTION[c] for c in classes if c in ACTION]
    stems = _name_stems(name)
    sentences = [name] + [s for s in SENTENCE.split(desc or "") if _shares_name_word(s, stems)]
    if actions:
        pattern = re.compile(rf"\b({'|'.join(actions)})", re.IGNORECASE)
        sentences = [s for s in sentences if pattern.search(s)]
    found = [y for s in sentences for y in _years(s)]
    if not found or len({y for y, _, _ in found}) != 1:
        return None
    year = found[0][0]
    if not 1 <= year <= 2100:
        return None
    approximate = any(a for _, _, a in found)
    phrase = next((p for _, p, a in found if a), found[0][1])
    return year, phrase, approximate

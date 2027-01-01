"""Page « Que puis-je demander ? » : chaque exemple affiché est une phrase qu'Apex comprend vraiment."""

import re

import aide
import i18n
import questions as q

ORDERS = (q.fuel_command, q.repair_command, q.compound_command, q.cancel_command)


def _understood(text: str) -> bool:
    t = q.fix_mishearing(q._norm(re.sub(r"\s*\(.*\)", "", text)))
    if any(re.search(p, t) for p, _ in q.TOPICS) or any(re.search(p, t) for p, _ in q.CHAT):
        return True
    if any(re.search(p, t) for p, _ in q.COMMANDS) or re.search(q.RACE_FUEL_RX, t):
        return True
    if any(f(t) for f in ORDERS) or q.tyre_command(t, None) or q.amount_command(t, None):
        return True
    if any(re.search(p, t) for p in (q.STRAT_AUTO, q.STRAT_SAVE, q.STRAT_PUSH, q.STRAT_N)):
        return True
    if re.search(r"ratio|\btrafic\b", t):  # ratio d'essence et trafic : traités en tête de answer()
        return True
    return q._wanted_place(t) is not None  # « où est P5 ? », « à combien est P3 ? »


def test_tous_les_exemples_sont_compris():
    i18n.set_lang("fr")
    pas_compris = [e for _, _, ex in aide.sections() for e in ex if not _understood(e)]
    assert pas_compris == []


def test_page_et_reponse_radio():
    i18n.set_lang("fr")
    assert "combien de temps pour réparer" in aide.page().lower()
    assert "combien de temps pour réparer" in aide.spoken()
    assert "pour réparer" in q._help(None)

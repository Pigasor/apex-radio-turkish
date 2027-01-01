"""Tuto (mode découverte), version du 22/12 : fenêtre au lancement, course de 5 minutes, rien d'autre que le tuto."""

import re

import i18n
from decouverte import GAP, GAP_TRACK, GARAGE, TOTAL, TRACK, TRY_WINDOW, WARMUP_GREEN, Decouverte
from telemetry import Snapshot


def _d(tmp_path):
    i18n.set_lang("fr")
    return Decouverte(tmp_path / "decouverte.json")


def _garage():
    s = Snapshot()
    s.connected = True
    return s


def _track(laps=1, session="course"):
    s = Snapshot()
    s.connected = s.on_track = True
    s.track, s.session, s.laps_done, s.speed, s.game_phase = "Spa", session, laps, 150.0, 5
    s.best_lap = 120.0
    return s


def test_fenetre_au_lancement_puis_plus_tard(tmp_path):
    d = _d(tmp_path)
    assert d.info()["ask"] and not d.on
    assert d.tick(_garage(), now=100) is None  # sans réponse, l'ingé ne dit rien
    d.later()
    d2 = Decouverte(tmp_path / "decouverte.json")
    assert not d2.info()["ask"] and not d2.on  # plus redemandé : il est dans les Réglages


def test_tuto_en_entier(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    t0 = d.tick(_garage(), now=1)
    assert "au garage" in t0 and "week-end" not in t0  # 23/12 : la course se lance à la fin du garage, pas avant
    t = d.tick(_garage(), now=1 + GAP)
    assert "radio check" in t and d.info()["step"] == 1
    assert "dis la phrase" in d.info()["hint"]
    reply, prefix = d.heard("R2 Tech", now=12)  # « radio check » mal reconnu : compte quand même (23/12)
    assert reply is None and prefix
    assert "Réglages" in d.tick(_garage(), now=12 + GAP + 1) and "voix" in d.info()["steps"][1]["text"]
    d.skip(30)  # « ouvre les Réglages » (testé à part)
    now = 30.0
    said = []
    for _ in range(12):
        now += TRY_WINDOW + GAP
        x = d.tick(_garage(), now=now)
        if x:
            said.append(x)
        if d.cur:
            d.skip(now)
    assert len(said) == len(GARAGE) - 2  # le reste du garage, puis on attend la piste
    assert "lance un week-end de course avec une course de 5 minutes" in said[-1]  # dernière étape du garage
    assert "week-end de course" in d.info()["hint"]
    s = _track()
    now += 100
    assert d.tick(s, now=now) is None  # juste après le départ : on laisse piloter
    assert d.muting()  # pendant le tuto, le reste de la radio se tait
    now += WARMUP_GREEN + 1
    said = []
    for _ in range(60):
        now += TRY_WINDOW + GAP_TRACK
        x = d.tick(s, now=now)
        if x:
            said.append(x)
        if d.cur:
            d.skip(now)
    assert len(said) == len(TRACK) and "essence" in said[0] and "radio normale" in said[-1]
    assert not d.muting()  # fin de course : la radio normale reprend
    assert "reviens au garage" in d.info()["hint"]
    for _ in range(20):
        now += TRY_WINDOW + GAP
        x = d.tick(_garage(), now=now)
        if x:
            said.append(x)
        if d.cur:
            d.skip(now)
    # 23/12 au soir (Laurent) : après la course, le setup d'abord, puis débrief, comparer, relais, overlays
    after = said[len(TRACK) :]
    assert "Atelier setup" in after[0] and "changerais au setup" in after[1] and "débrief" in after[2]
    assert "Comparer" in after[3] and "Relais" in after[4] and "Overlays" in after[5]
    assert "site Apex Radio" in after[6] and "Relier mon compte" in after[6]  # 24/12 : faire connaître le site
    assert "Fin du tuto" in after[-1] and not d.on
    assert d.info()["passed"] == TOTAL


def test_toutes_les_etapes_presentees_meme_deja_utilisees(tmp_path):
    d = _d(tmp_path)
    d.heard("combien d'essence", now=5)
    d.page("atelier")
    d.start(now=0)
    d.shown |= set(GARAGE)
    d.tick(_garage(), now=1)
    s = _track(session="essais")
    assert "essence" in d.tick(s, now=10 + GAP_TRACK)  # 23/12 : présentée quand même


def test_setup_selon_le_jeu(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE) | set(TRACK) | {15, 16, 18, 19}
    g = _garage()
    g.game = "acevo"
    d.tick(g, now=1)
    assert "conseille à la radio" in d.tick(g, now=1 + GAP)


def test_jamais_quand_la_radio_parle(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    assert d.tick(_garage(), now=100, quiet=False) is None


def test_commandes_du_tuto(tmp_path):
    d = _d(tmp_path)
    r, _ = d.heard("qu'est-ce que tu sais faire ?")
    assert "lance le tuto" in r
    assert d.heard("lance le tuto")[0] and d.on
    assert "Réglages" in d.heard("arrête le tuto")[0] and not d.on
    d.done.add(1)
    d.heard("recommence le tuto")
    assert d.on and d.done == set()


def test_pages(tmp_path):
    d = _d(tmp_path)
    d.page("debrief", now=250)
    assert 15 in d.done and d.info()["done"] == 1 and d.info()["total"] == TOTAL


def test_ordres_du_stand_seulement_sur_lmu(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE) | (set(TRACK) - {14, 30, 31})
    s = _track(session="essais")
    s.game = "acevo"
    d.tick(s, now=1)
    t = d.tick(s, now=1 + GAP_TRACK)
    assert "quand est-ce que je rentre" in t and "radio normale" in t  # 30 et 31 sautées hors LMU
    assert d.info("acevo")["total"] == TOTAL - 3  # 30, 33 et 31 : ordres du menu des stands, LMU seulement
    d2 = _d(tmp_path / "b")
    d2.start(now=0)
    d2.shown |= set(GARAGE) | (set(TRACK) - {30, 31})
    s.game = "lmu"
    d2.tick(s, now=1)
    assert "deux avant" in d2.tick(s, now=1 + GAP_TRACK)


def test_silence_puis_reparle_et_pages_a_ouvrir(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= {1, 21, 2, 22}
    d.tick(_garage(), now=1)
    assert "silence" in d.tick(_garage(), now=1 + GAP)
    assert d.heard("silence", now=12)[1]  # félicité
    assert "reparle" in d.tick(_garage(), now=12 + GAP)
    assert "À toi" in d.tick(_garage(), now=12 + GAP + TRY_WINDOW + 1)  # pas fait : la consigne revient
    d.heard("quelle météo", now=60)  # mauvaise phrase
    assert "Pas tout à fait" in d.tick(_garage(), now=60 + 5)
    assert "étape suivante" in d.tick(_garage(), now=60 + 5 + TRY_WINDOW + 1)  # 2e rappel : on peut passer
    assert "suite" in d.heard("étape suivante", now=120)[0]
    assert d.wake  # « reparle » jamais réussi : la radio est rallumée
    d.shown |= set(TRACK) | {4}
    t = d.tick(_garage(), now=200)  # après la course : le setup d'abord (23/12 au soir)
    assert "ouvre la page Atelier setup" in t and "tableau de bord" in d.info()["hint"]
    d.page("atelier", now=250)
    assert d.cur is None and d._lead
    t = d.tick(_garage(), now=300)
    assert t.split(" ")[0] in ("Parfait,", "Nickel", "Exactement.", "Voilà,") and "changerais au setup" in t


def test_reglages_a_ouvrir_et_texte_affiche(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.shown.add(1)
    d.tick(_garage(), now=1)
    assert d.info()["text"] == ""  # rien d'annoncé encore : pas de phrase sur l'écran
    assert "roue dentée" in d.tick(_garage(), now=1 + GAP)
    assert "tableau de bord" in d.info()["hint"] and "Réglages" in d.info()["text"]
    d.page("reglages", now=150)
    assert d.cur is None
    assert d.tick(_garage(), now=200).startswith(("Parfait", "Nickel", "Exactement", "Voilà"))


def test_tuto_seulement_fr_en(tmp_path):
    d = _d(tmp_path)
    i18n.set_lang("de")
    try:
        assert not d.info()["ask"] and not d.info()["available"]
    finally:
        i18n.set_lang("fr")


def test_etape_en_attente_gardee_au_redemarrage(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.tick(_garage(), now=1)
    d.tick(_garage(), now=1 + GAP)
    assert d.cur == 1
    d2 = Decouverte(tmp_path / "decouverte.json")
    assert d2.cur == 1  # redite tout de suite (« À toi. »), pas sautée
    assert "radio check" in d2.tick(_garage(), now=5)


def test_arret_apres_silence_rallume_la_radio(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.done.add(3)
    d.stop()
    assert d.wake


def test_course_finie_avant_la_fin_du_tuto(tmp_path):
    """23/12 (2e essai) : la course de 5 minutes s'est finie avant les dernières étapes de piste, le tuto restait bloqué."""
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE) | set(TRACK[:-2])
    d.tick(_garage(), now=1)  # « on reprend le tuto »
    s = _track()
    s.finish_status, s.speed = 1, 50.0  # drapeau à damier : tour de rentrée, au ralenti
    assert s.done
    assert d.tick(s, now=1 + GAP_TRACK) and d.cur == TRACK[-2]
    d.skip(now=10)
    t = d.tick(_garage(), now=10 + GAP_TRACK)  # rentré au garage (ou session quittée) : on finit ici
    assert t.startswith("On termine les dernières étapes ici") and d.cur == TRACK[-1]
    assert "radio normale" not in t and "Lance un week-end" not in d.info()["hint"]
    d.skip(now=40)
    t = d.tick(_garage(), now=40 + GAP)
    assert "Atelier setup" in t and not t.startswith("On termine")  # puis la fin du tuto au garage, setup d'abord


def test_etape_suivante_quand_rien_n_est_en_attente(tmp_path):
    """« Étape suivante » sans étape en attente : la suivante est dite tout de suite, même hors de son moment."""
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE)
    d.tick(_garage(), now=1)
    assert d.tick(_garage(), now=100) is None  # étape de piste : on attend la piste
    assert "suite" in d.heard("étape suivante", now=101)[0]
    assert "essence" in d.tick(_garage(), now=102)


def test_ou_je_perds_du_temps_attend_un_tour(tmp_path):
    """Sans tour complet, « où je perds du temps » attend : les étapes d'après passent avant (au lieu de tout bloquer)."""
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE) | set(TRACK[: TRACK.index(8)])
    d.tick(_garage(), now=1)
    s = _track(laps=0)
    s.best_lap = None
    assert d.tick(s, now=2) is None  # départ : on laisse piloter
    t = d.tick(s, now=2 + WARMUP_GREEN + GAP_TRACK)
    assert "conseils" in t and 8 not in d.shown
    s.laps_done, s.best_lap = 1, 110.0
    assert "où je perds du temps" in d.tick(s, now=40)


def test_partie_piste_plus_rapide():
    """23/12 (2e essai) : « on peut aller un peu plus vite dans les explications pendant la course »."""
    from decouverte import GAP_AFTER_TRY_TRACK, TRY_WINDOW_TRACK

    assert GAP_TRACK <= 6 and GAP_AFTER_TRY_TRACK <= 2 and TRY_WINDOW_TRACK <= 20 and WARMUP_GREEN <= 10


def test_accueil_dit_une_seule_fois(tmp_path):
    """23/12 : deux demandes à la suite (double clic) : « C'est parti pour le tuto » dit deux fois."""
    d = _d(tmp_path)
    d.start(now=0)
    assert "C'est parti" in d.tick(_garage(), now=1)
    d.start(now=3)
    assert not (d.tick(_garage(), now=4) or "").startswith("C'est parti")


def test_repare_le_compte_pour_reparle(tmp_path):
    """23/12 : « reparle » compris « Répare-le » : l'étape doit passer quand même."""
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= {1, 21, 2, 22, 3}
    d.tick(_garage(), now=1)
    assert "reparle" in d.tick(_garage(), now=1 + GAP)
    assert d.heard("Repare-le.", now=20)[1]  # félicité
    assert d.cur is None and 32 in d.done


def test_reprise_au_garage_avant_la_piste(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE)
    d.save()
    d2 = Decouverte(tmp_path / "decouverte.json")  # Apex relancé
    d2.intro = True
    t = d2.tick(_garage(), now=1)
    assert "On reprend" in t and "lance un week-end de course" in t


def test_setup_tout_de_suite_apres_la_course(tmp_path):
    from decouverte import AFTER

    assert AFTER[:2] == [17, 29] and AFTER[-1] == 20  # 23/12 au soir : « passer par le setup avant »
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE) | set(TRACK)
    d.done |= set(GARAGE) | set(TRACK)
    d.tick(_garage(), now=1)  # (accueil)
    t = d.tick(_garage(), now=1 + GAP)
    assert t.startswith("Maintenant, le setup") and d.cur == 17  # on attend qu'il ouvre la page


def test_page_deja_ouverte_pas_d_attente(tmp_path):
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE) | set(TRACK)
    d.page("atelier")  # l'atelier s'est ouvert tout seul au drapeau à damier
    d.tick(_garage(), now=1)
    assert "Atelier setup" in d.tick(_garage(), now=1 + GAP)
    assert d.cur is None  # rien à attendre : la question du setup vient juste après
    assert "changerais au setup" in d.tick(_garage(), now=1 + 2 * GAP)


def test_briefing_au_garage(tmp_path):
    """23/12 au soir : au garage, « quelle météo » n'avait pas encore de réponse -> « fais-moi le briefing »."""
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= {1, 21}
    d.tick(_garage(), now=1)
    assert "fais-moi le briefing" in d.tick(_garage(), now=1 + GAP) and d.cur == 2
    assert d.heard("Fais-moi le briefing.", now=20)[1] and 2 in d.done


def test_annuler_juste_apres_le_changement_de_pneus(tmp_path):
    """23/12 au soir (Laurent) : après « change les pneus », l'étape d'après montre qu'on peut aussi annuler."""
    assert TRACK.index(33) == TRACK.index(30) + 1
    d = _d(tmp_path)
    d.start(now=0)
    d.shown |= set(GARAGE) | (set(TRACK) - {30, 33, 31})
    s = _track(session="essais")
    d.tick(s, now=1)
    assert "deux avant" in d.tick(s, now=1 + GAP_TRACK)
    assert d.heard("change les deux pneus avant", now=10)[1]
    t = d.tick(s, now=10 + GAP_TRACK)
    assert "annule le changement de pneus" in t and d.cur == 33
    assert d.heard("annule le changement de pneus", now=20)[1] and 33 in d.done
    import questions

    assert re.search(questions.CANCEL, questions._norm("annule le changement de pneus"))  # la phrase proposée marche
    assert re.search(questions.CANCEL, questions._norm("cancel the tyre change"))


def test_etape_du_site_sautee_si_deja_relie(tmp_path, monkeypatch):
    import decouverte

    d = _d(tmp_path)
    assert 34 in decouverte.AFTER and d.info()["total"] == TOTAL
    monkeypatch.setattr(decouverte, "_site_linked", lambda: True)
    assert d.info()["total"] == TOTAL - 1 and 34 not in [x["n"] for x in d.info()["steps"]]


def test_arret_juste_apres_les_pneus():
    """24/12 (Laurent) : « annule le changement de pneus » ne changeait rien, la séance était déjà finie (damier)."""
    assert TRACK[:6] == [5, 6, 14, 30, 33, 31]


def test_menu_des_stands_ferme_apres_le_damier():
    import pitmenu

    s = _track(session="essais")
    assert pitmenu.orders_open(s)
    s.finish_status = 1  # drapeau à damier : séance finie
    assert s.done and not pitmenu.orders_open(s)

"""iRacing (branche reprise le 14/12) : lecture des infos de séance, spotter, pace car, ordres de stand."""

import alerts
import iracing

YAML = """WeekendInfo:
 TrackName: spa
 TrackDisplayName: Circuit de Spa-Francorchamps
 TrackConfigName: Grand Prix Pits
 TrackLength: 6.93 km
 TrackPitSpeedLimit: 60.00 kph
 IsFixedSetup: 0
 WeekendOptions:
  NumStarters: 20
SessionInfo:
 Sessions:
 - SessionNum: 0
   SessionType: Practice
   SessionLaps: unlimited
 - SessionNum: 1
   SessionType: Race
   SessionLaps: 25
   SessionTime: unlimited
DriverInfo:
 DriverCarIdx: 3
 DriverCarFuelMaxLtr: 100.0
 Drivers:
 - CarIdx: 3
   UserName: Laurent J
   CarScreenName: Porsche 911 GT3 R
   CarClassShortName: GT3
"""


def test_infos_de_seance():
    info = iracing.parse_session(YAML)
    wk = info["WeekendInfo"]
    assert wk["TrackDisplayName"] == "Circuit de Spa-Francorchamps" and wk["NumStarters"] == "20"
    sess = info["SessionInfo"]["_Sessions"]
    assert [x["SessionType"] for x in sess] == ["Practice", "Race"] and sess[1]["SessionLaps"] == "25"
    assert info["DriverInfo"]["_Drivers"][0]["CarScreenName"] == "Porsche 911 GT3 R"
    assert iracing._num("6.93 km") == 6.93 and iracing._session("Race") == ("course", 10)


def test_spotter_avec_l_info_du_jeu():
    dit = []
    sp = alerts.Spotter(type("V", (), {"say": lambda self, m, spot=False: dit.append(m)})())
    import time

    t = time.monotonic()
    for k in range(10):
        sp.feed({"lr": 2, "speed": 40, "me": (0, 0), "others": [], "t": t + k * 0.05})
        time.sleep(0.03)
    assert dit and dit[-1] == "À gauche !"
    for k in range(3):
        sp.feed({"lr": 5, "speed": 40, "me": (0, 0), "others": [], "t": 0})
        time.sleep(0.03)
    assert dit[-1] == "Deux à gauche !"


def test_ordres_de_stand_hors_windows():
    assert iracing.pit_command(iracing.PIT_FUEL, 10) is False
    # 28/12 : sans ordre du pilote, les pneus sont gardés (iRacing les cochait tout seul)
    assert len(iracing.set_pit(None, None)) == 1

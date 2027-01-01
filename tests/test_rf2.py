"""rFactor 2 : les données du module de The Iron Wolf lues par la lecture de LMU (sans le jeu)."""

import rf2


class FakePage:
    def __init__(self, obj):
        self.obj = obj

    def open(self):
        return True

    def read(self, cls):
        return self.obj


def _put(arr, text: bytes):
    for k, ch in enumerate(text):
        arr[k] = ch


def _buffers():
    R = rf2._rf2()
    t, s = R.rF2Telemetry(), R.rF2Scoring()
    info = s.mScoringInfo
    _put(info.mTrackName, b"Spa")
    info.mNumVehicles = 2
    info.mLapDist = 7000.0
    info.mCurrentET, info.mEndET = 100.0, 1000.0
    info.mSession, info.mGamePhase = 10, 5
    for i, (name, place, me) in enumerate((("Moi", 2, 1), ("Lui", 1, 0))):
        v = s.mVehicles[i]
        v.mID = i + 10
        _put(v.mDriverName, name.encode())
        _put(v.mVehicleName, b"Porsche 911 GT3 R")
        _put(v.mVehicleClass, b"GT3")
        v.mPlace, v.mIsPlayer, v.mTotalLaps, v.mLapDist = place, me, 3, 3000.0 + 500 * i
        v.mBestLapTime = v.mLastLapTime = 138.0 + i
        v.mTimeBehindLeader = 2.5 if me else 0.0
    t.mNumVehicles = 2
    for i in range(2):
        tv = t.mVehicles[i]
        tv.mID = 11 - i  # ordre différent du classement
        tv.mFuel, tv.mFuelCapacity = 60.0, 110.0
        for w in tv.mWheels:
            w.mBrakeTemp = 673.15  # kelvins dans rF2, comme LMU (vérifié en jeu le 18/12)
            w.mTemperature[0] = w.mTemperature[1] = w.mTemperature[2] = 358.15
            w.mTireInnerLayerTemperature[0] = w.mTireInnerLayerTemperature[1] = w.mTireInnerLayerTemperature[2] = 358.15
            w.mWear = 0.9
    t.mVehicles[1].mFuel = 42.0  # la voiture du joueur (mID 10) est la 2e de la télémétrie
    return t, s


def test_lecture_rf2(monkeypatch):
    t, s = _buffers()
    src = rf2.RF2Source()
    for d in (src._mm, src._fast):
        d.tel, d.sco = FakePage(t), FakePage(s)
    monkeypatch.setattr(src, "alive", lambda: True)
    snap = src.read()
    assert snap.game == "rf2" and snap.track == "Spa (rF2)" and snap.on_track
    assert snap.fuel == 42.0 and snap.position == 2 and snap.class_position == 2
    assert abs(snap.brake_temp[0] - 400.0) < 0.01 and abs(snap.tyre_temp[0] - 85.0) < 0.01 and snap.tyre_opt == 85.0
    assert snap.ahead and snap.ahead["name"] == "Lui" and abs(snap.gap_class_ahead - 2.5) < 0.01
    assert src.spot_sample()["me"] is not None


def test_installation_du_module(tmp_path):
    import json

    game = tmp_path / "rFactor 2"
    (game / "Bin64").mkdir(parents=True)
    dll = tmp_path / rf2.DLL
    dll.write_bytes(b"MZ module")
    assert rf2.install_plugin(game, dll) == "module copié, module activé"
    assert (game / "Bin64" / "Plugins" / rf2.DLL).read_bytes() == b"MZ module"
    cfg = json.loads((game / "UserData" / "player" / "CustomPluginVariables.JSON").read_text(encoding="utf-8"))
    assert cfg[rf2.DLL][" Enabled"] == 1
    assert rf2.install_plugin(game, dll) == ""  # déjà fait : rien


def test_module_deja_la_et_reglages_gardes(tmp_path):
    import json

    game = tmp_path / "rFactor 2"
    (game / "Bin64" / "Plugins").mkdir(parents=True)
    (game / "Bin64" / "Plugins" / rf2.DLL).write_bytes(b"version de Crew Chief")
    p = game / "UserData" / "player"
    p.mkdir(parents=True)
    (p / "CustomPluginVariables.JSON").write_text(
        json.dumps({rf2.DLL: {" Enabled": 0, "EnableDirectMemoryAccess": 1}, "Autre.dll": {" Enabled": 1}}), encoding="utf-8"
    )
    assert rf2.install_plugin(game, tmp_path / "absent.dll") == "module activé"
    assert (game / "Bin64" / "Plugins" / rf2.DLL).read_bytes() == b"version de Crew Chief"  # jamais remplacé
    cfg = json.loads((p / "CustomPluginVariables.JSON").read_text(encoding="utf-8"))
    assert cfg[rf2.DLL][" Enabled"] == 1 and cfg[rf2.DLL]["EnableDirectMemoryAccess"] == 1 and cfg["Autre.dll"] == {" Enabled": 1}
    assert (p / "CustomPluginVariables.JSON.avant_apex").exists()

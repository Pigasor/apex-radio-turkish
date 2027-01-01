"""Mode équipier : pas de faux « c'est X qui roule » en ligne quand un inconnu a la même voiture que toi."""

import json
from types import SimpleNamespace as NS

import paths
import telemetry


def _veh(i, driver, car, place=1):
    return NS(
        mID=i,
        mDriverName=driver.encode(),
        mVehicleName=car.encode(),
        mVehicleClass=b"LMP2",
        mControl=2,
        mIsPlayer=False,
        mPlace=place,
        mTotalLaps=0,
        mLastLapTime=0.0,
        mBestLapTime=0.0,
        mTimeBehindLeader=0.0,
        mLapsBehindLeader=0,
        mInPits=0,
        mNumPitstops=0,
        mLastSector1=0.0,
        mLastSector2=0.0,
        mFlag=0,
        mNumPenalties=0,
    )


def _data(vehs, session=10):
    info = NS(mNumVehicles=len(vehs), mGamePhase=5, mGameMode=2, mTrackName=b"Fuji", mSession=session, mEndET=0.0, mCurrentET=0.0)
    d = NS(scoring=NS(vehScoringInfo=vehs), telemetry=NS(activeVehicles=0, telemInfo=[]))
    return d, info


def _src(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA", tmp_path)
    (tmp_path / "equipe.json").write_text(json.dumps({"vehicle": "Proton #9", "track": "Fuji", "t": 9e12}), encoding="utf-8")
    src = telemetry.LMUSource.__new__(telemetry.LMUSource)
    src._me_name = "Moi"
    return src


def test_inconnu_meme_voiture_en_solo(tmp_path, monkeypatch):
    monkeypatch.setattr(telemetry, "TEAM_ON", False)
    src = _src(tmp_path, monkeypatch)
    assert src._team_watch(*_data([_veh(3, "Inconnu", "Proton #9")])) is None


def test_coequipier_meme_seance(tmp_path, monkeypatch):
    monkeypatch.setattr(telemetry, "TEAM_ON", False)
    src = _src(tmp_path, monkeypatch)
    src._team_id = (10, 7)  # j'ai roulé dans cette séance avec la voiture n° 7
    tm = src._team_watch(*_data([_veh(3, "Inconnu", "Proton #9"), _veh(7, "Guillaume", "Proton #9")]))
    assert tm and tm["driver"] == "Guillaume"


def test_planning_relais_nom_unique(tmp_path, monkeypatch):
    monkeypatch.setattr(telemetry, "TEAM_ON", True)
    monkeypatch.setattr(telemetry, "TEAM_DRIVERS", [])
    src = _src(tmp_path, monkeypatch)
    tm = src._team_watch(*_data([_veh(3, "Guillaume", "Proton #9")]))
    assert tm and tm["driver"] == "Guillaume"
    src2 = _src(tmp_path, monkeypatch)
    assert src2._team_watch(*_data([_veh(3, "A", "Proton #9"), _veh(4, "B", "Proton #9")])) is None


def test_numero_repris_par_une_autre_voiture(tmp_path, monkeypatch):
    """11/12 : Laurent quitte sa LMP2, son numéro est repris par une BMW GT3 : ce n'est pas un coéquipier."""
    monkeypatch.setattr(telemetry, "TEAM_ON", False)
    src = _src(tmp_path, monkeypatch)
    src._team_id = (10, 7)
    assert src._team_watch(*_data([_veh(7, "Samy Khames", "BMW GT3 #397")])) is None


def test_carte_et_meteo_en_mode_equipier(tmp_path, monkeypatch):
    """20/12 (Laurent, 6 h) : planning des relais pendant le relais du coéquipier, carte sans voitures et météo à 0°."""
    v = _veh(7, "Paul Personne", "Proton #9")
    v.mPos, v.mLapDist, v.mSector = NS(x=120.0, y=0.0, z=-40.0), 1500.0, 1
    d, info = _data([v])
    info.mRaining, info.mAvgPathWetness, info.mAmbientTemp, info.mTrackTemp, info.mLapDist = 0.0, 0.1, 14.0, 22.0, 3000.0
    s = telemetry.Snapshot()
    telemetry.LMUSource._spectator_fill(s, d, info)
    assert (s.air_temp, s.track_temp) == (14.0, 22.0)
    assert s.cars[0]["x"] == 120.0 and s.cars[0]["name"] == "Paul Personne" and s.cars[0]["f"] == 0.5
    import trackmap

    monkeypatch.setattr(trackmap, "MAPS", tmp_path)

    s.track, s.team = "Fuji", {"driver": "Paul Personne"}
    m = trackmap.TrackMap()
    m.update(s)  # ne plante pas (clé « s » présente)
    assert sum(m.count) == 1

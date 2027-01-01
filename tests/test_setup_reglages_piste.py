"""19/12 (un pilote) : le TC Cut et le TC Slip réglés en piste sont repris dans le fichier Apex, comme le TC et l'ABS."""

import i18n
import setups
from behavior import Behavior


def _ws(tmp_path):
    i18n.set_lang("fr")
    svm = "\n".join(
        [
            'VehicleClassSetting="Oreca_07 LMP2"',
            'Notes=""',
            "[CONTROLS]",
            "TractionControlMapSetting=4//4",
            "AntilockBrakeSystemMapSetting=0//N/A",
            "TCPowerCutMapSetting=3//3",
            "TCSlipAngleMapSetting=2//2",
        ]
    )
    p = tmp_path / "mon.svm"
    p.write_text(svm, encoding="utf-8")
    return setups.Workshop({"setups_dir": str(tmp_path)}), setups.Setup(p)


def test_tc_cut_et_slip_repris(tmp_path):
    ws, s = _ws(tmp_path)
    out = {c["key"]: c["to"] for c in ws._live(s, {"tc": 6, "tccut": 5, "tcslip": 0})}
    assert out == {"TractionControlMapSetting": 6, "TCPowerCutMapSetting": 5, "TCSlipAngleMapSetting": 0}


def test_rien_si_deja_bon(tmp_path):
    ws, s = _ws(tmp_path)
    assert ws._live(s, {"tc": 4, "tccut": 3, "tcslip": 2}) == []


def test_lecture_en_piste():
    b = Behavior.__new__(Behavior)
    b.ctrl, b.ctrl_track = {"tc": 5, "tccut": 0, "tcslip": 3, "bias": 0.45}, "Le Mans"
    out = b.live_controls("Le Mans")
    assert out["tccut"] == 0 and out["tcslip"] == 3 and out["tc"] == 5

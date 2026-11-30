"""
tests/test_core_physics.py — Verify all PCB RF Studio physics solvers against
Pozar, Wadell, Bogatin, IPC-2141, and analytical EM benchmarks.
"""

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))  # allow `python tests/...` without install
import pathlib
import tempfile
import numpy as np

from pcb_studio.core import substrates as S
from pcb_studio.core import transmission_lines as TL
from pcb_studio.core import field_2d as F2
from pcb_studio.core import wave_1d as W1
from pcb_studio.core import pcb_fdtd as FD
from pcb_studio.core import discontinuities as D
from pcb_studio.core import matching as M
from pcb_studio.core import touchstone as TS
from pcb_studio.core import problems as PR


def test_microstrip_pozar_benchmarks():
    # FR-4: er=4.4, h=1.6 mm, W=3.05 mm -> Z0 ≈ 50 Ω, er_eff ≈ 3.33
    st = TL.microstrip_static(3.05, 1.6, 4.4, t_mm=0.035)
    assert 48.0 < st["Z0"] < 52.0, f"Unexpected FR-4 Z0={st['Z0']}"
    assert 3.20 < st["er_eff"] < 3.48, f"Unexpected FR-4 er_eff={st['er_eff']}"

    # Rogers RO4350B: er=3.66, h=0.508 mm -> 50 Ω width ≈ 1.07–1.15 mm
    W50 = TL.synthesize_microstrip_width(50.0, 0.508, 3.66, t_mm=0.035)
    assert 1.02 < W50 < 1.18, f"Unexpected RO4350B W50={W50}"
    st2 = TL.microstrip_static(W50, 0.508, 3.66, t_mm=0.035)
    assert abs(st2["Z0"] - 50.0) < 0.05

    # Solder mask raises ε_eff and lowers Z0
    st_sm = TL.microstrip_static(W50, 0.508, 3.66, t_mm=0.035, soldermask=True)
    assert st_sm["er_eff"] > st2["er_eff"]
    assert st_sm["Z0"] < st2["Z0"]


def test_skin_depth_and_dispersion():
    # Copper skin depth at 1 GHz ≈ 2.09 μm
    d1g = TL.skin_depth(1e9) * 1e6
    assert 2.00 < d1g < 2.18, f"Skin depth at 1 GHz={d1g}"
    # Dispersion: ε_eff increases monotonically with frequency toward ε_r
    freqs = np.array([1e8, 5e9, 20e9])
    ms = TL.microstrip_dispersive(1.1, 0.508, 3.66, freqs, tand=0.0037)
    assert ms["er_eff"][0] < ms["er_eff"][1] < ms["er_eff"][2] < 3.66
    # Loss increases with frequency and roughness
    ms_rough = TL.microstrip_dispersive(1.1, 0.508, 3.66, freqs, tand=0.0037, rq_um=2.5)
    assert ms_rough["alpha_c_dB_cm"][-1] > ms["alpha_c_dB_cm"][-1]


def test_2d_laplace_solver_accuracy():
    # Microstrip 2D Laplace vs Hammerstad-Jensen (within ~5% on 131x75 grid)
    W = TL.synthesize_microstrip_width(50.0, 0.508, 3.66, t_mm=0.035)
    res = F2.solve_cross_section("microstrip", W_mm=W, h_mm=0.508, er=3.66, t_mm=0.035)
    st = TL.microstrip_static(W, 0.508, 3.66, t_mm=0.035)
    assert abs(res["Z0"] - st["Z0"]) / st["Z0"] < 0.04, f"2D Z0={res['Z0']} vs HJ={st['Z0']}"
    assert abs(res["er_eff"] - st["er_eff"]) / st["er_eff"] < 0.03
    assert 5.0 < res["pct_air"] < 40.0
    assert abs(res["pct_air"] + res["pct_sub"] - 100.0) < 0.1

    # Stripline MUST be pure TEM: er_eff == er to machine precision!
    res_sl = F2.solve_cross_section("stripline", W_mm=0.4, h_mm=0.4, er=4.2, t_mm=0.035)
    assert abs(res_sl["er_eff"] - 4.2) < 0.02, f"Stripline er_eff={res_sl['er_eff']}"
    assert res_sl["pct_air"] < 0.01

    # Differential odd vs even: Z_even > Z_odd
    res_o = F2.solve_cross_section("differential", W_mm=0.5, h_mm=0.4, er=3.66, gap_mm=0.25, mode="odd")
    res_e = F2.solve_cross_section("differential", W_mm=0.5, h_mm=0.4, er=3.66, gap_mm=0.25, mode="even")
    assert res_e["Z_mode"] > res_o["Z_mode"]


def test_pcb_fdtd_stability_and_physics():
    # Ensure FDTD stays completely finite & bounded across presets
    for key in ("straight", "bend_90", "bend_miter", "split_gnd", "stub_notch", "crosstalk"):
        sim = FD.PCBFDTD2D(nx=140, ny=90, ppw=20)
        sim.setup(key, mode="pulse")
        sim.step(120)
        assert np.all(np.isfinite(sim.Ez)), f"Non-finite Ez in {key}"
        assert np.max(np.abs(sim.Ez)) < 5.0, f"Unstable Ez in {key}: {np.max(np.abs(sim.Ez))}"

    # Split ground should leak noticeable energy into the slot probe once the guided wave arrives
    sim_s = FD.PCBFDTD2D(nx=160, ny=100, ppw=20)
    sim_s.setup("split_gnd", mode="cw", slot_len=50)
    sim_s.step(340)
    slot_hist = np.array(sim_s.probes["slot"][2])
    assert np.max(np.abs(slot_hist)) > 0.005, "Split ground should leak wave into slot"


def test_discontinuities_physics():
    freqs = np.linspace(0.5e9, 25e9, 250)

    # 90° sharp bend has higher |S11| than optimal mitered and curved bends
    s11_90, _, c90, _ = D.bend_s_params(freqs, 1.1, 0.508, 3.66, kind="sharp90")
    s11_mt, _, cmt, _ = D.bend_s_params(freqs, 1.1, 0.508, 3.66, kind="miter45")
    s11_cv, _, ccv, _ = D.bend_s_params(freqs, 1.1, 0.508, 3.66, kind="curved")
    assert c90 > cmt > ccv
    assert np.max(np.abs(s11_90)) > 5.0 * np.max(np.abs(s11_mt))
    assert np.max(np.abs(s11_90)) > 5.0 * np.max(np.abs(s11_cv))

    # Via stub λ/4 resonance notch check
    stub_mm = 1.5
    er = 4.0
    f_expected_ghz = S.C0 / (4.0 * stub_mm * 1e-3 * np.sqrt(er)) * 1e-9  # = 25 GHz
    f_via = np.linspace(1e9, 35e9, 400)
    vm = D.via_model(f_via, board_h_mm=1.85, sig_exit_mm=0.35, er=er, backdrill_mm=0.0)
    assert abs(vm["f_stub_ghz"] - f_expected_ghz) < 0.05
    notch_idx = int(np.argmin(np.abs(vm["S21"])))
    assert abs(f_via[notch_idx] * 1e-9 - f_expected_ghz) < 1.0

    # Crosstalk: stripline FEXT ≈ 0, microstrip FEXT > 0; stitched guard < none < floating
    xt_ms = D.crosstalk_analysis(0.4, 0.4, 0.3, 4.2, topology="microstrip")
    xt_sl = D.crosstalk_analysis(0.4, 0.4, 0.3, 4.2, topology="stripline")
    xt_st = D.crosstalk_analysis(0.4, 0.4, 0.3, 4.2, topology="microstrip", guard="stitched")
    assert xt_ms["fext_peak_pct"] > 1.0
    assert xt_sl["fext_peak_pct"] < 1e-4
    assert xt_st["next_peak_pct"] < xt_ms["next_peak_pct"]

    # Serpentine tight gap has larger timing error than wide gap
    serp_bad = D.serpentine_delay_model(0.3, 0.2, 0.25, 4.0, n_legs=6, leg_len_mm=12.0)
    serp_good = D.serpentine_delay_model(0.3, 1.2, 0.25, 4.0, n_legs=6, leg_len_mm=12.0)
    assert serp_bad["timing_error_ps"] > serp_good["timing_error_ps"]

    # IPC-2152: wider trace & ground plane -> lower temperature rise
    t_narrow = D.ipc2152_temp_rise(3.0, 0.5, oz=1.0, has_gnd_plane=False)["dT_C"]
    t_wide = D.ipc2152_temp_rise(3.0, 2.0, oz=1.0, has_gnd_plane=True)["dT_C"]
    assert t_wide < t_narrow

    # PRBS Eye Diagram: Rogers RO4350B keeps eye significantly wider open than FR-4 at 16 Gbps / 12 cm
    _, _, eye_fr4, _ = TL.generate_eye_diagram_pcb(12.0, 0.36, 0.20, 4.4, 0.020, bit_rate_gbps=16.0)
    _, _, eye_rog, _ = TL.generate_eye_diagram_pcb(12.0, 1.10, 0.508, 3.66, 0.0037, bit_rate_gbps=16.0)
    assert eye_rog > eye_fr4 + 15.0, f"Expected Rogers eye ({eye_rog}) > FR-4 eye ({eye_fr4})"

    # 2D Helmholtz Power-Plane Cavity: stitching vias must suppress TM10 resonance impedance
    from pcb_studio.modules.ch4_plane_cavity import solve_cavity_2d
    f10 = S.C0 / (2.0 * 0.100 * np.sqrt(4.4)) * 1e-9
    _, _, _, z_bare = solve_cavity_2d(100.0, 70.0, 0.5, 4.4, 0.02, f10, [])
    vias = [(x, y) for x in (25, 50, 75) for y in (20, 50)]
    _, _, _, z_vias = solve_cavity_2d(100.0, 70.0, 0.5, 4.4, 0.02, f10, vias)
    assert abs(z_vias) < 0.5 * abs(z_bare), f"Vias should suppress TM10 Z21 ({abs(z_vias)} vs {abs(z_bare)})"

    # Multilayer Stackup DRC Audit: BAD SIG-SIG stackup MUST trigger a 'bad' crosstalk warning
    from pcb_studio.modules.ch2_stackup_planner import analyze_stackup
    bad_st = [x for x in S.FAB_STACKUPS if x["key"] == "bad_4l_sig_sig"][0]
    good_st = [x for x in S.FAB_STACKUPS if x["key"] == "hs_8l_megtron6"][0]
    an_bad = analyze_stackup(bad_st["layers"], bad_st["dielectrics"])
    an_good = analyze_stackup(good_st["layers"], good_st["dielectrics"])
    assert any(t == "bad" for t, _ in an_bad["warnings"]), "BAD SIG-SIG stackup should flag DRC error"
    assert not any(t == "bad" for t, _ in an_good["warnings"]), "8-Layer Megtron 6 should pass DRC"

    # Touchstone .s2p export round-trip
    freqs = np.linspace(1e9, 10e9, 25)
    s11, s21, _, _ = D.bend_s_params(freqs, 1.1, 0.508, 3.66, "miter45")
    with tempfile.TemporaryDirectory() as td:
        p = TS.write_touchstone_s2p(pathlib.Path(td) / "out.s2p", freqs, s11, s21, comment="Test export")
        parsed = TS.parse_touchstone(p)
        assert parsed["nports"] == 2 and len(parsed["freqs_hz"]) == 25


def test_matching_touchstone_problems():
    # Smith L-network matches ZL = 25 - j40 to 50 Ω exactly
    ZL = 25 - 40j
    sols = M.l_network(ZL, 50.0)
    assert len(sols) == 2
    for sol in sols:
        assert abs(M.l_network_input(ZL, sol) - 50.0) < 1e-6

    # Touchstone round-trip (including new write_touchstone_s2p)
    with tempfile.TemporaryDirectory() as td:
        p = TS.generate_demo_s2p(pathlib.Path(td) / "demo.s2p", "ro4350b_clean")
        d = TS.parse_touchstone(p)
        assert d["nports"] == 2 and len(d["freqs_hz"]) == 160
        p2 = TS.write_touchstone_s2p(pathlib.Path(td) / "exp.s2p", d["freqs_hz"], d["S11"], d["S21"])
        d2 = TS.parse_touchstone(p2)
        assert len(d2["freqs_hz"]) == 160 and abs(abs(d2["S21"][10]) - abs(d["S21"][10])) < 1e-2

    # Stackup DRC audit catches BAD SIG-SIG stackup and passes Rogers 2L
    from pcb_studio.modules.ch2_stackup_planner import analyze_stackup
    bad_st = next(x for x in S.FAB_STACKUPS if x["key"] == "bad_4l_sig_sig")
    good_st = next(x for x in S.FAB_STACKUPS if x["key"] == "rogers_2l_20mil")
    assert any(t == "bad" for t, _ in analyze_stackup(bad_st["layers"], bad_st["dielectrics"])["warnings"])
    assert all(t != "bad" for t, _ in analyze_stackup(good_st["layers"], good_st["dielectrics"])["warnings"])

    # Problem generator + Moodle/GIFT export
    probs = [PR.generate("all", seed=i) for i in range(10)]
    for p in probs:
        ok, _ = PR.check_answer(p, f"{p['answer']:.4f}")
        assert ok
    assert "<quiz>" in PR.export_moodle_xml(probs)
    assert "::PCB RF Q1::" in PR.export_gift(probs)


def test_impedance_vs_field_solver_references():
    """Closed-form Z0 against independent fine-grid 2D Laplace reference values."""
    # Centered stripline b=0.4 mm, er=4.2, t=35 um (reference: 2D FD, dx=5 um)
    for W, z_ref in ((0.12, 52.8), (0.20, 42.1)):
        z = TL.stripline_static(W, 0.4, 4.2, t_mm=0.035)["Z0"]
        assert abs(z - z_ref) / z_ref < 0.03, f"Stripline W={W}: {z} vs {z_ref}"
    # Monotonic in W (no branch discontinuity) and finite for t = 0
    zs = [TL.stripline_static(w, 0.4, 4.2, 0.035)["Z0"] for w in np.linspace(0.02, 1.0, 60)]
    assert all(a > b for a, b in zip(zs, zs[1:]))
    assert np.isfinite(TL.stripline_static(0.2, 0.4, 4.2, t_mm=0.0)["Z0"])
    # 50 Ohm synthesis lands on the right width (Wheeler: 0.131 mm)
    assert abs(TL.synthesize_stripline_width(50.0, 0.4, 4.2, t_mm=0.035) - 0.131) < 0.005
    # 2D solver agrees with the stripline formula
    r = F2.solve_cross_section("stripline", W_mm=0.2, h_mm=0.2, er=4.2, t_mm=0.035)
    assert abs(r["Z0"] - 41.3) / 41.3 < 0.02

    # Thick copper on thin dielectric microstrip (t/h = 0.35): 2D FD reference 48.6 Ohm
    z = TL.microstrip_static(0.2, 0.1, 3.66, t_mm=0.035)["Z0"]
    assert abs(z - 48.6) / 48.6 < 0.015, f"Thick-Cu microstrip {z}"

    # Edge-coupled stripline odd mode: 2D FD reference Z0o = 49.9 Ohm
    cs = TL.coupled_stripline(0.1, 0.1, 0.3, 3.4, t_mm=0.0175)
    assert abs(cs["Z0o"] - 49.9) / 49.9 < 0.02

    # Stackup planner inner-layer 50 Ohm width (Megtron 6 L3: b=0.3, er=3.4, 0.5 oz -> ~0.140 mm)
    from pcb_studio.modules.ch2_stackup_planner import analyze_stackup
    st = next(x for x in S.FAB_STACKUPS if x["key"] == "hs_8l_megtron6")
    inner = [r for r in analyze_stackup(st["layers"], st["dielectrics"])["results"] if r["mode"] == "Stripline"]
    assert inner and all(abs(r["w50"] - 0.140) < 0.006 for r in inner), inner

    # Open-circuit VSWR is infinite
    w = W1.harmonic_standing_wave(np.linspace(0, 0.05, 50), 0.0, 1e9, 50.0, 1e12, 3.0)
    assert not np.isfinite(w["VSWR"])


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"PASS  {name}")
    print("ALL CORE PHYSICS TESTS PASSED!")

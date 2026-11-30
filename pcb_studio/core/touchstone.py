"""
core/touchstone.py — Touchstone .s1p/.s2p parser and PCB loss/ε_r model fitter.
"""

import pathlib
import numpy as np
from scipy.optimize import minimize

from . import transmission_lines as TL


def parse_touchstone(path):
    """Parse a Touchstone .s1p or .s2p file (DB / MA / RI, Hz/kHz/MHz/GHz).

    Returns dict(freqs_hz, S11, S21 (or None), Z0, nports).
    """
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="ignore")
    unit_scale = 1e9
    fmt = "MA"
    Z0 = 50.0
    rows = []

    for line in text.splitlines():
        line = line.split("!")[0].strip()
        if not line:
            continue
        if line.startswith("#"):
            toks = line[1:].upper().split()
            for idx, tk in enumerate(toks):
                if tk in ("HZ", "KHZ", "MHZ", "GHZ"):
                    unit_scale = {"HZ": 1.0, "KHZ": 1e3, "MHZ": 1e6, "GHZ": 1e9}[tk]
                elif tk in ("DB", "MA", "RI"):
                    fmt = tk
                elif tk == "R" and idx + 1 < len(toks):
                    Z0 = float(toks[idx + 1])
            continue
        vals = [float(x) for x in line.split()]
        rows.append(vals)

    if not rows:
        raise ValueError("Empty Touchstone file")

    def to_cplx(a, b):
        if fmt == "RI":
            return a + 1j * b
        if fmt == "MA":
            return a * np.exp(1j * np.radians(b))
        # DB
        return (10.0 ** (a / 20.0)) * np.exp(1j * np.radians(b))

    n_cols = len(rows[0])
    nports = 2 if n_cols >= 9 else 1
    freqs = np.array([r[0] * unit_scale for r in rows])
    S11 = np.array([to_cplx(r[1], r[2]) for r in rows], dtype=complex)
    S21 = np.array([to_cplx(r[3], r[4]) for r in rows], dtype=complex) if nports == 2 else None
    return dict(freqs_hz=freqs, S11=S11, S21=S21, Z0=Z0, nports=nports)


def fit_pcb_loss_model(freqs_hz, S21_meas, length_cm, W_mm, h_mm, er_guess=4.0, tand_guess=0.01):
    """Fit substrate ε_r, tanδ, and roughness Rq to a measured 2-port PCB line S21."""
    s21_db_meas = 20.0 * np.log10(np.maximum(np.abs(S21_meas), 1e-6))
    ph_meas = np.unwrap(np.angle(S21_meas))

    def cost(p):
        er, tand, rq = p
        if not (1.5 <= er <= 15.0 and 0.0001 <= tand <= 0.08 and 0.0 <= rq <= 5.0):
            return 1e9
        ms = TL.microstrip_dispersive(W_mm, h_mm, er, freqs_hz, tand=tand, rq_um=rq)
        s21_db_mod = -ms["alpha_tot_dB_cm"] * length_cm
        ph_mod = -ms["beta"] * (length_cm * 0.01)
        ph_mod = ph_mod - ph_mod[0] + ph_meas[0]
        err_mag = np.mean((s21_db_mod - s21_db_meas) ** 2)
        err_ph = 0.08 * np.mean((ph_mod - ph_meas) ** 2)
        return float(err_mag + err_ph)

    res = minimize(cost, [er_guess, tand_guess, 1.0], method="Nelder-Mead",
                   options={"maxiter": 350, "xatol": 1e-3})
    er_fit, tand_fit, rq_fit = res.x
    ms = TL.microstrip_dispersive(W_mm, h_mm, er_fit, freqs_hz, tand=tand_fit, rq_um=rq_fit)
    return dict(
        er=float(er_fit), tand=float(tand_fit), rq_um=float(rq_fit),
        s21_db_model=-ms["alpha_tot_dB_cm"] * length_cm,
        phase_rad_model=-ms["beta"] * (length_cm * 0.01),
    )


def generate_demo_s2p(path, kind="ro4350b_clean", length_cm=8.0):
    """Write a realistic synthetic .s2p file (clean RO4350B, lossy FR-4, or via-stub notch)."""
    freqs = np.linspace(0.2e9, 20e9, 160)
    rng = np.random.default_rng(42)

    if kind == "fr4_lossy":
        W, h, er, tand, rq = 0.36, 0.20, 4.45, 0.021, 2.2
        ms = TL.microstrip_dispersive(W, h, er, freqs, tand=tand, rq_um=rq)
        s21 = 10.0 ** (-ms["alpha_tot_dB_cm"] * length_cm / 20.0) * np.exp(-1j * ms["beta"] * length_cm * 0.01)
        s11 = 0.09 * np.exp(-1j * 2 * ms["beta"] * length_cm * 0.01) + 0.03 * np.sin(freqs * 2e-9)
    elif kind == "via_stub_bad":
        from . import discontinuities as D
        W, h, er, tand, rq = 1.10, 0.508, 3.66, 0.0037, 0.8
        ms = TL.microstrip_dispersive(W, h, er, freqs, tand=tand, rq_um=rq)
        v = D.via_model(freqs, board_h_mm=1.8, sig_exit_mm=0.35, er=3.66, backdrill_mm=0.0)
        line_s21 = 10.0 ** (-ms["alpha_tot_dB_cm"] * length_cm / 20.0) * np.exp(-1j * ms["beta"] * length_cm * 0.01)
        s21 = line_s21 * v["S21"]
        s11 = v["S11"]
    else:  # ro4350b_clean
        W, h, er, tand, rq = 1.10, 0.508, 3.66, 0.0037, 0.8
        ms = TL.microstrip_dispersive(W, h, er, freqs, tand=tand, rq_um=rq)
        s21 = 10.0 ** (-ms["alpha_tot_dB_cm"] * length_cm / 20.0) * np.exp(-1j * ms["beta"] * length_cm * 0.01)
        s11 = 0.04 * np.exp(-1j * 2 * ms["beta"] * length_cm * 0.01)

    # Add realistic VNA noise floor (-65 dB)
    s21 = s21 + (rng.normal(0, 0.0015, len(freqs)) + 1j * rng.normal(0, 0.0015, len(freqs)))
    s11 = s11 + (rng.normal(0, 0.002, len(freqs)) + 1j * rng.normal(0, 0.002, len(freqs)))

    lines = [
        f"! Synthetic PCB RF Studio demo VNA sweep: {kind} (L = {length_cm} cm)",
        "# GHZ S DB R 50",
    ]
    for f, a11, a21 in zip(freqs * 1e-9, s11, s21):
        m11, p11 = 20 * np.log10(max(abs(a11), 1e-6)), np.degrees(np.angle(a11))
        m21, p21 = 20 * np.log10(max(abs(a21), 1e-6)), np.degrees(np.angle(a21))
        lines.append(f"{f:.4f} {m11:.3f} {p11:.2f} {m21:.3f} {p21:.2f} {m21:.3f} {p21:.2f} {m11:.3f} {p11:.2f}")

    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def write_touchstone_s2p(path, freqs_hz, S11, S21, S12=None, S22=None, Z0=50.0, comment="PCB RF Studio Export"):
    """Export any simulated 2-port PCB network to industry-standard Touchstone .s2p (GHz S DB)."""
    f_ghz = np.asarray(freqs_hz, dtype=float) * 1e-9
    s11 = np.asarray(S11, dtype=complex)
    s21 = np.asarray(S21, dtype=complex)
    s12 = s21 if S12 is None else np.asarray(S12, dtype=complex)
    s22 = s11 if S22 is None else np.asarray(S22, dtype=complex)

    def _db_deg(z):
        return 20.0 * np.log10(np.maximum(np.abs(z), 1e-7)), np.degrees(np.angle(z))

    lines = [
        f"! {comment}",
        f"# GHZ S DB R {Z0:g}",
    ]
    for ff, a11, a21, a12, a22 in zip(f_ghz, s11, s21, s12, s22):
        m11, p11 = _db_deg(a11)
        m21, p21 = _db_deg(a21)
        m12, p12 = _db_deg(a12)
        m22, p22 = _db_deg(a22)
        lines.append(
            f"{ff:.6f}  {m11:.3f} {p11:.2f}  {m21:.3f} {p21:.2f}  "
            f"{m12:.3f} {p12:.2f}  {m22:.3f} {p22:.2f}"
        )
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p

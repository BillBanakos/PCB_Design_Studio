"""
core/wave_1d.py — 1D Telegrapher's wave engine, electron drift vs EM wave,
multi-section ABCD cascade, and synthetic Time-Domain Reflectometry (TDR).
"""

import numpy as np
from .substrates import C0

E_CHARGE = 1.602176634e-19   # C
N_CU_ELECTRONS = 8.49e28     # free conduction electrons / m^3 in copper


def electron_drift_velocity(I_amps, W_mm, t_mm):
    """Actual average drift velocity of electrons in copper trace (m/s)."""
    area_m2 = max(W_mm * 1e-3 * t_mm * 1e-3, 1e-12)
    return I_amps / (N_CU_ELECTRONS * E_CHARGE * area_m2)


def harmonic_standing_wave(z_m, t_s, f_hz, Z0, ZL, er_eff, alpha_np_m=0.0, V_inc=1.0):
    """Exact steady-state forward, reflected, and total V(z,t) & I(z,t) on a PCB trace.

    Line runs from z = 0 (source) to z = L (load at z_m[-1]).
    Returns dict with V_plus, V_minus, V_tot, I_tot, V_env, I_env, Gamma_L, VSWR, vp, lam_g.
    """
    L = float(z_m[-1])
    vp = C0 / np.sqrt(er_eff)
    lam_g = vp / max(f_hz, 1.0)
    beta = 2.0 * np.pi / lam_g
    gamma_p = alpha_np_m + 1j * beta
    w = 2.0 * np.pi * f_hz

    Gamma_L = (ZL - Z0) / (ZL + Z0) if not np.isinf(ZL) else 1.0 + 0j
    d = L - z_m  # distance back from load

    # Phasors referenced to load
    Vp_ph = V_inc * np.exp(gamma_p * d) * np.exp(-gamma_p * L)
    Vm_ph = Gamma_L * V_inc * np.exp(-gamma_p * d) * np.exp(-gamma_p * L)
    V_ph = Vp_ph + Vm_ph
    I_ph = (Vp_ph - Vm_ph) / Z0

    ejwt = np.exp(1j * w * t_s)
    V_plus = np.real(Vp_ph * ejwt)
    V_minus = np.real(Vm_ph * ejwt)
    V_tot = np.real(V_ph * ejwt)
    I_tot = np.real(I_ph * ejwt)

    g_abs = abs(Gamma_L)
    vswr = (1.0 + g_abs) / (1.0 - g_abs) if g_abs < 1.0 - 1e-6 else np.inf
    return dict(
        V_plus=V_plus, V_minus=V_minus, V_tot=V_tot, I_tot=I_tot,
        V_env=np.abs(V_ph), I_env=np.abs(I_ph),
        Gamma_L=Gamma_L, VSWR=vswr, vp=vp, lam_g=lam_g,
    )


def pulse_wave_on_line(z_m, t_s, Z0, ZL, er_eff, pulse_width_ns=0.25, alpha_np_m=0.0):
    """Time-domain Gaussian pulse traveling down a trace and reflecting off ZL.

    Returns dict(V_plus, V_minus, V_tot, I_tot, vp, Gamma_L).
    """
    L = float(z_m[-1])
    vp = C0 / np.sqrt(er_eff)
    Gamma_L = float(np.real((ZL - Z0) / (ZL + Z0))) if not np.isinf(ZL) else 1.0
    sig_t = max(pulse_width_ns * 1e-9 / 2.355, 1e-12)
    t_launch = 2.2 * sig_t

    tau_f = t_s - t_launch - z_m / vp
    V_plus = np.exp(-0.5 * (tau_f / sig_t) ** 2) * np.exp(-alpha_np_m * z_m)

    # Reflected wave from z = L
    tau_r = t_s - t_launch - (2.0 * L - z_m) / vp
    V_minus = Gamma_L * np.exp(-0.5 * (tau_r / sig_t) ** 2) * np.exp(-alpha_np_m * (2.0 * L - z_m))

    V_tot = V_plus + V_minus
    I_tot = (V_plus - V_minus) / Z0
    return dict(V_plus=V_plus, V_minus=V_minus, V_tot=V_tot, I_tot=I_tot, vp=vp, Gamma_L=Gamma_L)


# ============================================================================
#  Multi-Section ABCD Cascade & Synthetic TDR Simulator
# ============================================================================

def abcd_tline(Z0, gamma_p, length_m):
    """2x2 ABCD matrix for a transmission line segment (vectorized over frequency)."""
    gl = gamma_p * length_m
    ch = np.cosh(gl)
    sh = np.sinh(gl)
    return ch, Z0 * sh, sh / Z0, ch


def abcd_shunt_Y(Y):
    o = np.ones_like(Y, dtype=complex)
    z = np.zeros_like(Y, dtype=complex)
    return o, z, Y, o


def abcd_series_Z(Z):
    o = np.ones_like(Z, dtype=complex)
    z = np.zeros_like(Z, dtype=complex)
    return o, Z, z, o


def abcd_mul(m1, m2):
    A1, B1, C1, D1 = m1
    A2, B2, C2, D2 = m2
    return (
        A1 * A2 + B1 * C2,
        A1 * B2 + B1 * D2,
        C1 * A2 + D1 * C2,
        C1 * B2 + D1 * D2,
    )


def abcd_to_s(abcd, Zref=50.0):
    """Convert vectorized (A, B, C, D) to (S11, S21)."""
    A, B, C, D = abcd
    denom = A + B / Zref + C * Zref + D
    S11 = (A + B / Zref - C * Zref - D) / denom
    S21 = 2.0 / denom
    return S11, S21


def cascade_sections(sections, freqs_hz, Zref=50.0):
    """Compute broadband (S11, S21) for a list of PCB elements.

    Each element in `sections` is a dict:
      - {"kind": "line", "Z0": 50.0, "len_mm": 20.0, "er_eff": 3.0, "alpha_db_cm_1g": 0.05}
      - {"kind": "shunt_C", "C_pF": 0.5}
      - {"kind": "series_L", "L_nH": 1.2}
      - {"kind": "shunt_stub_open", "Z0": 50.0, "len_mm": 5.0, "er_eff": 3.5}
      - {"kind": "shunt_stub_short", "Z0": 50.0, "len_mm": 5.0, "er_eff": 3.5}
    """
    f = np.asarray(freqs_hz, dtype=float)
    w = 2.0 * np.pi * f
    abcd = (np.ones_like(f, dtype=complex), np.zeros_like(f, dtype=complex),
            np.zeros_like(f, dtype=complex), np.ones_like(f, dtype=complex))

    for sec in sections:
        kind = sec["kind"]
        if kind == "line":
            Z0 = sec["Z0"]
            L = sec["len_mm"] * 1e-3
            er = sec.get("er_eff", 3.3)
            vp = C0 / np.sqrt(er)
            beta = w / vp
            # Simple sqrt(f) + f loss scaling
            a1 = sec.get("alpha_db_cm_1g", 0.03)
            fg = np.maximum(f * 1e-9, 1e-4)
            alpha_np_m = (a1 * (0.6 * np.sqrt(fg) + 0.4 * fg)) * 100.0 / 8.685889638
            m = abcd_tline(Z0, alpha_np_m + 1j * beta, L)
        elif kind == "shunt_C":
            Y = 1j * w * sec["C_pF"] * 1e-12
            m = abcd_shunt_Y(Y)
        elif kind == "series_L":
            Z = 1j * w * sec["L_nH"] * 1e-9
            m = abcd_series_Z(Z)
        elif kind == "shunt_stub_open":
            Z0 = sec["Z0"]
            L = sec["len_mm"] * 1e-3
            er = sec.get("er_eff", 3.5)
            beta = w * np.sqrt(er) / C0
            alpha = 0.02 * np.sqrt(np.maximum(f * 1e-9, 1e-4))
            Y = (1.0 / Z0) * np.tanh((alpha + 1j * beta) * L)
            m = abcd_shunt_Y(Y)
        elif kind == "shunt_stub_short":
            Z0 = sec["Z0"]
            L = sec["len_mm"] * 1e-3
            er = sec.get("er_eff", 3.5)
            beta = w * np.sqrt(er) / C0
            alpha = 0.02 * np.sqrt(np.maximum(f * 1e-9, 1e-4))
            Y = (1.0 / Z0) / np.tanh((alpha + 1j * beta) * L)
            m = abcd_shunt_Y(Y)
        else:
            continue
        abcd = abcd_mul(abcd, m)
    return abcd_to_s(abcd, Zref=Zref)


def compute_tdr(sections, Zref=50.0, tr_ps=40.0, er_ref=3.3, fmax_ghz=40.0, n_fft=2048, ZL=50.0):
    """Synthetic Time-Domain Reflectometry (TDR) from broadband S11 via IFFT.

    Returns (t_ns, dist_mm, rho_t, Z_tdr, freqs_ghz, S11, S21).
    """
    freqs = np.linspace(0.0, fmax_ghz * 1e9, n_fft // 2 + 1)
    df = freqs[1] - freqs[0]
    S11, S21 = cascade_sections(sections, freqs, Zref=Zref)

    # Terminate port 2 with ZL (default 50 Ω)
    if np.isinf(ZL):
        gamma_l = 1.0
    else:
        gamma_l = (ZL - Zref) / (ZL + Zref)
    if abs(gamma_l) > 1e-12:
        # Exact 2-port reflection with load termination (symmetric passive network: S22≈S11, S12=S21)
        Gamma_in = S11 + (S21 * S21 * gamma_l) / (1.0 - S11 * gamma_l)
    else:
        Gamma_in = S11

    # Gaussian-filtered step impulse response (rise time tr_ps, 10-90%)
    # For Gaussian step: sigma_f = 0.35 / tr * sqrt(2/pi) -> clean causal filter
    f_3db = 0.35 / max(tr_ps * 1e-12, 1e-13)
    win = np.exp(-0.5 * (freqs / (f_3db * 1.15)) ** 2)
    # Apply Hann rolloff near Nyquist to eliminate Gibbs ringing
    win *= np.cos(0.5 * np.pi * freqs / freqs[-1]) ** 2

    # Impulse reflection h(t) -> step reflection rho(t) = cumulative integral of h(t)
    h_t = np.fft.irfft(Gamma_in * win, n=n_fft)
    # Shift slightly so t=0 starts cleanly at launch
    shift = int(round(2.5 * tr_ps * 1e-12 * (2.0 * fmax_ghz * 1e9)))
    h_t = np.roll(h_t, shift)
    rho_t = np.cumsum(h_t)
    # Normalize DC gain: irfft returns 1/N sum; multiply by 2*df*dt = 1 -> already normalized!
    # Ensure physical bounds (-0.98, 0.98) for impedance display
    rho_clip = np.clip(rho_t, -0.96, 0.96)
    Z_tdr = Zref * (1.0 + rho_clip) / (1.0 - rho_clip)

    dt_ns = (1.0 / (n_fft * df)) * 1e9
    t_ns = (np.arange(n_fft) - shift) * dt_ns
    vp = C0 / np.sqrt(er_ref)
    dist_mm = 0.5 * vp * (t_ns * 1e-9) * 1e3  # round-trip -> 0.5 * vp * t
    return t_ns, dist_mm, rho_t, Z_tdr, freqs * 1e-9, S11, S21

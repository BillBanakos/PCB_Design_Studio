"""
core/transmission_lines.py — Analytical RF & high-speed PCB transmission-line models.

Implements:
  - Hammerstad–Jensen (1980) microstrip Z0 & ε_eff (including copper thickness correction)
  - Kirschning–Jansen (1982) frequency-dependent dispersion ε_eff(f); approximate Z0(f) scaling
  - Solder mask overlay perturbation (empirical effective ε_eff shift)
  - Stripline (centered) Z0 via Wheeler / Wadell thick-strip formula, pure TEM velocity
  - Edge-coupled stripline (Cohn conformal mapping + thickness scaling)
  - Grounded Coplanar Waveguide (CPWG) via complete elliptic integrals K(k)/K'(k)
  - Differential microstrip & stripline (even/odd modes Z0e, Z0o, Zdiff, Zcomm)
  - Skin depth δ(f), Hammerstad–Bekkadal surface roughness factor, α_c & α_d (dB/cm)
  - Inverse synthesis (target Z0 -> physical trace width W) via Brent root-finding
  - Dispersive channel pulse propagation (step & PRBS eye distortion)
"""

import numpy as np
from scipy.optimize import brentq
from scipy.special import ellipk

from .substrates import C0, MU0, EPS0, SIGMA_CU

ETA0 = MU0 * C0  # 376.730313668 Ω


# ============================================================================
#  Skin depth & roughness
# ============================================================================

def skin_depth(f_hz, sigma=SIGMA_CU):
    """Skin depth δ in meters at frequency f_hz."""
    f = np.maximum(np.asarray(f_hz, dtype=float), 1.0)
    return 1.0 / np.sqrt(np.pi * f * MU0 * sigma)


def roughness_factor(f_hz, rq_um=1.0, sigma=SIGMA_CU):
    """Hammerstad–Jensen / Groisse surface roughness multiplier K_SR >= 1."""
    if rq_um <= 0:
        return np.ones_like(np.asarray(f_hz, dtype=float))
    delta = skin_depth(f_hz, sigma)
    rq = rq_um * 1e-6
    return 1.0 + (2.0 / np.pi) * np.arctan(1.4 * (rq / delta) ** 2)


# ============================================================================
#  Microstrip — Hammerstad–Jensen + Kirschning–Jansen dispersion
# ============================================================================

def _hj_a(u):
    return (1.0 + (1.0 / 49.0) * np.log((u ** 4 + (u / 52.0) ** 2) / (u ** 4 + 0.432))
            + (1.0 / 18.7) * np.log(1.0 + (u / 18.1) ** 3))


def _hj_er_eff(u, er):
    """Hammerstad–Jensen ε_eff for a zero-thickness strip of width ratio u = W/h."""
    b = 0.564 * ((er - 0.9) / (er + 3.0)) ** 0.053
    return 0.5 * (er + 1.0) + 0.5 * (er - 1.0) * (1.0 + 10.0 / u) ** (-_hj_a(u) * b)


def _hj_z01(u):
    """Hammerstad–Jensen impedance of the strip in air (homogeneous medium)."""
    f1 = 6.0 + (2.0 * np.pi - 6.0) * np.exp(-((30.666 / u) ** 0.7528))
    return (ETA0 / (2.0 * np.pi)) * np.log(f1 / u + np.sqrt(1.0 + (2.0 / u) ** 2))


def _hj_thickness_widths(u, t_over_h, er):
    """Hammerstad–Jensen (1980) thickness-corrected width ratios (u1 in air, ur in dielectric)."""
    if t_over_h <= 0:
        return u, u
    th = t_over_h
    du1 = (th / np.pi) * np.log(1.0 + 4.0 * np.e / (th * (1.0 / np.tanh(np.sqrt(6.517 * u))) ** 2))
    dur = 0.5 * du1 * (1.0 + 1.0 / np.cosh(np.sqrt(max(er - 1.0, 0.0))))
    return u + du1, u + dur


def microstrip_static(W_mm, h_mm, er, t_mm=0.035, soldermask=False, sm_er=3.3, sm_t_mm=0.020):
    """Static (quasi-TEM) microstrip parameters using Hammerstad–Jensen (1980).

    Finite copper thickness is handled with the original HJ80 width corrections
    (u1 for the air line, ur for the dielectric-loaded line).
    Returns dict(Z0, er_eff, vp, C_pF_m, L_nH_m, W_eff_mm).
    Accuracy: ~0.2 % (zero thickness) over 0.01 <= W/h <= 100, 1 <= er <= 128;
    within ~1 % of a 2D field solver for typical PCB copper thickness.
    """
    W = max(float(W_mm), 1e-4)
    h = max(float(h_mm), 1e-4)
    u0 = W / h
    th = max(float(t_mm), 0.0) / h
    u1, u = _hj_thickness_widths(u0, th, er)

    Z01_r = _hj_z01(u)
    er_eff = _hj_er_eff(u, er) * (_hj_z01(u1) / Z01_r) ** 2
    er_eff = max(1.0, er_eff)
    Z0 = Z01_r / np.sqrt(_hj_er_eff(u, er))

    # Optional solder mask overlay effect (pulls part of air fringing into sm_er)
    if soldermask and sm_t_mm > 0:
        # Empirical perturbation proportional to air-field fraction and sm_t/h
        q_air = max(0.0, (er - er_eff) / max(er - 1.0, 1e-6))
        frac = 1.0 - np.exp(-2.8 * (sm_t_mm / h) * (1.0 + 0.5 / max(u0, 0.2)))
        d_er = q_air * frac * (sm_er - 1.0) * 0.48
        er_eff_sm = er_eff + d_er
        Z0 = Z0 * np.sqrt(er_eff / er_eff_sm)
        er_eff = er_eff_sm

    vp = C0 / np.sqrt(er_eff)
    C_per_m = 1.0 / (Z0 * vp)
    L_per_m = Z0 / vp
    return dict(
        Z0=float(Z0),
        er_eff=float(er_eff),
        vp=float(vp),
        C_pF_m=float(C_per_m * 1e12),
        L_nH_m=float(L_per_m * 1e9),
        W_eff_mm=float(u * h),
    )


def microstrip_dispersive(W_mm, h_mm, er, f_hz, tand=0.004, t_mm=0.035,
                          rq_um=1.0, soldermask=False, sigma=SIGMA_CU):
    """Frequency-dependent microstrip analysis.

    ε_eff(f): Kirschning–Jansen (1982). Z0(f): approximate power-current style
    scaling (not the full Jansen–Kirschning Z0(f) model). Conductor loss: Pozar's
    Rs/(Z0·W) estimate with Hammerstad roughness, an edge-crowding factor and a
    smooth DC-resistance transition (teaching-grade, not Pucel–Massé–Hartwig).

    Works on scalar or array f_hz. Returns dict with:
      Z0, er_eff, vp, lam_g_mm, alpha_c_dB_cm, alpha_d_dB_cm, alpha_tot_dB_cm, beta
    """
    st = microstrip_static(W_mm, h_mm, er, t_mm=t_mm, soldermask=soldermask)
    er0 = st["er_eff"]
    Z0_0 = st["Z0"]
    u = max(W_mm, 1e-4) / max(h_mm, 1e-4)
    f = np.asarray(f_hz, dtype=float)
    f_ghz = np.maximum(f, 1.0) * 1e-9
    h_cm = h_mm * 0.1

    # Kirschning–Jansen (1982) dispersion for ε_eff(f)
    P1 = 0.27488 + (0.6315 + 0.525 / (1.0 + 0.157 * f_ghz * h_cm) ** 20) * u - 0.065683 * np.exp(-8.7513 * u)
    P2 = 0.33622 * (1.0 - np.exp(-0.03442 * er))
    P3 = 0.0363 * np.exp(-4.6 * u) * (1.0 - np.exp(-((f_ghz * h_cm / 3.87) ** 4.97)))
    P4 = 1.0 + 2.751 * (1.0 - np.exp(-((er / 15.916) ** 8)))
    P = P1 * P2 * ((0.1844 + P3 * P4) * 10.0 * f_ghz * h_cm) ** 1.5763
    er_f = er - (er - er0) / (1.0 + P)
    Z0_f = Z0_0 * np.sqrt(er0 / er_f) * ((er_f - 1.0) / max(er0 - 1.0, 1e-6)) ** 0.08 if er > 1.01 else np.full_like(f, Z0_0)

    vp = C0 / np.sqrt(er_f)
    lam_g_mm = (vp / np.maximum(f, 1.0)) * 1e3
    beta = 2.0 * np.pi * f / vp

    # Dielectric attenuation (Np/m -> dB/cm)
    q = (er_f - 1.0) / max(er - 1.0, 1e-9) if er > 1.001 else np.zeros_like(er_f)
    alpha_d_np_m = (np.pi * f / C0) * (er / np.sqrt(er_f)) * q * tand
    alpha_d_db_cm = alpha_d_np_m * 8.685889638 * 0.01

    # Conductor attenuation (Pozar Rs/(Z0·W) + roughness + edge-crowding factor + DC transition)
    delta = skin_depth(f, sigma)
    Rs = 1.0 / (sigma * delta)
    # Smooth transition to DC resistance when t < 2*delta
    t_m = max(t_mm * 1e-3, 1e-6)
    W_m = max(W_mm * 1e-3, 1e-6)
    R_ac = Rs * roughness_factor(f, rq_um, sigma)
    R_dc_sheet = 1.0 / (sigma * t_m)
    R_eff = np.sqrt(R_dc_sheet ** 2 + R_ac ** 2)
    # Current distribution factor (accounts for ground plane + edge crowding)
    k_geom = 1.0 + (1.0 / np.pi) * np.arctan(1.2 / max(u, 0.1))
    alpha_c_np_m = (R_eff * k_geom) / (Z0_f * W_m)
    alpha_c_db_cm = alpha_c_np_m * 8.685889638 * 0.01

    return dict(
        Z0=Z0_f,
        er_eff=er_f,
        vp=vp,
        lam_g_mm=lam_g_mm,
        beta=beta,
        alpha_c_dB_cm=alpha_c_db_cm,
        alpha_d_dB_cm=alpha_d_db_cm,
        alpha_tot_dB_cm=alpha_c_db_cm + alpha_d_db_cm,
    )


def synthesize_microstrip_width(Z0_target, h_mm, er, t_mm=0.035, soldermask=False):
    """Find trace width W (mm) giving target Z0 on microstrip."""
    def err(W):
        return microstrip_static(W, h_mm, er, t_mm=t_mm, soldermask=soldermask)["Z0"] - Z0_target

    lo, hi = 0.005 * h_mm, 30.0 * h_mm
    if err(lo) < 0:
        return lo
    if err(hi) > 0:
        return hi
    return float(brentq(err, lo, hi, xtol=1e-5))


# ============================================================================
#  Stripline (pure TEM, centered between two ground planes)
# ============================================================================

def stripline_static(W_mm, b_mm, er, t_mm=0.035):
    """Centered stripline Z0 — Wheeler thick-strip formula (Wadell, Transmission Line
    Design Handbook §3.5). b_mm = total plane-to-plane spacing. Valid for t < b;
    accuracy ~0.5 % vs. 2D field solution for typical PCB geometries.
    """
    W = max(float(W_mm), 1e-4)
    b = max(float(b_mm), 2e-4)
    t = min(max(float(t_mm), 0.0), 0.4 * b)
    x = t / b
    if x > 1e-9:
        m = 2.0 / (1.0 + (2.0 / 3.0) * x / (1.0 - x))
        dW = (b - t) * (x / (np.pi * (1.0 - x))) * (
            1.0 - 0.5 * np.log((x / (2.0 - x)) ** 2 + (0.0796 * x / (W / b + 1.1 * x)) ** m))
    else:
        dW = 0.0
    r = (b - t) / (W + dW)
    Z0 = (30.0 / np.sqrt(er)) * np.log(1.0 + (4.0 / np.pi) * r * (
        (8.0 / np.pi) * r + np.sqrt(((8.0 / np.pi) * r) ** 2 + 6.27)))
    vp = C0 / np.sqrt(er)
    return dict(
        Z0=float(Z0),
        er_eff=float(er),
        vp=float(vp),
        C_pF_m=float(1e12 / (Z0 * vp)),
        L_nH_m=float(1e9 * Z0 / vp),
    )


def coupled_stripline(W_mm, S_mm, b_mm, er, t_mm=0.035):
    """Edge-coupled centered stripline even/odd impedances.

    Cohn (1955) zero-thickness conformal mapping, scaled by the Wheeler
    thick/thin single-line ratio to include copper thickness.
    Returns dict(Z0e, Z0o, Zdiff, Zcomm, coupling).
    """
    W = max(float(W_mm), 1e-4)
    S = max(float(S_mm), 1e-4)
    b = max(float(b_mm), 2e-4)
    a1 = np.tanh(np.pi * W / (2.0 * b))
    a2 = np.tanh(np.pi * (W + S) / (2.0 * b))
    ke = a1 * a2
    ko = a1 / a2
    Z0e = (30.0 * np.pi / np.sqrt(er)) / _k_ratio(ke)
    Z0o = (30.0 * np.pi / np.sqrt(er)) / _k_ratio(ko)
    if t_mm > 0:
        scale = stripline_static(W, b, er, t_mm)["Z0"] / stripline_static(W, b, er, 0.0)["Z0"]
        Z0e *= scale
        Z0o *= scale
    kc = (Z0e - Z0o) / (Z0e + Z0o)
    return dict(Z0e=float(Z0e), Z0o=float(Z0o), Zdiff=float(2.0 * Z0o),
                Zcomm=float(0.5 * Z0e), coupling=float(kc))


def synthesize_stripline_width(Z0_target, b_mm, er, t_mm=0.035):
    def err(W):
        return stripline_static(W, b_mm, er, t_mm)["Z0"] - Z0_target
    lo, hi = 0.01 * b_mm, 15.0 * b_mm
    if err(lo) < 0:
        return lo
    if err(hi) > 0:
        return hi
    return float(brentq(err, lo, hi, xtol=1e-5))


# ============================================================================
#  Grounded Coplanar Waveguide (CPWG) — conformal mapping (Wadell / Simons)
# ============================================================================

def _k_ratio(k):
    """K(k) / K'(k) using scipy.special.ellipk."""
    k = np.clip(float(k), 1e-9, 1.0 - 1e-12)
    kp = np.sqrt(max(1.0 - k * k, 1e-15))
    return float(ellipk(k * k) / ellipk(kp * kp))


def cpwg_static(W_mm, gap_mm, h_mm, er, t_mm=0.035):
    """Grounded Coplanar Waveguide (CBCPW / CPWG) static Z0 and ε_eff."""
    W = max(float(W_mm), 1e-4)
    G = max(float(gap_mm), 1e-4)
    h = max(float(h_mm), 1e-4)

    k = W / (W + 2.0 * G)
    k3 = np.tanh(np.pi * W / (4.0 * h)) / np.tanh(np.pi * (W + 2.0 * G) / (4.0 * h))

    r_k = _k_ratio(k)
    r_k3 = _k_ratio(k3)

    er_eff = (1.0 + er * (r_k3 / r_k)) / (1.0 + (r_k3 / r_k))
    # Small thickness correction
    if t_mm > 0:
        er_eff = max(1.0, er_eff - 0.7 * (er_eff - 1.0) * (t_mm / G) / (r_k + 0.7 * (t_mm / G)))
    Z0 = (ETA0 / (2.0 * np.sqrt(er_eff))) / (r_k + r_k3)
    vp = C0 / np.sqrt(er_eff)
    return dict(
        Z0=float(Z0),
        er_eff=float(er_eff),
        vp=float(vp),
        C_pF_m=float(1e12 / (Z0 * vp)),
        L_nH_m=float(1e9 * Z0 / vp),
    )


# ============================================================================
#  Differential Microstrip (Kirschning & Jansen 1984 coupled-line equations)
# ============================================================================

def coupled_microstrip(W_mm, S_mm, h_mm, er, t_mm=0.035):
    """Edge-coupled microstrip (even/odd modes, Zdiff, Zcomm, coupling k_c).

    Uses Kirschning–Jansen (1984) closed-form accuracy (<1% over typical PCB ratios).
    """
    W = max(float(W_mm), 1e-4)
    S = max(float(S_mm), 1e-4)
    h = max(float(h_mm), 1e-4)
    u = W / h
    g = S / h

    single = microstrip_static(W, h, er, t_mm=t_mm)
    Z0 = single["Z0"]
    er_eff = single["er_eff"]

    # Even-mode effective permittivity
    v = u * (20.0 + g ** 2) / (10.0 + g ** 2) + g * np.exp(-g)
    ae = 1.0 + np.log((v ** 4 + (v / 52.0) ** 2) / (v ** 4 + 0.432)) / 49.0 + np.log(1.0 + (v / 18.1) ** 3) / 18.7
    be = 0.564 * ((er - 0.9) / (er + 3.0)) ** 0.053
    er_e = 0.5 * (er + 1.0) + 0.5 * (er - 1.0) * (1.0 + 10.0 / v) ** (-ae * be)

    # Odd-mode effective permittivity
    ao = 0.7287 * (er_eff - 0.5 * (er + 1.0)) * (1.0 - np.exp(-0.179 * u))
    bo = 0.747 * er / (0.15 + er)
    co = bo - (bo - 0.207) * np.exp(-0.414 * u)
    do = 0.593 + 0.694 * np.exp(-0.562 * u)
    er_o = (0.5 * (er + 1.0) + ao - er_eff) * np.exp(-co * (g ** do)) + er_eff

    # Even-mode impedance Z0e
    Q1 = 0.8695 * (u ** 0.194)
    Q2 = 1.0 + 0.7519 * g + 0.189 * (g ** 2.31)
    Q3 = 0.1975 + (16.6 + (8.4 / g) ** 6) ** (-0.387) + np.log((g ** 10) / (1.0 + (g / 3.4) ** 10)) / 241.0
    Q4 = (2.0 * Q1 / Q2) / (np.exp(-g) * (u ** Q3) + (2.0 - np.exp(-g)) * (u ** (-Q3)))
    Z0e = Z0 * np.sqrt(er_eff / er_e) / (1.0 - (Z0 / ETA0) * np.sqrt(er_eff) * Q4)

    # Odd-mode impedance Z0o
    Q5 = 1.794 + 1.14 * np.log(1.0 + 0.638 / (g + 0.517 * (g ** 2.43)))
    Q6 = 0.2305 + np.log((g ** 10) / (1.0 + (g / 5.8) ** 10)) / 281.3 + np.log(1.0 + 0.598 * (g ** 1.154)) / 5.1
    Q7 = (10.0 + 190.0 * g ** 2) / (1.0 + 82.3 * g ** 3)
    Q8 = np.exp(-6.5 - 0.95 * np.log(g) - (g / 0.15) ** 5)
    Q9 = np.log(Q7) * (Q8 + 1.0 / 16.5)
    Q10 = (1.0 / Q2) * (Q2 * Q4 - Q5 * np.exp(np.log(u) * Q6 * (u ** (-Q9))))
    Z0o = Z0 * np.sqrt(er_eff / er_o) / (1.0 - (Z0 / ETA0) * np.sqrt(er_eff) * Q10)

    Zdiff = 2.0 * Z0o
    Zcomm = 0.5 * Z0e
    kc = (Z0e - Z0o) / (Z0e + Z0o)
    return dict(
        Z0=float(Z0),
        Z0e=float(Z0e),
        Z0o=float(Z0o),
        Zdiff=float(Zdiff),
        Zcomm=float(Zcomm),
        er_e=float(er_e),
        er_o=float(er_o),
        vp_e=float(C0 / np.sqrt(er_e)),
        vp_o=float(C0 / np.sqrt(er_o)),
        coupling=float(kc),
        coupling_dB=float(20.0 * np.log10(max(abs(kc), 1e-12))),
    )


# ============================================================================
#  Channel Pulse / Step Distortion through a Lossy Dispersive PCB Trace
# ============================================================================

def propagate_pulse_pcb(length_cm, W_mm, h_mm, er, tand, t_mm=0.035, rq_um=1.0,
                        bit_rate_gbps=10.0, tr_ps=25.0):
    """Propagate a single high-speed bit pulse through a lossy dispersive microstrip.

    Returns (t_ns, v_in, v_out, S21_db_at_nyquist).
    """
    N = 1024
    ui_ns = 1.0 / max(bit_rate_gbps, 0.2)
    T_win = max(6.0 * ui_ns, 2.0)
    t_ns = np.linspace(0, T_win, N, endpoint=False)
    dt = (t_ns[1] - t_ns[0]) * 1e-9

    # Raised-edge bit pulse centered at 25% of window
    t0 = 0.22 * T_win
    t1 = t0 + ui_ns
    tau = max(tr_ps * 1e-3, 0.005) / 2.2
    v_in = 0.5 * (1.0 + np.tanh((t_ns - t0) / tau)) - 0.5 * (1.0 + np.tanh((t_ns - t1) / tau))

    freqs = np.fft.rfftfreq(N, d=dt)
    f_eval = np.maximum(freqs, 1e5)
    ms = microstrip_dispersive(W_mm, h_mm, er, f_eval, tand=tand, t_mm=t_mm, rq_um=rq_um)
    alpha_np_cm = ms["alpha_tot_dB_cm"] / 8.685889638
    # Relative dispersion phase (subtract average group delay so pulse stays centered in plot)
    er0 = microstrip_static(W_mm, h_mm, er, t_mm=t_mm)["er_eff"]
    d_beta = 2.0 * np.pi * freqs * (np.sqrt(ms["er_eff"]) - np.sqrt(er0)) / C0
    H = np.exp(-alpha_np_cm * length_cm - 1j * d_beta * (length_cm * 0.01))
    H[0] = 1.0
    v_out = np.fft.irfft(np.fft.rfft(v_in) * H, n=N)

    # Nyquist frequency S21
    f_nyq = 0.5 * bit_rate_gbps * 1e9
    ms_nyq = microstrip_dispersive(W_mm, h_mm, er, f_nyq, tand=tand, t_mm=t_mm, rq_um=rq_um)
    s21_nyq = -float(ms_nyq["alpha_tot_dB_cm"]) * length_cm
    return t_ns, v_in, v_out, s21_nyq


def generate_eye_diagram_pcb(length_cm, W_mm, h_mm, er, tand, t_mm=0.035, rq_um=1.0,
                             bit_rate_gbps=12.0, n_bits=48, spb=24, seed=7):
    """Propagate a pseudo-random bit stream (PRBS) through a dispersive lossy PCB trace
    and fold into a 2-UI eye diagram.

    Returns (t_ui, eye_traces [n_win, 2*spb], eye_height_pct, s21_nyq_db).
    """
    rng = np.random.default_rng(seed)
    bits = rng.integers(0, 2, size=n_bits).astype(float)
    ui_s = 1.0 / (max(bit_rate_gbps, 0.5) * 1e9)
    dt = ui_s / spb
    N = n_bits * spb

    # NRZ waveform with realistic transmitter edge rise time (~22% UI)
    v_raw = np.repeat(bits, spb)
    freqs = np.fft.rfftfreq(N, d=dt)
    f_tx = 0.35 / (0.22 * ui_s)
    H_tx = np.exp(-0.5 * (freqs / (f_tx * 1.15)) ** 2)

    f_eval = np.maximum(freqs, 1e5)
    ms = microstrip_dispersive(W_mm, h_mm, er, f_eval, tand=tand, t_mm=t_mm, rq_um=rq_um)
    alpha_np_cm = ms["alpha_tot_dB_cm"] / 8.685889638
    er0 = microstrip_static(W_mm, h_mm, er, t_mm=t_mm)["er_eff"]
    d_beta = 2.0 * np.pi * freqs * (np.sqrt(ms["er_eff"]) - np.sqrt(er0)) / C0
    H_ch = np.exp(-alpha_np_cm * length_cm - 1j * d_beta * (length_cm * 0.01))
    H_ch[0] = 1.0

    v_out = np.fft.irfft(np.fft.rfft(v_raw) * H_tx * H_ch, n=N)

    # Fold into 2-UI eye traces (skip first/last 2 bits for steady-state ISI)
    win = 2 * spb
    traces = []
    for k in range(2, n_bits - 3):
        seg = v_out[k * spb: k * spb + win]
        if len(seg) == win:
            traces.append(seg)
    traces = np.array(traces)
    t_ui = np.linspace(0.0, 2.0, win, endpoint=False)

    # Measure vertical eye opening at center of first UI (index = spb // 2)
    c_idx = spb // 2
    samples = traces[:, c_idx]
    hi_vals = samples[samples >= 0.5]
    lo_vals = samples[samples < 0.5]
    if len(hi_vals) > 0 and len(lo_vals) > 0:
        eye_h = max(0.0, float(np.min(hi_vals) - np.max(lo_vals)))
    else:
        eye_h = 0.0

    f_nyq = 0.5 * bit_rate_gbps * 1e9
    s21_nyq = -float(microstrip_dispersive(W_mm, h_mm, er, f_nyq, tand=tand, t_mm=t_mm, rq_um=rq_um)["alpha_tot_dB_cm"]) * length_cm
    return t_ui, traces, 100.0 * eye_h, s21_nyq

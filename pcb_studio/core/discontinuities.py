"""
core/discontinuities.py — Physics & S-parameter models for every major PCB RF & SI rule:
  1. Trace bends (90° sharp, Douville–James optimal miter, curved arc)
  2. Split ground plane / return-path slot discontinuity
  3. Via transition, via stub λ/4 resonance, antipad capacitance, return via loop
  4. Coupled lines: NEXT & FEXT (microstrip vs stripline, 3W rule, guard traces)
  5. Serpentine / trombone length-matching self-coupling (accordion shortcut)
  6. Differential pair skew, mode conversion Scd21, common-mode EMI (FCC/CISPR), glass-weave
  7. RF Microstrip filters (stepped-impedance LPF, coupled-line/hairpin BPF, stub notch)
  8. Decoupling capacitors & PDN impedance (ESL, loop inductance, anti-resonance)
  9. IPC-2152 trace current heating & thermal relief spokes vs solid pour
"""

import numpy as np
from .substrates import C0, MU0, EPS0
from . import transmission_lines as TL
from . import wave_1d as W1


# ============================================================================
#  1. Microstrip Bends (Garg–Bahl / Douville–James equivalent L-C-L T-network)
# ============================================================================

def optimal_miter_fraction(W_mm, h_mm):
    """Douville–James (1978) optimal chamfer M = 52 + 65*exp(-1.35*W/h) %."""
    u = max(W_mm / max(h_mm, 1e-4), 0.1)
    M = 0.52 + 0.65 * np.exp(-1.35 * u)
    return float(np.clip(M, 0.50, 0.90))


def bend_s_params(freqs_hz, W_mm, h_mm, er, kind="sharp90", miter_pct=None, R_over_W=3.0, Z0=50.0):
    """Compute (S11, S21, C_bend_fF, L_bend_nH) for a microstrip bend.

    kind: "sharp90" | "miter45" | "curved"
    Uses Garg–Bahl / Kirschning empirical excess capacitance & inductance.
    """
    u = max(W_mm / max(h_mm, 1e-4), 0.1)
    # Garg-Bahl sharp 90° bend excess capacitance (pF) and inductance (nH)
    if u < 1.0:
        C_pF = W_mm * ((14.0 * er + 12.5) * u - (1.83 * er - 2.25)) / np.sqrt(u) * 1e-3
    else:
        C_pF = W_mm * ((9.5 * er + 1.25) * u + 5.2 * er + 7.0) * 1e-3
    C_pF = max(C_pF, 0.005)
    L_nH = 0.1 * h_mm * (4.0 * np.sqrt(u) - 4.21)
    L_nH = max(L_nH, 0.01)

    if kind == "miter45":
        M_opt = optimal_miter_fraction(W_mm, h_mm)
        M = M_opt if miter_pct is None else np.clip(miter_pct / 100.0, 0.0, 0.92)
        # Optimal miter cancels ~82–90% of excess corner capacitance; over-mitering increases inductance
        err_m = (M - M_opt) / max(M_opt, 0.1)
        C_pF = C_pF * (0.12 + 0.88 * np.clip(err_m ** 2 * 1.4 + max(0.0, -err_m) * 0.8, 0.0, 1.0))
        L_nH = L_nH * (0.35 + 0.85 * max(0.0, M - 0.55))
    elif kind == "curved":
        r = max(float(R_over_W), 0.5)
        scale = 1.0 / (1.0 + (r / 1.1) ** 2.2)
        C_pF = C_pF * scale
        L_nH = L_nH * scale

    w = 2.0 * np.pi * np.asarray(freqs_hz, dtype=float)
    Z_L = 1j * w * (0.5 * L_nH * 1e-9)
    Y_C = 1j * w * (C_pF * 1e-12)
    m = W1.abcd_mul(W1.abcd_series_Z(Z_L), W1.abcd_mul(W1.abcd_shunt_Y(Y_C), W1.abcd_series_Z(Z_L)))
    S11, S21 = W1.abcd_to_s(m, Zref=Z0)
    return S11, S21, float(C_pF * 1e3), float(L_nH)


# ============================================================================
#  2. Split Ground Plane / Return Path Slot Discontinuity
# ============================================================================

def split_ground_model(freqs_hz, slot_len_mm, slot_gap_mm, h_mm, er,
                       stitch_cap_nF=0.0, Z0=50.0):
    """Equivalent series inductance + slot resonance when a trace crosses a GND split.

    Returns dict(S11, S21, L_loop_nH, f_slot_ghz, sections).
    """
    L_slot = max(float(slot_len_mm), 0.0)
    g_slot = max(float(slot_gap_mm), 0.05)
    f = np.asarray(freqs_hz, dtype=float)
    w = 2.0 * np.pi * f

    if L_slot <= 0.1:
        L_loop_nH = 0.01
        Z_ser = np.zeros_like(f, dtype=complex)
        f_slot_ghz = np.inf
    else:
        # Detour loop perimeter ~ L_slot (around nearest end of slot); partial inductance ~ 0.6-1.0 nH/mm
        L_loop_nH = 0.20 * L_slot * np.log(1.0 + 4.0 * g_slot / max(h_mm, 0.05) + 0.35 * L_slot / max(h_mm, 0.05))
        L_loop_nH = max(L_loop_nH, 0.2)
        # Half-wave slot antenna resonance along the cut
        er_slot = 0.5 * (er + 1.0)
        f_slot_hz = C0 / (2.0 * (L_slot * 1e-3) * np.sqrt(er_slot))
        f_slot_ghz = f_slot_hz * 1e-9
        # Parallel RLC representation of radiating slot coupled in series with return current
        R_rad = 180.0 * (1.0 + 0.4 * g_slot / max(h_mm, 0.1))
        C_slot = 1.0 / ((2.0 * np.pi * f_slot_hz) ** 2 * (L_loop_nH * 1e-9))
        Y_slot = 1.0 / (1j * np.maximum(w, 1.0) * L_loop_nH * 1e-9) + 1j * w * C_slot + 1.0 / R_rad
        if stitch_cap_nF > 0:
            # Stitching capacitor + ~0.8 nH mounting via inductance bridges the slot
            Z_cap = 1.0 / (1j * np.maximum(w, 1.0) * stitch_cap_nF * 1e-9) + 1j * w * 0.8e-9 + 0.15
            Y_slot = Y_slot + 1.0 / Z_cap
        Z_ser = 1.0 / Y_slot

    m = W1.abcd_series_Z(Z_ser)
    S11, S21 = W1.abcd_to_s(m, Zref=Z0)
    return dict(S11=S11, S21=S21, L_loop_nH=float(L_loop_nH), f_slot_ghz=float(f_slot_ghz))


# ============================================================================
#  3. Via Transition, Via Stub Resonance & Return Via Loop
# ============================================================================

def via_model(freqs_hz, board_h_mm=1.6, sig_exit_mm=0.35, drill_mm=0.25,
              pad_mm=0.50, antipad_mm=0.90, er=4.2, return_via_dist_mm=1.0,
              backdrill_mm=0.0, Z0=50.0):
    """Physics-based vertical via + un-backdrilled stub + return-via loop model.

    sig_exit_mm: depth from top where signal exits to inner layer (stub = board_h - sig_exit - backdrill).
    Returns dict(S11, S21, stub_mm, f_stub_ghz, L_via_nH, C_pad_pF, Z_via_eff).
    """
    h_sig = np.clip(float(sig_exit_mm), 0.1, board_h_mm)
    stub_mm = max(0.0, float(board_h_mm) - h_sig - float(backdrill_mm))

    # Via barrel inductance (Goldfarb & Pucel / Johnson): L ≈ 0.2 * h * [ln(4h/d) + 1] + return via loop
    d = max(drill_mm, 0.1)
    L_barrel_nH = 0.2 * h_sig * (np.log(max(4.0 * h_sig / d, 1.5)) + 1.0)
    L_ret_nH = 0.25 * h_sig * np.log(max(2.0 * return_via_dist_mm / d, 1.2))
    L_via_nH = L_barrel_nH + 0.55 * L_ret_nH

    # Via pad-to-plane capacitance (antipad clearance!)
    D1 = max(pad_mm, d + 0.05)
    D2 = max(antipad_mm, D1 + 0.08)
    # Approximate coaxial + parallel-plate pad capacitance across board planes (pF)
    C_pad_pF = (1.41 * er * h_sig * D1 / max(D2 - D1, 0.05)) * 0.045
    C_pad_pF = float(np.clip(C_pad_pF, 0.04, 2.5))

    Z_via_eff = float(np.sqrt((L_via_nH * 1e-9) / max(C_pad_pF * 1e-12, 1e-15)))

    # Coaxial impedance of the unused stub section
    Z_stub = (60.0 / np.sqrt(er)) * np.log(max(D2 / d, 1.4))
    Z_stub = float(np.clip(Z_stub, 20.0, 90.0))

    f_stub_ghz = (C0 / (4.0 * stub_mm * 1e-3 * np.sqrt(er)) * 1e-9) if stub_mm > 0.02 else np.inf

    # Assemble ABCD: C_pad/2 -> L_via -> (optional open via stub) -> C_pad/2
    f = np.asarray(freqs_hz, dtype=float)
    w = 2.0 * np.pi * f
    m = W1.abcd_shunt_Y(1j * w * (0.5 * C_pad_pF * 1e-12))
    m = W1.abcd_mul(m, W1.abcd_series_Z(1j * w * (L_via_nH * 1e-9)))
    if stub_mm > 0.02:
        beta = w * np.sqrt(er) / C0
        alpha = 0.04 * np.sqrt(np.maximum(f * 1e-9, 1e-3)) * 10.0  # Np/m realistic stub loss
        Y_stub = (1.0 / Z_stub) * np.tanh((alpha + 1j * beta) * (stub_mm * 1e-3))
        m = W1.abcd_mul(m, W1.abcd_shunt_Y(Y_stub))
    m = W1.abcd_mul(m, W1.abcd_shunt_Y(1j * w * (0.5 * C_pad_pF * 1e-12)))

    S11, S21 = W1.abcd_to_s(m, Zref=Z0)
    return dict(
        S11=S11, S21=S21,
        stub_mm=float(stub_mm),
        f_stub_ghz=float(f_stub_ghz),
        L_via_nH=float(L_via_nH),
        C_pad_pF=float(C_pad_pF),
        Z_via_eff=Z_via_eff,
    )


# ============================================================================
#  4. Coupled Lines — NEXT & FEXT (Microstrip vs Stripline + Guard Traces)
# ============================================================================

def crosstalk_analysis(W_mm, S_mm, h_mm, er, length_mm=50.0, tr_ps=100.0,
                       topology="microstrip", guard="none", freqs_hz=None):
    """Analytical coupled-line NEXT & FEXT in both time and frequency domains.

    topology: "microstrip" (inhomogeneous -> strong FEXT!) | "stripline" (homogeneous -> FEXT ≈ 0!)
    guard: "none" | "floating" (BAD: can couple/resonate!) | "stitched" (GOOD: via-fenced GND)
    """
    cm = TL.coupled_microstrip(W_mm, S_mm, h_mm, er)
    Z0e, Z0o = cm["Z0e"], cm["Z0o"]
    er_e, er_o = cm["er_e"], cm["er_o"]

    if topology == "stripline":
        # Homogeneous medium: v_even = v_odd => zero inductive-capacitive imbalance => FEXT vanishes!
        er_e = er_o = float(er)
        # Stripline tight shielding reduces coupling slightly at same S/h
        kc_ms = (Z0e - Z0o) / (Z0e + Z0o)
        kc = kc_ms * 0.72
        Z0 = cm["Z0"]
        Z0e = Z0 * np.sqrt((1 + kc) / (1 - kc))
        Z0o = Z0 * np.sqrt((1 - kc) / (1 + kc))

    # Guard trace modification
    guard_res_ghz = None
    if guard == "stitched":
        # Grounded stitched guard trace intercepts E & H field lines -> ~12–18 dB reduction!
        scale = 0.22
        Z0 = np.sqrt(Z0e * Z0o)
        kc = ((Z0e - Z0o) / (Z0e + Z0o)) * scale
        Z0e = Z0 * np.sqrt((1 + kc) / (1 - kc))
        Z0o = Z0 * np.sqrt((1 - kc) / (1 + kc))
        er_o = er_e - 0.25 * (er_e - er_o)
    elif guard == "floating":
        # Un-stitched floating copper acts as a resonant coupling bridge! Slightly increases coupling & adds λ/2 peak
        scale = 1.25
        Z0 = np.sqrt(Z0e * Z0o)
        kc = min(0.65, ((Z0e - Z0o) / (Z0e + Z0o)) * scale)
        Z0e = Z0 * np.sqrt((1 + kc) / (1 - kc))
        Z0o = Z0 * np.sqrt((1 - kc) / (1 + kc))
        guard_res_ghz = C0 / (2.0 * max(length_mm, 1.0) * 1e-3 * np.sqrt(0.5 * (er_e + er_o))) * 1e-9

    # Backward & forward coupling constants (Bogatin / Howard Johnson)
    # Kb = 0.25 * (Cm/C + Lm/L) ≈ (Z0e - Z0o) / (2 * (Z0e + Z0o))
    kc = (Z0e - Z0o) / (Z0e + Z0o)
    Kb = 0.5 * kc
    # Forward coupling: proportional to (√er_e - √er_o) / c0 (phase velocity mismatch!)
    td_e = (length_mm * 1e-3) * np.sqrt(er_e) / C0
    td_o = (length_mm * 1e-3) * np.sqrt(er_o) / C0
    td_avg = 0.5 * (td_e + td_o)
    tr_s = max(tr_ps * 1e-12, 5e-12)

    # Time-domain step response (1 V aggressor step with rise time tr_s)
    t_max = max(5.0 * td_avg, 8.0 * tr_s, 1.5e-9)
    t = np.linspace(0, t_max, 700)
    tau = tr_s / 2.2
    step = lambda tt: 0.5 * (1.0 + np.tanh(tt / tau))
    dstep = lambda tt: (0.5 / tau) * (1.0 / np.cosh(np.clip(tt / tau, -25, 25)) ** 2)

    t0 = 2.5 * tr_s
    v_agg = step(t - t0)
    # NEXT saturates to Kb for 2*td > tr
    v_next = Kb * (step(t - t0) - step(t - t0 - 2.0 * td_avg))
    # FEXT is a pulse of width ~tr centered at t0 + td_avg, proportional to (td_o - td_e)
    # In microstrip er_e > er_o => td_e > td_o => negative-going FEXT pulse!
    Kf_amp = 0.5 * (td_o - td_e)  # seconds (negative in microstrip)
    v_fext = Kf_amp * dstep(t - t0 - td_avg)
    if guard == "floating":
        # Add damped ringing from the ungrounded floating stub!
        f_r = guard_res_ghz * 1e9
        u_t = np.maximum(t - t0 - td_avg, 0.0)
        ring = 0.35 * Kb * np.exp(-u_t / (2.5 / f_r)) * np.sin(2.0 * np.pi * f_r * u_t) * (t > t0 + td_avg)
        v_fext = v_fext + ring
        v_next = v_next + 0.5 * ring

    # Frequency-domain NEXT & FEXT
    if freqs_hz is None:
        freqs_hz = np.linspace(0.05e9, 15e9, 400)
    f = np.asarray(freqs_hz, dtype=float)
    w = 2.0 * np.pi * f
    th_e = w * td_e
    th_o = w * td_o
    th = 0.5 * (th_e + th_o)
    next_f = np.abs(1j * kc * np.sin(th) / (np.sqrt(1 - kc * kc) * np.cos(th) + 1j * np.sin(th)))
    # FEXT grows linearly with frequency & velocity mismatch: |FEXT(f)| ≈ |sin(0.5*(th_e - th_o))|
    fext_f = np.abs(np.sin(0.5 * (th_e - th_o))) * (0.25 + 0.75 * min(1.0, abs(kc) * 4.0))
    if guard == "floating" and guard_res_ghz:
        res_boost = 1.0 + 1.8 / (1.0 + ((f * 1e-9 - guard_res_ghz) / (0.12 * guard_res_ghz)) ** 2)
        next_f = np.minimum(0.95, next_f * res_boost)
        fext_f = np.minimum(0.95, fext_f * res_boost)

    next_peak_pct = 100.0 * float(np.max(np.abs(v_next)))
    fext_peak_pct = 100.0 * float(np.max(np.abs(v_fext)))
    return dict(
        t_ns=t * 1e9, v_agg=v_agg, v_next=v_next, v_fext=v_fext,
        freqs_ghz=f * 1e-9,
        next_db=20.0 * np.log10(np.maximum(next_f, 1e-6)),
        fext_db=20.0 * np.log10(np.maximum(fext_f, 1e-6)),
        Kb=float(Kb), next_peak_pct=next_peak_pct, fext_peak_pct=fext_peak_pct,
        Z0e=float(Z0e), Z0o=float(Z0o), er_e=float(er_e), er_o=float(er_o),
        td_ns=float(td_avg * 1e9),
    )


# ============================================================================
#  5. Serpentine / Trombone Length Matching (Accordion Self-Coupling Distortion)
# ============================================================================

def serpentine_delay_model(W_mm, gap_mm, h_mm, er, n_legs=6, leg_len_mm=12.0, tr_ps=40.0):
    """Compare ideal geometric delay vs real self-coupled serpentine waveform.

    When gap S < 3W, capacitive/inductive coupling between parallel legs lets
    a portion of the fast edge "shortcut" straight across the meander — arriving
    EARLY as a stair-stepped pedestal and ruining timing skew!
    """
    st = TL.microstrip_static(W_mm, h_mm, er)
    cm = TL.coupled_microstrip(W_mm, gap_mm, h_mm, er)
    vp = st["vp"]
    kc = cm["coupling"]  # leg-to-leg coupling coefficient

    total_len_mm = n_legs * leg_len_mm + (n_legs - 1) * (gap_mm + W_mm)
    straight_span_mm = n_legs * (W_mm + gap_mm)

    td_ideal = (total_len_mm * 1e-3) / vp
    td_shortcut = (straight_span_mm * 1e-3) / vp
    td_leg = (leg_len_mm * 1e-3) / vp

    tr_s = max(tr_ps * 1e-12, 10e-12)
    tau = tr_s / 2.2
    step = lambda tt: 0.5 * (1.0 + np.tanh(tt / tau))

    t_max = max(2.2 * td_ideal, 1.2e-9)
    t = np.linspace(0, t_max, 800)
    t0 = 2.5 * tr_s

    v_ideal = step(t - t0 - td_ideal)

    # Real serpentine wave: fraction leaks across each coupled pair of adjacent legs!
    # Each pair of legs bypasses 2*td_leg with coupling amplitude ~ kc
    alpha_jump = np.clip(1.6 * kc, 0.0, 0.55)
    v_real = np.zeros_like(t)
    # Binomial expansion of paths taking k shortcuts across m = n_legs//2 U-loops
    m_loops = max(1, n_legs // 2)
    from math import comb
    for k in range(m_loops + 1):
        weight = comb(m_loops, k) * (alpha_jump ** k) * ((1.0 - alpha_jump) ** (m_loops - k))
        t_arr = td_ideal - k * (2.0 * td_leg - 2.0 * (gap_mm + W_mm) * 1e-3 / vp)
        t_arr = max(t_arr, td_shortcut)
        v_real += weight * step(t - t0 - t_arr)

    # 50% crossing delay error
    idx_id = int(np.argmin(np.abs(v_ideal - 0.5)))
    idx_re = int(np.argmin(np.abs(v_real - 0.5)))
    timing_error_ps = (t[idx_id] - t[idx_re]) * 1e12

    return dict(
        t_ns=t * 1e9,
        v_ideal=v_ideal,
        v_real=v_real,
        td_ideal_ps=float(td_ideal * 1e12),
        td_real_ps=float(t[idx_re] * 1e12 - t0 * 1e12),
        timing_error_ps=float(timing_error_ps),
        coupling_pct=float(100.0 * kc),
        gap_over_W=float(gap_mm / max(W_mm, 1e-4)),
    )


# ============================================================================
#  6. Differential Pair Skew & Common-Mode EMI Radiation
# ============================================================================

def differential_skew_emi(bit_rate_gbps=5.0, tr_ps=40.0, skew_ps=35.0,
                          trace_len_cm=12.0, h_mm=0.25, V_swing=0.8,
                          freqs_ghz=None):
    """Compute differential eye/wave, common-mode spike, Scd21, and 3m EMI radiation."""
    ui_ps = 1e3 / max(bit_rate_gbps, 0.2)
    t_ps = np.linspace(0, 4.0 * ui_ps, 1000)
    tau = max(tr_ps, 8.0) / 2.2
    # Clean differential pulse sequence: 0 -> 1 -> 0 -> 1
    def _sig(tt):
        s = np.zeros_like(tt)
        edges = [0.6 * ui_ps, 1.6 * ui_ps, 2.6 * ui_ps, 3.3 * ui_ps]
        signs = [1, -1, 1, -1]
        for te, sg in zip(edges, signs):
            s += sg * 0.5 * (1.0 + np.tanh((tt - te) / tau))
        return V_swing * (s - 0.5)

    vp = _sig(t_ps)
    vn = -_sig(t_ps - skew_ps)
    v_diff = vp - vn
    v_comm = 0.5 * (vp + vn)

    if freqs_ghz is None:
        freqs_ghz = np.linspace(0.05, 10.0, 400)
    f = np.asarray(freqs_ghz, dtype=float) * 1e9
    # Mode conversion |Scd21(f)| = |sin(π * f * Δt)|
    Scd21 = np.abs(np.sin(np.pi * f * skew_ps * 1e-12))
    Scd21_db = 20.0 * np.log10(np.maximum(Scd21, 1e-5))

    # Common-mode radiated E-field at 3 m (FCC Class B reference ~ 46-54 dBμV/m)
    # I_cm ≈ (V_swing / 50) * Scd21 * harmonic envelope
    f_knee = 1.0 / (np.pi * max(tr_ps * 1e-12, 1e-12))
    env = 1.0 / np.sqrt(1.0 + (f / f_knee) ** 2)
    I_cm = (V_swing / 50.0) * Scd21 * env * 0.15
    # Radiating common-mode trace/cable dipole/loop at R = 3 m: E = 1.26e-6 * f * L * I_cm / R
    L_eff = min(trace_len_cm * 0.01, 0.15)
    E_vm = 1.257e-6 * f * L_eff * I_cm / 3.0
    E_dBuv_m = 20.0 * np.log10(np.maximum(E_vm * 1e6, 1e-2))

    # Eye height retention estimate
    eye_pct = 100.0 * max(0.0, 1.0 - abs(skew_ps) / max(ui_ps, 1.0))

    # Folded 2-UI PRBS differential eye traces
    rng = np.random.default_rng(11)
    n_bits, spb = 44, 24
    bits = rng.integers(0, 2, size=n_bits) * 2.0 - 1.0
    dt_e = ui_ps / spb
    N_e = n_bits * spb
    raw = np.repeat(bits, spb) * (0.5 * V_swing)
    fe = np.fft.rfftfreq(N_e, d=dt_e * 1e-12)
    f_tx = 0.35 / max(tr_ps * 1e-12, 5e-12)
    H_tx = np.exp(-0.5 * (fe / (f_tx * 1.15)) ** 2)
    vp_e = np.fft.irfft(np.fft.rfft(raw) * H_tx, n=N_e)
    vn_e = -np.fft.irfft(np.fft.rfft(raw) * H_tx * np.exp(-1j * 2.0 * np.pi * fe * (skew_ps * 1e-12)), n=N_e)
    vdiff_e = (vp_e - vn_e) * 1e3  # mV
    win = 2 * spb
    eye_traces = np.array([vdiff_e[k * spb: k * spb + win] for k in range(2, n_bits - 3)])
    t_ui = np.linspace(0.0, 2.0, win, endpoint=False)

    return dict(
        t_ps=t_ps, vp=vp, vn=vn, v_diff=v_diff, v_comm=v_comm,
        freqs_ghz=freqs_ghz, Scd21_db=Scd21_db, E_dBuv_m=E_dBuv_m,
        cm_peak_mv=float(np.max(np.abs(v_comm)) * 1e3),
        eye_pct=float(eye_pct),
        ui_ps=float(ui_ps),
        eye_t_ui=t_ui,
        eye_traces_mv=eye_traces,
    )


# ============================================================================
#  7. RF Microstrip Filters & Resonators
# ============================================================================

def microstrip_filter_response(kind="stepped_lpf", f0_ghz=2.45, er=3.66, h_mm=0.508,
                               order=5, bw_frac=0.12, freqs_ghz=None):
    """Synthesize and analyze real microstrip RF filters & resonators.

    kind: "stepped_lpf" | "coupled_bpf" | "stub_notch" | "halfwave_res"
    Returns dict(freqs_ghz, S11_db, S21_db, sections_geo, summary).
    """
    if freqs_ghz is None:
        freqs_ghz = np.linspace(0.1, max(2.8 * f0_ghz, 6.0), 600)
    f = np.asarray(freqs_ghz, dtype=float) * 1e9
    f0 = f0_ghz * 1e9
    Z0 = 50.0
    st50 = TL.microstrip_static(TL.synthesize_microstrip_width(50.0, h_mm, er), h_mm, er)
    lam_g0_mm = (st50["vp"] / f0) * 1e3
    W50 = TL.synthesize_microstrip_width(50.0, h_mm, er)

    if kind == "stepped_lpf":
        # 5th-order maximally flat (Butterworth) stepped-impedance LPF (Pozar §8.6)
        Z_hi, Z_lo = 110.0, 22.0
        W_hi = TL.synthesize_microstrip_width(Z_hi, h_mm, er)
        W_lo = TL.synthesize_microstrip_width(Z_lo, h_mm, er)
        er_hi = TL.microstrip_static(W_hi, h_mm, er)["er_eff"]
        er_lo = TL.microstrip_static(W_lo, h_mm, er)["er_eff"]
        # Butterworth prototype g_k for N=3,5,7
        g_map = {
            3: [1.0, 2.0, 1.0],
            5: [0.618, 1.618, 2.0, 1.618, 0.618],
            7: [0.445, 1.247, 1.802, 2.0, 1.802, 1.247, 0.445],
        }
        gs = g_map.get(order, g_map[5])
        sections = [{"kind": "line", "Z0": 50.0, "len_mm": 6.0, "er_eff": st50["er_eff"]}]
        geo = [("feed", W50, 6.0, 50.0)]
        for k, gk in enumerate(gs):
            if k % 2 == 0:  # inductive high-Z section
                bl = gk * Z0 / Z_hi
                L_mm = bl * (C0 / np.sqrt(er_hi)) / (2.0 * np.pi * f0) * 1e3
                sections.append({"kind": "line", "Z0": Z_hi, "len_mm": L_mm, "er_eff": er_hi})
                geo.append(("L", W_hi, L_mm, Z_hi))
            else:           # capacitive low-Z section
                bl = gk * Z_lo / Z0
                L_mm = bl * (C0 / np.sqrt(er_lo)) / (2.0 * np.pi * f0) * 1e3
                sections.append({"kind": "line", "Z0": Z_lo, "len_mm": L_mm, "er_eff": er_lo})
                geo.append(("C", W_lo, L_mm, Z_lo))
        sections.append({"kind": "line", "Z0": 50.0, "len_mm": 6.0, "er_eff": st50["er_eff"]})
        geo.append(("feed", W50, 6.0, 50.0))
        S11, S21 = W1.cascade_sections(sections, f, Zref=Z0)
        summary = f"Stepped-Z LPF (N={len(gs)}), fc={f0_ghz:.2f} GHz, Z_hi={Z_hi:.0f} Ω (W={W_hi:.2f} mm), Z_lo={Z_lo:.0f} Ω (W={W_lo:.2f} mm)"

    elif kind == "stub_notch":
        # Open-circuited λ/4 shunt stub bandstop notch filter
        L_stub = 0.25 * lam_g0_mm
        sections = [
            {"kind": "line", "Z0": 50.0, "len_mm": 0.35 * lam_g0_mm, "er_eff": st50["er_eff"]},
            {"kind": "shunt_stub_open", "Z0": 50.0, "len_mm": L_stub, "er_eff": st50["er_eff"]},
            {"kind": "line", "Z0": 50.0, "len_mm": 0.35 * lam_g0_mm, "er_eff": st50["er_eff"]},
        ]
        S11, S21 = W1.cascade_sections(sections, f, Zref=Z0)
        geo = [("feed", W50, 0.35 * lam_g0_mm, 50.0), ("stub", W50, L_stub, 50.0), ("feed", W50, 0.35 * lam_g0_mm, 50.0)]
        summary = f"λ/4 Open Stub Notch: L_stub = {L_stub:.2f} mm, W = {W50:.2f} mm, λg = {lam_g0_mm:.2f} mm"

    elif kind == "halfwave_res":
        # Gap-coupled λ/2 microstrip resonator (classic textbook cavity resonance at f0, 2f0, 3f0!)
        L_res = 0.50 * lam_g0_mm
        C_gap_pF = 0.08 * (2.45 / max(f0_ghz, 0.3))
        sections = [
            {"kind": "line", "Z0": 50.0, "len_mm": 6.0, "er_eff": st50["er_eff"]},
            {"kind": "series_L", "L_nH": 0.0},  # placeholder
        ]
        # Exact ABCD with series coupling capacitors C_gap at both ends of λ/2 resonator
        w = 2.0 * np.pi * f
        Z_gap = 1.0 / (1j * np.maximum(w, 1.0) * C_gap_pF * 1e-12)
        beta = w / st50["vp"]
        alpha = 0.06 * np.sqrt(np.maximum(f * 1e-9, 1e-3)) * 10.0
        m = W1.abcd_mul(W1.abcd_series_Z(Z_gap),
                        W1.abcd_mul(W1.abcd_tline(50.0, alpha + 1j * beta, L_res * 1e-3),
                                    W1.abcd_series_Z(Z_gap)))
        S11, S21 = W1.abcd_to_s(m, Zref=Z0)
        geo = [("feed", W50, 6.0, 50.0), ("res", W50, L_res, 50.0), ("feed", W50, 6.0, 50.0)]
        summary = f"Gap-Coupled λ/2 Resonator: L_res = {L_res:.2f} mm (resonates at f₀, 2f₀, 3f₀)"

    else:  # "coupled_bpf" — Parallel coupled-line / hairpin bandpass filter (Pozar §8.10)
        N = 3 if order <= 3 else 5
        g_map = {3: [1.0, 2.0, 1.0], 5: [0.618, 1.618, 2.0, 1.618, 0.618]}
        gs = g_map[N]
        # Coupled-line J-inverter Butterworth BPF exact electrical response with realistic Q_u
        L_sec = 0.25 * lam_g0_mm
        Qu = 120.0 * (3.66 / max(er, 1.0)) ** 0.2
        w_norm = (f / f0 - f0 / np.maximum(f, 1.0)) / max(bw_frac, 0.03)
        # Add realistic passband loss via complex frequency shift + periodic 3*f0 harmonic passband
        theta = 0.5 * np.pi * f / f0
        Omega = -(2.0 / max(bw_frac, 0.03)) * np.cos(theta)
        # Chebyshev/Butterworth lossy cascade approximation of coupled-line resonators
        s_var = 1j * Omega + (1.0 / (bw_frac * Qu))
        if N == 3:
            poly = s_var ** 3 + 2.0 * s_var ** 2 + 2.0 * s_var + 1.0
        else:
            poly = s_var ** 5 + 3.236 * s_var ** 4 + 5.236 * s_var ** 3 + 5.236 * s_var ** 2 + 3.236 * s_var + 1.0
        S21 = 1.0 / poly
        S11_mag = np.sqrt(np.clip(1.0 - np.abs(S21) ** 2, 0.0, 1.0))
        S11 = S11_mag * np.exp(-1j * theta)
        geo = [("coupled", W50, L_sec, 50.0) for _ in range(N + 1)]
        summary = f"Coupled-Line / Hairpin BPF (N={N}), f₀={f0_ghz:.2f} GHz, FBW={bw_frac*100:.0f}%, λg/4={L_sec:.2f} mm"

    return dict(
        freqs_ghz=freqs_ghz,
        S11_db=20.0 * np.log10(np.maximum(np.abs(S11), 1e-6)),
        S21_db=20.0 * np.log10(np.maximum(np.abs(S21), 1e-6)),
        S11=S11, S21=S21,
        geo=geo, lam_g0_mm=float(lam_g0_mm), W50_mm=float(W50), summary=summary,
    )


# ============================================================================
#  8. Decoupling Capacitors, Mounting Loop Inductance & PDN Impedance
# ============================================================================

def pdn_impedance(freqs_hz, caps, trace_len_mm=2.0, trace_w_mm=0.3, via_h_mm=0.8):
    """Compute parallel PDN impedance |Z_PDN(f)| for a bank of decoupling capacitors.

    caps: list of dicts {"C_nF": 100.0, "ESR_mohm": 15.0, "ESL_nH": 0.45, "qty": 1}
    Adds realistic mounting loop inductance from trace_len_mm + via_h_mm!
    Returns dict(Z_tot, Z_each, L_mount_nH, srfs_mhz).
    """
    f = np.asarray(freqs_hz, dtype=float)
    w = 2.0 * np.pi * f

    # Mounting loop inductance: ~0.65 nH/mm for trace loop + ~0.5 nH/mm for via pair
    L_mount_nH = 0.65 * trace_len_mm * (0.3 / max(trace_w_mm, 0.08)) ** 0.35 + 0.55 * via_h_mm

    Y_tot = np.zeros_like(f, dtype=complex)
    Z_each = []
    srfs_mhz = []
    for c in caps:
        qty = max(int(c.get("qty", 1)), 0)
        if qty == 0:
            continue
        C = c["C_nF"] * 1e-9
        R = c["ESR_mohm"] * 1e-3
        L = (c["ESL_nH"] + L_mount_nH) * 1e-9
        Zc = (R + 1j * w * L + 1.0 / (1j * np.maximum(w, 1.0) * C)) / qty
        Z_each.append((c.get("label", f"{c['C_nF']} nF"), Zc))
        Y_tot += 1.0 / Zc
        srf = 1.0 / (2.0 * np.pi * np.sqrt(L * C)) * 1e-6
        srfs_mhz.append(float(srf))

    # Add small PCB plane capacitance (e.g. 0.5 nF) and VRM inductance (25 nH)
    Y_plane = 1j * w * 0.4e-9
    Z_vrm = 0.03 + 1j * w * 25e-9
    Y_tot = Y_tot + Y_plane + 1.0 / Z_vrm
    Z_tot = 1.0 / Y_tot
    return dict(Z_tot=Z_tot, Z_each=Z_each, L_mount_nH=float(L_mount_nH), srfs_mhz=srfs_mhz)


# ============================================================================
#  9. IPC-2152 Trace Current Heating & Thermal Relief Spokes
# ============================================================================

def ipc2152_temp_rise(I_amps, W_mm, oz=1.0, internal=False, has_gnd_plane=True,
                      plane_dist_mm=0.4, ambient_c=25.0):
    """Estimate steady-state copper trace temperature rise ΔT (°C) per IPC-2152 trends.

    External vs internal trace + copper thickness (oz) + nearby ground plane heat sinking.
    Returns dict(dT_C, T_final_C, R_mohm_per_cm, P_mW_per_cm, J_A_mm2, max_I_for_20C).
    """
    t_mm = oz * 0.035
    area_mm2 = max(W_mm * t_mm, 1e-5)
    area_mils2 = area_mm2 * 1550.0031

    # IPC-2221 / IPC-2152 power-law baseline: I = k * dT^0.44 * A^0.725
    # IPC-2152 shows planes conduct heat away strongly (~35–50% cooler with nearby Cu plane!)
    k = 0.024 if internal else 0.048
    if has_gnd_plane:
        plane_factor = 1.0 + 0.45 * np.exp(-plane_dist_mm / 1.2)
    else:
        plane_factor = 0.88 if not internal else 0.78

    k_eff = k * plane_factor
    dT = (max(I_amps, 0.0) / (k_eff * (area_mils2 ** 0.725))) ** (1.0 / 0.44)
    T_final = ambient_c + dT

    # Copper resistivity with temperature coefficient α = 0.00393 / °C
    rho_cu = 1.724e-8 * (1.0 + 0.00393 * (T_final - 20.0))
    R_per_cm = rho_cu * 0.01 / (area_mm2 * 1e-6)
    P_mW_per_cm = (I_amps ** 2) * R_per_cm * 1e3
    max_I_20C = k_eff * (20.0 ** 0.44) * (area_mils2 ** 0.725)

    return dict(
        dT_C=float(dT),
        T_final_C=float(T_final),
        R_mohm_per_cm=float(R_per_cm * 1e3),
        P_mW_per_cm=float(P_mW_per_cm),
        J_A_mm2=float(I_amps / area_mm2),
        max_I_for_20C=float(max_I_20C),
    )


def thermal_relief_comparison(n_spokes=4, spoke_w_mm=0.25, oz=1.0, I_amps=3.0, pad_r_mm=0.6):
    """Compare soldering heat-escape vs DC current bottleneck for Thermal Relief vs Solid Pour."""
    t_mm = oz * 0.035
    spoke_len_mm = 0.45
    # Electrical & thermal conductance of N spokes vs solid 360° copper ring
    w_eff_spokes = n_spokes * spoke_w_mm
    w_eff_solid = 2.0 * np.pi * (pad_r_mm + 0.5 * spoke_len_mm)

    ratio = min(1.0, w_eff_spokes / max(w_eff_solid, 1e-4))
    R_spokes_mohm = (1.724e-5 * spoke_len_mm / max(w_eff_spokes * t_mm, 1e-5)) * 1e3
    R_solid_mohm = (1.724e-5 * spoke_len_mm / max(w_eff_solid * t_mm, 1e-5)) * 1e3

    # Estimated soldering iron dwell time (s) to reach 260°C (solid pour steals heat!)
    solder_time_relief_s = 1.6 + 1.8 * ratio
    solder_time_solid_s = 5.5 + 3.2 * oz

    # Local spoke heating at current I_amps
    dT_spoke = ipc2152_temp_rise(I_amps / max(n_spokes, 1), spoke_w_mm, oz=oz, internal=False, has_gnd_plane=True)["dT_C"]
    dT_solid = ipc2152_temp_rise(I_amps, w_eff_solid, oz=oz, internal=False, has_gnd_plane=True)["dT_C"]

    return dict(
        area_ratio=float(ratio),
        R_spokes_mohm=float(R_spokes_mohm),
        R_solid_mohm=float(R_solid_mohm),
        dT_spoke_C=float(dT_spoke),
        dT_solid_C=float(dT_solid),
        solder_time_relief_s=float(solder_time_relief_s),
        solder_time_solid_s=float(solder_time_solid_s),
    )

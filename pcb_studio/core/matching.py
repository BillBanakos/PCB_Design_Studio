"""
core/matching.py — Smith chart & PCB microstrip impedance matching
(L-network, open/short physical microstrip stub, λ/4 transformer, multi-section taper).
"""

import numpy as np
from .substrates import C0
from . import transmission_lines as TL


def gamma(Z, Z0=50.0):
    Z = np.asarray(Z, dtype=complex)
    return (Z - Z0) / (Z + Z0)


def z_from_gamma(G, Z0=50.0):
    G = np.asarray(G, dtype=complex)
    return Z0 * (1.0 + G) / (1.0 - G)


def vswr(G):
    g = np.abs(G)
    return np.where(g < 1.0, (1.0 + g) / (1.0 - np.minimum(g, 0.999999)), np.inf)


def return_loss_db(G):
    return -20.0 * np.log10(np.maximum(np.abs(G), 1e-12))


def zin_line(ZL, Z0, beta_l):
    t = np.tan(beta_l)
    return Z0 * (ZL + 1j * Z0 * t) / (Z0 + 1j * ZL * t)


def l_network(ZL, Z0=50.0):
    """Lossless L-network solutions (Pozar §5.1)."""
    RL, XL = ZL.real, ZL.imag
    sols = []
    if RL > Z0:
        root = np.sqrt(RL / Z0) * np.sqrt(max(RL ** 2 + XL ** 2 - Z0 * RL, 0.0))
        for sgn in (+1, -1):
            B = (XL + sgn * root) / (RL ** 2 + XL ** 2)
            X = 1.0 / B + XL * Z0 / RL - Z0 / (B * RL)
            sols.append(dict(topology="shunt-first", B=B, X=X))
    if RL < Z0:
        root = np.sqrt(max(RL * (Z0 - RL), 0.0))
        for sgn in (+1, -1):
            X = sgn * root - XL
            B = sgn * np.sqrt((Z0 - RL) / RL) / Z0
            sols.append(dict(topology="series-first", B=B, X=X))
    if np.isclose(RL, Z0):
        sols.append(dict(topology="series-first", B=0.0, X=-XL))
    return sols


def l_network_input(ZL, sol):
    if sol["topology"] == "shunt-first":
        Yp = 1.0 / ZL + 1j * sol["B"]
        return 1.0 / Yp + 1j * sol["X"]
    Zs = ZL + 1j * sol["X"]
    return 1.0 / (1.0 / Zs + 1j * sol["B"])


def lumped_values(X=None, B=None, f_hz=2.45e9):
    w = 2.0 * np.pi * f_hz
    out = {}
    if X is not None:
        out["series"] = ("L", X / w) if X > 0 else ("C", -1.0 / (w * X)) if X < 0 else ("—", 0.0)
    if B is not None:
        out["shunt"] = ("C", B / w) if B > 0 else ("L", -1.0 / (w * B)) if B < 0 else ("—", 0.0)
    return out


def single_stub_shunt(ZL, Z0=50.0, stub="open"):
    """Single shunt microstrip stub (Pozar §5.2): returns list of dict(d, l) in λg."""
    RL, XL = ZL.real, ZL.imag
    sols = []
    if np.isclose(RL, Z0):
        ts = [-XL / (2.0 * Z0)]
    else:
        root = np.sqrt(max(RL * ((Z0 - RL) ** 2 + XL ** 2) / Z0, 0.0))
        ts = [(XL + root) / (RL - Z0), (XL - root) / (RL - Z0)]
    for t in ts:
        d = np.arctan(t) / (2.0 * np.pi)
        if d < 0:
            d += 0.5
        G = RL * (1.0 + t ** 2) / (RL ** 2 + (XL + Z0 * t) ** 2)
        B = (RL ** 2 * t - (Z0 - XL * t) * (XL + Z0 * t)) / (Z0 * (RL ** 2 + (XL + Z0 * t) ** 2))
        if stub == "open":
            l = np.arctan(-B * Z0) / (2.0 * np.pi)
        else:
            l = np.arctan(1.0 / (B * Z0)) / (2.0 * np.pi) if abs(B) > 1e-12 else 0.25
        if l < 0:
            l += 0.5
        sols.append(dict(d=float(d), l=float(l), stub=stub, G=float(G), B=float(B)))
    return sols


def stub_sweep(ZL, sol, f0_hz, freqs_hz, Z0=50.0):
    """Frequency sweep Γ(f) for a single shunt stub matched at f0."""
    out = []
    for f in freqs_hz:
        r = f / f0_hz
        Z_d = zin_line(ZL, Z0, 2.0 * np.pi * sol["d"] * r)
        bl = 2.0 * np.pi * sol["l"] * r
        Y_stub = (1j * np.tan(bl) / Z0) if sol["stub"] == "open" else (-1j / (Z0 * np.tan(bl) + 1e-12))
        Zin = 1.0 / (1.0 / Z_d + Y_stub)
        out.append(gamma(Zin, Z0))
    return np.array(out)


def quarter_wave_pcb(RL, Z0=50.0, f0_hz=2.45e9, h_mm=0.508, er=3.66):
    """Physical PCB quarter-wave transformer dimensions & sweep."""
    Zq = float(np.sqrt(max(RL, 1.0) * Z0))
    Wq = TL.synthesize_microstrip_width(Zq, h_mm, er)
    st = TL.microstrip_static(Wq, h_mm, er)
    Lq_mm = 0.25 * (st["vp"] / f0_hz) * 1e3
    return dict(Zq=Zq, Wq_mm=Wq, Lq_mm=Lq_mm, er_eff=st["er_eff"])


def smith_grid(ax, color="#3a3f4b", text_color="#9aa0aa"):
    """Draw a clean dark-themed impedance Smith chart grid on matplotlib axes."""
    th = np.linspace(0, 2 * np.pi, 360)
    ax.plot(np.cos(th), np.sin(th), color=color, lw=1.2)
    ax.axhline(0, color=color, lw=0.8)
    for r in (0.2, 0.5, 1.0, 2.0, 5.0):
        xc = r / (1.0 + r)
        rad = 1.0 / (1.0 + r)
        lw = 1.1 if r == 1.0 else 0.65
        ax.plot(xc + rad * np.cos(th), rad * np.sin(th), color=color, lw=lw, alpha=0.8)
        ax.text(xc - rad + 0.02, 0.03, f"{r:g}", color=text_color, fontsize=7.5)
    for x in (0.2, 0.5, 1.0, 2.0, 5.0):
        for sgn in (+1, -1):
            rad = 1.0 / x
            yc = sgn * rad
            ang = np.linspace(0, 2 * np.pi, 400)
            gx = 1.0 + rad * np.cos(ang)
            gy = yc + rad * np.sin(ang)
            mask = gx ** 2 + gy ** 2 <= 1.001
            ax.plot(np.where(mask, gx, np.nan), np.where(mask, gy, np.nan), color=color, lw=0.65, alpha=0.75)
    ax.set_aspect("equal")
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-1.12, 1.12)
    ax.set_xticks([])
    ax.set_yticks([])

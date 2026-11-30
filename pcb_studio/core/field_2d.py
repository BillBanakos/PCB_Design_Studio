"""
core/field_2d.py — Real 2D Quasi-TEM Finite-Difference Laplace Solver.

Solves  ∇·(ε(x,y) ∇Φ) = 0  on a 2D PCB cross-section using sparse direct
factorization (`scipy.sparse.linalg.spsolve`).

Supports:
  - Microstrip (with optional solder mask overlay!)
  - Stripline (two ground planes, pure TEM)
  - Grounded Coplanar Waveguide (CPWG: side grounds + bottom ground)
  - Differential Microstrip (Even Mode [+1V, +1V] and Odd Mode [+1V, -1V])

Extracts directly from the solved EM field (NO curve fitting):
  - Potential Φ(x, y)
  - Electric field Ex(x, y), Ey(x, y), |E(x, y)|
  - Capacitance C' (with dielectric) and C0' (in vacuum, ε=1)
  - Exact quasi-TEM ε_eff = C' / C0', Z0 = 1 / (c0 * sqrt(C' * C0')), vp = c0 / sqrt(ε_eff)
  - Electric energy fraction stored in air vs. dielectric vs. solder mask
  - Ground plane return current distribution J_ret(x) (proportional to normal D on GND!)
  - Copper trace surface charge density ρ_s(x) (shows edge crowding!)
"""

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

from .substrates import C0, EPS0


def _solve_laplace_2d(eps_r, fixed_mask, fixed_val, dx, dy):
    """Solve ∇·(ε_r ∇Φ) = 0 on an (ny, nx) grid with Dirichlet nodes in fixed_mask."""
    ny, nx = eps_r.shape
    N = nx * ny

    # Build sparse matrix via vectorized COO assembly (fast: <40 ms for 120x70)
    idx = np.arange(N).reshape(ny, nx)
    free = ~fixed_mask
    # Boundary cells (outer box edges) are either Dirichlet (0V ground box) or Neumann
    free[0, :] = False
    free[-1, :] = False
    free[:, 0] = False
    free[:, -1] = False

    fi, fj = np.where(free)
    p = idx[fi, fj]

    # Harmonic / arithmetic face permittivities
    e_c = eps_r[fi, fj]
    e_e = 0.5 * (e_c + eps_r[fi, fj + 1])
    e_w = 0.5 * (e_c + eps_r[fi, fj - 1])
    e_n = 0.5 * (e_c + eps_r[fi + 1, fj])
    e_s = 0.5 * (e_c + eps_r[fi - 1, fj])

    inv_dx2 = 1.0 / (dx * dx)
    inv_dy2 = 1.0 / (dy * dy)

    ce = e_e * inv_dx2
    cw = e_w * inv_dx2
    cn = e_n * inv_dy2
    cs = e_s * inv_dy2
    cc = -(ce + cw + cn + cs)

    # Fixed / boundary nodes: Φ_i = fixed_val_i
    bi, bj = np.where(~free)
    pb = idx[bi, bj]

    rows = np.concatenate([p, p, p, p, p, pb])
    cols = np.concatenate([p, idx[fi, fj + 1], idx[fi, fj - 1], idx[fi + 1, fj], idx[fi - 1, fj], pb])
    vals = np.concatenate([cc, ce, cw, cn, cs, np.ones_like(pb, dtype=float)])

    rhs = np.zeros(N, dtype=float)
    rhs[pb] = fixed_val[bi, bj]

    A = sparse.coo_matrix((vals, (rows, cols)), shape=(N, N)).tocsc()
    phi = spsolve(A, rhs).reshape(ny, nx)
    return phi


def _field_and_energy(phi, eps_r, dx, dy):
    """Compute cell-centered Ex, Ey, |E| for plotting AND variationally exact
    staggered-face electrostatic energy U = 0.5 * eps0 * ∫ eps |∇Φ|² dA."""
    # Exact staggered-face gradients (matches discrete Laplace operator identically!)
    dphi_dx = (phi[:, 1:] - phi[:, :-1]) / dx
    dphi_dy = (phi[1:, :] - phi[:-1, :]) / dy
    eps_x = 0.5 * (eps_r[:, 1:] + eps_r[:, :-1])
    eps_y = 0.5 * (eps_r[1:, :] + eps_r[:-1, :])
    ux = 0.5 * EPS0 * eps_x * (dphi_dx ** 2) * dx * dy
    uy = 0.5 * EPS0 * eps_y * (dphi_dy ** 2) * dx * dy
    U = float(np.sum(ux) + np.sum(uy))

    # Cell-centered E-field for smooth streamplot / contour visualization
    Ey, Ex = np.gradient(-phi, dy, dx)
    Emag = np.sqrt(Ex * Ex + Ey * Ey)
    return Ex, Ey, Emag, U, ux, uy


def solve_cross_section(
    topology="microstrip",
    W_mm=1.1,
    h_mm=0.508,
    er=3.66,
    t_mm=0.035,
    gap_mm=0.4,
    soldermask=False,
    sm_er=3.3,
    sm_t_mm=0.025,
    mode="odd",
    nx=131,
    ny=75,
):
    """Solve 2D quasi-TEM fields for a PCB transmission-line cross-section.

    topology: "microstrip" | "stripline" | "cpwg" | "differential"
    mode (for differential): "odd" (+1V/-1V) | "even" (+1V/+1V)

    Returns a rich dict with grid coordinates (mm), Phi, Ex, Ey, Emag,
    material masks, Z0, er_eff, vp, C_pF_m, L_nH_m, air/dielectric energy %,
    ground return current density J_ret(x), and trace charge density rho_s(x).
    """
    W = max(float(W_mm), 0.05)
    h = max(float(h_mm), 0.05)
    t = max(float(t_mm), 0.015)
    G = max(float(gap_mm), 0.05)

    # Physical domain extents (mm) chosen wide enough to keep shield walls far away
    if topology == "differential":
        span_x = max(7.0 * h, 4.0 * W + 3.0 * G)
    elif topology == "cpwg":
        span_x = max(7.0 * h, 3.0 * W + 4.0 * G)
    else:
        span_x = max(12.0 * h, 4.5 * W)

    if topology == "stripline":
        # Total ground-to-ground spacing = 2*h (centered trace at y = h)
        span_y = 2.0 * h
    else:
        span_y = 6.0 * h

    x = np.linspace(-span_x / 2.0, span_x / 2.0, nx)
    if topology in ("microstrip", "stripline"):
        # Snap x so the strip edges (±W/2) sit at a fixed position relative to the grid
        # (removes width-quantization scatter). Benchmarked against a fine-grid reference:
        # microstrip -> edges midway between nodes; stripline -> edges on nodes.
        on_node = 0.5 * ((nx - 1) % 2)
        frac = on_node if topology == "stripline" else 0.5 - on_node
        dx0 = span_x / (nx - 1)
        n_half = max(2.0, round(0.5 * W / dx0 - frac)) + frac
        x = (np.arange(nx) - 0.5 * (nx - 1)) * (0.5 * W / n_half)
    # Snap y so that y = h lands exactly on a grid row for crisp dielectric interface
    if topology != "stripline":
        j_h = max(6, int(round(ny * (h / span_y))))
        dy_mm = h / j_h
        y = np.arange(ny) * dy_mm
    else:
        y = np.linspace(0.0, span_y, ny)
        dy_mm = y[1] - y[0]
        j_h = ny // 2

    dx_mm = x[1] - x[0]
    dx = dx_mm * 1e-3
    dy = dy_mm * 1e-3
    X, Y = np.meshgrid(x, y)

    # Material permittivity map
    eps_r = np.ones((ny, nx), dtype=float)
    sub_mask = np.zeros((ny, nx), dtype=bool)
    sm_mask = np.zeros((ny, nx), dtype=bool)
    copper_sig = np.zeros((ny, nx), dtype=bool)
    copper_gnd = np.zeros((ny, nx), dtype=bool)

    fixed_mask = np.zeros((ny, nx), dtype=bool)
    fixed_val = np.zeros((ny, nx), dtype=float)

    # Bottom ground plane at y = 0
    copper_gnd[0, :] = True
    fixed_mask[0, :] = True
    fixed_val[0, :] = 0.0

    # Ensure copper thickness spans at least 1 cell (2 nodes: j_h .. j_h+nt)
    nt = max(1, int(round(t / dy_mm)))
    t_vis = nt * dy_mm

    if topology == "stripline":
        sub_mask[:, :] = True
        eps_r[:, :] = er
        copper_gnd[-1, :] = True
        fixed_mask[-1, :] = True
        fixed_val[-1, :] = 0.0
        sig = (np.abs(X) <= W / 2.0 + 1e-9) & (Y >= h - t_vis / 2.0) & (Y <= h + t_vis / 2.0)
        copper_sig |= sig
        fixed_mask |= sig
        fixed_val[sig] = 1.0

    elif topology == "microstrip":
        sub_mask[:j_h + 1, :] = True
        eps_r[sub_mask] = er
        sig = (np.abs(X) <= W / 2.0 + 1e-9) & (Y >= h - 1e-9) & (Y <= h + t_vis + 1e-9)
        copper_sig |= sig
        if soldermask:
            sm_h = max(sm_t_mm, 1.5 * dy_mm)
            sm_mask = (~sub_mask) & (~sig) & (
                (Y <= h + sm_h) | ((np.abs(X) <= W / 2.0 + sm_h) & (Y <= h + t_vis + sm_h))
            )
            eps_r[sm_mask] = sm_er
        fixed_mask |= sig
        fixed_val[sig] = 1.0

    elif topology == "cpwg":
        sub_mask[:j_h + 1, :] = True
        eps_r[sub_mask] = er
        sig = (np.abs(X) <= W / 2.0) & (Y >= h - 1e-9) & (Y <= h + t_vis + 1e-9)
        gnd_side = (np.abs(X) >= W / 2.0 + G) & (Y >= h - 1e-9) & (Y <= h + t_vis + 1e-9)
        copper_sig |= sig
        copper_gnd |= gnd_side
        if soldermask:
            sm_h = max(sm_t_mm, 1.5 * dy_mm)
            sm_mask = (~sub_mask) & (~sig) & (~gnd_side) & (Y <= h + t_vis + sm_h)
            eps_r[sm_mask] = sm_er
        fixed_mask |= sig | gnd_side
        fixed_val[sig] = 1.0
        fixed_val[gnd_side] = 0.0

    elif topology == "differential":
        sub_mask[:j_h + 1, :] = True
        eps_r[sub_mask] = er
        xc = 0.5 * (W + G)
        sig_l = (np.abs(X + xc) <= W / 2.0) & (Y >= h - 1e-9) & (Y <= h + t_vis + 1e-9)
        sig_r = (np.abs(X - xc) <= W / 2.0) & (Y >= h - 1e-9) & (Y <= h + t_vis + 1e-9)
        copper_sig |= sig_l | sig_r
        if soldermask:
            sm_h = max(sm_t_mm, 1.5 * dy_mm)
            sm_mask = (~sub_mask) & (~copper_sig) & (Y <= h + t_vis + sm_h)
            eps_r[sm_mask] = sm_er
        fixed_mask |= sig_l | sig_r
        fixed_val[sig_l] = 1.0
        fixed_val[sig_r] = -1.0 if mode == "odd" else 1.0

    # Solve with actual dielectric AND in vacuum (ε=1) to extract exact C', C0', ε_eff, Z0
    phi = _solve_laplace_2d(eps_r, fixed_mask, fixed_val, dx, dy)
    Ex, Ey, Emag, U_diel, ux, uy = _field_and_energy(phi, eps_r, dx, dy)

    eps_air = np.ones_like(eps_r)
    phi0 = _solve_laplace_2d(eps_air, fixed_mask, fixed_val, dx, dy)
    _, _, _, U_air, _, _ = _field_and_energy(phi0, eps_air, dx, dy)

    # Energy U = 0.5 * C * V^2 (for 2 symmetric conductors in differential mode, V_each=1V => U_tot = 2 * 0.5 * C_mode * 1^2 = C_mode)
    if topology == "differential":
        C_mode = U_diel          # per-trace capacitance for even or odd mode
        C0_mode = U_air
        er_eff = C_mode / max(C0_mode, 1e-30)
        Z_mode = 1.0 / (C0 * np.sqrt(max(C_mode * C0_mode, 1e-40)))
        Z0 = 2.0 * Z_mode if mode == "odd" else 0.5 * Z_mode
        C_eff = C_mode
        L_eff = 1.0 / (C0 * C0 * C0_mode)
    else:
        C_eff = 2.0 * U_diel
        C0_eff = 2.0 * U_air
        er_eff = C_eff / max(C0_eff, 1e-30)
        Z0 = 1.0 / (C0 * np.sqrt(max(C_eff * C0_eff, 1e-40)))
        L_eff = 1.0 / (C0 * C0 * C0_eff)

    vp = C0 / np.sqrt(er_eff)

    # Energy distribution: air vs substrate vs soldermask (on staggered faces)
    u_tot = max(U_diel, 1e-30)
    sub_x = sub_mask[:, 1:] & sub_mask[:, :-1]
    sub_y = sub_mask[1:, :] & sub_mask[:-1, :]
    sm_x = (sm_mask[:, 1:] | sm_mask[:, :-1]) & (~sub_x)
    sm_y = (sm_mask[1:, :] | sm_mask[:-1, :]) & (~sub_y)
    u_sub = float(np.sum(ux[sub_x]) + np.sum(uy[sub_y]))
    u_sm = float(np.sum(ux[sm_x]) + np.sum(uy[sm_y]))
    u_air = max(0.0, u_tot - u_sub - u_sm)
    pct_sub = 100.0 * u_sub / u_tot
    pct_sm = 100.0 * u_sm / u_tot
    pct_air = 100.0 * u_air / u_tot

    # Ground plane return current distribution J_ret(x) ∝ normal D_y = ε * E_y right above y=0
    Dy_gnd = eps_r[1, :] * (-Ey[1, :])
    J_ret = Dy_gnd / max(np.max(np.abs(Dy_gnd)), 1e-30)

    # Trace surface charge profile along x (normal D right below + above the trace)
    j_bot = max(1, int(round(h / dy_mm)) - 1)
    j_top = min(ny - 2, int(round((h + t_vis) / dy_mm)) + 1)
    D_trace = eps_r[j_bot, :] * np.abs(Ey[j_bot, :]) + eps_r[j_top, :] * np.abs(Ey[j_top, :])
    rho_s = D_trace / max(np.max(D_trace), 1e-30)

    return dict(
        x=x, y=y, X=X, Y=Y,
        phi=phi, Ex=Ex, Ey=Ey, Emag=Emag,
        eps_r=eps_r, sub_mask=sub_mask, sm_mask=sm_mask,
        copper_sig=copper_sig, copper_gnd=copper_gnd,
        Z0=float(Z0),
        Z_mode=float(Z_mode) if topology == "differential" else float(Z0),
        er_eff=float(er_eff),
        vp=float(vp),
        C_pF_m=float(C_eff * 1e12),
        L_nH_m=float(L_eff * 1e9),
        pct_sub=pct_sub,
        pct_air=pct_air,
        pct_sm=pct_sm,
        J_ret=J_ret,
        rho_s=rho_s,
        h_mm=h,
        W_mm=W,
        t_vis_mm=t_vis,
    )

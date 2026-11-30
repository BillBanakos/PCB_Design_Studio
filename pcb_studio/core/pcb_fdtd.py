"""
core/pcb_fdtd.py — Real 2D Planar PCB FDTD Wave Solver (Maxwell TMz Yee grid).

Models electromagnetic wave propagation on planar PCB copper structures:
  - Inside copper trace: ε_r = substrate ε_eff, μ_r = 1.0  (low-Z guided wave channel, v = c/√ε_eff)
  - Outside copper trace: ε_r = 1/η, μ_r = η  (high-Z air/substrate fringing region, v = c0, Courant-stable!)
  - Ground plane slot / split: high series inductance μ_r across trace + slotline propagation sideways!
  - Stitching vias / ground walls: PEC (Ez = 0)

Every wave reflection, corner excess capacitance, slot EMI leakage, stub notch,
and crosstalk coupling emerges directly from solving Maxwell's curl equations!
"""

import numpy as np

PRESETS = [
    ("straight", "Ευθεία γραμμή 50 Ω", "Straight 50 Ω microstrip"),
    ("bend_90", "Γωνία 90° (αιχμηρή — ΚΑΚΟ)", "90° sharp bend (BAD)"),
    ("bend_miter", "Γωνία 45° mitered (ΚΑΛΟ)", "45° mitered bend (GOOD)"),
    ("bend_curve", "Καμπύλη τόξου R=3W (ΚΑΛΟ)", "Curved arc bend R=3W (GOOD)"),
    ("split_gnd", "Κομμένο επίπεδο γείωσης (ΚΑΚΟ)", "Split ground plane slot (BAD)"),
    ("stub_notch", "Ανοιχτό stub λ/4 (παγίδα συντονισμού)", "Quarter-wave open stub (resonance notch)"),
    ("crosstalk", "Συζευγμένες γραμμές — Crosstalk", "Coupled traces — Crosstalk"),
    ("meander_tight", "Στενός μαίανδρος (accordion shortcut)", "Tight serpentine meander (shortcut)"),
    ("via_fence", "Κυματοδηγός με via fence (SIW/CPWG)", "Via-fenced waveguide (SIW/CPWG)"),
    ("width_step", "Αλλαγή πλάτους (ασυνέχεια Z₀)", "Width step (Z₀ mismatch)"),
]


class PCBFDTD2D:
    """2D planar PCB FDTD solver with copper traces, dielectric substrate, slots, and vias."""

    def __init__(self, nx=200, ny=130, ppw=24, npml=16, S=0.48, er_eff=3.3, contrast=18.0):
        self.nx = nx
        self.ny = ny
        self.ppw = ppw
        self.npml = npml
        self.S = S
        self.er_eff = float(er_eff)
        self.contrast = float(contrast)

        self.copper = np.zeros((nx, ny), dtype=bool)
        self.slot = np.zeros((nx, ny), dtype=bool)
        self.pec = np.zeros((nx, ny), dtype=bool)      # stitching vias / ground posts
        self.port_damp = np.zeros((nx, ny), dtype=float)  # quiet launch collar outside port

        self.sources = []        # list of (i, j, amp)
        self.mode = "cw"         # "cw" | "pulse"
        self.probes = {}         # name -> (i, j, history_list)
        self.reset_fields()
        self._build_pml()
        self._update_material_coeffs()

    def reset_fields(self):
        self.Ez = np.zeros((self.nx, self.ny), dtype=float)
        self.Hx = np.zeros((self.nx, self.ny - 1), dtype=float)
        self.Hy = np.zeros((self.nx - 1, self.ny), dtype=float)
        self.avg = np.zeros((self.nx, self.ny), dtype=float)
        self.t = 0
        for k in self.probes:
            i, j, _ = self.probes[k]
            self.probes[k] = (i, j, [])

    def _build_pml(self):
        n = self.npml
        px = np.zeros(self.nx)
        py = np.zeros(self.ny)
        g = (np.arange(n, 0, -1) / n) ** 3
        px[:n] = g
        px[-n:] = g[::-1]
        py[:n] = g
        py[-n:] = g[::-1]
        self.sig_pml = np.maximum(px[:, None], py[None, :]) * 0.42

    def _update_material_coeffs(self):
        """Convert copper / slot / substrate masks into exact spatially-varying FDTD coefficients."""
        # Background (open substrate around trace): high wave impedance, v = c0 (eps*mu = 1)
        eps = np.full((self.nx, self.ny), 1.0 / self.contrast, dtype=float)
        mu = np.full((self.nx, self.ny), self.contrast, dtype=float)

        # Copper trace region: guided wave channel with v = c0 / sqrt(er_eff)
        eps[self.copper] = self.er_eff
        mu[self.copper] = 1.0

        # Ground plane slot: cuts return current -> huge local inductance under trace + slotline channel sideways
        if np.any(self.slot):
            slot_only = self.slot & (~self.copper)
            slot_under = self.slot & self.copper
            # Along open slot: medium impedance slotline that radiates/guides leakage sideways
            eps[slot_only] = 1.2
            mu[slot_only] = 1.2
            # Directly where trace crosses slot: capacitance drops & return inductance jumps sharply!
            eps[slot_under] = 0.55
            mu[slot_under] = 4.5

        sig = self.sig_pml.copy() + self.port_damp
        # Subtle dielectric loss inside copper trace for realism
        sig[self.copper] += 0.0005

        # Electric field update coefficients: Ez^{n+1} = ce_a * Ez^n + ce_b * curl(H)
        self.ce_a = (1.0 - sig) / (1.0 + sig)
        self.ce_b = (self.S / eps) / (1.0 + sig)

        # Magnetic field update coefficients on staggered edges
        sx = 0.5 * (sig[:, 1:] + sig[:, :-1])
        sy = 0.5 * (sig[1:, :] + sig[:-1, :])
        mx = 0.5 * (mu[:, 1:] + mu[:, :-1])
        my = 0.5 * (mu[1:, :] + mu[:-1, :])
        self.chx_a = (1.0 - sx) / (1.0 + sx)
        self.chx_b = (self.S / mx) / (1.0 + sx)
        self.chy_a = (1.0 - sy) / (1.0 + sy)
        self.chy_b = (self.S / my) / (1.0 + sy)

    # ---------------------------------------------------------------- geometry helpers
    def _clear_geometry(self):
        self.copper[:] = False
        self.slot[:] = False
        self.pec[:] = False
        self.port_damp[:] = 0.0
        self.sources = []
        self.probes = {}

    def _add_rect(self, mask, x0, x1, y0, y1, val=True):
        x0, x1 = max(0, int(min(x0, x1))), min(self.nx, int(max(x0, x1)))
        y0, y1 = max(0, int(min(y0, y1))), min(self.ny, int(max(y0, y1)))
        mask[x0:x1, y0:y1] = val

    def _add_via(self, cx, cy, r=2):
        ii, jj = np.ogrid[:self.nx, :self.ny]
        self.pec[(ii - cx) ** 2 + (jj - cy) ** 2 <= r * r] = True

    def _add_line_source(self, x, y0, y1):
        """Smoothly tapered waveport launcher with a quiet off-trace collar to prevent source halo."""
        js = list(range(max(1, int(y0)), min(self.ny - 1, int(y1))))
        if not js:
            self.sources = [(int(x), int(y0), 1.0)]
            return
        mid = 0.5 * (js[0] + js[-1])
        half = max(0.5 * (js[-1] - js[0]) + 0.6, 1.0)
        self.sources = [
            (int(x), int(j), float(0.45 + 0.55 * np.cos(0.5 * np.pi * (j - mid) / half)))
            for j in js
        ]
        # Extend copper trace into left PML so port reflection absorbs cleanly
        ix = int(x)
        self._add_rect(self.copper, 0, ix + 1, min(js) - 1, max(js) + 2)
        # Absorb spurious off-axis launch fringing right at the port collar (outside copper only!)
        collar = np.zeros((self.nx, self.ny), dtype=bool)
        collar[max(0, ix - 4):min(self.nx, ix + 8), :] = True
        collar &= (~self.copper)
        self.port_damp[collar] = 0.45

    def setup(self, preset="straight", mode="pulse", er_eff=3.3, w_cells=10,
              gap_cells=8, slot_len=55, stub_cells=22, guard_stitched=False,
              add_guard=False, miter_frac=0.58):
        """Configure a complete PCB FDTD scenario."""
        self.er_eff = float(er_eff)
        self.mode = mode
        self._clear_geometry()
        self.reset_fields()

        nx, ny, n = self.nx, self.ny, self.npml
        cy = ny // 2
        w = max(4, int(w_cells))
        hw = w // 2
        src_x = n + 2

        if preset == "straight":
            self._add_rect(self.copper, n, nx - n, cy - hw, cy + hw)
            self._add_line_source(src_x, cy - hw + 1, cy + hw - 1)
            self.probes = {"in": (src_x + 22, cy, []), "out": (nx - n - 18, cy, [])}

        elif preset in ("bend_90", "bend_miter", "bend_curve"):
            # Horizontal segment entering from left, turning UP by 90°
            bx = nx // 2
            by = ny // 3
            if preset == "bend_curve":
                R = int(2.6 * w)
                self._add_rect(self.copper, n, bx - R, by - hw, by + hw)
                self._add_rect(self.copper, bx - hw, bx + hw, by + R, ny - n)
                # Smooth circular arc centered at (bx - R, by + R)
                cx_a, cy_a = bx - R, by + R
                ii, jj = np.ogrid[:nx, :ny]
                dist = np.sqrt((ii - cx_a) ** 2 + (jj - cy_a) ** 2)
                arc = (ii >= cx_a) & (jj <= cy_a) & (dist >= R - hw) & (dist <= R + hw)
                self.copper |= arc
            else:
                self._add_rect(self.copper, n, bx + hw, by - hw, by + hw)
                self._add_rect(self.copper, bx - hw, bx + hw, by - hw, ny - n)
                if preset == "bend_miter":
                    # Chamfer outer corner (bottom-right of the turn: high x, low y)
                    cut = int(round(miter_frac * 2.0 * hw * 1.4))
                    for di in range(cut):
                        for dj in range(cut - di):
                            xi = bx + hw - 1 - di
                            yj = by - hw + dj
                            if 0 <= xi < nx and 0 <= yj < ny:
                                self.copper[xi, yj] = False
            self._add_line_source(src_x, by - hw + 1, by + hw - 1)
            self.probes = {
                "in": (src_x + 22, by, []),
                "out": (bx, ny - n - 14, []),
            }

        elif preset == "split_gnd":
            self._add_rect(self.copper, n, nx - n, cy - hw, cy + hw)
            # Ground slot perpendicular to trace across the middle
            sx = nx // 2
            sl = max(10, int(slot_len))
            if sl > 0:
                self._add_rect(self.slot, sx - 2, sx + 3, cy - sl // 2, cy + sl // 2)
            self._add_line_source(src_x, cy - hw + 1, cy + hw - 1)
            self.probes = {
                "in": (src_x + 20, cy, []),
                "out": (nx - n - 18, cy, []),
                "slot": (sx, min(ny - n - 6, cy + sl // 2 - 4), []),
            }

        elif preset == "stub_notch":
            self._add_rect(self.copper, n, nx - n, cy - hw, cy + hw)
            sx = nx // 2
            st = max(4, int(stub_cells))
            self._add_rect(self.copper, sx - hw, sx + hw, cy + hw, min(ny - n - 4, cy + hw + st))
            self._add_line_source(src_x, cy - hw + 1, cy + hw - 1)
            self.probes = {"in": (src_x + 20, cy, []), "out": (nx - n - 18, cy, [])}

        elif preset == "crosstalk":
            gap = max(2, int(gap_cells))
            y_agg = cy - gap // 2 - hw
            y_vic = cy + gap // 2 + hw
            self._add_rect(self.copper, n, nx - n, y_agg - hw, y_agg + hw)
            self._add_rect(self.copper, n, nx - n, y_vic - hw, y_vic + hw)
            if add_guard and gap >= 6:
                gy = cy
                self._add_rect(self.copper, n + 14, nx - n - 14, gy - 2, gy + 2)
                if guard_stitched:
                    for vx in range(n + 20, nx - n - 14, 14):
                        self._add_via(vx, gy, r=2)
            self._add_line_source(src_x, y_agg - hw + 1, y_agg + hw - 1)
            self.probes = {
                "agg_out": (nx - n - 18, y_agg, []),
                "next": (src_x + 12, y_vic, []),
                "fext": (nx - n - 18, y_vic, []),
            }

        elif preset == "meander_tight":
            gap = max(2, int(gap_cells))
            leg_h = 34
            x0 = n + 26
            self._add_rect(self.copper, n, x0 + hw, cy - hw, cy + hw)
            # First trombone U-loop up
            x1 = x0 + w + gap
            self._add_rect(self.copper, x0 - hw, x0 + hw, cy - hw, cy + leg_h)
            self._add_rect(self.copper, x0 - hw, x1 + hw, cy + leg_h - w, cy + leg_h)
            self._add_rect(self.copper, x1 - hw, x1 + hw, cy - hw, cy + leg_h)
            # Second trombone U-loop down
            x2 = x1 + w + gap
            self._add_rect(self.copper, x1 - hw, x2 + hw, cy - leg_h, cy - leg_h + w)
            self._add_rect(self.copper, x1 - hw, x1 + hw, cy - leg_h, cy + hw)
            self._add_rect(self.copper, x2 - hw, x2 + hw, cy - leg_h, cy + hw)
            self._add_rect(self.copper, x2 - hw, nx - n, cy - hw, cy + hw)
            self._add_line_source(src_x, cy - hw + 1, cy + hw - 1)
            self.probes = {"in": (src_x + 12, cy, []), "out": (nx - n - 18, cy, [])}

        elif preset == "via_fence":
            self._add_rect(self.copper, n, nx - n, cy - hw, cy + hw)
            # Add side ground pours + stitching via fence
            gap = max(4, int(gap_cells))
            self._add_rect(self.copper, n + 10, nx - n - 10, n + 4, cy - hw - gap)
            self._add_rect(self.copper, n + 10, nx - n - 10, cy + hw + gap, ny - n - 4)
            for vx in range(n + 16, nx - n - 12, 12):
                self._add_via(vx, cy - hw - gap - 3, r=2)
                self._add_via(vx, cy + hw + gap + 3, r=2)
            self._add_line_source(src_x, cy - hw + 1, cy + hw - 1)
            self.probes = {"in": (src_x + 20, cy, []), "out": (nx - n - 18, cy, [])}

        elif preset == "width_step":
            mid = nx // 2
            self._add_rect(self.copper, n, mid, cy - hw, cy + hw)
            hw2 = max(2, int(hw * 2.4))
            self._add_rect(self.copper, mid, nx - n, cy - hw2, cy + hw2)
            self._add_line_source(src_x, cy - hw + 1, cy + hw - 1)
            self.probes = {"in": (src_x + 22, cy, []), "out": (nx - n - 18, cy, [])}

        self._update_material_coeffs()

    def paint_cell(self, ix, iy, tool="copper", radius=3):
        """Interactive sandbox painting: tool in {'copper', 'erase', 'slot', 'via'}."""
        ii, jj = np.ogrid[:self.nx, :self.ny]
        m = (ii - ix) ** 2 + (jj - iy) ** 2 <= radius * radius
        if tool == "copper":
            self.copper[m] = True
            self.pec[m] = False
        elif tool == "erase":
            self.copper[m] = False
            self.slot[m] = False
            self.pec[m] = False
        elif tool == "slot":
            self.slot[m] = True
        elif tool == "via":
            self.pec[m] = True
        self._update_material_coeffs()

    def step(self, n=1):
        """Advance Maxwell's curl equations by n time steps."""
        w = 2.0 * np.pi * self.S / self.ppw
        t0 = 1.6 * self.ppw / self.S
        tw = 0.42 * self.ppw / self.S
        pulse_rep = max(120, int(round(9.5 * self.ppw / self.S)))

        for _ in range(n):
            self.Hx = self.chx_a * self.Hx - self.chx_b * (self.Ez[:, 1:] - self.Ez[:, :-1])
            self.Hy = self.chy_a * self.Hy + self.chy_b * (self.Ez[1:, :] - self.Ez[:-1, :])

            # Unidirectional matched forward wave launcher (inject Hy before curl(H) -> clean +x launch!)
            # Pulse mode launches a continuous periodic pulse train so the sim runs forever without wiping fields!
            if self.mode == "pulse":
                dt_p = (self.t % pulse_rep) - t0
                src_val = np.exp(-0.5 * (dt_p / tw) ** 2) * np.sin(w * dt_p) * 0.58
            else:
                ramp = min(1.0, self.t / (2.5 * self.ppw / self.S))
                src_val = ramp * np.sin(w * self.t) * 0.34

            y_char = np.sqrt(self.er_eff)
            for (i, j, amp) in self.sources:
                if 0 <= i < self.nx - 1:
                    self.Hy[i, j] -= amp * src_val * y_char * 0.65

            curl = np.zeros_like(self.Ez)
            curl[1:-1, 1:-1] = (
                (self.Hy[1:, 1:-1] - self.Hy[:-1, 1:-1])
                - (self.Hx[1:-1, 1:] - self.Hx[1:-1, :-1])
            )
            self.Ez = self.ce_a * self.Ez + self.ce_b * curl

            for (i, j, amp) in self.sources:
                self.Ez[i, j] += amp * src_val

            if np.any(self.pec):
                self.Ez[self.pec] = 0.0

            self.avg = 0.975 * self.avg + 0.025 * (self.Ez * self.Ez)

            for k, (pi, pj, hist) in self.probes.items():
                hist.append(float(self.Ez[pi, pj]))
                if len(hist) > 2000:
                    del hist[:1000]

            self.t += 1
        return self.Ez

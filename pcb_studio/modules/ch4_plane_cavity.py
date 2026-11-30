"""
Ch. 4 — Power-Plane Cavity Resonance & Interactive Via Stitching Lab.

Solves the REAL 2D complex Helmholtz equation on a rectangular PCB parallel-plate
cavity (Neumann open-edge walls + Dirichlet V=0 at every stitching via!):
    (∇² + k²(1 − j tanδ_eff)) V(x, y) = −j ω μ₀ h I_src δ(x − x₁, y − y₁)

Students click anywhere on the 2D PCB plane to drop (or right-click to remove)
stitching vias and immediately watch TM_mn cavity standing-wave hot spots shatter
and cavity impedance peaks |Z₂₁(f)| drop and shift up in frequency!
"""

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button, Debounce
from ..core import theme, substrates as S
from ..core.i18n import tr


def solve_cavity_2d(a_mm, b_mm, h_mm, er, tand, f_ghz, vias_mm,
                    p1_mm=(25.0, 20.0), p2_mm=(75.0, 50.0), nx=64, ny=48):
    """Solve 2D complex Helmholtz PDE for a PCB plane pair with open edges & stitching vias.

    Returns (x_mm, y_mm, V_cplx_2d, Z21_ohm).
    """
    dx = (a_mm * 1e-3) / (nx - 1)
    dy = (b_mm * 1e-3) / (ny - 1)
    x_mm = np.linspace(0.0, a_mm, nx)
    y_mm = np.linspace(0.0, b_mm, ny)

    f = max(float(f_ghz), 0.05) * 1e9
    w = 2.0 * np.pi * f
    # Effective loss includes dielectric tanδ + conductor/edge radiation Q damping
    loss_eff = max(float(tand), 0.004) + 0.014
    k2 = ((w * np.sqrt(er) / S.C0) ** 2) * (1.0 - 1j * loss_eff)

    N = nx * ny
    idx = np.arange(N).reshape(ny, nx)

    # Mark stitching via grid nodes (Dirichlet V = 0)
    via_mask = np.zeros((ny, nx), dtype=bool)
    for vx, vy in vias_mm:
        ix = int(np.clip(round(vx / a_mm * (nx - 1)), 0, nx - 1))
        iy = int(np.clip(round(vy / b_mm * (ny - 1)), 0, ny - 1))
        via_mask[iy, ix] = True

    inv_dx2 = 1.0 / (dx * dx)
    inv_dy2 = 1.0 / (dy * dy)

    rows, cols, vals = [], [], []

    # Vectorized assembly for non-via nodes with exact Neumann reflection at all 4 board edges
    fi, fj = np.where(~via_mask)
    p = idx[fi, fj]
    # Neighbor indices mirrored at boundaries (exact ∂V/∂n = 0!)
    je = np.where(fj < nx - 1, fj + 1, fj - 1)
    jw = np.where(fj > 0, fj - 1, fj + 1)
    in_ = np.where(fi < ny - 1, fi + 1, fi - 1)
    is_ = np.where(fi > 0, fi - 1, fi + 1)

    diag = np.full(len(p), -2.0 * inv_dx2 - 2.0 * inv_dy2 + k2, dtype=complex)
    rows.extend([p, p, p, p, p])
    cols.extend([p, idx[fi, je], idx[fi, jw], idx[in_, fj], idx[is_, fj]])
    vals.extend([diag, np.full(len(p), inv_dx2), np.full(len(p), inv_dx2),
                 np.full(len(p), inv_dy2), np.full(len(p), inv_dy2)])

    # Via nodes: V = 0
    vi, vj = np.where(via_mask)
    if len(vi):
        pv = idx[vi, vj]
        rows.append(pv)
        cols.append(pv)
        vals.append(np.ones(len(pv), dtype=complex))

    A = sparse.coo_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
        shape=(N, N),
    ).tocsc()

    # Unit 1 A excitation at Port 1
    rhs = np.zeros(N, dtype=complex)
    i1 = int(np.clip(round(p1_mm[0] / a_mm * (nx - 1)), 1, nx - 2))
    j1 = int(np.clip(round(p1_mm[1] / b_mm * (ny - 1)), 1, ny - 2))
    if not via_mask[j1, i1]:
        rhs[idx[j1, i1]] = -1j * w * S.MU0 * (h_mm * 1e-3) / (dx * dy)

    V = spsolve(A, rhs).reshape(ny, nx)
    i2 = int(np.clip(round(p2_mm[0] / a_mm * (nx - 1)), 1, nx - 2))
    j2 = int(np.clip(round(p2_mm[1] / b_mm * (ny - 1)), 1, ny - 2))
    return x_mm, y_mm, V, complex(V[j2, i2])


class PlaneCavityPage(ModulePage):
    TITLE = ("Κεφ. 4 · Συντονισμός Επιπέδων Τροφοδοσίας (Cavity) & Stitching Vias",
             "Ch. 4 · Power-Plane Cavity Resonance & Interactive Via Stitching")
    SUBTITLE = ("Δύο παράλληλα επίπεδα χαλκού (VCC/GND) σχηματίζουν ηλεκτρομαγνητική κοιλότητα με στάσιμα κύματα TM_mn! "
                "Κάντε ΑΡΙΣΤΕΡΟ κλικ στην πλακέτα για να βάλετε stitching vias και δείτε τον συντονισμό να σπάει!",
                "Two parallel copper planes (VCC/GND) form a 2D EM resonant cavity with TM_mn standing waves! "
                "LEFT-CLICK anywhere on the board to drop stitching vias (RIGHT-CLICK to remove) and shatter cavity modes!")

    def build_controls(self, form):
        self.deb = Debounce(self.update_plot, 110)
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self.deb, index=0)
        self.a_mm = fslider(form, tr("Μήκος πλακέτας a:", "Board length a:"), 40.0, 160.0, 100.0, 0, " mm", self.deb, 120)
        self.b_mm = fslider(form, tr("Πλάτος πλακέτας b:", "Board width b:"), 30.0, 120.0, 70.0, 0, " mm", self.deb, 90)
        self.freq = fslider(form, tr("Συχνότητα f (βρες TM_mn!):", "Frequency f (sweep TM_mn!):"),
                            0.2, 4.5, 0.71, 2, " GHz", self.deb, 215)

        button(form, tr("🎯 Μετάβαση στο TM₁₀ (Θεμελιώδης)", "🎯 Snap to TM₁₀ Fundamental"), self._snap_tm10)
        button(form, tr("⬜ Περιμετρικός φράχτης (Via Fence)", "⬜ Add Perimeter Via Fence"), self._preset_fence, secondary=True)
        button(form, tr("▦ Πλέγμα Stitching Vias (3×2)", "▦ Add 3×2 Stitching Grid"), self._preset_grid, secondary=True)
        button(form, tr("🧹 Αφαίρεση όλων των Vias", "🧹 Clear All Stitching Vias"), self._clear_vias, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Συχνότητες συντονισμού κοιλότητας:</b><br>"
            "<b>f_mn = [c₀ / (2√εr)] · √[(m/a)² + (n/b)²]</b>.<br>"
            "• Χωρίς stitching vias, οι 4 ανοιχτές άκρες της πλακέτας εκπέμπουν ισχυρό EMI στα f₁₀, f₀₁, f₁₁!<br>"
            "• Κάθε stitching via «καρφώνει» την τάση V = 0 στο σημείο του, σπάζοντας το στάσιμο κύμα και "
            "σπρώχνοντας τη συχνότητα συντονισμού πολύ ψηλότερα!",
            "<b>Cavity Resonance Frequencies:</b><br>"
            "<b>f_mn = [c₀ / (2√εr)] · √[(m/a)² + (n/b)²]</b>.<br>"
            "• Without stitching vias, open board edges glow with high voltage at TM₁₀, TM₀₁, TM₁₁ and radiate EMI!<br>"
            "• Dropping stitching vias pins V = 0, shattering standing-wave hot spots and pushing cavity modes far higher!"
        ))

        self.vias = []  # list of (x_frac, y_frac) in [0, 1] so vias scale cleanly with board size

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=1, figsize=(9.8, 6.4))
        gs = self.canvas.fig.add_gridspec(2, 1, height_ratios=[1.55, 1.0], hspace=0.38)
        self.canvas.axes[0].set_subplotspec(gs[0, 0])
        self.canvas.axes[1].set_subplotspec(gs[1, 0])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)
        self.canvas.mpl_connect("button_press_event", self._on_click)

    def _on_click(self, ev):
        if ev.inaxes != self.canvas.axes[0] or ev.xdata is None or ev.ydata is None:
            return
        a, b = self.a_mm.value(), self.b_mm.value()
        xf, yf = ev.xdata / a, ev.ydata / b
        if not (0.0 <= xf <= 1.0 and 0.0 <= yf <= 1.0):
            return
        if ev.button == 3:  # Right-click removes nearest via
            if self.vias:
                dists = [(vx - xf) ** 2 + (vy - yf) ** 2 for vx, vy in self.vias]
                self.vias.pop(int(np.argmin(dists)))
        else:               # Left-click adds stitching via
            self.vias.append((xf, yf))
        self.update_plot()

    def _snap_tm10(self):
        sub = S.get_substrate(self.sub.currentIndex())
        f10 = S.C0 / (2.0 * self.a_mm.value() * 1e-3 * np.sqrt(sub.er)) * 1e-9
        self.freq.setValue(min(4.5, max(0.2, f10)))
        self.update_plot()

    def _preset_fence(self):
        pts = []
        for t in np.linspace(0.06, 0.94, 7):
            pts.extend([(t, 0.05), (t, 0.95)])
        for t in np.linspace(0.22, 0.78, 4):
            pts.extend([(0.05, t), (0.95, t)])
        self.vias = pts
        self.update_plot()

    def _preset_grid(self):
        self.vias = [(x, y) for x in (0.25, 0.50, 0.75) for y in (0.33, 0.67)]
        self.update_plot()

    def _clear_vias(self):
        self.vias = []
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        a, b = self.a_mm.value(), self.b_mm.value()
        f_cur = self.freq.value()
        vias_mm = [(vx * a, vy * b) for vx, vy in self.vias]
        p1 = (0.22 * a, 0.30 * b)
        p2 = (0.78 * a, 0.70 * b)

        # Solve 2D Helmholtz at current frequency
        x, y, V2d, z21_cur = solve_cavity_2d(a, b, sub.h_default_mm, sub.er, sub.tand, f_cur, vias_mm, p1, p2, nx=60, ny=44)

        # ---- Panel 0: 2D Cavity Standing-Wave |V(x,y)| Map ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        Vmag = np.abs(V2d)
        vmax = max(float(np.percentile(Vmag, 99.0)), 1e-3)
        ax0.imshow(Vmag, extent=[0, a, 0, b], origin="lower", cmap="inferno", vmin=0, vmax=vmax, aspect="auto")
        ax0.contour(x, y, Vmag / vmax, levels=[0.25, 0.5, 0.75], colors="#ffffff", linewidths=0.65, alpha=0.4)

        # Plot IC Port 1 (Noise Source) and Port 2 (Victim IC)
        ax0.scatter([p1[0]], [p1[1]], s=95, color=theme.ACCENT, edgecolors="#ffffff", lw=1.2, zorder=6)
        ax0.text(p1[0] + 2, p1[1] + 2, "IC 1 (Noise)", color=theme.ACCENT, fontsize=8.5, fontweight="bold")
        ax0.scatter([p2[0]], [p2[1]], s=95, color=theme.ACCENT4, edgecolors="#ffffff", lw=1.2, zorder=6)
        ax0.text(p2[0] - 2, p2[1] + 2, "IC 2 (Victim)", color=theme.ACCENT4, fontsize=8.5, ha="right", fontweight="bold")

        if vias_mm:
            vx_a, vy_a = zip(*vias_mm)
            ax0.scatter(vx_a, vy_a, s=55, color="#00f5d4", edgecolors="#0b1015", lw=1.0, zorder=7,
                        label=f"Stitching Vias ({len(vias_mm)})")
            theme.legend(ax0, loc="upper left")

        ax0.set_xlim(0, a)
        ax0.set_ylim(0, b)
        ax0.set_xlabel("x (mm)")
        ax0.set_ylabel("y (mm)")
        ax0.set_title(tr(f"2D Στάσιμο Κύμα Κοιλότητας |V(x,y)| στα {f_cur:.2f} GHz — Κλικ για Stitching Via!",
                         f"2D Plane Cavity Standing Wave |V(x,y)| at {f_cur:.2f} GHz — Click to Drop Vias!"), fontsize=9.5)

        # ---- Panel 1: Broadband Cavity Transfer Impedance |Z₂₁(f)| (Coarse fast sweep) ----
        f_sweep = np.linspace(0.25, 3.6, 52)
        z_cur = np.array([abs(solve_cavity_2d(a, b, sub.h_default_mm, sub.er, sub.tand, ff, vias_mm, p1, p2, nx=30, ny=22)[3])
                          for ff in f_sweep])
        z_bare = np.array([abs(solve_cavity_2d(a, b, sub.h_default_mm, sub.er, sub.tand, ff, [], p1, p2, nx=30, ny=22)[3])
                           for ff in f_sweep])

        ax1 = self.canvas.axes[1]
        ax1.clear()
        ax1.semilogy(f_sweep, np.maximum(z_bare, 1e-3), color=theme.DANGER, lw=1.5, ls="--", alpha=0.75,
                     label=tr("Χωρίς vias (ανοιχτή κοιλότητα)", "Bare planes (no vias)"))
        ax1.semilogy(f_sweep, np.maximum(z_cur, 1e-3), color=theme.ACCENT, lw=2.3,
                     label=tr(f"Με {len(vias_mm)} stitching vias", f"With {len(vias_mm)} stitching vias"))
        ax1.axvline(f_cur, color=theme.ACCENT2, ls=":", lw=1.3)
        ax1.set_xlim(0.25, 3.6)
        ax1.set_xlabel("f (GHz)")
        ax1.set_ylabel("|Z₂₁| (Ω)")
        ax1.set_title(tr("Εμπέδηση Σύζευξης |Z₂₁(f)|: Καταστολή Συντονισμών με Vias",
                         "Plane Transfer Impedance |Z₂₁(f)|: Cavity Mode Suppression"), fontsize=9.5)
        ax1.grid(True, which="both", color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right")

        f10 = S.C0 / (2.0 * a * 1e-3 * np.sqrt(sub.er)) * 1e-9
        f01 = S.C0 / (2.0 * b * 1e-3 * np.sqrt(sub.er)) * 1e-9
        f11 = np.hypot(f10, f01)
        self.readout.setText(
            f"<b>TM₁₀:</b> {f10:.2f} GHz · <b>TM₀₁:</b> {f01:.2f} GHz · <b>TM₁₁:</b> {f11:.2f} GHz<br>"
            f"<b>Stitching Vias:</b> <span style='color:{theme.ACCENT}'>{len(vias_mm)}</span><br>"
            f"<b>|Z₂₁({f_cur:.2f} GHz)|:</b> <b style='color:{theme.ACCENT2}'>{abs(z21_cur):.2f} Ω</b>"
        )
        self.canvas.refresh()

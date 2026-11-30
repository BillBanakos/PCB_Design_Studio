"""
Ch. 2 — Transmission Line Topologies: Microstrip vs. Stripline vs. CPWG vs. Differential (Even/Odd).

Runs the real 2D Laplace cross-section solver on all 4 major PCB transmission-line
structures so students directly SEE why:
  - Stripline is 100% shielded pure TEM (0% air fringing -> zero FEXT!)
  - CPWG pulls fields horizontally into the coplanar ground gaps (great RF isolation!)
  - Differential Odd Mode (+1V/-1V) couples trace-to-trace while Even Mode (+1V/+1V) goes to GND!
"""

import numpy as np
from matplotlib.patches import Rectangle

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, Debounce
from ..core import theme, substrates as S, transmission_lines as TL, field_2d as F2, guides
from ..core.i18n import tr

TOPOLOGIES = [
    ("microstrip", "Μικροταινία (Microstrip — Quasi-TEM)", "Microstrip (Quasi-TEM, open air top)"),
    ("stripline", "Γραμμή Ταινίας (Stripline — Καθαρό TEM)", "Stripline (Pure TEM, shielded 2 GNDs)"),
    ("cpwg", "Συνεπίπεδος Κυματοδηγός (CPWG — Πλευρικές γειώσεις)", "Grounded Coplanar Waveguide (CPWG)"),
    ("differential", "Διαφορικό Ζεύγος (Differential — Odd vs. Even Mode)", "Differential Pair (Odd vs. Even Mode)"),
]


class TopologiesPage(ModulePage):
    TITLE = ("Κεφ. 2 · Τοπολογίες PCB: Microstrip · Stripline · CPWG · Differential",
             "Ch. 2 · PCB Topologies: Microstrip · Stripline · CPWG · Differential")
    SUBTITLE = ("Συγκρίνετε ζωντανά πώς αλλάζουν οι γραμμές ηλεκτρικού πεδίου E, το ε_eff και η θωράκιση "
                "ανάμεσα στις 4 βασικές δομές RF PCB — με πραγματική 2D επίλυση πεδίου!",
                "Compare live how E-field lines, ε_eff, and shielding transform across all 4 core RF PCB "
                "structures using the real 2D Laplace field solver!")

    def build_controls(self, form):
        self.deb = Debounce(self.update_plot, 110)
        self.topo = combo(form, tr("Τοπολογία:", "Topology:"),
                          [tr(a, b) for _, a, b in TOPOLOGIES], self.deb, index=3,
                          tooltips=[tr(*guides.TOPOLOGY_GUIDES[k if k != "differential" else "diff_both"]) for k, _, _ in TOPOLOGIES])
        self.diff_mode = combo(form, tr("Τρόπος διαφορικού:", "Differential mode:"),
                               [tr("Δίπλα-Δίπλα: Odd vs. Even Mode!", "Side-by-Side: Odd vs. Even Mode!"),
                                tr("Odd Mode (+1V / −1V — Διαφορικό σήμα!)", "Odd Mode (+1V / −1V — Differential signal!)"),
                                tr("Even Mode (+1V / +1V — Common-mode EMI!)", "Even Mode (+1V / +1V — Common-mode EMI!)")],
                               self.deb, index=0,
                               tooltips=[tr(*guides.TOPOLOGY_GUIDES[k]) for k in ("diff_both", "diff_odd", "diff_even")])
        self.mesh_q = combo(form, tr("Πλέγμα 2D PDE:", "2D PDE Mesh:"),
                            [tr("Γρήγορο (135×77)", "Fast (135×77)"),
                             tr("Υψηλή ανάλυση (195×111)", "High-Res (195×111)")],
                            self.deb)
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self._sub_changed, index=3)
        self.er = fslider(form, "εr:", 1.5, 12.0, 3.66, 2, "", self.deb, 210)
        self.h = fslider(form, tr("Ύψος h (ή b/2 σε stripline):", "Height h (or b/2 in stripline):"),
                         0.15, 1.60, 0.508, 3, " mm", self.deb, 145)
        self.W = fslider(form, tr("Πλάτος γραμμής W:", "Trace width W:"), 0.10, 3.50, 0.65, 2, " mm", self.deb, 170)
        self.gap = fslider(form, tr("Διάκενο G (CPWG / Diff S):", "Gap G (CPWG / Diff spacing S):"),
                           0.10, 2.00, 0.25, 2, " mm", self.deb, 190)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Τι να παρατηρήσετε:</b><br>"
            "• <b>Stripline:</b> 0% πεδίο στον αέρα ⇒ ε_eff = εr ακριβώς, μηδενικό FEXT, πλήρης EMI θωράκιση.<br>"
            "• <b>CPWG:</b> Μικρύνετε το διάκενο G ⇒ οι γραμμές πεδίου τραβιούνται πλευρικά προς τις γειώσεις ⇒ χαμηλότερο Z₀ & εξαιρετική απομόνωση!<br>"
            "• <b>Differential:</b> Αλλάξτε Odd ↔ Even Mode! Στο Odd Mode το πεδίο γεφυρώνει τις 2 γραμμές (Z_diff = 2 Z_odd)· στο Even Mode οι γραμμές «απωθούν» το πεδίο προς τη γείωση (Z_comm = Z_even / 2).",
            "<b>What to observe:</b><br>"
            "• <b>Stripline:</b> 0% energy in air ⇒ ε_eff = εr exactly, zero FEXT, total EMI shielding.<br>"
            "• <b>CPWG:</b> Shrink gap G ⇒ E-field pulls horizontally into side grounds ⇒ lower Z₀ & great RF isolation!<br>"
            "• <b>Differential:</b> Flip Odd ↔ Even Mode! In Odd Mode fields bridge trace-to-trace (Z_diff = 2 Z_odd); in Even Mode fields repel into GND (Z_comm = Z_even / 2)."
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=1, ncols=1, figsize=(9.6, 5.8))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def _sub_changed(self):
        sub = S.get_substrate(self.sub.currentIndex())
        self.er.setValue(sub.er)
        self.h.setValue(min(1.6, sub.h_default_mm))
        self.deb()

    def _draw_field(self, ax, res, tkey, mode, W, h, G, ttl):
        x, y = res["x"], res["y"]
        Emag = res["Emag"]
        vmax = max(float(np.percentile(Emag, 98.5)), 1.0)
        ax.imshow(Emag, extent=[x[0], x[-1], y[0], y[-1]], origin="lower",
                  cmap="magma", vmin=0, vmax=vmax, aspect="auto", alpha=0.92)
        ax.streamplot(x, y, res["Ex"], res["Ey"], color="#7ef9ff", density=1.15, linewidth=0.85, arrowsize=0.85)
        ax.contour(res["X"], res["Y"], res["phi"], levels=np.linspace(-0.9, 0.9, 13),
                   colors="#ffffff", linewidths=0.55, alpha=0.40, linestyles="--")

        th_v = res["t_vis_mm"] * 1.4
        ax.add_patch(Rectangle((x[0], -0.12 * h), x[-1] - x[0], 0.12 * h,
                               facecolor=theme.GND_METAL, edgecolor=theme.TEXT_DIM, lw=0.8, zorder=6))
        if tkey == "stripline":
            ax.add_patch(Rectangle((x[0], 2 * h), x[-1] - x[0], 0.12 * h,
                                   facecolor=theme.GND_METAL, edgecolor=theme.TEXT_DIM, lw=0.8, zorder=6))
            ax.add_patch(Rectangle((-W / 2, h - th_v / 2), W, th_v,
                                   facecolor=theme.COPPER, edgecolor=theme.COPPER_LIGHT, lw=1.2, zorder=6))
            ax.set_ylim(-0.12 * h, 2.12 * h)
        else:
            ax.axhline(h, color="#cccccc", lw=1.0, ls=":", alpha=0.8)
            if tkey == "microstrip":
                ax.add_patch(Rectangle((-W / 2, h), W, th_v,
                                       facecolor=theme.COPPER, edgecolor=theme.COPPER_LIGHT, lw=1.2, zorder=6))
            elif tkey == "cpwg":
                ax.add_patch(Rectangle((-W / 2, h), W, th_v,
                                       facecolor=theme.COPPER, edgecolor=theme.COPPER_LIGHT, lw=1.2, zorder=6))
                ax.add_patch(Rectangle((x[0], h), (-W / 2 - G) - x[0], th_v,
                                       facecolor=theme.GND_METAL, edgecolor=theme.TEXT_DIM, lw=1.0, zorder=6))
                ax.add_patch(Rectangle((W / 2 + G, h), x[-1] - (W / 2 + G), th_v,
                                       facecolor=theme.GND_METAL, edgecolor=theme.TEXT_DIM, lw=1.0, zorder=6))
            elif tkey == "differential":
                xc = 0.5 * (W + G)
                ax.add_patch(Rectangle((-xc - W / 2, h), W, th_v,
                                       facecolor=theme.COPPER, edgecolor="#00f5d4", lw=1.4, zorder=6))
                ax.add_patch(Rectangle((xc - W / 2, h), W, th_v,
                                       facecolor=theme.COPPER, edgecolor=theme.ACCENT3 if mode == "odd" else "#00f5d4",
                                       lw=1.4, zorder=6))
                ax.text(-xc, h + th_v * 1.8, "+1 V", color="#00f5d4", fontsize=9, ha="center", fontweight="bold")
                ax.text(xc, h + th_v * 1.8, "−1 V" if mode == "odd" else "+1 V",
                        color=theme.ACCENT3 if mode == "odd" else "#00f5d4", fontsize=9, ha="center", fontweight="bold")
                if mode == "odd":
                    ax.axvline(0, color=theme.ACCENT, ls="-.", lw=1.1, alpha=0.7)
            ax.set_ylim(-0.12 * h, y[-1])
        ax.set_xlim(x[0], x[-1])
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("y (mm)")
        ax.set_title(ttl, fontsize=9.8)

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        tkey = TOPOLOGIES[self.topo.currentIndex()][0]
        d_idx = self.diff_mode.currentIndex()
        self.diff_mode.setEnabled(tkey == "differential")
        self.gap.setEnabled(tkey in ("cpwg", "differential"))
        gkey = ("diff_both", "diff_odd", "diff_even")[d_idx] if tkey == "differential" else tkey
        self.set_visual_guide(tr(*guides.TOPOLOGY_GUIDES[gkey]))

        er = self.er.value()
        h = self.h.value()
        W = self.W.value()
        G = self.gap.value()
        nx_g, ny_g = (195, 111) if self.mesh_q.currentIndex() == 1 else (135, 77)

        self.canvas.fig.clf()
        if tkey == "differential" and d_idx == 0:
            # Side-by-Side Odd Mode vs Even Mode!
            res_o = F2.solve_cross_section("differential", W_mm=W, h_mm=h, er=er, t_mm=0.035, gap_mm=G, mode="odd", nx=nx_g, ny=ny_g)
            res_e = F2.solve_cross_section("differential", W_mm=W, h_mm=h, er=er, t_mm=0.035, gap_mm=G, mode="even", nx=nx_g, ny=ny_g)
            ax0 = self.canvas.fig.add_subplot(121)
            ax1 = self.canvas.fig.add_subplot(122)
            self.canvas.axes = [ax0, ax1]
            self._draw_field(ax0, res_o, "differential", "odd", W, h, G,
                             tr(f"Odd Mode (+1V/−1V) · Z_diff={res_o['Z0']:.1f} Ω", f"Odd Mode (+1V/−1V) · Z_diff={res_o['Z0']:.1f} Ω"))
            self._draw_field(ax1, res_e, "differential", "even", W, h, G,
                             tr(f"Even Mode (+1V/+1V) · Z_comm={res_e['Z0']:.1f} Ω", f"Even Mode (+1V/+1V) · Z_comm={res_e['Z0']:.1f} Ω"))
            cm = TL.coupled_microstrip(W, G, h, er)
            self.set_kpis([
                ("Z_diff (2D PDE)", f"{res_o['Z0']:.1f} Ω", "good" if abs(res_o['Z0'] - 100) < 8 else "accent"),
                ("Z_comm (2D PDE)", f"{res_e['Z0']:.1f} Ω", "blue"),
                ("ε_odd / ε_even", f"{res_o['er_eff']:.2f} / {res_e['er_eff']:.2f}", "warn"),
                ("Coupling k", f"{cm['coupling']*100:.1f}%", "accent"),
            ])
            self.readout.setText(
                f"<b>2D PDE Odd:</b> Z_diff = <b style='color:{theme.ACCENT}'>{res_o['Z0']:.1f} Ω</b> (ε_odd={res_o['er_eff']:.2f})<br>"
                f"<b>2D PDE Even:</b> Z_comm = <b style='color:{theme.ACCENT4}'>{res_e['Z0']:.1f} Ω</b> (ε_even={res_e['er_eff']:.2f})<br>"
                f"<b>KJ Analytical:</b> Z_diff={cm['Zdiff']:.1f} Ω, Z_comm={cm['Zcomm']:.1f} Ω<br>"
                f"<b>W / S:</b> {S.fmt_len(W)} / {S.fmt_len(G)}"
            )
            self.canvas.refresh()
            return

        mode = "even" if (tkey == "differential" and d_idx == 2) else "odd"
        res = F2.solve_cross_section(tkey, W_mm=W, h_mm=h, er=er, t_mm=0.035, gap_mm=G, mode=mode, nx=nx_g, ny=ny_g)
        ax = self.canvas.fig.add_subplot(111)
        self.canvas.axes = [ax]
        self._draw_field(ax, res, tkey, mode, W, h, G,
                         tr(TOPOLOGIES[self.topo.currentIndex()][1], TOPOLOGIES[self.topo.currentIndex()][2]))

        if tkey == "microstrip":
            an = TL.microstrip_static(W, h, er)
            an_str = f"HJ Z₀ = {an['Z0']:.1f} Ω, ε_eff = {an['er_eff']:.2f}"
            z_lbl = f"Z₀ = {res['Z0']:.1f} Ω"
        elif tkey == "stripline":
            an = TL.stripline_static(W, 2 * h, er)
            an_str = f"Wadell Z₀ = {an['Z0']:.1f} Ω, ε_eff = {an['er_eff']:.2f}"
            z_lbl = f"Z₀ = {res['Z0']:.1f} Ω"
        elif tkey == "cpwg":
            an = TL.cpwg_static(W, G, h, er)
            an_str = f"Conformal Z₀ = {an['Z0']:.1f} Ω, ε_eff = {an['er_eff']:.2f}"
            z_lbl = f"Z₀ = {res['Z0']:.1f} Ω"
        else:
            cm = TL.coupled_microstrip(W, G, h, er)
            an_str = f"Z_diff = {cm['Zdiff']:.1f} Ω, Z_comm = {cm['Zcomm']:.1f} Ω (k={cm['coupling']:.2f})"
            z_lbl = (f"Z_diff = {res['Z0']:.1f} Ω" if mode == "odd" else f"Z_comm = {res['Z0']:.1f} Ω")

        self.set_kpis([
            ("2D PDE", z_lbl, "accent"),
            ("ε_eff", f"{res['er_eff']:.3f}", "warn"),
            (tr("Αέρας", "Air Energy"), f"{res['pct_air']:.1f}%", "blue"),
            ("v_p", f"{res['vp']/1e8:.2f}×10⁸ m/s", "good"),
        ])
        self.readout.setText(
            f"<b>2D PDE:</b> <span style='color:{theme.ACCENT}'>{z_lbl}</span><br>"
            f"<b>2D ε_eff:</b> <span style='color:{theme.ACCENT2}'>{res['er_eff']:.3f}</span>  ·  "
            f"<b>v_p:</b> {res['vp']/1e8:.3f}×10⁸ m/s<br>"
            f"<b>{tr('Αναλυτικό', 'Analytical')}:</b> {an_str}<br>"
            f"<b>{tr('Ενέργεια σε αέρα', 'Air energy')}:</b> {res['pct_air']:.1f}%  ·  "
            f"<b>{tr('Υπόστρωμα', 'Substrate')}:</b> {res['pct_sub']:.1f}%"
        )
        self.canvas.refresh()

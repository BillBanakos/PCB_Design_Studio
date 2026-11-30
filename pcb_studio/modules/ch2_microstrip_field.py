"""
Ch. 2 — Microstrip Fringing Field Lab (Real 2D Laplace EM Solver).

Solves ∇·(ε(x,y) ∇Φ) = 0 live on the PCB cross-section to show:
  - Electric field lines bulging into air (fringing fields!)
  - Why ε_eff < ε_r (air vs. dielectric energy fraction)
  - Solder mask overlay effect (pulls Z0 down by 2–4 Ω)
  - Edge charge crowding ρ_s(x) on the trace & mirror return current J_ret(x) in GND
"""

import numpy as np
from matplotlib.patches import Rectangle

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, check, button, Debounce
from ..core import theme, substrates as S, transmission_lines as TL, field_2d as F2
from ..core.i18n import tr


class MicrostripFieldPage(ModulePage):
    TITLE = ("Κεφ. 2 · Πεδία Κροσσών Μικροταινίας (2D Επίλυση Laplace)",
             "Ch. 2 · Microstrip Fringing Field Lab (Real 2D Laplace Solver)")
    SUBTITLE = ("Πραγματική επίλυση ∇·(ε∇Φ) = 0 στη διατομή PCB. Δείτε τις γραμμές πεδίου E να «ξεχειλίζουν» στον αέρα, "
                "τη συσσώρευση φορτίου στις ακμές του χαλκού και την επίδραση της μάσκας συγκόλλησης.",
                "Real numerical solution of ∇·(ε∇Φ) = 0 on the PCB cross-section. Watch E-field lines fringe into air, "
                "charge crowd on the copper corners, and solder mask shift Z₀ and ε_eff.")

    def build_controls(self, form):
        self.deb = Debounce(self.update_plot, 110)
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self._sub_changed, index=3)
        self.er = fslider(form, "εr:", 1.0, 12.0, 3.66, 2, "", self.deb, 220)
        self.h = fslider(form, tr("Ύψος διηλεκτρικού h:", "Substrate height h:"), 0.10, 2.00, 0.508, 3, " mm", self.deb, 190)
        self.W = fslider(form, tr("Πλάτος γραμμής W:", "Trace width W:"), 0.10, 5.00, 1.10, 2, " mm", self.deb, 245)
        self.sm = check(form, tr("Μάσκα συγκόλλησης (Solder mask, εr≈3.3)", "Solder mask overlay (εr≈3.3)"), False, self.deb)
        self.view_mode = combo(form, tr("Χάρτης θερμότητας:", "Heatmap quantity:"),
                               [tr("Ένταση |E(x,y)| (V/mm)", "|E(x,y)| Electric Field (V/mm)"),
                                tr("Ροή Ενέργειας Poynting S_z ∝ ε|E|²", "Poynting Energy Flow S_z ∝ ε|E|²")],
                               self.deb,
                               tooltips=[
                                   tr("Δείχνει πού είναι ισχυρότερο το ηλεκτρικό πεδίο — κορυφώνεται στις γωνίες του χαλκού!",
                                      "Shows where electric field intensity |E| peaks — strongest at the copper corners!"),
                                   tr("Δείχνει πού ταξιδεύει η ισχύς του σήματος (σχεδόν όλη μέσα στο διηλεκτρικό κάτω από τον χαλκό!)",
                                      "Shows where signal power actually flows (mostly inside the dielectric beneath the copper!)"),
                               ])
        self.mesh_q = combo(form, tr("Πυκνότητα πλέγματος 2D:", "2D PDE Mesh Quality:"),
                            [tr("Γρήγορο (135×77)", "Fast (135×77)"),
                             tr("Υψηλή ανάλυση (205×115)", "High-Res (205×115)")],
                            self.deb)
        self.show_pot = check(form, tr("Βρόχοι μαγνητικού πεδίου H (ισοδυναμικές Φ)",
                                       "H-field magnetic loops (Φ contours)"), True, self.deb)
        button(form, tr("🎯 Αυτόματο W για 50 Ω", "🎯 Auto-size W for 50 Ω"), self._auto50)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.probe_lbl = theme.readout_label()
        self.probe_lbl.setText(tr("🔍 Περάστε το ποντίκι στο 2D πεδίο για ζωντανή μέτρηση |E|, Φ, εr!",
                                  "🔍 Hover mouse over the 2D field to inspect local |E|, Φ, and εr!"))
        form.addRow(self.probe_lbl)
        self._last_res = None
        self.add_theory(tr(
            "<b>Γιατί ε_eff &lt; εr;</b> Μέρος των γραμμών E-field φεύγει από το πάνω μέρος και τις πλευρές του χαλκού "
            "μέσα στον αέρα (εr = 1). Στενή γραμμή (W/h μικρό) ⇒ περισσότερο πεδίο στον αέρα ⇒ μικρότερο ε_eff, "
            "υψηλότερο Z₀. Προσθέτοντας <b>solder mask</b> πάνω από τον χαλκό, μέρος του αέρα αντικαθίσταται από εr≈3.3 "
            "⇒ το Z₀ πέφτει κατά 2–4 Ω!",
            "<b>Why is ε_eff &lt; εr?</b> Fringing E-field lines bulge above and beside the copper trace into air (εr = 1). "
            "Narrower W/h puts a larger share of energy in air ⇒ lower ε_eff, higher Z₀. Adding <b>solder mask</b> "
            "(εr≈3.3) over the trace pulls fringing fields into dielectric ⇒ Z₀ drops by 2–4 Ω!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=1, figsize=(9.5, 6.4))
        gs = self.canvas.fig.add_gridspec(2, 1, height_ratios=[2.3, 1.0], hspace=0.35)
        self.canvas.axes[0].set_subplotspec(gs[0, 0])
        self.canvas.axes[1].set_subplotspec(gs[1, 0])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)
        self.canvas.mpl_connect("motion_notify_event", self._on_hover)

    def _on_hover(self, ev):
        res = self._last_res
        if res is None or ev.inaxes != self.canvas.axes[0] or ev.xdata is None or ev.ydata is None:
            return
        x, y = res["x"], res["y"]
        ix = int(np.argmin(np.abs(x - ev.xdata)))
        iy = int(np.argmin(np.abs(y - ev.ydata)))
        phi_v = res["phi"][iy, ix]
        e_v_mm = res["Emag"][iy, ix] * 1e-3  # V/m -> V/mm (for 1 V trace excitation)
        er_loc = res["eps_r"][iy, ix]
        mat = (tr("Χαλκός", "Copper") if (res["copper_sig"][iy, ix] or res["copper_gnd"][iy, ix])
               else tr("Μάσκα", "Solder Mask") if res["sm_mask"][iy, ix]
               else tr("Υπόστρωμα", "Substrate") if res["sub_mask"][iy, ix]
               else tr("Αέρας (κροσσοί!)", "Air (fringing!)"))
        self.probe_lbl.setText(
            f"<b>🔍 Probe ({x[ix]:+.2f}, {y[iy]:.2f} mm):</b> {mat} (εr={er_loc:.2f})<br>"
            f"<b>Φ:</b> {phi_v:.3f} V  ·  <b>|E|:</b> <span style='color:{theme.ACCENT}'>{e_v_mm:.2f} V/mm</span>"
        )

    def _sub_changed(self):
        sub = S.get_substrate(self.sub.currentIndex())
        self.er.setValue(sub.er)
        self.h.setValue(sub.h_default_mm)
        W50 = TL.synthesize_microstrip_width(50.0, sub.h_default_mm, sub.er, soldermask=self.sm.isChecked())
        self.W.setValue(min(5.0, max(0.1, W50)))
        self.deb()

    def _auto50(self):
        W50 = TL.synthesize_microstrip_width(50.0, self.h.value(), self.er.value(), soldermask=self.sm.isChecked())
        self.W.setValue(min(5.0, max(0.1, W50)))
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        er = self.er.value()
        h = self.h.value()
        W = self.W.value()
        sm = self.sm.isChecked()

        nx_g, ny_g = (205, 115) if self.mesh_q.currentIndex() == 1 else (135, 77)
        res = F2.solve_cross_section("microstrip", W_mm=W, h_mm=h, er=er, t_mm=0.035, soldermask=sm, nx=nx_g, ny=ny_g)
        self._last_res = res
        hj = TL.microstrip_static(W, h, er, t_mm=0.035, soldermask=sm)

        x, y = res["x"], res["y"]
        is_poynting = self.view_mode.currentIndex() == 1
        sm_note = (
            tr(" <b>Μάσκα ενεργή:</b> η πράσινη στρώση (εr≈3.3) τραβάει κροσσούς από τον αέρα ⇒ πέφτει το Z₀!",
               " <b>Solder mask ON:</b> green overlay (εr≈3.3) pulls fringing fields out of air ⇒ Z₀ drops 2–4 Ω!")
            if sm else ""
        )
        if is_poynting:
            self.set_visual_guide(tr(
                "<b>Ροή Ενέργειας Poynting (S_z = |E×H|):</b> Τα φωτεινά κίτρινα σημεία δείχνουν <b>πού ταξιδεύει πραγματικά η ενέργεια</b> — "
                "όχι μέσα στον χαλκό, αλλά στον χώρο ανάμεσα στη γραμμή και το GND! Πέρασε το ποντίκι για ζωντανή μέτρηση.",
                "<b>Poynting Power Flow (S_z = |E×H|):</b> Bright yellow glow shows <b>where your RF signal energy actually travels</b> — "
                "inside the dielectric gap between trace and GND, NOT inside the metal! Hover mouse to probe."
            ) + sm_note)
        else:
            self.set_visual_guide(tr(
                "<b>Ένταση Πεδίου |E(x,y)|:</b> Κυανές γραμμές = E-field που ξεχειλίζει στον αέρα (κροσσοί), λευκές διακεκομμένες = βρόχοι H, "
                "φωτεινές γωνίες = συσσώρευση φορτίου στις άκρες του χαλκού. Πέρασε το ποντίκι για μέτρηση!",
                "<b>Electric Field |E(x,y)|:</b> Cyan arrows = E-field fringing into air, dashed rings = H-field loops, "
                "bright hot corners = charge crowding on copper edges. Hover mouse anywhere to probe |E|!"
            ) + sm_note)
        if is_poynting:
            # Quasi-TEM Poynting flux S_z ∝ sqrt(eps_r) * |E|^2 (energy density carried along trace!)
            field_map = np.sqrt(res["eps_r"]) * (res["Emag"] ** 2)
            vmax = max(float(np.percentile(field_map, 98.5)), 1.0)
            cmap_use = "plasma"
            ttl_map = tr("Ροή Ενέργειας Poynting S_z = |E × H| (Πού ταξιδεύει το σήμα!)",
                         "Poynting Power Flow S_z = |E × H| (Where Signal Energy Flows!)")
        else:
            field_map = res["Emag"]
            vmax = max(float(np.percentile(field_map, 98.5)), 1.0)
            cmap_use = "inferno"
            ttl_map = tr("2D Πεδίο |E(x,y)|, Γραμμές E & Βρόχοι H (Επίλυση Laplace)",
                         "2D Electric Field |E(x,y)|, E-Lines & H-Field Loops (Laplace PDE)")

        # ---- Panel 1: 2D E-field / Poynting Heatmap + Streamlines + Stackup ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        ax0.imshow(field_map, extent=[x[0], x[-1], y[0], y[-1]], origin="lower",
                   cmap=cmap_use, vmin=0, vmax=vmax, aspect="auto", alpha=0.92)

        # E-field streamlines
        ax0.streamplot(x, y, res["Ex"], res["Ey"], color="#7ef9ff", density=1.15,
                       linewidth=0.85, arrowsize=0.9)

        if self.show_pot.isChecked():
            ax0.contour(res["X"], res["Y"], res["phi"], levels=np.linspace(0.1, 0.9, 9),
                        colors="#ffffff", linewidths=0.6, alpha=0.45, linestyles="--")

        # Dielectric interface line, copper trace, solder mask, and bottom GND
        ax0.axhline(h, color="#7dffb3" if sm else "#cccccc", lw=1.2, ls=":", alpha=0.85)
        if sm:
            ax0.add_patch(Rectangle((x[0], h), x[-1] - x[0], 0.04 * h + 0.02,
                                    facecolor=theme.SOLDERMASK, alpha=0.35, edgecolor="none"))
        ax0.add_patch(Rectangle((-W / 2.0, h), W, res["t_vis_mm"] * 1.4,
                                facecolor=theme.COPPER, edgecolor=theme.COPPER_LIGHT, lw=1.2, zorder=6))
        ax0.add_patch(Rectangle((x[0], -0.14 * h), x[-1] - x[0], 0.14 * h,
                                facecolor=theme.GND_METAL, edgecolor=theme.TEXT_DIM, lw=0.8, zorder=6))

        ax0.text(x[0] + 0.03 * (x[-1] - x[0]), 0.5 * h, f"Substrate (εr = {er:.2f})",
                 color="#ffffff", fontsize=8.5, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.2", fc="#101216", ec="none", alpha=0.55))
        ax0.text(x[0] + 0.03 * (x[-1] - x[0]), 2.8 * h,
                 tr("Αέρας (εr = 1.0) — Πεδία κροσσών!", "Air (εr = 1.0) — Fringing Fields!"),
                 color="#9beeff", fontsize=8.5, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.2", fc="#101216", ec="none", alpha=0.55))

        ax0.set_xlim(x[0], x[-1])
        ax0.set_ylim(-0.14 * h, y[-1])
        ax0.set_ylabel("y (mm)")
        ax0.set_title(ttl_map, fontsize=10)

        # ---- Panel 2: Trace Surface Charge (Edge Crowding) & Ground Return Current ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        ax1.fill_between(x, 0, res["J_ret"], color=theme.ACCENT2, alpha=0.25)
        ax1.plot(x, res["J_ret"], color=theme.ACCENT2, lw=2.0,
                 label=tr("Ρεύμα επιστροφής GND  J_ret(x)", "GND Return Current  J_ret(x)"))
        ax1.plot(x, res["rho_s"], color=theme.ACCENT3, lw=1.6, ls="--",
                 label=tr("Φορτίο επιφάνειας χαλκού ρ_s(x) (αιχμές στις ακμές!)",
                          "Copper Edge Charge ρ_s(x) (peaks at corners!)"))
        ax1.axvspan(-W / 2.0, W / 2.0, color=theme.COPPER, alpha=0.14)
        ax1.set_xlim(x[0], x[-1])
        ax1.set_ylim(0, 1.15)
        ax1.set_xlabel("x (mm)")
        ax1.set_ylabel(tr("Κανονικ.", "Normalized"))
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right")

        z_tone = "good" if abs(res["Z0"] - 50.0) <= 3.0 else "warn"
        self.set_kpis([
            ("2D PDE Z₀", f"{res['Z0']:.2f} Ω", z_tone),
            ("ε_eff", f"{res['er_eff']:.3f}", "accent"),
            (tr("Αέρας (Κροσσοί)", "Air Fringing"), f"{res['pct_air']:.1f}%", "blue"),
            (tr("Πλάτος W", "Trace W"), S.fmt_len(W), "accent"),
        ])
        self.readout.setText(
            f"<b>2D PDE Z₀:</b> <span style='color:{theme.ACCENT}'>{res['Z0']:.2f} Ω</span>  "
            f"(HJ: {hj['Z0']:.2f} Ω)<br>"
            f"<b>2D PDE ε_eff:</b> <span style='color:{theme.ACCENT2}'>{res['er_eff']:.3f}</span>  "
            f"(HJ: {hj['er_eff']:.3f})<br>"
            f"<b>W / h:</b> {S.fmt_len(W)} / {S.fmt_len(h, 3)}<br>"
            f"<b>v_p:</b> {res['vp']/1e8:.3f}×10⁸ m/s  ·  <b>C':</b> {res['C_pF_m']:.1f} pF/m  ·  <b>L':</b> {res['L_nH_m']:.0f} nH/m<br>"
            f"<b>{tr('Ενέργεια E-field', 'E-Field Energy')}:</b> "
            f"{tr('Υπόστρωμα', 'Substrate')} <b>{res['pct_sub']:.1f}%</b> · "
            f"{tr('Αέρας', 'Air')} <b style='color:{theme.ACCENT4}'>{res['pct_air']:.1f}%</b>"
            + (f" · SM <b style='color:{theme.GOOD}'>{res['pct_sm']:.1f}%</b>" if sm else "")
        )
        self.canvas.refresh()

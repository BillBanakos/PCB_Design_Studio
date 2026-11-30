"""
Ch. 3 — IPC-2152 Trace Current Heating & Thermal Relief Spokes vs. Solid Copper Pour.

Visualizes:
  - Top-left: 2D Thermal Cross-Section Heatmap showing heat spreading from a hot copper
    trace into the FR-4/Rogers substrate and sinking into an adjacent ground plane!
  - Top-right: IPC-2152 ΔT(°C) vs Current curves (External vs Internal, With vs Without GND plane!)
  - Bottom: Thermal Relief Spokes vs Solid Copper Pour — showing the real engineering trade-off
    between soldering heat escape (cold solder joints!) and high-current spoke bottleneck!
"""

import numpy as np
from matplotlib.patches import Rectangle, Circle, Wedge

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, ispin, check
from ..core import theme, substrates as S, discontinuities as D
from ..core.i18n import tr


class ThermalIPCPage(ModulePage):
    TITLE = ("Κεφ. 3 · Θέρμανση Γραμμών (IPC-2152) & Thermal Reliefs",
             "Ch. 3 · Trace Current Heating (IPC-2152) & Thermal Relief Spokes")
    SUBTITLE = ("Πόσο ζεσταίνεται μια γραμμή χαλκού από το ρεύμα I; Πώς ψύχει την πλακέτα το επίπεδο γείωσης "
                "και γιατί τα thermal relief spokes σώζουν τη συγκόλληση αλλά περιορίζουν μεγάλα ρεύματα!",
                "How hot does a copper trace get at current I? See how ground planes act as heat sinks (IPC-2152) "
                "and why thermal relief spokes prevent cold solder joints while trading off high-current capacity!")

    def build_controls(self, form):
        self.current = fslider(form, tr("Ρεύμα DC / RMS I:", "Trace current I:"), 0.2, 15.0, 3.5, 1, " A", self.update_plot, 148)
        self.width = fslider(form, tr("Πλάτος γραμμής W:", "Trace width W:"), 0.15, 5.0, 1.0, 2, " mm", self.update_plot, 194)
        self.oz = combo(form, tr("Πάχος χαλκού:", "Copper weight:"),
                        ["0.5 oz (17.5 μm)", "1.0 oz (35 μm)", "2.0 oz (70 μm)"], self.update_plot, index=1)
        self.internal = check(form, tr("Εσωτερική στρώση (Internal layer — πιο ζεστή!)",
                                       "Internal layer (runs hotter!)"), False, self.update_plot)
        self.gnd_plane = check(form, tr("Παρουσία επιπέδου GND (ψύκτρα IPC-2152)",
                                        "Adjacent copper GND plane (IPC-2152 heat sink)"), True, self.update_plot)
        self.n_spokes = ispin(form, tr("Ακτίνες Thermal Relief (spokes):", "Thermal relief spokes:"), 2, 4, 4, self.update_plot)
        self.spoke_w = fslider(form, tr("Πλάτος κάθε spoke:", "Spoke width:"), 0.12, 0.80, 0.25, 2, " mm", self.update_plot, 68)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>IPC-2152 vs. παλιό IPC-2221:</b> Το IPC-2152 απέδειξε ότι τα κοντινά επίπεδα χαλκού (GND/VCC planes) "
            "λειτουργούν σαν τεράστιες ψύκτρες και μειώνουν τη θέρμανση ΔT έως <b>40–50%</b>!<br>"
            "<b>Thermal Reliefs:</b> Συνδέουν ένα pad με copper pour μέσω 4 λεπτών ακτίνων ώστε το κολλητήρι να λιώνει "
            "την κόλληση σε ~2 s αντί για ψυχρή κόλληση — αλλά για >5 A χρειάζονται φαρδιά spokes ή solid connection!",
            "<b>IPC-2152 vs. legacy IPC-2221:</b> IPC-2152 proved nearby copper planes act as massive lateral heat sinks, "
            "cutting trace ΔT by <b>40–50%</b>!<br>"
            "<b>Thermal Reliefs:</b> Connect pads to copper pours with 4 spokes so a soldering iron heats the pad in ~2 s "
            "instead of creating a cold joint — but for >5 A power pads, widen the spokes or use solid connection!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=2, figsize=(10.4, 6.4))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        I = self.current.value()
        W = self.width.value()
        oz = (0.5, 1.0, 2.0)[self.oz.currentIndex()]
        internal = self.internal.isChecked()
        has_gnd = self.gnd_plane.isChecked()

        th = D.ipc2152_temp_rise(I, W, oz=oz, internal=internal, has_gnd_plane=has_gnd)
        tr_cmp = D.thermal_relief_comparison(self.n_spokes.value(), self.spoke_w.value(), oz=oz, I_amps=I)

        ax0, ax1, ax2, ax3 = self.canvas.axes
        for a in self.canvas.axes:
            a.clear()

        # ---- Panel 0: 2D Thermal Cross-Section Heatmap ----
        xx = np.linspace(-4.0, 4.0, 140)
        yy = np.linspace(0.0, 2.2, 80)
        X, Y = np.meshgrid(xx, yy)
        y_src = 0.9 if internal else 1.55
        # Gaussian thermal plume from trace; GND plane at y=0.25 pulls heat laterally and lowers peak
        r2 = ((X / max(W * 0.9, 0.5)) ** 2 + ((Y - y_src) / 0.55) ** 2)
        T_map = 25.0 + th["dT_C"] * np.exp(-0.75 * r2)
        if has_gnd:
            # Ground plane spreads heat laterally and cools below y=0.3
            T_map = np.where(Y < 0.35, 25.0 + 0.32 * th["dT_C"] * np.exp(-(X / 3.2) ** 2), T_map)
        vmax = max(85.0, th["T_final_C"] * 1.05)
        ax0.imshow(T_map, extent=[-4, 4, 0, 2.2], origin="lower", cmap="inferno", vmin=25, vmax=vmax, aspect="auto")
        ax0.add_patch(Rectangle((-W / 2, y_src - 0.06), W, 0.12, fc=theme.COPPER_LIGHT, ec="#ffffff", lw=1.0, zorder=5))
        if has_gnd:
            ax0.add_patch(Rectangle((-4.0, 0.20), 8.0, 0.12, fc=theme.GND_METAL, ec=theme.ACCENT4, lw=0.8, zorder=5))
            ax0.text(0, 0.08, tr("Επίπεδο GND (Ψύκτρα)", "GND Plane (Heat Sink)"),
                     color=theme.ACCENT4, fontsize=8, ha="center", fontweight="bold")
        ax0.text(0, y_src + 0.22, f"T = {th['T_final_C']:.1f} °C  (ΔT = +{th['dT_C']:.1f} °C)",
                 color="#ffffff", fontsize=9, ha="center", fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.2", fc="#101216", ec="none", alpha=0.6))
        ax0.set_xlabel("x (mm)")
        ax0.set_ylabel("y (mm)")
        ax0.set_title(tr("2D Θερμική Διατομή PCB", "2D PCB Thermal Cross-Section"), fontsize=9.5)

        # ---- Panel 1: ΔT vs Current Curves (IPC-2152) ----
        I_arr = np.linspace(0.1, 15.0, 120)
        dT_ext_g = [D.ipc2152_temp_rise(ii, W, oz=oz, internal=False, has_gnd_plane=True)["dT_C"] for ii in I_arr]
        dT_ext_n = [D.ipc2152_temp_rise(ii, W, oz=oz, internal=False, has_gnd_plane=False)["dT_C"] for ii in I_arr]
        dT_int_n = [D.ipc2152_temp_rise(ii, W, oz=oz, internal=True, has_gnd_plane=False)["dT_C"] for ii in I_arr]
        ax1.plot(I_arr, dT_ext_g, color=theme.GOOD, lw=2.1, label=tr("Εξωτ. + GND plane", "External + GND plane"))
        ax1.plot(I_arr, dT_ext_n, color=theme.ACCENT2, lw=1.8, ls="--", label=tr("Εξωτ. χωρίς GND", "External, no GND"))
        ax1.plot(I_arr, dT_int_n, color=theme.DANGER, lw=1.8, ls=":", label=tr("Εσωτερική στρώση", "Internal layer"))
        ax1.scatter([I], [th["dT_C"]], color="#ffffff", s=65, zorder=6)
        ax1.axhline(20.0, color=theme.ACCENT, ls="-.", lw=0.9, label="ΔT = 20 °C (Safe)")
        ax1.axhline(60.0, color=theme.DANGER, ls="-.", lw=0.9, label="ΔT = 60 °C (Danger)")
        ax1.set_xlim(0, 15)
        ax1.set_ylim(0, min(160, max(80, th["dT_C"] * 1.3)))
        ax1.set_xlabel("I (A)")
        ax1.set_ylabel("ΔT (°C)")
        ax1.set_title(tr(f"IPC-2152: ΔT vs. Ρεύμα (W={W:.2f} mm, {oz} oz)",
                         f"IPC-2152: ΔT vs. Current (W={W:.2f} mm, {oz} oz)"), fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper left")

        # ---- Panel 2: Visual Thermal Relief Pad vs Solid Pour Pad ----
        ax2.set_aspect("equal")
        # Left pad: Thermal Relief (spokes)
        ax2.add_patch(Rectangle((-3.2, -1.6), 3.0, 3.2, fc=theme.COPPER, alpha=0.65, ec=theme.COPPER_LIGHT))
        ax2.add_patch(Circle((-1.7, 0), 1.05, fc=theme.BG_BASE, ec="none", zorder=3))
        for k in range(self.n_spokes.value()):
            ang = k * (2 * np.pi / self.n_spokes.value())
            sw = self.spoke_w.value() * 0.9
            dx_s, dy_s = np.cos(ang), np.sin(ang)
            ax2.plot([-1.7, -1.7 + 1.1 * dx_s], [0, 1.1 * dy_s], color=theme.COPPER_LIGHT,
                     lw=max(2.5, sw * 12), solid_capstyle="butt", zorder=4)
        ax2.add_patch(Circle((-1.7, 0), 0.55, fc=theme.COPPER_LIGHT, ec="#ffffff", lw=1.0, zorder=5))
        ax2.add_patch(Circle((-1.7, 0), 0.25, fc=theme.BG_BASE, ec="none", zorder=6))
        ax2.text(-1.7, -1.9, tr("✓ Thermal Relief\n(Εύκολη κόλληση)", "✓ Thermal Relief\n(Easy soldering)"),
                 color=theme.GOOD, fontsize=8.5, ha="center", va="top", fontweight="bold")

        # Right pad: Solid Copper Pour
        ax2.add_patch(Rectangle((0.2, -1.6), 3.0, 3.2, fc=theme.COPPER, alpha=0.65, ec=theme.COPPER_LIGHT))
        ax2.add_patch(Circle((1.7, 0), 0.55, fc=theme.COPPER_LIGHT, ec="#ffffff", lw=1.0, zorder=5))
        ax2.add_patch(Circle((1.7, 0), 0.25, fc=theme.BG_BASE, ec="none", zorder=6))
        ax2.text(1.7, -1.9, tr("Solid Copper Pour\n(Ψυχρή κόλληση / Μεγάλο I)", "Solid Copper Pour\n(Hard to solder / High I)"),
                 color=theme.ACCENT2, fontsize=8.5, ha="center", va="top", fontweight="bold")
        ax2.set_xlim(-3.5, 3.5)
        ax2.set_ylim(-2.8, 1.9)
        ax2.set_xticks([])
        ax2.set_yticks([])
        ax2.set_title(tr("Σύγκριση Pad: Thermal Relief vs. Solid Pour",
                         "Pad Connection: Thermal Relief vs. Solid Pour"), fontsize=9.5)

        # ---- Panel 3: Bar Chart — Soldering Time vs Local Spoke ΔT ----
        cats = [tr("Χρόνος κόλλησης (s)", "Solder dwell (s)"),
                tr("Θέρμανση pad ΔT (°C)", "Local pad ΔT (°C)")]
        v_rel = [tr_cmp["solder_time_relief_s"], min(120, tr_cmp["dT_spoke_C"])]
        v_sol = [tr_cmp["solder_time_solid_s"], min(120, tr_cmp["dT_solid_C"])]
        xx_b = np.arange(2)
        ax3.bar(xx_b - 0.18, v_rel, 0.34, color=theme.GOOD, label="Thermal Relief")
        ax3.bar(xx_b + 0.18, v_sol, 0.34, color=theme.ACCENT2, label="Solid Pour")
        ax3.set_xticks(xx_b)
        ax3.set_xticklabels(cats, fontsize=8.5)
        ax3.set_title(tr("Αντιστάθμιση: Συγκόλληση vs. Ρεύμα", "Trade-off: Solderability vs. Current"), fontsize=9.5)
        ax3.grid(axis="y", color=theme.GRID, alpha=0.25)
        theme.legend(ax3, loc="upper right")

        badge = theme.badge_html(th["dT_C"] < 25, tr("✓ Ασφαλής θερμοκρασία", "✓ Safe temperature rise"),
                                 tr("✗ ΥΠΕΡΘΕΡΜΑΝΣΗ ΓΡΑΜΜΗΣ!", "✗ TRACE OVERHEATING!"))
        self.readout.setText(
            f"<b>ΔT:</b> <b style='color:{theme.DANGER if th['dT_C']>35 else theme.GOOD}'>+{th['dT_C']:.1f} °C</b> "
            f"(T = {th['T_final_C']:.1f} °C)<br>"
            f"<b>{tr('Μέγιστο I για ΔT=20°C', 'Max I for ΔT=20°C')}:</b> {th['max_I_for_20C']:.2f} A<br>"
            f"<b>R:</b> {th['R_mohm_per_cm']:.1f} mΩ/cm · <b>P:</b> {th['P_mW_per_cm']:.0f} mW/cm<br>"
            f"{badge}"
        )
        self.canvas.refresh()

"""
Ch. 1 — Return Current Path: DC (Least Resistance) vs. RF/High-Speed (Least Inductance).

Interactive animated top-down X-ray of a bent PCB trace over a ground plane.
Sweeping frequency from DC -> 10 kHz -> 1 MHz -> 1 GHz shows the return current
collapsing from a wide straight DC shortcut to hugging tightly underneath the
signal trace (J_ret(x) ∝ 1 / [1 + (x/h)²]) — visually proving the 3H rule!
"""

import numpy as np
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, fslider, button
from ..core import theme
from ..core.i18n import tr


class ReturnCurrentPage(ModulePage):
    TITLE = ("Κεφ. 1 · Διαδρομή Ρεύματος Επιστροφής: DC vs. RF",
             "Ch. 1 · Return Current Path: DC vs. High-Speed / RF")
    SUBTITLE = ("Στο DC το ρεύμα επιστροφής παίρνει τη συντομότερη γεωμετρική διαδρομή (ελάχιστη R). "
                "Στα MHz–GHz κλειδώνει ΑΚΡΙΒΩΣ κάτω από τη γραμμή σήματος (ελάχιστη αυτεπαγωγή L)!",
                "At DC, return current takes the shortest straight path (least R). "
                "At MHz–GHz, it snaps DIRECTLY beneath the signal trace (least loop inductance L)!")

    def build_controls(self, form):
        self.log_f = fslider(form, tr("Συχνότητα log₁₀(f/Hz):", "Frequency log₁₀(f/Hz):"),
                             0.0, 9.5, 8.0, 2, "", self.update_plot, 190)
        self.h = fslider(form, tr("Ύψος διηλεκτρικού h:", "Dielectric height h:"),
                         0.15, 2.0, 0.50, 2, " mm", self.update_plot, 185)
        self.bend = fslider(form, tr("Εκτροπή διαδρομής (καμπή):", "Trace detour offset:"),
                            0.0, 12.0, 8.0, 1, " mm", self.update_plot, 120)
        button(form, tr("DC (10 Hz) — Ελάχιστη Αντίσταση", "DC (10 Hz) — Least Resistance"),
               lambda: self.log_f.setValue(1.0), secondary=True)
        button(form, tr("Μετάβαση (100 kHz)", "Transition (100 kHz)"),
               lambda: self.log_f.setValue(5.0), secondary=True)
        button(form, tr("RF / High-Speed (1 GHz) — Ελάχιστη L", "RF / High-Speed (1 GHz) — Least Inductance"),
               lambda: self.log_f.setValue(9.0))

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Νόμος του Bogatin / Johnson:</b> Κάτω από μικροταινία ύψους <i>h</i>, η πυκνότητα ρεύματος "
            "επιστροφής σε υψηλές συχνότητες είναι <b>J(x) = (I / πh) / [1 + (x/h)²]</b>.<br>"
            "• 50% του ρεύματος επιστροφής ρέει εντός <b>±1h</b>.<br>"
            "• 80% εντός <b>±3h</b> (ο περίφημος <b>κανόνας 3H</b> για ελάχιστο crosstalk!).<br>"
            "• Όσο πιο παχύ το υπόστρωμα <i>h</i>, τόσο πιο πλατύ το «αποτύπωμα» επιστροφής!",
            "<b>Bogatin / Johnson Law:</b> Beneath a microstrip of height <i>h</i>, high-frequency return current "
            "density follows <b>J(x) = (I / πh) / [1 + (x/h)²]</b>.<br>"
            "• 50% of return current flows within <b>±1h</b> of trace center.<br>"
            "• 80% flows within <b>±3h</b> (the physical origin of the <b>3H crosstalk rule</b>!).<br>"
            "• Thicker substrate <i>h</i> spreads the return footprint wider and increases crosstalk!"
        ))

        self.anim = 0.0
        self.timer = QTimer(self)
        self.timer.setInterval(55)
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=1, ncols=2, figsize=(10.2, 5.2))
        gs = self.canvas.fig.add_gridspec(1, 5, wspace=0.35)
        self.canvas.axes[0].set_subplotspec(gs[0, :3])
        self.canvas.axes[1].set_subplotspec(gs[0, 3:])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def showEvent(self, e):
        super().showEvent(e)
        self.timer.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def _tick(self):
        self.anim = (self.anim + 0.07) % 1.0
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        f_hz = 10.0 ** self.log_f.value()
        h_mm = self.h.value()
        detour = self.bend.value()

        # Inductive vs resistive crossover frequency: f_c ≈ R_sheet / (2π L_plane) ≈ 50–150 kHz for 1 oz Cu
        f_cross = 65e3
        # Smooth physics weight w_rf in [0, 1] showing inductance dominance
        w_rf = (f_hz ** 1.3) / (f_hz ** 1.3 + f_cross ** 1.3)

        # 2D PCB top-down grid (40 mm x 26 mm)
        x = np.linspace(0, 40, 160)
        y = np.linspace(-13, 13, 105)
        X, Y = np.meshgrid(x, y)

        # Signal trace path y_sig(x): smooth S-detour upward by `detour` mm
        bump = np.exp(-((x - 20.0) / 8.5) ** 2)
        y_sig_1d = detour * bump
        y_sig = detour * np.exp(-((X - 20.0) / 8.5) ** 2)

        # Return current center path blends from y=0 (straight DC) -> y_sig (RF under trace!)
        y_ret_center = w_rf * y_sig
        # Return current lateral spread: wide sheet (~7 mm) at DC -> Lorentzian width h at RF!
        spread_dc = 7.0
        sigma_eff = (1.0 - w_rf) * spread_dc + w_rf * h_mm
        J_gnd = 1.0 / (1.0 + ((Y - y_ret_center) / max(sigma_eff, 0.12)) ** 2)
        # Taper slightly at ports x=0, x=40 so current enters/leaves terminals cleanly
        J_gnd /= np.max(J_gnd)

        # ---- Panel 1: Top-down X-ray heatmap ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        ax0.imshow(J_gnd, extent=[0, 40, -13, 13], origin="lower", cmap="inferno", vmin=0, vmax=1.0, aspect="auto")

        # Draw copper signal trace on top
        ax0.plot(x, y_sig_1d, color=theme.COPPER_LIGHT, lw=5.5, solid_capstyle="round",
                 label=tr("Γραμμή σήματος (Top Cu)", "Signal Trace (Top Cu)"))
        ax0.plot(x, y_sig_1d, color="#fff3e0", lw=1.2, alpha=0.6)

        # Animated forward current dots on signal trace (left -> right)
        s_pos = (np.linspace(0, 1, 9, endpoint=False) + self.anim) % 1.0
        xs = 2.0 + s_pos * 36.0
        ys = detour * np.exp(-((xs - 20.0) / 8.5) ** 2)
        ax0.scatter(xs, ys, color="#00f5d4", s=34, zorder=6, edgecolors="#0b1815", lw=0.6)

        # Animated return current arrows in GND plane (right -> left!)
        r_pos = (np.linspace(0, 1, 9, endpoint=False) - self.anim) % 1.0
        xr = 2.0 + r_pos * 36.0
        yr_c = w_rf * detour * np.exp(-((xr - 20.0) / 8.5) ** 2)
        for off in (-1.2 * sigma_eff, 0.0, 1.2 * sigma_eff):
            ax0.scatter(xr, np.clip(yr_c + off, -12, 12), color="#ffb454", marker="<",
                        s=26 if off == 0 else 16, alpha=0.95 if off == 0 else 0.55, zorder=5)

        ax0.scatter([1.2, 38.8], [0, 0], s=80, color=theme.ACCENT, zorder=7)
        ax0.text(1.5, -2.5, tr("Πηγή", "Source"), color=theme.ACCENT, fontsize=8.5, fontweight="bold")
        ax0.text(38.5, -2.5, tr("Φορτίο", "Load"), color=theme.ACCENT3, fontsize=8.5, ha="right", fontweight="bold")
        ax0.set_xlim(0, 40)
        ax0.set_ylim(-13, 13)
        ax0.set_xlabel("x (mm)")
        ax0.set_ylabel("y (mm)")
        regime = tr("RF / ΕΛΑΧΙΣΤΗ L", "RF / LEAST L") if w_rf > 0.8 else (
            tr("DC / ΕΛΑΧΙΣΤΗ R", "DC / LEAST R") if w_rf < 0.2 else tr("Μεταβατική ζώνη", "Transition"))
        ax0.set_title(tr(f"Κάτοψη X-ray: Πυκνότητα ρεύματος επιστροφής στο GND ({regime})",
                         f"Top-Down X-Ray: Ground Plane Return Current Density ({regime})"), fontsize=9.5)
        theme.legend(ax0, loc="lower center")

        # ---- Panel 2: Exact Cross-Section Profile J_ret(x) & 3H Rule ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        xx = np.linspace(-8.0, 8.0, 400)
        J_rf = 1.0 / (1.0 + (xx / h_mm) ** 2)
        J_cur = 1.0 / (1.0 + (xx / max(sigma_eff, 0.12)) ** 2)
        ax1.fill_between(xx, 0, J_cur, color=theme.ACCENT2, alpha=0.28)
        ax1.plot(xx, J_cur, color=theme.ACCENT2, lw=2.2, label=tr("Τρέχουσα f", "Current f"))
        ax1.plot(xx, J_rf, color=theme.ACCENT, lw=1.3, ls="--", label="RF limit: 1/[1+(x/h)²]")
        ax1.axvline(-3 * h_mm, color=theme.ACCENT3, ls=":", lw=1.1)
        ax1.axvline(3 * h_mm, color=theme.ACCENT3, ls=":", lw=1.1, label=f"±3h = ±{3*h_mm:.2f} mm (80%)")
        ax1.set_xlim(-8, 8)
        ax1.set_ylim(0, 1.12)
        ax1.set_xlabel(tr("Απόσταση από άξονα γραμμής (mm)", "Lateral offset from trace (mm)"))
        ax1.set_ylabel(tr("Κανονικ. J_ret", "Normalized J_ret"))
        ax1.set_title(tr("Εγκάρσια κατανομή στο GND", "Lateral Return Profile in GND"), fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right")

        f_str = (f"{f_hz/1e9:.2f} GHz" if f_hz >= 1e9 else
                 f"{f_hz/1e6:.2f} MHz" if f_hz >= 1e6 else
                 f"{f_hz/1e3:.1f} kHz" if f_hz >= 1e3 else f"{f_hz:.1f} Hz")
        # Fraction of RF current inside ±3h: (2/π) arctan(3) = 79.5%
        self.readout.setText(
            f"<b>f:</b> <span style='color:{theme.ACCENT}'>{f_str}</span>  ·  "
            f"<b>{tr('Κυριαρχία L (RF)', 'L-Dominance (RF)')}:</b> {w_rf*100:.0f}%<br>"
            f"<b>{tr('Πλάτος 50% ρεύματος (±1h)', '50% Return Width (±1h)')}:</b> ±{h_mm:.2f} mm<br>"
            f"<b>{tr('Πλάτος 80% ρεύματος (±3h)', '80% Return Width (±3h)')}:</b> ±{3*h_mm:.2f} mm"
        )
        self.canvas.refresh()

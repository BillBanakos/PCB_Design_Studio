"""
Ch. 3 — Good vs. Bad Showdown: 90° Sharp Bend vs. 45° Mitered vs. Curved Arc.

Runs TWO live 60 FPS 2D FDTD wave simulations simultaneously in native Qt viewports
(BAD 90° sharp corner on left, GOOD mitered or curved bend on right) + Garg–Bahl /
Douville–James |S11(f)| with VNA crosshair, Pin Baseline, and .s2p export!
"""

import numpy as np
from PySide6.QtWidgets import QHBoxLayout, QWidget
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button
from ..core.fdtd_widget import FDTDWidget
from ..core import theme, substrates as S, transmission_lines as TL, discontinuities as D, pcb_fdtd as FD
from ..core.i18n import tr


class TraceBendsPage(ModulePage):
    TITLE = ("Κεφ. 3 · Γωνίες 90° (ΚΑΚΟ) vs. 45° Mitered / Καμπύλη (ΚΑΛΟ)",
             "Ch. 3 · Trace Bends: 90° Sharp (BAD) vs. 45° Mitered / Curved (GOOD)")
    SUBTITLE = ("Δύο ζωντανές 2D FDTD προσομοιώσεις 60 FPS ταυτόχρονα! Στη γωνία 90° η διαγώνιος φαρδαίνει σε √2·W, "
                "δημιουργώντας πλεονάζουσα χωρητικότητα C_b και ανάκλαση κύματος — ιδιαίτερα πάνω από 10 GHz.",
                "Two live 60 FPS 2D FDTD wave solvers side by side! A sharp 90° corner widens diagonally to √2·W, "
                "creating excess capacitance C_b and wave reflection — critical above ~10 GHz.")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self._reset_sim, index=3)
        self.good_kind = combo(form, tr("Καλή τεχνική (Δεξιά):", "Good technique (Right):"),
                               [tr("45° Mitered (Βέλτιστο Douville–James)", "45° Mitered (Optimal Douville–James)"),
                                tr("Καμπύλη τόξου (R = 3W)", "Curved Arc Bend (R = 3W)")],
                               self._reset_sim,
                               tooltips=[
                                   tr("Κόβει τη γωνία 45° για να ακυρώσει την πλεονάζουσα χωρητικότητα της γωνίας.",
                                      "Chamfers the outer corner at 45° to cancel excess corner capacitance C_b."),
                                   tr("Ομαλό καμπύλο τόξο ακτίνας 3W χωρίς απότομη αλλαγή πλάτους.",
                                      "Smooth circular arc of radius 3W with zero abrupt width discontinuity."),
                               ])
        self.exc = combo(form, tr("Διέγερση FDTD:", "FDTD Excitation:"),
                         [tr("Παλμός (βλέπεις καθαρά την ανάκλαση!)", "Gaussian Pulse (clearly see reflection!)"),
                          tr("Συνεχές RF κύμα (στάσιμο κύμα)", "CW RF Wave (standing waves)")],
                         self._reset_sim)
        self.miter_pct = fslider(form, tr("Κοπή miter M% (45°):", "Miter chamfer M%:"),
                                 20.0, 85.0, 58.0, 0, "%", self._update_curves, 65)
        self.r_over_w = fslider(form, tr("Ακτίνα καμπύλης R/W:", "Curve radius R/W:"),
                                1.0, 6.0, 3.0, 1, "×W", self._update_curves, 50)
        self.f_check = fslider(form, tr("Συχνότητα λειτουργίας:", "Operating frequency:"),
                               0.5, 30.0, 15.0, 1, " GHz", self._update_curves, 148)
        button(form, tr("⏯ Παύση / Συνέχεια FDTD", "⏯ Pause / Resume FDTD"), self._toggle)
        button(form, tr("↺ Νέος παλμός", "↺ Relaunch wave"), self._reset_sim, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Κατάρριψη μύθου με φυσική:</b> Στα 100 MHz ή 1 GHz, μια γωνία 90° έχει |S₁₁| &lt; −35 dB — "
            "πρακτικά αόρατη! Στα <b>15–30 GHz</b> (5G, ραντάρ, 56G SerDes) η επιπλέον χωρητικότητα C_b ≈ 50–150 fF "
            "προκαλεί αισθητή ανάκλαση. Η κοπή <b>M = 52 + 65·e^(−1.35 W/h) %</b> αντισταθμίζει την C_b!",
            "<b>Physics myth-buster:</b> At 100 MHz or 1 GHz, a 90° bend has |S₁₁| &lt; −35 dB — virtually invisible! "
            "At <b>15–30 GHz</b> (5G, radar, 56G SerDes), excess corner capacitance C_b ≈ 50–150 fF causes real "
            "reflection. The Douville–James chamfer <b>M = 52 + 65·e^(−1.35 W/h) %</b> cancels C_b!"
        ))

        self.sim_bad = FD.PCBFDTD2D(nx=130, ny=105, ppw=20, npml=14)
        self.sim_good = FD.PCBFDTD2D(nx=130, ny=105, ppw=20, npml=14)
        self.running = True
        self.timer = QTimer(self)
        self.timer.setInterval(18)  # Silky ~55-60 FPS native Qt rendering!
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        # Top row: Two ultra-fast native Qt 60 FPS FDTD viewports side by side!
        top = QWidget()
        row = QHBoxLayout(top)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.view_bad = FDTDWidget(tr("✗ ΚΑΚΟ: Αιχμηρή Γωνία 90° (2D FDTD)", "✗ BAD: Sharp 90° Bend (2D FDTD)"), theme.DANGER)
        self.view_good = FDTDWidget(tr("✓ ΚΑΛΟ: Mitered 45° / Καμπύλη (2D FDTD)", "✓ GOOD: Mitered 45° / Curved (2D FDTD)"), theme.GOOD)
        row.addWidget(self.view_bad, stretch=1)
        row.addWidget(self.view_good, stretch=1)
        self.canvas_container.addWidget(top, stretch=13)

        # Bottom row: S11 frequency response with VNA crosshair & Pin Baseline
        self.canvas = MplCanvas(nrows=1, ncols=1, figsize=(9.6, 2.9))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas, stretch=10)
        self._reset_sim()

    def _reset_sim(self):
        sub = S.get_substrate(self.sub.currentIndex())
        W50 = TL.synthesize_microstrip_width(50.0, sub.h_default_mm, sub.er)
        er_eff = TL.microstrip_static(W50, sub.h_default_mm, sub.er)["er_eff"]
        mode = "pulse" if self.exc.currentIndex() == 0 else "cw"
        g_preset = "bend_miter" if self.good_kind.currentIndex() == 0 else "bend_curve"

        self.sim_bad.setup("bend_90", mode=mode, er_eff=er_eff, w_cells=12)
        self.sim_good.setup(g_preset, mode=mode, er_eff=er_eff, w_cells=12, miter_frac=self.miter_pct.value() / 100.0)
        g_name = tr("45° Mitered", "45° Mitered") if g_preset == "bend_miter" else tr("Καμπύλη R=3W", "Curved Arc R=3W")
        m_txt = (
            tr("Συνεχόμενοι παλμοί: δες το αχνό κύμα που γυρίζει ΠΙΣΩ αριστερά στη 90°!",
               "Periodic pulses: watch the faint reflected ripple bounce BACK on the left 90° corner!")
            if mode == "pulse" else
            tr("Συνεχές RF: οι πιο έντονες διακυμάνσεις αριστερά δείχνουν στάσιμο κύμα ανάκλασης!",
               "CW RF: stronger bright/dark beating on the left trace shows standing-wave reflection!")
        )
        self.set_visual_guide(tr(
            f"<b>Σύγκριση 90° (Αριστερά) vs {g_name} (Δεξιά):</b> {m_txt} <b>Κάτω:</b> χαμηλότερη καμπύλη |S₁₁| = καλύτερη στροφή!",
            f"<b>90° Sharp (Left) vs {g_name} (Right):</b> {m_txt} <b>Bottom:</b> lower |S₁₁| curve = cleaner bend!"
        ))
        if hasattr(self, "view_bad"):
            self.view_bad.render_sim(self.sim_bad)
            self.view_good.render_sim(self.sim_good)
        self._update_curves()

    def _toggle(self):
        self.running = not self.running
        if self.running:
            self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self, e):
        super().showEvent(e)
        if self.running:
            self.timer.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def _tick(self):
        self.sim_bad.step(2)
        self.sim_good.step(2)
        if hasattr(self, "view_bad"):
            self.view_bad.render_sim(self.sim_bad)
            self.view_good.render_sim(self.sim_good)

    def _update_curves(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        h = sub.h_default_mm
        W50 = TL.synthesize_microstrip_width(50.0, h, sub.er)
        freqs_ghz = np.linspace(0.5, 35.0, 260)
        freqs_hz = freqs_ghz * 1e9

        s11_90, _, c90, _ = D.bend_s_params(freqs_hz, W50, h, sub.er, "sharp90")
        s11_mt, s21_mt, cmt, _ = D.bend_s_params(freqs_hz, W50, h, sub.er, "miter45", miter_pct=self.miter_pct.value())
        s11_cv, _, ccv, _ = D.bend_s_params(freqs_hz, W50, h, sub.er, "curved", R_over_W=self.r_over_w.value())
        self._last_s2p = (freqs_hz, s11_mt, s21_mt, f"45deg Mitered Bend ({sub.name}, W={W50:.2f}mm)")

        ax = self.canvas.ax
        ax.clear()
        ax.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(s11_90), 1e-4)), color=theme.DANGER, lw=2.2,
                label=f"90° Sharp (C_b={c90:.0f} fF)")
        ax.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(s11_mt), 1e-4)), color=theme.GOOD, lw=2.2,
                label=f"45° Miter {self.miter_pct.value():.0f}% (C_b={cmt:.0f} fF)")
        ax.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(s11_cv), 1e-4)), color=theme.ACCENT4, lw=2.0, ls="--",
                label=f"Curved R={self.r_over_w.value():.1f}W (C_b={ccv:.0f} fF)")
        ax.axhline(-20.0, color=theme.ACCENT2, ls=":", lw=1.0, label="−20 dB (1% reflected)")
        ax.axvline(self.f_check.value(), color=theme.TEXT_DIM, ls="--", lw=1.0)
        ax.set_xlim(0.5, 35.0)
        ax.set_ylim(-55, 0)
        ax.set_xlabel("f (GHz)")
        ax.set_ylabel("|S₁₁| (dB)")
        ax.set_title(tr("Απώλεια Επιστροφής |S₁₁| vs. Συχνότητα (Μοντέλο Garg–Bahl)",
                        "Bend Return Loss |S₁₁| vs. Frequency (Garg–Bahl Model)"), fontsize=9.5)
        ax.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax, loc="lower right", ncol=2)

        idx_f = int(np.argmin(np.abs(freqs_ghz - self.f_check.value())))
        db90 = 20 * np.log10(max(abs(s11_90[idx_f]), 1e-4))
        dbmt = 20 * np.log10(max(abs(s11_mt[idx_f]), 1e-4))
        m_opt = D.optimal_miter_fraction(W50, h) * 100.0
        verdict = theme.badge_html(db90 < -20,
                                   tr("Στα {:.1f} GHz η 90° είναι αμελητέα!", "At {:.1f} GHz 90° is negligible!").format(self.f_check.value()),
                                   tr("Στα {:.1f} GHz η 90° ΠΡΟΚΑΛΕΙ ανάκλαση!", "At {:.1f} GHz 90° HURTS S11!").format(self.f_check.value()))
        self.set_kpis([
            ("90° |S₁₁|", f"{db90:.1f} dB", "good" if db90 < -20 else "bad"),
            ("Miter |S₁₁|", f"{dbmt:.1f} dB", "good"),
            ("M_opt", f"{m_opt:.1f}%", "accent"),
            ("W₅₀", S.fmt_len(W50), "blue"),
        ])
        self.readout.setText(
            f"<b>W₅₀ ({sub.name.split()[0]}):</b> {S.fmt_len(W50)}  ·  <b>M_opt:</b> {m_opt:.1f}%<br>"
            f"<b>@ {self.f_check.value():.1f} GHz:</b> 90° = <b style='color:{theme.DANGER}'>{db90:.1f} dB</b> · "
            f"Miter = <b style='color:{theme.GOOD}'>{dbmt:.1f} dB</b><br>{verdict}"
        )
        self.canvas.refresh()

    def export_s2p_data(self):
        return getattr(self, "_last_s2p", None)

    def update_plot(self):
        self._update_curves()

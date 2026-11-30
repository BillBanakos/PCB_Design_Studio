"""
Ch. 3 — Good vs. Bad Showdown: Serpentine / Trombone Length-Matching Delay Lines.

Uses 60 FPS native Qt FDTDWidget on left + exact time-domain edge arrival on right!
"""

import numpy as np
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, ispin, button
from ..core.fdtd_widget import FDTDWidget
from ..core import theme, substrates as S, transmission_lines as TL, discontinuities as D, pcb_fdtd as FD
from ..core.i18n import tr


class MeanderSkewPage(ModulePage):
    TITLE = ("Κεφ. 3 · Μαίανδροι Ισομήκυνσης (Serpentine / Trombone Delay)",
             "Ch. 3 · Serpentine / Trombone Length Matching (Accordion Shortcut!)")
    SUBTITLE = ("Όταν τα παράλληλα σκέλη του μαιάνδρου είναι πολύ κοντά (S < 3W), το γρήγορο μέτωπο «κόβει δρόμο» "
                "από σκέλος σε σκέλος με αυτο-σύζευξη και φτάνει ΝΩΡΙΤΕΡΑ με παραμόρφωση!",
                "When parallel meander legs sit too close (S < 3W), the fast edge jumps straight across the gap "
                "via self-coupling — arriving EARLY as a distorted stair-stepped pedestal!")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self._reset_sim, index=1)
        self.gap_w = fslider(form, tr("Διάκενο σκελών S / W:", "Leg gap spacing S / W:"),
                             0.5, 5.0, 0.8, 2, "×W", self._reset_sim, 90)
        self.n_legs = ispin(form, tr("Αριθμός σκελών (legs):", "Number of meander legs:"), 2, 12, 6, self._update_curves)
        self.leg_len = fslider(form, tr("Μήκος κάθε σκέλους:", "Each leg length:"),
                               4.0, 22.0, 12.0, 1, " mm", self._update_curves, 90)
        self.tr_ps = fslider(form, tr("Χρόνος ανόδου σήματος t_r:", "Edge rise time t_r:"),
                             15.0, 180.0, 35.0, 0, " ps", self._update_curves, 110)

        button(form, tr("✗ Δοκιμή ΚΑΚΟΥ (S = 0.7W)", "✗ Load BAD Tight (S = 0.7W)"),
               lambda: self.gap_w.setValue(0.7), danger=True)
        button(form, tr("✓ Δοκιμή ΚΑΛΟΥ (S = 3.5W)", "✓ Load GOOD Spaced (S = 3.5W)"),
               lambda: self.gap_w.setValue(3.5))
        button(form, tr("⏯ Παύση / Συνέχεια FDTD", "⏯ Pause / Resume FDTD"), self._toggle, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Κανόνας σχεδίασης μαιάνδρων (DDR / PCIe / RF phase-match):</b><br>"
            "• Κρατήστε διάκενο <b>S ≥ 3W</b> (ιδανικά <b>S ≥ 3H</b>) μεταξύ γειτονικών σκελών.<br>"
            "• Προτιμήστε <b>πολλές ρηχές στροφές</b> αντί για 2 πολύ βαθιά σκέλη.<br>"
            "• Παρατηρήστε στο 2D FDTD πώς το κύμα «ξεχειλίζει» κατευθείαν στον γειτονικό χαλκό όταν S &lt; 1.5W!",
            "<b>Meander Design Rules (DDR / PCIe / RF Phase-Match):</b><br>"
            "• Keep gap spacing <b>S ≥ 3W</b> (ideally <b>S ≥ 3H</b>) between parallel legs.<br>"
            "• Prefer <b>multiple gentle loops</b> over two super-long tightly coupled fingers.<br>"
            "• Watch the 2D FDTD wave literally jump across the gap when S &lt; 1.5W!"
        ))

        self.sim = FD.PCBFDTD2D(nx=165, ny=115, ppw=20, npml=14)
        self.running = True
        self.timer = QTimer(self)
        self.timer.setInterval(18)
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        wrap = QWidget()
        row = QHBoxLayout(wrap)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        self.view = FDTDWidget("", theme.DANGER)
        row.addWidget(self.view, stretch=11)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        self.canvas = MplCanvas(nrows=1, ncols=1, figsize=(5.2, 4.6))
        rl.addWidget(StyledNavToolbar(self.canvas, self))
        rl.addWidget(self.canvas, stretch=1)
        row.addWidget(right, stretch=10)

        self.canvas_container.addWidget(wrap, stretch=1)
        self._reset_sim()

    def _reset_sim(self):
        sub = S.get_substrate(self.sub.currentIndex())
        W50 = TL.synthesize_microstrip_width(50.0, sub.h_default_mm, sub.er)
        er_eff = TL.microstrip_static(W50, sub.h_default_mm, sub.er)["er_eff"]
        gap_cells = int(np.clip(round(self.gap_w.value() * 7), 3, 24))
        self.sim.setup("meander_tight", mode="pulse", er_eff=er_eff, w_cells=8, gap_cells=gap_cells)
        if hasattr(self, "view"):
            ok = self.gap_w.value() >= 3.0
            self.view.set_title(
                tr(f"2D FDTD Μαίανδρος (S={self.gap_w.value():.1f}W — {'ΚΑΛΟ' if ok else 'ΑΥΤΟ-ΣΥΖΕΥΞΗ!'})",
                   f"2D FDTD Meander (S={self.gap_w.value():.1f}W — {'GOOD' if ok else 'SHORTCUT!'})"),
                theme.GOOD if ok else theme.DANGER,
            )
            self.view.render_sim(self.sim)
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
        self.sim.step(2)
        if hasattr(self, "view"):
            self.view.render_sim(self.sim)

    def _update_curves(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        h = sub.h_default_mm
        W50 = TL.synthesize_microstrip_width(50.0, h, sub.er)
        gap_mm = self.gap_w.value() * W50

        res = D.serpentine_delay_model(W50, gap_mm, h, sub.er, n_legs=self.n_legs.value(),
                                       leg_len_mm=self.leg_len.value(), tr_ps=self.tr_ps.value())

        ax = self.canvas.ax
        ax.clear()
        ax.plot(res["t_ns"], res["v_ideal"], color=theme.GOOD, lw=2.0, ls="--",
                label=tr(f"Ιδανική ({res['td_ideal_ps']:.0f} ps)", f"Ideal ({res['td_ideal_ps']:.0f} ps)"))
        ax.plot(res["t_ns"], res["v_real"], color=theme.DANGER if res["timing_error_ps"] > 12 else theme.ACCENT,
                lw=2.5, label=tr(f"Μαίανδρος S={self.gap_w.value():.1f}W", f"Meander S={self.gap_w.value():.1f}W"))
        ax.axhline(0.5, color=theme.TEXT_DIM, ls=":", lw=0.9)
        ax.set_ylim(-0.06, 1.12)
        ax.set_xlabel("t (ns)")
        ax.set_ylabel("V_out / V_in")
        ax.set_title(tr("Άφιξη Μετώπου: Πρόωρο «Σκαλοπάτι» vs. Ιδανική",
                        "Edge Arrival: Accordion Shortcut vs. Ideal Delay"), fontsize=9.5)
        ax.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax, loc="lower right")

        err = res["timing_error_ps"]
        self.set_kpis([
            ("Ideal Delay", f"{res['td_ideal_ps']:.0f} ps", "blue"),
            ("Actual Delay", f"{res['td_real_ps']:.0f} ps", "accent"),
            ("Timing Error", f"-{err:.0f} ps", "good" if err < 10 else "bad"),
            ("Coupling", f"{res['coupling_pct']:.1f}%", "good" if err < 10 else "warn"),
        ])
        badge = theme.badge_html(err < 10.0, tr("✓ Ακριβής καθυστέρηση!", "✓ Accurate delay!"),
                                 tr(f"✗ Φτάνει {err:.0f} ps ΝΩΡΙΤΕΡΑ!", f"✗ Arrives {err:.0f} ps TOO EARLY!"))
        self.readout.setText(
            f"<b>{tr('Ιδανική καθυστέρηση', 'Ideal delay')}:</b> {res['td_ideal_ps']:.1f} ps<br>"
            f"<b>{tr('Πραγματική καθυστέρηση (50%)', 'Actual 50% delay')}:</b> {res['td_real_ps']:.1f} ps<br>"
            f"<b>{tr('Αυτο-σύζευξη σκελών', 'Leg-to-leg coupling')}:</b> {res['coupling_pct']:.1f}%<br>"
            f"{badge}"
        )
        self.canvas.refresh()

    def update_plot(self):
        self._update_curves()

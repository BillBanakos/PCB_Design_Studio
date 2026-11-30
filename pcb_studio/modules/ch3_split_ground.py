"""
Ch. 3 — Good vs. Bad Showdown: Split Ground Plane / Return Path Discontinuity.

THE #1 KILLER PCB MISTAKE!
Side-by-side live 60 FPS native Qt 2D FDTD waves:
  - Left (BAD): Trace crosses a cut/slot in the ground plane -> wave reflects and leaks sideways down the slot!
  - Right (GOOD): Solid continuous ground plane -> wave glides cleanly with zero radiation!
Plus analytical S21/S11 & TDR impedance spike + stitching-capacitor rescue + .s2p export!
"""

import numpy as np
from PySide6.QtWidgets import QHBoxLayout, QWidget
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button
from ..core.fdtd_widget import FDTDWidget
from ..core import theme, substrates as S, transmission_lines as TL, discontinuities as D, wave_1d as W1, pcb_fdtd as FD
from ..core.i18n import tr


class SplitGroundPage(ModulePage):
    TITLE = ("Κεφ. 3 · Κομμένο Επίπεδο Γείωσης (ΚΑΚΟ) vs. Συνεχές GND (ΚΑΛΟ)",
             "Ch. 3 · Split Ground Plane (BAD) vs. Solid Continuous GND (GOOD)")
    SUBTITLE = ("Το #1 λάθος σε RF & high-speed PCBs! Όταν μια γραμμή διασχίζει σχισμή στο GND, το ρεύμα "
                "επιστροφής κάνει τεράστιο κύκλο ⇒ τεράστια αυτεπαγωγή L, αιχμή TDR και ακτινοβολία EMI!",
                "The #1 killer PCB mistake! Crossing a slot in the ground plane forces return current on a huge detour "
                "⇒ massive loop inductance, TDR impedance spike, and sideways EMI slot-antenna radiation!")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self._reset_sim, index=0)
        self.slot_len = fslider(form, tr("Μήκος σχισμής GND:", "Ground slot length:"),
                                4.0, 45.0, 22.0, 1, " mm", self._reset_sim, 82)
        self.slot_gap = fslider(form, tr("Πλάτος σχισμής:", "Slot gap width:"),
                                0.2, 4.0, 1.0, 1, " mm", self._update_curves, 38)
        self.stitch = fslider(form, tr("Πυκνωτής γέφυρας (0 = κανένας):", "Stitching cap (0 = none):"),
                              0.0, 100.0, 0.0, 0, " nF", self._update_curves, 100)
        self.exc = combo(form, tr("Διέγερση FDTD:", "FDTD Excitation:"),
                         [tr("Συνεχές RF κύμα (δείχνει EMI διαρροή!)", "CW RF Wave (shows EMI leakage!)"),
                          tr("Παλμός (δείχνει ανάκλαση)", "Pulse (shows reflection)")],
                         self._reset_sim)
        button(form, tr("⏯ Παύση / Συνέχεια FDTD", "⏯ Pause / Resume FDTD"), self._toggle)
        button(form, tr("↺ Επανεκκίνηση κύματος", "↺ Restart wave"), self._reset_sim, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Γιατί είναι καταστροφικό;</b> Η σχισμή στη γείωση μετατρέπεται σε <b>κεραία σχισμής (slot antenna)</b> "
            "που συντονίζει στο <b>f_slot = c / (2·L_slot·√ε_eff)</b>! Η ενέργεια του σήματός σας φεύγει δεξιά-αριστερά "
            "μέσα στη σχισμή (αποτυχία EMC/EMI) αντί να πάει στον δέκτη!<br>"
            "<b>Κανόνας:</b> ΜΗΝ κόβετε το GND σε «Analog GND / Digital GND» κάτω από γραμμές σήματος — κρατήστε "
            "<b>ΕΝΑ ενιαίο επίπεδο γείωσης</b> και διαχωρίστε απλώς τις περιοχές εξαρτημάτων!",
            "<b>Why it's catastrophic:</b> The ground cut acts as a <b>slot antenna</b> resonating at "
            "<b>f_slot = c / (2·L_slot·√ε_eff)</b>! Watch the FDTD wave literally pour sideways down the cyan slot "
            "instead of reaching the receiver — instant EMC failure!<br>"
            "<b>Rule:</b> NEVER split GND into 'Analog/Digital' beneath signal traces — use <b>ONE solid plane</b> "
            "and partition component placement instead!"
        ))

        self.sim_bad = FD.PCBFDTD2D(nx=135, ny=100, ppw=18, npml=14)
        self.sim_good = FD.PCBFDTD2D(nx=135, ny=100, ppw=18, npml=14)
        self.running = True
        self.timer = QTimer(self)
        self.timer.setInterval(18)
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        top = QWidget()
        row = QHBoxLayout(top)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.view_bad = FDTDWidget(tr("✗ ΚΑΚΟ: Σχισμή GND (διαρροή EMI!)", "✗ BAD: Split GND (EMI leakage!)"), theme.DANGER)
        self.view_good = FDTDWidget(tr("✓ ΚΑΛΟ: Συνεχές GND", "✓ GOOD: Solid Continuous GND"), theme.GOOD)
        row.addWidget(self.view_bad, stretch=1)
        row.addWidget(self.view_good, stretch=1)
        self.canvas_container.addWidget(top, stretch=12)

        self.canvas = MplCanvas(nrows=1, ncols=2, figsize=(10.0, 2.9))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas, stretch=11)
        self._reset_sim()

    def _reset_sim(self):
        sub = S.get_substrate(self.sub.currentIndex())
        W50 = TL.synthesize_microstrip_width(50.0, sub.h_default_mm, sub.er)
        er_eff = TL.microstrip_static(W50, sub.h_default_mm, sub.er)["er_eff"]
        mode = "cw" if self.exc.currentIndex() == 0 else "pulse"
        sl_cells = int(np.clip(self.slot_len.value() * 1.5, 16, 66))

        self.sim_bad.setup("split_gnd", mode=mode, er_eff=er_eff, w_cells=10, slot_len=sl_cells)
        self.sim_good.setup("straight", mode=mode, er_eff=er_eff, w_cells=10)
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
        er_eff = TL.microstrip_static(W50, h, sub.er)["er_eff"]

        freqs_ghz = np.linspace(0.1, 12.0, 260)
        res = D.split_ground_model(freqs_ghz * 1e9, self.slot_len.value(), self.slot_gap.value(),
                                   h, sub.er, stitch_cap_nF=self.stitch.value())
        self._last_s2p = (freqs_ghz * 1e9, res["S11"], res["S21"], f"Split Ground Slot L={self.slot_len.value():.1f}mm")

        ax0, ax1 = self.canvas.axes
        ax0.clear()
        ax0.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(res["S21"]), 1e-4)),
                 color=theme.DANGER, lw=2.2, label="S₂₁ (Split GND)")
        ax0.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(res["S11"]), 1e-4)),
                 color=theme.ACCENT2, lw=1.8, ls="--", label="S₁₁ (Reflection)")
        ax0.axhline(0.0, color=theme.GOOD, lw=1.3, ls=":", label="Solid GND S₂₁ ≈ 0 dB")
        if res["f_slot_ghz"] <= 12.0:
            ax0.axvline(res["f_slot_ghz"], color="#00f5ff", ls="-.", lw=1.1,
                        label=f"f_slot = {res['f_slot_ghz']:.2f} GHz")
        ax0.set_xlim(0.1, 12.0)
        ax0.set_ylim(-35, 2)
        ax0.set_xlabel("f (GHz)")
        ax0.set_ylabel("dB")
        ax0.set_title(tr("Απόκριση S₂₁ / S₁₁ στη Σχισμή Γείωσης", "S₂₁ / S₁₁ Across Ground Split"), fontsize=9.5)
        ax0.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax0, loc="lower left")

        sections_bad = [
            {"kind": "line", "Z0": 50.0, "len_mm": 35.0, "er_eff": er_eff},
            {"kind": "series_L", "L_nH": res["L_loop_nH"] if self.stitch.value() == 0 else min(res["L_loop_nH"], 1.1)},
            {"kind": "line", "Z0": 50.0, "len_mm": 45.0, "er_eff": er_eff},
        ]
        _, dist_mm, _, Z_tdr, _, _, _ = W1.compute_tdr(sections_bad, tr_ps=60.0, er_ref=er_eff)
        m = (dist_mm >= 0) & (dist_mm <= 80)
        ax1.clear()
        ax1.axhline(50.0, color=theme.GOOD, ls="--", lw=1.4, label="Solid GND (50 Ω)")
        ax1.plot(dist_mm[m], Z_tdr[m], color=theme.DANGER, lw=2.2, label="Split GND TDR Z(x)")
        ax1.set_xlim(0, 80)
        ax1.set_ylim(30, max(110, float(np.max(Z_tdr[m])) * 1.12))
        ax1.set_xlabel(tr("Απόσταση κατά τη γραμμή (mm)", "Distance along trace (mm)"))
        ax1.set_ylabel("TDR Z (Ω)")
        ax1.set_title(tr("Παλμογράφος TDR: Επαγωγική Αιχμή στη Σχισμή!",
                         "TDR Scope: Huge Inductive Spike at the Slot!"), fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right")

        z_peak = float(np.max(Z_tdr[m]))
        self.set_kpis([
            ("L_loop", f"{res['L_loop_nH']:.2f} nH", "bad" if res["L_loop_nH"] > 1.5 else "good"),
            ("f_slot EMI", f"{res['f_slot_ghz']:.2f} GHz", "warn"),
            ("TDR Peak", f"{z_peak:.1f} Ω", "bad" if z_peak > 62 else "good"),
            ("Verdict", "FAIL" if z_peak > 62 else "OK", "bad" if z_peak > 62 else "good"),
        ])
        self.readout.setText(
            f"<b>{tr('Αυτεπαγωγή βρόχου L_loop', 'Detour loop inductance')}:</b> "
            f"<span style='color:{theme.DANGER}'>{res['L_loop_nH']:.2f} nH</span><br>"
            f"<b>{tr('Συντονισμός κεραίας σχισμής', 'Slot antenna resonance')}:</b> "
            f"<span style='color:#00f5ff'>{res['f_slot_ghz']:.2f} GHz</span><br>"
            f"<b>{tr('Αιχμή εμπέδησης TDR', 'TDR Peak Impedance')}:</b> "
            f"<b style='color:{theme.DANGER if z_peak > 65 else theme.GOOD}'>{z_peak:.1f} Ω</b> (target 50 Ω)"
        )
        self.canvas.refresh()

    def export_s2p_data(self):
        return getattr(self, "_last_s2p", None)

    def update_plot(self):
        self._update_curves()

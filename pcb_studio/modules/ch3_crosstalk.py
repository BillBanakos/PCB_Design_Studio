"""
Ch. 3 — Good vs. Bad Showdown: Crosstalk (NEXT & FEXT), 3W Rule & Guard Traces.

Uses 60 FPS native Qt FDTDWidget on top + time-domain & frequency-domain NEXT/FEXT
plots underneath (with full VNA crosshair & Pin Baseline!).
"""

import numpy as np
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button
from ..core.fdtd_widget import FDTDWidget
from ..core import theme, substrates as S, transmission_lines as TL, discontinuities as D, pcb_fdtd as FD
from ..core.i18n import tr


class CrosstalkPage(ModulePage):
    TITLE = ("Κεφ. 3 · Crosstalk (NEXT & FEXT), Κανόνας 3W & Guard Traces",
             "Ch. 3 · Crosstalk (NEXT & FEXT), 3W Rule & Guard Traces")
    SUBTITLE = ("Δείτε ζωντανά στα 60 FPS την ενέργεια να «πηδάει» από τη γραμμή Aggressor στη Victim! "
                "Ανακαλύψτε γιατί το Stripline μηδενίζει το FEXT και γιατί ένα ΑΓΕΙΩΤΟ guard trace το χειροτερεύει!",
                "Watch EM energy leap from Aggressor to Victim at 60 FPS! "
                "See why Stripline cancels FEXT to zero and why an UN-STITCHED floating guard trace makes crosstalk WORSE!")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self._reset_sim, index=0)
        self.topo = combo(form, tr("Τοπολογία:", "Topology:"),
                          [tr("Microstrip (v_even ≠ v_odd ⇒ ισχυρό FEXT!)", "Microstrip (v_even ≠ v_odd ⇒ strong FEXT!)"),
                           tr("Stripline (v_even = v_odd ⇒ FEXT = 0!)", "Stripline (v_even = v_odd ⇒ FEXT = 0!)")],
                          self._update_curves,
                          tooltips=[
                              tr("Επιφανειακή γραμμή με αέρα από πάνω: η διαφορά ταχύτητας even/odd γεννά αρνητικό παλμό FEXT!",
                                 "Surface trace with air above: even/odd speed mismatch creates a strong negative FEXT spike!"),
                              tr("Θαμμένη γραμμή ανάμεσα σε 2 GND: ίσες ταχύτητες even/odd ⇒ το FEXT ακυρώνεται ακριβώς στο 0%!",
                                 "Buried between 2 GND planes: equal even/odd velocities ⇒ FEXT cancels identically to 0%!"),
                          ])
        self.guard = combo(form, tr("Guard Trace (ενδιάμεσος χαλκός):", "Guard Trace (between lines):"),
                           [tr("Χωρίς guard trace", "No guard trace"),
                            tr("✗ ΚΑΚΟ: Αγείωτο (Floating copper pour)", "✗ BAD: Un-stitched floating guard trace"),
                            tr("✓ ΚΑΛΟ: Γειωμένο με πυκνά vias (Via-stitched)", "✓ GOOD: Via-stitched GND guard trace")],
                           self._reset_sim,
                           tooltips=[
                               tr("Σκέτο διάκενο μεταξύ Aggressor & Victim — εφάρμοσε τον κανόνα 3W για μείωση θορύβου.",
                                  "Bare gap between Aggressor & Victim — widen spacing S/W ≥ 3W to cut coupling."),
                               tr("ΠΡΟΣΟΧΗ: Ένας αγείωτος χαλκός στη μέση συντονίζει σαν κεραία και ΑΥΞΑΝΕΙ το crosstalk!",
                                  "WARNING: An un-grounded floating strip in the middle resonates and makes crosstalk WORSE!"),
                               tr("Χαλκός γειωμένος με πυκνά vias (λευκές τελείες) θωρακίζει αποτελεσματικά τη Victim!",
                                  "Copper stitched tightly to GND with vias (white dots) blocks field leakage onto Victim!"),
                           ])
        self.spacing = fslider(form, tr("Απόσταση S / W (κανόνας 3W):", "Spacing S / W (3W rule):"),
                               0.5, 5.0, 1.0, 2, "×W", self._reset_sim, 90)
        self.coup_len = fslider(form, tr("Μήκος σύζευξης L:", "Coupled length L:"),
                                10.0, 150.0, 60.0, 0, " mm", self._update_curves, 140)
        self.tr_ps = fslider(form, tr("Χρόνος ανόδου t_r:", "Signal rise time t_r:"),
                             25.0, 300.0, 80.0, 0, " ps", self._update_curves, 110)

        button(form, tr("⏯ Παύση / Συνέχεια FDTD", "⏯ Pause / Resume FDTD"), self._toggle)
        button(form, tr("↺ Νέος παλμός FDTD", "↺ Relaunch wave"), self._reset_sim, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Μυστικό FEXT vs. NEXT:</b><br>"
            "• <b>NEXT</b> = 0.25·(C_m/C + L_m/L) — η χωρητική & επαγωγική σύζευξη <i>προστίθενται</i>.<br>"
            "• <b>FEXT</b> ∝ (C_m/C − L_m/L) — <i>αφαιρούνται</i>! Στο <b>Stripline</b> ισχύει C_m/C = L_m/L ⇒ <b>μηδενικό FEXT</b>! "
            "Στο <b>Microstrip</b> το ανομοιογενές διηλεκτρικό/αέρας σπάει την ισορροπία ⇒ αρνητικός παλμός FEXT.<br>"
            "• Ένα <b>αγείωτο (floating) guard trace</b> λειτουργεί σαν «γέφυρα» συντονισμού και ΑΥΞΑΝΕΙ το crosstalk!",
            "<b>Secret of FEXT vs. NEXT:</b><br>"
            "• <b>NEXT</b> = 0.25·(C_m/C + L_m/L) — capacitive & inductive coupling <i>add</i>.<br>"
            "• <b>FEXT</b> ∝ (C_m/C − L_m/L) — they <i>subtract</i>! In pure <b>Stripline</b>, C_m/C = L_m/L ⇒ <b>zero FEXT</b>! "
            "In <b>Microstrip</b>, air fringing breaks the balance ⇒ strong negative FEXT pulse.<br>"
            "• An <b>un-stitched floating guard trace</b> acts as a resonant coupling bridge and makes crosstalk WORSE!"
        ))

        self.sim = FD.PCBFDTD2D(nx=165, ny=105, ppw=20, npml=14)
        self.running = True
        self.timer = QTimer(self)
        self.timer.setInterval(18)
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        self.view = FDTDWidget(tr("Ζωντανό 2D FDTD: Διαρροή Πεδίου από Aggressor → Victim",
                                  "Live 2D FDTD: EM Field Coupling from Aggressor → Victim"), theme.ACCENT)
        self.view.set_annotations([
            (0.14, 0.22, "AGGRESSOR (Driven)", theme.ACCENT2),
            (0.14, 0.78, "VICTIM (Quiet line)", theme.ACCENT4),
        ])
        self.canvas_container.addWidget(self.view, stretch=11)

        self.canvas = MplCanvas(nrows=1, ncols=2, figsize=(10.0, 2.9))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas, stretch=11)
        self._reset_sim()

    def _reset_sim(self):
        sub = S.get_substrate(self.sub.currentIndex())
        W50 = TL.synthesize_microstrip_width(50.0, sub.h_default_mm, sub.er)
        er_eff = TL.microstrip_static(W50, sub.h_default_mm, sub.er)["er_eff"]
        g_idx = self.guard.currentIndex()
        gap_cells = int(np.clip(round(self.spacing.value() * 8), 4, 34))
        self.sim.setup("crosstalk", mode="cw", er_eff=er_eff, w_cells=8, gap_cells=gap_cells,
                       add_guard=(g_idx > 0), guard_stitched=(g_idx == 2))
        if hasattr(self, "view"):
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
        S_mm = self.spacing.value() * W50
        topo = "microstrip" if self.topo.currentIndex() == 0 else "stripline"
        guard = ("none", "floating", "stitched")[self.guard.currentIndex()]

        t_desc = (
            tr("<b>Microstrip:</b> ισχυρό FEXT (ροζ παλμός κάτω αριστερά) λόγω αέρα από πάνω.",
               "<b>Microstrip:</b> strong FEXT spike (pink curve bottom-left) because air above makes v_odd ≠ v_even.")
            if topo == "microstrip" else
            tr("<b>Stripline:</b> δες τη ροζ καμπύλη <b>FEXT = 0%</b> (τέλεια ακύρωση σε ομογενές διηλεκτρικό!).",
               "<b>Stripline:</b> watch the pink <b>FEXT curve flatten to 0%</b> (exact cancellation in homogeneous dielectric!).")
        )
        g_desc = {
            "none": tr(" <i>Χωρίς guard trace:</i> δοκίμασε S/W ≥ 3×W (κανόνας 3W) για να πέσει ο θόρυβος!",
                       " <i>No guard trace:</i> drag Spacing S/W ≥ 3×W (3W rule) to drop coupled noise!"),
            "floating": tr(" <b style='color:#ff5577'>⚠ ΑΓΕΙΩΤΟ Guard Trace:</b> ο μεσαίος χαλκός λειτουργεί σαν γέφυρα και ΧΕΙΡΟΤΕΡΕΥΕΙ το crosstalk!",
                           " <b style='color:#ff5577'>⚠ FLOATING Guard Trace:</b> the un-grounded middle strip acts as a coupling bridge and makes crosstalk WORSE!"),
            "stitched": tr(" <b style='color:#52e3a8'>✓ Via-Stitched Guard:</b> οι λευκές κουκκίδες (GND vias) εγκλωβίζουν το πεδίο και σώζουν τη Victim!",
                           " <b style='color:#52e3a8'>✓ Via-Stitched Guard:</b> white GND vias along the guard strip trap the field and shield the Victim!"),
        }[guard]
        self.set_visual_guide(t_desc + g_desc)

        xt = D.crosstalk_analysis(W50, S_mm, h, sub.er, length_mm=self.coup_len.value(),
                                  tr_ps=self.tr_ps.value(), topology=topo, guard=guard)

        ax0, ax1 = self.canvas.axes
        ax0.clear()
        ax0.plot(xt["t_ns"], xt["v_agg"] * 100.0, color=theme.TEXT_DIM, ls=":", lw=1.1, label="Aggressor (100%)")
        ax0.plot(xt["t_ns"], xt["v_next"] * 100.0, color=theme.ACCENT2, lw=2.2,
                 label=f"NEXT ({xt['next_peak_pct']:.1f}%)")
        ax0.plot(xt["t_ns"], xt["v_fext"] * 100.0, color=theme.ACCENT3, lw=2.2,
                 label=f"FEXT ({xt['fext_peak_pct']:.1f}%)")
        ax0.axhline(0, color=theme.GRID, lw=0.8)
        ax0.set_ylim(-max(18, xt["fext_peak_pct"] * 1.4), max(22, xt["next_peak_pct"] * 1.5))
        ax0.set_xlabel("t (ns)")
        ax0.set_ylabel(tr("Θόρυβος (%)", "Noise (%)"))
        ax0.set_title(tr("Χρονική Απόκριση NEXT & FEXT", "Time-Domain NEXT & FEXT"), fontsize=9.5)
        ax0.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax0, loc="upper right")

        ax1.clear()
        ax1.plot(xt["freqs_ghz"], xt["next_db"], color=theme.ACCENT2, lw=2.0, label="NEXT (dB)")
        ax1.plot(xt["freqs_ghz"], xt["fext_db"], color=theme.ACCENT3, lw=2.0, label="FEXT (dB)")
        ax1.axhline(-30.0, color=theme.GOOD, ls="--", lw=1.0, label="−30 dB Good")
        ax1.set_xlim(0.05, 15.0)
        ax1.set_ylim(-65, 0)
        ax1.set_xlabel("f (GHz)")
        ax1.set_ylabel("dB")
        ax1.set_title(tr("Σύζευξη στη Συχνότητα", "Frequency-Domain Coupling"), fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="lower right")

        ok = xt["next_peak_pct"] < 3.5 and xt["fext_peak_pct"] < 3.5
        self.set_kpis([
            ("NEXT Peak", f"{xt['next_peak_pct']:.2f}%", "good" if xt["next_peak_pct"] < 3.5 else "bad"),
            ("FEXT Peak", f"{xt['fext_peak_pct']:.2f}%", "good" if xt["fext_peak_pct"] < 3.5 else "bad"),
            ("Spacing S", f"{S.fmt_len(S_mm)} ({S_mm/h:.1f}H)", "blue"),
            ("Verdict", "PASS" if ok else "FAIL", "good" if ok else "bad"),
        ])
        badge = theme.badge_html(ok, tr("✓ Καλός διαχωρισμός (<3.5%)", "✓ Clean isolation (<3.5%)"),
                                 tr("✗ Υψηλό Crosstalk!", "✗ Excessive Crosstalk!"))
        self.readout.setText(
            f"<b>S / W:</b> {self.spacing.value():.2f}×  (S = {S.fmt_len(S_mm)}, S/h = {S_mm/h:.2f})<br>"
            f"<b>NEXT peak:</b> <b style='color:{theme.ACCENT2}'>{xt['next_peak_pct']:.2f}%</b>  ·  "
            f"<b>FEXT peak:</b> <b style='color:{theme.ACCENT3}'>{xt['fext_peak_pct']:.2f}%</b><br>"
            f"<b>Z₀e / Z₀o:</b> {xt['Z0e']:.1f} / {xt['Z0o']:.1f} Ω<br>{badge}"
        )
        self.canvas.refresh()

    def update_plot(self):
        self._update_curves()

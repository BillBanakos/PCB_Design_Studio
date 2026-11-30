"""
Ch. 3 — Differential Pair Skew, Fiber-Weave Effect & Common-Mode EMI Radiation.

Shows why a quiet differential pair turns into a screaming EMI antenna as soon as
one leg arrives late by Δt (intra-pair skew from length mismatch OR glass-weave fiber skew!):
  - Top-left: V+ and V- waveforms + Common-Mode spike V_comm = (V+ + V-)/2!
  - Top-right: Differential Signal V_diff = V+ − V- collapsing as skew grows!
  - Bottom-left: Mode conversion |Scd21(f)| = |sin(π f Δt)|
  - Bottom-right: Radiated 3 m EMI E-field (dBμV/m) vs FCC Class B limit!
"""

import numpy as np

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, check
from ..core import theme, substrates as S, discontinuities as D
from ..core.i18n import tr


class DifferentialSkewEMIPage(ModulePage):
    TITLE = ("Κεφ. 3 · Ασυμμετρία Διαφορικού Ζεύγους (Skew), Υαλούφασμα & EMI",
             "Ch. 3 · Differential Pair Skew, Fiber-Weave Effect & Common-Mode EMI")
    SUBTITLE = ("Όταν η D+ και η D− δεν φτάνουν ταυτόχρονα (skew Δt), η διαφορά φάσης μετατρέπει ένα «ήσυχο» "
                "διαφορικό σήμα σε αιχμηρό common-mode παλμό που εκπέμπει EMI πάνω από τα όρια FCC!",
                "When D+ and D− arrive out of sync by skew Δt, phase mismatch converts a quiet differential "
                "signal into sharp common-mode spikes that radiate EMI straight past FCC Class B limits!")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα (για weave skew):", "Substrate (fiber-weave skew):"),
                         S.substrate_names(), self.update_plot, index=0)
        self.bitrate = fslider(form, tr("Ρυθμός δεδομένων:", "Data rate:"), 1.0, 16.0, 5.0, 1, " Gbps", self.update_plot, 150)
        self.tr_ps = fslider(form, tr("Χρόνος ανόδου t_r:", "Rise time t_r:"), 15.0, 120.0, 35.0, 0, " ps", self.update_plot, 105)
        self.len_cm = fslider(form, tr("Μήκος ζεύγους L:", "Pair length L:"), 2.0, 25.0, 12.0, 1, " cm", self.update_plot, 115)
        self.geom_skew = fslider(form, tr("Γεωμετρική ασυμμετρία Δt:", "Geometric length skew Δt:"),
                                 0.0, 120.0, 30.0, 0, " ps", self.update_plot, 120)
        self.add_weave = check(form, tr("Πρόσθεση fiber-weave skew (υαλούφασμα FR-4!)",
                                        "Include glass-weave fiber skew (0° routing!)"), True, self.update_plot)
        self.show_eye = check(form, tr("Προβολή PRBS Eye Diagram (Πάνω δεξιά)",
                                       "Show PRBS Eye Diagram (Top-Right)"), True, self.update_plot)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Το κρυφό πρόβλημα του υαλουφάσματος (Fiber-Weave Effect):</b> Το FR-4 είναι πλεγμένο από ίνες "
            "γυαλιού (εr ≈ 6) και ρητίνη (εr ≈ 3). Αν η D+ τρέχει πάνω σε ίνα γυαλιού και η D− πάνω σε ρητίνη, "
            "ταξιδεύουν με <i>διαφορετική ταχύτητα</i> (έως 4–5 ps/cm!) ακόμα κι αν έχουν ΑΚΡΙΒΩΣ ίδιο μήκος!<br>"
            "<b>Λύση:</b> Δρομολόγηση υπό γωνία ~10° (zig-zag) ή spread-glass laminate (RO4350B / Megtron 6 / Polyimide)!",
            "<b>The Hidden Fiber-Weave Effect:</b> FR-4 is woven from glass bundles (εr ≈ 6) and resin pockets (εr ≈ 3). "
            "If D+ rides a glass bundle while D− rides resin, they travel at <i>different speeds</i> (up to 4–5 ps/cm!) "
            "even with IDENTICAL trace lengths!<br>"
            "<b>Fix:</b> Route at a ~10° diagonal offset or use spread-glass / PTFE / Polyimide laminates!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=2, figsize=(10.2, 6.4))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        weave_ps = sub.weave_skew_ps_cm * self.len_cm.value() if self.add_weave.isChecked() else 0.0
        tot_skew = self.geom_skew.value() + weave_ps

        res = D.differential_skew_emi(
            bit_rate_gbps=self.bitrate.value(), tr_ps=self.tr_ps.value(),
            skew_ps=tot_skew, trace_len_cm=self.len_cm.value()
        )
        res_zero = D.differential_skew_emi(
            bit_rate_gbps=self.bitrate.value(), tr_ps=self.tr_ps.value(),
            skew_ps=2.0, trace_len_cm=self.len_cm.value()
        )

        ax0, ax1, ax2, ax3 = self.canvas.axes
        for a in self.canvas.axes:
            a.clear()

        # Panel 0: V+, V-, and Common-Mode Spike!
        ax0.plot(res["t_ps"], res["vp"] * 1e3, color=theme.ACCENT4, lw=1.6, alpha=0.85, label="D⁺ (mV)")
        ax0.plot(res["t_ps"], res["vn"] * 1e3, color=theme.ACCENT2, lw=1.6, alpha=0.85, label="D⁻ (mV)")
        ax0.fill_between(res["t_ps"], 0, res["v_comm"] * 1e3, color=theme.DANGER, alpha=0.35)
        ax0.plot(res["t_ps"], res["v_comm"] * 1e3, color=theme.DANGER, lw=2.3,
                 label=f"Common-Mode (V⁺+V⁻)/2 ({res['cm_peak_mv']:.0f} mV!)")
        ax0.set_xlabel("t (ps)")
        ax0.set_ylabel("mV")
        ax0.set_title(tr("Γέννηση Αιχμών Common-Mode από Skew Δt", "Common-Mode Glitch Generation from Skew Δt"), fontsize=9.5)
        ax0.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax0, loc="upper right")

        # Panel 1: PRBS Differential Eye Diagram OR Single Waveform
        if self.show_eye.isChecked():
            for k_tr, trc in enumerate(res["eye_traces_mv"]):
                ax1.plot(res["eye_t_ui"], trc, color=theme.ACCENT if res["eye_pct"] > 50 else theme.DANGER,
                         lw=1.0, alpha=0.55, label=(f"V_diff Eye (Δt={tot_skew:.0f} ps)" if k_tr == 0 else None))
            ax1.axhline(0, color=theme.GRID, lw=0.8)
            ax1.set_xlim(0.0, 2.0)
            ax1.set_xlabel("Time (Unit Intervals, UI)")
            ax1.set_ylabel("V_diff (mV)")
            ax1.set_title(tr("Διάγραμμα Ματιού PRBS (Κλείσιμο από Skew!)",
                             "PRBS Differential Eye Diagram (Skew Closure!)"), fontsize=9.5)
            ax1.grid(color=theme.GRID, alpha=0.25)
            theme.legend(ax1, loc="upper right")
        else:
            ax1.plot(res_zero["t_ps"], res_zero["v_diff"] * 1e3, color=theme.GOOD, ls="--", lw=1.5,
                     label=tr("Ιδανικό (Δt ≈ 0 ps)", "Ideal (Δt ≈ 0 ps)"))
            ax1.plot(res["t_ps"], res["v_diff"] * 1e3, color=theme.ACCENT, lw=2.3,
                     label=f"V_diff (Δt = {tot_skew:.0f} ps)")
            ax1.axhline(0, color=theme.GRID, lw=0.8)
            ax1.set_xlabel("t (ps)")
            ax1.set_ylabel("V_diff (mV)")
            ax1.set_title(tr("Διαφορικό Σήμα V⁺ − V⁻ (Κλείσιμο Ματιού)",
                             "Differential Signal V⁺ − V⁻ (Eye Closure)"), fontsize=9.5)
            ax1.grid(color=theme.GRID, alpha=0.25)
            theme.legend(ax1, loc="upper right")

        # Panel 2: Mode conversion Scd21
        ax2.plot(res["freqs_ghz"], res["Scd21_db"], color=theme.ACCENT3, lw=2.2, label="|S_cd21(f)| (dB)")
        ax2.axhline(-20.0, color=theme.GOOD, ls="--", lw=1.0, label="−20 dB Spec")
        ax2.set_xlim(0.05, 10.0)
        ax2.set_ylim(-50, 2)
        ax2.set_xlabel("f (GHz)")
        ax2.set_ylabel("|S_cd21| (dB)")
        ax2.set_title(tr("Μετατροπή Διαφορικού → Common-Mode |S_cd21|",
                         "Differential-to-Common Mode Conversion |S_cd21|"), fontsize=9.5)
        ax2.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax2, loc="lower right")

        # Panel 3: 3m Radiated EMI vs FCC Class B
        ax3.plot(res["freqs_ghz"], res["E_dBuv_m"], color=theme.DANGER, lw=2.2, label="EMI @ 3m (Current skew)")
        ax3.plot(res_zero["freqs_ghz"], res_zero["E_dBuv_m"], color=theme.GOOD, lw=1.5, ls="--", label="EMI @ 3m (Matched Δt=2 ps)")
        ax3.axhline(54.0, color=theme.ACCENT2, ls="-.", lw=1.4, label="FCC Class B Limit (54 dBμV/m)")
        ax3.set_xlim(0.05, 10.0)
        ax3.set_ylim(0, 75)
        ax3.set_xlabel("f (GHz)")
        ax3.set_ylabel("E @ 3m (dBμV/m)")
        ax3.set_title(tr("Ακτινοβολούμενο EMI στα 3m vs. Όριο FCC",
                         "3m Radiated Common-Mode EMI vs. FCC Class B"), fontsize=9.5)
        ax3.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax3, loc="lower right")

        peak_emi = float(np.max(res["E_dBuv_m"]))
        badge = theme.badge_html(peak_emi < 54.0,
                                 tr("✓ Περνάει FCC Class B", "✓ Passes FCC Class B"),
                                 tr("✗ ΑΠΟΤΥΧΙΑ EMI (Υπέρβαση FCC!)", "✗ EMI FAIL (Exceeds FCC Limit!)"))
        self.readout.setText(
            f"<b>{tr('Συνολικό Skew Δt', 'Total Skew Δt')}:</b> "
            f"<span style='color:{theme.ACCENT2}'>{tot_skew:.1f} ps</span> "
            f"(geom {self.geom_skew.value():.0f} + weave {weave_ps:.1f} ps)<br>"
            f"<b>{tr('Αιχμή Common-Mode', 'Common-Mode Peak')}:</b> <b style='color:{theme.DANGER}'>{res['cm_peak_mv']:.0f} mV</b><br>"
            f"<b>{tr('Άνοιγμα Ματιού', 'Timing Margin Left')}:</b> {res['eye_pct']:.0f}% of UI ({res['ui_ps']:.0f} ps)<br>"
            f"{badge}"
        )
        self.canvas.refresh()

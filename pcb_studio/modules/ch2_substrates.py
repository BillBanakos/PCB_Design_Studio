"""
Ch. 2 — RF & High-Speed Substrate Showdown.

Compare FR-4, Isola FR-408HR, Megtron 6, Rogers RO4350B, RO4003C, RT/duroid 5880,
RO3010, Polyimide Flex, and Alumina head-to-head up to 40 GHz:
  - Total insertion loss S21 (dB) across frequency
  - Conductor vs. Dielectric loss breakdown at target frequency
  - 50 Ω trace width footprint & dispersion ε_eff(f)
  - Real high-speed bit pulse / eye rounding after propagating L cm!
"""

import numpy as np

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider
from ..core import theme, substrates as S, transmission_lines as TL
from ..core.i18n import tr


class SubstrateShowdownPage(ModulePage):
    TITLE = ("Κεφ. 2 · Σύγκριση Υποστρωμάτων RF PCB (FR-4 vs. Rogers vs. Alumina)",
             "Ch. 2 · RF & High-Speed Substrate Showdown (FR-4 vs. Rogers vs. Alumina)")
    SUBTITLE = ("Δείτε στην πράξη γιατί το FR-4 «σκοτώνει» σήματα 10–24 GHz, πώς αλλάζει το πλάτος 50 Ω, "
                "και πώς στρογγυλεύει ένας παλμός 10 Gbps μετά από 10 cm σε κάθε υλικό.",
                "See why FR-4 kills 10–24 GHz signals, how 50 Ω trace width scales across laminates, "
                "and how a high-speed pulse degrades after traveling L cm on each substrate.")

    def build_controls(self, form):
        names = [s.name for s in S.SUBSTRATES]
        self.s1 = combo(form, tr("Υπόστρωμα 1 (Τυπικό):", "Substrate 1 (Baseline):"), names, self.update_plot, index=0)
        self.s2 = combo(form, tr("Υπόστρωμα 2 (High-Speed):", "Substrate 2 (High-Speed):"), names, self.update_plot, index=1)
        self.s3 = combo(form, tr("Υπόστρωμα 3 (RF):", "Substrate 3 (RF):"), names, self.update_plot, index=3)
        self.s4 = combo(form, tr("Υπόστρωμα 4 (mmWave/High-εr):", "Substrate 4 (mmWave/High-εr):"), names, self.update_plot, index=5)

        self.len_cm = fslider(form, tr("Μήκος γραμμής L:", "Trace length L:"), 2.0, 25.0, 10.0, 1, " cm", self.update_plot, 115)
        self.f_eval = fslider(form, tr("Συχνότητα ελέγχου:", "Evaluation frequency:"), 1.0, 35.0, 10.0, 1, " GHz", self.update_plot, 170)
        self.bitrate = fslider(form, tr("Ρυθμός παλμού (Bit rate):", "Pulse bit rate:"), 2.0, 28.0, 12.0, 1, " Gbps", self.update_plot, 130)
        self.eye_mode = combo(form, tr("Προβολή χρόνου (Κάτω δεξιά):", "Time-domain plot (Bottom-Right):"),
                              [tr("Διάγραμμα Ματιού (PRBS Eye: #1 vs #3)", "PRBS Eye Diagram (Sub #1 vs Sub #3!)"),
                               tr("Μονός παλμός bit (όλα τα 4)", "Single Bit Pulse (all 4 laminates)")],
                              self.update_plot, index=0,
                              tooltips=[
                                  tr("Επικάλυψη τυχαίων bits (PRBS) — όσο πιο «ανοιχτό» το μάτι, τόσο καθαρότερα διαβάζει ο δέκτης!",
                                     "Overlaid random bit stream (PRBS) — a wide open eye means error-free reception; a closed eye means bit errors!"),
                                  tr("Συγκρίνει πώς στρογγυλεύει ένα μονό ψηφιακό bit και στα 4 υλικά ταυτόχρονα.",
                                     "Compares how a single crisp square bit rounds off across all 4 laminates simultaneously."),
                              ])
        self.rough = combo(form, tr("Τραχύτητα χαλκού Rq:", "Copper roughness Rq:"),
                           [r[0] for r in S.COPPER_ROUGHNESS], self.update_plot, index=2)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Κανόνας επιλογής υποστρώματος:</b><br>"
            "• <b>Απώλειες χαλκού α_c ∝ √f</b> (κυριαρχούν κάτω από ~2–3 GHz).<br>"
            "• <b>Διηλεκτρικές απώλειες α_d ∝ f · tanδ</b> (εκτοξεύονται γραμμικά με τη συχνότητα!).<br>"
            "Γι' αυτό στο FR-4 (tanδ=0.020) στα 10 GHz το διηλεκτρικό «τρώει» >75% της ισχύος, ενώ στο "
            "Rogers RT/duroid 5880 (tanδ=0.0009) το σήμα φτάνει σχεδόν ανέπαφο!",
            "<b>Substrate selection physics:</b><br>"
            "• <b>Conductor loss α_c ∝ √f</b> dominates at lower frequencies.<br>"
            "• <b>Dielectric loss α_d ∝ f · tanδ</b> grows linearly with frequency!<br>"
            "That's why FR-4 (tanδ=0.020) eats >75% of signal power at 10 GHz, whereas Rogers RT/duroid 5880 "
            "(tanδ=0.0009) keeps the RF wave and high-speed eye wide open!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=2, figsize=(10.2, 6.4))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        subs = [S.get_substrate(w.currentIndex()) for w in (self.s1, self.s2, self.s3, self.s4)]
        cols = [theme.DANGER, theme.ACCENT2, theme.ACCENT, theme.ACCENT4]
        L_cm = self.len_cm.value()
        f_eval_ghz = self.f_eval.value()
        br = self.bitrate.value()
        rq = S.COPPER_ROUGHNESS[self.rough.currentIndex()][1]
        freqs_ghz = np.linspace(0.2, 40.0, 220)
        freqs_hz = freqs_ghz * 1e9

        ax0, ax1, ax2, ax3 = self.canvas.axes
        for a in self.canvas.axes:
            a.clear()

        ac_vals, ad_vals, labels_short, w50_vals = [], [], [], []
        summary_lines = []

        for sub, col in zip(subs, cols):
            h = sub.h_default_mm
            W50 = TL.synthesize_microstrip_width(50.0, h, sub.er)
            ms = TL.microstrip_dispersive(W50, h, sub.er, freqs_hz, tand=sub.tand, rq_um=rq)
            s21_db = -ms["alpha_tot_dB_cm"] * L_cm
            ax0.plot(freqs_ghz, s21_db, color=col, lw=2.1, label=sub.name.split(" (")[0])

            # At evaluation frequency
            ms_e = TL.microstrip_dispersive(W50, h, sub.er, f_eval_ghz * 1e9, tand=sub.tand, rq_um=rq)
            ac_e = float(ms_e["alpha_c_dB_cm"]) * L_cm
            ad_e = float(ms_e["alpha_d_dB_cm"]) * L_cm
            ac_vals.append(ac_e)
            ad_vals.append(ad_e)
            w50_vals.append(W50)
            short = sub.name.replace("Rogers ", "").replace("Panasonic ", "").replace("Isola ", "").split(" (")[0]
            labels_short.append(short)

            # Dispersion ε_eff(f)
            ax2.plot(freqs_ghz, ms["er_eff"], color=col, lw=2.0, label=f"{short} (W₅₀={W50:.2f} mm)")

            # Single pulse propagation distortion (used if Single Pulse mode selected)
            if self.eye_mode.currentIndex() == 1:
                t_ns, v_in, v_out, s21_nyq = TL.propagate_pulse_pcb(
                    L_cm, W50, h, sub.er, sub.tand, rq_um=rq, bit_rate_gbps=br, tr_ps=max(12.0, 220.0 / br)
                )
                ax3.plot(t_ns, v_out, color=col, lw=2.0, label=f"{short} ({s21_nyq:.1f} dB @ Nyq)")
            summary_lines.append(
                f"<span style='color:{col}'><b>● {short}:</b></span> "
                f"W₅₀={W50:.2f} mm (h={h:.2f}), S₂₁@{f_eval_ghz:.0f}G={-(ac_e+ad_e):.1f} dB"
            )

        # Panel 0: S21 vs Frequency
        ax0.axvline(f_eval_ghz, color=theme.TEXT_DIM, ls=":", lw=1.0)
        ax0.axhline(-3.0, color=theme.TEXT_DIM, ls="--", lw=0.9, label="−3 dB (50% power)")
        ax0.set_xlim(0, 40)
        ax0.set_ylim(-35, 1)
        ax0.set_xlabel("f (GHz)")
        ax0.set_ylabel("S₂₁ (dB)")
        ax0.set_title(tr(f"Απώλεια Διέλευσης S₂₁ για L = {L_cm:.1f} cm",
                         f"Insertion Loss S₂₁ for L = {L_cm:.1f} cm"), fontsize=9.5)
        ax0.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax0, loc="lower left")

        # Panel 1: Stacked Bar — Conductor vs Dielectric Loss at f_eval
        idx = np.arange(len(subs))
        ax1.bar(idx, ac_vals, color=theme.COPPER, label=tr("Χαλκός (α_c + τραχύτητα)", "Conductor (α_c + Rq)"))
        ax1.bar(idx, ad_vals, bottom=ac_vals, color=theme.ACCENT3, label=tr("Διηλεκτρικό (α_d · tanδ)", "Dielectric (α_d · tanδ)"))
        ax1.set_xticks(idx)
        ax1.set_xticklabels(labels_short, fontsize=8, rotation=10)
        ax1.set_ylabel(tr("Απώλεια (dB)", "Loss (dB)"))
        ax1.set_title(tr(f"Ανάλυση Απωλειών στα {f_eval_ghz:.1f} GHz",
                         f"Loss Breakdown at {f_eval_ghz:.1f} GHz"), fontsize=9.5)
        ax1.grid(axis="y", color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right")

        # Panel 2: Dispersion ε_eff(f)
        ax2.set_xlim(0, 40)
        ax2.set_xlabel("f (GHz)")
        ax2.set_ylabel("ε_eff(f)")
        ax2.set_title(tr("Διασπορά ε_eff(f) & Πλάτος 50 Ω", "Dispersion ε_eff(f) & 50 Ω Width"), fontsize=9.5)
        ax2.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax2, loc="best")

        # Panel 3: True Multi-Bit PRBS Eye Diagram OR Single Bit Pulse
        if self.eye_mode.currentIndex() == 0:
            self.set_visual_guide(tr(
                f"<b>Σύγκριση Υποστρωμάτων + Διάγραμμα Ματιού (PRBS):</b> Κάτω δεξιά βλέπεις το <b>κόκκινο ({labels_short[0]}) vs κυανό ({labels_short[2]})</b> "
                "μάτι δεδομένων — όσο πιο <b>ανοιχτό το κέντρο</b>, τόσο λιγότερα σφάλματα bit (BER)!",
                f"<b>Laminate Showdown + PRBS Eye Diagram:</b> Bottom-Right overlays <b>red ({labels_short[0]}) vs cyan ({labels_short[2]})</b> "
                "data eyes — a <b>wide open center</b> means clean error-free bits, while a squashed eye means bit errors!"
            ))
            # Overlay Eye of Substrate #1 (FR-4 red) vs Substrate #3 (RF Rogers cyan!)
            for idx_s, col_e in ((0, theme.DANGER), (2, theme.ACCENT)):
                sub_e = subs[idx_s]
                h_e = sub_e.h_default_mm
                W_e = TL.synthesize_microstrip_width(50.0, h_e, sub_e.er)
                t_ui, traces, eye_h, _ = TL.generate_eye_diagram_pcb(
                    L_cm, W_e, h_e, sub_e.er, sub_e.tand, rq_um=rq, bit_rate_gbps=br
                )
                short_e = labels_short[idx_s]
                for k_tr, trc in enumerate(traces):
                    ax3.plot(t_ui, trc, color=col_e, lw=0.95, alpha=0.45,
                             label=(f"{short_e} (Eye {eye_h:.0f}%)" if k_tr == 0 else None))
            ax3.set_xlim(0.0, 2.0)
            ax3.set_ylim(-0.15, 1.15)
            ax3.set_xlabel("Time (Unit Intervals, UI)")
            ax3.set_ylabel("V_out / V_in")
            ax3.set_title(tr(f"Διάγραμμα Ματιού PRBS @ {br:.0f} Gbps ({L_cm:.0f} cm): #1 vs #3",
                             f"PRBS Eye Diagram @ {br:.0f} Gbps ({L_cm:.0f} cm): #1 vs #3"), fontsize=9.5)
            ax3.grid(color=theme.GRID, alpha=0.25)
            theme.legend(ax3, loc="upper right")
        else:
            self.set_visual_guide(tr(
                "<b>Σύγκριση Υποστρωμάτων + Μονός Παλμός Bit:</b> Κάτω δεξιά η λευκή διακεκομμένη είναι το ιδανικό bit στην είσοδο — "
                "δες πόσο «στρογγυλεύει» και χαμηλώνει σε κάθε υλικό μετά από L cm!",
                "<b>Laminate Showdown + Single Bit Pulse:</b> Bottom-Right shows the ideal white dashed input bit — "
                "compare how much each laminate rounds off and shrinks the pulse after L cm!"
            ))
            ax3.plot(t_ns, v_in, color="#ffffff", lw=1.2, ls="--", alpha=0.65, label=tr("Είσοδος (ιδανικός παλμός)", "Input (ideal bit)"))
            ax3.set_xlabel("t (ns)")
            ax3.set_ylabel("V_out / V_in")
            ax3.set_ylim(-0.08, 1.18)
            ax3.set_title(tr(f"Παραμόρφωση Παλμού {br:.0f} Gbps μετά από {L_cm:.0f} cm",
                             f"{br:.0f} Gbps Bit Pulse Distortion after {L_cm:.0f} cm"), fontsize=9.5)
            ax3.grid(color=theme.GRID, alpha=0.25)
            theme.legend(ax3, loc="upper right")

        self.readout.setText("<br>".join(summary_lines))
        self.canvas.refresh()

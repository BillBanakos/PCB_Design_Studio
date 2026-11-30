"""
Ch. 3 — Impedance Mismatch, Width Steps & TDR Detective.

Students build a realistic 3-section PCB trace + lumped parasitic discontinuity
(e.g. wide SMT pad capacitance, BGA neck-down high-Z trace, missing GND inductance,
or wrong trace width) and watch:
  - Top: Scaled physical PCB copper geometry
  - Middle: Synthetic TDR Oscilloscope Z(x) — showing how capacitive dips go DOWN,
    inductive spikes go UP, and rise time tr sets spatial resolution!
  - Bottom: Broadband Return Loss |S11| & Insertion Loss |S21|
"""

import numpy as np
from matplotlib.patches import Rectangle

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider
from ..core import theme, substrates as S, transmission_lines as TL, wave_1d as W1, guides
from ..core.i18n import tr

PRESETS = [
    ("neck", "Στένεμα BGA (Neck-down: Z₂ = 78 Ω)", "BGA Neck-down (High-Z: Z₂ = 78 Ω)", 78.0, 18.0, 0.0, 0.0, 50.0),
    ("wide", "Πολύ φαρδιά γραμμή (Low-Z: Z₂ = 30 Ω)", "Too-wide trace (Low-Z: Z₂ = 30 Ω)", 30.0, 22.0, 0.0, 0.0, 50.0),
    ("pad", "Μεγάλο SMD Pad (Χωρητική βύθιση C = 0.8 pF)", "Oversized SMD Pad (Capacitive dip C = 0.8 pF)", 50.0, 10.0, 0.8, 0.0, 50.0),
    ("bond", "Μακρύ lead / Επαγωγική ασυνέχεια (L = 2.0 nH)", "Long lead / Inductive bump (L = 2.0 nH)", 50.0, 10.0, 0.0, 2.0, 50.0),
    ("open", "Ανοιχτό άκρο (Χωρίς τερματισμό R_L = ∞)", "Unterminated Open Load (R_L = ∞)", 50.0, 15.0, 0.0, 0.0, 1e6),
    ("custom", "Ελεύθερη ρύθμιση", "Custom parameters", None, None, None, None, None),
]


class TDRMismatchPage(ModulePage):
    TITLE = ("Κεφ. 3 · Ασυνέχεια Εμπέδησης, Βήματα Πλάτους & Παλμογράφος TDR",
             "Ch. 3 · Impedance Mismatch, Width Steps & TDR Detective")
    SUBTITLE = ("Μάθετε να «διαβάζετε» μια πλακέτα PCB όπως το TDR ενός εργαστηρίου: "
                "χωρητικό pad ⇒ βύθιση κάτω από 50 Ω, επαγωγικό via/στένεμα ⇒ αιχμή πάνω από 50 Ω!",
                "Read a PCB trace like a lab TDR oscilloscope: excess pad capacitance dips BELOW 50 Ω, "
                "narrow trace or series inductance spikes ABOVE 50 Ω, and rise time t_r sets your spatial radar!")

    def build_controls(self, form):
        self.preset = combo(form, tr("Σενάριο βλάβης:", "Fault scenario:"),
                            [tr(a, b) for _, a, b, *_ in PRESETS], self._apply_preset, index=2,
                            tooltips=[tr(*guides.TDR_PRESET_GUIDES[k]) if k in guides.TDR_PRESET_GUIDES
                                      else tr("Ρύθμισε ελεύθερα Z₂, C_pad, L_series και Z_L.", "Freely customize Z₂, C_pad, L_series, and Z_L.")
                                      for k, *_ in PRESETS])
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self.update_plot, index=3)
        self.z2 = fslider(form, tr("Εμπέδηση μεσαίου τμήματος Z₂:", "Middle section Z₂:"),
                          18.0, 120.0, 50.0, 1, " Ω", self.update_plot, 102)
        self.l2 = fslider(form, tr("Μήκος τμήματος L₂:", "Middle section length L₂:"),
                          2.0, 45.0, 10.0, 1, " mm", self.update_plot, 86)
        self.cpad = fslider(form, tr("Παρασιτικό C_pad:", "Parasitic C_pad:"),
                            0.0, 2.5, 0.80, 2, " pF", self.update_plot, 125)
        self.lind = fslider(form, tr("Παρασιτική L_series:", "Parasitic L_series:"),
                            0.0, 5.0, 0.00, 2, " nH", self.update_plot, 125)
        self.tr_ps = fslider(form, tr("Χρόνος ανόδου TDR t_r:", "TDR edge rise time t_r:"),
                             15.0, 400.0, 45.0, 0, " ps", self.update_plot, 154)
        self.zload = combo(form, tr("Τερματισμός άκρου Z_L:", "End termination Z_L:"),
                           ["50 Ω (Matched)", "25 Ω (Low)", "100 Ω (High)", "Open (∞)", "Short (0 Ω)"],
                           self.update_plot, index=0)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Χωρική διακριτική ικανότητα TDR:</b> Δx ≈ <b>0.5 · v_p · t_r</b>! "
            "Δοκιμάστε να αυξήσετε το t_r από 35 ps σε 300 ps: μια μικρή ασυνέχεια (pad 0.8 pF ή 5 mm neck-down) "
            "<i>εξαφανίζεται</i> γιατί το αργό μέτωπο δεν τη «βλέπει»! Γι' αυτό τα αργά σήματα συγχωρούν λάθη που "
            "σκοτώνουν τα 10+ Gbps!",
            "<b>TDR Spatial Resolution:</b> Δx ≈ <b>0.5 · v_p · t_r</b>! "
            "Drag rise time t_r from 35 ps to 300 ps and watch small discontinuities (0.8 pF pad or 5 mm neck-down) "
            "virtually vanish — visually proving why slow edges forgive layout flaws that destroy 10+ Gbps links!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=3, ncols=1, figsize=(9.6, 6.6))
        gs = self.canvas.fig.add_gridspec(3, 1, height_ratios=[0.75, 1.35, 1.0], hspace=0.40)
        for i in range(3):
            self.canvas.axes[i].set_subplotspec(gs[i, 0])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def _apply_preset(self):
        _, _, _, z2, l2, cp, li, zl = PRESETS[self.preset.currentIndex()]
        if z2 is None:
            return
        self.z2.setValue(z2)
        self.l2.setValue(l2)
        self.cpad.setValue(cp)
        self.lind.setValue(li)
        self.zload.setCurrentIndex(3 if zl > 1e4 else 0)
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        pkey = PRESETS[self.preset.currentIndex()][0]
        if pkey in guides.TDR_PRESET_GUIDES:
            self.set_visual_guide(tr(*guides.TDR_PRESET_GUIDES[pkey]))
        else:
            self.set_visual_guide(guides.page_guide("TDRMismatchPage"))
        sub = S.get_substrate(self.sub.currentIndex())
        h = sub.h_default_mm
        W50 = TL.synthesize_microstrip_width(50.0, h, sub.er)
        W2 = TL.synthesize_microstrip_width(self.z2.value(), h, sub.er)
        er50 = TL.microstrip_static(W50, h, sub.er)["er_eff"]
        er2 = TL.microstrip_static(W2, h, sub.er)["er_eff"]
        L1 = 28.0
        L2 = self.l2.value()
        L3 = 32.0
        L_tot = L1 + L2 + L3

        zl_vals = [50.0, 25.0, 100.0, np.inf, 0.0]
        ZL = zl_vals[self.zload.currentIndex()]

        sections = [
            {"kind": "line", "Z0": 50.0, "len_mm": L1, "er_eff": er50},
        ]
        if self.cpad.value() > 1e-4:
            sections.append({"kind": "shunt_C", "C_pF": self.cpad.value()})
        if self.lind.value() > 1e-4:
            sections.append({"kind": "series_L", "L_nH": self.lind.value()})
        sections.append({"kind": "line", "Z0": self.z2.value(), "len_mm": L2, "er_eff": er2})
        sections.append({"kind": "line", "Z0": 50.0, "len_mm": L3, "er_eff": er50})

        _, dist_mm, _, Z_tdr, freqs_ghz, S11, S21 = W1.compute_tdr(
            sections, Zref=50.0, tr_ps=self.tr_ps.value(), er_ref=er50, fmax_ghz=35.0, ZL=ZL
        )
        self._last_s2p = (freqs_ghz[1:] * 1e9, S11[1:], S21[1:], f"TDR Mismatch Line Z2={self.z2.value():.0f} Ohm")

        # ---- Panel 0: Top-down PCB Trace Geometry ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        ax0.add_patch(Rectangle((0, -W50 / 2), L1, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
        ax0.add_patch(Rectangle((L1, -W2 / 2), L2, W2, fc=theme.ACCENT2, ec="#fff2cc", lw=1.0))
        ax0.add_patch(Rectangle((L1 + L2, -W50 / 2), L3, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
        if self.cpad.value() > 0.05:
            pad_w = W50 * (1.2 + 0.7 * self.cpad.value())
            ax0.add_patch(Rectangle((L1 - 1.4, -pad_w / 2), 2.8, pad_w, fc=theme.ACCENT4, ec="#ffffff", lw=1.0, alpha=0.85))
        if self.lind.value() > 0.05:
            ax0.plot([L1 - 1.5, L1 + 1.5], [0, 0], color=theme.DANGER, lw=4.0)
        ax0.set_xlim(0, L_tot + 8)
        ymax = max(W50, W2, 1.5) * 1.6
        ax0.set_ylim(-ymax, ymax)
        ax0.set_yticks([])
        ax0.set_title(tr(f"Κάτοψη Γραμμής PCB (50 Ω: W={W50:.2f} mm → Z₂={self.z2.value():.0f} Ω: W={W2:.2f} mm)",
                         f"Top-Down PCB Trace Layout (50 Ω: W={W50:.2f} mm → Z₂={self.z2.value():.0f} Ω: W={W2:.2f} mm)"),
                      fontsize=9.5)

        # ---- Panel 1: TDR Impedance Profile Z(x) ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        m = (dist_mm >= 0) & (dist_mm <= L_tot + 18)
        ax1.axhline(50.0, color=theme.GOOD, ls="--", lw=1.1, label="50 Ω Target")
        ax1.axhspan(45.0, 55.0, color=theme.GOOD, alpha=0.08, label="±10% Spec (45–55 Ω)")
        ax1.axvline(L1, color=theme.TEXT_DIM, ls=":", lw=0.9)
        ax1.axvline(L1 + L2, color=theme.TEXT_DIM, ls=":", lw=0.9)
        ax1.plot(dist_mm[m], np.clip(Z_tdr[m], 0, 180), color=theme.ACCENT, lw=2.3, label="TDR Z(x)")
        ax1.set_xlim(0, L_tot + 18)
        ax1.set_ylim(10, 145)
        ax1.set_xlabel(tr("Απόσταση κατά τη γραμμή x (mm)", "Distance along trace x (mm)"))
        ax1.set_ylabel("TDR Z (Ω)")
        ax1.set_title(tr("Παλμογράφος TDR (Time-Domain Reflectometry)", "TDR Oscilloscope Impedance Profile"), fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right")

        # ---- Panel 2: S11 & S21 ----
        ax2 = self.canvas.axes[2]
        ax2.clear()
        mf = freqs_ghz <= 25.0
        ax2.plot(freqs_ghz[mf], 20 * np.log10(np.maximum(np.abs(S11[mf]), 1e-4)),
                 color=theme.ACCENT3, lw=2.0, label="|S₁₁| (Return Loss)")
        ax2.plot(freqs_ghz[mf], 20 * np.log10(np.maximum(np.abs(S21[mf]), 1e-4)),
                 color=theme.ACCENT4, lw=2.0, label="|S₂₁| (Insertion Loss)")
        ax2.axhline(-15.0, color=theme.ACCENT2, ls=":", lw=0.9)
        ax2.set_xlim(0, 25.0)
        ax2.set_ylim(-40, 2)
        ax2.set_xlabel("f (GHz)")
        ax2.set_ylabel("dB")
        ax2.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax2, loc="lower left")

        # Resolution & peak deviation inside trace
        vp = S.C0 / np.sqrt(er50)
        res_mm = 0.5 * vp * (self.tr_ps.value() * 1e-12) * 1e3
        m_mid = (dist_mm >= L1 - 8) & (dist_mm <= L1 + L2 + 8)
        z_min = float(np.min(Z_tdr[m_mid]))
        z_max = float(np.max(Z_tdr[m_mid]))
        max_s11 = 20 * np.log10(max(float(np.max(np.abs(S11[freqs_ghz <= 15]))), 1e-4))
        ok_tdr = (z_min >= 45.0) and (z_max <= 55.0)
        self.set_kpis([
            ("TDR Min", f"{z_min:.1f} Ω", "good" if z_min >= 45 else "bad"),
            ("TDR Max", f"{z_max:.1f} Ω", "good" if z_max <= 55 else "bad"),
            ("Δx Radar", S.fmt_len(res_mm), "blue"),
            ("Max |S₁₁|", f"{max_s11:.1f} dB", "good" if max_s11 < -15 else "warn"),
        ])
        self.readout.setText(
            f"<b>{tr('Διακριτική ικανότητα TDR Δx', 'TDR Spatial Resolution Δx')}:</b> "
            f"<span style='color:{theme.ACCENT}'>{S.fmt_len(res_mm)}</span><br>"
            f"<b>{tr('Εύρος Z στην ασυνέχεια', 'Discontinuity Z range')}:</b> "
            f"<b style='color:{theme.ACCENT4}'>{z_min:.1f} Ω</b> … <b style='color:{theme.DANGER}'>{z_max:.1f} Ω</b><br>"
            f"<b>{tr('Μέγιστο |S₁₁| (≤15 GHz)', 'Max |S₁₁| (≤15 GHz)')}:</b> {max_s11:.1f} dB"
        )
        self.canvas.refresh()

    def export_s2p_data(self):
        return getattr(self, "_last_s2p", None)

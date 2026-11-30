"""
Ch. 3 — SMA / Edge-Launch Connector Discontinuity & Layer-2 Ground Void Cutout Lab.

Demonstrates one of the highest-impact real-world RF PCB techniques:
  - On a thin 4-layer RF stackup (h₁ ≈ 0.20 mm), a 50 Ω trace is ~0.42 mm wide,
    but an edge-launch SMA center pin pad is ~1.4 mm wide!
  - Without a Layer-2 GND void cutout beneath the pad, Z_pad crashes to ~22 Ω
    (huge capacitive dip on TDR and bad S₁₁ above 8 GHz!).
  - Cutting a Layer-2 GND void drops the reference down to Layer-3 GND (h₂),
    raising Z_pad right back to 50 Ω, flattening TDR, and achieving |S₁₁| < −25 dB up to 25 GHz!
"""

import numpy as np
from matplotlib.patches import Rectangle, Polygon, Circle

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button
from ..core import theme, substrates as S, transmission_lines as TL, wave_1d as W1
from ..core.i18n import tr


class SMALaunchPage(ModulePage):
    TITLE = ("Κεφ. 3 · Μετάβαση SMA Connector & Κόψιμο GND Void (Layer 2)",
             "Ch. 3 · SMA Connector Launch Discontinuity & Layer-2 GND Void Cutout")
    SUBTITLE = ("Ένα φαρδύ pad SMA (1.4 mm) πάνω σε λεπτό prepreg (0.2 mm) πέφτει στα ~22 Ω! "
                "Ανοίξτε το κενό (void) στο Layer-2 GND κάτω από το pad για να ισιώσετε το TDR στα 50 Ω έως 25 GHz!",
                "An oversized SMA center pad (1.4 mm) over thin prepreg (0.2 mm) plunges to ~22 Ω! "
                "Open a Layer-2 GND reference void beneath the pad to flatten TDR right back to 50 Ω up to 25 GHz!")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα RF:", "RF Laminate:"), S.substrate_names(), self.update_plot, index=3)
        self.h1 = fslider(form, tr("Ύψος L1→L2 prepreg h₁:", "L1→L2 prepreg height h₁:"),
                          0.10, 0.50, 0.20, 2, " mm", self.update_plot, 80)
        self.h2 = fslider(form, tr("Ύψος L1→L3 deep GND h₂:", "L1→L3 deep GND height h₂:"),
                          0.40, 1.50, 0.72, 2, " mm", self.update_plot, 110)
        self.pad_w = fslider(form, tr("Πλάτος SMA pin pad:", "SMA center pad width:"),
                             0.70, 2.20, 1.40, 2, " mm", self.update_plot, 150)
        self.pad_l = fslider(form, tr("Μήκος SMA pin pad:", "SMA center pad length:"),
                             1.20, 4.50, 2.80, 2, " mm", self.update_plot, 132)
        self.void_pct = fslider(form, tr("Άνοιγμα Layer-2 GND Void:", "Layer-2 GND Void Cutout:"),
                                0.0, 100.0, 0.0, 0, "%", self.update_plot, 100)
        self.taper_l = fslider(form, tr("Μήκος κωνικής μετάβασης (taper):", "Copper taper length:"),
                               0.0, 3.0, 0.3, 2, " mm", self.update_plot, 120)
        self.via_gap = fslider(form, tr("Απόσταση πλευρικών GND vias:", "Launch GND via spacing:"),
                               0.5, 4.0, 2.2, 1, " mm", self.update_plot, 70)

        button(form, tr("✗ ΚΑΚΟ Launch (0% Void — χωρητική βύθιση!)", "✗ Load BAD Launch (0% Void — deep dip!)"),
               self._load_bad, danger=True)
        button(form, tr("✓ ΚΑΛΟ RF Launch (100% Void + Taper + Vias)", "✓ Load GOOD RF Launch (100% Void + Taper + Vias)"),
               self._load_good)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Γιατί αποτυγχάνουν τα περισσότερα 10–24 GHz RF PCBs στο SMA;</b><br>"
            "Το πιν του SMA έχει πλάτος ~1.3–1.6 mm. Σε 4-layer πλακέτα με λεπτό prepreg 0.2 mm, αυτό το pad έχει "
            "τεράστια χωρητικότητα προς το Layer-2 GND (<b>Z_pad ≈ 22 Ω</b>!). Αφαιρώντας τον χαλκό του Layer-2 ακριβώς "
            "κάτω από το pad (<b>Reference Plane Cutout / Void</b>), το πεδίο κατεβαίνει στο Layer-3 GND (h₂ ≈ 0.7 mm), "
            "όπου το pad των 1.4 mm γίνεται ΑΚΡΙΒΩΣ <b>50 Ω</b>!",
            "<b>Why most 10–24 GHz RF boards fail right at the SMA connector:</b><br>"
            "An SMA center pin needs a ~1.4 mm pad. Over thin 0.2 mm 4-layer prepreg, that pad creates huge shunt "
            "capacitance to L2 GND (<b>Z_pad ≈ 22 Ω</b>!). Cutting a <b>Layer-2 GND Reference Void</b> directly under "
            "the pad drops the return reference to L3 GND (h₂ ≈ 0.7 mm), where a 1.4 mm pad naturally equals <b>50 Ω</b>!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=2, figsize=(10.4, 6.4))
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def _load_bad(self):
        self.void_pct.setValue(0.0)
        self.taper_l.setValue(0.0)
        self.via_gap.setValue(3.2)
        self.update_plot()

    def _load_good(self):
        self.void_pct.setValue(100.0)
        self.taper_l.setValue(1.4)
        self.via_gap.setValue(0.7)
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        h1 = self.h1.value()
        h2 = max(self.h2.value(), h1 + 0.15)
        W50 = TL.synthesize_microstrip_width(50.0, h1, sub.er)
        er50 = TL.microstrip_static(W50, h1, sub.er)["er_eff"]

        pw = self.pad_w.value()
        pl = self.pad_l.value()
        vf = self.void_pct.value() / 100.0
        tl = self.taper_l.value()
        vg = self.via_gap.value()

        # Effective dielectric height beneath SMA pad blends smoothly from h1 (no void) -> h2 (100% L2 void!)
        h_pad_eff = h1 + vf * (h2 - h1)
        st_pad = TL.microstrip_static(pw, h_pad_eff, sub.er)
        Z_pad = st_pad["Z0"]
        er_pad = st_pad["er_eff"]
        if vf < 0.15:
            self.set_visual_guide(tr(
                f"<b>Χωρίς Layer-2 GND Void ({self.void_pct.value():.0f}%):</b> Πάνω δεξιά τα <b>κόκκινα βέλη E</b> χτυπούν το κοντινό L2 GND ⇒ "
                f"το pad πέφτει στα <b>{Z_pad:.0f} Ω</b> (βαθιά βύθιση TDR κάτω αριστερά!). Σύρε το Void προς 100%!",
                f"<b>No Layer-2 GND Void ({self.void_pct.value():.0f}%):</b> Top-Right <b>red E-arrows</b> hit the close L2 GND plane ⇒ "
                f"pad drops to <b>{Z_pad:.0f} Ω</b> (deep TDR dip bottom-left!). Drag L2 GND Void toward 100%!"
            ))
        elif vf < 0.75:
            self.set_visual_guide(tr(
                f"<b>Μερικό L2 Void ({self.void_pct.value():.0f}%):</b> Μερικά κυανό βέλη κατεβαίνουν στο βαθύτερο L3 GND ⇒ "
                f"το Z_pad ανεβαίνει στα <b>{Z_pad:.0f} Ω</b> και η βύθιση TDR αρχίζει να ισιώνει!",
                f"<b>Partial L2 Void ({self.void_pct.value():.0f}%):</b> Cyan E-arrows drop down to deeper L3 GND ⇒ "
                f"Z_pad rises to <b>{Z_pad:.0f} Ω</b> and the capacitive TDR dip starts flattening out!"
            ))
        else:
            self.set_visual_guide(tr(
                f"<b>Ανοιχτό L2 GND Void ({self.void_pct.value():.0f}%):</b> Όλα τα <b>κυανό βέλη E</b> κατεβαίνουν στο L3 GND ⇒ "
                f"το φαρδύ pad φτάνει <b>{Z_pad:.0f} Ω</b> (επίπεδο TDR & χαμηλό |S₁₁| έως 25 GHz)!",
                f"<b>Open L2 GND Void ({self.void_pct.value():.0f}%):</b> All <b>cyan E-arrows</b> drop cleanly to L3 GND ⇒ "
                f"the wide SMA pad hits <b>{Z_pad:.0f} Ω</b> (flat TDR & low |S₁₁| up to 25 GHz)!"
            ))

        # Step discontinuity capacitance reduced by smooth copper taper; launch loop inductance rises with via_gap
        C_step_pF = max(0.01, 0.16 * max(pw / max(W50, 0.1) - 1.0, 0.0) * (1.0 - 0.65 * min(tl / 1.5, 1.0)) * (1.0 - 0.5 * vf))
        L_launch_nH = 0.08 + 0.14 * max(vg - 0.5, 0.0)

        # Build physical ABCD cascade: SMA coax -> launch L -> SMA Pad -> Taper -> 50 Ω microstrip
        sections = [
            {"kind": "line", "Z0": 50.0, "len_mm": 12.0, "er_eff": 2.1},  # SMA coax body
            {"kind": "series_L", "L_nH": L_launch_nH},
            {"kind": "line", "Z0": Z_pad, "len_mm": pl, "er_eff": er_pad},
            {"kind": "shunt_C", "C_pF": C_step_pF},
        ]
        if tl > 0.1:
            Z_mid = np.sqrt(Z_pad * 50.0)
            sections.append({"kind": "line", "Z0": Z_mid, "len_mm": tl, "er_eff": 0.5 * (er_pad + er50)})
        sections.append({"kind": "line", "Z0": 50.0, "len_mm": 28.0, "er_eff": er50})

        _, dist_mm, _, Z_tdr, freqs_ghz, S11, S21 = W1.compute_tdr(
            sections, Zref=50.0, tr_ps=28.0, er_ref=er50, fmax_ghz=35.0
        )
        self._last_s2p = (freqs_ghz[1:] * 1e9, S11[1:], S21[1:], f"SMA Launch Void={self.void_pct.value():.0f}% ({sub.name})")

        ax0, ax1, ax2, ax3 = self.canvas.axes
        for a in self.canvas.axes:
            a.clear()

        # ---- Panel 0: Top-Down Physical SMA Launch Layout ----
        # Connector body on left
        ax0.add_patch(Rectangle((-2.5, -3.5), 2.5, 7.0, fc="#c2a14d", ec="#ffe699", lw=1.2))
        ax0.text(-1.25, 0, "SMA\nEdge", color="#101216", ha="center", va="center", fontsize=8.5, fontweight="bold")
        # Layer-2 GND Void dashed cutout rectangle beneath SMA pad
        if vf > 0.02:
            vw = pw * (0.7 + 0.9 * vf)
            vl = pl * (0.5 + 0.65 * vf) + 0.4 * tl
            ax0.add_patch(Rectangle((0.0, -vw / 2), vl, vw, fc="#00e5ff", alpha=0.18,
                                    ec="#00f5ff", ls="--", lw=1.4, zorder=3))
            ax0.text(vl * 0.5, vw * 0.5 + 0.35, f"L2 GND Void ({self.void_pct.value():.0f}%)",
                     color="#00f5ff", fontsize=8, ha="center", fontweight="bold")
        # SMA Center Pad + Taper + 50 Ω microstrip
        ax0.add_patch(Rectangle((0.0, -pw / 2), pl, pw, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.1, zorder=5))
        if tl > 0.05:
            poly = [(pl, -pw / 2), (pl + tl, -W50 / 2), (pl + tl, W50 / 2), (pl, pw / 2)]
            ax0.add_patch(Polygon(poly, closed=True, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0, zorder=5))
        ax0.add_patch(Rectangle((pl + tl, -W50 / 2), 6.0, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0, zorder=5))
        # Flanking GND stitching vias
        for sgn in (+1, -1):
            vy = sgn * (pw / 2 + vg * 0.65)
            for vx in (0.7, pl * 0.55, pl + 0.6):
                ax0.add_patch(Circle((vx, vy), 0.24, fc=theme.GND_METAL, ec=theme.ACCENT4, lw=0.9, zorder=6))
        ax0.set_xlim(-2.8, pl + tl + 5.8)
        ax0.set_ylim(-4.2, 4.2)
        ax0.set_aspect("equal")
        ax0.set_xlabel("x (mm)")
        ax0.set_ylabel("y (mm)")
        ax0.set_title(tr("Κάτοψη SMA Launch: Pad, Taper, L2 Void & GND Vias",
                         "Top-Down SMA Launch: Pad, Taper, L2 GND Void & Vias"), fontsize=9.5)

        # ---- Panel 1: Stackup Cross-Section showing L2 Void -> L3 GND ----
        ax1.add_patch(Rectangle((0, 0), 10, h2, fc=sub.color, alpha=0.45, ec=theme.GRID))
        # L3 Solid GND (bottom)
        ax1.add_patch(Rectangle((0, -0.07), 10, 0.07, fc=theme.GND_METAL, ec=theme.TEXT_DIM))
        ax1.text(9.7, -0.04, "L3 Solid GND", color=theme.TEXT, fontsize=7.5, ha="right", va="center")
        # L2 GND (cut beneath pad when vf > 0!)
        y_l2 = h2 - h1
        cut_end = vf * (pl + 1.2)
        if cut_end > 0.05:
            ax1.add_patch(Rectangle((0.0, y_l2 - 0.03), cut_end, 0.06, fc="none", ec="#00f5ff", ls="--", lw=1.2))
            ax1.text(cut_end * 0.5, y_l2, "VOID", color="#00f5ff", fontsize=7.5, ha="center", va="center", fontweight="bold")
        ax1.add_patch(Rectangle((cut_end, y_l2 - 0.03), 10.0 - cut_end, 0.06, fc=theme.GND_METAL, ec=theme.ACCENT4))
        ax1.text(9.7, y_l2, "L2 GND", color=theme.ACCENT4, fontsize=7.5, ha="right", va="center")
        # L1 Top SMA pad + trace
        ax1.add_patch(Rectangle((0, h2), pl, 0.07, fc=theme.COPPER_LIGHT, ec="#ffffff", lw=0.9))
        ax1.add_patch(Rectangle((pl, h2), 10 - pl, 0.045, fc=theme.COPPER, ec="none"))
        # E-field arrows showing field dropping to L3 when void is open!
        for ex in np.linspace(0.4, pl - 0.3, 5):
            y_bot = 0.02 if ex < cut_end else (y_l2 + 0.04)
            ax1.annotate("", xy=(ex, y_bot), xytext=(ex, h2 - 0.01),
                         arrowprops=dict(arrowstyle="->", color="#7afff3" if ex < cut_end else theme.DANGER, lw=1.3))
        ax1.set_xlim(0, 10)
        ax1.set_ylim(-0.15, h2 + 0.22)
        ax1.set_xlabel("x (mm)")
        ax1.set_ylabel("z (mm)")
        ax1.set_title(tr("Διατομή: Το Πεδίο Κατεβαίνει στο L3 GND μέσω του Void!",
                         "Cross-Section: Field Drops to L3 GND Through the Void!"), fontsize=9.5)

        # ---- Panel 2: Live TDR Scope ----
        m_t = (dist_mm >= 4) & (dist_mm <= 38)
        ax2.axhspan(45, 55, color=theme.GOOD, alpha=0.10, label="45–55 Ω Spec")
        ax2.axhline(50, color=theme.GOOD, ls="--", lw=1.0)
        ax2.plot(dist_mm[m_t], np.clip(Z_tdr[m_t], 10, 95), color=theme.ACCENT, lw=2.3, label="SMA Launch TDR")
        ax2.set_xlim(4, 38)
        ax2.set_ylim(15, 80)
        ax2.set_xlabel(tr("Απόσταση (mm)", "Distance (mm)"))
        ax2.set_ylabel("TDR Z (Ω)")
        ax2.set_title(tr("Παλμογράφος TDR (Βύθιση Pad vs. 50 Ω)", "TDR Scope (Pad Dip vs. 50 Ω Target)"), fontsize=9.5)
        ax2.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax2, loc="lower right")

        # ---- Panel 3: Broadband S11 & S21 up to 30 GHz ----
        mf = freqs_ghz <= 30.0
        s11_db = 20 * np.log10(np.maximum(np.abs(S11[mf]), 1e-4))
        s21_db = 20 * np.log10(np.maximum(np.abs(S21[mf]), 1e-4))
        ax3.plot(freqs_ghz[mf], s11_db, color=theme.ACCENT3, lw=2.2, label="|S₁₁| (Return Loss)")
        ax3.plot(freqs_ghz[mf], s21_db, color=theme.ACCENT4, lw=1.8, label="|S₂₁| (Insertion)")
        ax3.axhline(-15.0, color=theme.GOOD, ls="--", lw=1.0, label="−15 dB RF Spec")
        ax3.set_xlim(0.2, 30.0)
        ax3.set_ylim(-40, 2)
        ax3.set_xlabel("f (GHz)")
        ax3.set_ylabel("dB")
        ax3.set_title(tr("Απόδοση Launch έως 30 GHz", "Broadband SMA Launch Return Loss (to 30 GHz)"), fontsize=9.5)
        ax3.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax3, loc="lower left")

        z_min = float(np.min(Z_tdr[m_t]))
        s11_20 = float(s11_db[np.argmin(np.abs(freqs_ghz[mf] - 20.0))])
        ok = (z_min >= 43.0) and (s11_20 <= -15.0)
        self.set_kpis([
            ("Z_pad Eff", f"{Z_pad:.1f} Ω", "good" if abs(Z_pad - 50) < 7 else "bad"),
            ("TDR Min", f"{z_min:.1f} Ω", "good" if z_min >= 44 else "bad"),
            ("|S₁₁| @ 20G", f"{s11_20:.1f} dB", "good" if s11_20 <= -15 else "bad"),
            ("Verdict", "PASS" if ok else "FAIL", "good" if ok else "bad"),
        ])
        self.readout.setText(
            f"<b>W₅₀ (L1→L2):</b> {S.fmt_len(W50)}  ·  <b>SMA Pad:</b> {S.fmt_len(pw)}<br>"
            f"<b>Z_pad:</b> <b style='color:{theme.GOOD if abs(Z_pad-50)<7 else theme.DANGER}'>{Z_pad:.1f} Ω</b> "
            f"(h_eff = {S.fmt_len(h_pad_eff)})<br>"
            f"<b>C_step:</b> {C_step_pF*1e3:.0f} fF  ·  <b>L_launch:</b> {L_launch_nH:.2f} nH"
        )
        self.canvas.refresh()

    def export_s2p_data(self):
        return getattr(self, "_last_s2p", None)

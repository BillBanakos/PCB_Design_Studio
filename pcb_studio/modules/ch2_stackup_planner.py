"""
Ch. 2 — Interactive Multilayer PCB Stackup Planner (2 / 4 / 6 / 8 Layers).

Load real-world fab stackups (JLCPCB 7628, JLCPCB 3313, OSH Park FR408HR,
Rogers 20 mil 2L, BAD 4L SIG-SIG-PWR-GND, 6L RF Hybrid, 8L Megtron 6), tune
prepreg/core heights & εr, inspect a scaled physical multilayer cross-section,
get automatic 50 Ω SE & 100 Ω Differential widths (in mm AND mil) for EVERY
signal layer, run an automated Stackup DRC Audit, and copy a KiCad-ready rules table!
"""

import numpy as np
from matplotlib.patches import Rectangle
from PySide6.QtWidgets import QApplication, QMessageBox

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button
from ..core import theme, substrates as S, transmission_lines as TL, guides
from ..core.i18n import tr


def _find_diff_width(Zdiff_target, h_mm, er, gap_mm, stripline=False, t_mm=0.035):
    """Find trace width W (mm) giving Zdiff ≈ Zdiff_target at fixed spacing gap_mm.

    h_mm is trace-to-plane height (stripline: half the plane-to-plane spacing).
    """
    lo, hi = 0.01, 4.0 * h_mm
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        if stripline:
            # Edge-coupled centered stripline (Cohn conformal mapping + thickness scaling)
            zd = TL.coupled_stripline(mid, gap_mm, 2.0 * h_mm, er, t_mm=t_mm)["Zdiff"]
        else:
            zd = TL.coupled_microstrip(mid, gap_mm, h_mm, er, t_mm=t_mm)["Zdiff"]
        if zd > Zdiff_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def analyze_stackup(layers, dielectrics, pp_scale=1.0, er_override=None, diff_gap_mm=0.15):
    """Compute per-layer 50 Ω SE & 100 Ω Diff widths, total thickness, and DRC audit warnings."""
    diels = [(h * pp_scale if (i == 0 or i == len(dielectrics) - 1) else h,
              er_override if er_override is not None else er, td, lbl)
             for i, (h, er, td, lbl) in enumerate(dielectrics)]

    nL = len(layers)
    results = []
    warnings = []

    for i, (name, role, oz) in enumerate(layers):
        if role != "SIG":
            continue
        # Check nearest reference plane above and below
        ref_above = None
        h_above = 0.0
        er_above = 4.2
        for j in range(i - 1, -1, -1):
            h_above += diels[j][0]
            er_above = diels[j][1]
            if layers[j][1] in ("GND", "PWR"):
                ref_above = (j, layers[j][0], h_above, er_above)
                break

        ref_below = None
        h_below = 0.0
        er_below = 4.2
        for j in range(i + 1, nL):
            h_below += diels[j - 1][0]
            er_below = diels[j - 1][1]
            if layers[j][1] in ("GND", "PWR"):
                ref_below = (j, layers[j][0], h_below, er_below)
                break

        # Adjacent signal-layer broadside crosstalk DRC check!
        if i + 1 < nL and layers[i + 1][1] == "SIG":
            warnings.append((
                "bad",
                tr(f"ΚΙΝΔΥΝΟΣ Crosstalk: {name} και {layers[i+1][0]} είναι διπλανές χωρίς GND ανάμεσα!",
                   f"CROSSTALK RISK: {name} & {layers[i+1][0]} are adjacent signal layers with NO ground plane between them!")
            ))

        t_cu = oz * 0.035
        if i == 0 or i == nL - 1:  # Outer Microstrip
            ref = ref_below if i == 0 else ref_above
            if ref is None:
                warnings.append(("bad", f"{name}: NO reference plane found!"))
                continue
            h_ref, er_ref = ref[2], ref[3]
            if abs(ref[0] - i) > 1:
                warnings.append(("warn", tr(f"{name}: το επίπεδο αναφοράς ({ref[1]}) ΔΕΝ είναι αμέσως δίπλα (h={h_ref:.2f} mm)!",
                                            f"{name}: reference plane ({ref[1]}) is NOT adjacent (h={h_ref:.2f} mm)!")))
            w50 = TL.synthesize_microstrip_width(50.0, h_ref, er_ref, t_mm=t_cu)
            w100 = _find_diff_width(100.0, h_ref, er_ref, diff_gap_mm, stripline=False, t_mm=t_cu)
            results.append(dict(layer=name, mode="Microstrip", ref=ref[1], h_mm=h_ref, er=er_ref, w50=w50, w100=w100))
        else:  # Inner Stripline
            if ref_above and ref_below:
                b_tot = ref_above[2] + ref_below[2]
                er_avg = 0.5 * (ref_above[3] + ref_below[3])
                w50 = TL.synthesize_stripline_width(50.0, b_tot, er_avg, t_mm=t_cu)
                w100 = _find_diff_width(100.0, 0.5 * b_tot, er_avg, diff_gap_mm, stripline=True, t_mm=t_cu)
                results.append(dict(layer=name, mode="Stripline", ref=f"{ref_above[1]}+{ref_below[1]}",
                                    h_mm=0.5 * b_tot, er=er_avg, w50=w50, w100=w100))
            elif ref_above or ref_below:
                ref = ref_above or ref_below
                w50 = TL.synthesize_microstrip_width(50.0, ref[2], ref[3], t_mm=t_cu)
                w100 = _find_diff_width(100.0, ref[2], ref[3], diff_gap_mm, stripline=False, t_mm=t_cu)
                results.append(dict(layer=name, mode="Embedded", ref=ref[1], h_mm=ref[2], er=ref[3], w50=w50, w100=w100))

    # Check if PWR & GND have a tight plane pair (< 0.25 mm) for high-frequency interplane capacitance
    has_pwr = any(r == "PWR" for _, r, _ in layers)
    tight_pair = False
    for i in range(nL - 1):
        pair = {layers[i][1], layers[i + 1][1]}
        if pair == {"GND", "PWR"} and diels[i][0] <= 0.25:
            tight_pair = True
    if has_pwr and not tight_pair:
        warnings.append((
            "warn",
            tr("Χαμηλή ενδο-επιπεδική χωρητικότητα PDN: GND & PWR απέχουν > 0.25 mm (χρειάζονται περισσότεροι πυκνωτές αποσύζευξης).",
               "Weak interplane PDN capacitance: GND & PWR are spaced > 0.25 mm apart (rely on tighter decoupling caps).")
        ))

    if not warnings:
        warnings.append(("good", tr("✓ Εξαιρετικό RF/High-Speed Stackup — κάθε στρώση σήματος έχει γειτονικό επίπεδο αναφοράς!",
                                    "✓ Clean RF/High-Speed Stackup — every signal layer has an adjacent continuous reference plane!")))

    tot_h = sum(d[0] for d in diels) + sum(oz * 0.035 for _, _, oz in layers)
    return dict(diels=diels, layers=layers, results=results, warnings=warnings, total_h_mm=tot_h)


class StackupPlannerPage(ModulePage):
    TITLE = ("Κεφ. 2 · Σχεδιαστής Πολυστρωματικού Stackup (2 / 4 / 6 / 8 Στρώσεις)",
             "Ch. 2 · Multilayer PCB Stackup Planner (Real Fab Presets & DRC Audit)")
    SUBTITLE = ("Επιλέξτε πραγματικά fab stackups (JLCPCB, OSH Park, Rogers, Megtron 6 ή ΚΑΚΟ 4-layer!), "
                "δείτε τα πλάτη 50 Ω & 100 Ω diff σε mm/mil για κάθε στρώση και ελέγξτε αυτόματα για σφάλματα DRC!",
                "Explore real fab stackups (JLCPCB, OSH Park, Rogers, Megtron 6, or a BAD 4-layer stackup!), "
                "get exact 50 Ω SE & 100 Ω diff widths (mm & mil) per layer, and run automated Stackup DRC!")

    def build_controls(self, form):
        self.preset = combo(form, tr("Fab Stackup Preset:", "Fab Stackup Preset:"),
                            [st["name"] for st in S.FAB_STACKUPS], self._preset_changed, index=0,
                            tooltips=[tr(*guides.STACKUP_GUIDES[st["key"]]) for st in S.FAB_STACKUPS])
        self.pp_scale = fslider(form, tr("Κλίμακα εξωτ. prepreg:", "Outer prepreg scale:"),
                                0.5, 2.0, 1.0, 2, "×", self.update_plot, 150)
        self.er_ov = fslider(form, tr("Διηλεκτρική σταθερά εr:", "Dielectric εr:"),
                             2.1, 10.5, 4.40, 2, "", self.update_plot, 168)
        self.diff_gap = fslider(form, tr("Διάκενο διαφορικού S:", "Diff pair gap S:"),
                                0.10, 0.50, 0.15, 2, " mm", self.update_plot, 80)

        button(form, tr("📋 Αντιγραφή Πίνακα Κανόνων (KiCad / Altium)", "📋 Copy KiCad / Altium Rules Table"),
               self._copy_rules)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Χρυσοί Κανόνες Stackup:</b><br>"
            "1. Κάθε στρώση σήματος (SIG) πρέπει να έχει <b>αμέσως γειτονικό επίπεδο GND</b>.<br>"
            "2. Ποτέ δύο διπλανές στρώσεις SIG χωρίς GND ανάμεσα (προκαλεί ισχυρό broadside crosstalk!).<br>"
            "3. Για RF (50 Ω) σε 4-layer, το <b>JLCPCB 3313 (0.10 mm prepreg)</b> δίνει λεπτή 50 Ω γραμμή (~0.19 mm) "
            "που χωράει εύκολα σε BGA/QFN pins, ενώ το <b>7628 (0.21 mm)</b> δίνει ~0.38 mm.",
            "<b>Golden Stackup Rules:</b><br>"
            "1. Every Signal layer MUST sit immediately adjacent to a solid <b>GND reference plane</b>.<br>"
            "2. Avoid two adjacent Signal layers without a plane between them (causes severe broadside crosstalk!).<br>"
            "3. On 4-layer boards, thin prepreg (e.g. <b>JLCPCB 3313, 0.10 mm</b>) gives compact ~0.19 mm (7.5 mil) "
            "50 Ω traces that route cleanly into fine-pitch RF ICs, while <b>7628 (0.21 mm)</b> gives ~0.38 mm (15 mil)."
        ))
        self._last_table_text = ""

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=1, ncols=2, figsize=(10.4, 5.8))
        gs = self.canvas.fig.add_gridspec(1, 5)
        self.canvas.axes[0].set_subplotspec(gs[0, :3])
        self.canvas.axes[1].set_subplotspec(gs[0, 3:])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def _preset_changed(self):
        st = S.FAB_STACKUPS[self.preset.currentIndex()]
        if st["key"] in guides.STACKUP_GUIDES:
            self.set_visual_guide(tr(*guides.STACKUP_GUIDES[st["key"]]))
        self.er_ov.setValue(st["dielectrics"][0][1])
        self.pp_scale.setValue(1.0)
        self.update_plot()

    def _copy_rules(self):
        if self._last_table_text:
            QApplication.clipboard().setText(self._last_table_text)
            QMessageBox.information(self, "Stackup Rules",
                                    tr("Ο πίνακας κανόνων αντιγράφηκε στο clipboard!",
                                       "KiCad / Altium stackup rules table copied to clipboard!"))

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        st = S.FAB_STACKUPS[self.preset.currentIndex()]
        if st["key"] in guides.STACKUP_GUIDES:
            self.set_visual_guide(tr(*guides.STACKUP_GUIDES[st["key"]]))
        an = analyze_stackup(st["layers"], st["dielectrics"],
                             pp_scale=self.pp_scale.value(),
                             er_override=self.er_ov.value(),
                             diff_gap_mm=self.diff_gap.value())

        ax0, ax1 = self.canvas.axes
        ax0.clear()
        ax1.clear()

        # ---- Panel 0: Scaled Visual Multilayer PCB Cross-Section ----
        layers = an["layers"]
        diels = an["diels"]
        # Use visually readable compressed height for thick cores while printing exact real mm/mil!
        y_cur = 0.0
        nL = len(layers)
        # Draw from bottom layer (nL-1) up to top layer (0)
        for idx in range(nL - 1, -1, -1):
            name, role, oz = layers[idx]
            cu_vis = 0.16 if oz >= 1.0 else 0.11
            col = (theme.COPPER if role == "SIG" else (theme.ACCENT4 if role == "GND" else theme.ACCENT3))
            ax0.add_patch(Rectangle((0.6, y_cur), 6.2, cu_vis, fc=col, ec="#ffffff", lw=0.7, zorder=4))
            ax0.text(0.45, y_cur + cu_vis / 2, name, color=col, ha="right", va="center", fontsize=8.5, fontweight="bold")
            ax0.text(6.95, y_cur + cu_vis / 2, f"{oz:g} oz ({oz*35:.0f} μm)", color=theme.TEXT_DIM, va="center", fontsize=7.8)
            y_cur += cu_vis
            if idx > 0:
                h_d, er_d, td_d, lbl_d = diels[idx - 1]
                d_vis = 0.25 + 0.45 * np.tanh(h_d / 0.45)
                d_col = "#1f4739" if er_d > 4.0 else "#2a4559"
                ax0.add_patch(Rectangle((0.6, y_cur), 6.2, d_vis, fc=d_col, ec=theme.GRID, lw=0.6, alpha=0.85, zorder=2))
                ax0.text(3.7, y_cur + d_vis / 2,
                         f"{lbl_d}  ·  {h_d:.3f} mm ({S.mm_to_mil(h_d):.1f} mil)  ·  εr={er_d:.2f}",
                         color="#e6f2ef", ha="center", va="center", fontsize=7.8, fontweight="bold", zorder=3)
                y_cur += d_vis

        ax0.set_xlim(-1.4, 8.9)
        ax0.set_ylim(-0.15, y_cur + 0.25)
        ax0.axis("off")
        ax0.set_title(tr(f"Διατομή Stackup ({nL} Στρώσεις · Ολικό Πάχος {an['total_h_mm']:.2f} mm / {S.mm_to_mil(an['total_h_mm']):.0f} mil)",
                         f"Multilayer Stackup ({nL} Layers · Total {an['total_h_mm']:.2f} mm / {S.mm_to_mil(an['total_h_mm']):.0f} mil)"),
                      fontsize=9.5)

        # ---- Panel 1: 50 Ω Single-Ended & 100 Ω Differential Widths Bar Chart ----
        res = an["results"]
        if res:
            y_pos = np.arange(len(res))
            w50s = [r["w50"] for r in res]
            w100s = [r["w100"] for r in res]
            lbls = [f"{r['layer']}\n({r['mode']})" for r in res]
            ax1.barh(y_pos + 0.18, w50s, 0.34, color=theme.ACCENT, label="50 Ω Single-Ended W (mm)")
            ax1.barh(y_pos - 0.18, w100s, 0.34, color=theme.ACCENT2, label=f"100 Ω Diff W (S={self.diff_gap.value():.2f}mm)")
            for yp, w5, w10 in zip(y_pos, w50s, w100s):
                ax1.text(w5 + 0.02, yp + 0.18, f"{w5:.2f}mm ({S.mm_to_mil(w5):.1f}mil)", va="center", color=theme.TEXT, fontsize=7.6)
                ax1.text(w10 + 0.02, yp - 0.18, f"{w10:.2f}mm ({S.mm_to_mil(w10):.1f}mil)", va="center", color=theme.ACCENT2, fontsize=7.6)
            ax1.set_yticks(y_pos)
            ax1.set_yticklabels(lbls, fontsize=8)
            ax1.set_xlim(0, max(max(w50s), max(w100s), 0.5) * 1.58)
            ax1.set_xlabel("Trace Width W (mm)")
            ax1.set_title(tr("Πλάτη 50 Ω & 100 Ω ανά Στρώση", "50 Ω SE & 100 Ω Diff Widths per Layer"), fontsize=9.5)
            ax1.grid(axis="x", color=theme.GRID, alpha=0.25)
            theme.legend(ax1, loc="lower right")

        # Build DRC readout & clipboard table
        has_bad = any(t == "bad" for t, _ in an["warnings"])
        has_warn = any(t == "warn" for t, _ in an["warnings"])
        drc_str = "FAIL" if has_bad else ("WARN" if has_warn else "PASS")
        drc_tone = "bad" if has_bad else ("warn" if has_warn else "good")
        w50_top = res[0]["w50"] if res else 0.0
        w100_top = res[0]["w100"] if res else 0.0
        self.set_kpis([
            (tr("Στρώσεις", "Layers"), f"{nL}L ({an['total_h_mm']:.2f} mm)", "accent"),
            ("L1 50 Ω W", S.fmt_len(w50_top), "blue"),
            ("L1 100 Ω Diff", f"{S.fmt_len(w100_top)} / {S.fmt_len(self.diff_gap.value())}", "warn"),
            ("Stackup DRC", drc_str, drc_tone),
        ])

        w_html = []
        for tone, msg in an["warnings"]:
            col = theme.DANGER if tone == "bad" else (theme.ACCENT2 if tone == "warn" else theme.GOOD)
            w_html.append(f"<span style='color:{col}'><b>●</b> {msg}</span>")
        self.readout.setText("<br>".join(w_html))

        lines = [f"# {st['name']} (Total: {an['total_h_mm']:.2f} mm / {S.mm_to_mil(an['total_h_mm']):.0f} mil)",
                 "Layer | Mode | Ref | h(mm) | 50-Ohm W(mm/mil) | 100-Ohm Diff W(mm/mil) @ S=" + f"{self.diff_gap.value():.2f}mm"]
        for r in res:
            lines.append(
                f"{r['layer']} | {r['mode']} | {r['ref']} | {r['h_mm']:.3f} | "
                f"{r['w50']:.3f}mm ({S.mm_to_mil(r['w50']):.1f}mil) | "
                f"{r['w100']:.3f}mm ({S.mm_to_mil(r['w100']):.1f}mil)"
            )
        self._last_table_text = "\n".join(lines)
        self.canvas.refresh()

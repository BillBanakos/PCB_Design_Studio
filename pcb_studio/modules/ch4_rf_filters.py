"""
Ch. 4 — Resonators & RF Microstrip Filters.

Synthesizes and visualizes real PCB RF microstrip filters:
  - Stepped-Impedance Low-Pass Filter (wide low-Z C sections + narrow high-Z L sections)
  - Parallel Coupled-Line / Hairpin Bandpass Filter (λg/4 coupled resonators)
  - Quarter-Wave Open Stub Notch Filter (bandstop)
  - Gap-Coupled Half-Wave (λg/2) Microstrip Resonator

Displays the scaled physical copper PCB layout with an animated standing-wave
voltage overlay at a user-selectable probe frequency f_probe, alongside S21 & S11!
"""

import numpy as np
from matplotlib.patches import Rectangle
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, button
from ..core import theme, substrates as S, discontinuities as D, guides
from ..core.i18n import tr

FILTERS = [
    ("stepped_lpf", "Βαθμωτό Χαμηλοπερατό (Stepped-Impedance LPF)", "Stepped-Impedance Low-Pass Filter (LPF)"),
    ("coupled_bpf", "Συζευγμένων Γραμμών / Hairpin (Bandpass BPF)", "Coupled-Line / Hairpin Bandpass Filter (BPF)"),
    ("stub_notch", "Παγίδα Ανοιχτού Stub λ/4 (Bandstop Notch)", "Quarter-Wave Open Stub Notch Filter"),
    ("halfwave_res", "Συντονιστής Μικροταινίας λ/2 (Resonator)", "Gap-Coupled Half-Wave (λ/2) Resonator"),
]


class RFFiltersPage(ModulePage):
    TITLE = ("Κεφ. 4 · Συντονιστές & RF Φίλτρα Μικροταινίας",
             "Ch. 4 · Resonators & RF Microstrip Filters")
    SUBTITLE = ("Σε RF PCBs, το ίδιο το σχήμα του χαλκού είναι το κύκλωμα! Φαρδύς χαλκός = πυκνωτής, "
                "στενός χαλκός = πηνίο, τμήμα λg/2 = συντονιστής. Σύρετε τη συχνότητα ελέγχου f_probe για να δείτε το στάσιμο κύμα!",
                "On RF PCBs, the copper geometry IS the circuit! Wide trace = shunt C, narrow trace = series L, "
                "λg/2 strip = resonator. Sweep f_probe to watch the standing-wave voltage light up at resonance!")

    def build_controls(self, form):
        self.kind = combo(form, tr("Τύπος φίλτρου:", "Filter topology:"),
                          [tr(a, b) for _, a, b in FILTERS], self.update_plot, index=0,
                          tooltips=[tr(*guides.FILTER_GUIDES[k]) for k, _, _ in FILTERS])
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self.update_plot, index=3)
        self.f0 = fslider(form, tr("Συχνότητα σχεδίασης f₀ / f_c:", "Design frequency f₀ / f_c:"),
                          1.0, 12.0, 2.45, 2, " GHz", self._sync_probe, 110)
        self.f_probe = fslider(form, tr("Συχνότητα ελέγχου f_probe:", "Live probe frequency f_probe:"),
                               0.2, 24.0, 2.45, 2, " GHz", self.update_plot, 238)
        self.order = combo(form, tr("Τάξη φίλτρου N:", "Filter order N:"), ["3", "5", "7"], self.update_plot, index=1)
        self.bw = fslider(form, tr("Κλασματικό εύρος ζώνης (BPF):", "Fractional BW (BPF):"),
                          5.0, 30.0, 12.0, 0, "%", self.update_plot, 25)
        button(form, tr("⏯ Παύση / Συνέχεια κύματος", "⏯ Pause / Resume Wave"), self._toggle, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Πώς δουλεύει το χάλκινο φίλτρο;</b><br>"
            "• <b>Stepped-Z LPF:</b> Πολύ φαρδιά τμήματα (22 Ω) = χωρητικότητα· πολύ στενά (110 Ω) = αυτεπαγωγή.<br>"
            "• <b>Coupled-Line / Hairpin BPF:</b> Παράλληλα τμήματα λg/4 συζευγνύονται μόνο στη ζώνη διέλευσης f₀ (και στην 3η αρμονική 3f₀!).<br>"
            "• <b>λ/4 Open Stub:</b> Μετασχηματίζει το ανοιχτό άκρο (Z=∞) σε βραχυκύκλωμα (Z=0) στη f₀ ⇒ βαθιά παγίδα!",
            "<b>How copper shapes filter RF waves:</b><br>"
            "• <b>Stepped-Z LPF:</b> Wide low-Z pads (22 Ω) act as shunt C; narrow high-Z necks (110 Ω) act as series L.<br>"
            "• <b>Coupled-Line / Hairpin BPF:</b> λg/4 coupled resonators pass energy only near f₀ (and reappear at 3f₀!).<br>"
            "• <b>λ/4 Open Stub:</b> Transforms an open end (Z=∞) into a dead short (Z=0) at f₀ ⇒ deep notch!"
        ))

        self.phase = 0.0
        self.running = True
        self.timer = QTimer(self)
        self.timer.setInterval(55)
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=1, figsize=(9.8, 6.4))
        gs = self.canvas.fig.add_gridspec(2, 1, height_ratios=[1.05, 1.35], hspace=0.38)
        self.canvas.axes[0].set_subplotspec(gs[0, 0])
        self.canvas.axes[1].set_subplotspec(gs[1, 0])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def _sync_probe(self):
        self.update_plot()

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
        self.phase = (self.phase + 0.25) % (2.0 * np.pi)
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        fk = FILTERS[self.kind.currentIndex()][0]
        if fk in guides.FILTER_GUIDES:
            self.set_visual_guide(tr(*guides.FILTER_GUIDES[fk]))
        sub = S.get_substrate(self.sub.currentIndex())
        f0 = self.f0.value()
        fp = self.f_probe.value()
        ord_n = int(self.order.currentText())
        bw = self.bw.value() / 100.0

        fmax = max(2.8 * f0, fp + 1.0, 6.0)
        freqs = np.linspace(0.1, fmax, 500)
        res = D.microstrip_filter_response(fk, f0_ghz=f0, er=sub.er, h_mm=sub.h_default_mm,
                                           order=ord_n, bw_frac=bw, freqs_ghz=freqs)
        self._last_s2p = (freqs * 1e9, res["S11"], res["S21"], res["summary"])

        # Evaluate S21 & S11 at f_probe
        idx_p = int(np.argmin(np.abs(freqs - fp)))
        s21_p = abs(res["S21"][idx_p])
        s11_p = abs(res["S11"][idx_p])

        # ---- Panel 0: Scaled Physical PCB Copper Layout + Live Voltage Wave Overlay ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        geo = res["geo"]
        W50 = res["W50_mm"]
        lam_g = res["lam_g0_mm"]
        x_cur = 0.0

        if fk == "stepped_lpf":
            for role, w, l, zval in geo:
                col = theme.COPPER if role == "feed" else (theme.ACCENT4 if role == "C" else theme.ACCENT2)
                ax0.add_patch(Rectangle((x_cur, -w / 2), l, w, fc=col, ec="#fff2e0", lw=0.9, alpha=0.82))
                if role in ("C", "L"):
                    ax0.text(x_cur + l / 2, 0, f"{role}\n{zval:.0f}Ω", color="#0c0e12",
                             ha="center", va="center", fontsize=7.5, fontweight="bold")
                x_cur += l
            L_tot = x_cur
            ymax = max(g[1] for g in geo) * 1.15
        elif fk == "stub_notch":
            l1, ls, l2 = geo[0][2], geo[1][2], geo[2][2]
            ax0.add_patch(Rectangle((0, -W50 / 2), l1 + l2, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
            ax0.add_patch(Rectangle((l1 - W50 / 2, W50 / 2), W50, ls, fc=theme.ACCENT3, ec="#ffd6e5", lw=1.0, alpha=0.85))
            ax0.text(l1 + W50 * 0.8, W50 / 2 + ls * 0.5, f"λg/4 Stub\n{ls:.1f} mm", color=theme.ACCENT3, fontsize=8.5, fontweight="bold")
            L_tot = l1 + l2
            ymax = ls + W50 * 1.8
        elif fk == "halfwave_res":
            l1, lr, l2 = geo[0][2], geo[1][2], geo[2][2]
            gap = max(0.35, 0.04 * lr)
            ax0.add_patch(Rectangle((0, -W50 / 2), l1, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
            ax0.add_patch(Rectangle((l1 + gap, -W50 / 2), lr, W50, fc=theme.ACCENT, ec="#d2fff5", lw=1.1, alpha=0.85))
            ax0.add_patch(Rectangle((l1 + lr + 2 * gap, -W50 / 2), l2, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
            ax0.text(l1 + gap + lr / 2, W50 * 1.1, f"λg/2 Resonator = {lr:.1f} mm", color=theme.ACCENT, ha="center", fontsize=8.5, fontweight="bold")
            L_tot = l1 + lr + l2 + 2 * gap
            ymax = max(W50 * 3.5, 4.0)
        else:  # coupled_bpf
            n_sec = len(geo)
            l_sec = geo[0][2]
            gap_y = max(0.25, 0.32 * W50)
            ax0.add_patch(Rectangle((0, -W50 / 2), 4.0, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=0.9))
            x_cur = 4.0
            y_cur = 0.0
            for k in range(n_sec):
                ax0.add_patch(Rectangle((x_cur, y_cur - W50 / 2), l_sec, W50, fc=theme.ACCENT if k % 2 == 0 else theme.ACCENT2,
                                        ec="#ffffff", lw=0.8, alpha=0.82))
                x_cur += l_sec * 0.82
                y_cur += (W50 + gap_y) * (1 if k % 2 == 0 else -1)
            ax0.add_patch(Rectangle((x_cur, y_cur - W50 / 2), 4.0, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=0.9))
            L_tot = x_cur + 4.0
            ymax = max(W50 * 4.5, 6.0)

        # Animated standing-wave / traveling-wave voltage overlay along the filter!
        zx = np.linspace(0, L_tot, 240)
        k_p = 2.0 * np.pi / max(lam_g * (f0 / max(fp, 0.1)), 1.0)
        # Input side has incident + reflected |S11|, output side has transmitted |S21|
        taper = 0.5 * (1.0 + np.tanh((zx - L_tot * 0.5) / (0.12 * L_tot)))
        v_in = np.cos(self.phase - k_p * zx) + s11_p * np.cos(self.phase + k_p * zx)
        v_out = s21_p * np.cos(self.phase - k_p * zx)
        v_wave = (1.0 - taper) * v_in + taper * v_out
        ax0.plot(zx, v_wave * (ymax * 0.38), color="#66f7ff", lw=2.0, alpha=0.92,
                 label=tr(f"Κύμα V(x,t) στα {fp:.2f} GHz", f"Live Wave V(x,t) at {fp:.2f} GHz"))
        ax0.set_xlim(-1.0, L_tot + 1.0)
        ax0.set_ylim(-ymax * 0.85, ymax * 1.05)
        ax0.set_xlabel("x (mm)")
        ax0.set_ylabel("y (mm)")
        ax0.set_title(tr("Κάτοψη Χαλκού PCB + Ζωντανό Κύμα Τάσης", "Physical PCB Copper Layout + Live Voltage Wave"), fontsize=9.5)
        theme.legend(ax0, loc="upper right")

        # ---- Panel 1: S21 & S11 Frequency Response ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        ax1.plot(freqs, res["S21_db"], color=theme.ACCENT, lw=2.3, label="|S₂₁| (Transmission)")
        ax1.plot(freqs, res["S11_db"], color=theme.ACCENT3, lw=1.7, ls="--", label="|S₁₁| (Reflection)")
        ax1.axvline(fp, color=theme.ACCENT2, lw=1.6, ls="-.", label=f"f_probe = {fp:.2f} GHz")
        ax1.scatter([fp, fp], [res["S21_db"][idx_p], res["S11_db"][idx_p]], color=theme.ACCENT2, s=55, zorder=6)
        ax1.axhline(-3.0, color=theme.TEXT_DIM, ls=":", lw=0.9)
        ax1.set_xlim(0.1, fmax)
        ax1.set_ylim(-50, 2)
        ax1.set_xlabel("f (GHz)")
        ax1.set_ylabel("dB")
        ax1.set_title(res["summary"], fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="lower left", ncol=3)

        self.set_kpis([
            ("f_probe", f"{fp:.2f} GHz", "warn"),
            ("|S₂₁| @ probe", f"{res['S21_db'][idx_p]:.1f} dB", "good" if res["S21_db"][idx_p] > -3 else "bad"),
            ("|S₁₁| @ probe", f"{res['S11_db'][idx_p]:.1f} dB", "blue"),
            ("W₅₀ / λg", f"{W50:.2f} / {lam_g:.1f} mm", "accent"),
        ])
        self.readout.setText(
            f"<b>{sub.name.split(' (')[0]}:</b> W₅₀ = {S.fmt_len(W50)}, λg(f₀) = {S.fmt_len(lam_g, 1)}<br>"
            f"<b>@ f_probe = {fp:.2f} GHz:</b> "
            f"|S₂₁| = <b style='color:{theme.ACCENT}'>{res['S21_db'][idx_p]:.1f} dB</b> · "
            f"|S₁₁| = <b style='color:{theme.ACCENT3}'>{res['S11_db'][idx_p]:.1f} dB</b>"
        )
        self.canvas.refresh()

    def export_s2p_data(self):
        return getattr(self, "_last_s2p", None)

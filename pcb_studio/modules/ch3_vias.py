"""
Ch. 3 — Via Transitions, Via Stubs (λ/4 Notch Killer), Antipad Tuning & Return Vias.

Draws a realistic multilayer PCB cross-section showing:
  - Signal trace entering on Top (L1) -> vertical via barrel -> exiting on inner layer
  - Unused copper stub hanging below (glowing red when resonant!) vs Backdrilled stub (green!)
  - Ground plane antipad clearance (controls C_pad) & adjacent Ground Return Via (controls L_loop!)
  - Live S21 & S11 showing the catastrophic λ/4 stub notch sweeping out of band as you backdrill!
"""

import numpy as np
from matplotlib.patches import Rectangle

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider
from ..core import theme, substrates as S, discontinuities as D
from ..core.i18n import tr


class ViaTransitionsPage(ModulePage):
    TITLE = ("Κεφ. 3 · Vias, Via Stubs (Παγίδα λ/4), Antipad & Return Via",
             "Ch. 3 · Via Transitions, Via Stubs (λ/4 Notch), Antipad & Return Vias")
    SUBTITLE = ("Ένα αχρησιμοποίητο τμήμα via (stub) λειτουργεί σαν ανοιχτό stub λ/4 που «σβήνει» "
                "τελείως το σήμα στη συχνότητα f = c / (4·L_stub·√εr)! Δοκιμάστε Backdrilling & Antipad tuning.",
                "An unused via barrel hanging below an inner layer acts as an open λ/4 stub that kills S₂₁ "
                "at f = c / (4·L_stub·√εr)! Tune backdrilling, antipad clearance, and return-via proximity live.")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self.update_plot, index=1)
        self.board_h = fslider(form, tr("Πάχος πλακέτας (PCB thickness):", "Board thickness:"),
                               0.8, 3.2, 2.0, 2, " mm", self.update_plot, 120)
        self.exit_z = fslider(form, tr("Βάθος εξόδου σήματος:", "Signal exit layer depth:"),
                              0.2, 2.8, 0.40, 2, " mm", self.update_plot, 130)
        self.backdrill = fslider(form, tr("Backdrill (αφαίρεση stub):", "Backdrill depth removed:"),
                                 0.0, 2.6, 0.0, 2, " mm", self.update_plot, 130)
        self.antipad = fslider(form, tr("Διάμετρος Antipad (κενό στο GND):", "Antipad diameter:"),
                               0.60, 2.20, 0.90, 2, " mm", self.update_plot, 160)
        self.ret_dist = fslider(form, tr("Απόσταση Return GND Via:", "Return GND via distance:"),
                                0.50, 6.00, 1.20, 2, " mm", self.update_plot, 110)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>3 χρυσοί κανόνες για RF / High-Speed Vias:</b><br>"
            "1. <b>Εξαλείψτε τα μακριά stubs:</b> Δρομολογήστε κοντά στην κάτω στρώση ή κάντε <b>Backdrill</b> (ή blind via).<br>"
            "2. <b>Ρυθμίστε το Antipad:</b> Πολύ μικρό antipad ⇒ τεράστια C_pad (Z_via &lt; 35 Ω). Μεγαλώνοντας το antipad φέρνετε √(L/C) ≈ 50 Ω!<br>"
            "3. <b>Βάλτε GND Return Via δίπλα στο signal via!</b> Χωρίς αυτό, το ρεύμα επιστροφής ψάχνει δρόμο ανάμεσα στα επίπεδα γείωσης.",
            "<b>3 Golden Rules for RF / High-Speed Vias:</b><br>"
            "1. <b>Eliminate long stubs:</b> Route to a lower layer, use blind vias, or <b>Backdrill</b> the unused barrel.<br>"
            "2. <b>Tune the Antipad:</b> Tight antipad ⇒ huge C_pad (Z_via &lt; 35 Ω). Opening the antipad balances √(L/C) ≈ 50 Ω!<br>"
            "3. <b>Place a GND Return Via right next to the signal via!</b> Otherwise return current loops wildly between reference planes."
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=1, ncols=2, figsize=(10.4, 5.4))
        gs = self.canvas.fig.add_gridspec(1, 5, wspace=0.35)
        self.canvas.axes[0].set_subplotspec(gs[0, :2])
        self.canvas.axes[1].set_subplotspec(gs[0, 2:])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        H = self.board_h.value()
        z_exit = min(self.exit_z.value(), H - 0.1)
        bd = min(self.backdrill.value(), max(0.0, H - z_exit))
        ap = self.antipad.value()
        rd = self.ret_dist.value()
        drill = 0.25
        pad = 0.50

        freqs_ghz = np.linspace(0.2, 30.0, 420)
        freqs_hz = freqs_ghz * 1e9
        res = D.via_model(freqs_hz, board_h_mm=H, sig_exit_mm=z_exit, drill_mm=drill,
                          pad_mm=pad, antipad_mm=ap, er=sub.er, return_via_dist_mm=rd, backdrill_mm=bd)
        self._last_s2p = (freqs_hz, res["S11"], res["S21"], f"Via Transition Stub={res['stub_mm']:.2f}mm")
        res_clean = D.via_model(freqs_hz, board_h_mm=H, sig_exit_mm=z_exit, drill_mm=drill,
                                pad_mm=pad, antipad_mm=1.25, er=sub.er, return_via_dist_mm=0.7, backdrill_mm=H - z_exit)

        # ---- Panel 0: Multilayer Stackup Cross-Section ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        ax0.add_patch(Rectangle((-4.0, 0), 8.5, H, fc=sub.color, alpha=0.45, ec=theme.GRID, lw=0.8))

        # Draw internal ground planes (with antipad clearance cut around signal via at x=0!)
        plane_zs = [0.22 * H, 0.52 * H, 0.80 * H]
        for pz in plane_zs:
            if abs(pz - (H - z_exit)) < 0.08 * H:
                continue
            ax0.add_patch(Rectangle((-4.0, pz - 0.025), 4.0 - ap / 2.0, 0.05, fc=theme.GND_METAL, ec="none"))
            ax0.add_patch(Rectangle((ap / 2.0, pz - 0.025), 4.5 - ap / 2.0, 0.05, fc=theme.GND_METAL, ec="none"))

        # Signal entering on Top layer (y = H) from left -> via -> exiting to right at y = H - z_exit
        y_exit = H - z_exit
        ax0.add_patch(Rectangle((-4.0, H), 4.0 + pad / 2, 0.06, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=0.8))
        ax0.add_patch(Rectangle((-pad / 2, y_exit - 0.03), 4.5 + pad / 2, 0.06, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=0.8))

        # Active via barrel (from y = H down to y = y_exit)
        ax0.add_patch(Rectangle((-drill / 2, y_exit), drill, z_exit, fc=theme.ACCENT, ec="#ffffff", lw=0.8, zorder=5))

        # Unused via stub (from y_exit down to bd)
        stub_len = res["stub_mm"]
        if stub_len > 0.02:
            ax0.add_patch(Rectangle((-drill / 2, bd), drill, stub_len, fc=theme.DANGER, ec="#ffaaaa", lw=1.0, zorder=5))
            ax0.annotate(f"STUB\n{stub_len:.2f} mm", xy=(drill / 2 + 0.08, bd + stub_len / 2),
                         xytext=(1.1, bd + stub_len / 2), color=theme.DANGER, fontsize=8.5, fontweight="bold",
                         arrowprops=dict(arrowstyle="->", color=theme.DANGER, lw=1.2))
        if bd > 0.03:
            ax0.add_patch(Rectangle((-drill * 0.72, 0), drill * 1.44, bd, fc=theme.BG_BASE,
                                    ec=theme.GOOD, ls="--", lw=1.1, zorder=4))
            ax0.text(-1.8, bd / 2, tr("Backdrilled!", "Backdrilled!"), color=theme.GOOD, fontsize=8, fontweight="bold")

        # Return GND via at x = min(rd, 3.6)
        rx = min(rd, 3.6)
        ax0.add_patch(Rectangle((rx - 0.11, 0), 0.22, H, fc=theme.GND_METAL, ec=theme.ACCENT4, lw=0.9, zorder=5))
        ax0.text(rx, H + 0.14, "GND\nVia", color=theme.ACCENT4, fontsize=7.5, ha="center", fontweight="bold")
        ax0.text(-3.7, H + 0.14, tr("Είσοδος L1", "In (L1)"), color=theme.COPPER_LIGHT, fontsize=8, fontweight="bold")
        ax0.text(3.7, y_exit + 0.12, tr("Έξοδος", "Exit"), color=theme.COPPER_LIGHT, fontsize=8, ha="right", fontweight="bold")

        ax0.set_xlim(-4.0, 4.4)
        ax0.set_ylim(-0.2, H + 0.45)
        ax0.set_xlabel("x (mm)")
        ax0.set_ylabel("z (mm)")
        ax0.set_title(tr("Διατομή Πολυστρωματικού Via", "Multilayer Via Cross-Section"), fontsize=9.5)

        # ---- Panel 1: S21 & S11 Frequency Response ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        ax1.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(res["S21"]), 1e-4)),
                 color=theme.DANGER if stub_len > 0.4 else theme.GOOD, lw=2.4, label="S₂₁ (Current Via)")
        ax1.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(res["S11"]), 1e-4)),
                 color=theme.ACCENT2, lw=1.7, ls="--", label="S₁₁ (Reflection)")
        ax1.plot(freqs_ghz, 20 * np.log10(np.maximum(np.abs(res_clean["S21"]), 1e-4)),
                 color=theme.ACCENT, lw=1.4, ls=":", label=tr("S₂₁ Ιδανικό (Backdrilled + Close GND)", "S₂₁ Ideal (Backdrilled + Close GND)"))
        if res["f_stub_ghz"] <= 30.0:
            ax1.axvline(res["f_stub_ghz"], color=theme.DANGER, ls="-.", lw=1.2,
                        label=f"λ/4 Stub Notch = {res['f_stub_ghz']:.1f} GHz")
        ax1.axhline(-3.0, color=theme.TEXT_DIM, ls=":", lw=0.8)
        ax1.set_xlim(0.2, 30.0)
        ax1.set_ylim(-40, 2)
        ax1.set_xlabel("f (GHz)")
        ax1.set_ylabel("dB")
        ax1.set_title(tr("Απόκριση S₂₁ / S₁₁: Παγίδα Συντονισμού Stub!",
                         "Via S₂₁ / S₁₁: Quarter-Wave Stub Notch Killer!"), fontsize=9.5)
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="lower left")

        f_str = f"{res['f_stub_ghz']:.2f} GHz" if np.isfinite(res["f_stub_ghz"]) else tr("Κανένα (∞)", "None (∞)")
        self.set_kpis([
            ("Via Stub", S.fmt_len(stub_len), "bad" if stub_len > 0.4 else "good"),
            ("λ/4 Notch", f_str, "bad" if res["f_stub_ghz"] < 20 else "good"),
            ("Z_via Eff", f"{res['Z_via_eff']:.1f} Ω", "good" if abs(res["Z_via_eff"] - 50) < 8 else "warn"),
            ("L_via / C_pad", f"{res['L_via_nH']:.2f}nH / {res['C_pad_pF']:.2f}pF", "blue"),
        ])
        self.readout.setText(
            f"<b>{tr('Μήκος Stub', 'Stub Length')}:</b> "
            f"<span style='color:{theme.DANGER if stub_len > 0.4 else theme.GOOD}'>{S.fmt_len(stub_len)}</span><br>"
            f"<b>{tr('Συχνότητα παγίδας λ/4', 'λ/4 Notch Frequency')}:</b> <b>{f_str}</b><br>"
            f"<b>L_via:</b> {res['L_via_nH']:.2f} nH  ·  <b>C_pad:</b> {res['C_pad_pF']:.2f} pF<br>"
            f"<b>Z_via ≈ √(L/C):</b> <span style='color:{theme.ACCENT}'>{res['Z_via_eff']:.1f} Ω</span> (target 50 Ω)"
        )
        self.canvas.refresh()

    def export_s2p_data(self):
        return getattr(self, "_last_s2p", None)

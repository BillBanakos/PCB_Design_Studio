"""
Ch. 4 — Smith Chart & Physical PCB Microstrip Impedance Matching.

Extends Antenna Theory Studio's Smith chart directly into physical PCB layout:
  - Single Shunt Microstrip Stub (Open or Shorted) -> exact physical d (mm) and l_stub (mm) on your substrate!
  - Quarter-Wave Microstrip Transformer -> exact physical W_q (mm) and L_q (mm)!
  - Lumped L-Network (SMD L/C values in nH / pF)!
Displays Smith Chart trajectory + Scaled Physical PCB Copper Layout + Broadband |S11(f)|!
"""

import numpy as np
from matplotlib.patches import Rectangle

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, dspin, fslider
from ..core import theme, substrates as S, transmission_lines as TL, matching as M, guides
from ..core.i18n import tr


class SmithMicrostripPage(ModulePage):
    TITLE = ("Κεφ. 4 · Διάγραμμα Smith & Προσαρμογή σε Μικροταινία PCB",
             "Ch. 4 · Smith Chart & Physical PCB Microstrip Matching")
    SUBTITLE = ("Σχεδιάστε προσαρμογή 50 Ω (Stub μικροταινίας, λ/4 μετασχηματιστής ή SMD L-δίκτυο) "
                "και δείτε ταυτόχρονα την τροχιά στο Smith chart, το πραγματικό σχέδιο χαλκού σε mm και το εύρος ζώνης!",
                "Design 50 Ω RF matching (microstrip open/short stub, λ/4 transformer, or SMD L-network) "
                "and see the Smith chart path, scaled physical PCB copper dimensions in mm, and broadband |S₁₁|!")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self.update_plot, index=3)
        self.method = combo(form, tr("Μέθοδος προσαρμογής:", "Matching method:"),
                            [tr("Ανοιχτό Stub μικροταινίας (Open shunt stub)", "Microstrip Open Shunt Stub"),
                             tr("Βραχυκυκλωμένο Stub (Shorted via stub)", "Microstrip Shorted Shunt Stub"),
                             tr("Μετασχηματιστής λg/4 (για πραγματικό R_L)", "λg/4 Microstrip Transformer (real R_L)"),
                             tr("Διακριτό SMD L-δίκτυο (L/C)", "Lumped SMD L-Network (L/C)")],
                            self.update_plot, index=0,
                            tooltips=[tr(*g) for g in guides.SMITH_METHOD_GUIDES])
        self.RL = dspin(form, "R_L (Ω):", 5.0, 500.0, 25.0, 1.0, 1, " Ω", self.update_plot)
        self.XL = dspin(form, "X_L (Ω):", -300.0, 300.0, -40.0, 1.0, 1, " Ω", self.update_plot)
        self.f0 = fslider(form, tr("Συχνότητα f₀:", "Design frequency f₀:"), 0.5, 15.0, 2.45, 2, " GHz", self.update_plot, 145)
        self.sol_idx = combo(form, tr("Επιλογή λύσης:", "Solution branch:"), ["Solution 1", "Solution 2"], self.update_plot)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Συμβουλή RF PCB:</b> Σε πλακέτες microstrip προτιμάμε <b>ανοιχτά stubs (open stubs)</b> "
            "ώστε να μη χρειάζεται via γείωσης με παρασιτική αυτεπαγωγή L_via — ενώ το stub προστίθεται σε απόσταση "
            "<i>d</i> από το φορτίο όπου η αγωγιμότητα φτάνει στον κύκλο <b>g = 1</b>!",
            "<b>RF PCB Tip:</b> Microstrip circuits usually prefer <b>open-circuited stubs</b> to avoid parasitic "
            "ground-via inductance L_via. Moving distance <i>d</i> from the load rotates Γ onto the <b>g = 1</b> circle, "
            "then the shunt stub cancels the remaining susceptance jB!"
        ))

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=2, ncols=2, figsize=(10.4, 6.4), tight=False)
        gs = self.canvas.fig.add_gridspec(2, 2, width_ratios=[1.15, 1.0], hspace=0.38, wspace=0.24,
                                          left=0.05, right=0.97, top=0.93, bottom=0.09)
        self.canvas.axes[0].set_subplotspec(gs[:, 0])
        self.canvas.axes[1].set_subplotspec(gs[0, 1])
        self.canvas.axes[2].set_subplotspec(gs[1, 1])
        self.canvas.axes[3].set_visible(False)
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        h = sub.h_default_mm
        f0_ghz = self.f0.value()
        f0 = f0_ghz * 1e9
        Z0 = 50.0
        RL = self.RL.value()
        XL = self.XL.value()
        ZL = RL + 1j * XL

        W50 = TL.synthesize_microstrip_width(Z0, h, sub.er)
        st50 = TL.microstrip_static(W50, h, sub.er)
        lam_g_mm = (st50["vp"] / f0) * 1e3

        meth = self.method.currentIndex()
        if 0 <= meth < len(guides.SMITH_METHOD_GUIDES):
            self.set_visual_guide(tr(*guides.SMITH_METHOD_GUIDES[meth]))
        b_idx = self.sol_idx.currentIndex()
        freqs = np.linspace(max(0.2 * f0, 1e8), 1.8 * f0, 320)

        ax_sm, ax_pcb, ax_bw = self.canvas.axes[0], self.canvas.axes[1], self.canvas.axes[2]
        for a in (ax_sm, ax_pcb, ax_bw):
            a.clear()
        M.smith_grid(ax_sm, color=theme.GRID, text_color=theme.TEXT_DIM)

        gL = M.gamma(ZL, Z0)
        ax_sm.scatter([gL.real], [gL.imag], color=theme.ACCENT3, s=65, zorder=6, label="Z_L")
        ax_sm.scatter([0], [0], color=theme.GOOD, s=65, zorder=6, label="50 Ω")

        if meth in (0, 1):  # Open or Short shunt microstrip stub
            kind = "open" if meth == 0 else "short"
            sols = M.single_stub_shunt(ZL, Z0, stub=kind)
            sol = sols[min(b_idx, len(sols) - 1)]
            d_mm = sol["d"] * lam_g_mm
            l_mm = sol["l"] * lam_g_mm

            # Smith path 1: rotate along 50 Ω line from ZL by d
            ts = np.linspace(0, sol["d"], 80)
            p1 = M.gamma(M.zin_line(ZL, Z0, 2 * np.pi * ts), Z0)
            ax_sm.plot(p1.real, p1.imag, color=theme.ACCENT2, lw=2.4, label=f"Line d = {sol['d']:.3f}λg")
            # Smith path 2: shunt stub admittance cancels B
            Zd = M.zin_line(ZL, Z0, 2 * np.pi * sol["d"])
            Yd = 1.0 / Zd
            Bs = -Yd.imag
            p2 = M.gamma(1.0 / (Yd + 1j * np.linspace(0, 1, 60) * Bs), Z0)
            ax_sm.plot(p2.real, p2.imag, color=theme.ACCENT, lw=2.4, label=f"Stub l = {sol['l']:.3f}λg")

            # PCB Copper Drawing (mm)
            lead = max(6.0, 0.15 * lam_g_mm)
            ax_pcb.add_patch(Rectangle((0, -W50 / 2), lead + d_mm, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
            ax_pcb.add_patch(Rectangle((lead - W50 / 2, W50 / 2), W50, l_mm, fc=theme.ACCENT, ec="#d0fff6", lw=1.0))
            if kind == "short":
                ax_pcb.scatter([lead], [W50 / 2 + l_mm], s=55, color=theme.ACCENT4, edgecolors="#ffffff", zorder=7)
                ax_pcb.text(lead + W50, W50 / 2 + l_mm, "GND Via", color=theme.ACCENT4, fontsize=8, fontweight="bold")
            ax_pcb.text(lead + d_mm / 2, -W50 * 1.6, f"d = {d_mm:.2f} mm", color=theme.ACCENT2, ha="center", fontsize=8.5, fontweight="bold")
            ax_pcb.text(lead + W50 * 0.9, W50 / 2 + l_mm * 0.5, f"l = {l_mm:.2f} mm", color=theme.ACCENT, fontsize=8.5, fontweight="bold")
            ax_pcb.text(lead + d_mm, W50, "Load", color=theme.ACCENT3, ha="right", fontsize=8, fontweight="bold")
            ax_pcb.set_xlim(-1, lead + d_mm + 2)
            ax_pcb.set_ylim(-max(W50 * 3, 4), max(l_mm + W50 * 2.5, 6))

            G_sw = M.stub_sweep(ZL, sol, f0, freqs, Z0)
            info = (f"<b>{kind.upper()} Stub @ {f0_ghz:.2f} GHz ({sub.name.split()[0]}):</b><br>"
                    f"<b>W₅₀:</b> {W50:.2f} mm  ·  <b>λg:</b> {lam_g_mm:.2f} mm<br>"
                    f"<b>d:</b> <span style='color:{theme.ACCENT2}'>{d_mm:.2f} mm</span> ({sol['d']:.3f} λg)<br>"
                    f"<b>l_stub:</b> <span style='color:{theme.ACCENT}'>{l_mm:.2f} mm</span> ({sol['l']:.3f} λg)")

        elif meth == 2:  # Quarter-wave transformer
            qw = M.quarter_wave_pcb(RL, Z0, f0, h, sub.er)
            Zq, Wq, Lq = qw["Zq"], qw["Wq_mm"], qw["Lq_mm"]
            ts = np.linspace(0, 0.25, 80)
            p1 = M.gamma(M.zin_line(RL + 0j, Zq, 2 * np.pi * ts), Z0)
            ax_sm.plot(p1.real, p1.imag, color=theme.ACCENT, lw=2.5, label=f"λg/4 (Zq={Zq:.1f} Ω)")

            ax_pcb.add_patch(Rectangle((0, -W50 / 2), 8.0, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
            ax_pcb.add_patch(Rectangle((8.0, -Wq / 2), Lq, Wq, fc=theme.ACCENT2, ec="#fff2cc", lw=1.0))
            ax_pcb.add_patch(Rectangle((8.0 + Lq, -W50 / 2), 6.0, W50, fc=theme.COPPER, ec=theme.COPPER_LIGHT, lw=1.0))
            ax_pcb.text(8.0 + Lq / 2, max(Wq, W50) * 0.7, f"Zq={Zq:.1f} Ω\nW={Wq:.2f} mm, L={Lq:.2f} mm",
                        color=theme.ACCENT2, ha="center", fontsize=8.5, fontweight="bold")
            ax_pcb.set_xlim(-1, 15.0 + Lq)
            ym = max(Wq, W50, 2.0) * 1.8
            ax_pcb.set_ylim(-ym, ym)

            G_sw = np.array([M.gamma(M.zin_line(RL + 0j, Zq, 0.5 * np.pi * (ff / f0)), Z0) for ff in freqs])
            info = (f"<b>λg/4 Transformer (uses Re(Z_L)={RL:.1f} Ω):</b><br>"
                    f"<b>Z_q = √(Z₀·R_L):</b> <span style='color:{theme.ACCENT2}'>{Zq:.2f} Ω</span><br>"
                    f"<b>W_q:</b> {Wq:.2f} mm  ·  <b>L_q:</b> {Lq:.2f} mm")

        else:  # Lumped L-network
            sols = M.l_network(ZL, Z0)
            sol = sols[min(b_idx, len(sols) - 1)]
            t = np.linspace(0, 1, 70)
            if sol["topology"] == "series-first":
                p1 = ZL + 1j * t * sol["X"]
                p2 = 1.0 / (1.0 / p1[-1] + 1j * t * sol["B"])
            else:
                p1 = 1.0 / (1.0 / ZL + 1j * t * sol["B"])
                p2 = p1[-1] + 1j * t * sol["X"]
            ax_sm.plot(M.gamma(p1, Z0).real, M.gamma(p1, Z0).imag, color=theme.ACCENT2, lw=2.4, label="Step 1")
            ax_sm.plot(M.gamma(p2, Z0).real, M.gamma(p2, Z0).imag, color=theme.ACCENT, lw=2.4, label="Step 2")

            lv = M.lumped_values(sol["X"], sol["B"], f0)
            s_kind, s_val = lv["series"]
            p_kind, p_val = lv["shunt"]
            s_txt = f"{s_kind} = {s_val*1e9:.2f} nH" if s_kind == "L" else (f"{s_kind} = {s_val*1e12:.2f} pF" if s_kind == "C" else "—")
            p_txt = f"{p_kind} = {p_val*1e9:.2f} nH" if p_kind == "L" else (f"{p_kind} = {p_val*1e12:.2f} pF" if p_kind == "C" else "—")

            ax_pcb.text(0.5, 0.65, f"SMD L-Network ({sol['topology']})", color=theme.ACCENT, ha="center",
                        transform=ax_pcb.transAxes, fontsize=10, fontweight="bold")
            ax_pcb.text(0.5, 0.42, f"Series: {s_txt}   |   Shunt: {p_txt}", color=theme.TEXT, ha="center",
                        transform=ax_pcb.transAxes, fontsize=9.5)
            ax_pcb.text(0.5, 0.18, tr("Τοποθετήστε τα 0402 εξαρτήματα ακριβώς δίπλα στο pin!",
                                      "Place 0402 parts right at the RF pin to avoid parasitic trace phase!"),
                        color=theme.TEXT_DIM, ha="center", transform=ax_pcb.transAxes, fontsize=8)
            ax_pcb.set_xticks([])
            ax_pcb.set_yticks([])

            # Broadband sweep
            G_sw = []
            for ff in freqs:
                r = ff / f0
                X_f = sol["X"] * r if sol["X"] > 0 else (sol["X"] / r if sol["X"] < 0 else 0.0)
                B_f = sol["B"] * r if sol["B"] > 0 else (sol["B"] / r if sol["B"] < 0 else 0.0)
                G_sw.append(M.gamma(M.l_network_input(ZL, dict(sol, X=X_f, B=B_f)), Z0))
            G_sw = np.array(G_sw)
            info = (f"<b>SMD L-Network ({sol['topology']}):</b><br>"
                    f"<b>Series:</b> <span style='color:{theme.ACCENT2}'>{s_txt}</span><br>"
                    f"<b>Shunt:</b> <span style='color:{theme.ACCENT}'>{p_txt}</span>")

        ax_sm.set_title(tr("Διάγραμμα Smith (Z₀ = 50 Ω)", "Smith Chart (Z₀ = 50 Ω)"), fontsize=9.5)
        theme.legend(ax_sm, loc="lower left")

        ax_pcb.set_xlabel("mm")
        ax_pcb.set_title(tr("Φυσική Κάτοψη Χαλκού PCB", "Physical PCB Copper Layout"), fontsize=9.5)

        s11_db = 20 * np.log10(np.maximum(np.abs(G_sw), 1e-4))
        ax_bw.plot(freqs * 1e-9, s11_db, color=theme.ACCENT, lw=2.2, label="|S₁₁(f)| (dB)")
        ax_bw.axhline(-10.0, color=theme.ACCENT2, ls="--", lw=1.0, label="−10 dB (VSWR 2:1)")
        ax_bw.axvline(f0_ghz, color=theme.TEXT_DIM, ls=":", lw=0.9)
        ax_bw.set_ylim(-40, 2)
        ax_bw.set_xlabel("f (GHz)")
        ax_bw.set_ylabel("|S₁₁| (dB)")
        ax_bw.set_title(tr("Εύρος Ζώνης Προσαρμογής", "Matching Bandwidth"), fontsize=9.5)
        ax_bw.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax_bw, loc="lower left")

        # Estimate -10 dB fractional BW
        in_bw = freqs[s11_db <= -10.0]
        bw_pct = ((in_bw[-1] - in_bw[0]) / f0 * 100.0) if len(in_bw) > 2 else 0.0
        self.readout.setText(info + f"<br><b>−10 dB BW:</b> {bw_pct:.1f}%")
        self.canvas.refresh()

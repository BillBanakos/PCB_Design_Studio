"""
Ch. 1 — Be the Electron, Be the Wave: Live animated microstrip EM wave,
copper electron drift vs wave phase velocity, return current mirror,
forward/reflected decomposition, and standing-wave resonance.
"""

import numpy as np
from matplotlib.patches import Rectangle
from PySide6.QtCore import QTimer

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, combo, fslider, check, button
from ..core import theme, substrates as S, transmission_lines as TL, wave_1d as W1, guides
from ..core.i18n import tr

LOAD_PRESETS = [
    ("matched", "Προσαρμοσμένο (50 Ω — καθαρό οδεύον κύμα)", "Matched (50 Ω — pure traveling wave)", 50.0 + 0j),
    ("open", "Ανοιχτό άκρο (Z_L = ∞ — στάσιμο κύμα)", "Open circuit (Z_L = ∞ — standing wave)", np.inf),
    ("short", "Βραχυκύκλωμα (Z_L = 0 Ω — ανεστραμμένη ανάκλαση)", "Short circuit (Z_L = 0 Ω — inverted reflection)", 0.0 + 0j),
    ("low", "Χαμηλή εμπέδηση (Z_L = 18 Ω)", "Low impedance (Z_L = 18 Ω)", 18.0 + 0j),
    ("high", "Υψηλή εμπέδηση (Z_L = 150 Ω)", "High impedance (Z_L = 150 Ω)", 150.0 + 0j),
    ("cap", "Χωρητικό φορτίο (50 − j60 Ω)", "Capacitive load (50 − j60 Ω)", 50.0 - 60.0j),
    ("ind", "Επαγωγικό φορτίο (50 + j60 Ω)", "Inductive load (50 + j60 Ω)", 50.0 + 60.0j),
]


class WaveElectronPage(ModulePage):
    TITLE = ("Κεφ. 1 · Νιώσε το Κύμα & το Ηλεκτρόνιο στη Μικροταινία",
             "Ch. 1 · Be the Electron, Be the Wave on a Microstrip")
    SUBTITLE = ("Η ενέργεια ταξιδεύει στο ΔΙΗΛΕΚΤΡΙΚΟ ως ηλεκτρομαγνητικό κύμα (E × H) με ταχύτητα c/√ε_eff, "
                "ενώ τα ηλεκτρόνια του χαλκού απλώς ταλαντώνονται τοπικά με mm/s!",
                "Energy travels inside the DIELECTRIC as an EM wave (E × H) at v_p = c/√ε_eff, "
                "while copper electrons merely oscillate locally at mm/s!")

    def build_controls(self, form):
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self._params_changed, index=3)
        self.mode = combo(form, tr("Διέγερση:", "Excitation:"),
                          [tr("Συνεχές RF κύμα (Συντονισμός)", "Continuous RF Wave (Resonance)"),
                           tr("Παλμός (Χρονική διάδοση)", "Gaussian Pulse (Time-Domain)")],
                          self._params_changed)
        self.load = combo(form, tr("Φορτίο Z_L:", "Load Z_L:"),
                          [tr(a, b) for _, a, b, _ in LOAD_PRESETS], self._params_changed, index=1,
                          tooltips=[tr(*guides.WAVE_LOAD_GUIDES[k]) for k, *_ in LOAD_PRESETS])
        self.freq = fslider(form, tr("Συχνότητα f:", "Frequency f:"), 0.5, 15.0, 4.0, 2, " GHz", self._params_changed, 145)
        self.length = fslider(form, tr("Μήκος γραμμής L:", "Trace length L:"), 10.0, 120.0, 60.0, 1, " mm", self._params_changed, 110)
        self.speed = fslider(form, tr("Ταχύτητα animation:", "Animation speed:"), 0.1, 2.5, 1.0, 2, "×", None, 48)
        self.show_decomp = check(form, tr("Εμφάνιση V⁺ (εμπρός) & V⁻ (ανακλώμενο)", "Show V⁺ (forward) & V⁻ (reflected)"), True)
        self.show_e_arrows = check(form, tr("Διανύσματα E-field & H-field (⊙/⊗)", "Show E-field arrows & H-field (⊙/⊗)"), True)
        self.show_electrons = check(form, tr("Ηλεκτρόνια χαλκού + ρεύμα επιστροφής", "Show copper electrons + GND return"), True)

        button(form, tr("⏯ Παύση / Συνέχεια", "⏯ Pause / Resume"), self._toggle)
        button(form, tr("↺ Μηδενισμός χρόνου", "↺ Reset time"), self._reset_t, secondary=True)

        self.readout = theme.readout_label()
        form.addRow(self.readout)

        self.add_theory(tr(
            "<b>Κλειδί φυσικής:</b> Παρατηρήστε τα γαλάζια ηλεκτρόνια στον χαλκό: κινούνται ελάχιστα μπροστά-πίσω "
            "(ταχύτητα ολίσθησης ~0.05 mm/s!), αλλά «σπρώχνουν» το πεδίο E/H μέσα στο διηλεκτρικό με ταχύτητα "
            "<b>~1.5×10⁸ m/s</b> — σαν κύμα σε γήπεδο! Κάτω στον χαλκό της γείωσης (GND), τα ηλεκτρόνια κινούνται "
            "πάντα <i>αντίθετα</i> (ρεύμα επιστροφής). Βάλτε Z_L = Open ή Short για να δείτε στάσιμο κύμα συντονισμού!",
            "<b>Physics key:</b> Watch the cyan electrons in copper: they barely wiggle locally (drift velocity ~0.05 mm/s!), "
            "yet the EM wave (E & H fields) glides through the dielectric at <b>~1.5×10⁸ m/s</b> — like a stadium wave! "
            "In the bottom GND plane, return electrons always move opposite to the top trace. Switch Z_L to Open or Short "
            "to watch forward + reflected waves lock into standing-wave resonance!"
        ))

        self.phase_t = 0.0
        self.running = True
        self.timer = QTimer(self)
        self.timer.setInterval(38)
        self.timer.timeout.connect(self._tick)

    def build_canvas(self):
        self.canvas = MplCanvas(nrows=3, ncols=1, figsize=(9.6, 6.8))
        gs = self.canvas.fig.add_gridspec(3, 1, height_ratios=[1.45, 1.0, 0.9], hspace=0.38)
        for i in range(3):
            self.canvas.axes[i].set_subplotspec(gs[i, 0])
        self.canvas_container.addWidget(StyledNavToolbar(self.canvas, self))
        self.canvas_container.addWidget(self.canvas)

    def _toggle(self):
        self.running = not self.running
        if self.running:
            self.timer.start()
        else:
            self.timer.stop()

    def _reset_t(self):
        self.phase_t = 0.0
        self.update_plot()

    def _params_changed(self):
        self.update_plot()

    def showEvent(self, e):
        super().showEvent(e)
        if self.running:
            self.timer.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def _tick(self):
        self.phase_t += 0.045 * self.speed.value()
        self.update_plot()

    def update_plot(self):
        if not hasattr(self, "canvas"):
            return
        sub = S.get_substrate(self.sub.currentIndex())
        f_hz = self.freq.value() * 1e9
        L_mm = self.length.value()
        L_m = L_mm * 1e-3
        h_mm = sub.h_default_mm
        W50 = TL.synthesize_microstrip_width(50.0, h_mm, sub.er)
        ms = TL.microstrip_dispersive(W50, h_mm, sub.er, f_hz, tand=sub.tand)
        er_eff = float(ms["er_eff"])
        Z0 = float(ms["Z0"])
        vp = float(ms["vp"])
        lam_g_mm = float(ms["lam_g_mm"])
        alpha_np_m = float(ms["alpha_tot_dB_cm"]) * 100.0 / 8.685889638

        load_key = LOAD_PRESETS[self.load.currentIndex()][0]
        ZL = LOAD_PRESETS[self.load.currentIndex()][3]
        z_mm = np.linspace(0.0, L_mm, 320)
        z_m = z_mm * 1e-3

        is_pulse = self.mode.currentIndex() == 1
        mode_hint = (
            tr(" <i>(Παλμός: βλέπεις το πακέτο να ταξιδεύει δεξιά και την ανάκλαση να γυρίζει πίσω!)</i>",
               " <i>(Pulse mode: watch the wave packet fly right and any reflection bounce back!)</i>")
            if is_pulse else
            tr(" <i>(Συνεχές RF: κυανό/πορτοκαλί = πεδίο E, κουκκίδες = ηλεκτρόνια, ⊙/⊗ = πεδίο H)</i>",
               " <i>(CW RF: cyan/amber = E-field, dots = copper electrons, ⊙/⊗ = H-field)</i>")
        )
        self.set_visual_guide(tr(*guides.WAVE_LOAD_GUIDES[load_key]) + mode_hint)
        if is_pulse:
            t_trip = L_m / vp
            t_period = 2.6 * t_trip
            t_s = (self.phase_t * 0.28 * t_trip) % t_period
            w = W1.pulse_wave_on_line(z_m, t_s, Z0, ZL, er_eff,
                                      pulse_width_ns=max(0.12, 0.32 * t_trip * 1e9),
                                      alpha_np_m=alpha_np_m)
            V_env = None
            I_env = None
            vswr_txt = "—"
        else:
            t_s = self.phase_t / (2.0 * np.pi * f_hz)
            w = W1.harmonic_standing_wave(z_m, t_s, f_hz, Z0, ZL, er_eff, alpha_np_m=alpha_np_m)
            V_env = w["V_env"]
            I_env = w["I_env"]
            vswr_txt = f"{w['VSWR']:.2f}" if np.isfinite(w["VSWR"]) else "∞"

        V_tot = w["V_tot"]
        I_tot = w["I_tot"] * Z0  # normalized to V scale

        # ---- Panel 1: Physical Microstrip Side-View ("Be the Wave / Be the Electron") ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        # Dielectric glowing wave field mapped from V_tot(z) using dark PCB colormap!
        E_grid = np.tile(V_tot[None, :], (16, 1))
        ax0.imshow(E_grid, extent=[0, L_mm, 0.0, 1.0], aspect="auto",
                   cmap=theme.PCB_WAVE_CMAP, vmin=-1.8, vmax=1.8, alpha=0.92, origin="lower")

        # Draw bottom GND plane & top signal trace copper
        ax0.add_patch(Rectangle((0, -0.26), L_mm, 0.26, facecolor=theme.GND_METAL, edgecolor=theme.TEXT_DIM, lw=0.8))
        ax0.add_patch(Rectangle((0, 1.00), L_mm, 0.22, facecolor=theme.COPPER, edgecolor=theme.COPPER_LIGHT, lw=0.9))

        # E-field arrows + H-field symbols (⊙ out of page / ⊗ into page) inside dielectric!
        if self.show_e_arrows.isChecked():
            idx_a = np.linspace(8, len(z_mm) - 9, 24, dtype=int)
            for xi, vi, ii in zip(z_mm[idx_a], V_tot[idx_a], I_tot[idx_a]):
                mag = min(abs(vi), 1.8)
                if mag >= 0.08:
                    col = "#7afff3" if vi > 0 else "#ff8c66"
                    y_start = 0.96 if vi > 0 else 0.04
                    dy = (-0.84 if vi > 0 else 0.84) * min(mag / 1.15, 1.0)
                    ax0.annotate("", xy=(xi, y_start + dy), xytext=(xi, y_start),
                                 arrowprops=dict(arrowstyle="->", color=col, lw=1.0 + 1.0 * min(mag, 1.3), mutation_scale=10))
                if abs(ii) >= 0.18:
                    h_sym = "⊙" if ii > 0 else "⊗"
                    h_col = "#ffd166" if ii > 0 else "#c77dff"
                    ax0.text(xi, 0.50, h_sym, color=h_col, fontsize=8.5 + 2.5 * min(abs(ii), 1.4),
                             ha="center", va="center", alpha=0.9, fontweight="bold")

        # Copper electrons (top trace) & return electrons (bottom GND) oscillating locally!
        if self.show_electrons.isChecked():
            n_el = 28
            z_base = np.linspace(2.0, L_mm - 2.0, n_el)
            I_at = np.interp(z_base, z_mm, I_tot)
            disp = 0.018 * L_mm * np.clip(I_at, -1.6, 1.6)
            ax0.scatter(z_base - disp, np.full(n_el, 1.11), s=22, color="#66f7ff", edgecolors="#0b2430", lw=0.5, zorder=5)
            ax0.scatter(z_base + disp, np.full(n_el, -0.13), s=22, color="#ffb454", edgecolors="#2b1800", lw=0.5, zorder=5)

        # Clean non-overlapping labels above top copper & below bottom GND
        ax0.text(1.0, 1.32, tr("Πηγή (50 Ω)", "Source (50 Ω)"), color=theme.ACCENT, fontsize=8.5, fontweight="bold")
        ax0.text(L_mm - 1.0, 1.32, tr("Φορτίο Z_L", "Load Z_L"), color=theme.ACCENT3, fontsize=8.5, ha="right", fontweight="bold")
        ax0.text(L_mm * 0.5, 1.32, tr("Χαλκός σήματος (e⁻ ταλαντώνονται τοπικά)", "Signal Copper (e⁻ oscillate locally)"),
                 color=theme.COPPER_LIGHT, fontsize=8.0, ha="center", fontweight="bold")
        ax0.text(L_mm * 0.5, -0.40, tr("Επίπεδο Γείωσης GND (ρεύμα επιστροφής −I)", "Ground Plane GND (return current −I)"),
                 color=theme.TEXT_DIM, fontsize=8.0, ha="center", fontweight="bold")
        ax0.text(L_mm * 0.5, 0.16, f"{sub.name}  (ε_eff = {er_eff:.2f})  ·  ⊙/⊗ = H-field",
                 color="#ffffff", fontsize=8.0, ha="center", va="center", alpha=0.88,
                 bbox=dict(boxstyle="round,pad=0.18", fc="#0c1014", ec="none", alpha=0.6))

        ax0.set_xlim(0, L_mm)
        ax0.set_ylim(-0.48, 1.48)
        ax0.set_yticks([])
        ax0.set_title(tr("Διατομή μικροταινίας: Κύμα E & H στο διηλεκτρικό + Ηλεκτρόνια χαλκού",
                         "Microstrip Side View: E & H Wave in Dielectric + Copper Electrons"), fontsize=10)

        # ---- Panel 2: Voltage Wave V(z, t) ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        ax1.axhline(0, color=theme.GRID, lw=0.8)
        if self.show_decomp.isChecked():
            ax1.plot(z_mm, w["V_plus"], color=theme.ACCENT4, lw=1.2, ls="--", alpha=0.75, label="V⁺ (forward)")
            ax1.plot(z_mm, w["V_minus"], color=theme.ACCENT3, lw=1.2, ls=":", alpha=0.85, label="V⁻ (reflected)")
        if V_env is not None:
            ax1.plot(z_mm, V_env, color=theme.ACCENT2, lw=1.1, ls="-.", alpha=0.75, label="|V(z)| env")
            ax1.plot(z_mm, -V_env, color=theme.ACCENT2, lw=1.1, ls="-.", alpha=0.75)
        ax1.plot(z_mm, V_tot, color=theme.ACCENT, lw=2.3, label="V(z, t)")
        ax1.set_xlim(0, L_mm)
        ax1.set_ylim(-2.15, 2.15)
        ax1.set_ylabel("V / V₀")
        ax1.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper right", ncol=4)

        # ---- Panel 3: Current Wave I(z, t) ----
        ax2 = self.canvas.axes[2]
        ax2.clear()
        ax2.axhline(0, color=theme.GRID, lw=0.8)
        if I_env is not None:
            ax2.plot(z_mm, I_env * Z0, color=theme.ACCENT2, lw=1.0, ls="-.", alpha=0.65)
            ax2.plot(z_mm, -I_env * Z0, color=theme.ACCENT2, lw=1.0, ls="-.", alpha=0.65)
        ax2.fill_between(z_mm, 0, I_tot, color=theme.ACCENT2, alpha=0.22)
        ax2.plot(z_mm, I_tot, color=theme.ACCENT2, lw=2.0, label="I(z, t) · Z₀")
        ax2.set_xlim(0, L_mm)
        ax2.set_ylim(-2.15, 2.15)
        ax2.set_xlabel(tr("Θέση κατά μήκος της γραμμής z (mm)", "Position along trace z (mm)"))
        ax2.set_ylabel("I·Z₀ / V₀")
        ax2.grid(color=theme.GRID, alpha=0.25)
        theme.legend(ax2, loc="upper right")

        # Live physics readout (Electron Drift Speed vs EM Wave Speed!)
        v_drift = W1.electron_drift_velocity(0.02, W50, 0.035)  # 1V / 50 Ω = 20 mA
        ratio_speed = vp / max(v_drift, 1e-12)
        n_lam = L_mm / lam_g_mm
        self.readout.setText(
            f"<b>v_wave (EM):</b> <span style='color:{theme.ACCENT}'>{vp/1e8:.3f} × 10⁸ m/s</span> "
            f"({vp/S.C0*100:.1f}% c₀)<br>"
            f"<b>v_drift (e⁻ @ 20 mA):</b> <span style='color:{theme.ACCENT2}'>{v_drift*1e3:.4f} mm/s</span> "
            f"(<span style='color:{theme.ACCENT3}'>{ratio_speed:.1e}× slower!</span>)<br>"
            f"<b>λg:</b> {lam_g_mm:.2f} mm  ·  <b>L / λg:</b> {n_lam:.2f} λg<br>"
            f"<b>|Γ_L|:</b> {abs(w['Gamma_L']):.3f}  ·  <b>VSWR:</b> {vswr_txt}  ·  <b>W₅₀:</b> {W50:.2f} mm"
        )
        self.canvas.refresh()

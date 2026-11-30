"""
Ch. 5 — Step-by-Step LaTeX Derivations for RF PCB Design & Signal Integrity.
"""

import numpy as np

from ..core.mpl_canvas import ModulePage, combo, fslider
from ..core.equation import EquationView
from ..core import substrates as S, transmission_lines as TL, discontinuities as D
from ..core.i18n import tr


class DerivationPage(ModulePage):
    TITLE = ("Κεφ. 5 · Βήμα-προς-Βήμα Παραγωγές (LaTeX)",
             "Ch. 5 · Step-by-Step PCB Equations (LaTeX)")
    SUBTITLE = ("Δείτε ζωντανά κάθε εξίσωση με τις δικές σας παραμέτρους — ιδανικό για προβολή στην τάξη (F5).",
                "Walk through each RF PCB formula dynamically plugged with your live parameters — ideal for classroom projection (F5).")

    def build_controls(self, form):
        self.topic = combo(form, tr("Εξίσωση / Θέμα:", "Topic:"),
                           [tr("1. Μικροταινία Z₀, ε_eff & λg", "1. Microstrip Z₀, ε_eff & λg"),
                            tr("2. Επιδερμικό βάθος δ & Απώλειες", "2. Skin Depth δ & Conductor/Dielectric Loss"),
                            tr("3. Ανάκλαση Γ, Return Loss & TDR", "3. Reflection Γ, Return Loss & TDR Resolution"),
                            tr("4. Συντονισμός Via Stub λ/4", "4. Via Stub λ/4 Notch Resonance"),
                            tr("5. Διαφορικό Skew & Common-Mode S_cd21", "5. Differential Skew & Mode Conversion S_cd21")],
                           self.update_plot)
        self.sub = combo(form, tr("Υπόστρωμα:", "Substrate:"), S.substrate_names(), self.update_plot, index=3)
        self.freq = fslider(form, "f (GHz):", 0.5, 25.0, 5.8, 2, " GHz", self.update_plot, 245)
        self.val1 = fslider(form, tr("Παράμετρος A (W / L_stub / Z₂ / Δt):", "Param A (W / L_stub / Z₂ / Δt):"),
                            0.2, 100.0, 1.1, 2, "", self.update_plot, 200)

    def build_canvas(self):
        self.eq = EquationView(figsize=(8.6, 5.8))
        self.canvas_container.addWidget(self.eq)

    def update_plot(self):
        if not hasattr(self, "eq"):
            return
        idx = self.topic.currentIndex()
        sub = S.get_substrate(self.sub.currentIndex())
        f_ghz = self.freq.value()
        f_hz = f_ghz * 1e9
        h = sub.h_default_mm
        pA = self.val1.value()

        if idx == 0:
            W = min(max(pA, 0.2), 5.0)
            st = TL.microstrip_static(W, h, sub.er)
            lam_g = (st["vp"] / f_hz) * 1e3
            lines = [
                (tr("Μικροταινία — Ενεργός ε_eff, v_p, λg & Z₀", "Microstrip — Effective ε_eff, v_p, λg & Z₀"), "title"),
                (r"$\varepsilon_{\mathrm{eff}} \approx \frac{\varepsilon_r + 1}{2} + \frac{\varepsilon_r - 1}{2}\left(1 + \frac{12h}{W}\right)^{-1/2}$", "eq"),
                (rf"$W/h = {W:.2f}/{h:.3f} = {W/h:.2f},\quad \varepsilon_r = {sub.er:.2f} \;\Rightarrow\; \varepsilon_{{\mathrm{{eff}}}} = {st['er_eff']:.3f}$", "sub"),
                (r"$v_p = \frac{c_0}{\sqrt{\varepsilon_{\mathrm{eff}}}},\qquad \lambda_g = \frac{v_p}{f}$", "eq"),
                (rf"$v_p = {st['vp']/1e8:.3f}\times 10^8\;\mathrm{{m/s}},\quad \lambda_g({f_ghz:.2f}\;\mathrm{{GHz}}) = {lam_g:.2f}\;\mathrm{{mm}}$", "sub"),
                (rf"$Z_0 = {st['Z0']:.2f}\;\Omega \quad (C' = {st['C_pF_m']:.1f}\;\mathrm{{pF/m}},\; L' = {st['L_nH_m']:.0f}\;\mathrm{{nH/m}})$", "result"),
            ]
        elif idx == 1:
            W50 = TL.synthesize_microstrip_width(50.0, h, sub.er)
            ms = TL.microstrip_dispersive(W50, h, sub.er, f_hz, tand=sub.tand, rq_um=1.5)
            delta_um = TL.skin_depth(f_hz) * 1e6
            ksr = TL.roughness_factor(f_hz, 1.5)
            lines = [
                (tr("Επιδερμικό Βάθος, Τραχύτητα & Απώλειες PCB", "Skin Depth, Roughness & PCB Attenuation"), "title"),
                (r"$\delta = \frac{1}{\sqrt{\pi f \mu_0 \sigma}},\qquad K_{SR} = 1 + \frac{2}{\pi}\arctan\!\left(1.4\left(\frac{R_q}{\delta}\right)^2\right)$", "eq"),
                (rf"$f = {f_ghz:.2f}\;\mathrm{{GHz}} \;\Rightarrow\; \delta = {delta_um:.2f}\;\mu\mathrm{{m}},\quad K_{{SR}}(1.5\,\mu\mathrm{{m}}) = {ksr:.2f}\times$", "sub"),
                (r"$\alpha_d = \frac{\pi f \sqrt{\varepsilon_{\mathrm{eff}}}}{c_0}\,\frac{\varepsilon_r(\varepsilon_{\mathrm{eff}}-1)}{\varepsilon_{\mathrm{eff}}(\varepsilon_r-1)}\,\tan\delta$", "eq"),
                (rf"$\alpha_c = {float(ms['alpha_c_dB_cm']):.3f}\;\mathrm{{dB/cm}},\quad \alpha_d = {float(ms['alpha_d_dB_cm']):.3f}\;\mathrm{{dB/cm}}$", "sub"),
                (rf"$\alpha_{{\mathrm{{tot}}}} = {float(ms['alpha_tot_dB_cm']):.3f}\;\mathrm{{dB/cm}} \;\;({float(ms['alpha_tot_dB_cm'])*10:.2f}\;\mathrm{{dB / 10\,cm}})$", "result"),
            ]
        elif idx == 2:
            Z2 = max(10.0, min(pA if pA > 10 else 75.0, 150.0))
            gam = (Z2 - 50.0) / (Z2 + 50.0)
            rl = -20.0 * np.log10(max(abs(gam), 1e-6))
            vp = S.C0 / np.sqrt(sub.er * 0.78 + 0.22)
            dx_mm = 0.5 * vp * 50e-12 * 1e3
            lines = [
                (tr("Ανάκλαση Γ, Return Loss & Διακριτική Ικανότητα TDR", "Reflection Γ, Return Loss & TDR Resolution"), "title"),
                (r"$\Gamma = \frac{Z_2 - Z_0}{Z_2 + Z_0},\qquad \mathrm{RL} = -20\log_{10}|\Gamma|$", "eq"),
                (rf"$Z_0 = 50\;\Omega,\; Z_2 = {Z2:.1f}\;\Omega \;\Rightarrow\; \Gamma = {gam:+.3f},\quad \mathrm{{RL}} = {rl:.2f}\;\mathrm{{dB}}$", "sub"),
                (r"$\Delta x_{\mathrm{TDR}} \approx \frac{1}{2}\,v_p\,t_r$", "eq"),
                (rf"$t_r = 50\;\mathrm{{ps}},\; v_p = {vp/1e8:.2f}\times 10^8\;\mathrm{{m/s}} \;\Rightarrow\; \Delta x = {dx_mm:.2f}\;\mathrm{{mm}}$", "result"),
            ]
        elif idx == 3:
            Ls = np.clip(pA, 0.3, 4.0)
            f_n = S.C0 / (4.0 * Ls * 1e-3 * np.sqrt(sub.er)) * 1e-9
            lines = [
                (tr("Παγίδα Συντονισμού Via Stub (Ανοιχτό λ/4)", "Via Stub λ/4 Open-Stub Resonance"), "title"),
                (r"$Z_{\mathrm{stub}}(f) = -j Z_{0,\mathrm{stub}}\cot\!\left(\frac{2\pi f \sqrt{\varepsilon_r}}{c_0}L_{\mathrm{stub}}\right)$", "eq"),
                (r"$Z_{\mathrm{stub}} = 0 \iff \beta L_{\mathrm{stub}} = \frac{\pi}{2} \iff f_{\mathrm{notch}} = \frac{c_0}{4\,L_{\mathrm{stub}}\,\sqrt{\varepsilon_r}}$", "eq"),
                (rf"$L_{{\mathrm{{stub}}}} = {Ls:.2f}\;\mathrm{{mm}},\quad \varepsilon_r = {sub.er:.2f}$", "sub"),
                (rf"$f_{{\mathrm{{notch}}}} = {f_n:.2f}\;\mathrm{{GHz}}$", "result"),
            ]
        else:
            dt_ps = np.clip(pA, 5.0, 100.0)
            scd = abs(np.sin(np.pi * f_hz * dt_ps * 1e-12))
            f_100 = 1.0 / (2.0 * dt_ps * 1e-12) * 1e-9
            lines = [
                (tr("Ασυμμετρία Διαφορικού Ζεύγους & Μετατροπή EMI", "Differential Skew & Common-Mode Conversion"), "title"),
                (r"$|S_{cd21}(f)| = \left|\sin(\pi\,f\,\Delta t)\right|$", "eq"),
                (rf"$\Delta t = {dt_ps:.1f}\;\mathrm{{ps}},\; f = {f_ghz:.2f}\;\mathrm{{GHz}} \;\Rightarrow\; |S_{{cd21}}| = {scd:.3f}\;({20*np.log10(max(scd,1e-4)):.1f}\;\mathrm{{dB}})$", "sub"),
                (r"$100\%\;\mathrm{Common\text{-}Mode} \iff f_{\mathrm{max}} = \frac{1}{2\,\Delta t}$", "eq"),
                (rf"$f_{{\mathrm{{max}}}} = {f_100:.2f}\;\mathrm{{GHz}}$", "result"),
            ]

        self.eq.show_lines(lines)

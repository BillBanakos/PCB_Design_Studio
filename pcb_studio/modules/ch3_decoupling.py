"""
Ch. 3 — Decoupling Capacitors, Mounting Loop Inductance & PDN Anti-Resonance.

Explains two critical real-world PCB power integrity lessons:
  1. Why a 100 nF decoupling cap placed 15 mm away on thin traces fails above 20 MHz
     (mounting trace + via loop inductance shifts SRF way down!).
  2. Why mixing parallel capacitors (10 μF + 100 nF + 1 nF) with low ESR creates
     sharp ANTI-RESONANCE impedance spikes between their SRFs!
"""

import numpy as np
from matplotlib.patches import Rectangle, Circle

from ..core.mpl_canvas import MplCanvas, ModulePage, StyledNavToolbar, fslider, ispin, check
from ..core import theme, discontinuities as D
from ..core.i18n import tr


class DecouplingPDNPage(ModulePage):
    TITLE = ("Κεφ. 3 · Πυκνωτές Αποσύζευξης (Decoupling), Loop Inductance & PDN",
             "Ch. 3 · Decoupling Capacitors, Loop Inductance & PDN Anti-Resonance")
    SUBTITLE = ("Ένας πυκνωτής 100 nF 15 mm μακριά από το IC με λεπτές γραμμές γίνεται ΠΗΝΙΟ πάνω από 20 MHz! "
                "Δείτε τη διαφορά Via-in-Pad vs. μακριά γραμμή και τις επικίνδυνες κορυφές αντι-συντονισμού.",
                "A 100 nF decoupling cap placed 15 mm from an IC on thin traces turns into an INDUCTOR above 20 MHz! "
                "Compare tight via-in-pad vs. long trace placement and watch PDN anti-resonance spikes live.")

    def build_controls(self, form):
        self.trace_l = fslider(form, tr("Μήκος γραμμής έως IC / vias:", "Mounting trace length:"),
                               0.3, 20.0, 8.0, 1, " mm", self.update_plot, 197)
        self.trace_w = fslider(form, tr("Πλάτος γραμμής τροφοδοσίας:", "Mounting trace width:"),
                               0.15, 1.5, 0.25, 2, " mm", self.update_plot, 135)
        self.via_h = fslider(form, tr("Βάθος via έως επίπεδο GND:", "Via depth to GND plane:"),
                             0.15, 1.6, 0.80, 2, " mm", self.update_plot, 145)
        self.n_100n = ispin(form, tr("Πλήθος 100 nF (0402):", "Qty 100 nF (0402):"), 0, 12, 2, self.update_plot)
        self.n_1n = ispin(form, tr("Πλήθος 1 nF (0402):", "Qty 1 nF (0402):"), 0, 12, 2, self.update_plot)
        self.add_bulk = check(form, tr("Συμπερίληψη Bulk 10 μF (0805)", "Include Bulk 10 μF (0805)"), True, self.update_plot)
        self.esr = fslider(form, tr("ESR πυκνωτών (χαμηλό ⇒ anti-res!):", "Cap ESR (low ⇒ anti-res peaks!):"),
                           2.0, 150.0, 15.0, 0, " mΩ", self.update_plot, 148)

        self.readout = theme.readout_label()
        form.addRow(self.readout)
        self.add_theory(tr(
            "<b>Γιατί αποτυγχάνει η «παλιά» συμβουλή;</b> Πάνω από τη συχνότητα αυτο-συντονισμού "
            "<b>SRF = 1/(2π√(LC))</b>, ο πυκνωτής συμπεριφέρεται σαν πηνίο! Το <b>L_mount</b> της γραμμής & των vias "
            "είναι συχνά 5–10× μεγαλύτερο από το ESL του ίδιου του πυκνωτή!<br>"
            "• <b>Καλύτερη πρακτική:</b> Βάλτε το GND/VCC via <i>κολλητά</i> στα pads του πυκνωτή, με φαρδύ χαλκό και "
            "χρησιμοποιήστε παράλληλους όμοιους πυκνωτές χαμηλού ESL.",
            "<b>Why bad placement ruins decoupling:</b> Above self-resonant frequency <b>SRF = 1/(2π√(LC))</b>, "
            "a capacitor acts as an inductor! Mounting trace + via inductance <b>L_mount</b> is often 5–10× larger "
            "than the capacitor's own package ESL!<br>"
            "• <b>Best practice:</b> Drop wide short stubs / via-in-pad right at the cap pads, keep planes close to the IC, "
            "and watch out for parallel anti-resonance spikes between different cap values!"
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
        freqs = np.logspace(5, 9.2, 500)  # 100 kHz -> 1.6 GHz
        esr = self.esr.value()
        caps = []
        if self.add_bulk.isChecked():
            caps.append({"C_nF": 10000.0, "ESR_mohm": max(esr, 20.0), "ESL_nH": 0.9, "qty": 1, "label": "10 μF Bulk"})
        if self.n_100n.value() > 0:
            caps.append({"C_nF": 100.0, "ESR_mohm": esr, "ESL_nH": 0.45, "qty": self.n_100n.value(),
                         "label": f"{self.n_100n.value()}× 100 nF"})
        if self.n_1n.value() > 0:
            caps.append({"C_nF": 1.0, "ESR_mohm": esr * 1.2, "ESL_nH": 0.40, "qty": self.n_1n.value(),
                         "label": f"{self.n_1n.value()}× 1 nF"})

        res = D.pdn_impedance(freqs, caps, trace_len_mm=self.trace_l.value(),
                              trace_w_mm=self.trace_w.value(), via_h_mm=self.via_h.value())
        res_good = D.pdn_impedance(freqs, caps, trace_len_mm=0.4, trace_w_mm=1.0, via_h_mm=0.2)

        # ---- Panel 0: Visual Top-Down Placement (BAD Long Loop vs GOOD Tight Via-in-Pad) ----
        ax0 = self.canvas.axes[0]
        ax0.clear()
        L_vis = min(self.trace_l.value(), 18.0)
        # Draw IC package on left
        ax0.add_patch(Rectangle((0, 2.0), 4.0, 6.0, fc="#2d3340", ec=theme.TEXT, lw=1.2))
        ax0.text(2.0, 5.0, "IC\nVCC/GND", color=theme.TEXT, ha="center", va="center", fontsize=9, fontweight="bold")
        # Trace from IC pins to decoupling capacitor
        tw_vis = np.clip(self.trace_w.value() * 0.9, 0.18, 1.0)
        ax0.add_patch(Rectangle((4.0, 6.2 - tw_vis / 2), L_vis, tw_vis, fc=theme.COPPER, ec="none"))
        ax0.add_patch(Rectangle((4.0, 3.8 - tw_vis / 2), L_vis, tw_vis, fc=theme.GND_METAL, ec="none"))
        # Highlight magnetic flux loop area!
        bad_loop = self.trace_l.value() > 2.5
        ax0.add_patch(Rectangle((4.0, 3.8), L_vis, 2.4, fc=theme.DANGER if bad_loop else theme.GOOD,
                                alpha=0.22, ec=theme.DANGER if bad_loop else theme.GOOD, ls="--", lw=1.2))
        ax0.text(4.0 + L_vis / 2, 5.0, f"Loop L\n{res['L_mount_nH']:.1f} nH",
                 color=theme.DANGER if bad_loop else theme.GOOD, ha="center", va="center", fontsize=8.5, fontweight="bold")
        # Capacitor body
        cx = 4.0 + L_vis
        ax0.add_patch(Rectangle((cx, 3.4), 1.8, 3.2, fc="#c89c52", ec="#ffe0a3", lw=1.1, zorder=5))
        ax0.text(cx + 0.9, 5.0, "C", color="#101216", ha="center", va="center", fontsize=10, fontweight="bold", zorder=6)
        # Vias next to cap
        ax0.add_patch(Circle((cx + 2.4, 6.2), 0.45, fc=theme.ACCENT2, ec="#ffffff", lw=0.8, zorder=6))
        ax0.add_patch(Circle((cx + 2.4, 3.8), 0.45, fc=theme.ACCENT4, ec="#ffffff", lw=0.8, zorder=6))
        ax0.text(cx + 2.4, 7.2, "VCC via", color=theme.ACCENT2, fontsize=7.5, ha="center")
        ax0.text(cx + 2.4, 2.6, "GND via", color=theme.ACCENT4, fontsize=7.5, ha="center")
        ax0.set_xlim(-0.5, max(12.0, cx + 4.0))
        ax0.set_ylim(1.0, 9.0)
        ax0.set_yticks([])
        ax0.set_xlabel("mm")
        ax0.set_title(tr("Γεωμετρία Βρόχου Αποσύζευξης (Loop Area)", "Decoupling Loop Geometry"), fontsize=9.5)

        # ---- Panel 1: PDN Impedance |Z_PDN(f)| ----
        ax1 = self.canvas.axes[1]
        ax1.clear()
        f_mhz = freqs * 1e-6
        for lbl, zc in res["Z_each"]:
            ax1.loglog(f_mhz, np.abs(zc), lw=1.0, ls=":", alpha=0.65, label=lbl)
        ax1.loglog(f_mhz, np.abs(res_good["Z_tot"]), color=theme.GOOD, lw=1.7, ls="--",
                   label=tr("✓ ΚΑΛΗ τοποθέτηση (Via-in-Pad, 0.4 mm)", "✓ GOOD Placement (Via-in-Pad, 0.4 mm)"))
        ax1.loglog(f_mhz, np.abs(res["Z_tot"]), color=theme.DANGER if bad_loop else theme.ACCENT, lw=2.5,
                   label=tr("Τρέχουσα |Z_PDN(f)|", "Current |Z_PDN(f)|"))
        ax1.axhline(0.10, color=theme.ACCENT2, ls="-.", lw=1.1, label="Z_target = 0.1 Ω")
        ax1.set_xlim(0.1, 1500)
        ax1.set_ylim(0.005, 50)
        ax1.set_xlabel("f (MHz)")
        ax1.set_ylabel("|Z_PDN| (Ω)")
        ax1.set_title(tr("Εμπέδηση PDN: SRF & Κορυφές Αντι-Συντονισμού",
                         "PDN Impedance |Z_PDN(f)|: SRF & Anti-Resonance Peaks"), fontsize=9.5)
        ax1.grid(True, which="both", color=theme.GRID, alpha=0.25)
        theme.legend(ax1, loc="upper left", ncol=2)

        m_band = (f_mhz >= 1.0) & (f_mhz <= 200.0)
        z_max = float(np.max(np.abs(res["Z_tot"][m_band])))
        f_worst = float(f_mhz[m_band][np.argmax(np.abs(res["Z_tot"][m_band]))])
        badge = theme.badge_html(z_max < 0.25, tr("✓ Χαμηλή εμπέδηση PDN", "✓ Clean low-Z PDN"),
                                 tr("✗ Αποτυχία αποσύζευξης (υψηλή L / anti-res!)", "✗ Poor Decoupling (High L / Anti-Res!)"))
        self.readout.setText(
            f"<b>L_mount ({tr('γραμμή+via', 'trace+via')}):</b> "
            f"<span style='color:{theme.DANGER if bad_loop else theme.GOOD}'>{res['L_mount_nH']:.2f} nH</span> "
            f"(ideal: {res_good['L_mount_nH']:.2f} nH)<br>"
            f"<b>{tr('Μέγιστο |Z_PDN| (1–200 MHz)', 'Worst |Z_PDN| (1–200 MHz)')}:</b> "
            f"<b>{z_max:.3f} Ω</b> @ {f_worst:.1f} MHz<br>{badge}"
        )
        self.canvas.refresh()

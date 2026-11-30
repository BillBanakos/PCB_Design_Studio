"""
Ch. 5 — Interactive RF PCB & Signal Integrity Practice Quiz.
"""

import random
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from ..core.mpl_canvas import ModulePage, button
from ..core import theme
from ..core.i18n import tr

QUESTIONS = [
    (
        ("Πού ταξιδεύει πραγματικά η ηλεκτρομαγνητική ενέργεια σε μια μικροταινία PCB;",
         "Where does electromagnetic signal energy actually travel on a PCB microstrip?"),
        [
            ("Μέσα στο διηλεκτρικό (& κροσσούς αέρα) ως πεδία E × H, οδηγούμενη από τον χαλκό",
             "Inside the dielectric (& air fringing) as E × H fields, guided by the copper"),
            ("Μέσα στον πυρήνα των ηλεκτρονίων χαλκού που τρέχουν με ταχύτητα φωτός",
             "Carried by copper electrons sprinting down the center of the trace at light speed"),
            ("Μόνο στην πάνω επιφάνεια του χαλκού",
             "Only on the top air-facing surface of the trace"),
            ("Μόνο στο επίπεδο τροφοδοσίας VCC",
             "Only through the VCC power plane"),
        ],
        0,
        ("Τα ηλεκτρόνια κινούνται με ~0.05 mm/s! Η ενέργεια (διάνυσμα Poynting S = E × H) ταξιδεύει στον χώρο ανάμεσα στη γραμμή και τη γείωση με ταχύτητα c/√ε_eff.",
         "Electrons drift at ~0.05 mm/s! Energy (Poynting flux S = E × H) glides through the dielectric between trace and GND at c/√ε_eff."),
    ),
    (
        ("Πού ρέει το ρεύμα επιστροφής ενός σήματος 500 MHz πάνω από συνεχές επίπεδο GND;",
         "Where does the return current of a 500 MHz signal flow in a solid GND plane?"),
        [
            ("Ακριβώς κάτω από τη γραμμή σήματος (ελάχιστη αυτεπαγωγή βρόχου L)",
             "Directly underneath the signal trace (path of least loop inductance L)"),
            ("Σε ευθεία γραμμή από τον δέκτη στην πηγή (ελάχιστη αντίσταση R)",
             "In a geometric straight line from receiver to source (least resistance R)"),
            ("Ομοιόμορφα σε όλη την πλακέτα",
             "Uniformly spread across the entire board"),
            ("Μόνο γύρω από την περίμετρο της πλακέτας",
             "Only around the board perimeter"),
        ],
        0,
        ("Πάνω από ~100 kHz, η ωμική αντίσταση χάνει από την αυτεπαγωγή ωL, οπότε το ρεύμα επιστροφής ακολουθεί πιστά τη σκιά της γραμμής σήματος!",
         "Above ~100 kHz, ωL dominates R, so return current tightly hugs the shadow of the signal trace!"),
    ),
    (
        ("Τι συμβαίνει όταν μια γραμμή υψηλής ταχύτητας διασχίζει σχισμή στο επίπεδο γείωσης (Split GND);",
         "What happens when a high-speed trace crosses a split/slot in its reference ground plane?"),
        [
            ("Μεγάλη αυτεπαγωγή βρόχου, επαγωγική αιχμή TDR και πλευρική ακτινοβολία EMI από τη σχισμή",
             "Large loop inductance, inductive TDR spike, and sideways slot-antenna EMI radiation"),
            ("Βελτιώνεται η απομόνωση και μειώνεται ο θόρυβος",
             "Better isolation and lower EMI"),
            ("Χωρητική βύθιση στο TDR κάτω από 50 Ω",
             "A capacitive dip below 50 Ω on the TDR"),
            ("Δεν αλλάζει τίποτα αν η γραμμή έχει σωστό πλάτος W",
             "Nothing changes as long as trace width W is correct"),
        ],
        0,
        ("Η σχισμή κόβει το ρεύμα επιστροφής, φτιάχνει τεράστιο βρόχο L και μετατρέπει τη σχισμή σε κεραία EMI!",
         "The slot severs return current, creating a huge inductive loop and turning the slot into an EMI antenna!"),
    ),
    (
        ("Γιατί σε καθαρό Stripline (ανάμεσα σε 2 GND planes) το Far-End Crosstalk (FEXT) μηδενίζεται;",
         "Why does Far-End Crosstalk (FEXT) cancel to zero in homogeneous Stripline?"),
        [
            ("Επειδή v_even = v_odd (ομοιογενές διηλεκτρικό ⇒ χωρητική & επαγωγική σύζευξη αλληλοαναιρούνται)",
             "Because v_even = v_odd (homogeneous dielectric ⇒ capacitive & inductive coupling cancel)"),
            ("Επειδή το Stripline δεν έχει καθόλου αμοιβαία χωρητικότητα C_m",
             "Because Stripline has zero mutual capacitance C_m"),
            ("Επειδή το Stripline κόβει όλες τις υψηλές συχνότητες",
             "Because Stripline blocks all high frequencies"),
            ("Δεν μηδενίζεται — το Stripline έχει μεγαλύτερο FEXT από το Microstrip",
             "It doesn't — Stripline has worse FEXT than Microstrip"),
        ],
        0,
        ("Στο Microstrip μέρος του πεδίου είναι στον αέρα ⇒ ε_odd < ε_even ⇒ v_odd > v_even ⇒ ισχυρό FEXT. Στο Stripline ε_odd = ε_even = εr ⇒ FEXT = 0!",
         "In Microstrip, air fringing makes ε_odd < ε_even ⇒ v_odd > v_even ⇒ strong FEXT. In Stripline, ε_odd = ε_even = εr ⇒ FEXT = 0!"),
    ),
    (
        ("Τι κάνει ένα ΑΓΕΙΩΤΟ (floating / un-stitched) guard trace ανάμεσα σε δύο γραμμές σήματος;",
         "What does an UN-STITCHED (floating) copper guard trace between two signal lines do?"),
        [
            ("Μπορεί να ΧΕΙΡΟΤΕΡΕΨΕΙ το crosstalk δρώντας ως συντονιζόμενη γέφυρα σύζευξης!",
             "It can make crosstalk WORSE by acting as a resonant coupling bridge!"),
            ("Μειώνει πάντα το crosstalk κατά 20 dB",
             "It always reduces crosstalk by 20 dB"),
            ("Μηδενίζει το NEXT σε όλες τις συχνότητες",
             "It eliminates NEXT at all frequencies"),
            ("Αυξάνει το Z₀ των δύο γραμμών",
             "It raises the Z₀ of both traces"),
        ],
        0,
        ("Ένα guard trace λειτουργεί ΜΟΝΟ αν γειωθεί με πυκνά stitching vias (< λ/10). Αγείωτο, μεταφέρει θόρυβο και συντονίζει!",
         "A guard trace only shields when heavily stitched to GND (< λ/10). Floating copper couples noise and rings!"),
    ),
    (
        ("Ποια είναι η επίδραση ενός αχρησιμοποίητου via stub μήκους L_stub;",
         "What is the primary RF/SI effect of an unused via stub of length L_stub?"),
        [
            ("Βαθιά παγίδα (notch) στο S₂₁ στη συχνότητα λ/4: f = c / (4 · L_stub · √εr)",
             "A deep S₂₁ notch at its quarter-wave resonance: f = c / (4 · L_stub · √εr)"),
            ("Μόνο μικρή αύξηση της DC αντίστασης",
             "Only a tiny increase in DC resistance"),
            ("Ενίσχυση του σήματος στα 10 GHz",
             "Signal amplification at 10 GHz"),
            ("Μηδενίζει τις διηλεκτρικές απώλειες",
             "Eliminates dielectric loss"),
        ],
        0,
        ("Το ανοιχτό stub μετασχηματίζει το ανοιχτό άκρο (∞) σε βραχυκύκλωμα (0 Ω) όταν L_stub = λg/4! Λύση: Backdrilling ή blind vias.",
         "An open stub transforms an open end (∞) into a dead short (0 Ω) at L_stub = λg/4! Fix: backdrilling or blind vias."),
    ),
    (
        ("Τι παθαίνει το γρήγορο μέτωπο σε έναν πολύ στενό μαίανδρο ισομήκυνσης (gap S < 1.5W);",
         "What happens to a fast edge in a tightly packed serpentine delay line (gap S < 1.5W)?"),
        [
            ("Αυτο-σύζευξη μεταξύ σκελών ⇒ το σήμα «κόβει δρόμο» και φτάνει ΝΩΡΙΤΕΡΑ με παραμόρφωση!",
             "Self-coupling across legs ⇒ the edge shortcuts across and arrives EARLY with stair-step distortion!"),
            ("Φτάνει ακριβώς στην ιδανική γεωμετρική καθυστέρηση",
             "It arrives at the exact ideal geometric delay"),
            ("Φτάνει πολύ πιο αργά από το υπολογισμένο",
             "It arrives much later than calculated"),
            ("Βελτιώνεται ο χρόνος ανόδου t_r",
             "The rise time t_r becomes sharper"),
        ],
        0,
        ("Κρατήστε διάκενο S ≥ 3W (ή 3H) ανάμεσα στα παράλληλα σκέλη μαιάνδρου!",
         "Keep spacing S ≥ 3W (or 3H) between parallel meander legs to prevent accordion self-coupling!"),
    ),
    (
        ("Πώς επηρεάζει η μάσκα συγκόλλησης (solder mask, εr≈3.3) μια μικροταινία 50 Ω;",
         "How does solder mask (εr≈3.3) over a bare 50 Ω microstrip affect its parameters?"),
        [
            ("Αυξάνει το ε_eff και ρίχνει το Z₀ κατά ~2–4 Ω",
             "Increases ε_eff and lowers Z₀ by ~2–4 Ω"),
            ("Μειώνει το ε_eff και ανεβάζει το Z₀",
             "Decreases ε_eff and raises Z₀"),
            ("Δεν έχει καμία ηλεκτρική επίδραση",
             "Has zero electrical effect"),
            ("Μηδενίζει το επιδερμικό φαινόμενο",
             "Eliminates skin effect"),
        ],
        0,
        ("Η μάσκα αντικαθιστά αέρα (εr=1) γύρω από τις ακμές του χαλκού με διηλεκτρικό (εr≈3.3), αυξάνοντας τη χωρητικότητα C'!",
         "Solder mask replaces air (εr=1) around the trace edges with dielectric (εr≈3.3), raising C' and lowering Z₀!"),
    ),
    (
        ("Γιατί ένας πυκνωτής αποσύζευξης 100 nF 15 mm μακριά από το IC αποτυγχάνει στα 100 MHz;",
         "Why does a 100 nF decoupling cap placed 15 mm from an IC fail at 100 MHz?"),
        [
            ("Η αυτεπαγωγή βρόχου (γραμμής + vias) ρίχνει την SRF χαμηλά, οπότε στα 100 MHz είναι πηνίο!",
             "Trace + via loop inductance lowers its SRF, turning it into a high-Z inductor at 100 MHz!"),
            ("Επειδή η χωρητικότητα 100 nF είναι πολύ μικρή για 100 MHz",
             "Because 100 nF is too small for 100 MHz"),
            ("Επειδή η αντίσταση DC του χαλκού είναι πολύ μεγάλη",
             "Because DC copper resistance is too large"),
            ("Επειδή το FR-4 μπλοκάρει το ρεύμα τροφοδοσίας",
             "Because FR-4 blocks DC power"),
        ],
        0,
        ("Η αυτεπαγωγή τοποθέτησης L_mount ≈ 10 nH ρίχνει την SRF στα ~5 MHz — πάνω από αυτήν ο πυκνωτής εμποδίζει το ρεύμα!",
         "Mounting inductance L_mount ≈ 10 nH drags SRF down to ~5 MHz — above that, the cap behaves like an inductor!"),
    ),
    (
        ("Γιατί το FR-4 αποτυγχάνει σε RF κυκλώματα 10–24 GHz σε σχέση με το Rogers RO4350B / RT5880;",
         "Why does standard FR-4 struggle at 10–24 GHz compared to Rogers RO4350B / RT5880?"),
        [
            ("Υψηλό tanδ (≈0.020 vs 0.0009–0.0037) ⇒ τεράστιες διηλεκτρικές απώλειες α_d ∝ f·tanδ και διασπορά",
             "High tanδ (≈0.020 vs 0.0009–0.0037) ⇒ huge dielectric loss α_d ∝ f·tanδ and εr dispersion"),
            ("Επειδή το FR-4 δεν δέχεται χαλκό 1 oz",
             "Because FR-4 cannot use 1 oz copper"),
            ("Επειδή το FR-4 έχει εr = 1.0",
             "Because FR-4 has εr = 1.0"),
            ("Επειδή το FR-4 είναι αγώγιμο στο DC",
             "Because FR-4 conducts DC"),
        ],
        0,
        ("Οι διηλεκτρικές απώλειες αυξάνονται γραμμικά με f·tanδ: στα 10+ GHz το FR-4 καταναλώνει το μεγαλύτερο μέρος της RF ισχύος ως θερμότητα!",
         "Dielectric attenuation scales linearly with f·tanδ: at 10+ GHz FR-4 turns most of your RF wave into heat!"),
    ),
]


class QuizPage(ModulePage):
    TITLE = ("Κεφ. 5 · Quiz Εξάσκησης — RF PCB & Signal Integrity",
             "Ch. 5 · Practice Quiz — RF PCB & Signal Integrity")
    SUBTITLE = ("Δοκιμάστε τη διαίσθησή σας σε 10 βασικές ερωτήσεις φυσικής PCB με άμεση επεξήγηση.",
                "Test your RF PCB & Signal Integrity intuition on 10 essential engineering questions with instant explanations.")

    def build_controls(self, form):
        button(form, tr("➜ Επόμενη ερώτηση", "➜ Next question"), self._next)
        button(form, tr("↺ Νέο quiz (τυχαία σειρά)", "↺ Restart shuffled quiz"), self._restart, secondary=True)
        self.score_lbl = theme.readout_label()
        form.addRow(self.score_lbl)
        self.fb_lbl = theme.readout_label()
        form.addRow(self.fb_lbl)

    def build_canvas(self):
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setSpacing(12)
        self.q_lbl = QLabel()
        self.q_lbl.setWordWrap(True)
        self.q_lbl.setStyleSheet(
            f"font-size:17px; font-weight:600; color:{theme.TEXT}; background:{theme.BG_PANEL};"
            f"border:1px solid {theme.GRID}; border-radius:8px; padding:16px;"
        )
        lay.addWidget(self.q_lbl)
        self.opt_btns = []
        for i in range(4):
            b = QPushButton()
            b.setObjectName("secondary")
            b.setStyleSheet("text-align:left; padding:12px 14px; font-size:14px;")
            b.clicked.connect(lambda _=False, k=i: self._choose(k))
            lay.addWidget(b)
            self.opt_btns.append(b)
        lay.addStretch()
        self.canvas_container.addWidget(box, stretch=1)
        self._restart()

    def _restart(self):
        self.order = list(range(len(QUESTIONS)))
        random.shuffle(self.order)
        self.pos = -1
        self.n_ok = self.n_all = 0
        self._next()

    def _next(self):
        self.pos = (self.pos + 1) % len(self.order)
        q, opts, corr, expl = QUESTIONS[self.order[self.pos]]
        perm = list(range(4))
        random.shuffle(perm)
        self.cur_opts = [opts[i] for i in perm]
        self.cur_correct = perm.index(corr)
        self.cur_expl = tr(*expl)
        self.answered = False

        self.q_lbl.setText(f"[{self.pos + 1}/{len(self.order)}]  {tr(*q)}")
        for i, b in enumerate(self.opt_btns):
            b.setText(f"{'ABCD'[i]}.  {tr(*self.cur_opts[i])}")
            b.setStyleSheet("text-align:left; padding:12px 14px; font-size:14px;")
        self.fb_lbl.setText(tr("Επίλεξε απάντηση A–D.", "Choose answer A–D."))
        self._upd_score()

    def _choose(self, k):
        if self.answered:
            return
        self.answered = True
        self.n_all += 1
        ok = (k == self.cur_correct)
        self.n_ok += int(ok)
        for i, b in enumerate(self.opt_btns):
            if i == self.cur_correct:
                b.setStyleSheet(f"text-align:left; padding:12px 14px; font-size:14px; background:{theme.GOOD}; color:#0b1015; font-weight:700;")
            elif i == k:
                b.setStyleSheet(f"text-align:left; padding:12px 14px; font-size:14px; background:{theme.DANGER}; color:#ffffff; font-weight:700;")
        head = (f"<b style='color:{theme.GOOD}'>✓ {tr('Σωστό!', 'Correct!')}</b>" if ok
                else f"<b style='color:{theme.DANGER}'>✗ {tr('Όχι — σωστό το', 'No — correct is')} {'ABCD'[self.cur_correct]}</b>")
        self.fb_lbl.setText(f"{head}<br><br>{self.cur_expl}")
        self._upd_score()

    def _upd_score(self):
        self.score_lbl.setText(f"<b>{tr('Σκορ', 'Score')}:</b> {self.n_ok} / {self.n_all}")

    def update_plot(self):
        pass

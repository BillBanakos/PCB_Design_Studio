"""
Ch. 5 — Problem Generator with Step-by-Step Solutions & Moodle XML / GIFT / PDF Export.
"""

from PySide6.QtWidgets import QLineEdit, QLabel, QFileDialog, QMessageBox, QTextBrowser

from ..core.mpl_canvas import ModulePage, combo, ispin, button
from ..core import theme, problems as PR
from ..core.i18n import tr


class ProblemGeneratorPage(ModulePage):
    TITLE = ("Κεφ. 5 · Γεννήτρια Ασκήσεων & Εξαγωγή Moodle / GIFT / PDF",
             "Ch. 5 · Problem Generator & Moodle XML / GIFT / PDF Export")
    SUBTITLE = ("Απεριόριστες παραμετρικές ασκήσεις RF PCB & Signal Integrity με βήμα-βήμα λύσεις "
                "και αυτόματη εξαγωγή σετ θεμάτων για Moodle / eClass.",
                "Unlimited parameterized RF PCB & Signal Integrity exercises with step-by-step solutions "
                "and one-click batch export to Moodle XML, GIFT, and printable PDF.")

    def build_controls(self, form):
        self.chap = combo(form, tr("Κεφάλαιο:", "Chapter:"),
                          [tr("Όλα", "All"), "1 (Wave & Skin)", "2 (Microstrip)", "3 (Discontinuities & EMI)"])
        button(form, tr("🎲 Νέα άσκηση", "🎲 New problem"), self._new)
        self.ans = QLineEdit()
        self.ans.setPlaceholderText(tr("Αριθμητική απάντηση…", "Numeric answer…"))
        self.ans.returnPressed.connect(self._check)
        form.addRow(QLabel(tr("Απάντηση:", "Answer:")), self.ans)
        button(form, tr("✔ Έλεγχος", "✔ Check"), self._check)
        button(form, tr("💡 Εμφάνιση λύσης", "💡 Show solution"), self._show_sol, secondary=True)
        self.status = theme.readout_label()
        form.addRow(self.status)

        form.addRow(theme.hline())
        self.count = ispin(form, tr("Πλήθος ασκήσεων εξαγωγής:", "Export batch size:"), 1, 200, 15)
        button(form, tr("⤓ Εξαγωγή Moodle XML…", "⤓ Export Moodle XML…"), self._export_xml, secondary=True)
        button(form, tr("⤓ Εξαγωγή GIFT…", "⤓ Export GIFT…"), self._export_gift, secondary=True)
        button(form, tr("⤓ Εξαγωγή Σετ PDF…", "⤓ Export Problem Set PDF…"), self._export_pdf, secondary=True)

        self.prob = None
        self.n_ok = self.n_all = 0

    def build_canvas(self):
        self.view = QTextBrowser()
        self.view.setStyleSheet(
            f"background:{theme.BG_BASE}; color:{theme.TEXT}; border:1px solid {theme.GRID};"
            f"border-radius:8px; padding:16px; font-size:15px;"
        )
        self.canvas_container.addWidget(self.view, stretch=1)
        self._new()

    def _chap_key(self):
        i = self.chap.currentIndex()
        return "all" if i == 0 else str(i)

    def _new(self):
        self.prob = PR.generate(self._chap_key())
        self.ans.clear()
        self.status.setText(tr("Πληκτρολόγησε απάντηση και πάτα Έλεγχος.", "Enter your answer and click Check."))
        self._render(show_sol=False)

    def _render(self, show_sol=False):
        p = self.prob
        html_out = (
            f"<h3 style='color:{theme.ACCENT}'>{tr('Άσκηση', 'Problem')} "
            f"(Ch. {p['chapter']})</h3>"
            f"<p style='font-size:16px; line-height:1.5'>{p['question']}</p>"
            f"<p style='color:{theme.TEXT_DIM}'>{tr('Μονάδα', 'Unit')}: <b>{p['unit']}</b> "
            f"(±{p['tol_pct']:.0f}%)</p>"
        )
        if show_sol:
            html_out += f"<hr><h4 style='color:{theme.ACCENT2}'>{tr('Λύση βήμα-προς-βήμα', 'Step-by-Step Solution')}</h4>"
            for label, val in p["steps"]:
                html_out += f"<p><b>{label}:</b> <span style='color:{theme.ACCENT4}'>{val}</span></p>"
            html_out += f"<p style='font-size:16px; color:{theme.GOOD}'><b>⇒ {p['answer']:.4g} {p['unit']}</b></p>"
        self.view.setHtml(html_out)

    def _check(self):
        if not self.prob:
            return
        ok, val = PR.check_answer(self.prob, self.ans.text())
        self.n_all += 1
        self.n_ok += int(ok)
        if ok:
            self.status.setText(
                f"<b style='color:{theme.GOOD}'>✓ {tr('Σωστό!', 'Correct!')}</b> "
                f"({self.prob['answer']:.4g} {self.prob['unit']})<br>"
                f"<b>{tr('Σκορ', 'Score')}:</b> {self.n_ok} / {self.n_all}"
            )
            self._render(show_sol=True)
        else:
            self.status.setText(
                f"<b style='color:{theme.DANGER}'>✗ {tr('Λάθος', 'Incorrect')}</b> "
                f"({tr('έδωσες', 'you entered')}: {val})<br>"
                f"<b>{tr('Σκορ', 'Score')}:</b> {self.n_ok} / {self.n_all}"
            )

    def _show_sol(self):
        if self.prob:
            self._render(show_sol=True)

    def _batch(self):
        return [PR.generate(self._chap_key(), seed=100 + i) for i in range(self.count.value())]

    def _export_xml(self):
        path, _ = QFileDialog.getSaveFileName(self, "Moodle XML", "pcb_quiz.xml", "XML (*.xml)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(PR.export_moodle_xml(self._batch()))
            QMessageBox.information(self, "Moodle XML", tr("Αποθηκεύτηκε επιτυχώς!", "Exported successfully!"))

    def _export_gift(self):
        path, _ = QFileDialog.getSaveFileName(self, "GIFT", "pcb_quiz.gift.txt", "Text (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(PR.export_gift(self._batch()))
            QMessageBox.information(self, "GIFT", tr("Αποθηκεύτηκε επιτυχώς!", "Exported successfully!"))

    def _export_pdf(self):
        from matplotlib.backends.backend_pdf import PdfPages
        from matplotlib.figure import Figure
        path, _ = QFileDialog.getSaveFileName(self, "PDF", "pcb_problem_set.pdf", "PDF (*.pdf)")
        if not path:
            return
        probs = self._batch()
        with PdfPages(path) as pdf:
            for chunk_start in range(0, len(probs), 4):
                fig = Figure(figsize=(8.27, 11.69))
                ax = fig.add_axes([0.07, 0.05, 0.86, 0.90])
                ax.axis("off")
                y = 0.97
                ax.text(0, y, "PCB RF & Signal Integrity Studio — Problem Set", fontsize=12, weight="bold", color="#008066")
                y -= 0.05
                for idx, p in enumerate(probs[chunk_start:chunk_start + 4], chunk_start + 1):
                    ax.text(0, y, f"Q{idx}. {p['question']}", fontsize=9.5, va="top", wrap=True)
                    y -= 0.11
                    ans_line = f"Answer: {p['answer']:.4g} {p['unit']}"
                    ax.text(0.02, y, ans_line, fontsize=8.8, color="#333333", va="top")
                    y -= 0.10
                pdf.savefig(fig)
        QMessageBox.information(self, "PDF", tr("Αποθηκεύτηκε επιτυχώς!", "Exported successfully!"))

    def update_plot(self):
        pass

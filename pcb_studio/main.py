"""
PCB RF & Signal Integrity Studio — Main Window.

Industry-grade RF/SI teaching & design shell:
  - Interactive Clickable PCB Board Home Dashboard
  - Collapsible chapter tree navigation (28 pages) + live Ctrl+F search
  - Draggable QSplitter between sidebar and workspace
  - Global Active Laminate Sync + mm/mil Units Switcher + Dark Lab / Light Classroom Theme
  - Classroom Demo Tour (Prev / Next) + Live Instrument Status Bar (solve time, stackup, hints)
  - Bilingual English / Greek live switching
  - Projector Presentation Mode (F5), Hide Controls/Nav (F6/F7), Fullscreen (F11)
  - PDF Lab Report (Ctrl+P), Touchstone .s2p (Ctrl+S), and PNG Export (Ctrl+E)

Run:  python run.py   or   python -m pcb_studio.main
"""

import importlib
import pathlib
import sys
import traceback

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QTreeWidget, QTreeWidgetItem, QStackedWidget, QLabel, QLineEdit,
    QFileDialog, QInputDialog, QMessageBox, QTextEdit, QSplitter,
    QComboBox, QPushButton, QCheckBox, QFrame, QStatusBar,
)
from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QFont, QAction, QKeySequence, QActionGroup, QColor, QIcon

from . import __version__
from .core import theme, i18n, substrates as S, guides
from .core.i18n import tr

HOME_SPEC = "home_dashboard:HomeDashboardPage"

# Chapter navigation structure: ((el, en), accent_color, [((el, en), "module:Class"), ...])
NAV = [
    (("ΑΡΧΙΚΗ — ΧΑΡΤΗΣ ΠΛΑΚΕΤΑΣ", "HOME — INTERACTIVE PCB MAP"), theme.GOOD, [
        (("🏠 Διαδραστικός Χάρτης PCB", "🏠 Clickable PCB Board Map"), HOME_SPEC),
    ]),
    (("ΚΕΦ. 1 — ΝΙΩΣΕ ΤΟ ΚΥΜΑ & ΤΟ ΗΛΕΚΤΡΟΝΙΟ", "CH. 1 — BE THE ELECTRON, BE THE WAVE"), theme.ACCENT, [
        (("Κύμα vs. Ηλεκτρόνιο στη Μικροταινία", "Wave vs. Electron on Microstrip"), "ch1_wave_electron:WaveElectronPage"),
        (("Ρεύμα Επιστροφής: DC vs. RF", "Return Current: DC vs. RF"), "ch1_return_current:ReturnCurrentPage"),
        (("Επιδερμικό Φαινόμενο & Τραχύτητα Cu", "Skin Effect & Copper Roughness"), "ch1_skin_effect:SkinEffectPage"),
    ]),
    (("ΚΕΦ. 2 — ΠΕΔΙΑ 2D, STACKUP & ΥΠΟΣΤΡΩΜΑΤΑ", "CH. 2 — 2D FIELDS, STACKUP & SUBSTRATES"), theme.ACCENT4, [
        (("Πεδία Κροσσών Μικροταινίας (2D Laplace)", "Microstrip Fringing Fields (2D PDE)"), "ch2_microstrip_field:MicrostripFieldPage"),
        (("Microstrip · Stripline · CPWG · Diff", "Microstrip · Stripline · CPWG · Diff"), "ch2_topologies:TopologiesPage"),
        (("Σχεδιαστής Stackup (2/4/6/8 Στρώσεις)", "Multilayer Stackup Planner (2–8L)"), "ch2_stackup_planner:StackupPlannerPage"),
        (("Σύγκριση Υποστρωμάτων & PRBS Eye", "Substrate Showdown & PRBS Eye"), "ch2_substrates:SubstrateShowdownPage"),
    ]),
    (("ΚΕΦ. 3 — ΚΑΚΕΣ vs. ΚΑΛΕΣ ΤΕΧΝΙΚΕΣ PCB", "CH. 3 — GOOD vs. BAD PCB LAYOUT"), theme.DANGER, [
        (("Γωνίες 90° vs. 45° Mitered / Καμπύλη", "Bends: 90° Sharp vs. Mitered / Curved"), "ch3_bends:TraceBendsPage"),
        (("Κομμένο GND (Split Plane) vs. Συνεχές", "Split Ground Plane vs. Solid GND"), "ch3_split_ground:SplitGroundPage"),
        (("Ασυνέχεια Z₀, Βήματα Πλάτους & TDR", "Impedance Mismatch & TDR Detective"), "ch3_tdr_mismatch:TDRMismatchPage"),
        (("Μετάβαση SMA & Κόψιμο L2 GND Void", "SMA Connector Launch & L2 Void"), "ch3_sma_launch:SMALaunchPage"),
        (("Vias, Via Stubs (λ/4) & Return Via", "Via Transitions, Stubs & Return Vias"), "ch3_vias:ViaTransitionsPage"),
        (("Crosstalk (NEXT/FEXT), 3W & Guard", "Crosstalk (NEXT/FEXT), 3W & Guard"), "ch3_crosstalk:CrosstalkPage"),
        (("Μαίανδροι Ισομήκυνσης (Serpentine)", "Serpentine / Trombone Delay Skew"), "ch3_meander_skew:MeanderSkewPage"),
        (("Διαφορικό Skew, Weave & Common-Mode EMI", "Differential Skew, Weave & EMI"), "ch3_diff_emi:DifferentialSkewEMIPage"),
        (("Πυκνωτές Decoupling, Loop L & PDN", "Decoupling Caps, Loop L & PDN"), "ch3_decoupling:DecouplingPDNPage"),
        (("Θέρμανση IPC-2152 & Thermal Reliefs", "IPC-2152 Heating & Thermal Reliefs"), "ch3_thermal_ipc:ThermalIPCPage"),
    ]),
    (("ΚΕΦ. 4 — RF ΦΙΛΤΡΑ, CAVITY & 2D FDTD", "CH. 4 — RF FILTERS, CAVITY & FDTD"), theme.ACCENT2, [
        (("Συντονιστές & RF Φίλτρα Μικροταινίας", "Resonators & RF Microstrip Filters"), "ch4_rf_filters:RFFiltersPage"),
        (("Smith Chart & Προσαρμογή σε PCB", "Smith Chart & PCB Microstrip Match"), "ch4_smith_microstrip:SmithMicrostripPage"),
        (("Συντονισμός Επιπέδων (Cavity) & Vias", "Power-Plane Cavity & Via Stitching"), "ch4_plane_cavity:PlaneCavityPage"),
        (("Διαδραστικό 2D FDTD Sandbox (Ζωγραφική)", "Interactive 2D FDTD Sandbox (Draw!)"), "ch4_pcb_sandbox:PCBSandboxPage"),
        (("Μέτρηση VNA vs. Μοντέλο (.s1p/.s2p)", "VNA Measurement vs. Model (.s2p)"), "ch4_measurement:MeasurementPage"),
    ]),
    (("ΚΕΦ. 5 — ΔΙΔΑΣΚΑΛΙΑ & ΕΡΓΑΣΤΗΡΙΑ", "CH. 5 — TEACHING & CLASSROOM"), theme.ACCENT3, [
        (("Καθοδηγούμενα Εργαστήρια PCB (6)", "Guided PCB Design Labs (6)"), "labs:GuidedLabsPage"),
        (("Πρόβλεψη → Αποκάλυψη (Μύθοι PCB)", "Predict → Reveal (PCB Myths)"), "predict:PredictRevealPage"),
        (("Βήμα-προς-Βήμα Εξισώσεις (LaTeX)", "Step-by-Step Equations (LaTeX)"), "derivation:DerivationPage"),
        (("Γεννήτρια Ασκήσεων (Moodle/GIFT/PDF)", "Problem Generator (Moodle/GIFT/PDF)"), "problems_page:ProblemGeneratorPage"),
        (("Quiz Εξάσκησης (10 Ερωτήσεις)", "Practice Quiz (10 Questions)"), "quiz:QuizPage"),
    ]),
]


def load_class(spec):
    mod, cls = spec.split(":")
    return getattr(importlib.import_module(f".modules.{mod}", __package__), cls)


class ErrorPage(QWidget):
    """Fallback error page so a module failure never crashes the studio."""

    def __init__(self, spec, tb):
        super().__init__()
        self._pcb_error = tb
        lay = QVBoxLayout(self)
        lay.addWidget(theme.heading(tr("Σφάλμα φόρτωσης σελίδας", "Page failed to load"), color=theme.DANGER))
        lay.addWidget(theme.body(spec))
        box = QTextEdit()
        box.setReadOnly(True)
        box.setPlainText(tb)
        lay.addWidget(box)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        i18n.install_hooks()
        self.settings = QSettings("PCBRFStudio", "PRS")
        self.resize(1520, 950)
        self._presentation = False
        self._controls_visible = True
        self._pro_mode = False
        self._sync_substrate = False
        self._global_sub_idx = 3  # Rogers RO4350B
        self._unit_idx = 0        # 0=mm, 1=mil, 2=mm (mil)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)

        # ---- Left Sidebar (Collapsible Chapter Tree) ----
        self.side = QWidget()
        self.side.setObjectName("Sidebar")
        self.side.setMinimumWidth(250)
        side_l = QVBoxLayout(self.side)
        side_l.setContentsMargins(10, 12, 10, 10)
        side_l.setSpacing(6)

        self.title_lbl = QLabel()
        side_l.addWidget(self.title_lbl)
        self.sub_lbl = QLabel()
        side_l.addWidget(self.sub_lbl)

        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        side_l.addWidget(self.search)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.setAnimated(True)
        self.tree.currentItemChanged.connect(self._on_tree_select)
        side_l.addWidget(self.tree, stretch=1)

        # ---- Right Workspace: Global Top Bar + Page Stack ----
        right = QWidget()
        right_l = QVBoxLayout(right)
        right_l.setContentsMargins(0, 0, 0, 0)
        right_l.setSpacing(0)

        self.topbar = QFrame()
        tb = QHBoxLayout(self.topbar)
        tb.setContentsMargins(10, 5, 10, 5)
        tb.setSpacing(6)

        # Prominent sidebar drawer toggle so students can maximize simulation width in 1 click!
        self.btn_menu = QPushButton("☰")
        self.btn_menu.setObjectName("secondary")
        self.btn_menu.setFixedWidth(34)
        self.btn_menu.setToolTip(tr("Απόκρυψη/εμφάνιση μενού κεφαλαίων (F7)", "Toggle chapter sidebar (F7)"))
        self.btn_menu.clicked.connect(lambda: self.side.setVisible(not self.side.isVisible()))
        tb.addWidget(self.btn_menu)

        self.btn_home = QPushButton()
        self.btn_home.setObjectName("secondary")
        self.btn_home.clicked.connect(lambda: self.navigate_spec(HOME_SPEC))
        tb.addWidget(self.btn_home)

        self.btn_prev = QPushButton("◀")
        self.btn_prev.setObjectName("secondary")
        self.btn_prev.setFixedWidth(32)
        self.btn_prev.clicked.connect(lambda: self._step_tour(-1))
        tb.addWidget(self.btn_prev)

        self.btn_next = QPushButton("▶")
        self.btn_next.setObjectName("secondary")
        self.btn_next.setFixedWidth(32)
        self.btn_next.clicked.connect(lambda: self._step_tour(+1))
        tb.addWidget(self.btn_next)

        self.tour_lbl = QLabel()
        tb.addWidget(self.tour_lbl)
        tb.addStretch()

        # Pro-only global board controls (hidden in clean Student mode; 1-click Pro toggle reveals them!)
        self.pro_strip = QWidget()
        ps_l = QHBoxLayout(self.pro_strip)
        ps_l.setContentsMargins(0, 0, 0, 0)
        ps_l.setSpacing(6)

        self.lbl_gsub = QLabel()
        ps_l.addWidget(self.lbl_gsub)

        self.global_sub = QComboBox()
        self.global_sub.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.global_sub.setMinimumContentsLength(14)
        self.global_sub.addItems([s.name for s in S.SUBSTRATES])
        self.global_sub.setCurrentIndex(self._global_sub_idx)
        self.global_sub.currentIndexChanged.connect(self._on_global_sub_changed)
        ps_l.addWidget(self.global_sub)

        self.chk_sync = QCheckBox()
        self.chk_sync.setChecked(self._sync_substrate)
        self.chk_sync.toggled.connect(self._on_sync_toggled)
        ps_l.addWidget(self.chk_sync)

        self.unit_box = QComboBox()
        self.unit_box.addItems(["mm", "mil", "mm (mil)"])
        self.unit_box.setCurrentIndex(self._unit_idx)
        self.unit_box.setToolTip(tr("Μονάδες μήκους PCB (mm / mil)", "PCB Length Units (mm / mil)"))
        self.unit_box.currentIndexChanged.connect(self._on_unit_changed)
        ps_l.addWidget(self.unit_box)

        self.pro_strip.setVisible(self._pro_mode)
        tb.addWidget(self.pro_strip)

        # Clean Student / Pro mode switcher (zero modes removed — progressive disclosure!)
        self.btn_pro = QPushButton()
        self.btn_pro.setCheckable(True)
        self.btn_pro.setChecked(self._pro_mode)
        self.btn_pro.setObjectName("secondary")
        self.btn_pro.setToolTip(tr("Εναλλαγή καθαρής προβολής Φοιτητή / πλήρων εργαλείων Pro (Pin, .s2p, mm/mil, Sync)",
                                   "Switch between clean Student view and full Pro tools (Pin Baseline, .s2p, mm/mil, Sync)"))
        self.btn_pro.toggled.connect(self.set_pro_mode)
        tb.addWidget(self.btn_pro)

        self.btn_theme = QPushButton()
        self.btn_theme.setObjectName("secondary")
        self.btn_theme.clicked.connect(self.toggle_theme)
        tb.addWidget(self.btn_theme)

        right_l.addWidget(self.topbar)

        self.stack = QStackedWidget()
        right_l.addWidget(self.stack, stretch=1)

        self.main_splitter.addWidget(self.side)
        self.main_splitter.addWidget(right)
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([265, 1255])
        root.addWidget(self.main_splitter)

        # ---- Single Unified Bottom Status Bar (VNA Cursor + Solve Time + Laminate) ----
        sb = QStatusBar()
        self.setStatusBar(sb)
        self.st_vna = QLabel()
        self.st_vna.setTextFormat(Qt.RichText)
        self.st_vna.setStyleSheet("font-family:Consolas,monospace; font-size:11.5px;")
        self.st_meta = QLabel()
        sb.addWidget(self.st_vna, stretch=1)
        sb.addPermanentWidget(self.st_meta)

        self._style_chrome()
        self._build_menus()
        self._build_nav()
        self._update_status_bar()

    @staticmethod
    def _vsep():
        f = QFrame()
        f.setFrameShape(QFrame.VLine)
        return f

    def _style_chrome(self):
        self.side.setStyleSheet(f"#Sidebar {{ background:{theme.BG_PANEL}; }}")
        self.title_lbl.setStyleSheet(f"color:{theme.ACCENT}; font-size:16px; font-weight:700;")
        self.sub_lbl.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px; margin-bottom:4px;")
        self.tree.setStyleSheet(f"QTreeWidget {{ background:{theme.BG_PANEL}; border:none; outline:none; }}")
        self.topbar.setStyleSheet(f"QFrame {{ background:{theme.BG_PANEL}; border-bottom:1px solid {theme.GRID}; }}")
        self.tour_lbl.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:12px; padding:0 4px;")
        self.lbl_gsub.setStyleSheet(f"color:{theme.ACCENT2}; font-size:12px; font-weight:600;")
        self.btn_theme.setText("☀" if theme.THEME_MODE == "dark" else "🌙")
        self.btn_theme.setFixedWidth(36)
        self.btn_theme.setToolTip(tr("Αλλαγή Σκούρου / Φωτεινού θέματος (F8)", "Toggle Dark / Light theme (F8)"))
        self._update_pro_button()

    def _update_pro_button(self):
        self.btn_pro.setText(tr("⚡ Pro Tools: ON", "⚡ Pro: ON") if self._pro_mode
                             else tr("🎓 Φοιτητής · Pro ▸", "🎓 Student · Pro ▸"))

    def set_pro_mode(self, pro):
        self._pro_mode = bool(pro)
        self.pro_strip.setVisible(self._pro_mode)
        self._update_pro_button()
        for p in self._pages.values():
            if hasattr(p, "set_pro_mode"):
                p.set_pro_mode(self._pro_mode)

    def _update_vna_status(self, html_text):
        self.st_vna.setText("🎯 " + html_text)

    def _update_status_bar(self, solve_ms=None):
        self._last_ms = solve_ms if solve_ms is not None else getattr(self, "_last_ms", 0.0)
        sub = S.get_substrate(self._global_sub_idx)
        short = sub.name.split(" (")[0]
        ms_txt = f"⚡ {self._last_ms:.0f} ms  ·  " if self._last_ms > 0 else ""
        self.st_meta.setText(f"{ms_txt}{short} · {S.UNIT_MODE}  ·  F5 Projector · F6 Controls")
        if not self.st_vna.text():
            self.st_vna.setText(tr(
                "🎯 Περάστε το ποντίκι σε οποιοδήποτε 1D γράφημα (κλικ = Marker M1/M2)",
                "🎯 Hover any 1D plot for live VNA cursor (left-click = M1/M2 Δ markers)",
            ))

    # ------------------------------------------------------------------ menus
    def _build_menus(self):
        mb = self.menuBar()
        mb.clear()
        m_file = mb.addMenu(tr("&Αρχείο", "&File"))
        a = QAction(tr("Εξαγωγή αναφοράς PDF…", "Export PDF lab report…"), self)
        a.setShortcut(QKeySequence("Ctrl+P"))
        a.triggered.connect(self.export_report)
        m_file.addAction(a)

        a = QAction(tr("Εξαγωγή Touchstone .s2p…", "Export Touchstone .s2p…"), self)
        a.setShortcut(QKeySequence("Ctrl+S"))
        a.triggered.connect(self.export_s2p)
        m_file.addAction(a)

        a = QAction(tr("Εξαγωγή γραφήματος PNG…", "Export figure PNG…"), self)
        a.setShortcut(QKeySequence("Ctrl+E"))
        a.triggered.connect(self.export_png)
        m_file.addAction(a)
        m_file.addSeparator()
        a = QAction(tr("Έξοδος", "Quit"), self)
        a.setShortcut(QKeySequence("Ctrl+Q"))
        a.triggered.connect(self.close)
        m_file.addAction(a)

        m_view = mb.addMenu(tr("&Προβολή", "&View"))
        self.act_present = QAction(tr("Λειτουργία παρουσίασης (projector)", "Presentation mode (projector)"), self)
        self.act_present.setCheckable(True)
        self.act_present.setChecked(self._presentation)
        self.act_present.setShortcut(QKeySequence("F5"))
        self.act_present.triggered.connect(self.toggle_presentation)
        m_view.addAction(self.act_present)

        a = QAction(tr("Εναλλαγή Σκούρου / Φωτεινού θέματος", "Toggle Dark Lab / Light Classroom Theme"), self)
        a.setShortcut(QKeySequence("F8"))
        a.triggered.connect(self.toggle_theme)
        m_view.addAction(a)

        a = QAction(tr("Απόκρυψη/εμφάνιση πάνελ ελέγχου", "Hide/show control panel"), self)
        a.setShortcut(QKeySequence("F6"))
        a.triggered.connect(self.toggle_controls)
        m_view.addAction(a)

        a = QAction(tr("Απόκρυψη/εμφάνιση πλοήγησης", "Hide/show navigation"), self)
        a.setShortcut(QKeySequence("F7"))
        a.triggered.connect(lambda: self.side.setVisible(not self.side.isVisible()))
        m_view.addAction(a)

        a = QAction(tr("Πλήρης οθόνη", "Full screen"), self)
        a.setShortcut(QKeySequence("F11"))
        a.triggered.connect(lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen())
        m_view.addAction(a)

        a = QAction(tr("Αναζήτηση σελίδας", "Find page"), self)
        a.setShortcut(QKeySequence("Ctrl+F"))
        a.triggered.connect(self.search.setFocus)
        m_view.addAction(a)

        m_lang = mb.addMenu(tr("&Γλώσσα", "&Language"))
        grp = QActionGroup(self)
        for code, name in (("en", "English"), ("el", "Ελληνικά")):
            act = QAction(name, self, checkable=True)
            act.setChecked(i18n.LANG == code)
            act.triggered.connect(lambda _=False, c=code: self.set_language(c))
            grp.addAction(act)
            m_lang.addAction(act)

        m_help = mb.addMenu(tr("&Βοήθεια", "&Help"))
        a = QAction(tr("Συντομεύσεις", "Shortcuts"), self)
        a.triggered.connect(self._shortcuts)
        m_help.addAction(a)
        a = QAction(tr("Σχετικά", "About"), self)
        a.triggered.connect(self._about)
        m_help.addAction(a)

    # ------------------------------------------------------------------ nav tree
    def _build_nav(self, keep_spec=None):
        self.setWindowTitle(
            f"PCB RF & Signal Integrity Studio {__version__} — "
            + tr("Διαδραστική Φυσική & Σχεδίαση RF PCB", "Interactive RF PCB & Signal Integrity Physics")
        )
        self.title_lbl.setText("⚡ PCB RF & SI Studio")
        self.sub_lbl.setText(tr("Νιώσε το κύμα & το ηλεκτρόνιο στο PCB", "Feel the wave & the electron inside the PCB"))
        self.search.setPlaceholderText(tr("🔍 Αναζήτηση σελίδας… (Ctrl+F)", "🔍 Find page… (Ctrl+F)"))
        self.search.setToolTip(tr("Φιλτράρισμα όλων των 28 εργαστηρίων PCB ανά λέξη-κλειδί (Ctrl+F)",
                                  "Filter all 28 PCB simulators by keyword (Ctrl+F)"))
        self.btn_home.setText(tr("🏠 Χάρτης PCB", "🏠 PCB Map"))
        self.btn_home.setToolTip(tr("Επιστροφή στον διαδραστικό χάρτη πλακέτας PCB", "Return to the clickable RF PCB Board Explorer"))
        self.btn_prev.setToolTip(tr("Προηγούμενη σελίδα στο μάθημα", "Previous lesson page"))
        self.btn_next.setToolTip(tr("Επόμενη σελίδα στο μάθημα", "Next lesson page"))
        self.btn_menu.setToolTip(tr("Απόκρυψη/εμφάνιση μενού κεφαλαίων (F7)", "Toggle chapter sidebar (F7)"))
        self.lbl_gsub.setText(tr("Υπόστρωμα:", "Laminate:"))
        self.global_sub.setToolTip(tr("Καθολικό υλικό πλακέτας (εφαρμόζεται παντού όταν το Sync είναι ενεργό)",
                                      "Global PCB laminate (applied across pages when Sync is checked)"))
        self.chk_sync.setText(tr("🔗 Συγχρ.", "🔗 Sync"))
        self.chk_sync.setToolTip(tr("Συγχρονισμός του ίδιου υποστρώματος σε όλες τις σελίδες",
                                    "Sync the chosen laminate automatically across every simulator page"))
        self.btn_theme.setToolTip(tr("Εναλλαγή Σκούρου Εργαστηρίου / Φωτεινής Αίθουσας (F8)",
                                     "Switch between Dark Lab and Light Classroom theme (F8)"))

        self.tree.blockSignals(True)
        self.tree.clear()
        while self.stack.count():
            w = self.stack.widget(0)
            self.stack.removeWidget(w)
            w.deleteLater()

        self._spec_to_item = {}
        self._spec_to_stack = {}
        self._pages = {}
        self._ordered_specs = []
        self._chapter_items = []

        for header, col, items in NAV:
            ch_item = QTreeWidgetItem([tr(*header)])
            ch_item.setFlags(Qt.ItemIsEnabled)
            f = QFont()
            f.setBold(True)
            f.setPointSize(max(7, int(8.5 * i18n.FONT_SCALE)))
            ch_item.setFont(0, f)
            ch_item.setForeground(0, QColor(col))
            self.tree.addTopLevelItem(ch_item)
            self._chapter_items.append(ch_item)
            for label, spec in items:
                leaf = QTreeWidgetItem([tr(*label)])
                leaf.setData(0, Qt.UserRole, spec)
                leaf.setData(0, Qt.UserRole + 1, " ".join(label).lower())
                tip = guides.sidebar_tooltip(spec)
                if tip:
                    leaf.setToolTip(0, tip)
                ch_item.addChild(leaf)
                self._spec_to_item[spec] = leaf
                self._spec_to_stack[spec] = self.stack.count()
                self.stack.addWidget(QWidget())
                self._ordered_specs.append(spec)
            ch_item.setExpanded(False)  # Accordion: expand only the active chapter!

        self.tree.blockSignals(False)

        target = keep_spec if keep_spec in self._spec_to_item else self.settings.value("last_page", HOME_SPEC)
        if target not in self._spec_to_item:
            target = HOME_SPEC
        self.navigate_spec(target)

    def _filter(self, text):
        t = text.strip().lower()
        for ch in self._chapter_items:
            any_vis = False
            for i in range(ch.childCount()):
                leaf = ch.child(i)
                vis = (not t) or (t in leaf.data(0, Qt.UserRole + 1)) or (t in leaf.text(0).lower())
                leaf.setHidden(not vis)
                any_vis |= vis
            ch.setHidden(not any_vis)
            if t and any_vis:
                ch.setExpanded(True)

    def _on_tree_select(self, cur, _prev):
        if cur is None:
            return
        spec = cur.data(0, Qt.UserRole)
        if spec:
            self._activate_spec(spec)

    def navigate_spec(self, spec):
        if spec not in self._spec_to_item:
            return
        item = self._spec_to_item[spec]
        parent = item.parent()
        # Clean accordion behavior: keep only active chapter (and Home) expanded!
        for ch in self._chapter_items:
            ch.setExpanded(ch is parent or ch is self._chapter_items[0])
        self.tree.blockSignals(True)
        self.tree.setCurrentItem(item)
        self.tree.scrollToItem(item)
        self.tree.blockSignals(False)
        self._activate_spec(spec)

    def _activate_spec(self, spec):
        if spec not in self._pages:
            try:
                page = load_class(spec)()
            except Exception:
                page = ErrorPage(spec, traceback.format_exc())
                traceback.print_exc()
            if hasattr(page, "open_page_requested"):
                page.open_page_requested.connect(self.navigate_spec)
            if hasattr(page, "_solve_callback"):
                page._solve_callback = lambda ms: self._update_status_bar(ms)
            if hasattr(page, "_vna_callback"):
                page._vna_callback = self._update_vna_status
            if hasattr(page, "set_pro_mode"):
                page.set_pro_mode(self._pro_mode)
            self._pages[spec] = page
            old_idx = self._spec_to_stack[spec]
            old = self.stack.widget(old_idx)
            self.stack.insertWidget(old_idx, page)
            self.stack.removeWidget(old)
            old.deleteLater()
            self._spec_to_stack[spec] = self.stack.indexOf(page)
            if hasattr(page, "set_controls_visible"):
                page.set_controls_visible(self._controls_visible)

        page = self._pages[spec]
        if hasattr(page, "set_pro_mode"):
            page.set_pro_mode(self._pro_mode)
        if self._sync_substrate and hasattr(page, "apply_global_substrate"):
            page.apply_global_substrate(self._global_sub_idx)

        self.stack.setCurrentIndex(self._spec_to_stack[spec])
        self.settings.setValue("last_page", spec)
        idx = self._ordered_specs.index(spec) + 1
        self.tour_lbl.setText(f"{idx} / {len(self._ordered_specs)}")
        self.st_vna.setText(tr(
            "🎯 Περάστε το ποντίκι σε 1D γράφημα (κλικ = Marker M1/M2)",
            "🎯 Hover any 1D plot for live VNA cursor (left-click = M1/M2 Δ markers)",
        ))
        self._update_status_bar(getattr(page, "_last_solve_ms", None))

    def _step_tour(self, delta):
        cur = self.current_spec()
        if cur not in self._ordered_specs:
            return
        nxt = (self._ordered_specs.index(cur) + delta) % len(self._ordered_specs)
        self.navigate_spec(self._ordered_specs[nxt])

    def _on_global_sub_changed(self, idx):
        self._global_sub_idx = idx
        page = self.current_page()
        if hasattr(page, "apply_global_substrate"):
            page.apply_global_substrate(idx)
        if self._sync_substrate:
            for p in self._pages.values():
                if hasattr(p, "apply_global_substrate"):
                    p.apply_global_substrate(idx)
        self._update_status_bar()

    def _on_sync_toggled(self, on):
        self._sync_substrate = bool(on)
        if on:
            self._on_global_sub_changed(self._global_sub_idx)

    def _on_unit_changed(self, idx):
        self._unit_idx = idx
        S.set_unit_mode(("mm", "mil", "both")[idx])
        page = self.current_page()
        if hasattr(page, "update_plot"):
            page.update_plot()
        self._update_status_bar()

    def current_page(self):
        return self.stack.currentWidget()

    def current_spec(self):
        item = self.tree.currentItem()
        return item.data(0, Qt.UserRole) if item else None

    # ------------------------------------------------------------------ actions
    def _restyle_app(self):
        app = QApplication.instance()
        app.setPalette(theme.build_palette())
        app.setStyleSheet(i18n.scale_css(theme.STYLESHEET))
        self._style_chrome()

    def toggle_theme(self):
        nxt = "light" if theme.THEME_MODE == "dark" else "dark"
        theme.set_theme_mode(nxt)
        self.settings.setValue("theme", nxt)
        self._restyle_app()
        spec = self.current_spec()
        self._build_menus()
        self._build_nav(keep_spec=spec)

    def set_language(self, code):
        i18n.set_language(code)
        self.settings.setValue("lang", i18n.LANG)
        spec = self.current_spec()
        self._build_menus()
        self._build_nav(keep_spec=spec)

    def toggle_presentation(self, on=None):
        self._presentation = (not self._presentation) if on is None else bool(on)
        i18n.set_font_scale(1.42 if self._presentation else 1.0)
        self._restyle_app()
        spec = self.current_spec()
        self._build_menus()
        self._build_nav(keep_spec=spec)
        if self._presentation:
            self.showFullScreen()
        else:
            self.showNormal()

    def toggle_controls(self):
        self._controls_visible = not self._controls_visible
        for p in self._pages.values():
            if hasattr(p, "set_controls_visible"):
                p.set_controls_visible(self._controls_visible)

    def export_report(self):
        page = self.current_page()
        if not hasattr(page, "export_report"):
            QMessageBox.information(self, "PDF", tr("Η σελίδα δεν υποστηρίζει αναφορά.",
                                                    "This page does not support PDF reports."))
            return
        name, ok = QInputDialog.getText(
            self, tr("Αναφορά", "Report"),
            tr("Όνομα / ΑΜ (προαιρετικά):", "Name / ID (optional):"),
            text=self.settings.value("author", ""),
        )
        if not ok:
            return
        self.settings.setValue("author", name)
        path, _ = QFileDialog.getSaveFileName(self, tr("Αποθήκευση αναφοράς", "Save PDF report"),
                                              "pcb_lab_report.pdf", "PDF (*.pdf)")
        if path:
            page.export_report(path, name)

    def export_s2p(self):
        page = self.current_page()
        if hasattr(page, "export_s2p_data"):
            page.export_s2p()
        else:
            QMessageBox.information(self, ".s2p", tr(
                "Αυτή η σελίδα δεν εξάγει 2-port .s2p (δοκιμάστε Bends, Split GND, TDR, SMA Launch, Vias ή RF Filters).",
                "This page does not export a 2-port .s2p (available on Bends, Split GND, TDR, SMA Launch, Vias, and RF Filters)."
            ))

    def export_png(self):
        page = self.current_page()
        figs = page.figures() if hasattr(page, "figures") else []
        if not figs:
            return
        path, _ = QFileDialog.getSaveFileName(self, "PNG", "pcb_figure.png", "PNG (*.png)")
        if path:
            figs[0].savefig(path, dpi=200, facecolor=figs[0].get_facecolor())

    def _shortcuts(self):
        QMessageBox.information(self, tr("Συντομεύσεις", "Shortcuts"), tr(
            "F5  λειτουργία παρουσίασης (projector)\nF6  απόκρυψη πάνελ ελέγχου\nF7  απόκρυψη πλοήγησης\n"
            "F8  εναλλαγή Σκούρου / Φωτεινού θέματος\nF11 πλήρης οθόνη\nCtrl+F αναζήτηση σελίδας\n"
            "Ctrl+P αναφορά εργαστηρίου PDF\nCtrl+S εξαγωγή Touchstone .s2p\nCtrl+E εξαγωγή PNG",
            "F5  presentation mode (projector)\nF6  hide/show control panel\nF7  hide/show navigation\n"
            "F8  toggle Dark Lab / Light Classroom theme\nF11 full screen\nCtrl+F find page\n"
            "Ctrl+P PDF lab report\nCtrl+S export Touchstone .s2p\nCtrl+E export PNG",
        ))

    def _about(self):
        QMessageBox.about(self, "PCB RF & Signal Integrity Studio", (
            f"<b>PCB RF & Signal Integrity Studio {__version__}</b><br>"
            + tr("Διαδραστικό εκπαιδευτικό εργαλείο φυσικής RF PCB & Signal Integrity "
                 "(2D Laplace, 2D FDTD, Helmholtz Cavity, PRBS Eye, Stackup Planner, SMA Launch, TDR, Smith, IPC-2152).",
                 "Interactive teaching studio for RF PCB Design & Signal Integrity "
                 "(2D Laplace, 2D FDTD, Helmholtz Cavity, PRBS Eye, Stackup Planner, SMA Launch, TDR, Smith, IPC-2152).")
            + "<br><br>© 2026 <b>Vasileios Banakos</b> · Non-Commercial Source-Available License (All Rights Reserved)<br>"
            + "<a href='https://github.com/BillBanakos/PCB_Design_Studio'>github.com/BillBanakos/PCB_Design_Studio</a>"
        ))


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    icon_p = pathlib.Path(__file__).resolve().parent / "assets" / "app_icon.ico"
    if icon_p.exists():
        app.setWindowIcon(QIcon(str(icon_p)))
    settings = QSettings("PCBRFStudio", "PRS")
    theme.set_theme_mode(settings.value("theme", "dark"))
    i18n.set_language(settings.value("lang", "en"))
    i18n.install_hooks()
    app.setPalette(theme.build_palette())
    app.setStyleSheet(theme.STYLESHEET)
    win = MainWindow()
    if icon_p.exists():
        win.setWindowIcon(QIcon(str(icon_p)))
    win.show()
    # Close PyInstaller splash screen cleanly once MainWindow is visible
    try:
        import pyi_splash
        pyi_splash.close()
    except Exception:
        pass
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

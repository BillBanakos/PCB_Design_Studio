"""
core/theme.py — Dark engineering theme, PCB material colors, and print style.
"""

from PySide6.QtGui import QPalette, QColor, QFont
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGroupBox, QLabel, QFrame

# Active UI theme mode ("dark" | "light")
THEME_MODE = "dark"

# Core UI & plot palette (mutated cleanly on theme toggle)
BG = "#1b1d23"
BG_PANEL = "#23262e"
BG_BASE = "#15171c"
ACCENT = "#00d3a7"      # cyan-emerald
ACCENT2 = "#ffb454"     # amber / gold
ACCENT3 = "#ff5d8f"     # magenta / alert
ACCENT4 = "#5da9ff"     # electric blue
TEXT = "#e6e6e6"
TEXT_DIM = "#9aa0aa"
GRID = "#3a3f4b"
DANGER = "#ff5050"
GOOD = "#3ddc97"

_DARK_TOKENS = dict(
    BG="#1b1d23", BG_PANEL="#23262e", BG_BASE="#15171c",
    ACCENT="#00d3a7", ACCENT2="#ffb454", ACCENT3="#ff5d8f", ACCENT4="#5da9ff",
    TEXT="#e6e6e6", TEXT_DIM="#9aa0aa", GRID="#3a3f4b",
    DANGER="#ff5050", GOOD="#3ddc97",
)

_LIGHT_TOKENS = dict(
    BG="#eef1f6", BG_PANEL="#ffffff", BG_BASE="#f7f9fc",
    ACCENT="#008970", ACCENT2="#d97706", ACCENT3="#d62865", ACCENT4="#1d6fd8",
    TEXT="#171b22", TEXT_DIM="#525b6a", GRID="#cfd6e2",
    DANGER="#d92d20", GOOD="#168a53",
)


def set_theme_mode(mode="dark"):
    """Switch global palette tokens between 'dark' (lab) and 'light' (bright projector)."""
    global THEME_MODE, BG, BG_PANEL, BG_BASE, ACCENT, ACCENT2, ACCENT3, ACCENT4
    global TEXT, TEXT_DIM, GRID, DANGER, GOOD, STYLESHEET
    THEME_MODE = "light" if str(mode).lower() == "light" else "dark"
    tok = _LIGHT_TOKENS if THEME_MODE == "light" else _DARK_TOKENS
    BG, BG_PANEL, BG_BASE = tok["BG"], tok["BG_PANEL"], tok["BG_BASE"]
    ACCENT, ACCENT2, ACCENT3, ACCENT4 = tok["ACCENT"], tok["ACCENT2"], tok["ACCENT3"], tok["ACCENT4"]
    TEXT, TEXT_DIM, GRID = tok["TEXT"], tok["TEXT_DIM"], tok["GRID"]
    DANGER, GOOD = tok["DANGER"], tok["GOOD"]
    STYLESHEET = build_stylesheet()


def build_palette():
    p = QPalette()
    p.setColor(QPalette.Window, QColor(BG))
    p.setColor(QPalette.WindowText, QColor(TEXT))
    p.setColor(QPalette.Base, QColor(BG_BASE))
    p.setColor(QPalette.AlternateBase, QColor(BG_PANEL))
    p.setColor(QPalette.ToolTipBase, QColor(BG_PANEL))
    p.setColor(QPalette.ToolTipText, QColor(TEXT))
    p.setColor(QPalette.Text, QColor(TEXT))
    p.setColor(QPalette.Button, QColor(BG_PANEL))
    p.setColor(QPalette.ButtonText, QColor(TEXT))
    p.setColor(QPalette.Highlight, QColor(ACCENT))
    p.setColor(QPalette.HighlightedText, QColor("#ffffff" if THEME_MODE == "light" else "#101216"))
    p.setColor(QPalette.Link, QColor(ACCENT4))
    return p


def build_stylesheet():
    btn_txt = "#ffffff" if THEME_MODE == "light" else "#0c0e12"
    sec_hover = "#e3e8f0" if THEME_MODE == "light" else "#2c303a"
    return f"""
QMainWindow, QWidget {{ background-color: {BG}; color: {TEXT}; font-size: 13px; }}
QGroupBox {{
    border: 1px solid {GRID}; border-radius: 8px; margin-top: 14px;
    padding: 10px 8px 8px 8px; background-color: {BG_PANEL};
}}
QGroupBox::title {{
    subcontrol-origin: margin; left: 12px; padding: 0 6px;
    color: {ACCENT}; font-weight: 600;
}}
QLabel {{ color: {TEXT}; }}
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{
    background-color: {BG_BASE}; border: 1px solid {GRID};
    border-radius: 5px; padding: 4px 6px; color: {TEXT};
}}
QComboBox QAbstractItemView {{
    background-color: {BG_BASE}; selection-background-color: {ACCENT};
    selection-color: {btn_txt}; color: {TEXT};
}}
QPushButton {{
    background-color: {ACCENT}; color: {btn_txt}; border: none;
    border-radius: 6px; padding: 7px 12px; font-weight: 600;
}}
QPushButton:hover {{ opacity: 0.92; background-color: {ACCENT4}; color: #ffffff; }}
QPushButton#secondary {{ background-color: {BG_PANEL}; color: {TEXT}; border: 1px solid {GRID}; }}
QPushButton#secondary:hover {{ background-color: {sec_hover}; color: {TEXT}; }}
QPushButton#danger {{ background-color: {DANGER}; color: #ffffff; }}
QPushButton#pill {{
    background-color: {BG_BASE}; color: {ACCENT}; border: 1px solid {GRID};
    border-radius: 5px; padding: 2px 7px; font-weight: 700; font-family: Consolas, monospace;
}}
QPushButton#pill:hover {{ border-color: {ACCENT}; background-color: {sec_hover}; }}
QSlider::groove:horizontal {{ height: 6px; background: {GRID}; border-radius: 3px; }}
QSlider::handle:horizontal {{
    background: {ACCENT}; width: 15px; margin: -5px 0; border-radius: 7px;
}}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 3px; }}
QListWidget, QTreeWidget {{
    background-color: {BG_BASE}; border: none; outline: 0;
    padding: 4px; font-size: 13px; color: {TEXT};
}}
QListWidget::item, QTreeWidget::item {{ padding: 6px 6px; border-radius: 5px; margin: 1px 2px; color: {TEXT_DIM}; }}
QListWidget::item:selected, QTreeWidget::item:selected {{ background-color: {ACCENT}; color: {btn_txt}; font-weight: 600; }}
QListWidget::item:hover, QTreeWidget::item:hover {{ background-color: {BG_PANEL}; }}
QCheckBox {{ spacing: 7px; }}
QCheckBox::indicator {{ width: 15px; height: 15px; border-radius: 4px; border: 1px solid {GRID}; background: {BG_BASE}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border: 1px solid {ACCENT}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: {BG}; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {GRID}; border-radius: 5px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QSplitter::handle {{ background-color: {GRID}; width: 2px; height: 2px; }}
QSplitter::handle:hover {{ background-color: {ACCENT}; }}
QStatusBar {{ background-color: {BG_PANEL}; color: {TEXT_DIM}; border-top: 1px solid {GRID}; font-size: 12px; }}
QTabWidget::pane {{ border: 1px solid {GRID}; border-radius: 6px; }}
QTabBar::tab {{
    background: {BG_PANEL}; color: {TEXT_DIM}; padding: 7px 14px;
    border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px;
}}
QTabBar::tab:selected {{ background: {ACCENT}; color: {btn_txt}; font-weight: 600; }}
"""

# PCB-specific realistic colors
COPPER = "#e08b43"
COPPER_LIGHT = "#f5b06e"
COPPER_DARK = "#a35b20"
SUBSTRATE_FR4 = "#23533a"
SUBSTRATE_ROGERS = "#3a4d5c"
SOLDERMASK = "#1a7a4c"
AIR_BG = "#12151c"
GND_METAL = "#7a8599"


def pcb_wave_cmap():
    """Custom dark-centered diverging colormap for 2D PCB FDTD waves.

    Zero field = deep dark PCB slate (#10181b); positive = electric blue/cyan;
    negative = fiery amber/crimson — makes glowing waves pop over dark PCBs!
    """
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list(
        "pcb_wave",
        [
            (0.00, "#ff2a6d"),   # bright magenta-red (-peak)
            (0.24, "#ff8c24"),   # fiery amber
            (0.42, "#2f1b24"),   # deep warm shadow
            (0.50, "#10181b"),   # dark PCB solder-mask slate (Ez = 0)
            (0.58, "#102833"),   # deep cool shadow
            (0.76, "#00b4ff"),   # electric blue
            (1.00, "#7afff3"),   # neon cyan (+peak)
        ],
    )


PCB_WAVE_CMAP = pcb_wave_cmap()


class DarkPalette(QPalette):
    def __init__(self):
        super().__init__(build_palette())


STYLESHEET = build_stylesheet()


def apply_mpl_style(fig, axes=None):
    """Apply dark engineering style to a matplotlib Figure/Axes."""
    fig.patch.set_facecolor(BG_PANEL)
    if axes is None:
        axes = fig.get_axes()
    if not isinstance(axes, (list, tuple)):
        axes = [axes]
    for ax in axes:
        ax.set_facecolor(BG_BASE)
        for spine in ax.spines.values():
            spine.set_color(GRID)
        ax.tick_params(colors=TEXT_DIM, labelsize=9)
        ax.xaxis.label.set_color(TEXT)
        ax.yaxis.label.set_color(TEXT)
        ax.title.set_color(TEXT)
        if hasattr(ax, "zaxis"):
            try:
                ax.zaxis.label.set_color(TEXT)
            except Exception:
                pass


def heading(text, size=15, color=ACCENT):
    from . import i18n
    lbl = QLabel(text)
    f = QFont()
    f.setPointSize(max(6, int(round(size * i18n.FONT_SCALE))))
    f.setBold(True)
    lbl.setFont(f)
    lbl.setStyleSheet(f"color: {color};")
    return lbl


def body(text, color=TEXT_DIM, size=12, wrap=True):
    lbl = QLabel(text)
    lbl.setWordWrap(wrap)
    lbl.setStyleSheet(f"color: {color}; font-size: {size}px;")
    lbl.setTextFormat(Qt.RichText)
    return lbl


def hline():
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setStyleSheet(f"color: {GRID}; background: {GRID};")
    line.setFixedHeight(1)
    return line


def group(title):
    return QGroupBox(title)


def readout_label():
    """Standardized live readout box (rich text)."""
    lbl = QLabel()
    lbl.setWordWrap(True)
    lbl.setTextFormat(Qt.RichText)
    lbl.setStyleSheet(
        f"font-size:12px; color:{TEXT}; background:{BG_BASE}; border:1px solid {GRID};"
        f"border-radius:6px; padding:8px; margin-top:6px;"
    )
    return lbl


def badge_html(ok, text_ok, text_bad):
    col = GOOD if ok else DANGER
    txt = text_ok if ok else text_bad
    return f"<span style='color:{col}; font-weight:700;'>{txt}</span>"


def legend(ax, **kw):
    kw.setdefault("fontsize", 8)
    return ax.legend(facecolor=BG_PANEL, edgecolor=GRID, labelcolor=TEXT, **kw)


def light_print_style(fig):
    """Temporarily switch a dark figure to print-friendly white for PDF export."""
    from matplotlib.text import Text
    from matplotlib.lines import Line2D
    fig.patch.set_facecolor("white")
    for ax in fig.get_axes():
        ax.set_facecolor("white")
        for sp in ax.spines.values():
            sp.set_color("#555555")
        ax.tick_params(colors="#222222")
        for gl in ax.get_xgridlines() + ax.get_ygridlines():
            gl.set_color("#cccccc")
        leg = ax.get_legend()
        if leg is not None:
            leg.get_frame().set_facecolor("white")
            leg.get_frame().set_edgecolor("#999999")
    for t in fig.findobj(Text):
        c = t.get_color()
        if isinstance(c, str) and c.lower() in (TEXT, TEXT_DIM, "#e6e6e6", "w", "white"):
            t.set_color("#111111")
        bb = t.get_bbox_patch()
        if bb is not None and isinstance(bb.get_facecolor(), tuple):
            bb.set_facecolor("#f4f4f4")
    for ln in fig.findobj(Line2D):
        c = ln.get_color()
        if isinstance(c, str) and c.lower() in (TEXT, "#e6e6e6", "w", "white"):
            ln.set_color("#111111")

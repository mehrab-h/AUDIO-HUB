"""Colours, fonts and the application style sheet."""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont

BG = "#060d1a"
BG_ALT = "#0a1626"
TEXT = "#eaf4ff"
TEXT_DIM = "#a3b6cc"      # >= 7:1 on BG
TEXT_FAINT = "#7d92aa"    # >= 4.6:1 on BG
ACCENT = "#2fc4e0"
ACCENT_2 = "#3b82f6"
ACCENT_3 = "#22d3a5"
WARN = "#f5b84b"
DANGER = "#ff6b7a"
OK = "#4ade9a"

FONT_STACK = ["Segoe UI Variable Text", "Segoe UI", "Vazirmatn", "Noto Sans Arabic", "Tahoma",
              "DejaVu Sans", "Arial"]


def app_font(size: float = 10.0) -> QFont:
    font = QFont()
    font.setFamilies(FONT_STACK)
    font.setPointSizeF(size)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return font


def rgba(hex_color: str, alpha: float) -> str:
    c = QColor(hex_color)
    return f"rgba({c.red()},{c.green()},{c.blue()},{int(alpha * 255)})"


def build_qss(arrow_url: str = "") -> str:
    arrow = f"image: url({arrow_url});" if arrow_url else ""
    return f"""
* {{ outline: none; }}
QWidget {{ color: {TEXT}; font-size: 13px; }}
QMainWindow, QDialog {{ background: {BG}; }}
QLabel {{ background: transparent; }}
QLabel[role="h1"] {{ font-size: 22px; font-weight: 700; }}
QLabel[role="h2"] {{ font-size: 15px; font-weight: 650; }}
QLabel[role="dim"] {{ color: {TEXT_DIM}; }}
QLabel[role="faint"] {{ color: {TEXT_FAINT}; font-size: 12px; }}
QLabel[role="kicker"] {{ color: {ACCENT}; font-size: 11px; font-weight: 700; letter-spacing: 1px; }}
QLabel[role="metric"] {{ font-size: 24px; font-weight: 700; }}
QLabel[role="chip"] {{ background: {rgba('#ffffff', .08)}; border: 1px solid {rgba('#ffffff', .16)};
    border-radius: 11px; padding: 3px 10px; color: {TEXT_DIM}; font-size: 11px; font-weight: 600; }}
QLabel[role="chipAccent"] {{ background: {rgba(ACCENT, .16)}; border: 1px solid {rgba(ACCENT, .45)};
    border-radius: 11px; padding: 3px 10px; color: {ACCENT}; font-size: 11px; font-weight: 700; }}
QLabel[role="chipWarn"] {{ background: {rgba(WARN, .14)}; border: 1px solid {rgba(WARN, .45)};
    border-radius: 11px; padding: 3px 10px; color: {WARN}; font-size: 11px; font-weight: 700; }}
QLabel[role="banner"] {{ background: {rgba(WARN, .12)}; border: 1px solid {rgba(WARN, .4)};
    border-radius: 10px; padding: 9px 12px; color: #ffe2a8; }}
QLabel[role="bannerInfo"] {{ background: {rgba(ACCENT, .10)}; border: 1px solid {rgba(ACCENT, .35)};
    border-radius: 10px; padding: 9px 12px; color: #bfeefa; }}

QPushButton {{ background: {rgba('#ffffff', .08)}; border: 1px solid {rgba('#ffffff', .16)};
    border-radius: 10px; padding: 8px 16px; font-weight: 600; min-height: 18px; }}
QPushButton:hover {{ background: {rgba('#ffffff', .14)}; border-color: {rgba('#ffffff', .28)}; }}
QPushButton:pressed {{ background: {rgba('#ffffff', .05)}; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {TEXT_FAINT}; background: {rgba('#ffffff', .035)};
    border-color: {rgba('#ffffff', .07)}; }}
QPushButton[variant="primary"] {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
    stop:0 #1ea7c9, stop:1 #2f6fe0); border: 1px solid {rgba('#ffffff', .30)}; color: white; }}
QPushButton[variant="primary"]:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
    stop:0 #34bfe0, stop:1 #4684f0); }}
QPushButton[variant="primary"]:disabled {{ background: {rgba('#ffffff', .05)}; color: {TEXT_FAINT}; }}
QPushButton[variant="danger"] {{ color: {DANGER}; border-color: {rgba(DANGER, .45)}; }}
QPushButton[variant="danger"]:hover {{ background: {rgba(DANGER, .16)}; }}
QPushButton[variant="ghost"] {{ background: transparent; border-color: transparent; }}
QPushButton[variant="ghost"]:hover {{ background: {rgba('#ffffff', .09)}; }}
QPushButton[variant="seg"] {{ border-radius: 9px; padding: 6px 14px; }}
QPushButton[variant="seg"]:checked {{ background: {rgba(ACCENT, .22)}; border-color: {rgba(ACCENT, .7)};
    color: white; }}

QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {{
    background: {rgba('#0b1a2e', .92)}; border: 1px solid {rgba('#ffffff', .18)};
    border-radius: 9px; padding: 6px 10px; min-height: 20px; selection-background-color: {ACCENT_2}; }}
QComboBox:hover, QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{ border-color: {rgba('#ffffff', .34)}; }}
QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {ACCENT}; }}
QComboBox:disabled, QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{ color: {TEXT_FAINT};
    background: {rgba('#0b1a2e', .45)}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{ {arrow} width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: #0c1b30; border: 1px solid {rgba('#ffffff', .24)};
    border-radius: 8px; padding: 4px; selection-background-color: {rgba(ACCENT, .30)};
    selection-color: white; outline: none; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    width: 16px; border: none; background: transparent; }}

QSlider {{ background: transparent; }}
QSlider::groove:horizontal {{ height: 6px; border-radius: 3px; background: {rgba('#ffffff', .16)}; }}
QSlider::add-page:horizontal {{ border-radius: 3px; background: {rgba('#ffffff', .16)}; }}
QSlider::sub-page:horizontal {{ border-radius: 3px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
    stop:0 {ACCENT}, stop:1 {ACCENT_2}); }}
QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -6px 0; border-radius: 8px;
    background: white; border: 2px solid {ACCENT}; }}
QSlider::handle:horizontal:hover {{ background: #dff8ff; }}
QSlider:disabled::handle:horizontal {{ background: #6c7f93; border-color: #55687c; }}
QSlider:disabled::sub-page:horizontal {{ background: {rgba('#ffffff', .22)}; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {rgba('#ffffff', .22)}; border-radius: 4px; min-height: 36px; }}
QScrollBar::handle:vertical:hover {{ background: {rgba('#ffffff', .38)}; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {rgba('#ffffff', .22)}; border-radius: 4px; min-width: 36px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QListWidget, QPlainTextEdit, QTextEdit, QTableWidget {{ background: {rgba('#07111f', .85)};
    border: 1px solid {rgba('#ffffff', .14)}; border-radius: 10px; padding: 4px; color: {TEXT};
    selection-background-color: {rgba(ACCENT, .30)}; }}
QListWidget::item {{ padding: 7px 8px; border-radius: 7px; }}
QListWidget::item:selected {{ background: {rgba(ACCENT, .26)}; color: white; }}
QListWidget::item:hover:!selected {{ background: {rgba('#ffffff', .07)}; }}
QHeaderView {{ background: transparent; }}
QTableCornerButton::section {{ background: transparent; border: none; }}
QHeaderView::section {{ background: {rgba('#ffffff', .07)}; color: {TEXT_DIM}; border: none; padding: 6px; }}
QTableWidget {{ gridline-color: {rgba('#ffffff', .08)}; }}

QToolTip {{ background: #10233b; color: {TEXT}; border: 1px solid {rgba(ACCENT, .5)};
    border-radius: 6px; padding: 5px 8px; }}
QMenu {{ background: #0c1b30; border: 1px solid {rgba('#ffffff', .22)}; border-radius: 8px; padding: 5px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {rgba(ACCENT, .28)}; }}
QSplitter::handle {{ background: transparent; width: 8px; }}
QMessageBox {{ background: #0c1b30; }}
"""

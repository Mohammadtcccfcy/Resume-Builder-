"""Central design tokens and the global Qt stylesheet.

Keeping every colour, radius and font in one place makes the application
feel consistent and makes future visual changes a one-file job.
"""

from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

BRAND = "#6C4CF5"
BRAND_DARK = "#5636E0"
BRAND_DEEP = "#4527C9"
BRAND_SOFT = "#F1EDFF"
BRAND_SOFT_2 = "#E3DBFF"
BRAND_LINE = "#CFC3FF"

BACKGROUND = "#F6F5FB"
SURFACE = "#FFFFFF"
SURFACE_ALT = "#FBFAFF"
SURFACE_SUNKEN = "#F3F1FA"

TEXT = "#1E1A2E"
TEXT_SOFT = "#4B4562"
MUTED = "#7B7590"
FAINT = "#A8A2BA"

BORDER = "#E7E3F1"
BORDER_STRONG = "#D7D1E8"

SUCCESS = "#159A55"
SUCCESS_DARK = "#0F7A42"
SUCCESS_SOFT = "#E8F8EF"

DANGER = "#DC3545"
DANGER_DARK = "#B42332"
DANGER_SOFT = "#FDECEE"

WARNING = "#D97706"
WARNING_SOFT = "#FFF4E2"

GRADIENT_START = "#5B3DF5"
GRADIENT_END = "#9A6BFF"

RADIUS = 12
RADIUS_SM = 9
RADIUS_LG = 16

ASSETS_DIR = Path(__file__).resolve().parent / "assets"


# ---------------------------------------------------------------------------
# Fonts & icon
# ---------------------------------------------------------------------------


def app_font() -> QFont:
    font = QFont("Inter")
    font.setFamilies(
        [
            "Inter",
            "Segoe UI",
            "SF Pro Text",
            "Ubuntu",
            "Noto Sans",
            "DejaVu Sans",
        ]
    )
    font.setPointSize(10)
    return font


def app_icon(size: int = 256) -> QIcon:
    """Draw a crisp, dependency-free application icon."""

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)

    gradient = QLinearGradient(0, 0, size, size)
    gradient.setColorAt(0.0, QColor(GRADIENT_START))
    gradient.setColorAt(1.0, QColor(GRADIENT_END))

    margin = size * 0.06
    rect = QRectF(margin, margin, size - margin * 2, size - margin * 2)
    path = QPainterPath()
    path.addRoundedRect(rect, size * 0.26, size * 0.26)
    painter.fillPath(path, gradient)

    # Subtle highlight in the top-left corner.
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(255, 255, 255, 28))
    painter.drawEllipse(QPointF(size * 0.28, size * 0.22), size * 0.28, size * 0.28)

    font = QFont("Inter")
    font.setFamilies(["Inter", "Segoe UI", "Ubuntu", "Noto Sans", "DejaVu Sans"])
    font.setBold(True)
    font.setPixelSize(int(size * 0.34))
    painter.setFont(font)
    painter.setPen(QColor("#FFFFFF"))
    painter.drawText(
        QRectF(0, 0, size, size * 0.98),
        Qt.AlignCenter,
        "CV",
    )
    painter.end()

    return QIcon(pixmap)


# ---------------------------------------------------------------------------
# Stylesheet
# ---------------------------------------------------------------------------


def _asset(name: str) -> str:
    return (ASSETS_DIR / name).as_posix()


_STYLESHEET = """
QWidget {
    color: %TEXT%;
    font-size: 13px;
}

QMainWindow, QDialog {
    background: %BACKGROUND%;
}

QToolTip {
    background: %TEXT%;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 9px;
    font-size: 12px;
}

QLabel {
    background: transparent;
}

QFrame#appHeader {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 %GRADIENT_START%, stop: 1 %GRADIENT_END%
    );
    border: none;
}

QFrame#dialogHeader {
    background: %SURFACE%;
    border: none;
    border-bottom: 1px solid %BORDER%;
}

QFrame#dialogFooter {
    background: %SURFACE%;
    border: none;
    border-top: 1px solid %BORDER%;
}

QFrame#resumeCard,
QFrame#infoCard,
QFrame#emptyCard,
QFrame#entryCard,
QFrame#manageRow,
QFrame#previewCard,
QFrame#sidePanel,
QFrame#photoWidget {
    background: %SURFACE%;
    border: 1px solid %BORDER%;
    border-radius: %RADIUS%;
}

QFrame#resumeCard:hover {
    border: 1px solid %BRAND_LINE%;
    background: #FEFDFF;
}

QFrame#entryCard {
    border-radius: %RADIUS%;
}

QFrame#entryHeader {
    background: transparent;
    border: none;
    border-bottom: 1px solid %BORDER%;
}

QFrame#entryBody {
    background: transparent;
    border: none;
}

QFrame#outlinedContainer {
    background: transparent;
    border: none;
}

QFrame#sectionTile {
    background: %SURFACE%;
    border: 1px solid %BORDER%;
    border-radius: %RADIUS%;
}

QFrame#sectionTile:hover {
    border: 1px solid %BRAND_LINE%;
    background: %SURFACE_ALT%;
}

QFrame#addSectionTile {
    background: %SURFACE_ALT%;
    border: 1px dashed %BORDER_STRONG%;
    border-radius: %RADIUS%;
}

QFrame#addSectionTile:hover {
    border: 1px dashed %BRAND%;
    background: %BRAND_SOFT%;
}

QPushButton {
    background: %SURFACE%;
    color: %TEXT%;
    border: 1px solid %BORDER%;
    border-radius: %RADIUS_SM%;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background: %BRAND_SOFT%;
    border-color: %BORDER_STRONG%;
}

QPushButton:pressed {
    background: %BRAND_SOFT_2%;
}

QPushButton:focus {
    border: 1px solid %BRAND%;
}

QPushButton:disabled {
    color: %FAINT%;
    background: %SURFACE_SUNKEN%;
    border-color: %BORDER%;
}

QPushButton#primaryButton {
    background: %BRAND%;
    color: #FFFFFF;
    border: none;
    padding: 10px 16px;
}

QPushButton#primaryButton:hover {
    background: %BRAND_DARK%;
}

QPushButton#primaryButton:pressed {
    background: %BRAND_DEEP%;
}

QPushButton#successButton {
    background: %SUCCESS%;
    color: #FFFFFF;
    border: none;
    padding: 10px 16px;
}

QPushButton#successButton:hover {
    background: %SUCCESS_DARK%;
}

QPushButton#dangerButton {
    background: %DANGER%;
    color: #FFFFFF;
    border: none;
    padding: 10px 16px;
}

QPushButton#dangerButton:hover {
    background: %DANGER_DARK%;
}

QPushButton#ghostButton {
    background: transparent;
    color: %TEXT_SOFT%;
    border: none;
    padding: 7px 10px;
}

QPushButton#ghostButton:hover {
    background: %BRAND_SOFT%;
    color: %BRAND_DARK%;
}

QPushButton#linkButton {
    background: transparent;
    color: %BRAND%;
    border: none;
    padding: 4px 2px;
    font-weight: 600;
}

QPushButton#linkButton:hover {
    color: %BRAND_DARK%;
    text-decoration: underline;
}

QPushButton#headerGhostButton {
    background: rgba(255, 255, 255, 0.16);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-radius: 10px;
    padding: 9px 15px;
}

QPushButton#headerGhostButton:hover {
    background: rgba(255, 255, 255, 0.26);
}

QPushButton#headerPrimaryButton {
    background: #FFFFFF;
    color: %BRAND_DARK%;
    border: none;
    border-radius: 10px;
    padding: 9px 17px;
}

QPushButton#headerPrimaryButton:hover {
    background: %BRAND_SOFT%;
}

QPushButton#headerIconButton,
QToolButton#headerIconButton {
    background: rgba(255, 255, 255, 0.16);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-radius: 10px;
    padding: 0;
    font-size: 18px;
}

QPushButton#headerIconButton:hover,
QToolButton#headerIconButton:hover {
    background: rgba(255, 255, 255, 0.28);
}

QToolButton#headerIconButton::menu-indicator {
    image: none;
    width: 0;
}

QToolButton#softMenuButton {
    background: %SURFACE%;
    color: %TEXT_SOFT%;
    border: 1px solid %BORDER%;
    border-radius: %RADIUS_SM%;
    padding: 7px 28px 7px 12px;
    font-weight: 600;
}

QToolButton#softMenuButton:hover {
    background: %BRAND_SOFT%;
    border-color: %BRAND_LINE%;
    color: %BRAND_DARK%;
}

QToolButton#softMenuButton::menu-indicator {
    image: url(%CHEVRON_ICON%);
    width: 11px;
    height: 11px;
    subcontrol-origin: padding;
    subcontrol-position: right center;
    right: 10px;
}

QToolButton#menuDotButton {
    background: transparent;
    color: %MUTED%;
    border: none;
    border-radius: 8px;
    padding: 0;
    font-size: 19px;
    font-weight: 700;
}

QToolButton#menuDotButton:hover {
    background: %BRAND_SOFT%;
    color: %BRAND_DARK%;
}

QToolButton#menuDotButton::menu-indicator {
    image: none;
    width: 0;
}

QPushButton#iconButton {
    background: transparent;
    color: %MUTED%;
    border: none;
    border-radius: 8px;
    padding: 0;
    font-size: 15px;
}

QPushButton#iconButton:hover {
    background: %BRAND_SOFT%;
    color: %BRAND_DARK%;
}

QPushButton#dangerIconButton {
    background: transparent;
    color: %MUTED%;
    border: none;
    border-radius: 8px;
    padding: 0;
    font-size: 14px;
}

QPushButton#dangerIconButton:hover {
    background: %DANGER_SOFT%;
    color: %DANGER%;
}

QPushButton#iconButton:disabled,
QPushButton#dangerIconButton:disabled {
    background: transparent;
    border: none;
    color: #CFCADD;
}

QPushButton#sectionChoice {
    background: %SURFACE%;
    color: %TEXT%;
    border: 1px solid %BORDER%;
    border-radius: 10px;
    padding: 12px 14px;
    text-align: left;
    font-weight: 500;
}

QPushButton#sectionChoice:hover {
    background: %SURFACE_ALT%;
    border-color: %BORDER_STRONG%;
}

QPushButton#sectionChoice:checked {
    background: %BRAND_SOFT%;
    border: 1px solid %BRAND%;
    color: %BRAND_DARK%;
    font-weight: 600;
}

QLineEdit, QTextEdit, QPlainTextEdit {
    background: %SURFACE%;
    color: %TEXT%;
    border: 1px solid %BORDER%;
    border-radius: %RADIUS_SM%;
    padding: 8px 10px;
    selection-background-color: %BRAND_SOFT_2%;
    selection-color: %TEXT%;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid %BRAND%;
    background: #FEFDFF;
}

QLineEdit:disabled, QTextEdit:disabled {
    background: %SURFACE_SUNKEN%;
    color: %FAINT%;
}

QScrollArea {
    border: none;
    background: transparent;
}

QScrollArea > QWidget > QWidget {
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: %BORDER_STRONG%;
    min-height: 32px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: %FAINT%;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: none;
    height: 0;
}

QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}

QScrollBar::handle:horizontal {
    background: %BORDER_STRONG%;
    min-width: 32px;
    border-radius: 4px;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {
    background: none;
    width: 0;
}

QMenu {
    background: %SURFACE%;
    border: 1px solid %BORDER%;
    border-radius: 10px;
    padding: 6px;
}

QMenu::item {
    padding: 8px 22px 8px 14px;
    border-radius: 7px;
}

QMenu::item:selected {
    background: %BRAND_SOFT%;
    color: %BRAND_DARK%;
}

QMenu::separator {
    height: 1px;
    background: %BORDER%;
    margin: 5px 8px;
}

QListWidget {
    background: transparent;
    border: none;
    outline: none;
}

QListWidget::item {
    padding: 10px 12px;
    border-radius: 9px;
    color: %TEXT%;
}

QListWidget::item:hover {
    background: %BRAND_SOFT%;
}

QListWidget::item:selected {
    background: %BRAND_SOFT%;
    color: %BRAND_DARK%;
    font-weight: 600;
}

QSplitter::handle {
    background: %BORDER%;
    width: 1px;
    height: 1px;
}

QProgressBar {
    background: %SURFACE_SUNKEN%;
    border: none;
    border-radius: 4px;
    min-height: 8px;
    max-height: 8px;
    text-align: center;
    color: transparent;
}

QProgressBar::chunk {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 %BRAND%, stop: 1 %GRADIENT_END%
    );
    border-radius: 4px;
}

QCheckBox {
    spacing: 8px;
    color: %TEXT%;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 1px solid %BORDER_STRONG%;
    border-radius: 5px;
    background: %SURFACE%;
}

QCheckBox::indicator:hover {
    border-color: %BRAND%;
}

QCheckBox::indicator:checked {
    background: %BRAND%;
    border-color: %BRAND%;
    image: url(%CHECK_ICON%);
}

QCheckBox::indicator:disabled {
    background: %SURFACE_SUNKEN%;
    border-color: %BORDER%;
}

QCheckBox::indicator:checked:disabled {
    background: %BRAND_SOFT_2%;
    border-color: %BRAND_LINE%;
}

QComboBox {
    background: %SURFACE%;
    border: 1px solid %BORDER%;
    border-radius: %RADIUS_SM%;
    padding: 8px 12px;
    min-height: 18px;
}

QComboBox:hover {
    border-color: %BORDER_STRONG%;
}

QComboBox:focus {
    border-color: %BRAND%;
}

QComboBox::drop-down {
    border: none;
    width: 26px;
}

QComboBox::down-arrow {
    image: url(%CHEVRON_ICON%);
    width: 12px;
    height: 12px;
}

QComboBox QAbstractItemView {
    background: %SURFACE%;
    border: 1px solid %BORDER%;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: %BRAND_SOFT%;
    selection-color: %BRAND_DARK%;
}

QMessageBox {
    background: %SURFACE%;
}

QMessageBox QLabel {
    color: %TEXT%;
}

QMessageBox QPushButton {
    min-width: 82px;
}

QInputDialog {
    background: %SURFACE%;
}

QTextEdit#signatureCanvas {
    background: %SURFACE%;
    border: 1px dashed %BORDER_STRONG%;
    border-radius: %RADIUS%;
}

QFrame#manageRow {
    background: %SURFACE_ALT%;
}

QFrame#manageRow:hover {
    background: %BRAND_SOFT%;
}
"""


def stylesheet() -> str:
    replacements = {
        "%TEXT%": TEXT,
        "%TEXT_SOFT%": TEXT_SOFT,
        "%MUTED%": MUTED,
        "%FAINT%": FAINT,
        "%BACKGROUND%": BACKGROUND,
        "%SURFACE%": SURFACE,
        "%SURFACE_ALT%": SURFACE_ALT,
        "%SURFACE_SUNKEN%": SURFACE_SUNKEN,
        "%BORDER%": BORDER,
        "%BORDER_STRONG%": BORDER_STRONG,
        "%BRAND%": BRAND,
        "%BRAND_DARK%": BRAND_DARK,
        "%BRAND_DEEP%": BRAND_DEEP,
        "%BRAND_SOFT%": BRAND_SOFT,
        "%BRAND_SOFT_2%": BRAND_SOFT_2,
        "%BRAND_LINE%": BRAND_LINE,
        "%SUCCESS%": SUCCESS,
        "%SUCCESS_DARK%": SUCCESS_DARK,
        "%DANGER%": DANGER,
        "%DANGER_DARK%": DANGER_DARK,
        "%DANGER_SOFT%": DANGER_SOFT,
        "%GRADIENT_START%": GRADIENT_START,
        "%GRADIENT_END%": GRADIENT_END,
        "%RADIUS%": str(RADIUS),
        "%RADIUS_SM%": str(RADIUS_SM),
        "%CHECK_ICON%": _asset("check.svg"),
        "%CHEVRON_ICON%": _asset("chevron-down.svg"),
    }

    result = _STYLESHEET
    for token, value in replacements.items():
        result = result.replace(token, value)
    return result


def apply_theme(app) -> None:
    """Apply the Fusion style, application font and global stylesheet."""

    app.setStyle("Fusion")
    app.setFont(app_font())
    app.setStyleSheet(stylesheet())

# -*- coding: utf-8 -*-
"""
Thai Mapper - GUI Theme & Style Sheets (Fluent UI / Modern Material)
Tác giả / Bản quyền: © Y Thái Niê (ythainie.mt09@gmail.com)
Mô tả: Hệ thống thiết kế giao diện hiện đại, sang trọng, độ tương phản chuẩn TCVN,
       hoàn toàn không sử dụng Emoji Unicode dễ vỡ font trên hệ điều hành Windows,
       hiển thị hoàn hảo trên mọi tỷ lệ màn hình (100%, 125%, 150%, 200% High-DPI).
"""
import os

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_CHECK_ICON = os.path.join(_BASE_DIR, "resources", "icons", "check_white.svg").replace("\\", "/")
_RADIO_ICON = os.path.join(_BASE_DIR, "resources", "icons", "radio_dot.svg").replace("\\", "/")

_MODERN_STYLE_SHEET_TEMPLATE = """
/* Thiết lập Font chữ Segoe UI sắc nét, kích thước gọn gàng hài hòa */
QWidget {
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
    font-size: 9pt;
    color: #212529;
}

/* Khung GroupBox bo góc tròn mềm mại, nền trắng sạch, tiêu đề xanh lá đậm */
QGroupBox {
    font-weight: 700;
    font-size: 9pt;
    color: #1b5e20;
    border: 1px solid #c8e6c9;
    border-radius: 8px;
    margin-top: 8px;
    padding: 8px 10px 6px 10px;
    background-color: #ffffff;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 6px;
    background-color: #ffffff;
    color: #1b5e20;
}

QGroupBox::indicator {
    width: 15px;
    height: 15px;
    border: 1.5px solid #558b2f;
    border-radius: 4px;
    background-color: #ffffff;
    margin-right: 5px;
}

QGroupBox::indicator:hover {
    border-color: #2e7d32;
    background-color: #fffde7;
}

QGroupBox::indicator:checked {
    border-color: #2e7d32;
    background-color: #2e7d32;
    image: url({check_icon});
}

/* Các trường nhập liệu (Inputs & Dropdowns) */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #ffffff;
    border: 1px solid #c8e6c9;
    border-radius: 5px;
    padding: 3px 8px;
    font-size: 9pt;
    color: #263238;
    selection-background-color: #2e7d32;
    selection-color: #ffffff;
    min-height: 20px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1.5px solid #2e7d32;
    background-color: #fafffa;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    border-left: 1px solid #cfd8dc;
    border-top-right-radius: 6px;
    border-bottom-right-radius: 6px;
    background-color: transparent;
}

/* Menu danh sách xổ xuống (Popup List View) của QComboBox - Chống triệt để lỗi nền đen */
QComboBox QAbstractItemView, QListView {
    background-color: #ffffff;
    color: #212529;
    border: 1px solid #b0bec5;
    border-radius: 6px;
    padding: 4px;
    selection-background-color: #2e7d32;
    selection-color: #ffffff;
    outline: 0px;
}

QComboBox QAbstractItemView::item, QListView::item {
    min-height: 26px;
    padding: 5px 10px;
    border-radius: 4px;
    color: #212529;
    background-color: #ffffff;
}

QComboBox QAbstractItemView::item:hover,
QComboBox QAbstractItemView::item:selected,
QListView::item:hover,
QListView::item:selected {
    background-color: #e8f5e9;
    color: #1b5e20;
    font-weight: 600;
}

/* Trường hợp QComboBox có setEditable(True) như ô Tỷ lệ */
QComboBox:editable {
    background-color: #ffffff;
    color: #263238;
}

QComboBox:editable:focus {
    background-color: #fafffa;
    border: 1.5px solid #2e7d32;
}

QComboBox QLineEdit {
    background-color: transparent;
    color: #263238;
    border: none;
    padding: 0px;
}

/* Tab Widget chính: Thiết kế 6 thẻ Tab tự động dãn đều, bo cong mềm mại Xanh lá - Trắng - Vàng */
QTabWidget::pane {
    border: 1px solid #c8e6c9;
    background: #ffffff;
    border-radius: 10px;
}

QTabBar::tab {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 #f1f8e9);
    color: #1b5e20;
    border: 1px solid #c8e6c9;
    border-radius: 11px;
    padding: 5px 10px;
    margin: 2px 3px 4px 3px;
    min-height: 36px;
    font-size: 8.6pt;
    font-weight: 700;
}

QTabBar::tab:selected {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #43a047, stop:0.5 #2e7d32, stop:1 #1b5e20);
    color: #ffffff;
    border: 1.5px solid #1b5e20;
}

QTabBar::tab:hover:!selected {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fffde7, stop:1 #fff8e1);
    color: #1b5e20;
    border: 1px solid #fbc02d;
}

/* Bảng TableWidget đồng nhất Xanh lá - Trắng */
QTableWidget {
    background-color: #ffffff;
    border: 1px solid #c8e6c9;
    border-radius: 5px;
    gridline-color: #e8f5e9;
    font-size: 8.8pt;
    selection-background-color: #fff8e1;
    selection-color: #1b5e20;
}

QHeaderView::section {
    background-color: #e8f5e9;
    color: #1b5e20;
    font-weight: 700;
    font-size: 8.8pt;
    padding: 5px 6px;
    border: none;
    border-right: 1px solid #c8e6c9;
    border-bottom: 2px solid #2e7d32;
}

QTableCornerButton::section {
    background-color: #e8f5e9;
    border: none;
    border-right: 1px solid #c8e6c9;
    border-bottom: 2px solid #2e7d32;
}

/* Radio button & Checkbox chuẩn Xanh lá - Trắng - Vàng */
QRadioButton, QCheckBox {
    font-size: 9pt;
    color: #263238;
    spacing: 6px;
    background: transparent;
}

QCheckBox::indicator {
    width: 15px;
    height: 15px;
    border: 1.5px solid #558b2f;
    border-radius: 4px;
    background-color: #ffffff;
}

QCheckBox::indicator:hover {
    border-color: #fbc02d;
    background-color: #fffde7;
}

QCheckBox::indicator:checked {
    border-color: #2e7d32;
    background-color: #2e7d32;
    image: url({check_icon});
}

QCheckBox::indicator:checked:hover {
    border-color: #1b5e20;
    background-color: #1b5e20;
}

QCheckBox::indicator:disabled {
    border-color: #cfd8dc;
    background-color: #eceff1;
}

QCheckBox::indicator:checked:disabled {
    border-color: #81c784;
    background-color: #81c784;
    image: url({check_icon});
}

QRadioButton::indicator {
    width: 15px;
    height: 15px;
    border: 1.5px solid #558b2f;
    border-radius: 8px;
    background-color: #ffffff;
}

QRadioButton::indicator:hover {
    border-color: #fbc02d;
    background-color: #fffde7;
}

QRadioButton::indicator:checked {
    border-color: #2e7d32;
    background-color: #ffffff;
    image: url({radio_icon});
}

QRadioButton::indicator:checked:hover {
    border-color: #1b5e20;
}

QRadioButton::indicator:disabled {
    border-color: #cfd8dc;
    background-color: #eceff1;
}

/* Các nhãn ID dành riêng cho Checkbox trạng thái đồng nhất Xanh lá - Vàng đất */
QCheckBox#chk_danger {
    color: #8d6e63;
    font-weight: 700;
}
QCheckBox#chk_primary {
    color: #1b5e20;
    font-weight: 700;
}
QCheckBox#chk_success {
    color: #2e7d32;
    font-weight: 700;
}

QLabel#lbl_logo {
    background-color: transparent;
    border: none;
    padding: 0px;
}

/* Scrollbar mượt mà, thanh mảnh không che nội dung */
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 6px;
    border-radius: 3px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #cfd8dc;
    min-height: 20px;
    border-radius: 3px;
}
QScrollBar::handle:vertical:hover {
    background: #90a4ae;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""

MODERN_STYLE_SHEET = (
    _MODERN_STYLE_SHEET_TEMPLATE
    .replace("{check_icon}", _CHECK_ICON)
    .replace("{radio_icon}", _RADIO_ICON)
)

BUTTON_PRIMARY_STYLE = """
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2e7d32, stop:1 #1b5e20);
    color: #ffffff;
    border: 1px solid #1b5e20;
    border-radius: 5px;
    padding: 6px 14px;
    font-size: 9pt;
    font-weight: 700;
    min-height: 24px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #388e3c, stop:1 #2e7d32);
    border-color: #2e7d32;
}
QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1b5e20, stop:1 #0d3311);
    padding-top: 7px;
}
"""

BUTTON_HERO_STYLE = """
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2e7d32, stop:0.4 #1b5e20, stop:1 #144918);
    color: #ffffff;
    border: 1px solid #0d3311;
    border-radius: 6px;
    padding: 7px 16px;
    font-size: 9.5pt;
    font-weight: 700;
    letter-spacing: 0.2px;
    min-height: 28px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #388e3c, stop:0.4 #256b29, stop:1 #1b5e20);
    border-color: #1b5e20;
}
QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #144918, stop:1 #09240c);
    padding-top: 8px;
}
"""

BUTTON_ACCENT_STYLE = """
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffd54f, stop:1 #fbc02d);
    color: #3e2723;
    border: 1px solid #f9a825;
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 9pt;
    font-weight: 700;
    min-height: 24px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffe082, stop:1 #ffca28);
    border-color: #f57f17;
}
QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fbc02d, stop:1 #f9a825);
    padding-top: 7px;
}
"""

BUTTON_WARNING_STYLE = """
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fff8e1, stop:1 #ffecb3);
    color: #5d4037;
    border: 1px solid #fbc02d;
    border-radius: 5px;
    padding: 6px 14px;
    font-size: 9pt;
    font-weight: 700;
    min-height: 24px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffecb3, stop:1 #ffe082);
    border-color: #f9a825;
}
QPushButton:pressed {
    background: #ffe082;
    padding-top: 7px;
}
"""

BUTTON_DANGER_STYLE = """
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffd54f, stop:1 #f9a825);
    color: #3e2723;
    border: 1px solid #f57f17;
    border-radius: 5px;
    padding: 6px 14px;
    font-size: 9pt;
    font-weight: 700;
    min-height: 24px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffe082, stop:1 #fbc02d);
    border-color: #f57f17;
}
QPushButton:pressed {
    background: #f9a825;
    padding-top: 7px;
}
"""

BUTTON_SECONDARY_STYLE = """
QPushButton {
    background-color: #ffffff;
    color: #1b5e20;
    border: 1px solid #c8e6c9;
    border-radius: 5px;
    padding: 5px 12px;
    font-size: 8.8pt;
    font-weight: 600;
    min-height: 22px;
}
QPushButton:hover {
    background-color: #f1f8e9;
    border-color: #81c784;
    color: #144918;
}
QPushButton:pressed {
    background-color: #e8f5e9;
    padding-top: 6px;
}
"""

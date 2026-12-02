# -*- coding: utf-8 -*-
"""
Module plugin.py - Lớp chính của Thai Mapper Plugin.
Quản lý vòng đời plugin: nạp thanh công cụ, menu, và khởi chạy hộp thoại chức năng.
"""

import os
from qgis.core import QgsMessageLog, Qgis
from qgis.PyQt.QtWidgets import QMessageBox
from qgis.PyQt.QtGui import QAction, QIcon
from .core.styler import import_thai_mapper_style_to_qgis


class ThaiMapper:
    """
    Plugin chính: Thai Mapper
    Tương thích QGIS 3.30+ / Python 3 / PyQt5
    """

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.action = None
        self.action_import_style = None
        self.dialog = None
        self.toolbar = None

    def initGui(self):
        """Khởi tạo giao diện: Action trên thanh công cụ và Menu Plugins."""
        icon_path = os.path.join(self.plugin_dir, 'icon.png')
        icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()

        self.action = QAction(
            icon,
            "Thai Mapper - Biên tập Bản đồ Hiện trạng Rừng",
            self.iface.mainWindow()
        )
        self.action.setObjectName("thaiMapperAction")
        self.action.setToolTip(
            "Thai Mapper: Biên tập bản đồ hiện trạng rừng chuẩn TT 16/2025 & TCVN 11565"
        )
        self.action.triggered.connect(self.run)

        # Action nạp style TCVN 11565
        self.action_import_style = QAction(
            "Nạp bộ Biểu tượng TCVN 11565 vào QGIS",
            self.iface.mainWindow()
        )
        self.action_import_style.setObjectName("thaiMapperImportStyleAction")
        self.action_import_style.setToolTip("Nạp toàn bộ 405+ biểu tượng chuẩn TCVN 11565:2016 vào QGIS Style Manager")
        self.action_import_style.triggered.connect(self.import_styles)

        # 1. Thêm vào thanh công cụ chung Plugin Toolbar
        self.iface.addToolBarIcon(self.action)

        # 2. Tạo một Toolbar chuyên biệt riêng có tên 'Thai Mapper' để dễ nhận diện nhất
        self.toolbar = self.iface.addToolBar("Thai Mapper")
        self.toolbar.setObjectName("ThaiMapperToolBar")
        self.toolbar.addAction(self.action)

        # 3. Thêm vào Menu Plugins chính
        self.iface.addPluginToMenu("&Thai Mapper", self.action)
        self.iface.addPluginToMenu("&Thai Mapper", self.action_import_style)

        # 4. Tự động kiểm tra & nạp Style vào QGIS Style Manager nếu chưa có
        try:
            from qgis.core import QgsStyle
            style = QgsStyle.defaultStyle()
            if "Thai Mapper TCVN11565-2016" not in style.tags():
                import_thai_mapper_style_to_qgis()
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)

    def unload(self):
        """Dọn dẹp và gỡ bỏ Action khỏi thanh công cụ và Menu khi tắt plugin."""
        if self.action:
            self.iface.removePluginMenu("&Thai Mapper", self.action)
            self.iface.removeToolBarIcon(self.action)
            if self.action_import_style:
                self.iface.removePluginMenu("&Thai Mapper", self.action_import_style)
                del self.action_import_style
                self.action_import_style = None
            if self.toolbar:
                self.toolbar.removeAction(self.action)
                del self.toolbar
                self.toolbar = None
            del self.action
            self.action = None

    def run(self):
        """Mở hộp thoại biên tập (tự động nạp lại các mô-đun để luôn cập nhật mã mới nhất)."""
        import importlib
        from . import gui_theme, dialog
        from .core import constants, converter, topology_checker, topology_fixer, styler, labeler, layout_builder, exporter, layer_organizer
        importlib.reload(gui_theme)
        importlib.reload(constants)
        importlib.reload(converter)
        importlib.reload(topology_checker)
        importlib.reload(topology_fixer)
        importlib.reload(styler)
        importlib.reload(labeler)
        importlib.reload(layout_builder)
        importlib.reload(exporter)
        importlib.reload(layer_organizer)
        importlib.reload(dialog)
        self.dialog = dialog.ThaiMapperDialog(self.iface, self.iface.mainWindow())
        self.dialog.exec_()

    def import_styles(self):
        """Kích hoạt nạp bộ style TCVN 11565 trực tiếp từ menu."""
        ok, msg = import_thai_mapper_style_to_qgis()
        if ok:
            QMessageBox.information(
                self.iface.mainWindow(),
                "Thai Mapper - Nạp Style thành công",
                f"{msg}\n\nBạn có thể mở 'Cài Thiết lập ➔ Trình quản lý Kiểu dáng' hoặc 'Bộ chọn Biểu tượng' trong QGIS và tìm theo tag 'Thai Mapper TCVN11565-2016'!"
            )
        else:
            QMessageBox.critical(
                self.iface.mainWindow(),
                "Thai Mapper - Lỗi nạp Style",
                msg
            )

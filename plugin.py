# -*- coding: utf-8 -*-
"""
Module plugin.py - Lớp chính của Thai Mapper Plugin.
Quản lý vòng đời plugin: nạp thanh công cụ, menu, và khởi chạy hộp thoại chức năng.
"""

import os
from qgis.core import QgsMessageLog, Qgis, QgsNetworkAccessManager
from qgis.PyQt.QtCore import QTimer, QUrl
from qgis.PyQt.QtWidgets import QMessageBox, QPushButton
from qgis.PyQt.QtGui import QAction, QIcon, QDesktopServices
from qgis.PyQt.QtNetwork import QNetworkRequest, QNetworkReply
from .core.styler import import_thai_mapper_style_to_qgis


def _parse_version_from_text(text):
    """Trích xuất giá trị version từ nội dung metadata.txt."""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("version="):
            return line.split("=", 1)[1].strip()
    return ""


def _version_tuple(ver_str):
    """Chuyển chuỗi phiên bản (vd '3.2.4') sang tuple số để so sánh."""
    parts = []
    for tok in str(ver_str).strip().split("."):
        digits = "".join(ch for ch in tok if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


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
        self._update_reply = None
        self._update_urls = [
            "https://raw.githubusercontent.com/quanlydongvat/thai_mapper/main/thai_mapper/metadata.txt",
            "https://raw.githubusercontent.com/quanlydongvat/thai_mapper/main/metadata.txt",
        ]
        self._update_url_idx = 0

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

        # 5. Tự động kiểm tra bản cập nhật mới sau khi QGIS khởi động xong (bất đồng bộ)
        QTimer.singleShot(4000, self._check_for_updates_async)

    def unload(self):
        """Dọn dẹp và gỡ bỏ Action khỏi thanh công cụ và Menu khi tắt plugin."""
        if self._update_reply is not None:
            try:
                self._update_reply.abort()
                self._update_reply.deleteLater()
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            self._update_reply = None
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
        self.dialog.exec()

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

    def _get_local_version(self):
        """Đọc phiên bản hiện tại từ metadata.txt cục bộ."""
        meta_path = os.path.join(self.plugin_dir, "metadata.txt")
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                return _parse_version_from_text(f.read())
        except Exception as err:
            QgsMessageLog.logMessage(f"Khong doc duoc metadata.txt: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            return ""

    def _check_for_updates_async(self):
        """Gửi yêu cầu bất đồng bộ kiểm tra phiên bản mới từ GitHub khi khởi động QGIS."""
        if self._update_url_idx >= len(self._update_urls):
            return
        try:
            url = QUrl(self._update_urls[self._update_url_idx])
            req = QNetworkRequest(url)
            if hasattr(QNetworkRequest, "Attribute") and hasattr(QNetworkRequest.Attribute, "RedirectPolicyAttribute"):
                req.setAttribute(
                    QNetworkRequest.Attribute.RedirectPolicyAttribute,
                    QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy,
                )
            self._update_reply = QgsNetworkAccessManager.instance().get(req)
            self._update_reply.finished.connect(self._on_update_reply)
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi kiem tra cap nhat: {err}", "Thai Mapper", Qgis.MessageLevel.Info)

    def _on_update_reply(self):
        """Xử lý kết quả kiểm tra cập nhật và hiển thị thông báo trên MessageBar nếu có bản mới."""
        reply = self._update_reply
        self._update_reply = None
        if reply is None:
            return
        try:
            err_code = reply.error()
            raw_bytes = bytes(reply.readAll()) if err_code == QNetworkReply.NetworkError.NoError else b""
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi doc phan hoi cap nhat: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            reply.deleteLater()
            return
        reply.deleteLater()

        if err_code != QNetworkReply.NetworkError.NoError:
            self._update_url_idx += 1
            if self._update_url_idx < len(self._update_urls):
                self._check_for_updates_async()
            return

        try:
            remote_text = raw_bytes.decode("utf-8", errors="replace")
            remote_ver = _parse_version_from_text(remote_text)
            local_ver = self._get_local_version()
            if remote_ver and local_ver and _version_tuple(remote_ver) > _version_tuple(local_ver):
                self._show_update_notification(local_ver, remote_ver)
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi phan tich phien ban: {err}", "Thai Mapper", Qgis.MessageLevel.Info)

    def _show_update_notification(self, local_ver, remote_ver):
        """Hiển thị thông báo nổi bật trên QGIS MessageBar kèm nút mở cập nhật."""
        try:
            msg_bar = self.iface.messageBar()
            widget = msg_bar.createMessage(
                "Thai Mapper",
                f"Đã có phiên bản mới v{remote_ver} (đang dùng v{local_ver}).",
            )
            btn_update = QPushButton("Cập nhật ngay", widget)
            btn_update.clicked.connect(self._open_plugin_manager_or_releases)
            widget.layout().addWidget(btn_update)
            msg_bar.pushWidget(widget, Qgis.MessageLevel.Info, 15)
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi hien thi thong bao cap nhat: {err}", "Thai Mapper", Qgis.MessageLevel.Info)

    def _open_plugin_manager_or_releases(self):
        """Mở Trình quản lý Plugin của QGIS (hoặc trang Releases trên GitHub nếu không tìm thấy)."""
        try:
            main_win = self.iface.mainWindow() if self.iface else None
            act = main_win.findChild(QAction, "mActionManagePlugins") if main_win else None
            if act is not None:
                act.trigger()
                return
        except Exception as err:
            QgsMessageLog.logMessage(f"Khong mo duoc Plugin Manager: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
        QDesktopServices.openUrl(QUrl("https://github.com/quanlydongvat/thai_mapper/releases"))

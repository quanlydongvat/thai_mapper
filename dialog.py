# -*- coding: utf-8 -*-
"""
Thai Mapper - Main Dialog Interface (5 Tabs)
Tác giả / Bản quyền: © Y Thái Niê (ythainie.mt09@gmail.com)
Mô tả: Giao diện 5 Tab chuyên nghiệp khép kín cho quy trình biên tập bản đồ lâm nghiệp Đắk Lắk:
       1. Chuẩn hóa dữ liệu (Định dạng GPKG & Font Unicode)
       2. Sửa lỗi Topology (Kiểm tra Overlap, Gap, Sliver & Đánh lại số lô)
       3. Biên tập Bản đồ (Tô màu 100% LDLR, Nhãn đồ họa & Print Layout TCVN 11565)
       4. Thống kê & Thực địa (PivotTable Excel/CSV & KML/KMZ Locus Map)
       5. Hướng dẫn sử dụng & Bản quyền
"""

import os
import re
from datetime import datetime
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit, QComboBox,
    QCheckBox, QPushButton, QProgressBar, QMessageBox,
    QTabWidget, QTabBar, QWidget, QGroupBox, QSpinBox, QDoubleSpinBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QRadioButton,
    QButtonGroup, QFileDialog, QScrollArea, QFrame, QTextBrowser,
    QApplication, QSizePolicy, QListView, QListWidget, QListWidgetItem,
    QAbstractItemView
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QFont, QColor, QIcon

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsGeometry,
    QgsField,
    QgsWkbTypes,
    QgsMarkerSymbol,
    QgsSimpleMarkerSymbolLayer,
    QgsCategorizedSymbolRenderer,
    QgsRendererCategory,
    QgsMessageLog,
    Qgis
)

# Import các module từ core
from .core.converter import (
    convert_layer_encoding,
    convert_to_gpkg,
    batch_convert_folder_to_gpkg,
    clean_layer_attributes
)
from .core.vn2000_meridians import VN2000_PROVINCES, get_province_crs, get_province_info
from .core.topology_checker import TopologyChecker, ERROR_TYPE_META, batch_check_layers
from .core.topology_fixer import (
    TopologyFixer,
    fix_single_error_in_place,
    merge_selected_features_in_place,
    delete_holes_selected_in_place,
    export_topology_report,
    split_multipart_to_singleparts,
    auto_renumber_parcels,
    delete_holes_from_layer,
    snap_layer_boundaries
)
from .core.styler import (
    apply_style_runght,
    apply_style_boundaries_and_base,
    style_hydro_topo_layers,
    style_tkkl_layers,
    style_bo_and_rghcl_layers,
    style_traffic_and_cnl_layers,
    style_dhtext_layer,
    style_hctext_layer,
    optimize_layer_tree_order,
    import_thai_mapper_style_to_qgis,
    find_project_layers,
    find_all_project_layers
)
from .core.labeler import (
    create_tieu_khu_labels,
    create_khoanh_labels,
    create_parcel_labels,
    create_tk_kh_labels,
    find_best_tk_kh_source_layer
)
from .core.layout_builder import (
    create_daklak_print_layout,
    create_vuviec_print_layout,
    extract_violation_and_create_layout,
    auto_cluster_forest_regions,
    get_layer_tieu_khu_stats,
    create_movable_frame_layout,
    sync_movable_frame_to_layout,
    calculate_optimal_map_scale,
    suggest_best_page_size,
    create_drawing_envelope_layer,
    read_user_drawn_envelopes,
    add_region_from_current_selection,
    create_single_region_print_layout
)
from .core.exporter import (
    export_area_statistics,
    export_layer_to_kml_kmz,
    get_layer_filterable_fields,
    get_field_unique_values,
)
from .core.layer_organizer import organize_project_layers
from .core.tt63_mapper import (
    TT63_15_CATALOG,
    convert_layer_to_tt63,
    apply_style_runght_tt63,
    suggest_tt63_scale_by_area,
    export_tt63_statistics,
)
from .gui_theme import (
    MODERN_STYLE_SHEET,
    BUTTON_PRIMARY_STYLE,
    BUTTON_HERO_STYLE,
    BUTTON_ACCENT_STYLE,
    BUTTON_WARNING_STYLE,
    BUTTON_SECONDARY_STYLE
)
from .gui_header import ForestHeaderBanner


def _apply_laptop_responsive_size(dlg, pref_w, pref_h, min_w=720, min_h=460):
    """Tự động điều chỉnh kích thước cửa sổ vừa vặn màn hình laptop (1366x768, 1080p@125%-150%) và căn giữa."""
    try:
        scr = QApplication.primaryScreen()
        if scr:
            avail = scr.availableGeometry()
            w = min(pref_w, int(avail.width() * 0.90))
            h = min(pref_h, int(avail.height() * 0.90))
            dlg.setMinimumSize(min(min_w, w), min(min_h, h))
            dlg.resize(w, h)
            dlg.move(avail.x() + (avail.width() - w) // 2, avail.y() + (avail.height() - h) // 2)
            return
    except Exception as err:
        QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
    dlg.setMinimumSize(min_w, min_h)
    dlg.resize(pref_w, pref_h)


class MultiValueFilterDialog(QDialog):
    """Hộp thoại tích chọn nhanh 1 hoặc nhiều giá trị để lọc xuất dữ liệu (Chủ rừng, Tiểu khu, Khoảnh, LDLR...)."""

    def __init__(self, parent, field_label, val_counts, preselected=None):
        super().__init__(parent)
        self.setWindowTitle(f"Chọn giá trị lọc - {field_label}")
        self.resize(480, 460)
        self._selected_values = []
        pre_set = set(preselected or [])

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        lbl_info = QLabel(f"<b>Tích chọn một hoặc nhiều giá trị của trường <span style='color:#1b5e20;'>{field_label}</span>:</b>")
        lay.addWidget(lbl_info)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Gõ từ khóa để tìm nhanh (chủ rừng, tiểu khu, mã trạng thái...)")
        self.txt_search.textChanged.connect(self._filter_items)
        lay.addWidget(self.txt_search)

        h_quick = QHBoxLayout()
        btn_all = QPushButton("Chọn tất cả (đang hiện)")
        btn_all.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_all.clicked.connect(lambda: self._set_visible_checked(True))
        btn_none = QPushButton("Bỏ chọn tất cả")
        btn_none.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_none.clicked.connect(lambda: self._set_visible_checked(False))
        h_quick.addWidget(btn_all)
        h_quick.addWidget(btn_none)
        lay.addLayout(h_quick)

        self.list_widget = QListWidget()
        for val_str, cnt in val_counts:
            item = QListWidgetItem(f"{val_str}   ({cnt} đối tượng)")
            item.setData(Qt.ItemDataRole.UserRole, val_str)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            is_chk = (val_str in pre_set) if pre_set else False
            item.setCheckState(Qt.CheckState.Checked if is_chk else Qt.CheckState.Unchecked)
            self.list_widget.addItem(item)
        lay.addWidget(self.list_widget, 1)

        h_bot = QHBoxLayout()
        h_bot.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("Áp dụng bộ lọc")
        btn_ok.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_ok.clicked.connect(self._on_accept)
        h_bot.addWidget(btn_cancel)
        h_bot.addWidget(btn_ok)
        lay.addLayout(h_bot)

    def _filter_items(self, text):
        kw = text.strip().lower()
        for idx in range(self.list_widget.count()):
            it = self.list_widget.item(idx)
            it.setHidden(bool(kw and kw not in it.text().lower()))

    def _set_visible_checked(self, checked):
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for idx in range(self.list_widget.count()):
            it = self.list_widget.item(idx)
            if not it.isHidden():
                it.setCheckState(state)

    def _on_accept(self):
        chosen = []
        for idx in range(self.list_widget.count()):
            it = self.list_widget.item(idx)
            if it.checkState() == Qt.CheckState.Checked:
                chosen.append(it.data(Qt.ItemDataRole.UserRole))
        self._selected_values = chosen
        self.accept()

    def selected_values(self):
        return self._selected_values


class ParcelLabelConfigDialog(QDialog):
    """Hộp thoại cấu hình Tạo lớp Nhãn lô độc lập chuẩn TCVN 11565:2016."""

    def __init__(self, parent=None, default_scale=25000):
        super(ParcelLabelConfigDialog, self).__init__(parent)
        self.default_scale = default_scale
        self.setWindowTitle("Tạo lớp Nhãn lô TCVN 11565:2016 (Độc lập) - Thai Mapper")
        self.resize(640, 520)
        self.setMinimumWidth(580)
        self.setStyleSheet(MODERN_STYLE_SHEET)
        self._setup_ui()
        self._populate_layers()
        self._on_mode_changed()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # 1. Header Card
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e8f5e9, stop:1 #f1f8e9);
                border: 1px solid #c8e6c9;
                border-left: 5px solid #2e7d32;
                border-radius: 6px;
                padding: 10px 14px;
            }
        """)
        h_l = QVBoxLayout(card)
        h_l.setContentsMargins(0, 0, 0, 0)
        h_l.setSpacing(4)
        t_lbl = QLabel("<b>🏷️ TẠO LỚP NHÃN LÔ ĐỘC LẬP CHUẨN TCVN 11565:2016</b>")
        t_lbl.setStyleSheet("color: #1b5e20; font-size: 11pt;")
        h_l.addWidget(t_lbl)
        sub_lbl = QLabel(
            "Tự động tính vị trí đặt nhãn chắc chắn bên trong lô rừng (<i>Pole of Inaccessibility</i>). "
            "Hiển thị dạng phân số <b>(Số lô - Mã LDLR / Diện tích ha)</b>, hỗ trợ lưu ra file mới, ghi vào file có sẵn "
            "hoặc lớp tạm, cho phép kéo di chuyển linh hoạt."
        )
        sub_lbl.setWordWrap(True)
        sub_lbl.setStyleSheet("color: #37474f; font-size: 9pt;")
        h_l.addWidget(sub_lbl)
        layout.addWidget(card)

        # 2. Chọn lớp Hiện trạng rừng nguồn
        grp_src = QGroupBox("1. Chọn lớp Hiện trạng rừng nguồn (Polygon)")
        grp_src.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        l_src = QHBoxLayout(grp_src)
        l_src.setContentsMargins(10, 10, 10, 10)
        l_src.setSpacing(8)
        self.cmb_src = QComboBox()
        self.cmb_src.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        l_src.addWidget(self.cmb_src, 1)

        btn_refresh = QPushButton("Làm mới")
        btn_refresh.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_refresh.clicked.connect(self._populate_layers)
        l_src.addWidget(btn_refresh)
        layout.addWidget(grp_src)

        # 3. Chế độ lưu kết quả
        grp_mode = QGroupBox("2. Chế độ lưu kết quả lớp Nhãn lô")
        grp_mode.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        l_mode = QVBoxLayout(grp_mode)
        l_mode.setContentsMargins(10, 10, 10, 10)
        l_mode.setSpacing(8)

        # Mode 1: Tạo file mới
        self.rb_new = QRadioButton("Tạo file mới (.gpkg / .shp)")
        self.rb_new.setChecked(True)
        l_mode.addWidget(self.rb_new)

        self.w_new = QWidget()
        h_new = QHBoxLayout(self.w_new)
        h_new.setContentsMargins(20, 0, 0, 0)
        h_new.setSpacing(8)
        self.txt_new_path = QLineEdit()
        self.txt_new_path.setPlaceholderText("Đường dẫn file nhãn lô mới (.gpkg hoặc .shp)...")
        h_new.addWidget(self.txt_new_path, 1)
        self.btn_browse_new = QPushButton("Chọn nơi lưu...")
        self.btn_browse_new.setStyleSheet(BUTTON_SECONDARY_STYLE)
        self.btn_browse_new.clicked.connect(self._browse_new_file)
        h_new.addWidget(self.btn_browse_new)
        l_mode.addWidget(self.w_new)

        # Mode 2: Lưu vào file có sẵn
        self.rb_exist = QRadioButton("Lưu vào file có sẵn (.gpkg / .shp hoặc lớp điểm đang mở)")
        l_mode.addWidget(self.rb_exist)

        self.w_exist = QWidget()
        v_exist = QVBoxLayout(self.w_exist)
        v_exist.setContentsMargins(20, 0, 0, 0)
        v_exist.setSpacing(6)

        h_exist_file = QHBoxLayout()
        h_exist_file.setSpacing(8)
        self.cmb_exist_lyr = QComboBox()
        self.cmb_exist_lyr.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        h_exist_file.addWidget(self.cmb_exist_lyr, 1)
        self.btn_browse_exist = QPushButton("Duyệt file...")
        self.btn_browse_exist.setStyleSheet(BUTTON_SECONDARY_STYLE)
        self.btn_browse_exist.clicked.connect(self._browse_exist_file)
        h_exist_file.addWidget(self.btn_browse_exist)
        v_exist.addLayout(h_exist_file)

        # Tùy chọn Ghi đè / Ghi thêm
        h_exist_opt = QHBoxLayout()
        h_exist_opt.setSpacing(16)
        self.rb_overwrite = QRadioButton("Ghi đè (Xóa dữ liệu cũ, ghi mới)")
        self.rb_overwrite.setChecked(True)
        self.rb_append = QRadioButton("Ghi thêm (Giữ dữ liệu cũ, thêm mới)")
        h_exist_opt.addWidget(self.rb_overwrite)
        h_exist_opt.addWidget(self.rb_append)
        h_exist_opt.addStretch()
        v_exist.addLayout(h_exist_opt)
        l_mode.addWidget(self.w_exist)

        # Mode 3: Memory layer
        self.rb_mem = QRadioButton("Tạo lớp tạm trên QGIS (Memory)")
        l_mode.addWidget(self.rb_mem)

        self.btn_grp_mode = QButtonGroup(self)
        self.btn_grp_mode.addButton(self.rb_new, 1)
        self.btn_grp_mode.addButton(self.rb_exist, 2)
        self.btn_grp_mode.addButton(self.rb_mem, 3)
        self.btn_grp_mode.buttonClicked.connect(self._on_mode_changed)

        layout.addWidget(grp_mode)

        # 4. Tùy chọn nâng cao
        grp_opt = QGroupBox("3. Tùy chọn hiển thị & Chống trùng nhãn")
        grp_opt.setStyleSheet("QGroupBox { font-weight: bold; color: #37474f; }")
        l_opt = QVBoxLayout(grp_opt)
        l_opt.setContentsMargins(10, 10, 10, 10)
        l_opt.setSpacing(8)

        self.chk_disable_source = QCheckBox("Tự động tắt nhãn trực tiếp trên lớp Hiện trạng rừng (tránh trùng chữ)")
        self.chk_disable_source.setChecked(True)
        l_opt.addWidget(self.chk_disable_source)

        h_sc = QHBoxLayout()
        h_sc.addWidget(QLabel("Tỷ lệ bản đồ dự kiến (để căn chỉnh cỡ font chuẩn TCVN):"))
        self.cmb_scale = QComboBox()
        self.cmb_scale.addItems(["1:2,000", "1:5,000", "1:10,000", "1:25,000", "1:50,000"])
        sc_str = f"1:{self.default_scale:,}"
        idx_sc = self.cmb_scale.findText(sc_str)
        if idx_sc >= 0:
            self.cmb_scale.setCurrentIndex(idx_sc)
        else:
            self.cmb_scale.setCurrentText("1:25,000")
        h_sc.addWidget(self.cmb_scale)
        h_sc.addStretch()
        l_opt.addLayout(h_sc)
        layout.addWidget(grp_opt)

        # 5. Buttons footer
        h_btn = QHBoxLayout()
        h_btn.setSpacing(10)
        self.btn_create = QPushButton("🏷️ Bắt đầu Tạo Lớp Nhãn Lô")
        self.btn_create.setStyleSheet(BUTTON_HERO_STYLE)
        self.btn_create.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_create.clicked.connect(self._run_create)
        h_btn.addWidget(self.btn_create, 2)

        self.btn_cancel = QPushButton("Đóng")
        self.btn_cancel.setStyleSheet(BUTTON_SECONDARY_STYLE)
        self.btn_cancel.clicked.connect(self.reject)
        h_btn.addWidget(self.btn_cancel, 1)

        layout.addLayout(h_btn)

    def _populate_layers(self):
        """Quét và nạp danh sách các lớp trong project vào ComboBox."""
        self.cmb_src.clear()
        self.cmb_exist_lyr.clear()

        project = QgsProject.instance()
        all_layers = list(project.mapLayers().values())

        poly_layers = []
        point_layers = []

        default_src_idx = -1
        default_src_score = -1
        for lyr in all_layers:
            if not lyr.isValid() or not lyr.isSpatial():
                continue
            geom_type = lyr.geometryType()
            if geom_type == 2 or lyr.wkbType() in (QgsWkbTypes.Type.Polygon, QgsWkbTypes.Type.MultiPolygon, QgsWkbTypes.GeometryType.PolygonGeometry):
                poly_layers.append(lyr)
                lname = lyr.name().lower()
                if any(tok in lname for tok in ('nhan_tieukhu', 'nhan_khoanh', 'nhan_lo', 'vung_vipham', '_dh2', '_tv')):
                    score = -1
                elif any(tok in lname for tok in ('_tkkl', 'tkkl', 'tk_khoanh', 'khoanh_lo', 'tieu_khu', 'tieukhu', 'rgln')):
                    score = 100
                elif '_runght' in lname or 'runght' in lname or 'dbr' in lname:
                    score = 50
                else:
                    score = 0
                if score > default_src_score and score > 0:
                    default_src_score = score
                    default_src_idx = len(poly_layers) - 1
            elif geom_type == 0 or lyr.wkbType() in (QgsWkbTypes.Type.Point, QgsWkbTypes.Type.MultiPoint, QgsWkbTypes.GeometryType.PointGeometry):
                point_layers.append(lyr)

        for lyr in poly_layers:
            self.cmb_src.addItem(f"{lyr.name()} ({lyr.featureCount()} đối tượng)", lyr)

        for lyr in point_layers:
            if 'tenlo' in lyr.name().lower():
                self.cmb_src.addItem(f"{lyr.name()} [Nhãn Lô MapInfo]", lyr)

        if default_src_idx >= 0:
            self.cmb_src.setCurrentIndex(default_src_idx)

        for lyr in point_layers:
            self.cmb_exist_lyr.addItem(f"{lyr.name()} ({lyr.featureCount()} điểm)", lyr)

    def _on_mode_changed(self):
        """Kích hoạt/vô hiệu hóa các trường theo chế độ lưu đã chọn."""
        is_new = self.rb_new.isChecked()
        is_exist = self.rb_exist.isChecked()

        self.w_new.setEnabled(is_new)
        self.w_exist.setEnabled(is_exist)

    def _browse_new_file(self):
        """Mở hộp thoại chọn nơi lưu file mới."""
        src_layer = self.cmb_src.currentData()
        initial_name = "Nhan_Lo.gpkg"
        if src_layer and src_layer.source():
            src_dir = os.path.dirname(src_layer.source())
            if os.path.isdir(src_dir):
                initial_name = os.path.join(src_dir, "Nhan_Lo.gpkg")

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Chọn nơi lưu file Nhãn lô mới",
            initial_name,
            "GeoPackage (*.gpkg);;Shapefile (*.shp)"
        )
        if file_path:
            self.txt_new_path.setText(file_path)

    def _browse_exist_file(self):
        """Mở hộp thoại duyệt file điểm có sẵn từ đĩa."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file lớp điểm có sẵn",
            "",
            "Vector File (*.gpkg *.shp);;GeoPackage (*.gpkg);;Shapefile (*.shp);;Tất cả tệp (*.*)"
        )
        if file_path:
            self.cmb_exist_lyr.setEditable(True)
            self.cmb_exist_lyr.setEditText(file_path)

    def _run_create(self):
        """Thực thi tạo lớp nhãn lô theo cấu hình."""
        src_layer = self.cmb_src.currentData()
        if not src_layer or not src_layer.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn hợp lệ!")
            return

        scale_txt = self.cmb_scale.currentText().replace("1:", "").replace("1 :", "").replace(",", "").replace(".", "").strip()
        try:
            scale_val = int(scale_txt)
        except Exception:
            scale_val = 25000

        disable_source = self.chk_disable_source.isChecked()

        if self.rb_new.isChecked():
            mode = "new_file"
            output_path = self.txt_new_path.text().strip()
            if not output_path:
                QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn hoặc nhập đường dẫn lưu file mới!")
                return
            overwrite = True
        elif self.rb_exist.isChecked():
            mode = "existing_file"
            cur_data = self.cmb_exist_lyr.currentData()
            if cur_data and isinstance(cur_data, QgsVectorLayer):
                output_path = cur_data
            else:
                output_path = self.cmb_exist_lyr.currentText().strip()

            if not output_path:
                QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp điểm đang mở hoặc duyệt file đích có sẵn!")
                return
            overwrite = self.rb_overwrite.isChecked()
        else:
            mode = "memory"
            output_path = None
            overwrite = True

        self.btn_create.setEnabled(False)
        self.btn_create.setText("⏳ Đang tính toán và tạo nhãn lô...")
        QApplication.processEvents()

        try:
            ok, res_lyr, msg = create_parcel_labels(
                layer_runght=src_layer,
                mode=mode,
                output_path=output_path,
                overwrite=overwrite,
                scale_val=scale_val,
                disable_source_labels=disable_source,
                project=QgsProject.instance()
            )
            if ok:
                QMessageBox.information(
                    self,
                    "Thành công",
                    f"{msg}\n\n"
                    f"✓ Đã nạp lớp '{res_lyr.name()}' vào QGIS.\n"
                    f"✓ Nhãn phân số (Số lô - Mã LDLR / Diện tích) đã căn giữa chuẩn TCVN 11565.\n"
                    f"✓ Có thể bật chế độ Biên tập (Edit) để kéo di chuyển nhãn theo ý muốn!"
                )
                self.accept()
            else:
                QMessageBox.critical(self, "Lỗi", f"Không thể tạo lớp nhãn lô:\n{msg}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi ngoại lệ", f"Đã xảy ra lỗi trong quá trình tạo nhãn:\n{str(e)}")
        finally:
            self.btn_create.setEnabled(True)
            self.btn_create.setText("🏷️ Bắt đầu Tạo Lớp Nhãn Lô")


class TkKhLabelConfigDialog(QDialog):
    """Hộp thoại cấu hình Tạo lớp Nhãn Tiểu khu và Khoảnh chuẩn TCVN 11565:2016."""

    def __init__(self, parent=None, default_scale=25000):
        super(TkKhLabelConfigDialog, self).__init__(parent)
        self.default_scale = default_scale
        self.setWindowTitle("Tùy chọn Nhãn Tiểu khu & Khoảnh TCVN 11565 - Thai Mapper")
        self.resize(600, 560)
        self.setMinimumWidth(540)
        self.setStyleSheet(MODERN_STYLE_SHEET)
        self._setup_ui()
        self._populate_layers()
        self._on_scale_changed()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # 1. Header Card
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e8f5e9, stop:1 #f1f8e9);
                border: 1px solid #c8e6c9;
                border-left: 5px solid #2e7d32;
                border-radius: 6px;
                padding: 10px 14px;
            }
        """)
        h_l = QVBoxLayout(card)
        h_l.setContentsMargins(0, 0, 0, 0)
        h_l.setSpacing(4)
        t_lbl = QLabel("<b>🏷️ TÙY CHỌN TẠO NHÃN TIỂU KHU &amp; KHOẢNH (TCVN 11565:2016)</b>")
        t_lbl.setStyleSheet("color: #1b5e20; font-size: 11pt;")
        h_l.addWidget(t_lbl)
        sub_lbl = QLabel(
            "Ưu tiên lấy nhãn từ lớp Tiểu khu – Khoảnh (_lntext dạng Điểm hoặc _tkkl dạng Vùng/Đường). "
            "Nếu dùng lớp vùng, tự động đặt nhãn tại lô đại diện lớn nhất và dịch tâm góc 45° chống đè chữ."
        )
        sub_lbl.setWordWrap(True)
        sub_lbl.setStyleSheet("color: #37474f; font-size: 9pt;")
        h_l.addWidget(sub_lbl)
        layout.addWidget(card)

        # 2. Chọn lớp Tiểu khu / Khoảnh nguồn
        grp_src = QGroupBox("1. Chọn lớp Tiểu khu / Khoảnh nguồn (Ưu tiên _tkkl / _lntext)")
        grp_src.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        l_src = QHBoxLayout(grp_src)
        l_src.setContentsMargins(10, 10, 10, 10)
        l_src.setSpacing(8)
        self.cmb_src = QComboBox()
        self.cmb_src.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        l_src.addWidget(self.cmb_src, 1)

        btn_browse_lntext = QPushButton("📂 Chọn file _lntext...")
        btn_browse_lntext.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_browse_lntext.setToolTip("Nạp trực tiếp tệp MapInfo *_lntext.TAB/.gpkg/.shp từ ổ đĩa")
        btn_browse_lntext.clicked.connect(self._browse_lntext_file)
        l_src.addWidget(btn_browse_lntext)

        btn_refresh = QPushButton("Làm mới")
        btn_refresh.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_refresh.clicked.connect(self._populate_layers)
        l_src.addWidget(btn_refresh)
        layout.addWidget(grp_src)

        # 3. Chọn Tỷ lệ Bản đồ (Scale)
        grp_scale = QGroupBox("2. Tỷ lệ bản đồ dự kiến (Căn chỉnh kích thước chuẩn TCVN 11565)")
        grp_scale.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        l_scale = QVBoxLayout(grp_scale)
        l_scale.setContentsMargins(10, 10, 10, 10)
        l_scale.setSpacing(6)

        h_sc = QHBoxLayout()
        h_sc.addWidget(QLabel("Tỷ lệ biên tập / in ấn:"))
        self.cmb_scale = QComboBox()
        self.cmb_scale.addItems(["1:2,000", "1:5,000", "1:10,000", "1:25,000", "1:50,000", "1:100,000"])
        sc_str = f"1:{self.default_scale:,}"
        idx_sc = self.cmb_scale.findText(sc_str)
        if idx_sc >= 0:
            self.cmb_scale.setCurrentIndex(idx_sc)
        else:
            self.cmb_scale.setCurrentText("1:25,000")
        self.cmb_scale.currentTextChanged.connect(self._on_scale_changed)
        h_sc.addWidget(self.cmb_scale, 1)
        l_scale.addLayout(h_sc)

        self.lbl_scale_hint = QLabel("<i>(Gợi ý chuẩn: 1:25.000 cho cấp Xã, TK vòng tròn 9mm chữ 10pt; Khoảnh vòng tròn 5.5mm chữ 8pt)</i>")
        self.lbl_scale_hint.setStyleSheet("color: #546e7a; font-size: 8.5pt;")
        l_scale.addWidget(self.lbl_scale_hint)
        layout.addWidget(grp_scale)

        # 4. Tùy chọn chi tiết ký hiệu & cỡ chữ
        grp_cfg = QGroupBox("3. Cấu hình Ký hiệu Đồ họa && Cỡ Font (TCVN 11565)")
        grp_cfg.setStyleSheet("QGroupBox { font-weight: bold; color: #37474f; }")
        l_cfg = QHBoxLayout(grp_cfg)
        l_cfg.setContentsMargins(10, 10, 10, 10)
        l_cfg.setSpacing(14)

        # Cột Trái: Tiểu khu
        box_tk = QGroupBox("🔵 Nhãn Tiểu khu (Nhan_TieuKhu)")
        box_tk.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        v_tk = QVBoxLayout(box_tk)
        v_tk.setSpacing(6)

        self.chk_create_tk = QCheckBox("Tạo lớp Nhãn Tiểu khu")
        self.chk_create_tk.setChecked(True)
        v_tk.addWidget(self.chk_create_tk)

        h_tk_c = QHBoxLayout()
        h_tk_c.addWidget(QLabel("Vòng tròn (mm):"))
        self.spn_tk_circle = QDoubleSpinBox()
        self.spn_tk_circle.setRange(4.0, 25.0)
        self.spn_tk_circle.setSingleStep(0.5)
        self.spn_tk_circle.setValue(9.0)
        h_tk_c.addWidget(self.spn_tk_circle)
        v_tk.addLayout(h_tk_c)

        h_tk_f = QHBoxLayout()
        h_tk_f.addWidget(QLabel("Cỡ chữ số (pt):"))
        self.spn_tk_font = QSpinBox()
        self.spn_tk_font.setRange(6, 28)
        self.spn_tk_font.setValue(10)
        h_tk_f.addWidget(self.spn_tk_font)
        v_tk.addLayout(h_tk_f)

        self.chk_tk_shift = QCheckBox("Dịch tâm né Khoảnh (45°)")
        self.chk_tk_shift.setChecked(True)
        v_tk.addWidget(self.chk_tk_shift)

        h_tk_s = QHBoxLayout()
        h_tk_s.addWidget(QLabel("Độ lệch tâm (mm):"))
        self.spn_tk_shift = QDoubleSpinBox()
        self.spn_tk_shift.setRange(2.0, 30.0)
        self.spn_tk_shift.setSingleStep(0.5)
        self.spn_tk_shift.setValue(11.0)
        h_tk_s.addWidget(self.spn_tk_shift)
        v_tk.addLayout(h_tk_s)

        l_cfg.addWidget(box_tk, 1)

        # Cột Phải: Khoảnh
        box_kh = QGroupBox("⚫ Nhãn Khoảnh (Nhan_Khoanh)")
        box_kh.setStyleSheet("QGroupBox { font-weight: bold; color: #212121; }")
        v_kh = QVBoxLayout(box_kh)
        v_kh.setSpacing(6)

        self.chk_create_kh = QCheckBox("Tạo lớp Nhãn Khoảnh")
        self.chk_create_kh.setChecked(True)
        v_kh.addWidget(self.chk_create_kh)

        h_kh_c = QHBoxLayout()
        h_kh_c.addWidget(QLabel("Vòng tròn (mm):"))
        self.spn_kh_circle = QDoubleSpinBox()
        self.spn_kh_circle.setRange(3.0, 18.0)
        self.spn_kh_circle.setSingleStep(0.5)
        self.spn_kh_circle.setValue(5.5)
        h_kh_c.addWidget(self.spn_kh_circle)
        v_kh.addLayout(h_kh_c)

        h_kh_f = QHBoxLayout()
        h_kh_f.addWidget(QLabel("Cỡ chữ số (pt):"))
        self.spn_kh_font = QSpinBox()
        self.spn_kh_font.setRange(5, 20)
        self.spn_kh_font.setValue(8)
        h_kh_f.addWidget(self.spn_kh_font)
        v_kh.addLayout(h_kh_f)

        v_kh.addStretch()
        l_cfg.addWidget(box_kh, 1)

        layout.addWidget(grp_cfg)

        # 5. Buttons footer
        h_btn = QHBoxLayout()
        h_btn.setSpacing(10)
        self.btn_create = QPushButton("🏷️ Bắt đầu Tạo Nhãn Tiểu khu && Khoảnh")
        self.btn_create.setStyleSheet(BUTTON_HERO_STYLE)
        self.btn_create.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_create.clicked.connect(self._run_create)
        h_btn.addWidget(self.btn_create, 2)

        self.btn_cancel = QPushButton("Đóng")
        self.btn_cancel.setStyleSheet(BUTTON_SECONDARY_STYLE)
        self.btn_cancel.clicked.connect(self.reject)
        h_btn.addWidget(self.btn_cancel, 1)

        layout.addLayout(h_btn)

    def _populate_layers(self):
        self.cmb_src.clear()
        prj = QgsProject.instance()
        excluded_tokens = (
            'nhan_tieukhu', 'nhan_khoanh', 'nhan_lo', 'dinh_vipham', 'vung_vipham',
            '_dh1', '_dh2', '_tv1', '_tv2', '_gth', '_bo', '_rghcl', '_hctext', '_dhtext'
        )
        geom_tags = {
            QgsWkbTypes.GeometryType.PointGeometry: "[Điểm]",
            QgsWkbTypes.GeometryType.LineGeometry: "[Đường]",
            QgsWkbTypes.GeometryType.PolygonGeometry: "[Vùng]",
        }
        for lyr in prj.mapLayers().values():
            if not isinstance(lyr, QgsVectorLayer) or not lyr.isValid() or not lyr.isSpatial():
                continue
            gtype = lyr.geometryType()
            if gtype not in geom_tags:
                continue
            lname = lyr.name().lower()
            if any(tok in lname for tok in excluded_tokens):
                continue
            self.cmb_src.addItem(f"{lyr.name()} {geom_tags[gtype]}", lyr)

        best_lyr = find_best_tk_kh_source_layer(prj)
        if best_lyr is not None:
            idx = self.cmb_src.findData(best_lyr)
            if idx >= 0:
                self.cmb_src.setCurrentIndex(idx)

    def _browse_lntext_file(self):
        """Mở hộp thoại chọn trực tiếp tệp *_lntext (.tab/.gpkg/.shp) từ ổ đĩa và nạp vào dự án."""
        start_dir = ""
        cur_lyr = self.cmb_src.currentData()
        if cur_lyr and isinstance(cur_lyr, QgsVectorLayer):
            src_p = cur_lyr.source().split("|")[0]
            if src_p and os.path.exists(os.path.dirname(src_p)):
                start_dir = os.path.dirname(src_p)

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn tệp nhãn Tiểu khu / Khoảnh (*_lntext)",
            start_dir,
            "MapInfo TAB / Vector (*.tab *.TAB *.gpkg *.shp);;Tất cả tệp (*.*)"
        )
        if not file_path:
            return

        prj = QgsProject.instance()
        norm_target = os.path.normcase(os.path.abspath(file_path))
        existing_lyr = None
        for lyr in prj.mapLayers().values():
            if not isinstance(lyr, QgsVectorLayer):
                continue
            lyr_p = lyr.source().split("|")[0]
            if lyr_p and os.path.normcase(os.path.abspath(lyr_p)) == norm_target:
                existing_lyr = lyr
                break

        if existing_lyr is None:
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            new_lyr = QgsVectorLayer(file_path, base_name, "ogr")
            if not new_lyr.isValid():
                QMessageBox.warning(self, "Lỗi mở tệp", f"Không thể mở tệp dữ liệu:\n{file_path}")
                return
            prj.addMapLayer(new_lyr)
            target_lyr = new_lyr
        else:
            target_lyr = existing_lyr

        self._populate_layers()
        idx = self.cmb_src.findData(target_lyr)
        if idx >= 0:
            self.cmb_src.setCurrentIndex(idx)

    def _on_scale_changed(self):
        scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace("1:", "").replace(",", "").replace(".", "").strip()
        try:
            scale_val = int(scale_txt)
        except Exception:
            scale_val = 25000

        # Cấu hình kích thước gợi ý theo chuẩn TCVN 11565 cho từng tỷ lệ
        # (tk_circle, tk_font, tk_shift, kh_circle, kh_font)
        presets = {
            2000: (8.0, 9, 9.0, 4.5, 7),
            5000: (8.5, 10, 10.0, 5.0, 7),
            10000: (9.0, 10, 11.0, 5.2, 8),
            25000: (9.0, 10, 11.0, 5.5, 8),
            50000: (8.5, 9, 10.0, 5.0, 7),
            100000: (8.0, 8, 9.0, 4.5, 6)
        }
        cfg = presets.get(scale_val, (9.0, 10, 11.0, 5.5, 8))
        self.spn_tk_circle.setValue(cfg[0])
        self.spn_tk_font.setValue(cfg[1])
        self.spn_tk_shift.setValue(cfg[2])
        self.spn_kh_circle.setValue(cfg[3])
        self.spn_kh_font.setValue(cfg[4])
        self.lbl_scale_hint.setText(
            f"<i>Gợi ý TCVN 11565 (1:{scale_val:,}): Tiểu khu vòng tròn {cfg[0]}mm, chữ {cfg[1]}pt | "
            f"Khoảnh vòng tròn {cfg[3]}mm, chữ {cfg[4]}pt</i>"
        )

    def _run_create(self):
        src_layer = self.cmb_src.currentData()
        if not src_layer or not src_layer.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Tiểu khu / Khoảnh nguồn hợp lệ!")
            return

        if not self.chk_create_tk.isChecked() and not self.chk_create_kh.isChecked():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn ít nhất một loại nhãn (Tiểu khu hoặc Khoảnh) để tạo!")
            return

        scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace("1:", "").replace(",", "").replace(".", "").strip()
        try:
            scale_val = int(scale_txt)
        except Exception:
            scale_val = 25000

        self.btn_create.setEnabled(False)
        self.btn_create.setText("Đang xử lý nhãn...")
        QApplication.processEvents()

        try:
            res = create_tk_kh_labels(
                layer_runght=src_layer,
                project=QgsProject.instance(),
                scale_val=scale_val,
                tk_circle_size=self.spn_tk_circle.value(),
                tk_font_size=self.spn_tk_font.value(),
                tk_shift_mm=self.spn_tk_shift.value(),
                auto_shift_tk=self.chk_tk_shift.isChecked(),
                kh_circle_size=self.spn_kh_circle.value(),
                kh_font_size=self.spn_kh_font.value(),
                create_tk=self.chk_create_tk.isChecked(),
                create_kh=self.chk_create_kh.isChecked()
            )

            created = []
            if res.get('tk'):
                created.append(f"- Lớp nhãn Tiểu khu ('Nhan_TieuKhu'): {res['tk'].featureCount()} đối tượng")
            if res.get('kh'):
                created.append(f"- Lớp nhãn Khoảnh ('Nhan_Khoanh'): {res['kh'].featureCount()} đối tượng")

            if created:
                src_note = ""
                if res.get('source_used'):
                    src_note = f"\n(Tự động trích xuất từ lớp điểm đi kèm: '{res['source_used']}')"
                QMessageBox.information(
                    self,
                    "Tạo nhãn thành công",
                    f"Đã tạo thành công nhãn chuẩn TCVN 11565 theo tỷ lệ 1:{scale_val:,}:\n" + "\n".join(created) +
                    src_note +
                    "\n\n(Ưu tiên lớp Tiểu khu – Khoảnh, hiển thị rõ nét không bị đè chữ)"
                )
                self.accept()
            elif res.get('hint'):
                QMessageBox.warning(self, "Thông báo", res['hint'])
            else:
                QMessageBox.warning(
                    self,
                    "Thông báo",
                    "Không tạo được đối tượng nhãn nào. Vui lòng kiểm tra lớp *_lntext (có trường Ten/Ma/so_hieu) "
                    "hoặc các trường 'tk', 'khoanh' trong lớp nguồn!"
                )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi ngoại lệ", f"Đã xảy ra lỗi trong quá trình tạo nhãn:\n{str(e)}")
        finally:
            self.btn_create.setEnabled(True)
            self.btn_create.setText("🏷️ Bắt đầu Tạo Nhãn Tiểu khu && Khoảnh")


class BatchConvertGpkgDialog(QDialog):
    """Hộp thoại Chuyển đổi hàng loạt cả thư mục (.tab/.shp -> .gpkg) sang VN-2000."""

    def __init__(self, parent=None, default_province_idx=0):
        super(BatchConvertGpkgDialog, self).__init__(parent)
        self.default_province_idx = default_province_idx
        self.setWindowTitle("Chuyển đổi hàng loạt cả thư mục sang GeoPackage (VN-2000) - Thai Mapper")
        self.resize(650, 520)
        self.setMinimumWidth(580)
        self.setStyleSheet(MODERN_STYLE_SHEET)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # 1. Header Card
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e8f5e9, stop:1 #f1f8e9);
                border: 1px solid #c8e6c9;
                border-left: 5px solid #2e7d32;
                border-radius: 6px;
                padding: 10px 14px;
            }
        """)
        h_l = QVBoxLayout(card)
        h_l.setContentsMargins(0, 0, 0, 0)
        h_l.setSpacing(4)
        t_lbl = QLabel("<b>📁 CHUYỂN ĐỔI HÀNG LOẠT CẢ THƯ MỤC SANG GEOPACKAGE (VN-2000)</b>")
        t_lbl.setStyleSheet("color: #1b5e20; font-size: 11pt;")
        h_l.addWidget(t_lbl)
        sub_lbl = QLabel(
            "Tự động quét toàn bộ file MapInfo (.tab) và Shapefile (.shp) trong thư mục nguồn; "
            "tự nhận diện hệ tọa độ mét VN-2000 để gán chuẩn xác, đổi Font sang Unicode và xuất sang GeoPackage tốc độ cao."
        )
        sub_lbl.setWordWrap(True)
        sub_lbl.setStyleSheet("color: #37474f; font-size: 9pt;")
        h_l.addWidget(sub_lbl)
        layout.addWidget(card)

        # 2. Nhóm chọn thư mục nguồn & đích
        grp_dirs = QGroupBox("1. Thư mục nguồn và Thư mục xuất kết quả")
        l_dirs = QGridLayout(grp_dirs)
        l_dirs.setSpacing(8)

        l_dirs.addWidget(QLabel("<b>Thư mục nguồn (chứa .tab/.shp):</b>"), 0, 0)
        self.txt_in_folder = QLineEdit()
        self.txt_in_folder.setPlaceholderText("Chọn hoặc dán đường dẫn thư mục nguồn...")
        l_dirs.addWidget(self.txt_in_folder, 0, 1)
        btn_browse_in = QPushButton("Duyệt...")
        btn_browse_in.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_browse_in.setFixedWidth(85)
        btn_browse_in.clicked.connect(self._browse_in_folder)
        l_dirs.addWidget(btn_browse_in, 0, 2)

        l_dirs.addWidget(QLabel("<b>Thư mục xuất file GeoPackage:</b>"), 1, 0)
        self.txt_out_folder = QLineEdit()
        self.txt_out_folder.setPlaceholderText("Chọn hoặc dán đường dẫn thư mục lưu kết quả...")
        l_dirs.addWidget(self.txt_out_folder, 1, 1)
        btn_browse_out = QPushButton("Duyệt...")
        btn_browse_out.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_browse_out.setFixedWidth(85)
        btn_browse_out.clicked.connect(self._browse_out_folder)
        l_dirs.addWidget(btn_browse_out, 1, 2)

        layout.addWidget(grp_dirs)

        # 3. Nhóm Tỉnh / Hệ quy chiếu VN-2000
        grp_crs = QGroupBox("2. Hệ tọa độ VN-2000 chuẩn hóa (Múi 3°)")
        l_crs = QVBoxLayout(grp_crs)
        l_crs.setSpacing(6)

        self.cmb_prov = QComboBox()
        for p in VN2000_PROVINCES:
            tag = " [Ưu tiên Lâm nghiệp]" if p.get("is_forest_key") else ""
            epsg_str = f" - {p['epsg']}" if p.get("epsg") else ""
            self.cmb_prov.addItem(f"{p['name']} (KTT {p['cm_str']}{epsg_str}) {tag}", p['cm'])
        self.cmb_prov.setCurrentIndex(self.default_province_idx)
        l_crs.addWidget(self.cmb_prov)
        layout.addWidget(grp_crs)

        # 4. Tùy chọn chuyển đổi nâng cao
        grp_opts = QGroupBox("3. Tùy chọn chuẩn hóa")
        l_opts = QVBoxLayout(grp_opts)
        l_opts.setSpacing(6)

        # Đổi font
        h_font_opt = QHBoxLayout()
        self.chk_font = QCheckBox("Tự động đổi Font sang Unicode (từ bảng mã nguồn:)")
        self.chk_font.setChecked(True)
        h_font_opt.addWidget(self.chk_font)

        self.rb_tcvn3 = QRadioButton("TCVN3 (ABC / .VnTime)")
        self.rb_tcvn3.setChecked(True)
        self.rb_vni = QRadioButton("VNI-Windows")
        self.rb_vni.setChecked(False)
        h_font_opt.addWidget(self.rb_tcvn3)
        h_font_opt.addWidget(self.rb_vni)
        h_font_opt.addStretch()
        l_opts.addLayout(h_font_opt)

        self.chk_font.toggled.connect(lambda checked: (self.rb_tcvn3.setEnabled(checked), self.rb_vni.setEnabled(checked)))

        # Gom vào 1 file
        self.chk_merge = QCheckBox("Gom tất cả các lớp vào 1 file duy nhất (BanDo_ChuanHoa.gpkg)")
        self.chk_merge.setChecked(False)
        l_opts.addWidget(self.chk_merge)

        # Tự động nạp vào QGIS
        self.chk_load_qgis = QCheckBox("Tự động nạp các lớp kết quả vào dự án QGIS sau khi chuyển đổi")
        self.chk_load_qgis.setChecked(True)
        l_opts.addWidget(self.chk_load_qgis)

        layout.addWidget(grp_opts)

        # 5. Thanh tiến trình
        self.pbar = QProgressBar()
        self.pbar.setValue(0)
        self.pbar.setTextVisible(True)
        self.pbar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #cfd8dc;
                border-radius: 4px;
                text-align: center;
                background-color: #eceff1;
                height: 20px;
                font-weight: 600;
                font-size: 8.5pt;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #43a047, stop:1 #2e7d32);
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.pbar)

        self.lbl_progress = QLabel("Sẵn sàng quét và chuyển đổi hàng loạt.")
        self.lbl_progress.setStyleSheet("color: #546e7a; font-size: 8.5pt; font-style: italic;")
        layout.addWidget(self.lbl_progress)

        # 6. Nút hành động
        h_btns = QHBoxLayout()
        h_btns.addStretch()

        self.btn_run = QPushButton("⚡ Bắt đầu Chuyển đổi Hàng loạt")
        self.btn_run.setStyleSheet(BUTTON_HERO_STYLE)
        self.btn_run.setMinimumHeight(38)
        self.btn_run.clicked.connect(self._start_batch_conversion)
        h_btns.addWidget(self.btn_run)

        btn_close = QPushButton("Đóng")
        btn_close.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_close.setMinimumHeight(38)
        btn_close.setFixedWidth(90)
        btn_close.clicked.connect(self.close)
        h_btns.addWidget(btn_close)

        layout.addLayout(h_btns)

    def _browse_in_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục nguồn chứa file .tab / .shp")
        if d:
            self.txt_in_folder.setText(d)
            if not self.txt_out_folder.text():
                self.txt_out_folder.setText(os.path.join(d, "GPKG_VN2000"))

    def _browse_out_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục xuất kết quả GeoPackage")
        if d:
            self.txt_out_folder.setText(d)

    def _start_batch_conversion(self):
        in_folder = self.txt_in_folder.text().strip()
        out_folder = self.txt_out_folder.text().strip()

        if not in_folder or not os.path.exists(in_folder):
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn thư mục nguồn hợp lệ!")
            return

        if not out_folder:
            out_folder = os.path.join(in_folder, "GPKG_VN2000")
            self.txt_out_folder.setText(out_folder)

        target_crs = get_province_crs(self.cmb_prov.currentIndex())
        convert_font = self.chk_font.isChecked()
        src_encoding = "TCVN3" if self.rb_tcvn3.isChecked() else "VNI"
        merge_single = self.chk_merge.isChecked()
        load_qgis = self.chk_load_qgis.isChecked()

        self.btn_run.setEnabled(False)
        self.pbar.setValue(0)

        def on_progress(percent, msg):
            self.pbar.setValue(percent)
            self.lbl_progress.setText(msg)
            QApplication.processEvents()

        success_layers, error_layers = batch_convert_folder_to_gpkg(
            input_folder=in_folder,
            output_folder=out_folder,
            target_crs=target_crs,
            convert_font=convert_font,
            src_encoding=src_encoding,
            merge_single_gpkg=merge_single,
            progress_callback=on_progress
        )

        self.btn_run.setEnabled(True)

        # Nạp vào QGIS nếu có tùy chọn
        loaded_count = 0
        if load_qgis and success_layers:
            for item in success_layers:
                lyr = item.get('layer')
                if lyr and lyr.isValid():
                    QgsProject.instance().addMapLayer(lyr)
                    loaded_count += 1

        summary_msg = f"Đã chuyển đổi thành công: {len(success_layers)} lớp\n"
        if error_layers:
            summary_msg += f"Số lớp lỗi/bỏ qua: {len(error_layers)}\n"
        if load_qgis:
            summary_msg += f"Đã nạp vào QGIS: {loaded_count} lớp\n"
        summary_msg += f"\n📁 Thư mục kết quả:\n{out_folder}"

        if error_layers and not success_layers:
            err_details = "\n".join([f"- {os.path.basename(e['file'])}: {e['error']}" for e in error_layers[:5]])
            QMessageBox.critical(self, "Lỗi chuyển đổi", f"{summary_msg}\n\nChi tiết lỗi:\n{err_details}")
        else:
            QMessageBox.information(self, "Hoàn thành", summary_msg)


class MultiRegionAtlasDialog(QDialog):
    """
    Hộp thoại Trích lục & Tập bản đồ Đa vùng (Nhiều vùng / Khung di động):
    1. Trích lục nhiều bản đồ cùng 1 lúc (Khoanh vùng tự động, tự vẽ khung hoặc chọn lô; tính tỷ lệ tối ưu và biên tập tuần tự có thanh tiến trình).
    2. Trích lục 1 khung bản đồ rồi kéo di chuyển sang các khu vực khác (Khung di động).
    """
    def __init__(self, iface, parent=None, default_layer=None, default_xa="HOA SON", default_year=2025, default_tinh=""):
        super(MultiRegionAtlasDialog, self).__init__(parent)
        self.iface = iface
        self.default_layer = default_layer
        self.default_xa = default_xa
        self.default_year = default_year
        self.default_tinh = default_tinh
        self.clusters_data = []

        self.setWindowTitle("Trích lục và Biên tập Bản đồ Đa vùng (Nhiều vùng / Khung di động)")
        _ico_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
        if os.path.exists(_ico_p):
            self.setWindowIcon(QIcon(_ico_p))
        _apply_laptop_responsive_size(self, 850, 580, min_w=720, min_h=460)
        self.setStyleSheet(MODERN_STYLE_SHEET)
        self._setup_ui()
        self._populate_layers()

    def _wrap_in_scroll(self, widget):
        """Bọc widget trong QScrollArea để chống tràn và chống chồng đè trên mọi màn hình."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("background: transparent;")
        scroll.setWidget(widget)
        return scroll

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)

        # 1. Header Banner (Đồng nhất Xanh lá - Vàng nhạt)
        banner = QFrame()
        banner.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e8f5e9, stop:1 #fffde7);
                border: 1px solid #c8e6c9;
                border-left: 5px solid #2e7d32;
                border-radius: 6px;
                padding: 8px 12px;
            }
        """)
        v_b = QVBoxLayout(banner)
        v_b.setContentsMargins(0, 0, 0, 0)
        v_b.setSpacing(3)
        lbl_b_title = QLabel("TRÍCH LỤC VÀ TẬP BẢN ĐỒ ĐA VÙNG - TCVN 11565:2016")
        lbl_b_title.setStyleSheet("font-weight: bold; font-size: 9.8pt; color: #1b5e20;")
        lbl_b_sub = QLabel(
            "Hỗ trợ 2 phương thức linh hoạt: (1) Trích lục nhiều bản đồ cùng lúc (Khoanh vùng tự động, tự vẽ khung hoặc chọn lô; "
            "tính tỷ lệ tối ưu và chạy biên tập tuần tự có thanh tiến trình) HOẶC (2) Trích lục 1 khung bản đồ rồi kéo, di chuyển sang các khu vực khác."
        )
        lbl_b_sub.setStyleSheet("font-size: 8.5pt; color: #37474f;")
        lbl_b_sub.setWordWrap(True)
        v_b.addWidget(lbl_b_title)
        v_b.addWidget(lbl_b_sub)
        layout.addWidget(banner)

        # 2. Hàng chọn Lớp rừng nguồn chung
        h_src = QHBoxLayout()
        h_src.setSpacing(8)
        lbl_src = QLabel("Lớp rừng nguồn:")
        lbl_src.setStyleSheet("font-weight: bold; color: #1b5e20;")
        lbl_src.setFixedWidth(110)
        self.cmb_src = QComboBox()
        self.cmb_src.setView(QListView())
        self.cmb_src.currentIndexChanged.connect(self._on_source_layer_changed)
        h_src.addWidget(lbl_src)
        h_src.addWidget(self.cmb_src, 1)

        btn_refresh = QPushButton("Làm mới")
        btn_refresh.setMinimumWidth(85)
        btn_refresh.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_refresh.clicked.connect(self._populate_layers)
        h_src.addWidget(btn_refresh)
        layout.addLayout(h_src)

        # 3. Tab Widget chứa 2 Chế độ làm việc (Có bọc cuộn chống tràn)
        self.tab_modes = QTabWidget()
        tab_font = QFont("Segoe UI", 9)
        tab_font.setBold(True)
        self.tab_modes.tabBar().setFont(tab_font)

        # TAB 1: Trích lục nhiều bản đồ cùng lúc
        self.tab_multi = QWidget()
        self._build_tab_multi()
        self.tab_modes.addTab(self._wrap_in_scroll(self.tab_multi), "1. Trích lục nhiều bản đồ cùng lúc (1..N Vùng / Atlas)")

        # TAB 2: Khung bản đồ di động
        self.tab_movable = QWidget()
        self._build_tab_movable()
        self.tab_modes.addTab(self._wrap_in_scroll(self.tab_movable), "2. Trích lục 1 Khung bản đồ rồi Kéo / Di chuyển (Khung di động)")

        layout.addWidget(self.tab_modes, 1)

        # 4. Hàng nút Đóng dưới cùng
        h_foot = QHBoxLayout()
        h_foot.addStretch(1)
        btn_close = QPushButton("Đóng")
        btn_close.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_close.setFixedWidth(100)
        btn_close.clicked.connect(self.close)
        h_foot.addWidget(btn_close)
        layout.addLayout(h_foot)

    def _build_tab_multi(self):
        """Dựng giao diện cho Phương thức 1: Trích lục nhiều bản đồ cùng lúc."""
        l_m = QVBoxLayout(self.tab_multi)
        l_m.setContentsMargins(10, 8, 10, 8)
        l_m.setSpacing(10)

        # Khung 1: Chọn phương thức phân vùng dạng Lưới Grid cân đối tuyệt đối
        grp_method = QGroupBox("1. Phương thức xác định các vùng cần trích lục (Linh hoạt 1..N vùng)")
        grp_method.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        grid_m = QGridLayout(grp_method)
        grid_m.setHorizontalSpacing(10)
        grid_m.setVerticalSpacing(8)
        grid_m.setContentsMargins(12, 10, 12, 10)

        # Hàng 0: Radio Gom cụm không gian
        self.rad_cluster = QRadioButton("1. Gom cụm tự động:")
        self.rad_cluster.setChecked(True)
        self.rad_cluster.setStyleSheet("font-weight: 600; color: #004d40;")
        self.rad_cluster.setMinimumWidth(210)

        h_k = QHBoxLayout()
        h_k.setSpacing(6)
        lbl_num = QLabel("Số vùng:")
        lbl_num.setStyleSheet("font-weight: 600; color: #37474f;")
        self.spn_clusters = QSpinBox()
        self.spn_clusters.setRange(1, 20)
        self.spn_clusters.setValue(3)
        self.spn_clusters.setFixedWidth(55)
        h_k.addWidget(lbl_num)
        h_k.addWidget(self.spn_clusters)

        btn_run_cluster = QPushButton("⚡ Phân tích gom cụm")
        btn_run_cluster.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_run_cluster.setMinimumWidth(160)
        btn_run_cluster.clicked.connect(self._analyze_clusters)

        lbl_k_hint = QLabel("(Nhập 1..20 vùng)")
        lbl_k_hint.setStyleSheet("color: #78909c; font-size: 8.5pt; font-style: italic;")

        grid_m.addWidget(self.rad_cluster, 0, 0)
        grid_m.addLayout(h_k, 0, 1)
        grid_m.addWidget(btn_run_cluster, 0, 2)
        grid_m.addWidget(lbl_k_hint, 0, 3)

        # Hàng 1: Radio Tự vẽ khung khoanh vùng trên QGIS
        self.rad_draw = QRadioButton("2. Tự vẽ khung trên QGIS:")
        self.rad_draw.setStyleSheet("font-weight: 600; color: #795548;")
        self.rad_draw.setMinimumWidth(210)

        h_draw = QHBoxLayout()
        h_draw.setSpacing(6)
        btn_create_draw = QPushButton("✏️ Tạo Lớp Vẽ")
        btn_create_draw.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_create_draw.setMinimumWidth(110)
        btn_create_draw.setToolTip("Tạo lớp vector 'RanhGioi_KhoanhVung_TrichLuc' (viền cam đứt) và bật chế độ Edit để vẽ khoanh các vùng")
        btn_create_draw.clicked.connect(self._create_drawing_layer)

        btn_read_draw = QPushButton("📥 Đọc Khung Vẽ")
        btn_read_draw.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_read_draw.setMinimumWidth(110)
        btn_read_draw.setToolTip("Quét các hình chữ nhật / đa giác đã vẽ trên bản đồ QGIS và nạp vào bảng")
        btn_read_draw.clicked.connect(self._read_drawn_envelopes)
        h_draw.addWidget(btn_create_draw)
        h_draw.addWidget(btn_read_draw)

        lbl_draw_hint = QLabel("(Vẽ khung chữ nhật/đa giác khoanh vùng)")
        lbl_draw_hint.setStyleSheet("color: #78909c; font-size: 8.5pt; font-style: italic;")

        grid_m.addWidget(self.rad_draw, 1, 0)
        grid_m.addWidget(QLabel(""), 1, 1)
        grid_m.addLayout(h_draw, 1, 2)
        grid_m.addWidget(lbl_draw_hint, 1, 3)

        # Hàng 2: Radio Theo Lô rừng đang quét chọn
        self.rad_sel = QRadioButton("3. Thêm từ Lô đang chọn:")
        self.rad_sel.setStyleSheet("font-weight: 600; color: #b71c1c;")
        self.rad_sel.setMinimumWidth(210)

        btn_add_sel = QPushButton("➕ Thêm Vùng từ Lô chọn")
        btn_add_sel.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_add_sel.setMinimumWidth(160)
        btn_add_sel.setToolTip("Quét chọn các lô rừng trên bản đồ QGIS rồi bấm nút này để thêm 1 vùng mới vào danh sách")
        btn_add_sel.clicked.connect(self._add_from_selection)

        lbl_sel_hint = QLabel("(Quét chọn lô trên QGIS rồi bấm Thêm)")
        lbl_sel_hint.setStyleSheet("color: #78909c; font-size: 8.5pt; font-style: italic;")

        grid_m.addWidget(self.rad_sel, 2, 0)
        grid_m.addWidget(QLabel(""), 2, 1)
        grid_m.addWidget(btn_add_sel, 2, 2)
        grid_m.addWidget(lbl_sel_hint, 2, 3)

        # Hàng 3: Radio Theo Tiểu khu
        self.rad_tk = QRadioButton("4. Theo danh sách Tiểu khu:")
        self.rad_tk.setStyleSheet("font-weight: 600; color: #1b5e20;")
        self.rad_tk.setMinimumWidth(210)

        btn_run_tk = QPushButton("📋 Tải danh sách Tiểu khu")
        btn_run_tk.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_run_tk.setMinimumWidth(160)
        btn_run_tk.clicked.connect(self._load_tks)

        lbl_tk_hint = QLabel("(Mỗi tiểu khu thành 1 bản đồ riêng)")
        lbl_tk_hint.setStyleSheet("color: #78909c; font-size: 8.5pt; font-style: italic;")

        grid_m.addWidget(self.rad_tk, 3, 0)
        grid_m.addWidget(QLabel(""), 3, 1)
        grid_m.addWidget(btn_run_tk, 3, 2)
        grid_m.addWidget(lbl_tk_hint, 3, 3)

        l_m.addWidget(grp_method)

        # Khung 2: Bảng danh sách các vùng sẽ xuất bản
        grp_tbl = QGroupBox("2. Danh sách các vùng trích lục (Khổ giấy riêng & Nút tạo Layout tức thì)")
        grp_tbl.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        l_gt = QVBoxLayout(grp_tbl)
        l_gt.setSpacing(6)
        l_gt.setContentsMargins(10, 8, 10, 8)

        # Hàng công cụ phụ cho bảng
        h_tbl_tools = QHBoxLayout()
        h_tbl_tools.setSpacing(8)
        self.lbl_region_count = QLabel("Tổng số: 0 vùng")
        self.lbl_region_count.setStyleSheet("font-weight: bold; color: #1b5e20;")
        h_tbl_tools.addWidget(self.lbl_region_count)
        h_tbl_tools.addStretch(1)

        btn_del_row = QPushButton("❌ Xóa dòng")
        btn_del_row.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_del_row.clicked.connect(self._remove_selected_region)
        h_tbl_tools.addWidget(btn_del_row)

        btn_clear_all = QPushButton("🗑️ Xóa tất cả")
        btn_clear_all.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_clear_all.clicked.connect(self._clear_all_regions)
        h_tbl_tools.addWidget(btn_clear_all)
        l_gt.addLayout(h_tbl_tools)

        self.tbl_regions = QTableWidget(0, 8)
        self.tbl_regions.setHorizontalHeaderLabels([
            "Vùng", "Tên vùng (Có thể sửa)", "Tiểu khu", "Số lô", "Diện tích (ha)", "Khổ giấy in", "Tỷ lệ (Có thể sửa)", "Thao tác"
        ])
        self.tbl_regions.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_regions.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tbl_regions.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_regions.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_regions.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_regions.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_regions.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_regions.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_regions.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_regions.setStyleSheet("QTableWidget { background-color: #ffffff; gridline-color: #e0e0e0; }")
        self.tbl_regions.setMinimumHeight(175)
        self.tbl_regions.setMaximumHeight(320)
        l_gt.addWidget(self.tbl_regions)

        lbl_hint_tbl = QLabel("💡 <i>Chọn Khổ giấy riêng (A1, A2, A3, A4) cho từng vùng rồi bấm nút <b>'🚀 Tạo Layout'</b> ở cuối dòng để biên tập và mở ngay trong 1 giây!</i>")
        lbl_hint_tbl.setStyleSheet("color: #1b5e20; font-size: 8.8pt; padding-top: 2px;")
        l_gt.addWidget(lbl_hint_tbl)
        l_m.addWidget(grp_tbl, 1)

    def _build_tab_movable(self):
        """Dựng giao diện cho Phương thức 2: Trích lục 1 khung bản đồ rồi kéo di chuyển."""
        l_mv = QVBoxLayout(self.tab_movable)
        l_mv.setContentsMargins(10, 10, 10, 10)
        l_mv.setSpacing(10)

        # Hộp hướng dẫn trực quan
        box_guide = QFrame()
        box_guide.setStyleSheet("""
            QFrame {
                background-color: #f1f8e9;
                border: 1px solid #c5e1a5;
                border-left: 5px solid #558b2f;
                border-radius: 6px;
                padding: 10px 14px;
            }
        """)
        v_g = QVBoxLayout(box_guide)
        v_g.setContentsMargins(0, 0, 0, 0)
        v_g.setSpacing(5)

        lbl_g_title = QLabel("💡 CƠ CHẾ HOẠT ĐỘNG KHUNG BẢN ĐỒ DI ĐỘNG (LÂM NGHIỆP):")
        lbl_g_title.setStyleSheet("font-weight: bold; font-size: 9.5pt; color: #33691e;")
        lbl_g_desc = QLabel(
            "• Hệ thống dựng sẵn <b>1 Print Layout hoàn chỉnh chuẩn TCVN 11565</b> (khung viền 5 dòng kẻ, "
            "lưới tọa độ VN-2000, chú dẫn, khung ký tên, thước tỷ lệ động).<br>"
            "• Đồng thời tự động tạo lớp <b>'Khung_TrichLuc_DiDong'</b> trên bản đồ QGIS thể hiện đúng vị trí khung in trên thực địa.<br>"
            "• <b>Cách 1 (Trên Layout):</b> Mở cửa sổ Layout, nhấn phím tắt <b>'C'</b> (Move Item Content) rồi dùng chuột kéo lia nội dung bản đồ sang bất kỳ góc nào mà không làm méo lệch khung viền!<br>"
            "• <b>Cách 2 (Trên QGIS):</b> Dùng công cụ <i>'Di chuyển đối tượng' (Move Feature)</i> trên lớp 'Khung_TrichLuc_DiDong' để kéo khung chữ nhật tới vị trí mới.<br>"
            "• <b>Cách 3 (Định vị nhanh):</b> Quét chọn lô rừng/tiểu khu bất kỳ trên bản đồ QGIS rồi bấm nút <b>'Định vị Khung bản đồ đến Vùng chọn'</b> bên dưới."
        )
        lbl_g_desc.setStyleSheet("font-size: 8.8pt; color: #263238; line-height: 1.4;")
        lbl_g_desc.setWordWrap(True)
        v_g.addWidget(lbl_g_title)
        v_g.addWidget(lbl_g_desc)
        l_mv.addWidget(box_guide)

        # Khung cấu hình
        grp_cfg = QGroupBox("Cấu hình Khung Trích Lục Di Động")
        grp_cfg.setStyleSheet("QGroupBox { font-weight: bold; color: #1b5e20; }")
        l_cfg = QGridLayout(grp_cfg)
        l_cfg.setHorizontalSpacing(16)
        l_cfg.setVerticalSpacing(10)

        lbl_p = QLabel("Khổ giấy in:")
        lbl_p.setStyleSheet("font-weight: 600; color: #37474f;")
        self.cmb_page_size = QComboBox()
        self.cmb_page_size.setView(QListView())
        self.cmb_page_size.addItems(["A3 Ngang (420 x 297 mm)  [Khuyên dùng]", "A2 Ngang (594 x 420 mm)", "A4 Ngang (297 x 210 mm)"])
        self.cmb_page_size.setCurrentIndex(0)

        lbl_sc = QLabel("Tỷ lệ khung trích lục:")
        lbl_sc.setStyleSheet("font-weight: 600; color: #37474f;")
        self.cmb_scale = QComboBox()
        self.cmb_scale.setView(QListView())
        self.cmb_scale.addItems(["1:10.000 (Chuẩn cấp xã / tiểu khu)", "1:5.000 (Trích lục chi tiết cụm lô)", "1:25.000", "1:50.000"])
        self.cmb_scale.setCurrentIndex(0)

        l_cfg.addWidget(lbl_p, 0, 0)
        l_cfg.addWidget(self.cmb_page_size, 0, 1)
        l_cfg.addWidget(lbl_sc, 1, 0)
        l_cfg.addWidget(self.cmb_scale, 1, 1)
        l_mv.addWidget(grp_cfg)

        # 2 Nút hành động lớn
        btn_create_movable = QPushButton("🚀 1. Tạo Khung Bản đồ Trích lục Di động (Mở Layout và Sinh lớp Khung)")
        btn_create_movable.setStyleSheet(BUTTON_HERO_STYLE)
        btn_create_movable.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_create_movable.clicked.connect(self._create_movable_frame)
        l_mv.addWidget(btn_create_movable)

        btn_sync_movable = QPushButton("🎯 2. Định vị Khung bản đồ Layout theo Vùng đang chọn trên QGIS")
        btn_sync_movable.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_sync_movable.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_sync_movable.setToolTip("Quét chọn các lô rừng trên bản đồ QGIS và bấm nút này để khung bản đồ Layout tức thì bay tới căn giữa vào vùng đó.")
        btn_sync_movable.clicked.connect(self._sync_movable_frame)
        l_mv.addWidget(btn_sync_movable)

        l_mv.addStretch(1)

    def _get_multi_page_size(self):
        """Khổ giấy mặc định khi phân tích vùng ban đầu."""
        return "A3 Ngang"

    def _on_source_layer_changed(self):
        """Khi đổi lớp rừng nguồn, làm trống dữ liệu phân vùng cũ."""
        self.clusters_data = []
        self._update_table([])

    def _populate_layers(self):
        self.cmb_src.clear()
        prj = QgsProject.instance()
        found = None
        for lyr in prj.mapLayers().values():
            if lyr.type() == QgsVectorLayer.LayerType.VectorLayer and lyr.geometryType() == QgsWkbTypes.GeometryType.PolygonGeometry:
                self.cmb_src.addItem(lyr.name(), lyr)
                if self.default_layer and lyr == self.default_layer:
                    found = lyr
                elif not found and ('_runght' in lyr.name().lower() or 'runght' in lyr.name().lower()):
                    found = lyr

        if found:
            idx = self.cmb_src.findData(found)
            if idx >= 0:
                self.cmb_src.setCurrentIndex(idx)

    def _analyze_clusters(self):
        """Phân tích cụm không gian 1..N vùng siêu tốc (không đơ UI)."""
        lyr = self.cmb_src.currentData()
        if not lyr or not lyr.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn!")
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            QApplication.processEvents()
            k = self.spn_clusters.value()
            ps = self._get_multi_page_size()
            self.clusters_data = auto_cluster_forest_regions(lyr, num_clusters=k, page_size=ps)
            self._update_table(self.clusters_data)
        finally:
            QApplication.restoreOverrideCursor()

    def _create_drawing_layer(self):
        """Tạo lớp vẽ khoanh vùng và bật Edit trên QGIS canvas."""
        lyr = self.cmb_src.currentData()
        if not lyr or not lyr.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn!")
            return

        env_lyr = create_drawing_envelope_layer(QgsProject.instance(), lyr, self.iface)
        if env_lyr:
            QMessageBox.information(
                self,
                "Đã tạo Lớp Khoanh Vùng",
                "Đã tạo và kích hoạt lớp 'RanhGioi_KhoanhVung_TrichLuc' (viền cam đứt) trên bản đồ QGIS!\n\n"
                "👉 Hướng dẫn thao tác:\n"
                "1. Dùng công cụ 'Thêm đối tượng Polygon' hoặc 'Vẽ Hình chữ nhật' của QGIS để khoanh các vùng bạn cần trích lục.\n"
                "2. Sau khi vẽ xong các vùng, quay lại hộp thoại này và bấm nút '📥 Đọc Khung đã vẽ' để nạp danh sách."
            )

    def _read_drawn_envelopes(self):
        """Đọc các hình chữ nhật / đa giác người dùng đã vẽ trên QGIS."""
        lyr = self.cmb_src.currentData()
        if not lyr or not lyr.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn!")
            return

        ps = self._get_multi_page_size()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            QApplication.processEvents()
            regions = read_user_drawn_envelopes(QgsProject.instance(), lyr, page_size=ps)
            if not regions:
                QMessageBox.warning(
                    self,
                    "Chưa có hình vẽ",
                    "Chưa tìm thấy hình vẽ khoanh vùng nào trong lớp 'RanhGioi_KhoanhVung_TrichLuc' (hoặc hình vẽ chưa giao cắt với lô rừng nào)!\n\n"
                    "Vui lòng bấm nút '✏️ Tạo Lớp Vẽ Khung' và vẽ ít nhất 1 hình chữ nhật bao quanh vùng cần trích lục trên bản đồ."
                )
                return
            self.clusters_data = regions
            self._update_table(self.clusters_data)
        finally:
            QApplication.restoreOverrideCursor()

    def _add_from_selection(self):
        """Thêm 1 vùng mới từ các lô đang quét chọn trên canvas QGIS."""
        lyr = self.cmb_src.currentData()
        if not lyr or not lyr.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn!")
            return

        if lyr.selectedFeatureCount() == 0:
            QMessageBox.warning(
                self,
                "Chưa chọn đối tượng",
                "Vui lòng dùng công cụ chọn của QGIS quét chọn ít nhất 1 lô rừng trên bản đồ trước khi bấm Thêm Vùng!"
            )
            return

        ps = self._get_multi_page_size()
        new_reg = add_region_from_current_selection(lyr, self.clusters_data, page_size=ps)
        if new_reg:
            self.clusters_data.append(new_reg)
            self._update_table(self.clusters_data)

    def _load_tks(self):
        """Tải danh sách các Tiểu khu trong lớp rừng."""
        lyr = self.cmb_src.currentData()
        if not lyr or not lyr.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn!")
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            QApplication.processEvents()
            tk_stats = get_layer_tieu_khu_stats(lyr)
            if not tk_stats:
                QMessageBox.information(self, "Thông báo", "Lớp rừng này không có trường thuộc tính 'tk' (Tiểu khu)!")
                return

            ps = self._get_multi_page_size()
            self.clusters_data = []
            for idx, item in enumerate(tk_stats):
                stt = idx + 1
                opt_scale = calculate_optimal_map_scale(item['bbox'], page_size=ps)
                self.clusters_data.append({
                    'stt': stt,
                    'name': f"Bản đồ Tiểu khu {item['tk']}",
                    'direction': f"TK {item['tk']}",
                    'tks': [item['tk']],
                    'tks_str': item['tk'],
                    'lot_count': item['lots'],
                    'area_ha': item['area_ha'],
                    'fids': item['fids'],
                    'bbox': item['bbox'],
                    'center': ((item['bbox'][0] + item['bbox'][2]) / 2.0, (item['bbox'][1] + item['bbox'][3]) / 2.0),
                    'scale': opt_scale
                })
            self._update_table(self.clusters_data)
        finally:
            QApplication.restoreOverrideCursor()

    def _remove_selected_region(self):
        """Xóa vùng đang chọn trong bảng."""
        sel_row = self.tbl_regions.currentRow()
        if sel_row < 0 or sel_row >= len(self.clusters_data):
            QMessageBox.information(self, "Thông báo", "Vui lòng bấm chọn một dòng trong bảng cần xóa!")
            return

        del self.clusters_data[sel_row]
        for idx, r in enumerate(self.clusters_data):
            r['stt'] = idx + 1
        self._update_table(self.clusters_data)

    def _clear_all_regions(self):
        """Xóa tất cả các vùng khỏi bảng."""
        self.clusters_data = []
        self._update_table([])

    def _parse_scale_value(self, val_str, default=10000):
        """Chuẩn hóa chuỗi tỷ lệ '1:10,000' hoặc '10000' về số nguyên int."""
        if not val_str:
            return default
        s = str(val_str).strip()
        if ":" in s:
            s = s.split(":")[-1]
        elif "/" in s:
            s = s.split("/")[-1]
        clean = re.sub(r'[^\d]', '', s)
        try:
            val = int(clean)
            return val if val > 100 else default
        except Exception:
            return default

    def _update_selected_count(self):
        """Cập nhật nhãn đếm tổng số vùng."""
        total = self.tbl_regions.rowCount()
        self.lbl_region_count.setText(f"Tổng số: {total} vùng")

    def _on_row_page_size_changed(self, row, new_page_size):
        """Khi người dùng đổi khổ giấy của một vùng, tự động tính lại tỷ lệ tối ưu cho vùng đó."""
        if row >= len(self.clusters_data):
            return
        self.clusters_data[row]['page_size'] = new_page_size
        bbox = self.clusters_data[row].get('bbox')
        if bbox:
            new_scale = calculate_optimal_map_scale(bbox, page_size=new_page_size)
            self.clusters_data[row]['scale'] = new_scale
            item_sc = self.tbl_regions.item(row, 6)
            if item_sc:
                item_sc.setText(f"1:{new_scale:,}")

    def _create_single_layout_for_row(self, row):
        """Biên tập và mở tức thì Print Layout duy nhất cho 1 vùng cụ thể (chỉ mất 1 giây, siêu nhanh)."""
        lyr = self.cmb_src.currentData()
        if not lyr or not lyr.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn hợp lệ!")
            return

        if row >= len(self.clusters_data):
            return

        # Cập nhật thông tin từ dòng được chọn
        custom_name = self.tbl_regions.item(row, 1).text().strip()
        if custom_name:
            self.clusters_data[row]['name'] = custom_name

        scale_str = self.tbl_regions.item(row, 6).text().strip()
        if scale_str:
            self.clusters_data[row]['scale'] = self._parse_scale_value(scale_str, self.clusters_data[row].get('scale', 10000))

        cmb_ps = self.tbl_regions.cellWidget(row, 5)
        page_size = cmb_ps.currentText() if cmb_ps else self.clusters_data[row].get('page_size', 'A3 Ngang')
        self.clusters_data[row]['page_size'] = page_size

        r = self.clusters_data[row]
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            QApplication.processEvents()
            ok, msg, l_item = create_single_region_print_layout(
                project=QgsProject.instance(),
                target_layer=lyr,
                region_info=r,
                xa_name=self.default_xa,
                year=self.default_year,
                tinh_name=self.default_tinh,
                page_size=page_size,
                iface=self.iface
            )
        finally:
            QApplication.restoreOverrideCursor()

        if ok and l_item:
            QMessageBox.information(
                self,
                "Biên tập Thành công",
                f"✓ Đã tạo và mở thành công Print Layout:\n'{l_item.name()}'\n\n"
                f"- Khổ giấy: {page_size}\n"
                f"- Tỷ lệ: 1:{r['scale']:,}\n"
                f"- Quy mô: {r.get('lot_count', 0)} lô ({r.get('area_ha', 0):,.1f} ha)\n\n"
                f"💡 Layout độc lập đã mở sẵn trong cửa sổ Layout Designer (không dùng Atlas) để bạn xem và in ấn ngay!"
            )
        else:
            QMessageBox.critical(self, "Lỗi tạo Layout", msg)

    def _update_table(self, data):
        """Cập nhật dữ liệu lên bảng danh sách vùng (8 cột chuyên nghiệp)."""
        self.tbl_regions.setRowCount(len(data))
        page_options = [
            "A3 Ngang",
            "A3 Dọc",
            "A2 Ngang",
            "A2 Dọc",
            "A4 Ngang",
            "A4 Dọc",
            "A1 Ngang",
            "A1 Dọc"
        ]

        for row, c in enumerate(data):
            # Cột 0: STT Vùng
            item_stt = QTableWidgetItem(f"Vùng {c['stt']}")
            item_stt.setFlags(item_stt.flags() & ~Qt.ItemFlag.ItemIsEditable)
            item_stt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_regions.setItem(row, 0, item_stt)

            # Cột 1: Tên vùng (Cho phép sửa)
            item_name = QTableWidgetItem(c['name'])
            item_name.setForeground(QColor("#1b5e20"))
            font = item_name.font()
            font.setBold(True)
            item_name.setFont(font)
            item_name.setToolTip("Nhấp đúp chuột để chỉnh sửa tên hiển thị trên bản đồ")
            self.tbl_regions.setItem(row, 1, item_name)

            # Cột 2: Tiểu khu
            item_tk = QTableWidgetItem(c.get('tks_str', ''))
            item_tk.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_tk.setFlags(item_tk.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_regions.setItem(row, 2, item_tk)

            # Cột 3: Số lô
            item_lots = QTableWidgetItem(str(c.get('lot_count', 0)))
            item_lots.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_lots.setFlags(item_lots.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_regions.setItem(row, 3, item_lots)

            # Cột 4: Diện tích
            item_area = QTableWidgetItem(f"{c.get('area_ha', 0.0):,.1f}")
            item_area.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item_area.setFlags(item_area.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tbl_regions.setItem(row, 4, item_area)

            # Cột 5: Khổ giấy in (ComboBox riêng cho từng vùng)
            cmb_page = QComboBox()
            cmb_page.setView(QListView())
            cmb_page.addItems(page_options)

            # Tự động đề xuất khổ giấy & hướng giấy tối ưu theo hình dáng và quy mô vùng
            bbox = c.get('bbox')
            default_ps = c.get('page_size')
            if not default_ps:
                default_ps = suggest_best_page_size(bbox, c.get('area_ha', 0.0)) if bbox else "A3 Ngang"
                c['page_size'] = default_ps

            idx_ps = cmb_page.findText(default_ps)
            if idx_ps >= 0:
                cmb_page.setCurrentIndex(idx_ps)
            cmb_page.currentIndexChanged.connect(lambda idx, r=row, cb=cmb_page: self._on_row_page_size_changed(r, cb.currentText()))
            self.tbl_regions.setCellWidget(row, 5, cmb_page)

            # Cột 6: Tỷ lệ bản đồ (Luôn tính lại chuẩn theo đúng khổ giấy của dòng)
            if bbox:
                c['scale'] = calculate_optimal_map_scale(bbox, page_size=default_ps)
            scale_val = c.get('scale', 10000)

            item_scale = QTableWidgetItem(f"1:{scale_val:,}")
            item_scale.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_scale.setForeground(QColor("#b71c1c"))
            s_font = item_scale.font()
            s_font.setBold(True)
            item_scale.setFont(s_font)
            item_scale.setToolTip("Tỷ lệ chuẩn tối ưu tự động tính toán. Nhấp đúp để sửa đổi nếu muốn.")
            self.tbl_regions.setItem(row, 6, item_scale)

            # Cột 7: Nút Thao tác tạo riêng 1 Layout
            btn_act = QPushButton("🚀 Tạo Layout")
            btn_act.setStyleSheet("""
                QPushButton {
                    background-color: #2e7d32;
                    color: #ffffff;
                    font-weight: bold;
                    border: none;
                    border-radius: 4px;
                    padding: 3px 8px;
                }
                QPushButton:hover {
                    background-color: #1b5e20;
                }
            """)
            btn_act.setToolTip(f"Bấm để tạo ngay 1 Print Layout riêng cho {c['name']} trong tích tắc (1 giây) và mở ra xem ngay")
            btn_act.clicked.connect(lambda checked, r=row: self._create_single_layout_for_row(r))
            self.tbl_regions.setCellWidget(row, 7, btn_act)

        self._update_selected_count()

    def _create_movable_frame(self):
        """Phương thức 2: Tạo Khung Bản đồ Trích lục Di động."""
        lyr = self.cmb_src.currentData()
        if not lyr or not lyr.isValid():
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Hiện trạng rừng nguồn!")
            return

        ps_text = self.cmb_page_size.currentText()
        page_size = "A3"
        if "A2" in ps_text:
            page_size = "A2"
        elif "A4" in ps_text:
            page_size = "A4"

        sc_text = self.cmb_scale.currentText()
        scale = 10000
        if "5.000" in sc_text:
            scale = 5000
        elif "25.000" in sc_text:
            scale = 25000
        elif "50.000" in sc_text:
            scale = 50000

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            QApplication.processEvents()
            ok, msg, layout = create_movable_frame_layout(
                project=QgsProject.instance(),
                target_layer=lyr,
                xa_name=self.default_xa,
                year=self.default_year,
                iface=self.iface,
                tinh_name=self.default_tinh,
                scale=scale,
                page_size=page_size
            )
        finally:
            QApplication.restoreOverrideCursor()

        if ok:
            QMessageBox.information(self, "Thành công", msg)
            self.accept()
        else:
            QMessageBox.critical(self, "Lỗi tạo Khung Trích Lục", msg)

    def _sync_movable_frame(self):
        """Đồng bộ vị trí Khung bản đồ Layout theo vùng đang chọn trên QGIS."""
        lyr = self.cmb_src.currentData()
        ok, msg = sync_movable_frame_to_layout(
            project=QgsProject.instance(),
            target_layer=lyr,
            iface=self.iface
        )
        if ok:
            QMessageBox.information(self, "Định vị thành công", msg)
        else:
            QMessageBox.warning(self, "Chưa định vị được", msg)


class ThaiMapperDialog(QDialog):
    """Cửa sổ chính của Thai Mapper với 5 Tab tác vụ khoa học."""

    def __init__(self, iface, parent=None):
        super(ThaiMapperDialog, self).__init__(parent)
        self.iface = iface
        self.checker = None
        self.current_errors = []
        self.batch_results = []
        self._selected_error_id = None
        self._atlas_dialog = None

        self.setWindowTitle("Thai Mapper Plugin")
        self.setModal(False)
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        _ico_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
        if os.path.exists(_ico_p):
            self.setWindowIcon(QIcon(_ico_p))
        # Kích thước co giãn linh hoạt tối ưu cho đa số màn hình Laptop (1366x768, 1080p@125-150%)
        _apply_laptop_responsive_size(self, 860, 700, min_w=760, min_h=520)

        # Áp dụng bộ theme hiện đại toàn cục
        self.setStyleSheet(MODERN_STYLE_SHEET)

        self._setup_ui()
        # Khắc phục triệt để lỗi menu xổ xuống của QComboBox bị màu đen trên Windows/QGIS
        for cb in self.findChildren(QComboBox):
            cb.setView(QListView())
        self._refresh_all_layer_combos()

    def closeEvent(self, event):
        """Đóng gọn cửa sổ Trích lục Đa vùng nếu đang mở kèm."""
        if getattr(self, "_atlas_dialog", None) is not None:
            try:
                self._atlas_dialog.close()
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            self._atlas_dialog = None
        super(ThaiMapperDialog, self).closeEvent(event)

    # ==========================================================================
    # KHỞI TẠO GIAO DIỆN (UI SETUP)
    # ==========================================================================

    def _wrap_in_scroll(self, widget):
        """Bọc tab widget trong QScrollArea để chống tràn giao diện trên mọi màn hình."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("background: transparent;")
        scroll.setWidget(widget)
        return scroll

    def _create_modern_subtabs(self, obj_name, min_tab_w=175):
        """Tạo QTabWidget con kiểu thẻ phẳng viền xanh lá, sắc nét, đồng nhất với Tab 2."""
        sub = QTabWidget()
        sub.setObjectName(obj_name)
        bar = sub.tabBar()
        sub_font = QFont("Segoe UI", 9)
        sub_font.setBold(True)
        bar.setFont(sub_font)
        bar.setExpanding(False)
        bar.setElideMode(Qt.TextElideMode.ElideNone)
        bar.setUsesScrollButtons(False)
        sub.setStyleSheet(
            f"""
            QTabWidget#{obj_name}::pane {{
                background-color: #ffffff;
                border: 1px solid #d7e6d8;
                border-radius: 6px;
                top: -1px;
            }}
            """
        )
        bar.setStyleSheet(
            f"""
            QTabBar::tab {{
                background: #f4f7f5;
                color: #37474f;
                border: 1px solid #d7e6d8;
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                border-bottom-left-radius: 0px;
                border-bottom-right-radius: 0px;
                min-height: 24px;
                max-height: 30px;
                min-width: {int(min_tab_w)}px;
                padding: 4px 16px;
                margin: 0px 4px 0px 0px;
                font-family: "Segoe UI", Arial, sans-serif;
                font-size: 9pt;
                font-weight: 700;
            }}
            QTabBar::tab:selected {{
                background: #ffffff;
                color: #1b5e20;
                border: 1px solid #a5d6a7;
                border-top: 2.5px solid #2e7d32;
                border-bottom: 1px solid #ffffff;
            }}
            QTabBar::tab:hover:!selected {{
                background: #e8f5e9;
                color: #1b5e20;
                border: 1px solid #a5d6a7;
                border-bottom: none;
            }}
            """
        )
        return sub

    def _create_sticky_action_bar(self):
        """Tạo thanh nút hành động ghim cố định ở đáy tab, luôn hiển thị không bao giờ bị ẩn."""
        bar = QFrame()
        bar.setStyleSheet(
            """
            QFrame {
                background-color: #f4f9f4;
                border-top: 1.5px solid #c8e6c9;
                border-bottom-left-radius: 8px;
                border-bottom-right-radius: 8px;
            }
            """
        )
        h = QHBoxLayout(bar)
        h.setContentsMargins(10, 7, 10, 7)
        h.setSpacing(10)
        return bar, h

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 8, 12, 8)
        main_layout.setSpacing(8)

        # 1. Header Banner nghệ thuật thiên nhiên rừng cây xanh mướt & chim muông hoạt ảnh
        self.header_banner = ForestHeaderBanner(self)
        main_layout.addWidget(self.header_banner)

        # 2. Tab Widget chính (7 Tab tự động dãn đều 100% chiều ngang, bo cong mềm mại)
        class _ExpandingTabBar(QTabBar):
            def tabSizeHint(self, index):
                sz = super().tabSizeHint(index)
                cnt = max(1, self.count())
                parent_w = self.parentWidget().width() if self.parentWidget() else self.width()
                if parent_w > 200:
                    sz.setWidth(max(86, (parent_w - 6) // cnt))
                return sz

        self.tabs = QTabWidget()
        self.tabs.setTabBar(_ExpandingTabBar(self.tabs))
        self.tabs.setUsesScrollButtons(False)
        self.tabs.tabBar().setExpanding(True)
        tab_font = QFont("Segoe UI", 8)
        tab_font.setPointSizeF(8.5)
        tab_font.setBold(True)
        self.tabs.tabBar().setFont(tab_font)

        # Khởi tạo 7 Tab Widgets (bổ sung Tab Biên tập TT 63/2026 song song với TT 16/2025)
        self.tab1_converter = QWidget()
        self.tab2_topology = QWidget()
        self.tab3_layout = QWidget()
        self.tab_tt63 = QWidget()
        self.tab4_trichluc = QWidget()
        self.tab5_export = QWidget()
        self.tab6_help = QWidget()

        self._build_tab1_converter()
        self._build_tab2_topology()
        self._build_tab3_layout()
        self._build_tab_tt63()
        self._build_tab4_trichluc()
        self._build_tab5_export()
        self._build_tab6_help()

        # Bố trí tên các Tab xuống 2 dòng để ngắn gọn, cân đối, không bao giờ bị tràn
        self.tabs.setElideMode(Qt.TextElideMode.ElideNone)
        self.tabs.addTab(self.tab1_converter, "1. Chuẩn hóa\ndữ liệu")
        self.tabs.addTab(self._wrap_in_scroll(self.tab2_topology), "2. Sửa lỗi\nTopology")
        self.tabs.addTab(self.tab3_layout, "3. Biên tập\nTT 16/2025")
        self.tabs.addTab(self.tab_tt63, "4. Biên tập\nTT 63/2026")
        self.tabs.addTab(self.tab4_trichluc, "5. Trích lục\nVi phạm")
        self.tabs.addTab(self._wrap_in_scroll(self.tab5_export), "6. Thống kê\nThực địa")
        self.tabs.addTab(self.tab6_help, "7. Hướng dẫn\nsử dụng")

        main_layout.addWidget(self.tabs, 1)

        # 3. Footer Bar: Thanh trạng thái, Bản quyền & Nút Đóng
        footer_layout = QHBoxLayout()
        self.lbl_status = QLabel("<span style='color: #2e7d32; font-weight: bold;'>●</span> Sẵn sàng thao tác.")
        self.lbl_status.setStyleSheet("color: #37474f; font-size: 9pt; font-weight: 500;")
        footer_layout.addWidget(self.lbl_status, 1)

        lbl_copyright_footer = QLabel(
            "<span style='color: #546e7a; font-size: 8.5pt; font-family: Segoe UI, sans-serif;'>"
            "© <b>Y Thái Niê</b> | ythainie.mt09@gmail.com</span>"
        )
        footer_layout.addWidget(lbl_copyright_footer)
        footer_layout.addSpacing(14)

        btn_close = QPushButton("Đóng")
        btn_close.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_close.setFixedWidth(100)
        btn_close.clicked.connect(self.close)
        footer_layout.addWidget(btn_close)

        main_layout.addLayout(footer_layout)

    # ==========================================================================
    # TAB 1: CHUẨN HÓA DỮ LIỆU ĐẦU VÀO (CONVERTER)
    # ==========================================================================

    def _build_tab1_converter(self):
        outer = QVBoxLayout(self.tab1_converter)
        outer.setContentsMargins(8, 6, 8, 6)
        outer.setSpacing(6)

        self.tab1_subtabs = self._create_modern_subtabs("tab1_subtabs", min_tab_w=220)

        # ---- SUB-TAB 1: CHUYỂN ĐỔI GEOPACKAGE (VN-2000) ----
        w_gpkg = QWidget()
        layout_g = QVBoxLayout(w_gpkg)
        layout_g.setContentsMargins(10, 10, 10, 10)
        layout_g.setSpacing(10)

        # KHUNG 1: Chuyển sang GeoPackage VN-2000 Múi 3°
        grp_gpkg = QGroupBox("1. Chuyển đổi định dạng sang GeoPackage (VN-2000 Múi 3°)")
        l_gpkg = QVBoxLayout(grp_gpkg)
        l_gpkg.setSpacing(10)

        grid_gpkg = QGridLayout()
        grid_gpkg.setHorizontalSpacing(10)
        grid_gpkg.setVerticalSpacing(10)

        lbl_lyr = QLabel("Chọn lớp vector cần chuyển đổi:")
        lbl_lyr.setFixedWidth(220)
        lbl_lyr.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_gpkg.addWidget(lbl_lyr, 0, 0)

        h_sel = QHBoxLayout()
        h_sel.setSpacing(8)
        self.cmb_conv_layer = QComboBox()
        self.cmb_conv_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        h_sel.addWidget(self.cmb_conv_layer, 1)

        btn_browse_file = QPushButton("Duyệt tệp (.tab/.shp)...")
        btn_browse_file.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_browse_file.clicked.connect(self._browse_input_vector_file)
        h_sel.addWidget(btn_browse_file)
        grid_gpkg.addLayout(h_sel, 0, 1)

        lbl_prov = QLabel("Chọn Tỉnh / Kinh tuyến trục (múi 3°):")
        lbl_prov.setFixedWidth(220)
        lbl_prov.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_gpkg.addWidget(lbl_prov, 1, 0)

        self.cmb_province = QComboBox()
        self.cmb_province.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        for p in VN2000_PROVINCES:
            tag = " [Ưu tiên Lâm nghiệp]" if p.get("is_forest_key") else ""
            epsg_str = f" - {p['epsg']}" if p.get("epsg") else ""
            self.cmb_province.addItem(f"{p['name']} (KTT {p['cm_str']}{epsg_str}) {tag}", p['cm'])
        self.cmb_province.setCurrentIndex(0)  # Mặc định Đắk Lắk
        self.cmb_province.currentIndexChanged.connect(self._on_province_changed)
        grid_gpkg.addWidget(self.cmb_province, 1, 1)

        l_gpkg.addLayout(grid_gpkg)

        # Thẻ thông tin CRS Card sang trọng
        card_crs = QFrame()
        card_crs.setStyleSheet("""
            QFrame {
                background-color: #f1f8e9;
                border: 1px solid #a5d6a7;
                border-radius: 6px;
                padding: 8px 14px;
            }
        """)
        l_card = QHBoxLayout(card_crs)
        l_card.setContentsMargins(0, 0, 0, 0)
        self.lbl_cm_info = QLabel("<b>Hệ tọa độ chuẩn hóa:</b> VN-2000 Đắk Lắk múi 3° (KTT: 108°30', EPSG:9218)")
        self.lbl_cm_info.setStyleSheet("color: #1b5e20; font-size: 9.5pt; font-weight: 600;")
        l_card.addWidget(self.lbl_cm_info)
        l_gpkg.addWidget(card_crs)

        h_gpkg_btns = QHBoxLayout()
        h_gpkg_btns.setSpacing(10)

        btn_run_gpkg = QPushButton("Chuyển sang GeoPackage (Đơn lớp)")
        btn_run_gpkg.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_run_gpkg.clicked.connect(self._run_convert_to_gpkg)
        h_gpkg_btns.addWidget(btn_run_gpkg, 1)

        btn_batch_gpkg = QPushButton("⚡ Chuyển đổi hàng loạt cả thư mục (.tab/.shp -> .gpkg)")
        btn_batch_gpkg.setStyleSheet(BUTTON_HERO_STYLE)
        btn_batch_gpkg.clicked.connect(self._open_batch_convert_dialog)
        h_gpkg_btns.addWidget(btn_batch_gpkg, 1)

        l_gpkg.addLayout(h_gpkg_btns)
        layout_g.addWidget(grp_gpkg)
        layout_g.addStretch(1)

        self.tab1_subtabs.addTab(self._wrap_in_scroll(w_gpkg), "Chuyển đổi GeoPackage (VN-2000)")

        # ---- SUB-TAB 2: ĐỔI FONT UNICODE & LÀM SẠCH THUỘC TÍNH ----
        w_fc = QWidget()
        layout_fc = QVBoxLayout(w_fc)
        layout_fc.setContentsMargins(10, 8, 10, 8)
        layout_fc.setSpacing(8)

        # KHUNG 2: Chuyển Font chữ thuộc tính sang Unicode chuẩn
        grp_font = QGroupBox("1. Chuyển đổi Font chữ thuộc tính sang Unicode chuẩn")
        l_font = QVBoxLayout(grp_font)
        l_font.setSpacing(6)

        grid_font = QGridLayout()
        grid_font.setHorizontalSpacing(10)
        grid_font.setVerticalSpacing(6)

        lbl_font_lyr = QLabel("Lớp vector cần đổi mã Font:")
        lbl_font_lyr.setFixedWidth(210)
        lbl_font_lyr.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_font.addWidget(lbl_font_lyr, 0, 0)

        self.cmb_font_layer = QComboBox()
        self.cmb_font_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        grid_font.addWidget(self.cmb_font_layer, 0, 1)

        lbl_enc = QLabel("Bảng mã nguồn hiện tại:")
        lbl_enc.setFixedWidth(210)
        lbl_enc.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_font.addWidget(lbl_enc, 1, 0)

        h_enc = QHBoxLayout()
        h_enc.setSpacing(20)
        self.rb_tcvn3 = QRadioButton("TCVN3 (ABC / .VnTime)")
        self.rb_tcvn3.setChecked(True)
        self.rb_vni = QRadioButton("VNI-Windows")
        h_enc.addWidget(self.rb_tcvn3)
        h_enc.addWidget(self.rb_vni)
        h_enc.addStretch()
        grid_font.addLayout(h_enc, 1, 1)

        l_font.addLayout(grid_font)

        font_tip = QLabel("Quét tự động toàn bộ cột chuỗi (chủ rừng, địa danh...) và đổi sang Unicode chuẩn, xuất lớp mới '_unicode'.")
        font_tip.setStyleSheet("color: #546e7a; font-size: 8.5pt; font-style: italic;")
        l_font.addWidget(font_tip)

        btn_run_font = QPushButton("Chuyển đổi sang Unicode chuẩn")
        btn_run_font.setStyleSheet(BUTTON_ACCENT_STYLE)
        btn_run_font.setFixedWidth(300)
        btn_run_font.clicked.connect(self._run_convert_font_encoding)
        h_btn_font = QHBoxLayout()
        h_btn_font.addStretch(1)
        h_btn_font.addWidget(btn_run_font)
        h_btn_font.addStretch(1)
        l_font.addLayout(h_btn_font)

        layout_fc.addWidget(grp_font)

        # KHUNG 3: Làm sạch dữ liệu thuộc tính
        grp_clean = QGroupBox("2. Làm sạch dữ liệu thuộc tính (Xóa khoảng trắng, chuẩn hóa 'dtich')")
        l_clean = QVBoxLayout(grp_clean)
        l_clean.setSpacing(6)

        grid_clean = QGridLayout()
        grid_clean.setHorizontalSpacing(10)
        grid_clean.setVerticalSpacing(6)

        lbl_clean_lyr = QLabel("Lớp vector cần làm sạch:")
        lbl_clean_lyr.setFixedWidth(210)
        lbl_clean_lyr.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_clean.addWidget(lbl_clean_lyr, 0, 0)

        self.cmb_clean_layer = QComboBox()
        self.cmb_clean_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        grid_clean.addWidget(self.cmb_clean_layer, 0, 1)

        l_clean.addLayout(grid_clean)

        self.chk_clean_create_new = QCheckBox("Tạo lớp GeoPackage sạch mới (_clean) - Khuyên dùng an toàn")
        self.chk_clean_create_new.setChecked(True)
        l_clean.addWidget(self.chk_clean_create_new)

        clean_tip = QLabel(
            "• Tự động xóa khoảng trắng thừa ở hai đầu toàn bộ cột chuỗi (strip); <b>giữ nguyên chữ hoa/thường mã LDLR</b>.<br/>"
            "• Chuẩn hóa cột diện tích <b>dtich</b> sang số thực (Double), tự tính từ đa giác nếu trống hoặc &le; 0."
        )
        clean_tip.setStyleSheet("color: #37474f; font-size: 8.5pt; line-height: 1.35;")
        clean_tip.setWordWrap(True)
        l_clean.addWidget(clean_tip)

        btn_run_clean = QPushButton("Làm sạch thuộc tính (Xóa khoảng trắng, chuẩn hóa dtich)")
        btn_run_clean.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_run_clean.setMinimumWidth(420)
        btn_run_clean.clicked.connect(self._run_clean_attributes)
        h_btn_clean = QHBoxLayout()
        h_btn_clean.addStretch(1)
        h_btn_clean.addWidget(btn_run_clean)
        h_btn_clean.addStretch(1)
        l_clean.addLayout(h_btn_clean)

        layout_fc.addWidget(grp_clean)
        layout_fc.addStretch(1)

        self.tab1_subtabs.addTab(self._wrap_in_scroll(w_fc), "Đổi Font Unicode && Làm sạch")
        outer.addWidget(self.tab1_subtabs, 1)

    # ==========================================================================
    # TAB 2: SỬA LỖI TOPOLOGY & ĐÁNH SỐ LÔ
    # ==========================================================================

    def _build_tab2_topology(self):
        layout = QVBoxLayout(self.tab2_topology)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)

        # Thanh chọn lớp Polygon chung ở trên cùng Tab 2
        h_top = QHBoxLayout()
        h_top.setSpacing(8)
        lbl_poly = QLabel("Lớp Polygon kiểm tra:")
        lbl_poly.setStyleSheet("font-weight: 700; color: #1b5e20;")
        h_top.addWidget(lbl_poly)

        self.cmb_topo_layer = QComboBox()
        self.cmb_topo_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.cmb_topo_layer.currentIndexChanged.connect(self._on_topo_layer_changed)
        h_top.addWidget(self.cmb_topo_layer, 1)

        btn_refresh = QPushButton("Làm mới")
        btn_refresh.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_refresh.clicked.connect(self._refresh_all_layer_combos)
        h_top.addWidget(btn_refresh)
        layout.addLayout(h_top)

        # Sub-tab 3 khu vực: style thẻ phẳng viền xanh gọn đẹp, tách biệt hoàn toàn với 7 tab chính
        self.tab2_subtabs = QTabWidget()
        self.tab2_subtabs.setObjectName("tab2_subtabs")
        sub_bar = self.tab2_subtabs.tabBar()
        sub_font = QFont("Segoe UI", 9)
        sub_font.setBold(True)
        sub_bar.setFont(sub_font)
        sub_bar.setExpanding(False)
        sub_bar.setElideMode(Qt.TextElideMode.ElideNone)
        sub_bar.setUsesScrollButtons(False)
        self.tab2_subtabs.setStyleSheet(
            """
            QTabWidget#tab2_subtabs::pane {
                background-color: #ffffff;
                border: 1px solid #d7e6d8;
                border-radius: 6px;
                top: -1px;
            }
            """
        )
        sub_bar.setStyleSheet(
            """
            QTabBar::tab {
                background: #f4f7f5;
                color: #37474f;
                border: 1px solid #d7e6d8;
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                border-bottom-left-radius: 0px;
                border-bottom-right-radius: 0px;
                min-height: 24px;
                max-height: 30px;
                min-width: 155px;
                padding: 4px 18px;
                margin: 0px 4px 0px 0px;
                font-family: "Segoe UI", Arial, sans-serif;
                font-size: 9pt;
                font-weight: 700;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                color: #1b5e20;
                border: 1px solid #a5d6a7;
                border-top: 2.5px solid #2e7d32;
                border-bottom: 1px solid #ffffff;
            }
            QTabBar::tab:hover:!selected {
                background: #e8f5e9;
                color: #1b5e20;
                border: 1px solid #a5d6a7;
                border-bottom: none;
            }
            """
        )

        # Cờ hủy tác vụ & thanh tiến trình dùng chung cho Quét / Sửa / Quét hàng loạt
        self._topo_cancel_requested = False

        # ======================================================================
        # SUB-TAB 1: QUÉT & SỬA TỰ ĐỘNG
        # ======================================================================
        w_auto = QWidget()
        l_auto = QVBoxLayout(w_auto)
        l_auto.setContentsMargins(8, 6, 8, 6)
        l_auto.setSpacing(5)

        # Hàng nút hành động chính
        h_btns = QHBoxLayout()
        h_btns.setSpacing(8)

        _btn_pad = " QPushButton { padding: 6px 10px; }"
        self.btn_check_topo = QPushButton("Quét lỗi Topology (11 nhóm)")
        self.btn_check_topo.setStyleSheet(BUTTON_PRIMARY_STYLE + _btn_pad)
        self.btn_check_topo.clicked.connect(self._run_check_topology)
        h_btns.addWidget(self.btn_check_topo, 1)

        self.btn_fix_topo = QPushButton("Sửa tự động các lỗi đã chọn")
        self.btn_fix_topo.setStyleSheet(BUTTON_ACCENT_STYLE + _btn_pad)
        self.btn_fix_topo.clicked.connect(self._run_fix_topology)
        h_btns.addWidget(self.btn_fix_topo, 1)

        self.btn_mark_errors = QPushButton("Đánh dấu lỗi lên bản đồ")
        self.btn_mark_errors.setStyleSheet(BUTTON_SECONDARY_STYLE + _btn_pad)
        self.btn_mark_errors.clicked.connect(self._mark_errors_on_map)
        h_btns.addWidget(self.btn_mark_errors, 1)
        l_auto.addLayout(h_btns)

        # Thanh tiến trình + nút Hủy (ẩn mặc định, hiện khi đang quét/sửa chống Not Responding)
        self.w_topo_progress = QWidget()
        h_prg = QHBoxLayout(self.w_topo_progress)
        h_prg.setContentsMargins(0, 0, 0, 0)
        h_prg.setSpacing(6)
        self.prg_topo = QProgressBar()
        self.prg_topo.setRange(0, 100)
        self.prg_topo.setValue(0)
        self.prg_topo.setFixedHeight(18)
        self.prg_topo.setFormat("%p% - Đang xử lý...")
        self.prg_topo.setStyleSheet(
            "QProgressBar { border: 1px solid #c8e6c9; border-radius: 4px; text-align: center; "
            "background: #f1f8e9; color: #1b5e20; font-size: 8pt; font-weight: 600; }"
            "QProgressBar::chunk { background-color: #2e7d32; border-radius: 3px; }"
        )
        h_prg.addWidget(self.prg_topo, 1)

        self.btn_cancel_topo = QPushButton("Hủy")
        self.btn_cancel_topo.setFixedWidth(56)
        self.btn_cancel_topo.setFixedHeight(20)
        self.btn_cancel_topo.setStyleSheet(
            "QPushButton { background: #ffebee; color: #c62828; border: 1px solid #ef9a9a; "
            "border-radius: 4px; font-weight: 700; font-size: 8pt; padding: 0px 6px; }"
            "QPushButton:hover { background: #ffcdd2; }"
        )
        self.btn_cancel_topo.clicked.connect(self._cancel_topo_task)
        h_prg.addWidget(self.btn_cancel_topo)
        self.w_topo_progress.setVisible(False)
        l_auto.addWidget(self.w_topo_progress)

        # Bảng Tóm tắt lỗi (5 cột: Loại lỗi | Số lỗi | Cách sửa | Tô sáng | Sửa)
        self.tbl_summary = QTableWidget(0, 5)
        self.tbl_summary.setHorizontalHeaderLabels(["Loại lỗi", "Số lỗi", "Cách sửa", "Tô sáng", "Sửa"])
        self.tbl_summary.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tbl_summary.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_summary.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_summary.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_summary.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_summary.verticalHeader().setVisible(False)
        self.tbl_summary.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_summary.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_summary.setMinimumHeight(92)
        self.tbl_summary.setMaximumHeight(132)
        l_auto.addWidget(self.tbl_summary)

        # Thanh lọc danh sách lỗi chi tiết
        h_filter = QHBoxLayout()
        h_filter.setSpacing(8)
        h_filter.addWidget(QLabel("Hiển thị:"))
        self.cmb_err_filter = QComboBox()
        self.cmb_err_filter.addItem("Tất cả loại lỗi", "__ALL__")
        for err_key, meta in ERROR_TYPE_META.items():
            self.cmb_err_filter.addItem(meta["label"], err_key)
        self.cmb_err_filter.currentIndexChanged.connect(self._populate_detail_table)
        h_filter.addWidget(self.cmb_err_filter, 1)

        self.chk_hide_ignored = QCheckBox("Ẩn mục 'Không phải lỗi'")
        self.chk_hide_ignored.setChecked(False)
        self.chk_hide_ignored.toggled.connect(self._populate_detail_table)
        h_filter.addWidget(self.chk_hide_ignored)

        self.lbl_err_count = QLabel("0 mục")
        self.lbl_err_count.setStyleSheet("color: #455a64; font-weight: 600;")
        h_filter.addWidget(self.lbl_err_count)
        l_auto.addLayout(h_filter)

        # Bảng Chi tiết lỗi (8 cột)
        self.tbl_details = QTableWidget(0, 8)
        self.tbl_details.setHorizontalHeaderLabels([
            "#", "Loại lỗi", "FID", "Chi tiết", "Mức độ", "Cách sửa", "Diện tích (m²)", "Không phải lỗi"
        ])
        self.tbl_details.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_details.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_details.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_details.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tbl_details.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_details.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_details.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_details.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_details.verticalHeader().setVisible(False)
        self.tbl_details.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tbl_details.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl_details.setMinimumHeight(125)
        self.tbl_details.cellClicked.connect(self._on_error_cell_clicked)
        self.tbl_details.itemChanged.connect(self._on_error_ignore_toggled)
        l_auto.addWidget(self.tbl_details, 1)

        # Khung Tham số nâng cao (thu gọn mặc định)
        self.grp_params = QGroupBox("Tham số nâng cao (Bấm để mở rộng / thu gọn)")
        self.grp_params.setCheckable(True)
        self.grp_params.setChecked(False)
        l_params = QVBoxLayout(self.grp_params)
        l_params.setContentsMargins(8, 5, 8, 5)
        l_params.setSpacing(4)

        self.w_params_content = QWidget()
        grid_p = QGridLayout(self.w_params_content)
        grid_p.setContentsMargins(0, 0, 0, 0)
        grid_p.setHorizontalSpacing(8)
        grid_p.setVerticalSpacing(5)

        # Hàng 0: Chiến lược xử lý chồng đè & trường ưu tiên
        grid_p.addWidget(QLabel("Chồng đè:"), 0, 0)
        self.cmb_overlap_strategy = QComboBox()
        self.cmb_overlap_strategy.addItem("Lô nhỏ nhường lô lớn", "small_yields")
        self.cmb_overlap_strategy.addItem("Lô lớn nhường lô nhỏ", "large_yields")
        self.cmb_overlap_strategy.addItem("Theo trường ưu tiên", "priority_field")
        grid_p.addWidget(self.cmb_overlap_strategy, 0, 1)

        grid_p.addWidget(QLabel("Trường ưu tiên:"), 0, 2)
        h_prio = QHBoxLayout()
        h_prio.setSpacing(4)
        self.cmb_priority_field = QComboBox()
        self.cmb_priority_field.addItem("— chọn trường —", "")
        h_prio.addWidget(self.cmb_priority_field, 1)
        self.chk_priority_higher = QCheckBox("Lớn hơn giữ")
        self.chk_priority_higher.setChecked(True)
        h_prio.addWidget(self.chk_priority_higher)
        grid_p.addLayout(h_prio, 0, 3)

        # Hàng 1: Gộp chồng đè nặng
        grid_p.addWidget(QLabel("Gộp chồng nặng ≥ (%):"), 1, 0)
        self.spn_heavy_overlap_pct = QDoubleSpinBox()
        self.spn_heavy_overlap_pct.setRange(0.0, 100.0)
        self.spn_heavy_overlap_pct.setValue(80.0)
        self.spn_heavy_overlap_pct.setSingleStep(5.0)
        grid_p.addWidget(self.spn_heavy_overlap_pct, 1, 1)

        self.chk_heavy_same_owner = QCheckBox("Chỉ khi cùng chủ:")
        self.chk_heavy_same_owner.setChecked(True)
        grid_p.addWidget(self.chk_heavy_same_owner, 1, 2)
        self.cmb_owner_field = QComboBox()
        self.cmb_owner_field.addItem("churung", "churung")
        grid_p.addWidget(self.cmb_owner_field, 1, 3)

        # Hàng 2: Trùng lặp & Đa phần
        grid_p.addWidget(QLabel("Trùng lặp:"), 2, 0)
        h_dup = QHBoxLayout()
        h_dup.setSpacing(4)
        self.cmb_dup_mode = QComboBox()
        self.cmb_dup_mode.addItem("Chỉ gắn cờ (không xóa)", "flag_only")
        self.cmb_dup_mode.addItem("Xóa bản sao (giữ lô lớn)", "remove_keep_largest")
        self.cmb_dup_mode.addItem("Xóa bản sao (giữ đầu tiên)", "remove_keep_first")
        h_dup.addWidget(self.cmb_dup_mode, 1)
        self.chk_dup_fill_blanks = QCheckBox("Điền ô trống")
        self.chk_dup_fill_blanks.setToolTip("Điền các ô trống của bản ghi giữ lại từ bản trùng bị xóa")
        h_dup.addWidget(self.chk_dup_fill_blanks)
        grid_p.addLayout(h_dup, 2, 1)

        grid_p.addWidget(QLabel("Đa phần (Multipart):"), 2, 2)
        self.cmb_multipart_mode = QComboBox()
        self.cmb_multipart_mode.addItem("Chỉ gắn cờ", "flag_only")
        self.cmb_multipart_mode.addItem("Tách thành đơn phần", "explode")
        grid_p.addWidget(self.cmb_multipart_mode, 2, 3)

        # Hàng 3: Láng giềng lấp khe hở & Làm sạch sâu
        grid_p.addWidget(QLabel("Láng giềng lấp Gap:"), 3, 0)
        self.cmb_gap_neighbor_mode = QComboBox()
        self.cmb_gap_neighbor_mode.addItem("Chung biên dài nhất", "longest_border")
        self.cmb_gap_neighbor_mode.addItem("Lô diện tích lớn nhất", "largest_area")
        self.cmb_gap_neighbor_mode.addItem("Ưu tiên cùng LDLR", "same_ldlr")
        grid_p.addWidget(self.cmb_gap_neighbor_mode, 3, 1)

        grid_p.addWidget(QLabel("Làm sạch sâu (vòng):"), 3, 2)
        h_deep = QHBoxLayout()
        h_deep.setSpacing(6)
        self.spn_deep_passes = QSpinBox()
        self.spn_deep_passes.setRange(1, 3)
        self.spn_deep_passes.setValue(1)
        h_deep.addWidget(self.spn_deep_passes)
        self.chk_qgis_validator = QCheckBox("QGIS Internal")
        self.chk_qgis_validator.setChecked(False)
        h_deep.addWidget(self.chk_qgis_validator)
        grid_p.addLayout(h_deep, 3, 3)

        # Hàng 4: Ngưỡng chồng đè & Khe hở (diện tích + độ hẹp)
        grid_p.addWidget(QLabel("Bỏ qua overlap < (m²):"), 4, 0)
        self.spn_overlap = QDoubleSpinBox()
        self.spn_overlap.setRange(0.0, 1000.0)
        self.spn_overlap.setDecimals(4)
        self.spn_overlap.setValue(0.01)
        self.spn_overlap.setSingleStep(0.01)
        grid_p.addWidget(self.spn_overlap, 4, 1)

        grid_p.addWidget(QLabel("Gap tối đa (m²) / hẹp (m):"), 4, 2)
        h_gap_thr = QHBoxLayout()
        h_gap_thr.setSpacing(4)
        self.spn_gap = QDoubleSpinBox()
        self.spn_gap.setRange(0.0, 100000.0)
        self.spn_gap.setValue(50.0)
        self.spn_gap.setToolTip("Lấp khoảng hở có diện tích <= giá trị này (m²)")
        h_gap_thr.addWidget(self.spn_gap, 1)
        self.spn_gap_width = QDoubleSpinBox()
        self.spn_gap_width.setRange(0.0, 100.0)
        self.spn_gap_width.setValue(0.50)
        self.spn_gap_width.setSingleStep(0.1)
        self.spn_gap_width.setToolTip("Hoặc khoảng hở có độ hẹp xấp xỉ <= giá trị này (m)")
        h_gap_thr.addWidget(self.spn_gap_width, 1)
        grid_p.addLayout(h_gap_thr, 4, 3)

        # Hàng 5: Dung sai nút thiếu & đỉnh thẳng hàng
        grid_p.addWidget(QLabel("Dung sai nút thiếu (m):"), 5, 0)
        self.spn_missing_tol = QDoubleSpinBox()
        self.spn_missing_tol.setRange(0.0001, 10.0)
        self.spn_missing_tol.setDecimals(4)
        self.spn_missing_tol.setValue(0.01)
        self.spn_missing_tol.setSingleStep(0.005)
        grid_p.addWidget(self.spn_missing_tol, 5, 1)

        grid_p.addWidget(QLabel("Dung sai đỉnh thẳng hàng (m):"), 5, 2)
        self.spn_collinear_tol = QDoubleSpinBox()
        self.spn_collinear_tol.setRange(0.0001, 5.0)
        self.spn_collinear_tol.setDecimals(4)
        self.spn_collinear_tol.setValue(0.001)
        self.spn_collinear_tol.setSingleStep(0.001)
        grid_p.addWidget(self.spn_collinear_tol, 5, 3)

        # Hàng 6: Sliver & Lô nhỏ
        grid_p.addWidget(QLabel("Sliver tối đa (m²) / tỉ số:"), 6, 0)
        h_sliv = QHBoxLayout()
        h_sliv.setSpacing(4)
        self.spn_sliver = QDoubleSpinBox()
        self.spn_sliver.setRange(0.0, 500000.0)
        self.spn_sliver.setValue(10000.0)
        h_sliv.addWidget(self.spn_sliver, 1)
        self.spn_sliver_ratio = QDoubleSpinBox()
        self.spn_sliver_ratio.setRange(1.0, 500.0)
        self.spn_sliver_ratio.setValue(20.0)
        self.spn_sliver_ratio.setToolTip("Chu vi / sqrt(Diện tích) lớn hơn ngưỡng này là vùng hình kim")
        h_sliv.addWidget(self.spn_sliver_ratio, 1)
        grid_p.addLayout(h_sliv, 6, 1)

        grid_p.addWidget(QLabel("Lô nhỏ dưới (m²) / Snap (m):"), 6, 2)
        h_sm = QHBoxLayout()
        h_sm.setSpacing(4)
        self.spn_small = QDoubleSpinBox()
        self.spn_small.setRange(0.0, 100000.0)
        self.spn_small.setValue(10.0)
        h_sm.addWidget(self.spn_small, 1)
        self.spn_snap = QDoubleSpinBox()
        self.spn_snap.setRange(0.001, 5.0)
        self.spn_snap.setValue(0.10)
        self.spn_snap.setSingleStep(0.02)
        h_sm.addWidget(self.spn_snap, 1)
        grid_p.addLayout(h_sm, 6, 3)

        # Hàng 7: Lỗ thủng nội tại & tính lại dtich
        h_hole_row = QHBoxLayout()
        h_hole_row.setSpacing(4)
        self.chk_fix_holes = QCheckBox("Xóa lỗ thủng < (m²):")
        self.chk_fix_holes.setChecked(False)
        h_hole_row.addWidget(self.chk_fix_holes)
        self.spn_hole = QDoubleSpinBox()
        self.spn_hole.setRange(0.0, 50000.0)
        self.spn_hole.setValue(10.0)
        self.spn_hole.setToolTip("Nhập 0 để xóa tất cả lỗ thủng nội tại.")
        h_hole_row.addWidget(self.spn_hole, 1)
        grid_p.addLayout(h_hole_row, 7, 0, 1, 2)

        self.chk_recalc_area = QCheckBox("Tự tính lại cột 'dtich' (ha) sau khi sửa")
        self.chk_recalc_area.setChecked(True)
        grid_p.addWidget(self.chk_recalc_area, 7, 2, 1, 2)

        l_params.addWidget(self.w_params_content)
        self.w_params_content.setVisible(False)
        self.grp_params.toggled.connect(self.w_params_content.setVisible)
        l_auto.addWidget(self.grp_params)

        self.tab2_subtabs.addTab(w_auto, "Quét && Sửa tự động")

        # ======================================================================
        # SUB-TAB 2: SỬA THỦ CÔNG (CTRL+Z) & CỤM CÔNG CỤ LÔ RỪNG
        # ======================================================================
        w_manual = QWidget()
        l_manual = QVBoxLayout(w_manual)
        l_manual.setContentsMargins(12, 12, 12, 12)
        l_manual.setSpacing(12)

        grp_man = QGroupBox("1. Sửa thủ công trực tiếp trên lớp đang chọn (Hỗ trợ hoàn tác Ctrl+Z)")
        l_man = QVBoxLayout(grp_man)
        l_man.setSpacing(8)

        self.lbl_manual_selected_err = QLabel(
            "Chưa chọn lỗi nào ở bảng chi tiết. Hãy click 1 dòng lỗi bên tab 'Quét & Sửa tự động' để sửa riêng lỗi đó."
        )
        self.lbl_manual_selected_err.setWordWrap(True)
        self.lbl_manual_selected_err.setStyleSheet(
            "background-color: #f1f8e9; border: 1px solid #c8e6c9; border-radius: 4px; padding: 8px; color: #1b5e20;"
        )
        l_man.addWidget(self.lbl_manual_selected_err)

        h_m1 = QHBoxLayout()
        h_m1.setSpacing(10)
        btn_fix_one = QPushButton("Sửa riêng lỗi đang chọn (Ctrl+Z)")
        btn_fix_one.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_fix_one.clicked.connect(self._run_manual_fix_selected_error)
        h_m1.addWidget(btn_fix_one, 1)

        btn_undo = QPushButton("Hoàn tác bước vừa rồi (Undo / Ctrl+Z)")
        btn_undo.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_undo.clicked.connect(self._run_manual_undo)
        h_m1.addWidget(btn_undo, 1)
        l_man.addLayout(h_m1)

        h_m2 = QHBoxLayout()
        h_m2.setSpacing(10)
        btn_merge_sel = QPushButton("Gộp các lô đang chọn trên bản đồ (Ctrl+Z)")
        btn_merge_sel.setStyleSheet(BUTTON_ACCENT_STYLE)
        btn_merge_sel.clicked.connect(self._run_manual_merge_selected)
        h_m2.addWidget(btn_merge_sel, 1)

        btn_hole_sel = QPushButton("Xóa lỗ thủng các lô đang chọn (Ctrl+Z)")
        btn_hole_sel.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_hole_sel.clicked.connect(self._run_manual_delete_holes_selected)
        h_m2.addWidget(btn_hole_sel, 1)
        l_man.addLayout(h_m2)

        l_manual.addWidget(grp_man)

        # Cụm công cụ Biên tập và Chuẩn hóa Lô rừng (giữ nguyên toàn bộ 5 nút cũ)
        grp_parcel = QGroupBox("2. Cụm công cụ Biên tập và Chuẩn hóa Lô rừng (Xuất lớp mới an toàn)")
        l_parcel = QVBoxLayout(grp_parcel)
        l_parcel.setSpacing(8)

        h_p1 = QHBoxLayout()
        h_p1.setSpacing(10)

        btn_split = QPushButton("Tách Multipart ➔ Singlepart")
        btn_split.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_split.setToolTip("Tách các lô bị dính đa phần (Multipart) thành từng lô đơn lẻ độc lập, giữ nguyên 100% thuộc tính")
        btn_split.clicked.connect(self._run_split_singlepart)
        h_p1.addWidget(btn_split, 1)

        btn_del_holes = QPushButton("Lấp lỗ rỗng (Delete Holes)")
        btn_del_holes.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_del_holes.setToolTip("Tự động lấp các lỗ rỗng / khoảng trống mồ côi bên trong lòng các lô rừng")
        btn_del_holes.clicked.connect(self._run_delete_holes)
        h_p1.addWidget(btn_del_holes, 1)

        btn_snap = QPushButton("Hút dính ranh (Auto-Snap)")
        btn_snap.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_snap.setToolTip("Hút các điểm nút ranh giới liền kề dính khít vào nhau theo dung sai, triệt tiêu khe hở li ti do số hóa tay")
        btn_snap.clicked.connect(self._run_snap_boundaries)
        h_p1.addWidget(btn_snap, 1)

        l_parcel.addLayout(h_p1)

        h_p2 = QHBoxLayout()
        h_p2.setSpacing(10)

        btn_renumber = QPushButton("Đánh lại Số lô tự động (lo)")
        btn_renumber.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_renumber.setToolTip("Tự động đánh lại số hiệu lô 1, 2, 3... trong từng khoảnh theo thứ tự không gian địa lý")
        btn_renumber.clicked.connect(self._run_renumber_parcels)
        h_p2.addWidget(btn_renumber, 1)

        self.chk_skip_dtk = QCheckBox("Bỏ qua mã DTK")
        self.chk_skip_dtk.setChecked(False)
        self.chk_skip_dtk.setToolTip("Không đánh số lại đối với các lô đất khác (DTK)")
        h_p2.addWidget(self.chk_skip_dtk)

        btn_clean_ldlr = QPushButton("Làm sạch thuộc tính (Xóa khoảng trắng)")
        btn_clean_ldlr.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_clean_ldlr.setToolTip("Xóa khoảng trắng thừa trên toàn bộ các cột thuộc tính, chuẩn hóa diện tích dtich, giữ nguyên chữ hoa/thường của mã ldlr")
        btn_clean_ldlr.clicked.connect(self._run_clean_ldlr)
        h_p2.addWidget(btn_clean_ldlr, 1)

        l_parcel.addLayout(h_p2)
        l_manual.addWidget(grp_parcel)
        l_manual.addStretch(1)

        self.tab2_subtabs.addTab(w_manual, "Sửa thủ công (Ctrl+Z)")

        # ======================================================================
        # SUB-TAB 3: QUÉT HÀNG LOẠT & XUẤT EXCEL
        # ======================================================================
        w_batch = QWidget()
        l_batch = QVBoxLayout(w_batch)
        l_batch.setContentsMargins(10, 10, 10, 10)
        l_batch.setSpacing(8)

        lbl_b_hint = QLabel("Tick chọn các lớp Polygon cần quét hàng loạt (dùng chung bộ Tham số nâng cao ở tab 'Quét & Sửa tự động'):")
        lbl_b_hint.setStyleSheet("font-weight: 600; color: #263238;")
        l_batch.addWidget(lbl_b_hint)

        self.lst_batch_topo_layers = QListWidget()
        self.lst_batch_topo_layers.setMinimumHeight(110)
        self.lst_batch_topo_layers.setMaximumHeight(160)
        l_batch.addWidget(self.lst_batch_topo_layers)

        h_b_btns = QHBoxLayout()
        h_b_btns.setSpacing(8)
        btn_b_all = QPushButton("Chọn tất cả")
        btn_b_all.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_b_all.clicked.connect(self._batch_select_all_layers)
        h_b_btns.addWidget(btn_b_all)

        btn_b_none = QPushButton("Bỏ chọn")
        btn_b_none.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_b_none.clicked.connect(self._batch_clear_all_layers)
        h_b_btns.addWidget(btn_b_none)

        btn_b_run = QPushButton("Quét hàng loạt các lớp đã chọn")
        btn_b_run.setStyleSheet(BUTTON_ACCENT_STYLE)
        btn_b_run.clicked.connect(self._run_batch_check_topology)
        h_b_btns.addWidget(btn_b_run, 1)

        btn_b_export = QPushButton("Xuất báo cáo Excel / CSV")
        btn_b_export.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_b_export.clicked.connect(self._run_export_topology_excel)
        h_b_btns.addWidget(btn_b_export, 1)
        l_batch.addLayout(h_b_btns)

        self.tbl_batch_summary = QTableWidget(0, 8)
        self.tbl_batch_summary.setHorizontalHeaderLabels([
            "Tên lớp", "Tổng lỗi", "Hình học", "Chồng đè", "Khe hở", "Nút thiếu", "Đỉnh thừa", "Lô nhỏ/Sliver"
        ])
        self.tbl_batch_summary.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col_i in range(1, 8):
            self.tbl_batch_summary.horizontalHeader().setSectionResizeMode(col_i, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_batch_summary.verticalHeader().setVisible(False)
        self.tbl_batch_summary.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        l_batch.addWidget(self.tbl_batch_summary, 1)

        self.tab2_subtabs.addTab(w_batch, "Quét hàng loạt && Excel")

        layout.addWidget(self.tab2_subtabs, 1)

    # ==========================================================================
    # TAB 3: BIÊN TẬP & PRINT LAYOUT
    # ==========================================================================

    def _build_tab3_layout(self):
        outer = QVBoxLayout(self.tab3_layout)
        outer.setContentsMargins(8, 6, 8, 6)
        outer.setSpacing(6)

        self.tab3_subtabs = self._create_modern_subtabs("tab3_subtabs", min_tab_w=210)

        # ---- SUB-TAB 1: BIÊN TẬP BẢN ĐỒ (1-CLICK) ----
        w_oneclick = QWidget()
        layout = QVBoxLayout(w_oneclick)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(8)

        grp_xa = QGroupBox("1. Biên tập Bản đồ Lâm nghiệp (Chuẩn Quốc gia TCVN 11565 và Thông tư 16/2025)")
        l_xa = QVBoxLayout(grp_xa)
        l_xa.setSpacing(8)

        h_src_xa = QHBoxLayout()
        h_src_xa.setSpacing(8)
        lbl_src_xa = QLabel("Lớp rừng nguồn:")
        lbl_src_xa.setStyleSheet("font-weight: 600; color: #1b5e20;")
        lbl_src_xa.setFixedWidth(105)
        self.cmb_xa_layer = QComboBox()
        self.cmb_xa_layer.setView(QListView())
        self.cmb_xa_layer.setToolTip("Lớp Hiện trạng rừng polygon dùng làm ranh giới và dữ liệu biên tập chính.")
        self.cmb_xa_layer.currentIndexChanged.connect(self._on_xa_layer_changed)

        btn_refresh_xa = QPushButton("🔄 Làm mới")
        btn_refresh_xa.setFixedWidth(84)
        btn_refresh_xa.setStyleSheet(BUTTON_SECONDARY_STYLE + " QPushButton { padding: 4px 4px; font-size: 8.5pt; }")
        btn_refresh_xa.setToolTip("Làm mới danh sách lớp từ dự án QGIS")
        btn_refresh_xa.clicked.connect(self._refresh_all_layer_combos)

        h_src_xa.addWidget(lbl_src_xa)
        h_src_xa.addWidget(self.cmb_xa_layer, 1)
        h_src_xa.addWidget(btn_refresh_xa)
        l_xa.addLayout(h_src_xa)

        h_scope = QHBoxLayout()
        h_scope.setSpacing(8)
        self.chk_selected_only = QCheckBox("Chỉ biên tập theo vùng đang chọn trên bản đồ (Selected Features)")
        self.chk_selected_only.setStyleSheet("font-weight: 600; color: #d84315;")
        self.chk_selected_only.setToolTip("Khi tích chọn, Print Layout sẽ được thu phóng và trích xuất riêng cho các đối tượng đang được chọn trên bản đồ (thay vì toàn xã).")
        self.chk_selected_only.toggled.connect(self._update_selected_hint)
        self.chk_selected_only.toggled.connect(self._suggest_xa_scale)

        self.lbl_selected_hint = QLabel("(Chưa chọn đối tượng nào - Mặc định biên tập toàn xã)")
        self.lbl_selected_hint.setStyleSheet("color: #78909c; font-size: 8.5pt; font-style: italic;")

        h_scope.addWidget(self.chk_selected_only)
        h_scope.addWidget(self.lbl_selected_hint, 1)
        l_xa.addLayout(h_scope)

        grid_info = QGridLayout()
        grid_info.setHorizontalSpacing(14)
        grid_info.setVerticalSpacing(7)

        lbl_xa = QLabel("Tên xã:")
        lbl_xa.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_xa.setFixedWidth(105)
        self.txt_xa = QLineEdit("HOA SON")
        self.txt_xa.setPlaceholderText("Tự động gợi ý từ tên lớp hoặc nhập tên xã...")
        grid_info.addWidget(lbl_xa, 0, 0)
        grid_info.addWidget(self.txt_xa, 0, 1)

        lbl_tinh = QLabel("Tỉnh/Thành:")
        lbl_tinh.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_tinh.setFixedWidth(85)
        self.txt_tinh = QLineEdit("")
        self.txt_tinh.setPlaceholderText("Ví dụ: Đắk Lắk, Lâm Đồng, Nghệ An...")
        grid_info.addWidget(lbl_tinh, 0, 2)
        grid_info.addWidget(self.txt_tinh, 0, 3)

        lbl_yr = QLabel("Năm:")
        lbl_yr.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_yr.setFixedWidth(105)
        current_year = datetime.now().year
        self.spn_year = QSpinBox()
        self.spn_year.setRange(2020, current_year + 10)
        self.spn_year.setValue(current_year)
        grid_info.addWidget(lbl_yr, 1, 0)
        grid_info.addWidget(self.spn_year, 1, 1)

        lbl_sc = QLabel("Tỷ lệ in:")
        lbl_sc.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_sc.setFixedWidth(85)
        self.cmb_scale = QComboBox()
        self.cmb_scale.setView(QListView())
        self.cmb_scale.addItems([
            "1 : 1,000", "1 : 2,000", "1 : 5,000", "1 : 10,000",
            "1 : 15,000", "1 : 20,000", "1 : 25,000", "1 : 50,000"
        ])
        self.cmb_scale.setCurrentText("1 : 25,000")
        grid_info.addWidget(lbl_sc, 1, 2)
        grid_info.addWidget(self.cmb_scale, 1, 3)

        l_xa.addLayout(grid_info)

        grp_steps = QGroupBox("Các công đoạn thực hiện (Mặc định chạy đầy đủ 1-Click):")
        grp_steps.setStyleSheet("""
            QGroupBox {
                font-size: 9pt;
                font-weight: 600;
                color: #2e7d32;
                border: 1px solid #c8e6c9;
                border-radius: 6px;
                margin-top: 4px;
                padding-top: 8px;
                background-color: #fafbf9;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
        """)
        grid_steps = QGridLayout(grp_steps)
        grid_steps.setContentsMargins(12, 8, 12, 8)
        grid_steps.setHorizontalSpacing(16)
        grid_steps.setVerticalSpacing(6)

        self.chk_step_organize = QCheckBox("Sắp xếp lớp 11565 và ẩn lớp dư (gom nhóm)")
        self.chk_step_organize.setChecked(True)

        self.chk_step_color = QCheckBox("Tô màu trạng thái LDLR và nhãn lô")
        self.chk_step_color.setChecked(True)

        self.chk_step_labels_base = QCheckBox("Tạo nhãn Tiểu khu / Khoảnh và chuẩn hóa nền")
        self.chk_step_labels_base.setChecked(True)

        self.chk_step_layout = QCheckBox("Dựng Print Layout xuất bản")
        self.chk_step_layout.setChecked(True)

        grid_steps.addWidget(self.chk_step_organize, 0, 0)
        grid_steps.addWidget(self.chk_step_color, 0, 1)
        grid_steps.addWidget(self.chk_step_labels_base, 1, 0)
        grid_steps.addWidget(self.chk_step_layout, 1, 1)
        l_xa.addWidget(grp_steps)

        layout.addWidget(grp_xa)

        # Banner điều hướng nhanh sang Tab 5 (Trích lục Vi phạm)
        card_nav = QFrame()
        card_nav.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #fffde7, stop:1 #fff8e1);
                border: 1.5px dashed #fbc02d;
                border-radius: 6px;
                padding: 6px 12px;
            }
        """)
        h_nav = QHBoxLayout(card_nav)
        h_nav.setContentsMargins(4, 2, 4, 2)
        lbl_nav = QLabel(
            "<div style='line-height: 1.3;'>"
            "<b style='font-size: 9pt; color: #1b5e20;'>Cần Trích lục Sơ đồ Lô Vi phạm hoặc Biến động rừng?</b> "
            "<span style='color: #455a64; font-size: 8.5pt;'>Trích xuất nhanh các lô đang chọn, tự động tính DT và dựng sơ đồ.</span>"
            "</div>"
        )
        lbl_nav.setWordWrap(True)
        lbl_nav.setStyleSheet("border: none; background: transparent;")
        btn_nav = QPushButton("Mở Tab Trích lục ➔")
        btn_nav.setStyleSheet(BUTTON_ACCENT_STYLE)
        btn_nav.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_nav.clicked.connect(lambda: self.tabs.setCurrentIndex(4))
        h_nav.addWidget(lbl_nav, 1)
        h_nav.addWidget(btn_nav)
        layout.addWidget(card_nav)
        layout.addStretch(1)

        # ---- SUB-TAB 2: CÔNG CỤ ĐỘC LẬP (TCVN 11565) ----
        w_tools = QWidget()
        l_tw = QVBoxLayout(w_tools)
        l_tw.setContentsMargins(10, 8, 10, 8)
        l_tw.setSpacing(8)

        grp_tools = QGroupBox("Công cụ Biên tập và Ký hiệu Độc lập theo từng nhóm lớp (TCVN 11565)")
        l_tools = QVBoxLayout(grp_tools)
        l_tools.setSpacing(8)

        h_t0 = QHBoxLayout()
        h_t0.setSpacing(10)
        btn_organize = QPushButton("Sắp xếp lớp chuẩn 11565 và Ẩn lớp dư (gom nhóm)")
        btn_organize.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_organize.setToolTip("Sắp xếp các lớp theo 5 mức chuẩn TCVN 11565 và gom các lớp phụ/dư vào nhóm ẩn 'Lớp phụ / Lớp dư (Đã ẩn)' ở cuối danh sách (Bảo toàn 100% dữ liệu, không xóa lớp).")
        btn_organize.clicked.connect(self._run_organize_layers)
        h_t0.addWidget(btn_organize, 1)

        btn_import_style = QPushButton("Nạp Bộ Ký hiệu TCVN 11565 vào QGIS")
        btn_import_style.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_import_style.clicked.connect(self._run_import_style_only)
        h_t0.addWidget(btn_import_style, 1)
        l_tools.addLayout(h_t0)

        h_t1 = QHBoxLayout()
        h_t1.setSpacing(10)
        btn_color = QPushButton("Tô màu Hiện trạng Rừng (_runght - 100% LDLR)")
        btn_color.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_color.setToolTip("Chỉ tô màu và gắn nhãn phân số cho lớp Hiện trạng rừng (_runght), không ảnh hưởng các lớp nền khác.")
        btn_color.clicked.connect(self._run_color_only)
        h_t1.addWidget(btn_color, 1)

        btn_parcel_labels = QPushButton("Tạo lớp Nhãn lô TCVN 11565 (File mới / Có sẵn)")
        btn_parcel_labels.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_parcel_labels.setToolTip("Tạo lớp điểm nhãn lô độc lập phân số chuẩn TCVN 11565 (Lưu ra file mới .gpkg/.shp, ghi vào file có sẵn hoặc lớp tạm).")
        btn_parcel_labels.clicked.connect(self._open_parcel_label_dialog)
        h_t1.addWidget(btn_parcel_labels, 1)
        l_tools.addLayout(h_t1)

        h_t2 = QHBoxLayout()
        h_t2.setSpacing(10)
        btn_tkkl = QPushButton("Chuẩn hóa Ranh Tiểu khu / Khoảnh (_tkkl / _rgln)")
        btn_tkkl.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_tkkl.setToolTip("Chỉ chuẩn hóa riêng lớp ranh giới Tiểu khu (xanh dương có dấu +) và Khoảnh (đen có dấu +) theo TCVN 11565, không làm nhảy lớp khác.")
        btn_tkkl.clicked.connect(self._run_tkkl_only)
        h_t2.addWidget(btn_tkkl, 1)

        btn_tk_kh = QPushButton("Tạo lớp Nhãn Tiểu khu và Khoảnh")
        btn_tk_kh.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_tk_kh.setToolTip("Mở hộp thoại cấu hình tạo lớp nhãn đồ họa Tiểu khu (viền xanh) và Khoảnh (viền đen) chuẩn TCVN 11565 theo tỷ lệ bản đồ.")
        btn_tk_kh.clicked.connect(self._run_labels_only)
        h_t2.addWidget(btn_tk_kh, 1)
        l_tools.addLayout(h_t2)

        h_t3 = QHBoxLayout()
        h_t3.setSpacing(10)
        btn_bo_rg = QPushButton("Chuẩn hóa Đường bo và Ranh giới Xã (_bo / _rghcl)")
        btn_bo_rg.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_bo_rg.setToolTip("Chỉ chuẩn hóa riêng lớp bo ngoài xã (_bo: dải hồng đào) và ranh giới hành chính (_rg / _rghcl: nét gạch-chấm), tuyệt đối không đụng lớp _tkkl.")
        btn_bo_rg.clicked.connect(self._run_bo_rg_only)
        h_t3.addWidget(btn_bo_rg, 1)

        btn_traffic_cnl = QPushButton("Chuẩn hóa Giao thông và Ranh 3LR (_gt / _cnl)")
        btn_traffic_cnl.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_traffic_cnl.setToolTip("Chỉ chuẩn hóa riêng lớp Giao thông (_gt / _gth: nét đỏ 0.5mm) và Ranh giới 3 loại rừng / Chủ quản lý (_cnrl / _cql / _cnl).")
        btn_traffic_cnl.clicked.connect(self._run_traffic_cnl_only)
        h_t3.addWidget(btn_traffic_cnl, 1)
        l_tools.addLayout(h_t3)

        h_t4 = QHBoxLayout()
        h_t4.setSpacing(10)
        btn_base = QPushButton("Chuẩn hóa Địa hình và Sông suối (_dh1/2, _tv1/2)")
        btn_base.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_base.setToolTip("Chỉ chuẩn hóa riêng Bình độ (_dh1, _dh2) và Sông suối / Mặt nước (_tv1, _tv2), tuyệt đối không đụng lớp _tkkl, _bo hay _rghcl.")
        btn_base.clicked.connect(self._run_base_only)
        h_t4.addWidget(btn_base, 1)

        btn_text_labels = QPushButton("Chuẩn hóa Nhãn Địa danh và Điểm cao (hctext / dhtext)")
        btn_text_labels.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_text_labels.setToolTip("Chỉ chuẩn hóa riêng nhãn địa danh hành chính (hctext) và điểm độ cao địa hình (dhtext).")
        btn_text_labels.clicked.connect(self._run_text_labels_only)
        h_t4.addWidget(btn_text_labels, 1)
        l_tools.addLayout(h_t4)

        l_tw.addWidget(grp_tools)
        l_tw.addStretch(1)

        self.tab3_subtabs.addTab(self._wrap_in_scroll(w_oneclick), "Biên tập Bản đồ (1-Click)")
        self.tab3_subtabs.addTab(self._wrap_in_scroll(w_tools), "Công cụ Độc lập (TCVN 11565)")
        outer.addWidget(self.tab3_subtabs, 1)

        # Thanh hành động ghim cố định phía dưới Tab 3 (luôn hiển thị)
        sticky_bar3, h_s3 = self._create_sticky_action_bar()
        btn_run_bientap = QPushButton("Chạy Biên tập Bản đồ (1-Click Đầy đủ TCVN 11565)")
        btn_run_bientap.setStyleSheet(BUTTON_HERO_STYLE + " QPushButton { padding: 8px 12px; }")
        btn_run_bientap.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_run_bientap.clicked.connect(self._run_full_bientap_xa)
        h_s3.addWidget(btn_run_bientap, 3)

        btn_atlas_multi = QPushButton("Trích lục và Tập bản đồ Đa vùng (Nhiều vùng / Khung di động)")
        btn_atlas_multi.setStyleSheet(BUTTON_ACCENT_STYLE + " QPushButton { padding: 8px 12px; }")
        btn_atlas_multi.setToolTip("Trích lục nhiều bản đồ cùng lúc (1, 2.. N vùng theo Tiểu khu / Vùng chọn / Gom cụm) hoặc tạo 1 khung bản đồ linh hoạt để kéo di chuyển sang các khu vực khác.")
        btn_atlas_multi.clicked.connect(self._open_multi_region_atlas_dialog)
        h_s3.addWidget(btn_atlas_multi, 3)
        outer.addWidget(sticky_bar3)

    # ==========================================================================
    # TAB MỚI: BIÊN TẬP BẢN ĐỒ THEO THÔNG TƯ 63/2026/TT-BNNMT (15 TRẠNG THÁI)
    # ==========================================================================

    def _build_tab_tt63(self):
        outer = QVBoxLayout(self.tab_tt63)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        w_body = QWidget()
        layout = QVBoxLayout(w_body)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(6)

        # Banner 1 dòng gọn kèm nút tra cứu 15 mã
        banner = QFrame()
        banner.setStyleSheet(
            "QFrame { background-color: #e8f5e9; border: 1px solid #81c784; border-left: 4px solid #1b5e20; border-radius: 6px; padding: 3px 8px; }"
        )
        b_lay = QHBoxLayout(banner)
        b_lay.setContentsMargins(4, 2, 4, 2)
        b_lay.setSpacing(8)
        lbl_b = QLabel(
            "<span style='font-size: 8.5pt; color: #1b5e20;'>"
            "<b>TT 63/2026/TT-BNNMT (Hiệu lực 15/01/2027):</b> 15 Mã trạng thái Phụ lục V · Hành chính 2 cấp (Tỉnh - Xã) · Định danh mã số lô rừng."
            "</span>"
        )
        lbl_b.setWordWrap(True)
        lbl_b.setStyleSheet("border: none; background: transparent;")
        b_lay.addWidget(lbl_b, 1)

        btn_lookup63 = QPushButton("📋 Bảng 15 Mã Phụ lục V")
        btn_lookup63.setStyleSheet(BUTTON_SECONDARY_STYLE + " QPushButton { padding: 3px 10px; font-size: 8.2pt; }")
        btn_lookup63.clicked.connect(self._show_tt63_catalog_dialog)
        b_lay.addWidget(btn_lookup63)
        layout.addWidget(banner)

        # KHUNG 1: Chuẩn hóa sang 15 mã TT 63/2026 & Cấp mã số lô rừng
        grp_conv = QGroupBox("1. Chuẩn hóa Bảng mã sang 15 Trạng thái (Phụ lục V - TT 63/2026) và Định danh Mã số Lô")
        grp_conv.setStyleSheet("QGroupBox { font-weight: 700; color: #1b5e20; }")
        l_conv = QVBoxLayout(grp_conv)
        l_conv.setContentsMargins(8, 6, 8, 6)
        l_conv.setSpacing(5)

        h_lyr = QHBoxLayout()
        h_lyr.setSpacing(8)
        lbl_src = QLabel("Lớp rừng nguồn:")
        lbl_src.setFixedWidth(108)
        lbl_src.setStyleSheet("font-weight: 600; color: #37474f;")
        self.cmb_tt63_layer = QComboBox()
        self.cmb_tt63_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.cmb_tt63_layer.currentIndexChanged.connect(self._on_tt63_layer_changed)

        btn_ref63 = QPushButton("🔄 Làm mới")
        btn_ref63.setFixedWidth(84)
        btn_ref63.setStyleSheet(BUTTON_SECONDARY_STYLE + " QPushButton { padding: 3px 6px; font-size: 8.4pt; }")
        btn_ref63.clicked.connect(self._refresh_all_layer_combos)

        h_lyr.addWidget(lbl_src)
        h_lyr.addWidget(self.cmb_tt63_layer, 1)
        h_lyr.addWidget(btn_ref63)
        l_conv.addLayout(h_lyr)

        h_code = QHBoxLayout()
        h_code.setSpacing(8)
        self.chk_tt63_gen_qrcode = QCheckBox("Cấp Mã số lô rừng (RT/RTN.AA.CCCCC.YYYY-XXXXXX)")
        self.chk_tt63_gen_qrcode.setChecked(True)
        self.chk_tt63_gen_qrcode.setObjectName("chk_success")

        lbl_aa = QLabel("Mã Tỉnh:")
        self.txt_tt63_matinh = QLineEdit("66")
        self.txt_tt63_matinh.setFixedWidth(44)
        self.txt_tt63_matinh.setToolTip("Mã tỉnh 2 ký tự (Ví dụ: 66 = Đắk Lắk)")

        lbl_cc = QLabel("Mã Xã:")
        self.txt_tt63_maxa = QLineEdit("24600")
        self.txt_tt63_maxa.setFixedWidth(66)
        self.txt_tt63_maxa.setToolTip("Mã đơn vị hành chính cấp xã 5 ký tự")

        self.chk_tt63_save_gpkg = QCheckBox("Lưu .gpkg")
        h_code.addWidget(self.chk_tt63_gen_qrcode)
        h_code.addStretch()
        h_code.addWidget(lbl_aa)
        h_code.addWidget(self.txt_tt63_matinh)
        h_code.addWidget(lbl_cc)
        h_code.addWidget(self.txt_tt63_maxa)
        h_code.addWidget(self.chk_tt63_save_gpkg)
        l_conv.addLayout(h_code)

        btn_conv63 = QPushButton("Chuẩn hóa Lớp sang 15 Trạng thái TT 63/2026 (Giữ vết ldlr_cu + Lập địa 1-6)")
        btn_conv63.setStyleSheet(BUTTON_ACCENT_STYLE + " QPushButton { padding: 5px 10px; }")
        btn_conv63.clicked.connect(self._run_convert_layer_tt63)
        l_conv.addWidget(btn_conv63)
        layout.addWidget(grp_conv)

        # KHUNG 2: Thông số Bản đồ & Thống kê TT 63/2026
        grp_map63 = QGroupBox("2. Thông số Biên tập Bản đồ và Thống kê (TT 63/2026 - TCVN 11565:2016)")
        grp_map63.setStyleSheet("QGroupBox { font-weight: 700; color: #1b5e20; }")
        l_map63 = QVBoxLayout(grp_map63)
        l_map63.setContentsMargins(8, 6, 8, 6)
        l_map63.setSpacing(5)

        grid63 = QGridLayout()
        grid63.setHorizontalSpacing(10)
        grid63.setVerticalSpacing(5)

        lbl_xa63 = QLabel("Tên Xã / Đơn vị:")
        lbl_xa63.setFixedWidth(108)
        lbl_xa63.setStyleSheet("font-weight: 600; color: #37474f;")
        self.txt_tt63_xa = QLineEdit()
        self.txt_tt63_xa.setPlaceholderText("Ví dụ: XÃ DANG KANG hoặc BQL RỪNG...")

        lbl_tinh63 = QLabel("Tỉnh / TP:")
        lbl_tinh63.setStyleSheet("font-weight: 600; color: #37474f;")
        self.txt_tt63_tinh = QLineEdit("ĐẮK LẮK")

        grid63.addWidget(lbl_xa63, 0, 0)
        grid63.addWidget(self.txt_tt63_xa, 0, 1)
        grid63.addWidget(lbl_tinh63, 0, 2)
        grid63.addWidget(self.txt_tt63_tinh, 0, 3)

        lbl_yr63 = QLabel("Năm công bố:")
        lbl_yr63.setStyleSheet("font-weight: 600; color: #37474f;")
        self.spn_tt63_year = QSpinBox()
        self.spn_tt63_year.setRange(2020, 2050)
        self.spn_tt63_year.setValue(max(2027, datetime.now().year))

        lbl_sc63 = QLabel("Tỷ lệ (Điều 15):")
        lbl_sc63.setStyleSheet("font-weight: 600; color: #37474f;")
        self.cmb_tt63_scale = QComboBox()
        self.cmb_tt63_scale.addItems([
            "1 : 5,000",
            "1 : 10,000",
            "1 : 25,000",
            "1 : 50,000",
            "1 : 100,000",
        ])
        self.cmb_tt63_scale.setCurrentText("1 : 25,000")

        grid63.addWidget(lbl_yr63, 1, 0)
        grid63.addWidget(self.spn_tt63_year, 1, 1)
        grid63.addWidget(lbl_sc63, 1, 2)
        grid63.addWidget(self.cmb_tt63_scale, 1, 3)

        lbl_ps63 = QLabel("Khổ giấy in:")
        lbl_ps63.setStyleSheet("font-weight: 600; color: #37474f;")
        self.cmb_tt63_pagesize = QComboBox()
        self.cmb_tt63_pagesize.addItems([
            "Tự động chọn khổ phù hợp (A3 - A0)",
            "A0 Ngang (1189 x 841 mm)",
            "A0 Đứng (841 x 1189 mm)",
            "A1 Ngang (841 x 594 mm)",
            "A1 Đứng (594 x 841 mm)",
            "A2 Ngang (594 x 420 mm)",
            "A2 Đứng (420 x 594 mm)",
            "A3 Ngang (420 x 297 mm)",
            "A3 Đứng (297 x 420 mm)",
            "A4 Ngang (297 x 210 mm)",
            "A4 Đứng (210 x 297 mm)",
        ])
        self.cmb_tt63_pagesize.setToolTip("Chọn khổ giấy chuẩn (A0..A4) hoặc để tự động chọn khổ giấy vừa vặn theo tỷ lệ Điều 15.")

        lbl_nat = QLabel("DT tự nhiên (ha):")
        lbl_nat.setStyleSheet("font-weight: 600; color: #37474f;")
        self.spn_tt63_nat_area = QDoubleSpinBox()
        self.spn_tt63_nat_area.setRange(0.0, 10000000.0)
        self.spn_tt63_nat_area.setDecimals(2)
        self.spn_tt63_nat_area.setValue(0.0)
        self.spn_tt63_nat_area.setToolTip("Nhập tổng diện tích tự nhiên của xã/tỉnh để tính chính xác Tỷ lệ che phủ rừng (%) theo Phụ lục VII & VIII (Để 0 = tính trên tổng diện tích lớp bản đồ).")

        grid63.addWidget(lbl_ps63, 2, 0)
        grid63.addWidget(self.cmb_tt63_pagesize, 2, 1)
        grid63.addWidget(lbl_nat, 2, 2)
        grid63.addWidget(self.spn_tt63_nat_area, 2, 3)
        l_map63.addLayout(grid63)

        self.lbl_tt63_scale_rule = QLabel("<i>Tự động đối chiếu quy mô diện tích theo Điểm a khoản 4 Điều 15 - TT 63/2026...</i>")
        self.lbl_tt63_scale_rule.setStyleSheet("color: #2e7d32; font-size: 8.3pt;")
        l_map63.addWidget(self.lbl_tt63_scale_rule)

        h_opt63 = QHBoxLayout()
        self.chk_tt63_auto_convert = QCheckBox("Tự động tạo lớp _TT63 chuẩn 15 mã nếu lớp nguồn đang dùng mã cũ")
        self.chk_tt63_auto_convert.setChecked(True)
        self.chk_tt63_auto_convert.setObjectName("chk_primary")

        self.chk_tt63_selected_only = QCheckBox("Chỉ biên tập vùng đang chọn")
        self.chk_tt63_selected_only.setObjectName("chk_danger")
        h_opt63.addWidget(self.chk_tt63_auto_convert)
        h_opt63.addStretch()
        h_opt63.addWidget(self.chk_tt63_selected_only)
        l_map63.addLayout(h_opt63)

        layout.addWidget(grp_map63)
        layout.addStretch(1)

        outer.addWidget(self._wrap_in_scroll(w_body), 1)

        # Thanh hành động ghim cố định đáy Tab 4 (luôn hiển thị)
        sticky_bar63, h_s63 = self._create_sticky_action_bar()
        btn_full63 = QPushButton("Chạy Biên tập Bản đồ TT 63/2026 (1-Click)")
        btn_full63.setStyleSheet(BUTTON_HERO_STYLE + " QPushButton { padding: 8px 12px; }")
        btn_full63.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_full63.clicked.connect(self._run_full_bientap_tt63)

        btn_style63 = QPushButton("Chỉ Tô màu 15 Mã")
        btn_style63.setStyleSheet(BUTTON_SECONDARY_STYLE + " QPushButton { padding: 8px 12px; }")
        btn_style63.clicked.connect(self._run_style_tt63_only)

        btn_exp63 = QPushButton("Xuất Excel TT 63 (PL V, VII, VIII)")
        btn_exp63.setStyleSheet(BUTTON_PRIMARY_STYLE + " QPushButton { padding: 8px 12px; }")
        btn_exp63.clicked.connect(self._run_export_tt63_stats)

        h_s63.addWidget(btn_full63, 2)
        h_s63.addWidget(btn_style63, 1)
        h_s63.addWidget(btn_exp63, 1)
        outer.addWidget(sticky_bar63)

    # ==========================================================================
    # TAB 4: TRÍCH LỤC BIẾN ĐỘNG & SƠ ĐỒ VI PHẠM (DÀNH CHO QUẢN LÝ BẢO VỆ RỪNG)
    # ==========================================================================

    def _build_tab4_trichluc(self):
        outer = QVBoxLayout(self.tab4_trichluc)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        w_body = QWidget()
        layout = QVBoxLayout(w_body)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(5)

        # 1. Thanh hướng dẫn 1 dòng gọn gàng
        banner = QFrame()
        banner.setStyleSheet("""
            QFrame {
                background-color: #fbe9e7;
                border: 1px solid #ffab91;
                border-left: 4px solid #d32f2f;
                border-radius: 5px;
                padding: 3px 10px;
            }
        """)
        l_ban = QHBoxLayout(banner)
        l_ban.setContentsMargins(2, 1, 2, 1)
        lbl_ban = QLabel(
            "<span style='font-weight: bold; color: #b71c1c; font-size: 8.6pt;'>⚡ QUY TRÌNH:</span> "
            "<span style='color: #263238; font-size: 8.5pt;'>"
            "<b>(1)</b> Chọn lô trên QGIS ➔ <b>(2)</b> Chỉnh thông số ➔ <b>(3)</b> Bấm nút <b>'TRÍCH LỤC VÙNG ĐANG CHỌN'</b> bên dưới."
            "</span>"
        )
        lbl_ban.setWordWrap(True)
        lbl_ban.setStyleSheet("border: none; background: transparent;")
        l_ban.addWidget(lbl_ban, 1)
        layout.addWidget(banner)

        # ==================== KHUNG 1: LỚP BẢN ĐỒ & THÔNG TIN SƠ ĐỒ ====================
        grp_info = QGroupBox("1. Lớp Bản đồ và Thông tin Sơ đồ")
        grp_info.setStyleSheet("QGroupBox { font-weight: 700; color: #1b5e20; } QGroupBox::title { color: #1b5e20; }")
        l_info = QVBoxLayout(grp_info)
        l_info.setContentsMargins(8, 6, 8, 6)
        l_info.setSpacing(5)

        grid_i = QGridLayout()
        grid_i.setHorizontalSpacing(8)
        grid_i.setVerticalSpacing(5)

        lbl_lyr = QLabel("Lớp rừng vi phạm:")
        lbl_lyr.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_lyr.setFixedWidth(115)
        self.cmb_vv_layer = QComboBox()
        self.cmb_vv_layer.setView(QListView())
        self.cmb_vv_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        btn_re_lyr = QPushButton("🔄 Làm mới")
        btn_re_lyr.setStyleSheet(BUTTON_SECONDARY_STYLE + " QPushButton { padding: 3px 6px; font-size: 8.3pt; }")
        btn_re_lyr.setToolTip("Làm mới danh sách layer trong QGIS")
        btn_re_lyr.setFixedWidth(82)
        btn_re_lyr.clicked.connect(self._refresh_all_layer_combos)

        btn_zoom_sel = QPushButton("Zoom vùng chọn")
        btn_zoom_sel.setStyleSheet(BUTTON_SECONDARY_STYLE + " QPushButton { padding: 3px 8px; font-size: 8.3pt; }")
        btn_zoom_sel.setToolTip("Phóng to màn hình bản đồ QGIS tới các đối tượng đang chọn")
        btn_zoom_sel.clicked.connect(self._zoom_to_selected_violation)

        h_lyr_act = QHBoxLayout()
        h_lyr_act.setSpacing(6)
        h_lyr_act.addWidget(self.cmb_vv_layer, 1)
        h_lyr_act.addWidget(btn_re_lyr)
        h_lyr_act.addWidget(btn_zoom_sel)

        grid_i.addWidget(lbl_lyr, 0, 0)
        grid_i.addLayout(h_lyr_act, 0, 1)

        lbl_t = QLabel("Tiêu đề sơ đồ:")
        lbl_t.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_t.setFixedWidth(115)
        self.txt_vv_title = QLineEdit("SƠ ĐỒ VỊ TRÍ VI PHẠM LÂM NGHIỆP")

        self.cmb_title_templates = QComboBox()
        self.cmb_title_templates.setView(QListView())
        self.cmb_title_templates.setFixedWidth(200)
        self.cmb_title_templates.addItems([
            "Mẫu tiêu đề nhanh...",
            "SƠ ĐỒ VỊ TRÍ VI PHẠM LÂM NGHIỆP",
            "SƠ ĐỒ BIẾN ĐỘNG RỪNG NĂM 2025",
            "SƠ ĐỒ HIỆN TRƯỜNG PHÁ RỪNG TRÁI PHÁP LUẬT",
            "SƠ ĐỒ VÙNG CHÁY RỪNG",
            "SƠ ĐỒ TRÍCH LỤC ĐẤT LÂM NGHIỆP"
        ])
        self.cmb_title_templates.currentIndexChanged.connect(self._on_title_template_changed)

        h_t = QHBoxLayout()
        h_t.setSpacing(6)
        h_t.addWidget(self.txt_vv_title, 1)
        h_t.addWidget(self.cmb_title_templates)

        grid_i.addWidget(lbl_t, 1, 0)
        grid_i.addLayout(h_t, 1, 1)

        lbl_loc = QLabel("Địa điểm:")
        lbl_loc.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_loc.setFixedWidth(115)
        self.txt_vv_location = QLineEdit("")
        self.txt_vv_location.setPlaceholderText("Để trống sẽ tự động quét Lô, Khoảnh, Tiểu khu từ vùng đang chọn...")

        grid_i.addWidget(lbl_loc, 2, 0)
        grid_i.addWidget(self.txt_vv_location, 2, 1)

        l_info.addLayout(grid_i)
        layout.addWidget(grp_info)

        # ==================== KHUNG 2: KHỔ GIẤY, TỶ LỆ & KHUNG VIỀN ====================
        grp_map = QGroupBox("2. Khổ giấy, Tỷ lệ và Khung viền")
        grp_map.setStyleSheet("QGroupBox { font-weight: 700; color: #1b5e20; } QGroupBox::title { color: #1b5e20; }")
        l_map = QVBoxLayout(grp_map)
        l_map.setContentsMargins(8, 6, 8, 6)
        l_map.setSpacing(5)

        grid_m = QGridLayout()
        grid_m.setHorizontalSpacing(10)
        grid_m.setVerticalSpacing(5)

        lbl_pg = QLabel("Khổ giấy:")
        lbl_pg.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_pg.setFixedWidth(68)
        self.cmb_vv_pagesize = QComboBox()
        self.cmb_vv_pagesize.setView(QListView())
        self.cmb_vv_pagesize.addItems(["A4", "A3"])

        lbl_ori = QLabel("Hướng giấy:")
        lbl_ori.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_ori.setFixedWidth(78)
        self.cmb_vv_orientation = QComboBox()
        self.cmb_vv_orientation.setView(QListView())
        self.cmb_vv_orientation.addItems(["Ngang (Landscape)", "Đứng (Portrait)"])

        lbl_sc = QLabel("Tỷ lệ in:")
        lbl_sc.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_sc.setFixedWidth(58)
        self.cmb_vv_scale = QComboBox()
        self.cmb_vv_scale.setView(QListView())
        self.cmb_vv_scale.setEditable(True)
        self.cmb_vv_scale.addItems(["Tự động tối ưu", "200", "500", "1000", "1500", "2000", "2500", "3000", "5000", "6000", "7000", "8000", "10000"])
        self.cmb_vv_scale.setCurrentText("2000")
        self.cmb_vv_scale.setToolTip("Nhập tỷ lệ tự do từ 1:200 đến 1:10,000 (Ví dụ: 200, 500, 1000, 2000, 6000...) hoặc chọn Tự động tối ưu")

        grid_m.addWidget(lbl_pg, 0, 0)
        grid_m.addWidget(self.cmb_vv_pagesize, 0, 1)
        grid_m.addWidget(lbl_ori, 0, 2)
        grid_m.addWidget(self.cmb_vv_orientation, 0, 3)
        grid_m.addWidget(lbl_sc, 0, 4)
        grid_m.addWidget(self.cmb_vv_scale, 0, 5)

        lbl_brd = QLabel("Khung viền:")
        lbl_brd.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_brd.setFixedWidth(68)
        self.cmb_vv_border = QComboBox()
        self.cmb_vv_border.setView(QListView())
        self.cmb_vv_border.addItems([
            "5 dòng kẻ nhỏ (TCVN 11565)",
            "3 dòng kẻ song song",
            "1 dòng kẻ đơn giản"
        ])

        lbl_gr = QLabel("Lưới tọa độ:")
        lbl_gr.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_gr.setFixedWidth(78)
        self.cmb_vv_grid = QComboBox()
        self.cmb_vv_grid.setView(QListView())
        self.cmb_vv_grid.addItems([
            "Dấu chữ thập thưa (Cross)",
            "Lưới tọa độ liền mạch (Solid)",
            "Chỉ vạch chia viền khung (Frame Ticks)",
            "Không vẽ lưới (Khung trơn)"
        ])

        grid_m.addWidget(lbl_brd, 1, 0)
        grid_m.addWidget(self.cmb_vv_border, 1, 1)
        grid_m.addWidget(lbl_gr, 1, 2)
        grid_m.addWidget(self.cmb_vv_grid, 1, 3, 1, 3)

        l_map.addLayout(grid_m)
        layout.addWidget(grp_map)

        # ==================== KHUNG 3: KÝ HIỆU, CHÚ THÍCH & ĐỈNH TỌA ĐỘ ====================
        grp_symbol = QGroupBox("3. Ký hiệu, Chú thích và Đỉnh tọa độ VN-2000")
        grp_symbol.setStyleSheet("QGroupBox { font-weight: 700; color: #4a148c; } QGroupBox::title { color: #4a148c; }")
        l_sym = QVBoxLayout(grp_symbol)
        l_sym.setContentsMargins(8, 6, 8, 6)
        l_sym.setSpacing(5)

        h_chk = QHBoxLayout()
        h_chk.setSpacing(14)

        self.chk_vv_label_info = QCheckBox("Nhãn tổng hợp (Lô_DT_LDLR_MDSD)")
        self.chk_vv_label_info.setChecked(True)
        self.chk_vv_label_info.setObjectName("chk_danger")
        self.chk_vv_label_info.setToolTip("Tự động tạo Text Item riêng theo chiều ngang nối bằng dấu '_' (Ví dụ: 1_1.43ha_TG_MDK) tại lô vi phạm để co kéo, chỉnh sửa độc lập.")

        self.chk_vv_show_north = QCheckBox("Mũi tên Chỉ Bắc (B)")
        self.chk_vv_show_north.setChecked(True)
        self.chk_vv_show_north.setObjectName("chk_primary")

        self.chk_vv_show_mini_legend = QCheckBox("Bảng Ghi chú (Vị trí biến động)")
        self.chk_vv_show_mini_legend.setChecked(True)
        self.chk_vv_show_mini_legend.setObjectName("chk_success")

        h_chk.addWidget(self.chk_vv_label_info)
        h_chk.addWidget(self.chk_vv_show_north)
        h_chk.addWidget(self.chk_vv_show_mini_legend)
        h_chk.addStretch()
        l_sym.addLayout(h_chk)

        h_vtx = QHBoxLayout()
        h_vtx.setSpacing(8)
        self.chk_vv_vertex_table = QCheckBox("Đánh số đỉnh lô vi phạm (1..N) và tạo Bảng tọa độ đỉnh (X, Y)")
        self.chk_vv_vertex_table.setChecked(True)
        self.chk_vv_vertex_table.setObjectName("chk_primary")
        self.chk_vv_vertex_table.setToolTip("Trích xuất các đỉnh lô vi phạm sang lớp Dinh_ViPham (EPSG:9218), đánh số 1..N, chèn Bảng tọa độ STT|X|Y vào Layout và xuất file Bang_ToaDo_Dinh.")

        lbl_vtx_tol = QLabel("Lọc đỉnh sát (m):")
        lbl_vtx_tol.setStyleSheet("color: #37474f; font-weight: 600;")
        self.spn_vv_vertex_tol = QDoubleSpinBox()
        self.spn_vv_vertex_tol.setRange(0.0, 50.0)
        self.spn_vv_vertex_tol.setSingleStep(0.5)
        self.spn_vv_vertex_tol.setDecimals(1)
        self.spn_vv_vertex_tol.setValue(2.0)
        self.spn_vv_vertex_tol.setFixedWidth(68)
        self.spn_vv_vertex_tol.setToolTip("Bỏ qua các đỉnh cách đỉnh liền trước nhỏ hơn ngưỡng mét này để tránh rác đỉnh.")

        h_vtx.addWidget(self.chk_vv_vertex_table)
        h_vtx.addStretch()
        h_vtx.addWidget(lbl_vtx_tol)
        h_vtx.addWidget(self.spn_vv_vertex_tol)
        l_sym.addLayout(h_vtx)

        h_note = QHBoxLayout()
        h_note.setSpacing(8)
        lbl_cn = QLabel("Ghi chú thêm:")
        lbl_cn.setStyleSheet("font-weight: 600; color: #37474f;")
        lbl_cn.setFixedWidth(88)
        self.txt_vv_custom_notes = QLineEdit()
        self.txt_vv_custom_notes.setPlaceholderText("Ví dụ: Đường mòn kiểm lâm, Khe suối cạn, Nhà rẫy, Cọc mốc ranh giới...")
        self.txt_vv_custom_notes.setToolTip("Nhập các mục ghi chú muốn hiển thị thêm trong Bảng Ghi chú, cách nhau bằng dấu phẩy (,)")
        h_note.addWidget(lbl_cn)
        h_note.addWidget(self.txt_vv_custom_notes, 1)
        l_sym.addLayout(h_note)

        layout.addWidget(grp_symbol)
        layout.addStretch(1)

        outer.addWidget(self._wrap_in_scroll(w_body), 1)

        # Thanh hành động ghim cố định phía dưới (luôn hiển thị, KHÔNG BAO GIỜ BỊ ẨN)
        sticky_bar4, h_s4 = self._create_sticky_action_bar()
        btn_run_trichluc = QPushButton("TRÍCH LỤC VÙNG ĐANG CHỌN (SƠ ĐỒ VI PHẠM / BIẾN ĐỘNG)")
        btn_run_trichluc.setStyleSheet(BUTTON_HERO_STYLE + " QPushButton { padding: 8px 14px; }")
        btn_run_trichluc.setMinimumHeight(38)
        btn_run_trichluc.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_run_trichluc.clicked.connect(self._run_trichluc_vipham_layout)
        h_s4.addWidget(btn_run_trichluc, 1)
        outer.addWidget(sticky_bar4)

    # ==========================================================================
    # TAB 5: THỐNG KÊ & THỰC ĐỊA
    # ==========================================================================

    def _build_tab5_export(self):
        self._stat_selected_vals = []
        self._kml_selected_vals = []

        layout = QVBoxLayout(self.tab5_export)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        # ======================================================================
        # KHUNG 1: XUẤT BẢNG TỔNG HỢP DIỆN TÍCH & THUỘC TÍNH
        # ======================================================================
        grp_stat = QGroupBox("1. Xuất Bảng Tổng hợp Diện tích và Thuộc tính (Excel / CSV UTF-8-SIG)")
        grp_stat.setStyleSheet("QGroupBox { font-weight: 700; color: #1b5e20; }")
        l_stat = QVBoxLayout(grp_stat)
        l_stat.setSpacing(8)

        grid_s = QGridLayout()
        grid_s.setHorizontalSpacing(10)
        grid_s.setVerticalSpacing(8)

        # Dòng 0: Chọn lớp nguồn hoặc lấy lớp đang chọn trên QGIS
        lbl_s_lyr = QLabel("Chọn lớp cần xuất:")
        lbl_s_lyr.setFixedWidth(155)
        lbl_s_lyr.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_s.addWidget(lbl_s_lyr, 0, 0)

        h_s_lyr = QHBoxLayout()
        h_s_lyr.setSpacing(8)
        self.cmb_stat_layer = QComboBox()
        self.cmb_stat_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.cmb_stat_layer.currentIndexChanged.connect(self._on_stat_layer_changed)
        h_s_lyr.addWidget(self.cmb_stat_layer, 1)

        btn_s_active = QPushButton("Lấy lớp đang chọn")
        btn_s_active.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_s_active.setToolTip("Chọn nhanh lớp đang bôi chọn trên bảng Các lớp (Layers) bên trái của QGIS")
        btn_s_active.clicked.connect(lambda: self._select_active_qgis_layer(self.cmb_stat_layer))
        h_s_lyr.addWidget(btn_s_active)
        grid_s.addLayout(h_s_lyr, 0, 1)

        # Dòng 1: Bộ lọc đa trường & Chọn nhiều giá trị + Chỉ đối tượng đang chọn
        lbl_s_owner = QLabel("Lọc theo tiêu chí:")
        lbl_s_owner.setFixedWidth(155)
        lbl_s_owner.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_s.addWidget(lbl_s_owner, 1, 0)

        h_owner = QHBoxLayout()
        h_owner.setSpacing(8)
        self.cmb_stat_filter_field = QComboBox()
        self.cmb_stat_filter_field.setFixedWidth(185)
        self.cmb_stat_filter_field.addItem("[Không lọc - Toàn bộ]", "")
        self.cmb_stat_filter_field.currentIndexChanged.connect(self._on_stat_filter_field_changed)
        h_owner.addWidget(self.cmb_stat_filter_field)

        self.btn_stat_filter_vals = QPushButton("[Tất cả giá trị]")
        self.btn_stat_filter_vals.setStyleSheet(BUTTON_SECONDARY_STYLE)
        self.btn_stat_filter_vals.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_stat_filter_vals.setEnabled(False)
        self.btn_stat_filter_vals.setToolTip("Bấm để tích chọn 1 hoặc nhiều Chủ rừng / Tiểu khu / Trạng thái cần xuất")
        self.btn_stat_filter_vals.clicked.connect(self._open_stat_multi_filter_dialog)
        h_owner.addWidget(self.btn_stat_filter_vals, 1)

        self.chk_stat_selected_only = QCheckBox("Chỉ lô đang chọn")
        self.chk_stat_selected_only.setObjectName("chk_danger")
        self.chk_stat_selected_only.setToolTip("Chỉ xuất các đối tượng đang được bôi chọn (Select Features) trên bản đồ QGIS")
        h_owner.addWidget(self.chk_stat_selected_only)
        grid_s.addLayout(h_owner, 1, 1)

        # Dòng 2: Kiểu tổng hợp diện tích
        lbl_s_opt = QLabel("Kiểu xuất bảng:")
        lbl_s_opt.setFixedWidth(155)
        lbl_s_opt.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_s.addWidget(lbl_s_opt, 2, 0)

        grid_opt = QGridLayout()
        grid_opt.setHorizontalSpacing(14)
        grid_opt.setVerticalSpacing(5)

        self.rb_stat_commune = QRadioButton("Tổng hợp theo Trạng thái (LDLR)")
        self.rb_stat_commune.setChecked(True)
        self.rb_stat_tk_kh = QRadioButton("Theo Tiểu khu ➔ Khoảnh ➔ LDLR")
        self.rb_stat_owner = QRadioButton("Tổng hợp theo Chủ rừng / Nhóm ➔ LDLR")
        self.rb_stat_owner_detail = QRadioButton("Chi tiết Chủ rừng ➔ TK ➔ Khoảnh ➔ LDLR")
        self.rb_stat_raw_list = QRadioButton("Danh sách chi tiết từng đối tượng (Đầy đủ các cột thuộc tính)")

        grid_opt.addWidget(self.rb_stat_commune, 0, 0)
        grid_opt.addWidget(self.rb_stat_tk_kh, 0, 1)
        grid_opt.addWidget(self.rb_stat_owner, 1, 0)
        grid_opt.addWidget(self.rb_stat_owner_detail, 1, 1)
        grid_opt.addWidget(self.rb_stat_raw_list, 2, 0, 1, 2)
        grid_s.addLayout(grid_opt, 2, 1)

        l_stat.addLayout(grid_s)

        btn_run_stat = QPushButton("Xuất file Excel / CSV Thống kê Diện tích")
        btn_run_stat.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_run_stat.clicked.connect(self._run_export_statistics)
        l_stat.addWidget(btn_run_stat)

        layout.addWidget(grp_stat)

        # ======================================================================
        # KHUNG 2: XUẤT KML/KMZ ĐI THỰC ĐỊA OFFLINE
        # ======================================================================
        grp_kml = QGroupBox("2. Xuất KML/KMZ đi thực địa offline (Locus Map / Google Earth)")
        grp_kml.setStyleSheet("QGroupBox { font-weight: 700; color: #1b5e20; }")
        l_kml = QVBoxLayout(grp_kml)
        l_kml.setSpacing(8)

        grid_k = QGridLayout()
        grid_k.setHorizontalSpacing(10)
        grid_k.setVerticalSpacing(8)

        # Dòng 0: Chọn lớp nguồn hoặc lấy lớp đang chọn trên QGIS
        lbl_k_lyr = QLabel("Chọn lớp cần xuất:")
        lbl_k_lyr.setFixedWidth(155)
        lbl_k_lyr.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_k.addWidget(lbl_k_lyr, 0, 0)

        h_k_lyr = QHBoxLayout()
        h_k_lyr.setSpacing(8)
        self.cmb_kml_layer = QComboBox()
        self.cmb_kml_layer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.cmb_kml_layer.currentIndexChanged.connect(self._on_kml_layer_changed)
        h_k_lyr.addWidget(self.cmb_kml_layer, 1)

        btn_k_active = QPushButton("Lấy lớp đang chọn")
        btn_k_active.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_k_active.setToolTip("Chọn nhanh lớp đang bôi chọn trên bảng Các lớp (Layers) bên trái của QGIS")
        btn_k_active.clicked.connect(lambda: self._select_active_qgis_layer(self.cmb_kml_layer))
        h_k_lyr.addWidget(btn_k_active)
        grid_k.addLayout(h_k_lyr, 0, 1)

        # Dòng 1: Bộ lọc đa trường & Chọn nhiều giá trị + Chỉ đối tượng đang chọn
        lbl_k_owner = QLabel("Lọc theo tiêu chí:")
        lbl_k_owner.setFixedWidth(155)
        lbl_k_owner.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_k.addWidget(lbl_k_owner, 1, 0)

        h_kml_owner = QHBoxLayout()
        h_kml_owner.setSpacing(8)
        self.cmb_kml_filter_field = QComboBox()
        self.cmb_kml_filter_field.setFixedWidth(185)
        self.cmb_kml_filter_field.addItem("[Không lọc - Toàn bộ]", "")
        self.cmb_kml_filter_field.currentIndexChanged.connect(self._on_kml_filter_field_changed)
        h_kml_owner.addWidget(self.cmb_kml_filter_field)

        self.btn_kml_filter_vals = QPushButton("[Tất cả giá trị]")
        self.btn_kml_filter_vals.setStyleSheet(BUTTON_SECONDARY_STYLE)
        self.btn_kml_filter_vals.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_kml_filter_vals.setEnabled(False)
        self.btn_kml_filter_vals.setToolTip("Bấm để tích chọn 1 hoặc nhiều Chủ rừng / Tiểu khu / Trạng thái cần xuất")
        self.btn_kml_filter_vals.clicked.connect(self._open_kml_multi_filter_dialog)
        h_kml_owner.addWidget(self.btn_kml_filter_vals, 1)

        self.chk_kml_selected_only = QCheckBox("Chỉ lô đang chọn")
        self.chk_kml_selected_only.setObjectName("chk_danger")
        self.chk_kml_selected_only.setToolTip("Chỉ xuất các đối tượng đang được bôi chọn (Select Features) trên bản đồ QGIS")
        h_kml_owner.addWidget(self.chk_kml_selected_only)
        grid_k.addLayout(h_kml_owner, 1, 1)

        # Dòng 2: Kiểu hiển thị & Màu sắc KML
        lbl_k_mode = QLabel("Kiểu hiển thị và Màu:")
        lbl_k_mode.setFixedWidth(155)
        lbl_k_mode.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_k.addWidget(lbl_k_mode, 2, 0)

        h_kml_modes = QHBoxLayout()
        h_kml_modes.setSpacing(14)
        self.rb_kml_semi = QRadioButton("Màu bán trong suốt (xuyên ảnh vệ tinh)")
        self.rb_kml_semi.setChecked(True)
        self.rb_kml_outline = QRadioButton("Trong suốt chỉ bo viền (soi nét vệ tinh)")
        self.rb_kml_opaque = QRadioButton("Màu đặc (Opaque)")
        h_kml_modes.addWidget(self.rb_kml_semi)
        h_kml_modes.addWidget(self.rb_kml_outline)
        h_kml_modes.addWidget(self.rb_kml_opaque)
        h_kml_modes.addStretch()
        grid_k.addLayout(h_kml_modes, 2, 1)

        # Dòng 3: Tùy chọn đường viền & Tên chủ rừng trong nhãn
        lbl_k_opt = QLabel("Tùy chọn hiển thị:")
        lbl_k_opt.setFixedWidth(155)
        lbl_k_opt.setStyleSheet("font-weight: 600; color: #37474f;")
        grid_k.addWidget(lbl_k_opt, 3, 0)

        h_kml_extra = QHBoxLayout()
        h_kml_extra.setSpacing(12)

        lbl_line_col = QLabel("Màu viền:")
        lbl_line_col.setStyleSheet("color: #455a64; font-size: 9pt;")
        self.cmb_kml_line_color = QComboBox()
        self.cmb_kml_line_color.addItems([
            "Màu theo trạng thái LDLR",
            "Viền Đỏ rực (Dễ nhận diện)",
            "Viền Vàng chanh (Cực nét nền vệ tinh tối)",
            "Viền Xanh lam sáng"
        ])
        h_kml_extra.addWidget(lbl_line_col)
        h_kml_extra.addWidget(self.cmb_kml_line_color)

        self.chk_kml_include_owner = QCheckBox("Kèm tên Chủ rừng trong nhãn lô và thông tin")
        self.chk_kml_include_owner.setChecked(True)
        self.chk_kml_include_owner.setObjectName("chk_success")
        h_kml_extra.addWidget(self.chk_kml_include_owner)
        h_kml_extra.addStretch()
        grid_k.addLayout(h_kml_extra, 3, 1)

        l_kml.addLayout(grid_k)

        # 2 Nút xuất KMZ / KML
        h_kml_btns = QHBoxLayout()
        h_kml_btns.setSpacing(10)
        btn_exp_kmz = QPushButton("📍 Xuất file KMZ (Khuyên dùng cho Locus Map trên điện thoại)")
        btn_exp_kmz.setStyleSheet(BUTTON_ACCENT_STYLE)
        btn_exp_kmz.clicked.connect(lambda: self._run_export_kml_kmz(is_kmz=True))
        h_kml_btns.addWidget(btn_exp_kmz, 1)

        btn_exp_kml = QPushButton("🌍 Xuất file KML (Google Earth)")
        btn_exp_kml.setStyleSheet(BUTTON_SECONDARY_STYLE)
        btn_exp_kml.clicked.connect(lambda: self._run_export_kml_kmz(is_kmz=False))
        h_kml_btns.addWidget(btn_exp_kml, 1)
        l_kml.addLayout(h_kml_btns)

        layout.addWidget(grp_kml)
        layout.addStretch()

    # ==========================================================================
    # TAB 6: HƯỚNG DẪN & BẢN QUYỀN
    # ==========================================================================

    def _build_tab6_help(self):
        layout = QVBoxLayout(self.tab6_help)
        layout.setContentsMargins(14, 14, 14, 14)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setStyleSheet("""
            QTextBrowser {
                background-color: #ffffff;
                border: 1px solid #c8e6c9;
                border-radius: 8px;
                padding: 12px;
                font-family: Segoe UI, Arial, sans-serif;
            }
        """)
        html_help = """
        <div style="font-family: Segoe UI, Arial, sans-serif; line-height: 1.55; color: #263238; font-size: 9pt;">
          <div style="border-bottom: 2px solid #2e7d32; padding-bottom: 8px; margin-bottom: 12px;">
            <h2 style="color: #1b5e20; margin: 0; font-size: 13pt;">CẨM NANG HƯỚNG DẪN SỬ DỤNG CHUẨN QUỐC GIA</h2>
            <div style="color: #546e7a; font-size: 8.8pt; margin-top: 3px;">
              Hệ thống Biên tập Bản đồ Lâm nghiệp Khép kín theo <b>Thông tư 16/2025/TT-BNNMT</b>, Tiêu chuẩn Quốc gia <b>TCVN 11565:2016</b> và <b>Thông tư 16/2023/TT-BNNPTNT</b>.
            </div>
          </div>

          <!-- MỤC 1: TAB 1 -->
          <div style="background-color: #f1f8e9; border: 1px solid #c8e6c9; border-left: 5px solid #2e7d32; padding: 10px 14px; border-radius: 6px; margin-bottom: 10px;">
            <b style="color: #1b5e20; font-size: 10pt;">1. TAB 1: CHUẨN HÓA DỮ LIỆU ĐẦU VÀO</b>
            <ul style="margin: 5px 0 0 0; padding-left: 18px;">
              <li><b>Chuyển đổi sang GeoPackage (VN-2000 Múi 3°):</b> Chuyển đổi đơn lẻ hoặc hàng loạt cả thư mục MapInfo (<code>.tab</code>) / Shapefile (<code>.shp</code>) sang GeoPackage (<code>.gpkg</code>) chuẩn kinh tuyến trục VN-2000 toàn quốc (tự nhận diện tọa độ mét VN-2000 để không làm lệch vị trí).</li>
              <li style="margin-top: 4px;"><b>Chuyển đổi Font chữ thuộc tính sang Unicode:</b> Tự động chuyển mã cũ TCVN3 (<code>.VnTime</code>), VNI-Windows sang Unicode dựng sẵn chuẩn tiếng Việt.</li>
            </ul>
          </div>

          <!-- MỤC 2: TAB 2 -->
          <div style="background-color: #ffffff; border: 1px solid #c8e6c9; border-left: 5px solid #2e7d32; padding: 10px 14px; border-radius: 6px; margin-bottom: 10px;">
            <b style="color: #1b5e20; font-size: 10pt;">2. TAB 2: SỬA LỖI TOPOLOGY VÀ LÀM SẠCH THUỘC TÍNH</b>
            <ul style="margin: 5px 0 0 0; padding-left: 18px;">
              <li><b>Quét và Sửa lỗi Hình học 11 nhóm (Spatial Index, không giới hạn 300 lô):</b> Gồm 3 tab con: <i>Quét &amp; Sửa tự động</i> (hình học không hợp lệ, chồng đè đa chiến lược &amp; gộp chồng nặng cùng chủ, khoảng hở theo diện tích &amp; độ hẹp, thiếu nút cạnh chung, chồng đỉnh/đỉnh thẳng hàng bảo toàn nút chung, lô nhỏ, vùng hình kim Sliver, trùng lặp, đa phần, lỗ thủng nội tại, lỗi thuộc tính TT16/TT63), <i>Sửa thủ công (Ctrl+Z)</i> và <i>Quét hàng loạt &amp; Xuất Excel/CSV</i>.</li>
              <li style="margin-top: 4px;"><b>Làm sạch thuộc tính (Xóa khoảng trắng):</b> Cắt khoảng trắng thừa, chuẩn hóa cột diện tích <code>dtich</code>, <b>giữ nguyên chữ hoa/thường mã <code>ldlr</code></b> để đồng bộ 2 chiều với phần mềm FRMS.</li>
              <li style="margin-top: 4px;"><b>Đánh lại số hiệu Lô rừng (Auto Renumber):</b> Đánh số lô 1, 2, 3... theo từng Khoảnh từ Bắc xuống Nam, Tây sang Đông.</li>
            </ul>
          </div>

          <!-- MỤC 3: TAB 3 -->
          <div style="background-color: #f1f8e9; border: 1px solid #c8e6c9; border-left: 5px solid #2e7d32; padding: 10px 14px; border-radius: 6px; margin-bottom: 10px;">
            <b style="color: #1b5e20; font-size: 10pt;">3. TAB 3: BIÊN TẬP BẢN ĐỒ VÀ TRÍCH LỤC ĐA VÙNG</b>
            <ul style="margin: 5px 0 0 0; padding-left: 18px;">
              <li><b>Tự động đề xuất Tỷ lệ in theo quy mô xã:</b> Khi chọn lớp rừng nguồn, hệ thống tự đo kích thước thực tế để gợi ý tỷ lệ chuẩn (<code>1:5,000</code>, <code>1:10,000</code>, <code>1:15,000</code>, <code>1:20,000</code>, <code>1:25,000</code>...).</li>
              <li style="margin-top: 4px;"><b>Sắp xếp lớp chuẩn 11565 và Ẩn lớp dư (gom nhóm):</b> Xếp 5 mức chuẩn từ trên xuống dưới, <b>bảo toàn 100% mọi lớp Hiện trạng rừng</b> (<code>_runght*</code>, <code>hientrang</code>, hoặc có trường <code>ldlr</code>), gom lớp phụ vào nhóm ẩn cuối danh sách, tuyệt đối không xóa lớp.</li>
              <li style="margin-top: 4px;"><b>Tô màu 100% LDLR chuẩn TT16 &amp; TCVN 11565:</b> Đầy đủ 55 mã Thông tư 16 (gồm Rừng nguyên sinh <code>NS</code>, <code>NSD</code>, <code>NSN</code>) và 133 mã chi tiết; <code>DTTS/DT2</code> nền Trắng <code>RGB(255,255,255)</code> + hoa văn tam giác xanh <code>RGB(0,96,0)</code>; <code>HG</code> hồng tím phấn; <code>TN</code> xanh lam phấn; <code>TG</code> cam phấn nhẹ.</li>
              <li style="margin-top: 4px;"><b>Biên tập Bản đồ (1-Click) &amp; Print Layout chuẩn:</b>
                <br/>- Hợp nhất ranh giới xã (<code>_bo</code>, <code>_rghcl</code>, <code>_rg</code>, <code>_cnl</code>) và lớp rừng, nới lề thoáng (22%–46%) để bản đồ luôn nằm lọt thỏm bên trong, chừa đủ 3 góc trống đặt Chú dẫn, Khung ký tên và Mũi tên Bắc.
                <br/>- Khung 5 dòng kẻ đồng tâm được gom thành <b>1 mục duy nhất</b> (<code>Khung_5_Duong_Ke</code>), số tọa độ 2 cạnh trái/phải xoay dọc gọn đẹp không đè khung, tiêu đề 2 cấp Tỉnh – Xã theo Thông tư 16/2025.
              </li>
              <li style="margin-top: 4px;"><b>Trích lục và Tập bản đồ Đa vùng (Nhiều vùng / Khung di động):</b>
                <br/>- Hỗ trợ 4 cách tạo vùng linh hoạt: <i>Gom cụm tự động (1..20 vùng)</i>, <i>Tự vẽ khung trên QGIS</i>, <i>Thêm từ Lô đang chọn</i>, <i>Theo Tiểu khu</i>.
                <br/>- Tự động đề xuất <b>Khổ giấy riêng</b> (<code>A1/A2/A3/A4 Ngang/Dọc</code>) và <b>Tỷ lệ riêng</b> cho từng dòng; bấm nút <b>🚀 Tạo Layout</b> để tạo và mở ngay Layout độc lập cho vùng đó chỉ trong 1 giây.
                <br/>- Chế độ <b>Khung di động</b>: Cho phép tạo 1 khung chuẩn rồi nhấn phím <code>C</code> trong Layout Designer để kéo lia sang bất kỳ khu vực nào cần in trích lục.
              </li>
            </ul>
          </div>

          <!-- MỤC 4: TAB 4 -->
          <div style="background-color: #fffde7; border: 1px solid #fbc02d; border-left: 5px solid #f9a825; padding: 10px 14px; border-radius: 6px; margin-bottom: 10px;">
            <b style="color: #5d4037; font-size: 10pt;">4. TAB 4: TRÍCH LỤC SƠ ĐỒ VI PHẠM VÀ BIẾN ĐỘNG RỪNG</b>
            <ul style="margin: 5px 0 0 0; padding-left: 18px;">
              <li><b>Trích xuất 1-Click vùng đang chọn:</b> Quét chọn các lô vi phạm trên bản đồ QGIS &rarr; bấm nút <b>TRÍCH LỤC VÙNG ĐANG CHỌN</b> để dựng ngay Sơ đồ vị trí vi phạm/biến động tối giản, rõ nét.</li>
              <li style="margin-top: 4px;"><b>Tự động quét địa điểm &amp; Nhãn phân số ngang:</b> Để trống ô Địa điểm để plugin tự động lấy Lô, Khoảnh, Tiểu khu từ các đối tượng đang chọn; sinh nhãn ngang <code>Lô_DT_LDLR_MDSD</code>, bảng ghi chú thực địa tùy biến và khung 5 dòng kẻ chuẩn.</li>
            </ul>
          </div>

          <!-- MỤC 5: TAB 5 -->
          <div style="background-color: #ffffff; border: 1px solid #c8e6c9; border-left: 5px solid #2e7d32; padding: 10px 14px; border-radius: 6px; margin-bottom: 10px;">
            <b style="color: #1b5e20; font-size: 10pt;">5. TAB 5: THỐNG KÊ THỰC ĐỊA (EXCEL / KML / KMZ)</b>
            <ul style="margin: 5px 0 0 0; padding-left: 18px;">
              <li><b>Thống kê Diện tích:</b> Tổng hợp theo 3 loại rừng, trạng thái LDLR, Tiểu khu/Khoảnh và Chủ rừng; xuất CSV/Excel mã <code>UTF-8-SIG</code> không lỗi font.</li>
              <li style="margin-top: 4px;"><b>Xuất KML / KMZ tuần tra:</b> Nạp trực tiếp vào Locus Map, Avenza Maps, Google Earth trên điện thoại phục vụ kiểm tra thực địa offline.</li>
            </ul>
          </div>

          <!-- MỤC 6: THÔNG TIN HỆ THỐNG & BẢN QUYỀN -->
          <div style="background-color: #f1f8e9; border: 1px solid #c8e6c9; border-left: 5px solid #1b5e20; padding: 10px 14px; border-radius: 6px;">
            <b style="color: #1b5e20; font-size: 10pt;">6. THÔNG TIN HỆ THỐNG VÀ BẢN QUYỀN</b><br/>
            <div style="font-size: 9pt; margin-top: 4px; line-height: 1.55;">
              <b>Bản quyền phần mềm:</b> © <b>Y Thái Niê</b> | Email: <a href="mailto:ythainie.mt09@gmail.com" style="color: #1b5e20; text-decoration: none; font-weight: bold;">ythainie.mt09@gmail.com</a><br/>
              <b>Phiên bản:</b> Thai Mapper Plugin v3.5.0 Professional<br/>
              <b>Tương thích:</b> QGIS 3.28, 3.34, 3.40, 3.44+ LTR (Python 3 / PyQt5 &amp; PyQt6)
            </div>
          </div>
        </div>
        """
        browser.setHtml(html_help)
        layout.addWidget(browser)

    # ==========================================================================
    # CÁC HÀM XỬ LÝ SỰ KIỆN & TÁC VỤ
    # ==========================================================================

    def _refresh_all_layer_combos(self):
        """
        Làm mới danh sách layer trong toàn bộ combobox theo chuẩn 'Tự động chọn sẵn, vẫn cho phép sửa':
        - Tab 1 (Chuyển GPKG & Đổi Font): Nạp tất cả các lớp Vector (Điểm, Đường, Vùng).
        - Tab 2, Tab 3, Tab 4, Tab 5: Chỉ nạp các lớp Polygon.
        - Tất cả đều tự động ưu tiên chọn sẵn lớp _runght nếu có.
        """
        all_layers = list(QgsProject.instance().mapLayers().values())
        vector_layers = [lyr for lyr in all_layers if isinstance(lyr, QgsVectorLayer) and lyr.isValid()]
        polygon_layers = [lyr for lyr in vector_layers if lyr.geometryType() == 2]

        # 1. Combos nhận tất cả Vector (Tab 1: Chuyển GPKG, Đổi Font chữ, Làm sạch thuộc tính)
        tab1_combos = [self.cmb_conv_layer, self.cmb_font_layer, self.cmb_clean_layer]
        for c in tab1_combos:
            c.clear()
        priority_idx_vec = 0
        for i, lyr in enumerate(vector_layers):
            for c in tab1_combos:
                c.addItem(f"{lyr.name()}", lyr.id())
            if '_runght' in lyr.name().lower() or 'dbr' in lyr.name().lower():
                priority_idx_vec = i

        if vector_layers:
            for c in tab1_combos:
                c.setCurrentIndex(priority_idx_vec)

        # 2. Combos chỉ nhận lớp Polygon (Tab 2, Tab 3, Tab TT63, Tab 4)
        poly_combos = [
            self.cmb_topo_layer,
            self.cmb_xa_layer,
            self.cmb_tt63_layer,
            self.cmb_vv_layer,
        ]
        for c in poly_combos:
            if hasattr(self, c.objectName()) or c is not None:
                c.clear()
        priority_idx_poly = 0
        for i, lyr in enumerate(polygon_layers):
            for c in poly_combos:
                c.addItem(f"{lyr.name()}", lyr.id())
            if '_runght' in lyr.name().lower() or 'dbr' in lyr.name().lower():
                priority_idx_poly = i

        if polygon_layers:
            for c in poly_combos:
                c.setCurrentIndex(priority_idx_poly)
            # Tự động gợi ý tên xã theo lớp rừng đang chọn
            self._on_xa_layer_changed()
            self._on_tt63_layer_changed()
            self._on_topo_layer_changed()

        if hasattr(self, 'lst_batch_topo_layers'):
            self.lst_batch_topo_layers.clear()
            for lyr in polygon_layers:
                item = QListWidgetItem(lyr.name())
                item.setData(Qt.ItemDataRole.UserRole, lyr.id())
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                self.lst_batch_topo_layers.addItem(item)

        # 3. Combos Tab 5 (Cho phép xuất BẤT KỲ lớp Vector nào + Tùy chọn Lớp đang chọn trên QGIS)
        tab5_combos = [self.cmb_stat_layer, self.cmb_kml_layer]
        act_lyr = self.iface.activeLayer() if self.iface else None
        has_act_vec = isinstance(act_lyr, QgsVectorLayer) and act_lyr.isValid()
        for c in tab5_combos:
            c.blockSignals(True)
            c.clear()
            c.addItem("★ [Lớp đang chọn trên bảng Layers QGIS]", "__ACTIVE_LAYER__")
            for lyr in vector_layers:
                c.addItem(f"{lyr.name()}", lyr.id())

        default_tab5_idx = 0
        if vector_layers:
            # Ưu tiên lớp đang active nếu có, hoặc lớp _runght
            if has_act_vec:
                for i, lyr in enumerate(vector_layers):
                    if lyr.id() == act_lyr.id():
                        default_tab5_idx = i + 1
                        break
            else:
                default_tab5_idx = priority_idx_vec + 1
        for c in tab5_combos:
            c.setCurrentIndex(default_tab5_idx)
            c.blockSignals(False)
        self._on_stat_layer_changed()
        self._on_kml_layer_changed()

    def _on_xa_layer_changed(self):
        """Khi cmb_xa_layer thay đổi, tự động gợi ý điền Tên xã (self.txt_xa) từ tên lớp."""
        if not hasattr(self, 'cmb_xa_layer') or not hasattr(self, 'txt_xa'):
            return
        lyr = self._get_layer_by_combo(self.cmb_xa_layer)
        if lyr:
            name = lyr.name().strip()
            # Cắt bỏ các hậu tố phổ biến trong dữ liệu lâm nghiệp
            for sfx in ['_runght', '_dbr', '_hientrang', '_htr', 'runght', 'dbr']:
                if name.lower().endswith(sfx):
                    name = name[:len(name) - len(sfx)]
                    break
            # Cắt bỏ tiền tố nếu có
            if name.lower().startswith('dbr_') or name.lower().startswith('htr_'):
                name = name[4:]
            # Tách chữ dính kiểu CamelCase (Ví dụ: EaKar -> Ea Kar, HoaSon -> Hoa Son)
            import re
            name = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', name)
            clean_name = name.replace('_', ' ').replace('-', ' ').strip().upper()
            if clean_name:
                self.txt_xa.setText(clean_name)

            try:
                lyr.selectionChanged.connect(self._update_selected_hint)
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            self._update_selected_hint()
            self._suggest_xa_scale()

    def _suggest_xa_scale(self):
        """Tự động đề xuất tỷ lệ in chuẩn ở Tab 3 dựa trên kích thước thực địa của xã / vùng chọn."""
        if not hasattr(self, 'cmb_xa_layer') or not hasattr(self, 'cmb_scale'):
            return
        lyr = self._get_layer_by_combo(self.cmb_xa_layer)
        if not lyr or not lyr.isValid():
            return
        use_sel = hasattr(self, 'chk_selected_only') and self.chk_selected_only.isChecked() and lyr.selectedFeatureCount() > 0
        ext = lyr.boundingBoxOfSelected() if use_sel else lyr.extent()
        if not use_sel:
            for p_lyr in QgsProject.instance().mapLayers().values():
                if not p_lyr or not p_lyr.isValid():
                    continue
                ln = p_lyr.name().lower()
                if ln.endswith('_bo') or '_bo_' in ln or ln.endswith('_rghcl'):
                    b_ext = p_lyr.extent()
                    if not b_ext.isEmpty():
                        ext.combineExtentWith(b_ext)

        if ext.isEmpty():
            return
        max_span = max(ext.width(), ext.height())
        if max_span <= 1500.0:
            rec = "1 : 2,000"
        elif max_span <= 3800.0:
            rec = "1 : 5,000"
        elif max_span <= 8500.0:
            rec = "1 : 10,000"
        elif max_span <= 11500.0:
            rec = "1 : 15,000"
        elif max_span <= 14500.0:
            rec = "1 : 20,000"
        elif max_span <= 24000.0:
            rec = "1 : 25,000"
        else:
            rec = "1 : 50,000"
        idx = self.cmb_scale.findText(rec)
        if idx >= 0:
            self.cmb_scale.setCurrentIndex(idx)

    def _select_active_qgis_layer(self, combo):
        """Chọn nhanh lớp đang bôi chọn trên bảng Layers của QGIS vào ComboBox."""
        act_lyr = self.iface.activeLayer() if self.iface else None
        if not act_lyr or not isinstance(act_lyr, QgsVectorLayer) or not act_lyr.isValid():
            QMessageBox.information(
                self,
                "Thông báo",
                "Hiện chưa có lớp Vector hợp lệ nào đang được chọn trên bảng Các lớp (Layers) bên trái của QGIS!",
            )
            return
        idx = combo.findData(act_lyr.id())
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.addItem(act_lyr.name(), act_lyr.id())
            combo.setCurrentIndex(combo.count() - 1)
        self.lbl_status.setText(f"<span style='color:#2e7d32; font-weight:bold;'>✓</span> Đã lấy lớp đang chọn: '{act_lyr.name()}'")

    def _populate_tab5_filter_fields(self, layer_combo, field_combo, val_btn, is_stat=True):
        """Nạp danh sách các cột lọc của lớp được chọn vào ComboBox trường lọc."""
        if is_stat:
            self._stat_selected_vals = []
        else:
            self._kml_selected_vals = []
        lyr = self._get_layer_by_combo(layer_combo)
        field_combo.blockSignals(True)
        field_combo.clear()
        field_combo.addItem("[Không lọc - Toàn bộ]", "")
        if lyr and lyr.isValid():
            for fn, label in get_layer_filterable_fields(lyr):
                field_combo.addItem(label, fn)
            sel_cnt = lyr.selectedFeatureCount()
            chk = self.chk_stat_selected_only if is_stat else self.chk_kml_selected_only
            chk.setText(f"Chỉ đang chọn ({sel_cnt})" if sel_cnt > 0 else "Chỉ lô đang chọn")
        field_combo.blockSignals(False)
        val_btn.setText("[Tất cả giá trị]")
        val_btn.setEnabled(False)

    def _on_stat_layer_changed(self):
        """Khi cmb_stat_layer thay đổi, nạp danh sách các cột có thể lọc."""
        if not hasattr(self, 'cmb_stat_filter_field') or not hasattr(self, 'cmb_stat_layer'):
            return
        self._populate_tab5_filter_fields(self.cmb_stat_layer, self.cmb_stat_filter_field, self.btn_stat_filter_vals, is_stat=True)

    def _on_kml_layer_changed(self):
        """Khi cmb_kml_layer thay đổi, nạp danh sách các cột có thể lọc."""
        if not hasattr(self, 'cmb_kml_filter_field') or not hasattr(self, 'cmb_kml_layer'):
            return
        self._populate_tab5_filter_fields(self.cmb_kml_layer, self.cmb_kml_filter_field, self.btn_kml_filter_vals, is_stat=False)

    def _on_stat_filter_field_changed(self):
        self._stat_selected_vals = []
        fld = self.cmb_stat_filter_field.currentData()
        self.btn_stat_filter_vals.setEnabled(bool(fld))
        self.btn_stat_filter_vals.setText("Bấm chọn giá trị lọc..." if fld else "[Tất cả giá trị]")

    def _on_kml_filter_field_changed(self):
        self._kml_selected_vals = []
        fld = self.cmb_kml_filter_field.currentData()
        self.btn_kml_filter_vals.setEnabled(bool(fld))
        self.btn_kml_filter_vals.setText("Bấm chọn giá trị lọc..." if fld else "[Tất cả giá trị]")

    def _update_multi_filter_btn_text(self, btn, vals):
        if not vals:
            btn.setText("[Tất cả giá trị]")
        elif len(vals) == 1:
            btn.setText(f"✓ {vals[0]}")
        else:
            preview = ", ".join(vals[:2])
            extra = f" (+{len(vals) - 2})" if len(vals) > 2 else ""
            btn.setText(f"✓ Đã chọn {len(vals)} mục: {preview}{extra}")

    def _open_stat_multi_filter_dialog(self):
        lyr = self._get_layer_by_combo(self.cmb_stat_layer)
        fld = self.cmb_stat_filter_field.currentData()
        if not lyr or not fld:
            return
        val_counts = get_field_unique_values(lyr, fld)
        if not val_counts:
            QMessageBox.information(self, "Thông báo", f"Trường '{fld}' không có giá trị dữ liệu nào để lọc!")
            return
        dlg = MultiValueFilterDialog(self, self.cmb_stat_filter_field.currentText(), val_counts, self._stat_selected_vals)
        if dlg.exec():
            self._stat_selected_vals = dlg.selected_values()
            self._update_multi_filter_btn_text(self.btn_stat_filter_vals, self._stat_selected_vals)

    def _open_kml_multi_filter_dialog(self):
        lyr = self._get_layer_by_combo(self.cmb_kml_layer)
        fld = self.cmb_kml_filter_field.currentData()
        if not lyr or not fld:
            return
        val_counts = get_field_unique_values(lyr, fld)
        if not val_counts:
            QMessageBox.information(self, "Thông báo", f"Trường '{fld}' không có giá trị dữ liệu nào để lọc!")
            return
        dlg = MultiValueFilterDialog(self, self.cmb_kml_filter_field.currentText(), val_counts, self._kml_selected_vals)
        if dlg.exec():
            self._kml_selected_vals = dlg.selected_values()
            self._update_multi_filter_btn_text(self.btn_kml_filter_vals, self._kml_selected_vals)

    def _get_layer_by_combo(self, combo):
        lid = combo.currentData()
        if lid == "__ACTIVE_LAYER__":
            act = self.iface.activeLayer() if self.iface else None
            return act if (isinstance(act, QgsVectorLayer) and act.isValid()) else None
        if lid:
            return QgsProject.instance().mapLayer(lid)
        return None

    # --- TAB 1 EVENTS ---
    def _browse_input_vector_file(self):
        fpath, _ = QFileDialog.getOpenFileName(self, "Chọn tệp bản đồ (.tab / .shp)", "", "Vector files (*.tab *.shp *.gpkg)")
        if fpath:
            base = os.path.splitext(os.path.basename(fpath))[0]
            lyr = QgsVectorLayer(fpath, base, "ogr")
            if lyr.isValid():
                QgsProject.instance().addMapLayer(lyr)
                self._refresh_all_layer_combos()
                # Chọn layer vừa thêm
                idx = self.cmb_conv_layer.findText(base)
                if idx >= 0:
                    self.cmb_conv_layer.setCurrentIndex(idx)

    def _on_province_changed(self, idx):
        """Cập nhật thông tin kinh tuyến trục và CRS khi người dùng đổi tỉnh."""
        info = get_province_info(idx)
        epsg_info = f" (Mã {info['epsg']})" if info.get('epsg') else ""
        self.lbl_cm_info.setText(
            f"<b>Hệ tọa độ chuẩn hóa:</b> VN-2000 {info['name']} múi 3° (KTT: {info['cm_str']}{epsg_info})"
        )

    def _run_convert_to_gpkg(self):
        lyr = self._get_layer_by_combo(self.cmb_conv_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn một lớp vector hợp lệ!")
            return
        
        target_crs = get_province_crs(self.cmb_province.currentIndex())
        info = get_province_info(self.cmb_province.currentIndex())
        
        # 1. Xác định thư mục và tên file gợi ý mặc định
        src_path = lyr.source().split("|")[0]
        if os.path.exists(src_path):
            default_dir = os.path.dirname(src_path)
            base_name = os.path.splitext(os.path.basename(src_path))[0]
        else:
            proj_path = QgsProject.instance().fileName()
            default_dir = os.path.dirname(proj_path) if proj_path else os.path.expanduser("~")
            base_name = lyr.name()
        
        suffix = f"vn2000_{info.get('epsg', '3deg')}" if info.get('epsg') else "vn2000"
        default_file = os.path.join(default_dir, f"{base_name}_{suffix}.gpkg")

        # 2. Hộp thoại cho người dùng chủ động chọn nơi lưu file GeoPackage (.gpkg)
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Chọn nơi lưu file GeoPackage (.gpkg) chuẩn hóa",
            default_file,
            "GeoPackage (*.gpkg);;Tất cả các tệp (*.*)"
        )
        if not save_path:
            # Người dùng bấm Hủy / Cancel
            return
        
        if not save_path.lower().endswith(".gpkg"):
            save_path += ".gpkg"

        # 3. Tiến hành chuyển đổi
        self.lbl_status.setText(f"⏳ Đang chuyển đổi định dạng sang GeoPackage VN-2000 {info['name']} (KTT {info['cm_str']})...")
        QApplication.processEvents()
        
        ok, msg, res_layer = convert_to_gpkg(lyr, target_crs=target_crs, output_gpkg_path=save_path)
        if ok and res_layer:
            QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText(f"<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã lưu GeoPackage: {os.path.basename(save_path)}")
            QMessageBox.information(
                self,
                "Thành công",
                f"{msg}\n\n📁 Nơi lưu file GeoPackage:\n{save_path}"
            )
        else:
            self.lbl_status.setText("<span style='color: #c62828; font-weight: bold;'>✕</span> Lỗi chuyển đổi GeoPackage!")
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_convert_font_encoding(self):
        lyr = self._get_layer_by_combo(self.cmb_font_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn một lớp vector!")
            return
        src_enc = "TCVN3" if self.rb_tcvn3.isChecked() else "VNI"
        self.lbl_status.setText(f"⏳ Đang chuyển đổi mã Font {src_enc} sang Unicode...")
        QApplication.processEvents()
        ok, msg, res_layer = convert_layer_encoding(lyr, src_encoding=src_enc)
        if ok and res_layer:
            QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đổi Font Unicode thành công!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _open_batch_convert_dialog(self):
        """Mở hộp thoại chuyển đổi hàng loạt cả thư mục (.tab/.shp -> .gpkg)."""
        dlg = BatchConvertGpkgDialog(self, default_province_idx=self.cmb_province.currentIndex())
        dlg.exec()
        self._refresh_all_layer_combos()

    def _run_clean_attributes(self):
        """Làm sạch dữ liệu thuộc tính: Cắt khoảng trắng thừa (strip), giữ nguyên case LDLR, chuẩn hóa diện tích dtich."""
        lyr = self._get_layer_by_combo(self.cmb_clean_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn một lớp vector để làm sạch thuộc tính!")
            return

        create_new = self.chk_clean_create_new.isChecked()
        mode_text = "tạo tệp GeoPackage sạch mới (_clean)" if create_new else "cập nhật trực tiếp lên lớp hiện tại"

        confirm = QMessageBox.question(
            self,
            "Xác nhận làm sạch thuộc tính",
            f"Bạn có chắc chắn muốn làm sạch thuộc tính cho lớp '{lyr.name()}' ({mode_text})?\n\n"
            f"• Xóa khoảng trắng thừa (strip) trên toàn bộ các cột dạng chuỗi.\n"
            f"• Tuyệt đối GIỮ NGUYÊN chữ hoa/thường của cột mã LDLR (ví dụ: 'txk', 'TXK', 'ns' để đồng bộ FRMS).\n"
            f"• Chuẩn hóa cột diện tích 'dtich' về số thực (Double, 2 số thập phân), tự động tính từ diện tích hình học nếu ô rỗng hoặc <= 0.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        self.lbl_status.setText(f"⏳ Đang làm sạch thuộc tính cho lớp '{lyr.name()}'...")
        QApplication.processEvents()

        ok, msg, res_layer = clean_layer_attributes(lyr, create_new_layer=create_new)
        if ok:
            if create_new and res_layer:
                QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Làm sạch thuộc tính thành công!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            self.lbl_status.setText("<span style='color: #c62828; font-weight: bold;'>✕</span> Lỗi làm sạch thuộc tính!")
            QMessageBox.critical(self, "Lỗi", msg)

    # --- TAB 2 EVENTS ---
    def _on_topo_layer_changed(self):
        """Nạp lại danh sách trường cho combo Trường ưu tiên và Trường chủ rừng khi đổi lớp."""
        if not hasattr(self, "cmb_priority_field") or not hasattr(self, "cmb_owner_field"):
            return
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        self.cmb_priority_field.clear()
        self.cmb_priority_field.addItem("— chọn một trường —", "")
        self.cmb_owner_field.clear()
        owner_default_idx = 0
        if lyr and lyr.isValid():
            fnames = [f.name() for f in lyr.fields()]
            for fname in fnames:
                self.cmb_priority_field.addItem(fname, fname)
                self.cmb_owner_field.addItem(fname, fname)
            for idx, fname in enumerate(fnames):
                if fname.lower() in ("churung", "chu_rung", "ten_chu", "chusd"):
                    owner_default_idx = idx
                    break
            if fnames:
                self.cmb_owner_field.setCurrentIndex(owner_default_idx)
        else:
            self.cmb_owner_field.addItem("churung", "churung")

    def _collect_topo_params(self):
        """Gom toàn bộ tham số kiểm tra và sửa Topology từ giao diện."""
        ignored_keys = {
            (err.error_type, str(err.fid))
            for err in (self.current_errors or [])
            if getattr(err, "ignored", False)
        }
        return {
            "min_overlap_area": self.spn_overlap.value(),
            "max_gap_area": self.spn_gap.value(),
            "max_gap_width": self.spn_gap_width.value(),
            "missing_vertex_tol": self.spn_missing_tol.value(),
            "collinear_tol": self.spn_collinear_tol.value(),
            "dup_node_tolerance": self.spn_collinear_tol.value(),
            "max_small_poly": self.spn_small.value(),
            "max_sliver_area": self.spn_sliver.value(),
            "sliver_ratio": self.spn_sliver_ratio.value(),
            "max_hole_area": self.spn_hole.value(),
            "snap_tolerance": self.spn_snap.value(),
            "recalc_area": self.chk_recalc_area.isChecked(),
            "use_qgis_validator": self.chk_qgis_validator.isChecked(),
            "overlap_strategy": self.cmb_overlap_strategy.currentData() or "small_yields",
            "priority_field": self.cmb_priority_field.currentData() or "",
            "priority_higher_keeps": self.chk_priority_higher.isChecked(),
            "heavy_overlap_pct": self.spn_heavy_overlap_pct.value(),
            "heavy_overlap_same_owner": self.chk_heavy_same_owner.isChecked(),
            "owner_field": self.cmb_owner_field.currentData() or "churung",
            "duplicate_mode": self.cmb_dup_mode.currentData() or "flag_only",
            "duplicate_fill_blanks": self.chk_dup_fill_blanks.isChecked(),
            "multipart_mode": self.cmb_multipart_mode.currentData() or "flag_only",
            "gap_neighbor_mode": self.cmb_gap_neighbor_mode.currentData() or "longest_border",
            "deep_clean_passes": self.spn_deep_passes.value(),
            "ignored_error_keys": ignored_keys,
        }

    def _get_error_by_id(self, error_id):
        for err in (self.current_errors or []):
            if err.error_id == error_id:
                return err
        return None

    def _cancel_topo_task(self):
        self._topo_cancel_requested = True
        self.lbl_status.setText("⏳ Đang dừng tác vụ theo yêu cầu...")

    def _set_topo_busy(self, busy, initial_msg=""):
        self._topo_cancel_requested = False
        if hasattr(self, "w_topo_progress"):
            self.w_topo_progress.setVisible(busy)
            self.prg_topo.setValue(0)
            if initial_msg:
                self.prg_topo.setFormat(f"%p% - {initial_msg}")
        for btn_name in ("btn_check_topo", "btn_fix_topo", "btn_mark_errors"):
            btn = getattr(self, btn_name, None)
            if btn:
                btn.setEnabled(not busy)

    def _on_topo_progress(self, pct, text):
        if hasattr(self, "prg_topo"):
            self.prg_topo.setValue(max(0, min(100, int(pct))))
            short_txt = text[:48] + "..." if len(text) > 48 else text
            self.prg_topo.setFormat(f"%p% - {short_txt}")
        self.lbl_status.setText(f"⏳ {text}")
        QApplication.processEvents()

    def _run_check_topology(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon cần kiểm tra!")
            return

        params = self._collect_topo_params()
        self.checker = TopologyChecker(lyr, params)
        self._set_topo_busy(True, "Đang quét lỗi Topology...")
        self.lbl_status.setText("⏳ Đang quét kiểm tra 11 nhóm lỗi Topology và thuộc tính...")
        QApplication.processEvents()

        try:
            ok, msg, errors = self.checker.run_check(
                progress_callback=self._on_topo_progress,
                cancel_check=lambda: self._topo_cancel_requested,
            )
        finally:
            self._set_topo_busy(False)

        if self._topo_cancel_requested:
            self.lbl_status.setText("Đã hủy kiểm tra Topology.")
            return
        if not ok:
            QMessageBox.warning(self, "Cảnh báo", msg)
            return
        self.current_errors = errors
        self._selected_error_id = None

        # Cập nhật bảng tóm tắt theo thứ tự chuẩn ERROR_TYPE_META
        summary_counts = {}
        for err in errors:
            summary_counts[err.error_type] = summary_counts.get(err.error_type, 0) + 1

        self.tbl_summary.setRowCount(0)
        row = 0
        for err_type, meta in ERROR_TYPE_META.items():
            count = summary_counts.get(err_type, 0)
            if count == 0:
                continue
            self.tbl_summary.insertRow(row)

            lbl_item = QTableWidgetItem(meta["label"])
            lbl_item.setData(Qt.ItemDataRole.UserRole, err_type)
            self.tbl_summary.setItem(row, 0, lbl_item)

            cnt_item = QTableWidgetItem(str(count))
            cnt_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if meta["severity"] == "ERROR":
                cnt_item.setForeground(QColor(211, 47, 47))
            else:
                cnt_item.setForeground(QColor(230, 119, 0))
            bold_font = cnt_item.font()
            bold_font.setBold(True)
            cnt_item.setFont(bold_font)
            self.tbl_summary.setItem(row, 1, cnt_item)

            mode_item = QTableWidgetItem(meta["fix_mode"])
            mode_item.setForeground(QColor(69, 90, 100))
            self.tbl_summary.setItem(row, 2, mode_item)

            btn_show = QPushButton("Hiển thị")
            btn_show.setStyleSheet("QPushButton { padding: 2px 8px; font-size: 8.5pt; }")
            btn_show.clicked.connect(lambda _checked=False, et=err_type: self._highlight_error_type(et))
            self.tbl_summary.setCellWidget(row, 3, btn_show)

            chk_item = QTableWidgetItem()
            chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            default_on = meta.get("default_fix", False)
            if err_type == "DUPLICATE_GEOM" and self.cmb_dup_mode.currentData() != "flag_only":
                default_on = True
            elif err_type == "MULTIPART" and self.cmb_multipart_mode.currentData() == "explode":
                default_on = True
            elif err_type == "INTERIOR_HOLE" and self.chk_fix_holes.isChecked():
                default_on = True
            chk_item.setCheckState(Qt.CheckState.Checked if default_on else Qt.CheckState.Unchecked)
            self.tbl_summary.setItem(row, 4, chk_item)
            row += 1

        self._populate_detail_table()
        self.lbl_status.setText(f"<span style='color: #e65100; font-weight: bold;'>!</span> Đã phát hiện {len(errors)} vấn đề cần lưu ý.")
        QMessageBox.information(self, "Kết quả kiểm tra", f"Quá trình quét hoàn tất!\nTìm thấy {len(errors)} lỗi / cảnh báo trên lớp '{lyr.name()}'.")

    def _populate_detail_table(self):
        """Đổ dữ liệu bảng chi tiết lỗi theo bộ lọc loại lỗi và tùy chọn ẩn mục 'Không phải lỗi'."""
        filter_key = self.cmb_err_filter.currentData() if hasattr(self, "cmb_err_filter") else "__ALL__"
        hide_ignored = self.chk_hide_ignored.isChecked() if hasattr(self, "chk_hide_ignored") else False

        filtered = []
        for err in (self.current_errors or []):
            if filter_key and filter_key != "__ALL__" and err.error_type != filter_key:
                continue
            if hide_ignored and err.ignored:
                continue
            filtered.append(err)

        self.tbl_details.blockSignals(True)
        self.tbl_details.setRowCount(0)
        for idx, err in enumerate(filtered):
            self.tbl_details.insertRow(idx)

            id_item = QTableWidgetItem(str(err.error_id))
            id_item.setData(Qt.ItemDataRole.UserRole, err.error_id)
            id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_details.setItem(idx, 0, id_item)

            self.tbl_details.setItem(idx, 1, QTableWidgetItem(err.label))
            self.tbl_details.setItem(idx, 2, QTableWidgetItem(str(err.fid)))
            det_item = QTableWidgetItem(err.details)
            det_item.setToolTip(err.details)
            self.tbl_details.setItem(idx, 3, det_item)

            sev_lbl = "Lỗi nặng" if err.severity == "ERROR" else "Cảnh báo"
            sev_item = QTableWidgetItem(sev_lbl)
            sev_item.setForeground(QColor(211, 47, 47) if err.severity == "ERROR" else QColor(230, 119, 0))
            sev_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tbl_details.setItem(idx, 4, sev_item)

            self.tbl_details.setItem(idx, 5, QTableWidgetItem(err.fix_mode))

            area_item = QTableWidgetItem(f"{err.area_m2:,.2f}")
            area_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.tbl_details.setItem(idx, 6, area_item)

            chk_ignore = QTableWidgetItem()
            chk_ignore.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            chk_ignore.setCheckState(Qt.CheckState.Checked if err.ignored else Qt.CheckState.Unchecked)
            self.tbl_details.setItem(idx, 7, chk_ignore)

        self.tbl_details.blockSignals(False)
        if hasattr(self, "lbl_err_count"):
            self.lbl_err_count.setText(f"{len(filtered)} mục")

    def _on_error_ignore_toggled(self, item):
        if not item or item.column() != 7:
            return
        row = item.row()
        id_item = self.tbl_details.item(row, 0)
        if not id_item:
            return
        err_id = id_item.data(Qt.ItemDataRole.UserRole)
        err = self._get_error_by_id(err_id)
        if err:
            err.ignored = (item.checkState() == Qt.CheckState.Checked)
            if self.chk_hide_ignored.isChecked() and err.ignored:
                self._populate_detail_table()

    def _on_error_cell_clicked(self, row, col):
        id_item = self.tbl_details.item(row, 0)
        if not id_item:
            return
        err_id = id_item.data(Qt.ItemDataRole.UserRole)
        err = self._get_error_by_id(err_id)
        if not err:
            return

        self._selected_error_id = err.error_id
        if hasattr(self, "lbl_manual_selected_err"):
            self.lbl_manual_selected_err.setText(
                f"Đang chọn lỗi #{err.error_id}: [{err.label}] — FID: {err.fid}\n{err.details}"
            )

        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr or not self.iface:
            return

        canvas = self.iface.mapCanvas()
        if err.geom and not err.geom.isEmpty():
            bb = err.geom.boundingBox()
            bb.grow(max(bb.width(), bb.height(), 2.0) * 0.6)
            canvas.setExtent(bb)
            canvas.refresh()
            if isinstance(err.fid, int):
                canvas.flashFeatureIds(lyr, [err.fid])
            else:
                fids_to_flash = []
                extra = err.extra_data or {}
                for k in ("fid", "fid1", "fid2"):
                    if isinstance(extra.get(k), int):
                        fids_to_flash.append(extra[k])
                if fids_to_flash:
                    canvas.flashFeatureIds(lyr, fids_to_flash)

    def _highlight_error_type(self, err_type):
        """Lọc bảng chi tiết theo loại lỗi và zoom/flash tất cả đối tượng thuộc nhóm lỗi đó."""
        idx_f = self.cmb_err_filter.findData(err_type)
        if idx_f >= 0:
            self.cmb_err_filter.setCurrentIndex(idx_f)

        matching = [err for err in (self.current_errors or []) if err.error_type == err_type and not err.ignored]
        if not matching or not self.iface:
            return

        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        canvas = self.iface.mapCanvas()
        combined_bb = None
        fids = []
        for err in matching:
            if err.geom and not err.geom.isEmpty():
                bb = err.geom.boundingBox()
                if combined_bb is None:
                    combined_bb = bb
                else:
                    combined_bb.combineExtentWith(bb)
            if isinstance(err.fid, int):
                fids.append(err.fid)
            else:
                extra = err.extra_data or {}
                for k in ("fid", "fid1", "fid2"):
                    if isinstance(extra.get(k), int):
                        fids.append(extra[k])

        if combined_bb is not None and not combined_bb.isEmpty():
            combined_bb.grow(max(combined_bb.width(), combined_bb.height(), 5.0) * 0.15)
            canvas.setExtent(combined_bb)
            canvas.refresh()
        if lyr and fids:
            canvas.flashFeatureIds(lyr, list(set(fids)))

    def _mark_errors_on_map(self):
        active_errors = [err for err in (self.current_errors or []) if not err.ignored]
        if not active_errors:
            QMessageBox.information(self, "Thông báo", "Chưa có lỗi nào để đánh dấu. Vui lòng bấm Quét lỗi trước!")
            return

        project = QgsProject.instance()
        for existing in list(project.mapLayersByName("Cac_Diem_Loi_Topology")):
            project.removeMapLayer(existing.id())

        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        crs_auth = lyr.crs().authid() if lyr else "EPSG:9218"
        err_layer = QgsVectorLayer(f"Point?crs={crs_auth}", "Cac_Diem_Loi_Topology", "memory")
        dp = err_layer.dataProvider()
        dp.addAttributes([
            QgsField("loai_loi", 10),
            QgsField("fid_loi", 10),
            QgsField("muc_do", 10),
            QgsField("chi_tiet", 10),
        ])
        err_layer.updateFields()

        feats = []
        used_types = set()
        for err in active_errors:
            cx, cy = err.get_centroid_xy()
            if cx is None or cy is None:
                continue
            pt = err.geom.centroid().asPoint()
            feat = QgsFeature()
            feat.setGeometry(QgsGeometry.fromPointXY(pt))
            feat.setAttributes([err.error_type, str(err.fid), err.severity, err.details])
            feats.append(feat)
            used_types.add(err.error_type)

        dp.addFeatures(feats)
        err_layer.updateExtents()

        # Phân màu theo từng loại lỗi (Categorized Renderer)
        categories = []
        for et in ERROR_TYPE_META.keys():
            if et not in used_types:
                continue
            meta = ERROR_TYPE_META[et]
            sym = QgsMarkerSymbol()
            sym.deleteSymbolLayer(0)
            sl = QgsSimpleMarkerSymbolLayer()
            sl.setShape(QgsSimpleMarkerSymbolLayer.Shape.Diamond)
            sl.setSize(4.5 if meta["severity"] == "ERROR" else 3.8)
            sl.setColor(QColor(meta["color"]))
            sl.setStrokeColor(QColor(255, 255, 255))
            sl.setStrokeWidth(0.35)
            sym.appendSymbolLayer(sl)
            categories.append(QgsRendererCategory(et, sym, meta["label"]))

        if categories:
            err_layer.setRenderer(QgsCategorizedSymbolRenderer("loai_loi", categories))

        project.addMapLayer(err_layer)
        QMessageBox.information(
            self,
            "Thành công",
            f"Đã đánh dấu {len(feats)} điểm lỗi (phân màu theo {len(categories)} nhóm) lên lớp 'Cac_Diem_Loi_Topology'!"
        )

    def _run_fix_topology(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon cần sửa!")
            return

        # Đọc lựa chọn sửa từ bảng tóm tắt (nếu đã quét)
        checked_types = {}
        for row_i in range(self.tbl_summary.rowCount()):
            lbl_item = self.tbl_summary.item(row_i, 0)
            chk_item = self.tbl_summary.item(row_i, 4)
            if lbl_item and chk_item:
                et = lbl_item.data(Qt.ItemDataRole.UserRole)
                checked_types[et] = (chk_item.checkState() == Qt.CheckState.Checked)

        has_summary = bool(checked_types)
        params = self._collect_topo_params()
        fix_options = {
            "fix_invalid": True,  # Luôn chạy đầu tiên
            "fix_overlaps": checked_types.get("OVERLAP", True) if has_summary else True,
            "fix_gaps": checked_types.get("GAP", True) if has_summary else True,
            "fix_missing_vertices": checked_types.get("MISSING_VERTEX", True) if has_summary else True,
            "fix_redundant_vertices": checked_types.get("REDUNDANT_VERTEX", True) if has_summary else True,
            "fix_small_polys": checked_types.get("SMALL_POLY", False) if has_summary else False,
            "fix_slivers": checked_types.get("SLIVER", False) if has_summary else False,
            "fix_duplicates": (
                checked_types.get("DUPLICATE_GEOM", False) if has_summary else (params["duplicate_mode"] != "flag_only")
            ),
            "fix_multipart": (
                checked_types.get("MULTIPART", False) if has_summary else (params["multipart_mode"] == "explode")
            ),
            "fix_holes": (
                checked_types.get("INTERIOR_HOLE", self.chk_fix_holes.isChecked()) if has_summary else self.chk_fix_holes.isChecked()
            ),
            "recalc_area": self.chk_recalc_area.isChecked(),
        }
        fixer = TopologyFixer(lyr, params)
        self._set_topo_busy(True, "Đang sửa lỗi Topology...")
        self.lbl_status.setText("⏳ Đang thực hiện sửa tự động các lỗi đã chọn...")
        QApplication.processEvents()

        try:
            ok, msg, res_layer = fixer.run_fix_pipeline(
                fix_options=fix_options,
                progress_callback=self._on_topo_progress,
                cancel_check=lambda: self._topo_cancel_requested,
            )
        finally:
            self._set_topo_busy(False)

        if self._topo_cancel_requested:
            self.lbl_status.setText("Đã hủy sửa tự động Topology.")
            return
        if ok and res_layer:
            try:
                apply_style_runght(res_layer)
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Sửa lỗi Topology hoàn tất!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_manual_fix_selected_error(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        err = self._get_error_by_id(self._selected_error_id)
        if not err:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn 1 dòng lỗi bên tab 'Quét & Sửa tự động' trước!")
            return
        ok, msg = fix_single_error_in_place(lyr, err, params=self._collect_topo_params())
        if ok:
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> " + msg)
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.warning(self, "Thông báo", msg)

    def _run_manual_merge_selected(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        ok, msg = merge_selected_features_in_place(lyr)
        if ok:
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> " + msg)
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.warning(self, "Thông báo", msg)

    def _run_manual_delete_holes_selected(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        ok, msg = delete_holes_selected_in_place(lyr, max_hole_area=self.spn_hole.value())
        if ok:
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> " + msg)
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.warning(self, "Thông báo", msg)

    def _run_manual_undo(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr or not lyr.isEditable():
            QMessageBox.information(self, "Thông báo", "Lớp hiện chưa ở chế độ chỉnh sửa để hoàn tác.")
            return
        undo_stack = lyr.undoStack()
        if undo_stack and undo_stack.canUndo():
            undo_stack.undo()
            lyr.triggerRepaint()
            self.lbl_status.setText("↩ Đã hoàn tác (Undo) bước sửa vừa rồi.")
        else:
            QMessageBox.information(self, "Thông báo", "Không có bước chỉnh sửa nào để hoàn tác.")

    def _batch_select_all_layers(self):
        for idx in range(self.lst_batch_topo_layers.count()):
            self.lst_batch_topo_layers.item(idx).setCheckState(Qt.CheckState.Checked)

    def _batch_clear_all_layers(self):
        for idx in range(self.lst_batch_topo_layers.count()):
            self.lst_batch_topo_layers.item(idx).setCheckState(Qt.CheckState.Unchecked)

    def _run_batch_check_topology(self):
        selected_layers = []
        project = QgsProject.instance()
        for idx in range(self.lst_batch_topo_layers.count()):
            item = self.lst_batch_topo_layers.item(idx)
            if item.checkState() == Qt.CheckState.Checked:
                lid = item.data(Qt.ItemDataRole.UserRole)
                lyr = project.mapLayer(lid)
                if lyr and lyr.isValid():
                    selected_layers.append(lyr)

        if not selected_layers:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng tick chọn ít nhất 1 lớp Polygon để quét hàng loạt!")
            return

        self._set_topo_busy(True, "Đang quét hàng loạt...")
        self.lbl_status.setText(f"⏳ Đang quét hàng loạt {len(selected_layers)} lớp Polygon...")
        QApplication.processEvents()

        try:
            self.batch_results = batch_check_layers(
                selected_layers,
                params=self._collect_topo_params(),
                progress_callback=self._on_topo_progress,
                cancel_check=lambda: self._topo_cancel_requested,
            )
        finally:
            self._set_topo_busy(False)

        if self._topo_cancel_requested:
            self.lbl_status.setText("Đã hủy quét hàng loạt.")
            return
        self.tbl_batch_summary.setRowCount(0)
        total_all = 0
        for row_i, res in enumerate(self.batch_results):
            self.tbl_batch_summary.insertRow(row_i)
            c = res["counts_by_type"]
            total_all += res["total"]
            vals = [
                res["layer_name"],
                res["total"],
                c.get("INVALID_GEOM", 0),
                c.get("OVERLAP", 0) + c.get("DUPLICATE_GEOM", 0),
                c.get("GAP", 0),
                c.get("MISSING_VERTEX", 0),
                c.get("REDUNDANT_VERTEX", 0),
                c.get("SMALL_POLY", 0) + c.get("SLIVER", 0),
            ]
            for col_i, val in enumerate(vals):
                it = QTableWidgetItem(str(val))
                if col_i > 0:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tbl_batch_summary.setItem(row_i, col_i, it)

        self.lbl_status.setText(f"<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã quét xong {len(self.batch_results)} lớp — tổng {total_all} lỗi.")
        QMessageBox.information(
            self, "Hoàn tất quét hàng loạt",
            f"Đã quét xong {len(self.batch_results)} lớp Polygon.\nTổng cộng phát hiện {total_all} lỗi / cảnh báo."
        )

    def _run_export_topology_excel(self):
        results_to_export = list(self.batch_results or [])
        if not results_to_export and self.current_errors:
            lyr = self._get_layer_by_combo(self.cmb_topo_layer)
            counts = {}
            for err in self.current_errors:
                counts[err.error_type] = counts.get(err.error_type, 0) + 1
            results_to_export = [{
                "layer_name": lyr.name() if lyr else "Lop_Kiem_Tra",
                "layer_id": lyr.id() if lyr else "",
                "total": len(self.current_errors),
                "counts_by_type": counts,
                "errors": self.current_errors,
            }]

        if not results_to_export:
            QMessageBox.warning(self, "Cảnh báo", "Chưa có kết quả quét lỗi nào để xuất báo cáo!")
            return

        default_name = f"Bao_Cao_Loi_Topology_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu báo cáo lỗi Topology",
            default_name,
            "Excel (*.xlsx);;CSV UTF-8 (*.csv)",
        )
        if not out_path:
            return

        ok, msg = export_topology_report(results_to_export, out_path)
        if ok:
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã xuất báo cáo lỗi Topology.")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_split_singlepart(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        self.lbl_status.setText("⏳ Đang tách các đối tượng Multipart thành Singlepart...")
        QApplication.processEvents()
        ok, msg, res_layer = split_multipart_to_singleparts(lyr)
        if ok and res_layer:
            # Tự động tô màu LDLR cho lớp Singlepart mới
            try:
                apply_style_runght(res_layer)
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Tách Singlepart thành công!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_delete_holes(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        max_h = self.spn_hole.value()
        self.lbl_status.setText(f"⏳ Đang lấp các lỗ rỗng mồ côi (Holes < {max_h}m²)...")
        QApplication.processEvents()
        ok, msg, res_layer = delete_holes_from_layer(lyr, max_hole_area=max_h)
        if ok and res_layer:
            try:
                apply_style_runght(res_layer)
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Lấp lỗ rỗng hoàn tất!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_snap_boundaries(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        tol = self.spn_snap.value()
        self.lbl_status.setText(f"⏳ Đang thực hiện hút dính ranh giới liền kề (Dung sai {tol}m)...")
        QApplication.processEvents()
        ok, msg, res_layer = snap_layer_boundaries(lyr, tolerance=tol)
        if ok and res_layer:
            try:
                apply_style_runght(res_layer)
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Hút dính ranh giới hoàn tất!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_renumber_parcels(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        skip_dtk = self.chk_skip_dtk.isChecked()
        self.lbl_status.setText("⏳ Đang đánh lại số lô tự động theo không gian...")
        QApplication.processEvents()
        ok, msg, res_layer = auto_renumber_parcels(lyr, skip_dtk=skip_dtk, recalc_area=True)
        if ok and res_layer:
            # Tự động tô màu LDLR và gắn nhãn phân số cho lớp đánh số mới
            try:
                apply_style_runght(res_layer)
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            QgsProject.instance().addMapLayer(res_layer)
            self._refresh_all_layer_combos()
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đánh số lô tự động hoàn tất!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_clean_ldlr(self):
        lyr = self._get_layer_by_combo(self.cmb_topo_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp Polygon!")
            return
        self.lbl_status.setText("⏳ Đang quét và làm sạch thuộc tính (xóa khoảng trắng, giữ nguyên case LDLR)...")
        QApplication.processEvents()
        ok, msg, res = clean_layer_attributes(lyr, create_new_layer=False)
        if ok:
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Làm sạch thuộc tính hoàn tất!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    # --- TAB 3 EVENTS ---
    def _run_full_bientap_xa(self):
        # 1. Lấy lớp rừng nguồn từ cmb_xa_layer (ưu tiên hàng đầu)
        runght_lyr = self._get_layer_by_combo(self.cmb_xa_layer)
        layers_map = find_project_layers(QgsProject.instance())

        if not runght_lyr:
            runght_lyr = layers_map.get('runght')

        if not runght_lyr:
            # Thử tìm lớp polygon đang chọn hoặc có chứa trường ldlr
            active_lyr = self.iface.activeLayer() if self.iface else None
            if active_lyr and isinstance(active_lyr, QgsVectorLayer) and active_lyr.geometryType() == 2:
                runght_lyr = active_lyr
            else:
                for lyr in QgsProject.instance().mapLayers().values():
                    if isinstance(lyr, QgsVectorLayer) and lyr.geometryType() == 2:
                        fnames = [f.name().lower() for f in lyr.fields()]
                        if 'ldlr' in fnames:
                            runght_lyr = lyr
                            break

        if not runght_lyr:
            QMessageBox.warning(self, "Cảnh báo", "Không tìm thấy lớp hiện trạng rừng hợp lệ trong dự án!")
            return

        # Cập nhật lại layers_map['runght'] để các hàm phụ trợ dùng đúng lớp đã chọn
        layers_map['runght'] = runght_lyr

        # Kiểm tra các công đoạn được tích chọn
        step_org = self.chk_step_organize.isChecked()
        step_col = self.chk_step_color.isChecked()
        step_lbl = self.chk_step_labels_base.isChecked()
        step_lay = self.chk_step_layout.isChecked()

        if not (step_org or step_col or step_lbl or step_lay):
            QMessageBox.warning(self, "Chưa chọn công đoạn", "Vui lòng tích chọn ít nhất 1 công đoạn biên tập cần thực hiện!")
            return

        self.lbl_status.setText("⏳ Đang thực hiện các công đoạn biên tập bản đồ đã chọn...")
        QApplication.processEvents()

        # Lấy tỷ lệ và thông tin hành chính đã chọn
        xa_name = self.txt_xa.text().strip() or "HOA_SON"
        tinh_name = self.txt_tinh.text().strip()
        year = self.spn_year.value()
        scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace(",", "").strip()
        try:
            scale_val = int(scale_txt)
        except Exception:
            scale_val = 25000

        completed_steps = []

        # 0. Sắp xếp thứ tự lớp chuẩn TCVN 11565 & tự động gom nhóm ẩn lớp dư thừa
        if step_org:
            try:
                organize_project_layers(QgsProject.instance(), interactive=False)
                completed_steps.append("Đã sắp xếp 5 mức lớp TCVN 11565 và gom nhóm ẩn lớp dư")
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)

        # 1. Tô màu LDLR & cấu hình cỡ chữ nhãn phân số tự động theo tỷ lệ
        if step_col:
            apply_style_runght(runght_lyr, scale_val=scale_val)
            completed_steps.append("Đã tô màu 100% mã LDLR & gắn nhãn phân số TCVN 11565")

        # 2 & 3. Tạo nhãn tiểu khu & khoảnh + chuẩn hóa đường ranh & nền
        if step_lbl:
            tk_kh_src = find_best_tk_kh_source_layer(QgsProject.instance(), fallback_layer=runght_lyr)
            create_tieu_khu_labels(tk_kh_src, QgsProject.instance(), scale_val=scale_val)
            create_khoanh_labels(tk_kh_src, QgsProject.instance(), scale_val=scale_val)
            apply_style_boundaries_and_base(layers_map, scale_val=scale_val)
            try:
                optimize_layer_tree_order(QgsProject.instance())
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            completed_steps.append("Đã tạo nhãn đồ họa Tiểu khu, Khoảnh & chuẩn hóa ranh giới, địa hình")

        # 4. Tạo Print Layout Chuẩn Quốc Gia
        if step_lay:
            selected_only = hasattr(self, 'chk_selected_only') and self.chk_selected_only.isChecked()
            sel_count = runght_lyr.selectedFeatureCount() if runght_lyr else 0

            if selected_only and sel_count == 0:
                reply = QMessageBox.question(
                    self, "Chưa chọn đối tượng",
                    "Bạn đang bật tùy chọn 'Chỉ biên tập theo vùng đang chọn', nhưng trên bản đồ chưa có đối tượng nào được chọn.\n\n"
                    "Bạn có muốn tiếp tục biên tập cho TOÀN BỘ XÃ không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes
                )
                if reply == QMessageBox.StandardButton.No:
                    self.lbl_status.setText("⚠️ Đã hủy biên tập: Vui lòng quét chọn các lô rừng trên bản đồ trước.")
                    return
                selected_only = False

            create_daklak_print_layout(
                QgsProject.instance(), xa_name, year, scale_val, self.iface,
                tinh_name=tinh_name, target_layer=runght_lyr, selected_only=selected_only
            )
            mode_desc = f"vùng đang chọn ({sel_count} đối tượng)" if selected_only else "toàn xã"
            completed_steps.append(f"Đã mở Print Layout chuẩn TCVN 11565 ({mode_desc})")

        self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Biên tập bản đồ hoàn tất!")
        steps_msg = "\n".join([f"- {s}" for s in completed_steps])
        QMessageBox.information(
            self, "Thành công",
            f"=== THAI MAPPER: HOÀN TẤT BIÊN TẬP ===\n"
            f"Lớp rừng sử dụng: {runght_lyr.name()}\n"
            f"{steps_msg}"
        )

    def _update_selected_hint(self):
        """Cập nhật dòng ghi chú số lượng đối tượng và tiểu khu đang chọn theo thời gian thực."""
        if not hasattr(self, 'lbl_selected_hint'):
            return
        lyr = self._get_layer_by_combo(self.cmb_xa_layer)
        if not lyr:
            self.lbl_selected_hint.setText("<span style='color: #78909c;'>(Chưa có lớp - Mặc định biên tập toàn xã)</span>")
            return

        cnt = lyr.selectedFeatureCount()
        if cnt > 0:
            tks = []
            for f in lyr.selectedFeatures():
                if 'tk' in [fld.name().lower() for fld in f.fields()]:
                    val = str(f['tk']).strip()
                    if val and val.lower() not in ('none', 'null', '0') and val not in tks:
                        tks.append(val)
            tks.sort()
            tk_txt = f" thuộc TK {', '.join(tks[:5])}" if tks else ""
            self.lbl_selected_hint.setText(f"<span style='color: #2e7d32; font-weight: bold;'>✓ Đang chọn: {cnt} lô rừng{tk_txt}</span>")
        else:
            self.lbl_selected_hint.setText("<span style='color: #78909c;'>(Chưa chọn đối tượng nào - Mặc định biên tập toàn xã)</span>")

    def _open_multi_region_atlas_dialog(self):
        """Mở hộp thoại Trích lục & Biên tập Bản đồ Đa vùng ở chế độ không khóa QGIS."""
        if getattr(self, "_atlas_dialog", None) is not None:
            try:
                if self._atlas_dialog.isVisible():
                    self._atlas_dialog.showNormal()
                    self._atlas_dialog.show()
                    self._atlas_dialog.raise_()
                    self._atlas_dialog.activateWindow()
                    return
                self._atlas_dialog.close()
            except RuntimeError as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            self._atlas_dialog = None

        lyr = self._get_layer_by_combo(self.cmb_xa_layer)
        xa = self.txt_xa.text().strip() if hasattr(self, 'txt_xa') else "HOA SON"
        yr = self.spn_year.value() if hasattr(self, 'spn_year') else 2025
        tinh = self.txt_tinh.text().strip() if hasattr(self, 'txt_tinh') else ""
        dlg = MultiRegionAtlasDialog(
            self.iface, parent=None, default_layer=lyr, default_xa=xa, default_year=yr, default_tinh=tinh
        )
        dlg.setModal(False)
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        dlg.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self._atlas_dialog = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def _run_sync_movable_frame(self):
        """Định vị Khung bản đồ Layout theo vùng đang chọn trên QGIS."""
        lyr = self._get_layer_by_combo(self.cmb_xa_layer)
        ok, msg = sync_movable_frame_to_layout(
            project=QgsProject.instance(),
            target_layer=lyr,
            iface=self.iface
        )
        if ok:
            QMessageBox.information(self, "Định vị thành công", msg)
        else:
            QMessageBox.warning(self, "Chưa định vị được", msg)

    def _run_organize_layers(self):
        self.lbl_status.setText("⏳ Đang quét sắp xếp các lớp chuẩn 11565 và gom nhóm ẩn lớp dư...")
        QApplication.processEvents()
        ok, msg, std_c, red_c = organize_project_layers(
            QgsProject.instance(), interactive=True, parent_widget=self
        )
        self.lbl_status.setText(f"<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã sắp xếp {std_c} lớp chuẩn và ẩn {red_c} lớp phụ.")
        self._refresh_all_layer_combos()

    def _run_color_only(self):
        layers_map = find_project_layers(QgsProject.instance())
        runght_lyr = layers_map.get('runght')
        if not runght_lyr:
            active_lyr = self.iface.activeLayer() if self.iface else None
            if active_lyr and isinstance(active_lyr, QgsVectorLayer) and active_lyr.geometryType() == 2:
                runght_lyr = active_lyr
            else:
                for lyr in QgsProject.instance().mapLayers().values():
                    if isinstance(lyr, QgsVectorLayer) and lyr.geometryType() == 2:
                        fnames = [f.name().lower() for f in lyr.fields()]
                        if 'ldlr' in fnames:
                            runght_lyr = lyr
                            break

        if not runght_lyr:
            QMessageBox.warning(self, "Cảnh báo", "Không tìm thấy lớp hiện trạng rừng (_runght)!")
            return

        scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace(",", "").strip()
        try:
            scale_val = int(scale_txt)
        except Exception:
            scale_val = 25000

        apply_style_runght(runght_lyr, scale_val=scale_val)
        self.lbl_status.setText(f"<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã tô màu 100% mã LDLR & nhãn tỷ lệ 1:{scale_val:,}!")
        QMessageBox.information(self, "Thành công", f"Đã quét và tô màu 100% các mã LDLR cho lớp '{runght_lyr.name()}'\n(Cỡ chữ nhãn lô tự động tối ưu cho tỷ lệ 1:{scale_val:,})!")

    def _report_independent_style_result(self, styled, label_short, ok_detail, missing_msg):
        """Hiển thị kết quả chuẩn hóa độc lập cho từng nhóm lớp TCVN 11565."""
        if styled:
            try:
                if self.iface and self.iface.mapCanvas():
                    self.iface.mapCanvas().refresh()
            except Exception as err:
                QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            self.lbl_status.setText(
                f"<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã chuẩn hóa {len(styled)} lớp {label_short}!"
            )
            QMessageBox.information(
                self,
                "Thành công",
                f"Đã chuẩn hóa độc lập các lớp {label_short} chuẩn TCVN 11565:\n\n"
                + "\n".join([f"• {name}" for name in styled])
                + f"\n\n{ok_detail}",
            )
        else:
            self.lbl_status.setText(
                f"<span style='color: #e65100; font-weight: bold;'>!</span> Không tìm thấy lớp {label_short}."
            )
            QMessageBox.warning(self, "Thông báo", missing_msg)

    def _run_base_only(self):
        """Chỉ chuẩn hóa độc lập Địa hình (dh1/dh2) và Sông suối (tv1/tv2)."""
        layers_map = find_all_project_layers(QgsProject.instance())
        scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace(",", "").strip()
        try:
            scale_val = int(scale_txt)
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            scale_val = 25000
        styled = style_hydro_topo_layers(layers_map, scale_val=scale_val)
        self._report_independent_style_result(
            styled,
            "địa hình & sông suối",
            "(Bình độ _dh1/_dh2 đã lọc thưa nhãn bội số 100m chống rối; thủy văn _tv1/_tv2 xanh dương chuẩn TCVN 11565. Không đụng tới lớp _tkkl / _bo / _rg.)",
            "Không tìm thấy lớp bình độ (_dh1, _dh2) hoặc sông suối (_tv1, _tv2) trong dự án QGIS.",
        )

    def _run_tkkl_only(self):
        """Chỉ chuẩn hóa độc lập lớp Ranh giới Tiểu khu & Khoảnh (_tkkl / _rgln)."""
        layers_map = find_all_project_layers(QgsProject.instance())
        styled = style_tkkl_layers(layers_map)
        self._report_independent_style_result(
            styled,
            "ranh giới tiểu khu / khoảnh",
            "(Ranh tiểu khu nét đứt xanh dương có dấu +, ranh khoảnh nét đứt đen có dấu + chuẩn TCVN 11565.)",
            "Không tìm thấy lớp ranh giới tiểu khu / khoảnh (_tkkl, _rgln, _rgtk, _rgk) trong dự án QGIS.",
        )

    def _run_traffic_cnl_only(self):
        """Chỉ chuẩn hóa độc lập lớp Giao thông (_gt / _gth) và Ranh giới 3 loại rừng / Chủ quản lý (_cnrl / _cql / _cnl)."""
        layers_map = find_all_project_layers(QgsProject.instance())
        styled = style_traffic_and_cnl_layers(layers_map)
        self._report_independent_style_result(
            styled,
            "giao thông & ranh giới 3 loại rừng",
            "(Giao thông nét đỏ 0.50mm, ranh giới 3 loại rừng / chủ quản lý nét xanh lá 0.35mm chuẩn TCVN 11565.)",
            "Không tìm thấy lớp giao thông (_gt, _gth) hoặc ranh giới 3 loại rừng (_cnrl, _cql, _cnl) trong dự án QGIS.",
        )

    def _run_labels_only(self):
        """Mở hộp thoại cấu hình Tạo lớp Nhãn Tiểu khu và Khoảnh chuẩn TCVN 11565."""
        scale_val = 25000
        try:
            scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace("1:", "").replace(",", "").replace(".", "").strip()
            scale_val = int(scale_txt)
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
        dlg = TkKhLabelConfigDialog(self, default_scale=scale_val)
        dlg.exec()

    def _open_parcel_label_dialog(self):
        """Mở hộp thoại cấu hình Tạo lớp Nhãn lô độc lập chuẩn TCVN 11565."""
        scale_val = 25000
        try:
            scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace("1:", "").replace(",", "").replace(".", "").strip()
            scale_val = int(scale_txt)
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
        dlg = ParcelLabelConfigDialog(self, default_scale=scale_val)
        dlg.exec()

    def _run_text_labels_only(self):
        layers_map = find_project_layers(QgsProject.instance())
        c_dh = False
        c_hc = False
        scale_txt = self.cmb_scale.currentText().replace("1 :", "").replace(",", "").strip()
        try:
            scale_val = int(scale_txt)
        except Exception:
            scale_val = 25000

        if layers_map.get('dhtext') and layers_map['dhtext'].isValid():
            c_dh = style_dhtext_layer(layers_map['dhtext'], scale_val=scale_val)
        if layers_map.get('hctext') and layers_map['hctext'].isValid():
            c_hc = style_hctext_layer(layers_map['hctext'], scale_val=scale_val)

        if c_dh or c_hc:
            msg_parts = ["Đã chuẩn hóa và hiển thị thành công nhãn:"]
            if c_dh:
                msg_parts.append(f"✓ Điểm độ cao địa hình: '{layers_map['dhtext'].name()}' (Chấm nâu 0.8mm & nhãn độ cao)")
            if c_hc:
                msg_parts.append(f"✓ Địa danh hành chính: '{layers_map['hctext'].name()}' (Chữ Unicode thôn/buôn, viền buffer trắng)")
            self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã hiển thị nhãn hctext & dhtext!")
            QMessageBox.information(self, "Thành công", "\n".join(msg_parts))
        else:
            QMessageBox.warning(
                self, "Thông báo",
                "Không tìm thấy lớp '_dhtext' hoặc '_hctext' trong dự án QGIS!\n"
                "Vui lòng nạp các lớp địa danh/địa hình này vào trước khi thực hiện."
            )

    def _run_import_style_only(self):
        ok, msg = import_thai_mapper_style_to_qgis()
        if ok:
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_bo_rg_only(self):
        """Chỉ chuẩn hóa độc lập lớp Đường bo ngoài (_bo) và Ranh giới hành chính (_rg / _rghcl)."""
        layers_map = find_all_project_layers(QgsProject.instance())
        styled = style_bo_and_rghcl_layers(layers_map)
        self._report_independent_style_result(
            styled,
            "đường bo & ranh giới hành chính",
            "(Lớp _bo dạng dải băng hồng đào liền khối mềm mại, ranh giới hành chính _rg/_rghcl nét gạch-chấm chuẩn TCVN 11565. Không đụng tới lớp _tkkl.)",
            "Không tìm thấy lớp đường bo ngoài (_bo) hoặc ranh giới hành chính (_rg, _rghcl) trong dự án QGIS.\n\nVui lòng kiểm tra lại tên lớp trên bảng điều khiển Layers.",
        )

    def _on_title_template_changed(self, idx):
        """Tự động điền mẫu tiêu đề nhanh khi người dùng chọn từ combobox."""
        if idx > 0:
            chosen = self.cmb_title_templates.currentText()
            self.txt_vv_title.setText(chosen)

    def _zoom_to_selected_violation(self):
        """Phóng to tới các đối tượng đang chọn trên bản đồ."""
        lyr = self._get_layer_by_combo(self.cmb_vv_layer)
        if not lyr and self.iface:
            lyr = self.iface.activeLayer()
        if lyr and isinstance(lyr, QgsVectorLayer) and lyr.selectedFeatureCount() > 0:
            if self.iface:
                self.iface.mapCanvas().zoomToSelected(lyr)
                self.lbl_status.setText(f"<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã phóng to tới {lyr.selectedFeatureCount()} đối tượng đang chọn trên lớp '{lyr.name()}'.")
        else:
            QMessageBox.information(
                self, "Chưa chọn đối tượng",
                "Chưa có đối tượng nào được chọn trên bản đồ!\n\n"
                "Vui lòng dùng công cụ Chọn đối tượng (Select Features) trên thanh công cụ QGIS để chọn ít nhất 1 lô vi phạm/biến động."
            )

    def _run_trichluc_vipham_layout(self):
        """Xử lý Trích lục sơ đồ vị trí vi phạm lâm nghiệp theo vùng đang chọn (chế độ tối giản, tối ưu khung bản đồ)."""
        title = self.txt_vv_title.text().strip() or "SƠ ĐỒ VỊ TRÍ VI PHẠM LÂM NGHIỆP"
        location = self.txt_vv_location.text().strip()
        page_size = self.cmb_vv_pagesize.currentText().strip()
        ori_text = self.cmb_vv_orientation.currentText().strip()
        orientation = "Portrait" if "Đứng" in ori_text or "Portrait" in ori_text else "Landscape"

        # Kiểm tra tỷ lệ người dùng nhập (hỗ trợ mở rộng lên 6000, 7000, 8000 đến 10,000)
        scale_raw = self.cmb_vv_scale.currentText().strip()
        scale_num = None
        if scale_raw.lower() not in ["tự động", "auto", "0", ""]:
            # Lọc lấy số
            cleaned = "".join(ch for ch in scale_raw if ch.isdigit())
            if cleaned:
                try:
                    scale_num = int(cleaned)
                    if scale_num < 200 or scale_num > 10000:
                        QMessageBox.warning(
                            self, "Lưu ý Tỷ lệ",
                            f"Tỷ lệ bạn nhập (1 : {scale_num:,}) nằm ngoài khoảng khuyến nghị (1:200 đến 1:10,000).\n"
                            f"Hệ thống vẫn sẽ khởi tạo sơ đồ theo tỷ lệ này."
                        )
                    scale_val = str(scale_num)
                except ValueError:
                    scale_val = "Auto"
            else:
                scale_val = "Auto"
        else:
            scale_val = "Auto"

        target_layer = self._get_layer_by_combo(self.cmb_vv_layer)
        try:
            if target_layer and not target_layer.isValid():
                target_layer = None
        except RuntimeError as err:
            QgsMessageLog.logMessage(f"Bo qua layer cu da bi xoa: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            target_layer = None
        if not target_layer and self.iface:
            target_layer = self.iface.activeLayer()

        # Đọc các tùy chọn nâng cao từ giao diện
        grid_text = self.cmb_vv_grid.currentText().lower()
        if "liền" in grid_text or "solid" in grid_text:
            grid_mode = "Solid"
        elif "viền" in grid_text:
            grid_mode = "FrameOnly"
        elif "không" in grid_text:
            grid_mode = "None"
        else:
            grid_mode = "Cross"

        border_style = self.cmb_vv_border.currentText().strip()
        show_parcel_label = self.chk_vv_label_info.isChecked()
        show_north_arrow = self.chk_vv_show_north.isChecked()
        show_mini_legend = self.chk_vv_show_mini_legend.isChecked()
        enable_vertices = self.chk_vv_vertex_table.isChecked()
        vertex_min_dist = self.spn_vv_vertex_tol.value()
        custom_notes = self.txt_vv_custom_notes.text().strip()

        self.lbl_status.setText("⏳ Đang trích xuất vùng vi phạm và tạo Print Layout...")
        QApplication.processEvents()

        ok, msg, layout = extract_violation_and_create_layout(
            QgsProject.instance(),
            title=title,
            location=location,
            page_size=page_size,
            orientation=orientation,
            scale_val=scale_val,
            target_layer=target_layer,
            grid_mode=grid_mode,
            border_style=border_style,
            show_parcel_label=show_parcel_label,
            pull_tk_kh=False,
            show_north_arrow=show_north_arrow,
            show_mini_legend=show_mini_legend,
            custom_notes=custom_notes,
            enable_vertices=enable_vertices,
            vertex_min_dist=vertex_min_dist,
            iface=self.iface
        )

        if not ok:
            self.lbl_status.setText("<span style='color: #c62828; font-weight: bold;'>⚠</span> Chưa chọn vùng vi phạm!")
            QMessageBox.warning(self, "Chưa chọn vùng vi phạm", msg)
            return

        self._refresh_all_layer_combos()
        grid_desc = "Lưới liền mạch (Solid)" if grid_mode == "Solid" else ("Dấu chữ thập (Cross)" if grid_mode == "Cross" else grid_mode)
        self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã trích lục sơ đồ vị trí vi phạm thành công!")
        QMessageBox.information(
            self, "Thành công",
            f"{msg}\n\n"
            f"• Khổ giấy: {page_size} {orientation} | Kiểu lưới: {grid_desc}\n"
            f"• Khung viền bao ngoài: {border_style}\n"
            f"• Lớp nổi bật: 'Vung_ViPham_TrichLuc' (Viền đỏ 0.6mm, gạch chéo BDiagonal)\n"
            f"• Nhãn tổng hợp: {'Đã bật tại lô vi phạm (dạng Lô_DT_LDLR_MDSD)' if show_parcel_label else 'Đã tắt'}\n"
            f"• Bảng Ghi chú: {'Có kẻ ô bao quanh, che sạch đường bình độ' if show_mini_legend else 'Đã tắt'}\n"
            f"• Tiện ích: {'Mũi tên chỉ Bắc (B)' if show_north_arrow else ''}\n"
            f"• Tùy biến: Tất cả các mục (Tiêu đề, Khung viền, Bản đồ, Thước tỷ lệ, Ghi chú, Nhãn lô) đã được mở khóa hoàn toàn để bạn tùy ý co kéo, di chuyển trực tiếp."
        )

    def _run_vuviec_layout(self):
        """Tạo sơ đồ hiện trường đầy đủ (chế độ Full kèm Chú dẫn và Khung ký 3 bên)."""
        title = self.txt_vv_title.text().strip() or "SƠ ĐỒ HIỆN TRƯỜNG VỤ VIỆC PHÁ RỪNG TRÁI PHÁP LUẬT"
        location = self.txt_vv_location.text().strip()
        target_layer = self._get_layer_by_combo(self.cmb_vv_layer)
        try:
            if target_layer and not target_layer.isValid():
                target_layer = None
        except RuntimeError as err:
            QgsMessageLog.logMessage(f"Bo qua layer cu da bi xoa: {err}", "Thai Mapper", Qgis.MessageLevel.Info)
            target_layer = None
        if not target_layer and self.iface:
            target_layer = self.iface.activeLayer()

        page_size = self.cmb_vv_pagesize.currentText().strip()
        ori_text = self.cmb_vv_orientation.currentText().strip()
        orientation = "Portrait" if "Đứng" in ori_text or "Portrait" in ori_text else "Landscape"

        scale_raw = self.cmb_vv_scale.currentText().strip()
        if "Auto" in scale_raw or "Tự động" in scale_raw:
            scale_val = "Auto"
        else:
            cleaned = "".join(ch for ch in scale_raw if ch.isdigit())
            scale_val = cleaned if cleaned else "2000"

        selected_only = target_layer.selectedFeatureCount() > 0 if target_layer else False

        self.lbl_status.setText("⏳ Đang khởi tạo Print Layout Hiện trường Đầy đủ...")
        QApplication.processEvents()

        create_vuviec_print_layout(
            QgsProject.instance(),
            title=title,
            location=location,
            page_size=page_size,
            orientation=orientation,
            scale_val=scale_val,
            target_layer=target_layer,
            selected_only=selected_only,
            grid_mode="Cross",
            layout_mode="Full",
            iface=self.iface
        )
        self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Đã tạo sơ đồ hiện trường vụ việc!")
        QMessageBox.information(
            self, "Thành công",
            f"Đã khởi tạo Print Layout sơ đồ hiện trường ({page_size} {orientation}) thành công!\n"
            f"Bố cục: Đầy đủ (Kèm Chú dẫn & Khung ký) | Tỷ lệ: {scale_val}\n\n"
            f"Gợi ý: Tất cả các mục đã được mở khóa và đặt tên rõ ràng trong danh sách mục bên phải để bạn tùy ý co kéo, di chuyển và chỉnh sửa trực tiếp."
        )

    # --- TAB TT 63/2026 EVENTS ---
    def _on_tt63_layer_changed(self):
        if not hasattr(self, "cmb_tt63_layer") or not hasattr(self, "txt_tt63_xa"):
            return
        lyr = self._get_layer_by_combo(self.cmb_tt63_layer)
        if not lyr or not lyr.isValid():
            return
        raw_nm = lyr.name().strip()
        for sfx in ("_tt63", "_runght", "_dbr", "_hientrang", "_htr", "runght", "dbr"):
            if raw_nm.lower().endswith(sfx):
                raw_nm = raw_nm[: len(raw_nm) - len(sfx)]
        clean_nm = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", raw_nm).replace("_", " ").replace("-", " ").strip().upper()
        if clean_nm:
            self.txt_tt63_xa.setText(clean_nm)

        _sc_num, sc_lbl, total_ha, rule_txt = suggest_tt63_scale_by_area(lyr)
        idx = self.cmb_tt63_scale.findText(sc_lbl)
        if idx >= 0:
            self.cmb_tt63_scale.setCurrentIndex(idx)
        self.lbl_tt63_scale_rule.setText(f"✓ Quy mô lớp: <b>{total_ha:,.2f} ha</b> — {rule_txt}")

    def _show_tt63_catalog_dialog(self):
        rows_html = []
        for sym, info in TT63_15_CATALOG.items():
            rows_html.append(
                f"<tr>"
                f"<td style='padding:4px 8px; text-align:center; font-weight:bold;'>{info['num']}</td>"
                f"<td style='padding:4px 8px; text-align:center; font-weight:bold; color:#1b5e20;'>{sym}</td>"
                f"<td style='padding:4px 8px; background-color:{info['hex']}; border:1px solid #999; width:36px;'>&nbsp;</td>"
                f"<td style='padding:4px 8px;'>{info['name']}</td>"
                f"<td style='padding:4px 8px; color:#455a64;'>{info['criteria']}</td>"
                f"</tr>"
            )
        dlg = QDialog(self)
        dlg.setWindowTitle("Phụ lục V - 15 Mã Trạng thái Rừng (Thông tư 63/2026/TT-BNNMT)")
        dlg.resize(740, 500)
        v = QVBoxLayout(dlg)
        tb = QTextBrowser()
        tb.setHtml(
            "<h3 style='color:#1b5e20; margin-bottom:6px;'>PHỤ LỤC V: PHÂN CHIA 15 TRẠNG THÁI RỪNG (TT 63/2026/TT-BNNMT)</h3>"
            "<table border='1' cellspacing='0' style='border-collapse:collapse; width:100%; font-family:Segoe UI, Arial; font-size:9pt;'>"
            "<tr style='background:#1b5e20; color:white;'>"
            "<th>Mã</th><th>Ký hiệu</th><th>Màu</th><th>Trạng thái rừng / diện tích chưa thành rừng</th><th>Tiêu chí</th></tr>"
            + "".join(rows_html)
            + "</table>"
        )
        v.addWidget(tb)
        btn_c = QPushButton("Đóng")
        btn_c.setStyleSheet(BUTTON_PRIMARY_STYLE)
        btn_c.clicked.connect(dlg.accept)
        v.addWidget(btn_c)
        dlg.exec()

    def _run_convert_layer_tt63(self):
        lyr = self._get_layer_by_combo(self.cmb_tt63_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp hiện trạng rừng nguồn!")
            return
        gpkg_out = ""
        if self.chk_tt63_save_gpkg.isChecked():
            gpkg_out, _ = QFileDialog.getSaveFileName(
                self, "Lưu lớp chuẩn hóa TT 63/2026 (.gpkg)", f"{lyr.name()}_TT63.gpkg", "GeoPackage (*.gpkg)"
            )
            if not gpkg_out:
                return
        self.lbl_status.setText("⏳ Đang chuẩn hóa lớp sang 15 trạng thái Phụ lục V - TT 63/2026...")
        QApplication.processEvents()
        ok, msg, new_lyr = convert_layer_to_tt63(
            lyr,
            ma_tinh=self.txt_tt63_matinh.text(),
            ma_xa=self.txt_tt63_maxa.text(),
            year=self.spn_tt63_year.value(),
            output_gpkg_path=gpkg_out,
            gen_forest_code=self.chk_tt63_gen_qrcode.isChecked(),
        )
        if ok and new_lyr:
            sc_txt = self.cmb_tt63_scale.currentText().replace("1 :", "").replace(",", "").strip()
            sc_val = int(sc_txt) if sc_txt.isdigit() else 25000
            apply_style_runght_tt63(new_lyr, scale_val=sc_val)
            self._refresh_all_layer_combos()
            idx = self.cmb_tt63_layer.findData(new_lyr.id())
            if idx >= 0:
                self.cmb_tt63_layer.setCurrentIndex(idx)
            self.lbl_status.setText("<span style='color:#2e7d32; font-weight:bold;'>✓</span> Đã chuẩn hóa và tô màu 15 trạng thái TT 63/2026!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    def _run_style_tt63_only(self):
        lyr = self._get_layer_by_combo(self.cmb_tt63_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp hiện trạng rừng!")
            return
        sc_txt = self.cmb_tt63_scale.currentText().replace("1 :", "").replace(",", "").strip()
        sc_val = int(sc_txt) if sc_txt.isdigit() else 25000
        apply_style_runght_tt63(lyr, scale_val=sc_val)
        self.lbl_status.setText("<span style='color:#2e7d32; font-weight:bold;'>✓</span> Đã tô màu 15 trạng thái TT 63/2026!")
        QMessageBox.information(
            self,
            "Thành công",
            f"Đã áp dụng bộ màu & nhãn 15 trạng thái Phụ lục V - Thông tư 63/2026/TT-BNNMT cho lớp '{lyr.name()}' (tỷ lệ 1:{sc_val:,})!",
        )

    def _run_full_bientap_tt63(self):
        lyr = self._get_layer_by_combo(self.cmb_tt63_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp hiện trạng rừng nguồn!")
            return

        self.lbl_status.setText("⏳ Đang thực hiện Biên tập Bản đồ 1-Click theo Thông tư 63/2026/TT-BNNMT...")
        QApplication.processEvents()

        fnames_low = [f.name().lower() for f in lyr.fields()]
        work_lyr = lyr
        if self.chk_tt63_auto_convert.isChecked() and "ma_tt63" not in fnames_low:
            ok_c, _msg_c, conv_lyr = convert_layer_to_tt63(
                lyr,
                ma_tinh=self.txt_tt63_matinh.text(),
                ma_xa=self.txt_tt63_maxa.text(),
                year=self.spn_tt63_year.value(),
                gen_forest_code=self.chk_tt63_gen_qrcode.isChecked(),
            )
            if ok_c and conv_lyr:
                work_lyr = conv_lyr
                self._refresh_all_layer_combos()
                idx = self.cmb_tt63_layer.findData(work_lyr.id())
                if idx >= 0:
                    self.cmb_tt63_layer.setCurrentIndex(idx)

        sc_txt = self.cmb_tt63_scale.currentText().replace("1 :", "").replace(",", "").strip()
        scale_val = int(sc_txt) if sc_txt.isdigit() else 25000
        xa_name = self.txt_tt63_xa.text().strip() or "DON_VI"
        tinh_name = self.txt_tt63_tinh.text().strip()
        year = self.spn_tt63_year.value()
        selected_only = self.chk_tt63_selected_only.isChecked() and work_lyr.selectedFeatureCount() > 0

        try:
            organize_project_layers(QgsProject.instance(), interactive=False)
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi sap xep lop TT63: {err}", "Thai Mapper", Qgis.MessageLevel.Info)

        apply_style_runght_tt63(work_lyr, scale_val=scale_val)

        layers_map = find_project_layers(QgsProject.instance())
        layers_map["runght"] = work_lyr
        tk_kh_src = find_best_tk_kh_source_layer(QgsProject.instance(), fallback_layer=work_lyr)
        create_tieu_khu_labels(tk_kh_src, QgsProject.instance(), scale_val=scale_val)
        create_khoanh_labels(tk_kh_src, QgsProject.instance(), scale_val=scale_val)
        apply_style_boundaries_and_base(layers_map, scale_val=scale_val)
        try:
            optimize_layer_tree_order(QgsProject.instance())
        except Exception as err:
            QgsMessageLog.logMessage(f"Bo qua loi toi uu cay lop TT63: {err}", "Thai Mapper", Qgis.MessageLevel.Info)

        ps_raw63 = self.cmb_tt63_pagesize.currentText().strip()
        page_size63 = "Auto" if "Tự động" in ps_raw63 else ps_raw63.split("(")[0].strip()

        create_daklak_print_layout(
            QgsProject.instance(),
            xa_name,
            year,
            scale_val,
            self.iface,
            tinh_name=tinh_name,
            target_layer=work_lyr,
            selected_only=selected_only,
            page_size=page_size63,
            include_inset_map=True,
            include_north_arrow=True,
            tt63_mode=True,
        )
        self.lbl_status.setText("<span style='color:#2e7d32; font-weight:bold;'>✓</span> Hoàn tất biên tập bản đồ theo TT 63/2026/TT-BNNMT!")
        QMessageBox.information(
            self,
            "Hoàn tất Biên tập TT 63/2026",
            f"Đã biên tập hoàn chỉnh Bản đồ Hiện trạng Rừng theo Thông tư 63/2026/TT-BNNMT & TCVN 11565:2016!\n\n"
            f"• Lớp sử dụng: {work_lyr.name()} (Hệ 15 mã Phụ lục V)\n"
            f"• Đơn vị: {xa_name} ({tinh_name}) | Năm: {year}\n"
            f"• Tỷ lệ bản đồ: 1 : {scale_val:,} (Hệ tọa độ VN-2000)",
        )

    def _run_export_tt63_stats(self):
        lyr = self._get_layer_by_combo(self.cmb_tt63_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn lớp hiện trạng rừng!")
            return
        fpath, _ = QFileDialog.getSaveFileName(
            self,
            "Lưu Biểu thống kê Thông tư 63/2026/TT-BNNMT",
            f"BieuThongKe_TT63_{lyr.name()}.xlsx",
            "Excel Files (*.xlsx);;CSV UTF-8 (*.csv)",
        )
        if not fpath:
            return
        self.lbl_status.setText("⏳ Đang tổng hợp Biểu thống kê 15 trạng thái & độ che phủ theo TT 63/2026...")
        QApplication.processEvents()
        ok, msg = export_tt63_statistics(
            lyr,
            fpath,
            natural_area_ha=self.spn_tt63_nat_area.value(),
            selected_only=self.chk_tt63_selected_only.isChecked(),
        )
        if ok:
            self.lbl_status.setText("<span style='color:#2e7d32; font-weight:bold;'>✓</span> Xuất biểu thống kê TT 63/2026 thành công!")
            QMessageBox.information(self, "Thành công", msg)
        else:
            QMessageBox.critical(self, "Lỗi", msg)

    # --- TAB 5 EVENTS ---
    def _run_export_statistics(self):
        lyr = self._get_layer_by_combo(self.cmb_stat_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn một lớp Vector hợp lệ để xuất thống kê!")
            return

        if self.rb_stat_commune.isChecked():
            stat_type = "COMMUNE"
        elif self.rb_stat_tk_kh.isChecked():
            stat_type = "TK_KHOANH"
        elif self.rb_stat_owner.isChecked():
            stat_type = "BY_OWNER"
        elif self.rb_stat_owner_detail.isChecked():
            stat_type = "BY_OWNER_DETAIL"
        else:
            stat_type = "RAW_LIST"

        filter_field = self.cmb_stat_filter_field.currentData() or None
        filter_vals = list(self._stat_selected_vals) if filter_field else None
        selected_only = self.chk_stat_selected_only.isChecked()

        fpath, _ = QFileDialog.getSaveFileName(
            self, "Lưu bảng thống kê diện tích",
            f"ThongKe_{lyr.name()}.xlsx",
            "Excel Files (*.xlsx);;CSV UTF-8 (*.csv)"
        )
        if fpath:
            self.lbl_status.setText("⏳ Đang tổng hợp và xuất bảng diện tích...")
            QApplication.processEvents()
            ok, msg = export_area_statistics(
                layer=lyr,
                output_path=fpath,
                stat_type=stat_type,
                selected_only=selected_only,
                filter_field=filter_field,
                filter_values=filter_vals,
            )
            if ok:
                self.lbl_status.setText("<span style='color: #2e7d32; font-weight: bold;'>✓</span> Xuất thống kê diện tích thành công!")
                QMessageBox.information(self, "Thành công", msg)
            else:
                QMessageBox.critical(self, "Lỗi", msg)

    def _run_export_kml_kmz(self, is_kmz=True):
        lyr = self._get_layer_by_combo(self.cmb_kml_layer)
        if not lyr:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn một lớp Vector hợp lệ để xuất KML/KMZ!")
            return

        if self.rb_kml_outline.isChecked():
            style_mode = "OUTLINE_ONLY"
        elif self.rb_kml_opaque.isChecked():
            style_mode = "OPAQUE"
        else:
            style_mode = "TRANSPARENT"

        line_col_text = self.cmb_kml_line_color.currentText().lower()
        if "đỏ" in line_col_text:
            outline_color = "RED"
        elif "vàng" in line_col_text:
            outline_color = "YELLOW"
        elif "xanh" in line_col_text:
            outline_color = "CYAN"
        else:
            outline_color = "LDLR"

        filter_field = self.cmb_kml_filter_field.currentData() or None
        filter_vals = list(self._kml_selected_vals) if filter_field else None
        selected_only = self.chk_kml_selected_only.isChecked()
        include_owner = self.chk_kml_include_owner.isChecked()

        ext = ".kmz" if is_kmz else ".kml"
        filter_str = "KMZ Files (*.kmz)" if is_kmz else "KML Files (*.kml)"
        suffix = "_bo_vien" if style_mode == "OUTLINE_ONLY" else ""
        fpath, _ = QFileDialog.getSaveFileName(
            self, f"Lưu file thực địa {ext.upper()}",
            f"ThucDia_{lyr.name()}{suffix}{ext}",
            filter_str
        )
        if fpath:
            self.lbl_status.setText(f"⏳ Đang xuất file {ext.upper()} đi thực địa...")
            QApplication.processEvents()
            ok, msg = export_layer_to_kml_kmz(
                layer=lyr,
                output_path=fpath,
                style_mode=style_mode,
                selected_only=selected_only,
                outline_color=outline_color,
                include_owner_in_name=include_owner,
                filter_field=filter_field,
                filter_values=filter_vals,
            )
            if ok:
                self.lbl_status.setText(f"<span style='color: #2e7d32; font-weight: bold;'>✓</span> Xuất file {ext.upper()} thành công!")
                QMessageBox.information(self, "Thành công", msg)
            else:
                QMessageBox.critical(self, "Lỗi", msg)

# -*- coding: utf-8 -*-
"""
Thai Mapper - Styles Facade Module (Tương thích ngược)
Tác giả / Bản quyền: © Y Thái Niê (ythainie.mt09@gmail.com)
"""

from .core.styler import (
    LDLR_COLOR_MAP,
    get_fallback_color,
    find_project_layers,
    create_ldlr_symbol,
    apply_style_runght,
    apply_style_boundaries_and_base,
    import_thai_mapper_style_to_qgis
)

from .core.labeler import (
    create_tieu_khu_labels,
    create_khoanh_labels
)

def export_tcvn_qml(layer, output_path=None):
    """Xuất file style QML chuẩn TCVN 11565."""
    if not layer or not layer.isValid():
        return False, "Lớp vector không hợp lệ."
    if not output_path:
        import os
        src = layer.source().split("|")[0]
        base_dir = os.path.dirname(src) if os.path.exists(src) else os.path.expanduser("~")
        output_path = os.path.join(base_dir, f"{layer.name()}_TCVN11565.qml")
    try:
        msg, success = layer.saveNamedStyle(output_path)
        if success:
            return True, f"Đã lưu thành công file style QML tại: {output_path}"
        return False, f"Lỗi lưu style QML: {msg}"
    except Exception as e:
        return False, f"Ngoại lệ khi lưu file QML: {str(e)}"

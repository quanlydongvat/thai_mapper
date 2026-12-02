# -*- coding: utf-8 -*-
"""
Thai Mapper - QGIS Plugin
Biên tập bản đồ hiện trạng rừng chuẩn Thông tư 16/2025/TT-BNNMT & TCVN 11565:2016 tỉnh Đắk Lắk.
"""


def classFactory(iface):
    """
    Hàm entrypoint tiêu chuẩn của QGIS Plugin.
    :param iface: Tham chiếu tới QgisInterface
    :return: Thể hiện của lớp ThaiMapper
    """
    from .plugin import ThaiMapper
    return ThaiMapper(iface)

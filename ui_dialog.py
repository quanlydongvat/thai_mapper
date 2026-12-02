# -*- coding: utf-8 -*-
"""
Thai Mapper - UI Dialog Alias Module
Tác giả / Bản quyền: © Y Thái Niê (ythainie.mt09@gmail.com)
Mô tả: Alias chuyển tiếp sang thai_mapper.dialog để đảm bảo tương thích tuyệt đối
       với các cấu trúc gọi tên giao diện.
"""

from .dialog import (
    BatchConvertGpkgDialog,
    MultiRegionAtlasDialog,
    ParcelLabelConfigDialog,
    ThaiMapperDialog,
    TkKhLabelConfigDialog,
)

__all__ = [
    "BatchConvertGpkgDialog",
    "MultiRegionAtlasDialog",
    "ParcelLabelConfigDialog",
    "ThaiMapperDialog",
    "TkKhLabelConfigDialog",
]

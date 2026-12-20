# -*- coding: utf-8 -*-
"""
Thai Mapper - Forest Header Banner Component
Tác giả / Bản quyền: © Y Thái Niê (ythainie.mt09@gmail.com)
Mô tả: Banner nghệ thuật thiên nhiên Lâm nghiệp chuyên nghiệp:
       - Phong cảnh rừng cây xanh mướt đa tầng tán (rừng tự nhiên, thông, đồi núi Tây Nguyên)
       - Đội tuần tra Quản lý Bảo vệ Rừng (3-4 nhân viên bảo vệ rừng đi bộ tuần tra & ngồi nghỉ dưới gốc cây đại ngàn)
       - Hoạt ảnh đàn chim chao liệng nhẹ nhàng trên bầu trời
       - Bố cục cân đối, hiện đại, chuẩn nhận diện ngành Lâm nghiệp Việt Nam
       - Tự động dừng hoạt ảnh khi ẩn/đóng để tối ưu hiệu năng 100%
"""

import math
import os
from qgis.PyQt.QtWidgets import QFrame
from qgis.PyQt.QtGui import (
    QPainter,
    QPainterPath,
    QColor,
    QLinearGradient,
    QFont,
    QPen,
    QBrush,
    QPixmap
)
from qgis.PyQt.QtCore import Qt, QTimer, QPointF, QRectF


class ForestHeaderBanner(QFrame):
    """Banner nghệ thuật rừng cây xanh mướt, đàn chim và đội bảo vệ rừng cho Thai Mapper."""

    def __init__(self, parent=None):
        super(ForestHeaderBanner, self).__init__(parent)
        self._logo_pixmap = None
        base_dir = os.path.dirname(os.path.abspath(__file__))
        for rel in (os.path.join("resources", "icons", "tm_logo.png"), "icon.png"):
            cand = os.path.join(base_dir, rel)
            if os.path.exists(cand):
                px = QPixmap(cand)
                if not px.isNull():
                    self._logo_pixmap = px
                    break
        self.setFixedHeight(80)
        self.setMinimumWidth(760)

        # Trạng thái vị trí đàn chim & hoạt ảnh bước chân tuần tra
        self.bird_x = 420.0
        self.wing_phase = 0.0
        self.walk_phase = 0.0
        self.tree_sway = 0.0

        # Timer hoạt ảnh mượt mà (25-30 FPS)
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._on_animate)
        self.anim_timer.start(40)

    def showEvent(self, event):
        super(ForestHeaderBanner, self).showEvent(event)
        if not self.anim_timer.isActive():
            self.anim_timer.start(40)

    def hideEvent(self, event):
        super(ForestHeaderBanner, self).hideEvent(event)
        if self.anim_timer.isActive():
            self.anim_timer.stop()

    def _on_animate(self):
        """Cập nhật vị trí đàn chim, nhịp bước tuần tra và gió lay tán cây rừng."""
        w = self.width() if self.width() > 100 else 980
        self.bird_x += 1.15
        if self.bird_x > w + 60:
            self.bird_x = max(280.0, w * 0.32)
        self.wing_phase += 0.22
        self.walk_phase += 0.16
        self.tree_sway += 0.06
        self.update()

    def _draw_ancient_tree(self, p, x, y, scale=1.0, sway=0.0):
        """Vẽ cây cổ thụ đại ngàn bóng mát Tây Nguyên."""
        p.save()
        p.translate(x, y)
        p.scale(scale, scale)

        # 1. Thân cây & Rễ cây cổ thụ bám sâu vào triền đồi
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(10, 38, 16))
        trunk = QPainterPath()
        trunk.moveTo(-8, 0)
        trunk.cubicTo(-14, -2, -18, 0, -22, 0)
        trunk.lineTo(-19, -3)
        trunk.cubicTo(-13, -6, -6, -14, -4, -28)
        trunk.lineTo(-16 + sway * 0.5, -42)
        trunk.lineTo(-12 + sway * 0.5, -44)
        trunk.lineTo(-1, -33)
        trunk.lineTo(1 + sway * 0.8, -45)
        trunk.lineTo(5 + sway * 0.8, -44)
        trunk.lineTo(3, -30)
        trunk.lineTo(14 + sway * 0.6, -38)
        trunk.lineTo(17 + sway * 0.6, -35)
        trunk.lineTo(5, -26)
        trunk.cubicTo(6, -14, 14, -6, 20, 0)
        trunk.lineTo(10, 0)
        trunk.closeSubpath()
        p.drawPath(trunk)

        # Vân vỏ cây cổ thụ
        p.setPen(QPen(QColor(24, 78, 36, 170), 0.9))
        p.drawLine(QPointF(-2, -26), QPointF(-4, -6))
        p.drawLine(QPointF(1, -24), QPointF(2, -4))
        p.setPen(Qt.PenStyle.NoPen)

        # 2. Vòm tán lá đa tầng xum xuê râm mát
        # Tầng dưới sẫm màu
        p.setBrush(QColor(14, 62, 27, 235))
        p.drawEllipse(int(-34 + sway * 0.8), -56, 34, 22)
        p.drawEllipse(int(-8 + sway * 1.0), -60, 38, 24)
        p.drawEllipse(int(14 + sway * 0.9), -52, 28, 18)

        # Tầng giữa xanh ngọc lục bảo
        p.setBrush(QColor(26, 115, 52, 235))
        p.drawEllipse(int(-28 + sway * 1.2), -63, 30, 20)
        p.drawEllipse(int(2 + sway * 1.3), -68, 30, 22)
        p.drawEllipse(int(-12 + sway * 1.1), -72, 28, 20)

        # Tầng trên đón ánh nắng Tây Nguyên
        p.setBrush(QColor(52, 175, 84, 220))
        p.drawEllipse(int(-20 + sway * 1.5), -68, 22, 14)
        p.drawEllipse(int(6 + sway * 1.6), -70, 20, 13)
        p.drawEllipse(int(-6 + sway * 1.4), -76, 20, 14)

        p.restore()

    def _draw_ranger_walking(self, p, x, y, scale=1.0, stride_phase=0.0, has_stick=True, has_binoculars=False):
        """Vẽ nhân viên bảo vệ rừng bước đi tuần tra dã chiến (nhịp chân sải bước tự nhiên)."""
        p.save()
        p.translate(x, y)
        p.scale(scale, scale)

        c_body = QColor(6, 32, 14)
        c_highlight = QColor(129, 199, 132, 190)
        c_backpack = QColor(14, 48, 22)
        c_hat = QColor(8, 38, 17)

        # Nhịp nhấp nhô nhẹ của thân người khi bước
        body_dy = -abs(stride_phase) * 0.8

        p.setPen(Qt.PenStyle.NoPen)

        # 1. Ba lô tuần tra sau lưng
        p.setBrush(c_backpack)
        bp = QPainterPath()
        bp.addRoundedRect(-7, -19 + body_dy, 4.5, 9.5, 1.5, 1.5)
        p.drawPath(bp)

        # Dây đeo ba lô
        p.setPen(QPen(c_highlight, 0.6))
        p.drawLine(QPointF(-2.5, -18 + body_dy), QPointF(0.5, -13 + body_dy))
        p.setPen(Qt.PenStyle.NoPen)

        # 2. Thân người (Áo dã chiến kiểm lâm hơi cúi nhẹ khi sải bước)
        p.setBrush(c_body)
        torso = QPainterPath()
        torso.moveTo(-3, -20 + body_dy)
        torso.lineTo(3.5, -19.5 + body_dy)
        torso.lineTo(2.5, -9 + body_dy)
        torso.lineTo(-3.5, -9 + body_dy)
        torso.closeSubpath()
        p.drawPath(torso)

        # 3. Chân bước tuần tra (Stride sải bước dứt khoát)
        leg_f = QPainterPath()
        leg_f.moveTo(1, -9 + body_dy)
        leg_f.lineTo(3.0 + stride_phase * 2.8, -2)
        leg_f.lineTo(2.0 + stride_phase * 2.8, 0)
        leg_f.lineTo(5.5 + stride_phase * 2.8, 0)
        leg_f.lineTo(5.5 + stride_phase * 2.8, -1.8)
        leg_f.lineTo(2.5, -9 + body_dy)
        leg_f.closeSubpath()
        p.drawPath(leg_f)

        leg_b = QPainterPath()
        leg_b.moveTo(-2.5, -9 + body_dy)
        leg_b.lineTo(-4.0 - stride_phase * 2.2, -2)
        leg_b.lineTo(-3.0 - stride_phase * 2.2, 0)
        leg_b.lineTo(-0.8 - stride_phase * 2.2, 0)
        leg_b.lineTo(-1.0, -9 + body_dy)
        leg_b.closeSubpath()
        p.drawPath(leg_b)

        # 4. Cánh tay & Trang bị tuần tra
        if has_binoculars:
            arm = QPainterPath()
            arm.moveTo(1, -18 + body_dy)
            arm.lineTo(5.5, -16 + body_dy)
            arm.lineTo(4.5, -14 + body_dy)
            arm.lineTo(1.5, -14 + body_dy)
            arm.closeSubpath()
            p.drawPath(arm)
            # Ống nhòm
            p.setBrush(QColor(25, 45, 28))
            p.drawRect(int(4.5), int(-18 + body_dy), 3, 2)
        elif has_stick:
            arm = QPainterPath()
            arm.moveTo(1, -18 + body_dy)
            arm.lineTo(4 + stride_phase * 0.8, -12 + body_dy)
            arm.lineTo(2.5 + stride_phase * 0.8, -11 + body_dy)
            arm.lineTo(-0.5, -15 + body_dy)
            arm.closeSubpath()
            p.drawPath(arm)
            # Gậy tuần tra
            p.setPen(QPen(QColor(180, 220, 180, 220), 1.0))
            p.drawLine(QPointF(4 + stride_phase * 0.8, -14 + body_dy), QPointF(7 + stride_phase * 1.2, 0))
            p.setPen(Qt.PenStyle.NoPen)
        else:
            arm = QPainterPath()
            arm.moveTo(1, -18 + body_dy)
            arm.lineTo(3.5 - stride_phase * 1.5, -12 + body_dy)
            arm.lineTo(2.0 - stride_phase * 1.5, -11 + body_dy)
            arm.lineTo(0, -16 + body_dy)
            arm.closeSubpath()
            p.drawPath(arm)

        # 5. Đầu và Nón tai bèo đặc trưng kiểm lâm
        p.setBrush(c_body)
        p.drawEllipse(QPointF(0, -22.5 + body_dy), 2.7, 3.0)

        # Nón tai bèo
        p.setBrush(c_hat)
        hat_crown = QPainterPath()
        hat_crown.addRoundedRect(-3.5, -27 + body_dy, 7, 3.5, 1.2, 1.2)
        p.drawPath(hat_crown)

        hat_brim = QPainterPath()
        hat_brim.moveTo(-6.5, -23.5 + body_dy)
        hat_brim.cubicTo(-2, -25.0 + body_dy, 2, -25.0 + body_dy, 6.5, -23.5 + body_dy)
        hat_brim.cubicTo(3, -22.5 + body_dy, -3, -22.5 + body_dy, -6.5, -23.5 + body_dy)
        hat_brim.closeSubpath()
        p.drawPath(hat_brim)

        # Viền sáng highlight
        p.setPen(QPen(c_highlight, 0.7))
        p.drawLine(QPointF(-3, -27 + body_dy), QPointF(3, -27 + body_dy))
        p.drawLine(QPointF(-6, -23.5 + body_dy), QPointF(6, -23.5 + body_dy))

        p.restore()

    def _draw_ranger_resting(self, p, x, y, scale=1.0, facing_right=True):
        """Vẽ nhân viên bảo vệ rừng ngồi nghỉ dưới gốc cây, ngắm cảnh rừng."""
        p.save()
        p.translate(x, y)
        if not facing_right:
            p.scale(-1, 1)
        p.scale(scale, scale)

        c_body = QColor(6, 32, 14)
        c_highlight = QColor(129, 199, 132, 190)
        c_backpack = QColor(14, 48, 22)
        c_hat = QColor(8, 38, 17)

        p.setPen(Qt.PenStyle.NoPen)

        # Ba lô đặt cạnh hoặc tựa sau lưng
        p.setBrush(c_backpack)
        bp = QPainterPath()
        bp.addRoundedRect(-9, -10, 5.5, 10, 1.5, 1.5)
        p.drawPath(bp)

        # Thân người ngồi hơi tựa
        p.setBrush(c_body)
        torso = QPainterPath()
        torso.moveTo(-3, -15)
        torso.lineTo(3, -14.5)
        torso.lineTo(2, -5)
        torso.lineTo(-3, -5)
        torso.closeSubpath()
        p.drawPath(torso)

        # Đùi & cẳng chân ngồi co gối tự nhiên
        legs = QPainterPath()
        legs.moveTo(2, -5)
        legs.lineTo(7, -6)
        legs.lineTo(7.5, 0)
        legs.lineTo(5.5, 0)
        legs.lineTo(5, -3.5)
        legs.lineTo(-1, -3)
        legs.closeSubpath()
        p.drawPath(legs)

        # Tay đặt lên đầu gối
        arm = QPainterPath()
        arm.moveTo(1, -13)
        arm.lineTo(6, -7)
        arm.lineTo(5, -6)
        arm.lineTo(0, -11)
        arm.closeSubpath()
        p.drawPath(arm)

        # Đầu & Nón tai bèo
        p.drawEllipse(QPointF(0, -17.5), 2.5, 2.8)

        hat_crown = QPainterPath()
        hat_crown.addRoundedRect(-3, -22, 6, 3.2, 1.2, 1.2)
        p.drawPath(hat_crown)

        hat_brim = QPainterPath()
        hat_brim.moveTo(-6, -18.8)
        hat_brim.cubicTo(-2, -20.2, 2, -20.2, 6, -18.8)
        hat_brim.cubicTo(3, -17.8, -3, -17.8, -6, -18.8)
        hat_brim.closeSubpath()
        p.drawPath(hat_brim)

        # Highlight
        p.setPen(QPen(c_highlight, 0.7))
        p.drawLine(QPointF(-2.5, -22), QPointF(2.5, -22))
        p.drawLine(QPointF(-5.5, -18.8), QPointF(5.5, -18.8))

        # Gậy tựa bên cạnh
        p.setPen(QPen(QColor(180, 220, 180, 200), 1.0))
        p.drawLine(QPointF(-4, -14), QPointF(-7, 0))

        p.restore()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        w = self.width()
        h = self.height()

        # 1. Khung viền bo tròn góc & Bầu trời Lâm nghiệp sâu thẳm
        clip_path = QPainterPath()
        clip_path.addRoundedRect(0, 0, w, h, 10, 10)
        p.setClipPath(clip_path)

        # Nền gradient xanh ngọc lục bảo rừng già
        sky_grad = QLinearGradient(0, 0, w, h)
        sky_grad.setColorAt(0.0, QColor("#082410"))
        sky_grad.setColorAt(0.35, QColor("#0e3c1b"))
        sky_grad.setColorAt(0.70, QColor("#175628"))
        sky_grad.setColorAt(1.0, QColor("#226935"))
        p.fillRect(0, 0, w, h, sky_grad)

        # 2. Vầng thái dương / Ánh ban mai Tây Nguyên (Góc phải trên)
        sun_grad = QLinearGradient(w - 200, -20, w - 80, 80)
        sun_grad.setColorAt(0.0, QColor(255, 250, 205, 55))
        sun_grad.setColorAt(0.5, QColor(200, 255, 210, 25))
        sun_grad.setColorAt(1.0, QColor(200, 255, 210, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(sun_grad)
        p.drawEllipse(int(w - 240), -40, 180, 180)

        # 3. Dãy đồi núi Tây Nguyên chập chùng xa xa (Lớp núi 1 - Rêu sương)
        p.setBrush(QColor(14, 58, 29, 150))
        mount1 = QPainterPath()
        mount1.moveTo(0, h)
        mount1.lineTo(0, h - 26)
        mount1.cubicTo(w * 0.18, h - 42, w * 0.35, h - 16, w * 0.52, h - 34)
        mount1.cubicTo(w * 0.68, h - 48, w * 0.84, h - 20, w, h - 36)
        mount1.lineTo(w, h)
        mount1.closeSubpath()
        p.drawPath(mount1)

        # 4. Dãy đồi núi xanh biếc gần hơn (Lớp núi 2)
        p.setBrush(QColor(19, 78, 38, 175))
        mount2 = QPainterPath()
        mount2.moveTo(0, h)
        mount2.lineTo(0, h - 16)
        mount2.cubicTo(w * 0.22, h - 30, w * 0.42, h - 10, w * 0.65, h - 24)
        mount2.cubicTo(w * 0.82, h - 35, w * 0.94, h - 14, w, h - 20)
        mount2.lineTo(w, h)
        mount2.closeSubpath()
        p.drawPath(mount2)

        # 5. Rừng cây xanh mướt đa tầng tán nhấp nhô ven chân trời
        p.setPen(Qt.PenStyle.NoPen)

        # 5.1. Tầng cây xa (Xanh thẫm đan xen thông và sa mộc)
        p.setBrush(QColor(22, 95, 45, 215))
        step_far = 24
        start_x = int(w * 0.32)
        for x in range(start_x, w + 30, step_far):
            tree_h = 22 + ((x * 19) % 18)
            tp = QPainterPath()
            tp.moveTo(x, h)
            tp.lineTo(x + step_far * 0.5, h - tree_h)
            tp.lineTo(x + step_far, h)
            tp.closeSubpath()
            p.drawPath(tp)

        # 5.2. Tầng cây gần (Xanh lục bảo mướt mắt, đan xen tán thông và tán tròn rừng nhiệt đới)
        p.setBrush(QColor(36, 148, 68, 235))
        step_near = 20
        start_near = int(w * 0.36)
        for x in range(start_near, w + 25, step_near):
            tree_h = 15 + ((x * 23) % 16)
            tp = QPainterPath()
            tp.moveTo(x, h)
            tp.lineTo(x + step_near * 0.5, h - tree_h)
            tp.lineTo(x + step_near, h)
            tp.closeSubpath()
            p.drawPath(tp)

            # Tán rừng xanh non xen kẽ
            if (x // step_near) % 2 == 1:
                p.setBrush(QColor(52, 185, 88, 210))
                p.drawEllipse(int(x - 3), int(h - tree_h * 0.72), int(step_near * 0.85), int(tree_h * 0.72))
                p.setBrush(QColor(36, 148, 68, 235))

        # 6. Triền đồi / Lối mòn tuần tra uốn lượn ven rừng
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(24, 105, 48, 245))
        trail = QPainterPath()
        trail_start_x = max(int(w * 0.45), 480)
        trail.moveTo(trail_start_x, h)
        trail.cubicTo(trail_start_x + 90, h - 14, w - 260, h - 10, w - 160, h)
        trail.lineTo(w - 160, h)
        trail.closeSubpath()
        p.drawPath(trail)

        # 7. CÂY CỔ THỤ ĐẠI NGÀN & ĐỘI TUẦN TRA BẢO VỆ RỪNG (3-4 người)
        badge_w = 205
        badge_x = w - badge_w - 16
        available_w = badge_x - 510

        sway = math.sin(self.tree_sway) * 0.8

        if available_w >= 130:
            # Vị trí cây cổ thụ bóng mát Tây Nguyên bên phải
            tree_x = int(badge_x - 36)
            tree_y = h - 6
            self._draw_ancient_tree(p, tree_x, tree_y, scale=1.0, sway=sway)

            # Đồng chí 4: Ngồi nghỉ thư thái dưới bóng cây cổ thụ đại ngàn
            self._draw_ranger_resting(p, tree_x - 18, h - 7, scale=1.02, facing_right=False)

            # 3 đồng chí sải bước tuần tra rừng dã chiến
            stride1 = math.sin(self.walk_phase)
            stride2 = math.sin(self.walk_phase + 1.2)
            stride3 = math.sin(self.walk_phase + 2.4)

            # Đồng chí 3: Đi sau, sải bước dứt khoát với ba lô
            r3_x = tree_x - 56
            self._draw_ranger_walking(p, r3_x, h - 8, scale=1.00, stride_phase=stride3, has_stick=False)

            # Đồng chí 2: Cầm ống nhòm quan sát vòm rừng
            r2_x = tree_x - 94
            if r2_x > 515:
                self._draw_ranger_walking(p, r2_x, h - 9, scale=1.02, stride_phase=stride2, has_stick=False, has_binoculars=True)

            # Đồng chí 1: Đi đầu tiên, tay cầm gậy tuần tra leo dốc
            r1_x = tree_x - 132
            if r1_x > 515:
                self._draw_ranger_walking(p, r1_x, h - 8, scale=1.05, stride_phase=stride1, has_stick=True)

        elif available_w >= 70:
            # Khi cửa sổ thu hẹp: hiển thị cây và 2 đồng chí bảo vệ rừng
            tree_x = int(badge_x - 28)
            self._draw_ancient_tree(p, tree_x, h - 6, scale=0.9, sway=sway)
            self._draw_ranger_resting(p, tree_x - 16, h - 7, scale=0.95, facing_right=False)
            stride1 = math.sin(self.walk_phase)
            r1_x = tree_x - 48
            if r1_x > 515:
                self._draw_ranger_walking(p, r1_x, h - 8, scale=0.95, stride_phase=stride1, has_stick=True)

        # 8. Hoạt ảnh Đàn chim chao liệng trên bầu trời rừng xanh
        wing_dy = math.sin(self.wing_phase) * 3.6
        birds = [
            (self.bird_x, 22.0, 1.0, wing_dy),
            (self.bird_x - 36.0, 29.0, 0.78, math.sin(self.wing_phase + 0.85) * 3.0),
            (self.bird_x - 68.0, 17.0, 0.65, math.sin(self.wing_phase + 1.7) * 2.5),
            (self.bird_x - 102.0, 34.0, 0.55, math.sin(self.wing_phase + 2.5) * 2.1),
        ]

        bird_pen = QPen(QColor(245, 255, 245, 230))
        bird_pen.setWidthF(1.7)
        bird_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(bird_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        for bx, by, scale, wdy in birds:
            if -40 <= bx <= w + 40:
                bp = QPainterPath()
                bp.moveTo(bx - 12.0 * scale, by + wdy * scale)
                bp.quadTo(bx - 6.0 * scale, by - 6.5 * scale + wdy * 0.5 * scale, bx, by)
                bp.quadTo(bx + 6.0 * scale, by - 6.5 * scale + wdy * 0.5 * scale, bx + 12.0 * scale, by + wdy * scale)
                p.drawPath(bp)

        # 9. Viền sáng bóng bẩy viền ngoài Header Banner
        p.setPen(QPen(QColor(129, 212, 150, 100), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(1, 1, w - 2, h - 2, 9, 9)

        # 10. Logo Chính thức T&M (Trong suốt, không khung nền trắng, không viền)
        logo_rect = QRectF(14, 12, 56, 56)
        if self._logo_pixmap is not None:
            clip_path = QPainterPath()
            clip_path.addRoundedRect(logo_rect, 10, 10)
            p.save()
            p.setClipPath(clip_path)
            p.drawPixmap(logo_rect.toRect(), self._logo_pixmap)
            p.restore()
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#81c784"))
            t_icon = QPainterPath()
            t_icon.moveTo(42, 18)
            t_icon.lineTo(27, 41)
            t_icon.lineTo(34, 41)
            t_icon.lineTo(24, 55)
            t_icon.lineTo(39, 55)
            t_icon.lineTo(39, 61)
            t_icon.lineTo(45, 61)
            t_icon.lineTo(45, 55)
            t_icon.lineTo(60, 55)
            t_icon.lineTo(50, 41)
            t_icon.lineTo(57, 41)
            t_icon.closeSubpath()
            p.drawPath(t_icon)

        # 11. Tiêu đề thương hiệu THAI MAPPER
        p.setPen(QColor("#ffffff"))
        title_font = QFont("Segoe UI", 14)
        title_font.setBold(True)
        title_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
        p.setFont(title_font)
        p.drawText(80, 32, "THAI MAPPER")

        # Huy hiệu PRO v3.4.0
        pro_rect_x = 222
        pro_rect_y = 17
        p.setBrush(QColor(255, 255, 255, 45))
        p.setPen(QPen(QColor(165, 214, 167, 140), 1))
        p.drawRoundedRect(pro_rect_x, pro_rect_y, 66, 19, 9, 9)

        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.setPen(QColor("#e8f5e9"))
        p.drawText(pro_rect_x + 8, pro_rect_y + 14, "PRO v3.4.0")

        # Phụ đề 1: Chức năng cốt lõi
        sub1_font = QFont("Segoe UI", 9)
        sub1_font.setWeight(QFont.Weight.DemiBold)
        p.setFont(sub1_font)
        p.setPen(QColor("#c8e6c9"))
        p.drawText(80, 49, "Công cụ Biên tập Bản đồ & Theo dõi Diễn biến Rừng trên QGIS")

        # Phụ đề 2: Tiêu chuẩn quốc gia
        sub2_font = QFont("Segoe UI", 8)
        p.setFont(sub2_font)
        p.setPen(QColor("#a5d6a7"))
        p.drawText(80, 64, "Áp dụng: TT 63/2026/TT-BNNMT | TT 16/2025 | TCVN 11565:2016 | VN-2000")

        # 12. Huy hiệu Cân đối Bên phải (Glassmorphism Tag)
        badge_h = 32
        badge_y = 24

        p.setBrush(QColor(8, 38, 18, 165))
        p.setPen(QPen(QColor(129, 199, 132, 110), 1))
        p.drawRoundedRect(badge_x, badge_y, badge_w, badge_h, 16, 16)

        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.setPen(QColor("#f1f8e9"))
        p.drawText(badge_x + 12, badge_y + 20, "🌲  LÂM NGHIỆP VIỆT NAM  🌲")

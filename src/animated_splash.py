"""动画启动画面模块

功能:
- 带有动画效果的启动画面
- 渐变背景动画
- 文字淡入淡出效果
- 进度条动画
- 现代化视觉效果

作者: Choyeon
版本: 1.0.0
"""

import math
from PySide6.QtWidgets import QSplashScreen, QProgressBar, QVBoxLayout, QWidget, QLabel
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect, Signal
from PySide6.QtGui import (
    QPixmap, QPainter, QColor, QFont, QLinearGradient, 
    QBrush, QPen, QRadialGradient, QFontMetrics
)

class AnimatedSplashScreen(QSplashScreen):
    """带动画效果的启动画面"""
    
    # 自定义信号
    animation_finished = Signal()
    
    def __init__(self, width=500, height=350):
        """初始化动画启动画面
        
        Args:
            width: 启动画面宽度
            height: 启动画面高度
        """
        # 创建透明背景的pixmap
        pixmap = QPixmap(width, height)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        super().__init__(pixmap)
        
        # 设置窗口属性
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint | 
            Qt.WindowType.SplashScreen |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # 动画参数
        self.width = width
        self.height = height
        self.animation_progress = 0.0
        self.text_opacity = 0.0
        self.gradient_offset = 0.0
        self.pulse_scale = 1.0
        
        # 文本内容
        self.title_text = "诛仙世界DBM工具"
        self.subtitle_text = "副本团长助手"
        self.status_text = "正在启动..."
        self.version_text = "v1.0.0"
        
        # 设置动画定时器
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.update_animation)
        self.animation_timer.start(16)  # 约60FPS
        
        # 动画阶段控制
        self.animation_stage = 0
        self.stage_timer = QTimer()
        self.stage_timer.timeout.connect(self.next_stage)
        self.stage_timer.start(800)  # 每800ms切换一个阶段
        
    def update_animation(self):
        """更新动画状态"""
        # 更新动画进度
        self.animation_progress += 0.02
        if self.animation_progress > 1.0:
            self.animation_progress = 0.0
            
        # 更新渐变偏移
        self.gradient_offset += 0.01
        if self.gradient_offset > 1.0:
            self.gradient_offset = 0.0
            
        # 更新脉冲缩放
        self.pulse_scale = 1.0 + 0.1 * math.sin(self.animation_progress * math.pi * 4)
        
        # 根据动画阶段更新文字透明度
        if self.animation_stage == 0:
            # 淡入阶段
            self.text_opacity = min(1.0, self.text_opacity + 0.03)
        elif self.animation_stage == 1:
            # 保持阶段
            self.text_opacity = 1.0
        elif self.animation_stage == 2:
            # 脉冲阶段
            self.text_opacity = 0.8 + 0.2 * math.sin(self.animation_progress * math.pi * 6)
        
        # 重绘
        self.update()
        
    def next_stage(self):
        """切换到下一个动画阶段"""
        self.animation_stage += 1
        if self.animation_stage > 2:
            self.animation_stage = 2  # 保持在脉冲阶段
            
    def paintEvent(self, event):
        """绘制启动画面"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 绘制背景渐变
        self.draw_background(painter)
        
        # 绘制装饰元素
        self.draw_decorations(painter)
        
        # 绘制文字
        self.draw_text(painter)
        
        # 绘制进度指示器
        self.draw_progress_indicator(painter)
        
        painter.end()
        
    def draw_background(self, painter):
        """绘制动画背景"""
        # 创建径向渐变背景
        gradient = QRadialGradient(self.width/2, self.height/2, self.width/2)
        
        # 动态颜色变化
        color1 = QColor(45, 45, 48, 240)  # 深色中心
        color2 = QColor(25, 25, 28, 200)  # 更深的边缘
        color3 = QColor(15, 15, 18, 180)  # 最深的外围
        
        gradient.setColorAt(0.0, color1)
        gradient.setColorAt(0.7, color2)
        gradient.setColorAt(1.0, color3)
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, self.width, self.height, 15, 15)
        
        # 添加边框光效
        border_gradient = QLinearGradient(0, 0, self.width, 0)
        border_color = QColor(100, 150, 255, int(100 * (0.5 + 0.5 * math.sin(self.animation_progress * math.pi * 2))))
        border_gradient.setColorAt(0.0, Qt.GlobalColor.transparent)
        border_gradient.setColorAt(0.5, border_color)
        border_gradient.setColorAt(1.0, Qt.GlobalColor.transparent)
        
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(border_gradient), 2))
        painter.drawRoundedRect(1, 1, self.width-2, self.height-2, 15, 15)
        
    def draw_decorations(self, painter):
        """绘制装饰元素"""
        # 绘制中央Logo区域
        self.draw_logo(painter)
        
        # 绘制旋转的装饰圆环
        painter.save()
        painter.translate(self.width/2, self.height/2 - 50)
        painter.rotate(self.animation_progress * 360)
        
        # 外圆环
        painter.setBrush(Qt.BrushStyle.NoBrush)
        pen = QPen(QColor(100, 150, 255, int(80 * self.text_opacity)), 2)
        painter.setPen(pen)
        painter.drawEllipse(-45, -45, 90, 90)
        
        # 中圆环
        pen = QPen(QColor(150, 200, 255, int(120 * self.text_opacity)), 1.5)
        painter.setPen(pen)
        painter.drawEllipse(-30, -30, 60, 60)
        
        # 内圆环
        pen = QPen(QColor(200, 220, 255, int(150 * self.text_opacity)), 1)
        painter.setPen(pen)
        painter.drawEllipse(-18, -18, 36, 36)
        
        painter.restore()
        
        # 绘制浮动粒子效果
        for i in range(12):
            angle = (self.animation_progress * 2 * math.pi) + (i * math.pi / 6)
            radius = 70 + 10 * math.sin(self.animation_progress * math.pi * 3 + i)
            x = self.width/2 + radius * math.cos(angle)
            y = self.height/2 - 50 + radius * math.sin(angle) * 0.6
            
            opacity = int(120 * self.text_opacity * (0.4 + 0.6 * math.sin(angle + self.animation_progress * math.pi * 2)))
            size = 2 + int(2 * math.sin(angle * 2 + self.animation_progress * math.pi * 4))
            
            # 渐变色粒子
            if i % 3 == 0:
                color = QColor(120, 180, 255, opacity)
            elif i % 3 == 1:
                color = QColor(150, 200, 255, opacity)
            else:
                color = QColor(100, 160, 255, opacity)
            
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(int(x-size/2), int(y-size/2), size, size)
            
    def draw_logo(self, painter):
        """绘制Logo图标"""
        painter.save()
        
        # Logo位置
        logo_x = self.width/2
        logo_y = self.height/2 - 50
        logo_size = int(24 * self.pulse_scale)
        
        # 绘制简化的剑形Logo
        painter.translate(logo_x, logo_y)
        
        # Logo渐变色
        logo_gradient = QLinearGradient(0, -logo_size, 0, logo_size)
        logo_gradient.setColorAt(0.0, QColor(255, 255, 255, int(200 * self.text_opacity)))
        logo_gradient.setColorAt(0.5, QColor(150, 200, 255, int(255 * self.text_opacity)))
        logo_gradient.setColorAt(1.0, QColor(100, 150, 255, int(180 * self.text_opacity)))
        
        painter.setBrush(QBrush(logo_gradient))
        painter.setPen(QPen(QColor(255, 255, 255, int(100 * self.text_opacity)), 1))
        
        # 绘制剑身
        sword_points = [
            (0, -logo_size),
            (-3, -logo_size + 8),
            (-2, logo_size - 8),
            (-6, logo_size - 6),
            (-6, logo_size - 2),
            (6, logo_size - 2),
            (6, logo_size - 6),
            (2, logo_size - 8),
            (3, -logo_size + 8)
        ]
        
        from PySide6.QtGui import QPolygon
        from PySide6.QtCore import QPoint
        
        polygon = QPolygon([QPoint(int(x), int(y)) for x, y in sword_points])
        painter.drawPolygon(polygon)
        
        painter.restore()
            
    def draw_text(self, painter):
        """绘制文字内容"""
        painter.save()
        
        # 应用文字透明度
        painter.setOpacity(self.text_opacity)
        
        # 统一边距设置
        margin = 40
        
        # 绘制主标题
        title_font = QFont("Microsoft YaHei", 26, QFont.Weight.Bold)
        painter.setFont(title_font)
        
        # 主标题颜色渐变
        title_gradient = QLinearGradient(0, 0, self.width, 0)
        title_gradient.setColorAt(0.0, QColor(255, 255, 255))
        title_gradient.setColorAt(1.0, QColor(200, 230, 255))
        painter.setPen(QPen(QBrush(title_gradient), 1))
        
        title_rect = QRect(margin, self.height//2 - 10, self.width - 2*margin, 45)
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignCenter, self.title_text)
        
        # 绘制副标题
        subtitle_font = QFont("Microsoft YaHei", 15, QFont.Weight.Normal)
        painter.setFont(subtitle_font)
        painter.setPen(QColor(180, 200, 220, int(255 * self.text_opacity)))
        
        subtitle_rect = QRect(margin, self.height//2 + 40, self.width - 2*margin, 35)
        painter.drawText(subtitle_rect, Qt.AlignmentFlag.AlignCenter, self.subtitle_text)
        
        # 绘制版本信息
        version_font = QFont("Microsoft YaHei", 11, QFont.Weight.Normal)
        painter.setFont(version_font)
        painter.setPen(QColor(120, 140, 160, int(180 * self.text_opacity)))
        
        version_rect = QRect(margin, self.height//2 + 75, self.width - 2*margin, 25)
        painter.drawText(version_rect, Qt.AlignmentFlag.AlignCenter, self.version_text)
        
        # 绘制状态文字（放在进度条下方，增加间距）
        status_font = QFont("Microsoft YaHei", 13, QFont.Weight.Normal)
        painter.setFont(status_font)
        
        # 状态文字闪烁效果
        status_opacity = 0.7 + 0.3 * math.sin(self.animation_progress * math.pi * 3)
        painter.setPen(QColor(150, 180, 200, int(255 * status_opacity * self.text_opacity)))
        
        # 状态文字位置：在进度条下方，统一边距
        status_rect = QRect(margin, self.height - 60, self.width - 2*margin, 30)
        painter.drawText(status_rect, Qt.AlignmentFlag.AlignCenter, self.status_text)
        
        painter.restore()
        
    def draw_progress_indicator(self, painter):
        """绘制进度指示器"""
        painter.save()
        
        # 统一边距设置
        margin = 40
        
        # 进度条位置和尺寸（放在状态文字上方）
        progress_width = 240
        progress_height = 6
        progress_x = (self.width - progress_width) // 2
        progress_y = self.height - 100  # 放在状态文字上方，留出足够间距
        
        # 绘制进度条背景
        painter.setBrush(QBrush(QColor(50, 50, 50, 180)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(progress_x, progress_y, progress_width, progress_height, 3, 3)
        
        # 绘制进度条前景（动画效果）
        progress_gradient = QLinearGradient(progress_x, 0, progress_x + progress_width, 0)
        progress_gradient.setColorAt(0.0, QColor(80, 140, 255))
        progress_gradient.setColorAt(0.5, QColor(120, 180, 255))
        progress_gradient.setColorAt(1.0, QColor(80, 140, 255))
        
        # 计算当前进度（循环动画）
        current_progress = (math.sin(self.animation_progress * math.pi * 2) + 1) / 2
        progress_fill_width = int(progress_width * current_progress)
        
        painter.setBrush(QBrush(progress_gradient))
        painter.drawRoundedRect(progress_x, progress_y, progress_fill_width, progress_height, 3, 3)
        
        # 添加进度条光晕效果
        if progress_fill_width > 0:
            glow_gradient = QRadialGradient(progress_x + progress_fill_width, progress_y + progress_height//2, 15)
            glow_gradient.setColorAt(0.0, QColor(120, 180, 255, 100))
            glow_gradient.setColorAt(1.0, QColor(120, 180, 255, 0))
            painter.setBrush(QBrush(glow_gradient))
            painter.drawEllipse(progress_x + progress_fill_width - 8, progress_y - 4, 16, progress_height + 8)
        
        painter.restore()
        
    def set_status_text(self, text):
        """设置状态文字
        
        Args:
            text: 状态文字内容
        """
        self.status_text = text
        self.update()
    
    def set_progress(self, progress, status_text=""):
        """设置进度和状态文字
        
        Args:
            progress: 进度值 (0-100)
            status_text: 状态文字内容
        """
        self.progress = max(0, min(100, progress))  # 确保进度在0-100范围内
        if status_text:
            self.status_text = status_text
        self.update()
        
    def close_with_fade(self):
        """淡出关闭动画"""
        # 立即关闭，不使用淡出动画，避免滞留
        self.close_immediately()
        
    def start_fade_out(self):
        """开始淡出动画"""
        self.animation_timer.stop()
        self.stage_timer.stop()
        
        # 创建淡出动画
        self.fade_timer = QTimer()
        self.fade_timer.timeout.connect(self.fade_out)
        self.fade_opacity = 1.0
        self.fade_timer.start(16)
        
    def fade_out(self):
        """执行淡出效果"""
        self.fade_opacity -= 0.03  # 减慢淡出速度，使过渡更平滑
        if self.fade_opacity <= 0:
            self.fade_timer.stop()
            self.close()
            self.animation_finished.emit()
        else:
            self.setWindowOpacity(self.fade_opacity)
            
    def close_immediately(self):
        """立即关闭启动画面"""
        # 停止所有定时器
        if hasattr(self, 'animation_timer'):
            self.animation_timer.stop()
        if hasattr(self, 'stage_timer'):
            self.stage_timer.stop()
        if hasattr(self, 'fade_timer'):
            self.fade_timer.stop()
        
        # 隐藏窗口并销毁
        self.hide()
        self.deleteLater()
        self.animation_finished.emit()
    
    def closeEvent(self, event):
        """关闭事件处理"""
        if hasattr(self, 'animation_timer'):
            self.animation_timer.stop()
        if hasattr(self, 'stage_timer'):
            self.stage_timer.stop()
        if hasattr(self, 'fade_timer'):
            self.fade_timer.stop()
        
        # 确保窗口被彻底销毁
        self.deleteLater()
        super().closeEvent(event)
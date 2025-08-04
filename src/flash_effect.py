"""屏幕闪烁特效模块

本模块实现了DBM系统的视觉提示功能，通过屏幕边缘的红色闪烁效果来提醒玩家。
主要功能包括:
- 全屏透明窗口覆盖
- 屏幕边缘红色闪烁特效
- 可配置的闪烁宽度、颜色和透明度
- 平滑的淡入淡出动画
- 非侵入式设计，不影响游戏操作
- 多显示器支持

技术特性:
- Qt属性动画系统
- 透明窗口和自定义绘制
- 窗口置顶和输入穿透
- 单例模式管理

作者: Choyeon
版本: 1.0.0
"""

import logging
from PySide6.QtCore import QTimer, QPropertyAnimation, QEasingCurve, Property, QObject
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtGui import QPainter, QColor, QPen, QBrush
from PySide6.QtCore import Qt, QRect
from typing import Tuple

class FlashWidget(QWidget):
    """闪烁特效窗口"""
    
    def __init__(self):
        super().__init__()
        self._opacity = 0.0
        self._flash_width = 10  # 红光宽度(像素)
        self._flash_color = QColor(255, 0, 0, 200)  # 红色，带透明度
        
        # 设置窗口属性
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        
        # 设置为全屏
        screen = QApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.geometry())
        
        self.logger = logging.getLogger("FlashWidget")
    
    @Property(float)
    def opacity(self):
        return self._opacity
    
    @opacity.setter
    def opacity(self, value):
        self._opacity = value
        self.update()  # 触发重绘
    
    def set_flash_config(self, width: int, color: QColor):
        """设置闪烁配置"""
        self._flash_width = width
        self._flash_color = color
        self.update()
    
    def paintEvent(self, event):
        """绘制闪烁效果"""
        if self._opacity <= 0:
            return
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 设置颜色和透明度
        color = QColor(self._flash_color)
        color.setAlphaF(self._opacity)
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.PenStyle.NoPen)
        
        # 获取窗口尺寸
        rect = self.rect()
        width = rect.width()
        height = rect.height()
        
        # 绘制四个边缘的红光条
        # 上边
        painter.drawRect(0, 0, width, self._flash_width)
        
        # 下边
        painter.drawRect(0, height - self._flash_width, width, self._flash_width)
        
        # 左边
        painter.drawRect(0, 0, self._flash_width, height)
        
        # 右边
        painter.drawRect(width - self._flash_width, 0, self._flash_width, height)

class FlashEffect(QObject):
    """屏幕闪烁特效管理器"""
    
    def __init__(self):
        super().__init__()
        self.flash_widget = FlashWidget()
        self.animation = None
        self.flash_timer = QTimer()
        self.flash_timer.timeout.connect(self._stop_flash)
        
        # 闪烁配置
        self.flash_duration = 2000  # 闪烁持续时间(毫秒)
        self.flash_width = 10       # 红光宽度(像素)
        self.flash_opacity = 0.8    # 最大透明度
        
        self.logger = logging.getLogger("FlashEffect")
    
    def set_flash_config(self, width: int = 10, opacity: float = 0.8, duration: int = 2000):
        """设置闪烁配置"""
        self.flash_width = width
        self.flash_opacity = opacity
        self.flash_duration = duration
        
        # 更新闪烁颜色
        color = QColor(255, 0, 0, int(255 * opacity))
        self.flash_widget.set_flash_config(width, color)
        
        self.logger.info(f"闪烁配置更新: width={width}, opacity={opacity}, duration={duration}")
    
    def start_flash(self):
        """开始闪烁"""
        try:
            # 停止当前动画
            self._stop_flash()
            
            # 显示闪烁窗口
            self.flash_widget.show()
            self.flash_widget.raise_()
            
            # 创建透明度动画
            self.animation = QPropertyAnimation(self.flash_widget, b"opacity")
            self.animation.setDuration(500)  # 动画持续时间
            self.animation.setStartValue(0.0)
            self.animation.setEndValue(self.flash_opacity)
            self.animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
            
            # 设置循环动画（闪烁效果）
            self.animation.setLoopCount(4)  # 闪烁4次
            self.animation.finished.connect(self._on_animation_finished)
            
            # 开始动画
            self.animation.start()
            
            # 设置总持续时间定时器
            self.flash_timer.start(self.flash_duration)
            
            self.logger.info("开始屏幕闪烁特效")
            
        except Exception as e:
            self.logger.error(f"启动闪烁特效失败: {e}")
    
    def _stop_flash(self):
        """停止闪烁"""
        try:
            # 停止定时器
            self.flash_timer.stop()
            
            # 停止动画
            if self.animation:
                self.animation.stop()
                self.animation = None
            
            # 隐藏窗口
            self.flash_widget.hide()
            self.flash_widget.opacity = 0.0
            
        except Exception as e:
            self.logger.error(f"停止闪烁特效失败: {e}")
    
    def _on_animation_finished(self):
        """动画完成回调"""
        # 创建反向动画（淡出）
        if self.animation:
            self.animation.setStartValue(self.flash_opacity)
            self.animation.setEndValue(0.0)
            self.animation.setLoopCount(1)
            self.animation.finished.disconnect()
            self.animation.finished.connect(self._hide_flash)
            self.animation.start()
    
    def _hide_flash(self):
        """隐藏闪烁窗口"""
        self.flash_widget.hide()
        self.logger.info("屏幕闪烁特效结束")
    
    def stop_flash(self):
        """手动停止闪烁"""
        self._stop_flash()
    
    def test_flash(self):
        """测试闪烁效果"""
        self.logger.info("测试屏幕闪烁特效")
        self.start_flash()

class FlashManager(QObject):
    """闪烁管理器 - 管理多个闪烁实例"""
    
    def __init__(self):
        super().__init__()
        self.flash_effect = FlashEffect()
        self.is_flashing = False
        self.flash_queue = []  # 闪烁队列
        
        self.logger = logging.getLogger("FlashManager")
    
    def configure(self, width: int = 10, opacity: float = 0.8, duration: int = 2000):
        """配置闪烁参数"""
        self.flash_effect.set_flash_config(width, opacity, duration)
    
    def trigger_flash(self):
        """触发闪烁"""
        if not self.is_flashing:
            self.is_flashing = True
            self.flash_effect.start_flash()
            
            # 设置重置标志的定时器
            QTimer.singleShot(self.flash_effect.flash_duration + 500, self._reset_flash_state)
        else:
            # 如果正在闪烁，加入队列
            self.flash_queue.append(True)
    
    def _reset_flash_state(self):
        """重置闪烁状态"""
        self.is_flashing = False
        
        # 处理队列中的闪烁请求
        if self.flash_queue:
            self.flash_queue.pop(0)
            self.trigger_flash()
    
    def stop_all_flash(self):
        """停止所有闪烁"""
        self.flash_effect.stop_flash()
        self.is_flashing = False
        self.flash_queue.clear()
        self.logger.info("停止所有闪烁特效")
    
    def test_flash(self):
        """测试闪烁"""
        self.flash_effect.test_flash()

# 全局闪烁管理器实例
_flash_manager_instance = None

def get_flash_manager() -> FlashManager:
    """获取全局闪烁管理器实例"""
    global _flash_manager_instance
    if _flash_manager_instance is None:
        _flash_manager_instance = FlashManager()
    return _flash_manager_instance
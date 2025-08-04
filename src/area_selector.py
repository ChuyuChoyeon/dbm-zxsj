import logging
from typing import Tuple, Optional, Callable
from PySide6.QtCore import Qt, QRect, Signal, QTimer
from PySide6.QtWidgets import (
    QWidget, QApplication, QLabel, QVBoxLayout, QHBoxLayout, 
    QPushButton, QRubberBand
)
from PySide6.QtGui import (
    QPainter, QPen, QColor, QFont, QPixmap,
    QMouseEvent, QPaintEvent, QKeyEvent
)
from PIL import Image, ImageGrab
import numpy as np

class AreaSelectorWidget(QWidget):
    """区域选择器窗口"""
    
    # 信号定义
    area_selected = Signal(int, int, int, int)  # x, y, width, height
    selection_cancelled = Signal()
    
    def __init__(self):
        super().__init__()
        self.start_point = None
        self.end_point = None
        self.rubber_band = None
        self.is_selecting = False
        
        # 设置窗口属性
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowOpacity(0.3)
        
        # 设置为全屏
        screen = QApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.geometry())
        
        # 设置鼠标追踪
        self.setMouseTracking(True)
        
        # 创建橡皮筋选择框
        self.rubber_band = QRubberBand(QRubberBand.Shape.Rectangle, self)
        
        self.logger = logging.getLogger("AreaSelector")
    
    def start_selection(self):
        """开始区域选择"""
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus()
        self.is_selecting = True
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.logger.info("开始区域选择")
    
    def mousePressEvent(self, event: QMouseEvent):
        """鼠标按下事件"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.start_point = event.position().toPoint()
            self.rubber_band.setGeometry(QRect(self.start_point, self.start_point))
            self.rubber_band.show()
    
    def mouseMoveEvent(self, event: QMouseEvent):
        """鼠标移动事件"""
        if self.start_point and self.rubber_band.isVisible():
            self.end_point = event.position().toPoint()
            rect = QRect(self.start_point, self.end_point).normalized()
            self.rubber_band.setGeometry(rect)
    
    def mouseReleaseEvent(self, event: QMouseEvent):
        """鼠标释放事件"""
        if event.button() == Qt.MouseButton.LeftButton and self.start_point:
            self.end_point = event.position().toPoint()
            rect = QRect(self.start_point, self.end_point).normalized()
            
            # 确保选择区域有效
            if rect.width() > 10 and rect.height() > 10:
                self.area_selected.emit(rect.x(), rect.y(), rect.width(), rect.height())
                self.logger.info(f"选择区域: ({rect.x()}, {rect.y()}, {rect.width()}, {rect.height()})")
            else:
                self.logger.warning("选择区域太小，已取消")
                self.selection_cancelled.emit()
            
            self._finish_selection()
    
    def keyPressEvent(self, event: QKeyEvent):
        """键盘事件"""
        if event.key() == Qt.Key.Key_Escape:
            self.selection_cancelled.emit()
            self._finish_selection()
            self.logger.info("区域选择已取消")
    
    def _finish_selection(self):
        """完成选择"""
        self.rubber_band.hide()
        self.hide()
        self.is_selecting = False
        self.start_point = None
        self.end_point = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
    
    def paintEvent(self, event: QPaintEvent):
        """绘制事件"""
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))  # 半透明黑色背景
        
        # 绘制提示文本
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        painter.setFont(QFont("Arial", 16))
        
        text = "拖拽鼠标选择监控区域，按ESC取消"
        text_rect = painter.fontMetrics().boundingRect(text)
        x = (self.width() - text_rect.width()) // 2
        y = 50
        
        painter.drawText(x, y, text)

class AreaPreviewWidget(QWidget):
    """区域预览窗口"""
    
    def __init__(self, x: int, y: int, width: int, height: int):
        super().__init__()
        self.area_rect = QRect(x, y, width, height)
        self.screenshot = None
        
        # 设置窗口属性
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        
        # 设置窗口大小和位置
        self.setGeometry(x, y, width, height)
        
        # 截取区域图像
        self._capture_area()
        
        # 设置定时器自动关闭
        QTimer.singleShot(3000, self.close)
        
        self.logger = logging.getLogger("AreaPreview")
    
    def _capture_area(self):
        """截取区域图像"""
        try:
            bbox = (self.area_rect.x(), self.area_rect.y(),
                   self.area_rect.x() + self.area_rect.width(),
                   self.area_rect.y() + self.area_rect.height())
            
            pil_image = ImageGrab.grab(bbox)
            
            # 转换为QPixmap
            img_array = np.array(pil_image)
            height, width, channel = img_array.shape
            bytes_per_line = 3 * width
            
            from PySide6.QtGui import QImage
            q_image = QImage(img_array.data, width, height, bytes_per_line, QImage.Format.Format_RGB888)
            self.screenshot = QPixmap.fromImage(q_image)
            
        except Exception as e:
            self.logger.error(f"截取区域图像失败: {e}")
    
    def paintEvent(self, event: QPaintEvent):
        """绘制事件"""
        painter = QPainter(self)
        
        # 绘制截图
        if self.screenshot:
            painter.drawPixmap(self.rect(), self.screenshot)
        
        # 绘制边框
        painter.setPen(QPen(QColor(255, 0, 0), 3))
        painter.drawRect(self.rect().adjusted(1, 1, -1, -1))
        
        # 绘制信息文本
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        
        info_text = f"区域: {self.area_rect.width()}x{self.area_rect.height()}"
        painter.drawText(10, 25, info_text)

class AreaSelector:
    """区域选择器管理类"""
    
    def __init__(self):
        self.selector_widget = AreaSelectorWidget()
        self.callback = None
        self.cancel_callback = None
        self.preview_widget = None
        
        # 连接信号
        self.selector_widget.area_selected.connect(self._on_area_selected)
        self.selector_widget.selection_cancelled.connect(self._on_selection_cancelled)
        
        self.logger = logging.getLogger("AreaSelector")
    
    def select_area(self, callback: Callable[[int, int, int, int], None], cancel_callback: Optional[Callable[[], None]] = None):
        """开始选择区域"""
        self.callback = callback
        self.cancel_callback = cancel_callback
        
        # 延迟显示选择器，确保主窗口完全隐藏
        QTimer.singleShot(200, self.selector_widget.start_selection)
    
    def _on_area_selected(self, x: int, y: int, width: int, height: int):
        """区域选择完成"""
        if self.callback:
            self.callback(x, y, width, height)
        
        # 显示预览
        self._show_preview(x, y, width, height)
    
    def _on_selection_cancelled(self):
        """区域选择取消"""
        if self.cancel_callback:
            self.cancel_callback()
        self.logger.info("区域选择已取消")
    
    def _show_preview(self, x: int, y: int, width: int, height: int):
        """显示区域预览"""
        try:
            # 关闭之前的预览
            if self.preview_widget:
                self.preview_widget.close()
            
            # 创建新预览
            self.preview_widget = AreaPreviewWidget(x, y, width, height)
            self.preview_widget.show()
            
        except Exception as e:
            self.logger.error(f"显示区域预览失败: {e}")
    
    def test_area_capture(self, x: int, y: int, width: int, height: int) -> str:
        """测试区域截图和OCR"""
        try:
            # 截取区域
            bbox = (x, y, x + width, y + height)
            screenshot = ImageGrab.grab(bbox)
            
            # 简单的图像信息
            info = f"区域大小: {width}x{height}\n"
            info += f"图像模式: {screenshot.mode}\n"
            info += f"图像大小: {screenshot.size}"
            
            return info
            
        except Exception as e:
            error_msg = f"测试区域截图失败: {e}"
            self.logger.error(error_msg)
            return error_msg

# 全局区域选择器实例
_area_selector_instance = None

def get_area_selector() -> AreaSelector:
    """获取全局区域选择器实例"""
    global _area_selector_instance
    if _area_selector_instance is None:
        _area_selector_instance = AreaSelector()
    return _area_selector_instance

def select_screen_area(callback: Callable[[int, int, int, int], None]):
    """选择屏幕区域的便捷函数"""
    selector = get_area_selector()
    selector.select_area(callback)
import sys
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QProgressBar, QApplication, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPixmap, QPainter, QFont, QColor, QPalette
from qfluentwidgets import ProgressBar, BodyLabel, TitleLabel


class ModernSplashScreen(QWidget):
    """现代化启动画面"""
    
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(500, 300)
        
        # 居中显示
        self.center_on_screen()
        
        # 设置样式
        self.setup_ui()
        
        # 动画效果
        self.setup_animations()
        
    def center_on_screen(self):
        """居中显示在屏幕上"""
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
        
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # 设置背景样式
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(255, 255, 255, 0.95);
                border-radius: 15px;
                border: 1px solid rgba(0, 0, 0, 0.1);
            }
        """)
        
        # 添加阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 60))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)
        
        # 标题
        self.title_label = TitleLabel("DBM助手")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("""
            TitleLabel {
                color: #2c3e50;
                font-weight: bold;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(self.title_label)
        
        # 版本信息
        self.version_label = BodyLabel("版本 2.0.0")
        self.version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.version_label.setStyleSheet("""
            BodyLabel {
                color: #7f8c8d;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(self.version_label)
        
        # 状态文本
        self.status_label = BodyLabel("正在初始化...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("""
            BodyLabel {
                color: #34495e;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(self.status_label)
        
        # 进度条
        self.progress_bar = ProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(8)
        layout.addWidget(self.progress_bar)
        
        # 进度百分比
        self.progress_label = BodyLabel("0%")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet("""
            BodyLabel {
                color: #7f8c8d;
                font-size: 12px;
                background: transparent;
                border: none;
            }
        """)
        layout.addWidget(self.progress_label)
        
        layout.addStretch()
        
    def setup_animations(self):
        """设置动画效果"""
        # 淡入动画
        self.fade_animation = QPropertyAnimation(self, b"windowOpacity")
        self.fade_animation.setDuration(500)
        self.fade_animation.setStartValue(0.0)
        self.fade_animation.setEndValue(1.0)
        self.fade_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
    def show_with_fade(self):
        """带淡入效果显示"""
        self.setWindowOpacity(0.0)
        self.show()
        self.fade_animation.start()
        
    def close_with_fade(self):
        """带淡出效果关闭"""
        fade_out = QPropertyAnimation(self, b"windowOpacity")
        fade_out.setDuration(300)
        fade_out.setStartValue(1.0)
        fade_out.setEndValue(0.0)
        fade_out.setEasingCurve(QEasingCurve.Type.InCubic)
        fade_out.finished.connect(self.close)
        fade_out.start()
        
    def set_progress(self, value: int, status_text: str = ""):
        """设置进度"""
        self.progress_bar.setValue(value)
        self.progress_label.setText(f"{value}%")
        
        if status_text:
            self.status_label.setText(status_text)
            
        # 处理应用程序事件，确保界面更新
        QApplication.processEvents()
        
    def set_status_text(self, text: str):
        """设置状态文本"""
        self.status_label.setText(text)
        QApplication.processEvents()


class LegacySplashScreen(QWidget):
    """传统启动画面（备用）"""
    
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedSize(400, 250)
        
        # 居中显示
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
        
        # 设置UI
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)
        
        # 设置背景
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                border: 2px solid #ddd;
                border-radius: 10px;
            }
            QLabel {
                border: none;
            }
        """)
        
        # 标题
        title = QLabel("DBM助手")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50;")
        layout.addWidget(title)
        
        # 状态标签
        self.status_label = QLabel("正在初始化...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 14px; color: #7f8c8d;")
        layout.addWidget(self.status_label)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        layout.addStretch()
        
    def set_progress(self, value: int, status_text: str = ""):
        """设置进度"""
        self.progress_bar.setValue(value)
        if status_text:
            self.status_label.setText(status_text)
        QApplication.processEvents()
        
    def set_status_text(self, text: str):
        """设置状态文本"""
        self.status_label.setText(text)
        QApplication.processEvents()
        
    def close_with_fade(self):
        """关闭（无动画）"""
        self.close()


def create_splash_screen():
    """创建启动画面"""
    try:
        # 尝试创建现代化启动画面
        return ModernSplashScreen()
    except Exception as e:
        print(f"创建现代化启动画面失败，使用传统启动画面: {e}")
        # 回退到传统启动画面
        return LegacySplashScreen()
# -*- coding: utf-8 -*-
"""
主题管理器
负责管理应用程序的主题模式，支持深色、浅色和跟随系统三种模式
"""

import logging
import os
from enum import Enum
from typing import Optional, Callable
from PySide6.QtCore import QObject, Signal, QSettings, QTimer
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette
from qfluentwidgets import (
    Theme, setTheme, setThemeColor, FluentThemeColor,
    isDarkTheme, qconfig
)


class ThemeMode(Enum):
    """主题模式枚举"""
    LIGHT = "浅色模式"
    DARK = "深色模式"
    AUTO = "跟随系统"


class ThemeManager(QObject):
    """主题管理器
    
    负责管理应用程序的主题模式，包括：
    - 深色/浅色主题切换
    - 跟随系统主题
    - 主题色彩管理
    - 主题变化通知
    """
    
    # 主题变化信号
    theme_changed = Signal(str)  # 发送新主题名称
    
    def __init__(self, config_manager=None):
        super().__init__()
        self.config_manager = config_manager
        self.logger = logging.getLogger("ThemeManager")
        
        # 当前主题模式
        self._current_mode = ThemeMode.AUTO
        
        # 系统主题检测定时器
        self._system_theme_timer = QTimer()
        self._system_theme_timer.timeout.connect(self._check_system_theme)
        self._system_theme_timer.setInterval(1000)  # 每秒检查一次
        
        # 上次检测的系统主题
        self._last_system_theme = None
        
        # 主题变化回调列表
        self._theme_callbacks = []
        
        # 初始化主题
        self._initialize_theme()
        
    def _initialize_theme(self):
        """初始化主题设置"""
        try:
            # 从配置加载主题模式
            if self.config_manager:
                saved_mode = self.config_manager.get_ui_config().get('theme_mode', '跟随系统')
                self.set_theme_mode(saved_mode)
            else:
                # 默认跟随系统
                self.set_theme_mode('跟随系统')
                
            self.logger.info(f"主题管理器初始化完成，当前模式: {self._current_mode.value}")
            
        except Exception as e:
            self.logger.error(f"主题初始化失败: {e}")
            # 使用默认主题
            self._apply_theme(Theme.LIGHT)
    
    def set_theme_mode(self, mode: str):
        """设置主题模式
        
        Args:
            mode: 主题模式 ('浅色模式', '深色模式', '跟随系统')
        """
        try:
            # 转换为枚举
            if mode == "浅色模式":
                self._current_mode = ThemeMode.LIGHT
            elif mode == "深色模式":
                self._current_mode = ThemeMode.DARK
            else:
                self._current_mode = ThemeMode.AUTO
            
            self.logger.info(f"设置主题模式: {self._current_mode.value}")
            
            # 应用主题
            self._apply_current_theme()
            
            # 保存配置
            if self.config_manager:
                self.config_manager.update_ui_config(theme_mode=mode)
            
            # 启动或停止系统主题检测
            if self._current_mode == ThemeMode.AUTO:
                self._start_system_theme_detection()
            else:
                self._stop_system_theme_detection()
                
        except Exception as e:
            self.logger.error(f"设置主题模式失败: {e}")
    
    def get_theme_mode(self) -> str:
        """获取当前主题模式"""
        return self._current_mode.value
    
    def set_theme_color(self, color: str):
        """设置主题色彩
        
        Args:
            color: 主题色彩 (hex格式，如 '#0078d4')
        """
        try:
            setThemeColor(color)
            self.logger.info(f"设置主题色彩: {color}")
            
            # 保存配置
            if self.config_manager:
                self.config_manager.update_ui_config(theme_color=color)
                
        except Exception as e:
            self.logger.error(f"设置主题色彩失败: {e}")
    
    def _apply_current_theme(self):
        """应用当前主题模式"""
        if self._current_mode == ThemeMode.LIGHT:
            self._apply_theme(Theme.LIGHT)
        elif self._current_mode == ThemeMode.DARK:
            self._apply_theme(Theme.DARK)
        else:  # AUTO
            # 检测系统主题
            system_theme = self._detect_system_theme()
            self._apply_theme(system_theme)
    
    def apply_theme(self):
        """公开方法：应用当前主题"""
        self._apply_current_theme()
    
    def _apply_theme(self, theme: Theme):
        """应用指定主题
        
        Args:
            theme: qfluentwidgets主题对象
        """
        try:
            # 设置qfluentwidgets主题
            setTheme(theme)
            
            # 获取主题名称
            theme_name = "深色模式" if theme == Theme.DARK else "浅色模式"
            
            self.logger.info(f"应用主题: {theme_name}")
            
            # 发送主题变化信号
            self.theme_changed.emit(theme_name)
            
            # 调用主题变化回调
            for callback in self._theme_callbacks:
                try:
                    callback(theme_name)
                except Exception as e:
                    self.logger.error(f"主题变化回调执行失败: {e}")
                    
        except Exception as e:
            self.logger.error(f"应用主题失败: {e}")
    
    def _detect_system_theme(self) -> Theme:
        """检测系统主题
        
        Returns:
            系统当前主题
        """
        try:
            # 在Windows上检测系统主题
            if os.name == 'nt':
                import winreg
                try:
                    # 读取注册表中的主题设置
                    key = winreg.OpenKey(
                        winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
                    )
                    value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                    winreg.CloseKey(key)
                    
                    # 0表示深色主题，1表示浅色主题
                    return Theme.LIGHT if value == 1 else Theme.DARK
                    
                except (OSError, FileNotFoundError):
                    # 如果无法读取注册表，使用Qt的方式检测
                    pass
            
            # 使用Qt应用程序的调色板检测
            app = QApplication.instance()
            if app:
                palette = app.palette()
                # 比较窗口背景色的亮度
                bg_color = palette.color(QPalette.ColorRole.Window)
                brightness = (bg_color.red() + bg_color.green() + bg_color.blue()) / 3
                return Theme.LIGHT if brightness > 127 else Theme.DARK
            
            # 默认返回浅色主题
            return Theme.LIGHT
            
        except Exception as e:
            self.logger.error(f"检测系统主题失败: {e}")
            return Theme.LIGHT
    
    def _start_system_theme_detection(self):
        """启动系统主题检测"""
        if not self._system_theme_timer.isActive():
            self._last_system_theme = self._detect_system_theme()
            self._system_theme_timer.start()
            self.logger.info("启动系统主题检测")
    
    def _stop_system_theme_detection(self):
        """停止系统主题检测"""
        if self._system_theme_timer.isActive():
            self._system_theme_timer.stop()
            self.logger.info("停止系统主题检测")
    
    def _check_system_theme(self):
        """检查系统主题变化"""
        try:
            current_theme = self._detect_system_theme()
            if current_theme != self._last_system_theme:
                self.logger.info(f"检测到系统主题变化: {current_theme}")
                self._last_system_theme = current_theme
                self._apply_theme(current_theme)
                
        except Exception as e:
            self.logger.error(f"检查系统主题失败: {e}")
    
    def add_theme_callback(self, callback: Callable[[str], None]):
        """添加主题变化回调
        
        Args:
            callback: 回调函数，接收主题名称参数
        """
        if callback not in self._theme_callbacks:
            self._theme_callbacks.append(callback)
    
    def remove_theme_callback(self, callback: Callable[[str], None]):
        """移除主题变化回调
        
        Args:
            callback: 要移除的回调函数
        """
        if callback in self._theme_callbacks:
            self._theme_callbacks.remove(callback)
    
    def is_dark_theme(self) -> bool:
        """判断当前是否为深色主题
        
        Returns:
            True表示深色主题，False表示浅色主题
        """
        return isDarkTheme()
    
    def get_theme_colors(self) -> dict:
        """获取当前主题的颜色配置
        
        Returns:
            包含各种颜色的字典
        """
        is_dark = self.is_dark_theme()
        
        if is_dark:
            return {
                'primary': '#0078d4',
                'background': '#202020',
                'surface': '#2d2d2d',
                'text': '#ffffff',
                'text_secondary': '#cccccc',
                'border': '#404040',
                'success': '#6ccb5f',
                'warning': '#faa500',
                'error': '#ff6b6b',
                'info': '#0078d4'
            }
        else:
            return {
                'primary': '#0078d4',
                'background': '#ffffff',
                'surface': '#f9f9f9',
                'text': '#000000',
                'text_secondary': '#666666',
                'border': '#e0e0e0',
                'success': '#52c41a',
                'warning': '#fa8c16',
                'error': '#ff4d4f',
                'info': '#1890ff'
            }


# 全局主题管理器实例
_theme_manager: Optional[ThemeManager] = None


def get_theme_manager(config_manager=None) -> ThemeManager:
    """获取全局主题管理器实例
    
    Args:
        config_manager: 配置管理器实例
        
    Returns:
        主题管理器实例
    """
    global _theme_manager
    if _theme_manager is None:
        _theme_manager = ThemeManager(config_manager)
    return _theme_manager


def initialize_theme_manager(config_manager=None) -> ThemeManager:
    """初始化主题管理器
    
    Args:
        config_manager: 配置管理器实例
        
    Returns:
        主题管理器实例
    """
    global _theme_manager
    _theme_manager = ThemeManager(config_manager)
    return _theme_manager
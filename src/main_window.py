"""主窗口模块

本模块实现了DBM智能监控系统的主界面，采用现代化的Fluent Design设计风格。
主要功能包括:
- 副本监控控制
- 规则管理界面
- 系统配置界面
- 实时日志显示
- OCR检查器管理
- TTS语音播报控制
- 屏幕闪烁特效管理

作者: Choyeon
版本: 1.0.0
"""

import logging
import os
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QLabel, QPushButton, QTextEdit, QGroupBox,
    QFormLayout, QSpinBox, QCheckBox, QSlider,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QFileDialog, QProgressBar, QSplitter, QFrame, QLineEdit,
    QScrollArea, QGridLayout, QSizePolicy, QApplication
)
from PySide6.QtCore import (
    Qt, QTimer, Signal, QSize
)
from PySide6.QtGui import (
    QFont, QIcon, QPalette, QColor
)

# Fluent Design imports - 只导入实际使用的组件
from qfluentwidgets import (
    FluentWindow, NavigationItemPosition, FluentIcon,
    PrimaryPushButton, PushButton, TextEdit,
    CardWidget, HeaderCardWidget, SimpleCardWidget,
    BodyLabel, TitleLabel, SubtitleLabel, CaptionLabel,
    ProgressBar, StateToolTip, InfoBar, InfoBarPosition,
    TableWidget, LineEdit, SpinBox,
    CheckBox, Slider, ComboBox,
    setTheme, Theme, setThemeColor, FluentThemeColor,
    isDarkTheme, qconfig, PlainTextEdit
)

# 导入新的模块
from .error_handler import get_error_handler, error_handler_decorator, critical_section
from .performance_monitor import get_performance_monitor
from .log_manager import get_log_manager, setup_logging
from .theme_manager import get_theme_manager, initialize_theme_manager

from dataclasses import asdict
from .config_manager import ConfigManager, Rule, DungeonConfig, InspectorArea
from .ocr_inspector import InspectorManager
from .tts_manager import TTSManager
from .flash_effect import get_flash_manager
from .gpu_monitor import GPUMonitor
from .logger_manager import get_logger_manager
from .area_selector import get_area_selector
from .rule_dialog import RuleDialog
from .dungeon_dialog import DungeonDialog
from .about_page import AboutPage
from .settings_page import AdvancedSettingsPage

# ModernButton类已移除，使用qfluentwidgets标准组件
# 主要按钮使用PrimaryPushButton，普通按钮使用PushButton

class StatusIndicator(QLabel):
    """状态指示器"""
    
    def __init__(self):
        super().__init__()
        self.setFixedSize(12, 12)
        self.set_status("stopped")
    
    def set_status(self, status: str):
        """设置状态"""
        # 使用qfluentwidgets主题兼容的颜色
        from qfluentwidgets import isDarkTheme
        
        if isDarkTheme():
            colors = {
                "running": "#6CCB5F",  # 暗色主题绿色
                "stopped": "#FF6B6B",  # 暗色主题红色
                "warning": "#FFB347",  # 暗色主题橙色
            }
        else:
            colors = {
                "running": "#107c10",  # 浅色主题绿色
                "stopped": "#d13438",  # 浅色主题红色
                "warning": "#ff8c00",  # 浅色主题橙色
            }
        
        color = colors.get(status, "#666666")
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {color};
                border-radius: 6px;
            }}
        """)

class FluentMainPage(QWidget):
    """主页面   """
    
    def __init__(self, parent):
        super().__init__()
        print("[启动日志] 进入FluentMainPage构造函数")
        self.parent = parent
        self._config_manager = None  # 延迟获取
        self._inspector_manager = None  # 延迟获取
        # 这些管理器可能还在异步初始化中，使用属性访问
        self._tts_manager = None
        self._flash_manager = None
        self._theme_manager = None  # 主题管理器
        
        self.is_monitoring = False
        self.start_time = None
        self.runtime_timer = QTimer()
        self.runtime_timer.timeout.connect(self.update_runtime)
        
        self.setup_ui()
        self.setup_connections()
        
        self.logger = logging.getLogger("FluentMainPage")
        
        # 延迟初始化数据
        QTimer.singleShot(500, self._delayed_init)
        
    def _delayed_init(self):
        """延迟初始化数据，确保config_manager已准备就绪"""
        try:
            if self.config_manager is not None:
                self.refresh_dungeon_list()
                self.logger.info("FluentMainPage数据加载完成")
            else:
                # 如果config_manager还未准备好，继续延迟
                QTimer.singleShot(500, self._delayed_init)
        except Exception as e:
            self.logger.error(f"FluentMainPage数据加载失败: {e}")
            # 重试
            QTimer.singleShot(1000, self._delayed_init)
        
    @property
    def config_manager(self):
        """动态获取配置管理器"""
        if self._config_manager is None:
            self._config_manager = getattr(self.parent, 'config_manager', None)
        return self._config_manager
    
    @property
    def inspector_manager(self):
        """动态获取检查器管理器"""
        if self._inspector_manager is None:
            self._inspector_manager = getattr(self.parent, 'inspector_manager', None)
        return self._inspector_manager
        
    @property
    def tts_manager(self):
        """动态获取TTS管理器"""
        if self._tts_manager is None:
            self._tts_manager = getattr(self.parent, 'tts_manager', None)
        return self._tts_manager
        
    @property
    def flash_manager(self):
        """动态获取闪烁管理器"""
        if self._flash_manager is None:
            self._flash_manager = getattr(self.parent, 'flash_manager', None)
        return self._flash_manager
    
    @property
    def theme_manager(self):
        """动态获取主题管理器"""
        if self._theme_manager is None:
            self._theme_manager = getattr(self.parent, 'theme_manager', None)
        return self._theme_manager
    
    def setup_ui(self):
        """设置UI布局
        
        创建现代化的卡片式布局，包括:
        - 居中标题和副标题
        - 状态指示卡片
        - 副本选择卡片
        - 控制按钮卡片
        - 功能测试卡片
        - 实时信息显示卡片
        """
        # 主布局 - 使用滚动区域
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 创建滚动区域
        from PySide6.QtWidgets import QScrollArea
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        
        # 创建内容容器
        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)
        layout.setSpacing(24)  # 增加卡片间距
        layout.setContentsMargins(32, 32, 32, 32)  # 增加边距
        
        # 标题区域 - 使用qfluentwidgets标准组件
        title_widget = QWidget()
        title_layout = QVBoxLayout(title_widget)
        title_layout.setSpacing(8)
        title_layout.setContentsMargins(0, 0, 0, 20)
        
        title = TitleLabel("诛仙世界 DBM")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        subtitle = BodyLabel("智能副本监控系统")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        layout.addWidget(title_widget)
        
        # 状态卡片 - 使用qfluentwidgets标准组件，支持双主题
        status_card = HeaderCardWidget(self)
        status_card.setTitle("🔍 系统状态")
        status_card.setBorderRadius(8)
        
        status_widget = QWidget()
        status_layout = QHBoxLayout(status_widget)
        status_layout.setSpacing(16)
        status_layout.setContentsMargins(20, 16, 20, 16)
        
        # 状态指示器组
        status_group = QWidget()
        status_group_layout = QHBoxLayout(status_group)
        status_group_layout.setSpacing(8)
        status_group_layout.setContentsMargins(0, 0, 0, 0)
        
        status_label_text = BodyLabel("监控状态:")
        self.status_indicator = StatusIndicator()
        self.status_label = BodyLabel("已停止")
        
        status_group_layout.addWidget(status_label_text)
        status_group_layout.addWidget(self.status_indicator)
        status_group_layout.addWidget(self.status_label)
        
        status_layout.addWidget(status_group)
        status_layout.addStretch()
        
        # 添加运行时间显示
        self.runtime_label = BodyLabel("运行时间: 00:00:00")
        status_layout.addWidget(self.runtime_label)
        
        status_card.viewLayout.addWidget(status_widget)
        layout.addWidget(status_card)
        
        # 副本选择卡片 - 使用qfluentwidgets标准组件
        dungeon_card = HeaderCardWidget(self)
        dungeon_card.setTitle("🏰 副本选择")
        dungeon_card.setBorderRadius(8)
        
        dungeon_widget = QWidget()
        dungeon_layout = QVBoxLayout(dungeon_widget)
        dungeon_layout.setSpacing(12)
        dungeon_layout.setContentsMargins(20, 16, 20, 16)
        
        # 副本选择标签
        dungeon_label = BodyLabel("选择副本:")
        
        self.dungeon_combo = ComboBox()
        self.dungeon_combo.setMinimumHeight(36)
        self.dungeon_combo.setPlaceholderText("请选择副本")
        
        dungeon_layout.addWidget(dungeon_label)
        dungeon_layout.addWidget(self.dungeon_combo)
        
        dungeon_card.viewLayout.addWidget(dungeon_widget)
        layout.addWidget(dungeon_card)
        
        # 控制按钮卡片 - 使用qfluentwidgets标准组件
        control_card = HeaderCardWidget(self)
        control_card.setTitle("⚡ 监控控制")
        control_card.setBorderRadius(8)
        
        control_widget = QWidget()
        control_layout = QHBoxLayout(control_widget)
        control_layout.setSpacing(16)
        control_layout.setContentsMargins(20, 16, 20, 16)
        
        self.start_btn = PrimaryPushButton("🚀 开始监控")
        self.start_btn.setMinimumHeight(40)
        
        self.stop_btn = PushButton("⏹️ 停止监控")
        self.stop_btn.setMinimumHeight(40)
        self.stop_btn.setEnabled(False)
        
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        
        control_card.viewLayout.addWidget(control_widget)
        layout.addWidget(control_card)
        
        # 测试功能卡片 - 使用qfluentwidgets标准组件
        test_card = HeaderCardWidget(self)
        test_card.setTitle("🧪 功能测试")
        test_card.setBorderRadius(8)
        
        test_widget = QWidget()
        test_layout = QHBoxLayout(test_widget)
        test_layout.setSpacing(12)
        test_layout.setContentsMargins(20, 16, 20, 16)
        
        self.test_tts_btn = PushButton("🔊 测试 TTS")
        self.test_tts_btn.setMinimumHeight(36)
        
        self.test_ocr_btn = PushButton("👁️ 测试 OCR")
        self.test_ocr_btn.setMinimumHeight(36)
        
        self.test_flash_btn = PushButton("⚡ 测试闪烁")
        self.test_flash_btn.setMinimumHeight(36)
        
        test_layout.addWidget(self.test_tts_btn)
        test_layout.addWidget(self.test_ocr_btn)
        test_layout.addWidget(self.test_flash_btn)
        
        test_card.viewLayout.addWidget(test_widget)
        layout.addWidget(test_card)
        
        # 实时信息卡片 - 使用qfluentwidgets标准组件
        info_card = HeaderCardWidget(self)
        info_card.setTitle("📊 实时信息")
        info_card.setBorderRadius(8)
        
        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)
        info_layout.setSpacing(12)
        info_layout.setContentsMargins(20, 16, 20, 16)
        
        # 信息显示区域
        self.info_text = TextEdit()
        self.info_text.setMaximumHeight(160)
        self.info_text.setMinimumHeight(120)
        self.info_text.setReadOnly(True)
        self.info_text.setPlaceholderText("监控信息将在此显示...")
        
        # 清空按钮
        clear_btn = PushButton("🗑️ 清空日志")
        clear_btn.setMaximumWidth(120)
        clear_btn.clicked.connect(self.info_text.clear)
        
        info_layout.addWidget(self.info_text)
        
        # 按钮容器
        btn_container = QWidget()
        btn_layout = QHBoxLayout(btn_container)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.addStretch()
        btn_layout.addWidget(clear_btn)
        
        info_layout.addWidget(btn_container)
        
        info_card.viewLayout.addWidget(info_widget)
        layout.addWidget(info_card)
        
        layout.addStretch()
        
        # 将内容容器添加到滚动区域
        scroll_area.setWidget(content_widget)
        
        # 将滚动区域添加到主布局
        main_layout.addWidget(scroll_area)
    
    def setup_connections(self):
        """设置信号连接
        
        连接所有UI控件的信号到对应的槽函数，包括:
        - 监控控制按钮
        - 功能测试按钮
        - 副本选择变化
        - 检查器触发信号
        """
        self.start_btn.clicked.connect(self.start_monitoring)
        self.stop_btn.clicked.connect(self.stop_monitoring)
        self.test_tts_btn.clicked.connect(self.test_tts)
        self.test_ocr_btn.clicked.connect(self.test_ocr)
        self.test_flash_btn.clicked.connect(self.test_flash)
        
        # 连接副本选择变化信号
        self.dungeon_combo.currentIndexChanged.connect(self.on_dungeon_changed)
        
        # 延迟连接检查器信号，避免阻塞UI创建
        QTimer.singleShot(200, self._connect_inspector_signals)
    
    def _connect_inspector_signals(self):
        """延迟连接检查器信号"""
        if self.inspector_manager is not None:
            self.inspector_manager.rule_triggered.connect(self.on_rule_triggered)
    
    def update_runtime(self):
        """更新运行时间显示
        
        计算从开始监控到当前的运行时间，并更新UI显示
        格式: HH:MM:SS
        """
        if self.start_time:
            elapsed = datetime.now() - self.start_time
            hours, remainder = divmod(int(elapsed.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            self.runtime_label.setText(f"运行时间: {hours:02d}:{minutes:02d}:{seconds:02d}")
    
    def update_monitoring_status(self, is_running: bool):
        """更新监控状态显示
        
        Args:
            is_running: 是否正在运行监控
        """
        if is_running:
            self.status_indicator.set_status("running")
            self.status_label.setText("监控中")
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            
            # 开始计时
            self.start_time = datetime.now()
            self.runtime_timer.start(1000)  # 每秒更新一次
        else:
            self.status_indicator.set_status("stopped")
            self.status_label.setText("已停止")
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            
            # 停止计时
            self.runtime_timer.stop()
            self.start_time = None
            self.runtime_label.setText("运行时间: 00:00:00")
    
    def _convert_areas_to_inspector_areas(self) -> Dict[str, InspectorArea]:
        """将系统配置中的tuple区域转换为InspectorArea对象"""
        system_config = self.config_manager.system_config
        monitor_areas = {}
        
        # 转换技能读条区域
        if system_config.skill_cast_area and len(system_config.skill_cast_area) == 4:
            x, y, width, height = system_config.skill_cast_area
            monitor_areas['skill_cast'] = InspectorArea(x, y, width, height)
        
        # 转换技能喊话区域
        if system_config.skill_shout_area and len(system_config.skill_shout_area) == 4:
            x, y, width, height = system_config.skill_shout_area
            monitor_areas['skill_shout'] = InspectorArea(x, y, width, height)
        
        # 转换Boss血量区域
        if system_config.boss_hp_area and len(system_config.boss_hp_area) == 4:
            x, y, width, height = system_config.boss_hp_area
            monitor_areas['boss_hp'] = InspectorArea(x, y, width, height)
        
        return monitor_areas
    
    def refresh_dungeon_list(self):
        """刷新副本列表"""
        # 检查config_manager是否已初始化
        if self.config_manager is None:
            print("[调试] config_manager未初始化，延迟刷新副本列表")
            # 延迟重试
            QTimer.singleShot(500, self.refresh_dungeon_list)
            return
            
        self.dungeon_combo.clear()
        
        # 添加默认选项
        self.dungeon_combo.addItem("请选择副本", None)
        
        # 添加副本选项 - 使用setItemData单独设置数据以兼容qfluentwidgets
        for key, config in self.config_manager.dungeons.items():
            display_text = f"{config.dungeon} - {config.difficulty}"
            self.dungeon_combo.addItem(display_text)
            # 使用setItemData单独设置数据
            item_index = self.dungeon_combo.count() - 1
            self.dungeon_combo.setItemData(item_index, key)
        
        # 恢复上次选择的副本
        self.restore_dungeon_selection()
        
        dungeon_count = len(self.config_manager.dungeons)
        if dungeon_count > 0:
            self.info_text.append(f"已加载 {dungeon_count} 个副本配置")
        else:
            self.info_text.append("未找到副本配置，请先创建副本")
    
    def restore_dungeon_selection(self):
        """恢复上次选择的副本"""
        # 检查config_manager是否已初始化
        if self.config_manager is None:
            return
            
        saved_dungeon = self.config_manager.system_config.current_dungeon
        
        if saved_dungeon:
            # 查找对应的下拉框索引
            for i in range(self.dungeon_combo.count()):
                if self.dungeon_combo.itemData(i) == saved_dungeon:
                    self.dungeon_combo.setCurrentIndex(i)
                    self.logger.info(f"已恢复副本选择: {saved_dungeon}")
                    break
            else:
                self.logger.warning(f"未找到保存的副本: {saved_dungeon}")
        else:
            self.logger.debug("没有保存的副本选择")
    
    def on_dungeon_changed(self):
        """副本选择变化处理"""
        # 检查config_manager是否已初始化
        if self.config_manager is None:
            return
            
        # 保存当前选择到系统配置
        current_dungeon = self.dungeon_combo.currentData()
        if current_dungeon != self.config_manager.system_config.current_dungeon:
            self.config_manager.update_system_config(current_dungeon=current_dungeon)
            self.logger.info(f"副本选择已保存: {current_dungeon}")
    
    def start_monitoring(self):
        """开始监控"""
        current_dungeon = self.dungeon_combo.currentData()
        if not current_dungeon:
            InfoBar.warning(
                title="警告",
                content="请先选择要监控的副本",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            return
        
        try:
            # 检查inspector_manager是否已初始化
            if self.inspector_manager is None:
                InfoBar.warning(
                    title="提示",
                    content="检查器管理器正在初始化中，请稍后再试",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
                return
            
            # 获取副本配置
            dungeon_config = self.config_manager.dungeons.get(current_dungeon)
            if not dungeon_config:
                InfoBar.error(
                    title="错误",
                    content="未找到副本配置",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
                return
            
            # 验证监控区域配置
            monitor_areas = self._convert_areas_to_inspector_areas()
            
            # 检查区域配置是否完整
            missing_areas = []
            expected_areas = ['skill_cast', 'skill_shout', 'boss_hp']
            for area_type in expected_areas:
                if area_type not in monitor_areas:
                    missing_areas.append(self.inspector_manager.area_types.get(area_type, area_type))
            
            if missing_areas:
                InfoBar.warning(
                    title="配置不完整",
                    content=f"以下监控区域未配置: {', '.join(missing_areas)}\n请先在系统配置中设置监控区域",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=5000,
                    parent=self
                )
                return
            
            # 检查是否有规则
            if not dungeon_config.rules:
                InfoBar.warning(
                    title="无监控规则",
                    content="当前副本没有配置监控规则，请先添加规则",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
                return
            
            # 创建三个独立的检查器
            self.inspector_manager.create_inspectors(monitor_areas)
            
            # 设置规则
            self.inspector_manager.update_rules(dungeon_config.rules)
            
            # 启动监控
            self.inspector_manager.start_all()
            
            # 更新UI状态
            self.is_monitoring = True
            self.update_monitoring_status(True)
            self.status_label.setText(f"监控中 - {dungeon_config.dungeon} ({dungeon_config.difficulty})")
            
            # 显示监控信息
            self.info_text.append(f"=== 开始监控 ===")
            self.info_text.append(f"副本: {dungeon_config.dungeon}")
            self.info_text.append(f"难度: {dungeon_config.difficulty}")
            self.info_text.append(f"规则数量: {len(dungeon_config.rules)}")
            self.info_text.append(f"监控区域: {', '.join([self.inspector_manager.area_types[k] for k in monitor_areas.keys()])}")
            self.info_text.append("")
            
            # 显示成功提示
            InfoBar.success(
                title="监控已启动",
                content=f"正在监控副本: {dungeon_config.dungeon} ({dungeon_config.difficulty})",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
            self.logger.info(f"开始监控副本: {dungeon_config.dungeon} ({dungeon_config.difficulty})，规则数量: {len(dungeon_config.rules)}")
            
        except Exception as e:
            InfoBar.error(
                title="启动失败",
                content=f"启动监控失败: {str(e)}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=self
            )
            self.logger.error(f"启动监控失败: {e}", exc_info=True)
    
    def stop_monitoring(self):
        """停止监控"""
        try:
            # 检查inspector_manager是否已初始化
            if self.inspector_manager is None:
                InfoBar.warning(
                    title="提示",
                    content="检查器管理器未初始化",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=2000,
                    parent=self
                )
                return
            
            # 停止检查器
            self.inspector_manager.stop_all()
            
            # 更新UI状态
            self.is_monitoring = False
            self.update_monitoring_status(False)
            
            # 显示停止信息
            self.info_text.append("=== 监控已停止 ===")
            self.info_text.append("")
            
            # 显示停止提示
            InfoBar.info(
                title="监控已停止",
                content="所有监控线程已安全停止",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            
            self.logger.info("监控已停止")
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"停止监控失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            self.logger.error(f"停止监控失败: {e}")
    
    def test_tts(self):
        """测试TTS功能"""
        try:
            if self.tts_manager is None:
                InfoBar.warning(
                    title="提示",
                    content="TTS管理器正在初始化中，请稍后再试",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
                return
                
            self.tts_manager.play_test_audio()
            self.info_text.append("TTS测试已启动")
            self.logger.info("TTS测试已启动")
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"TTS测试失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            self.logger.error(f"TTS测试失败: {e}")
    
    def test_ocr(self):
        """测试OCR功能"""
        try:
            # 检查inspector_manager是否已初始化
            if self.inspector_manager is None:
                self.info_text.append("OCR测试失败: 检查器管理器正在初始化中，请稍后再试")
                return
            
            # 检查监控区域配置
            monitor_areas = self._convert_areas_to_inspector_areas()
            
            # 检查技能读条区域是否配置
            skill_cast_area = monitor_areas.get('skill_cast')
            if not skill_cast_area:
                self.info_text.append("技能读条区域OCR识别结果: 技能读条区域未配置，请先在系统配置中设置")
                return
            
            # 如果检查器不存在，先创建检查器
            if 'skill_cast' not in self.inspector_manager.inspectors:
                self.inspector_manager.create_inspectors(monitor_areas)
            
            # 测试技能读条区域的OCR
            text = self.inspector_manager.test_inspector_ocr('skill_cast')
            if text and text != "检查器不存在":
                self.info_text.append(f"技能读条区域OCR识别结果: {text}")
                # 使用TTS播报识别结果
                self.tts_manager.speak(f"技能读条区域识别到文本: {text}")
            else:
                self.info_text.append("技能读条区域OCR未识别到文本")
            
            self.logger.info(f"OCR测试完成: {text}")
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"OCR测试失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            self.logger.error(f"OCR测试失败: {e}")
    
    def test_flash(self):
        """测试闪烁功能"""
        try:
            if self.flash_manager is None:
                InfoBar.warning(
                    title="提示",
                    content="闪烁管理器正在初始化中，请稍后再试",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
                return
                
            self.flash_manager.test_flash()
            self.info_text.append("屏幕闪烁测试已启动")
            self.logger.info("屏幕闪烁测试已启动")
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"闪烁测试失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            self.logger.error(f"闪烁测试失败: {e}")
    
    def on_rule_triggered(self, rule: Rule):
        """规则触发处理"""
        try:
            # TTS播报
            if rule.tts_text and self.tts_manager is not None:
                self.tts_manager.speak(rule.tts_text)
            elif rule.tts_text and self.tts_manager is None:
                self.logger.warning("TTS管理器未初始化，跳过语音播报")
            
            # 屏幕闪烁
            if rule.flash and self.flash_manager is not None:
                self.flash_manager.trigger_flash()
            elif rule.flash and self.flash_manager is None:
                self.logger.warning("闪烁管理器未初始化，跳过屏幕闪烁")
            
            # 显示信息
            self.info_text.append(f"触发规则: {rule.watch_text} -> {rule.tts_text}")
            
            self.logger.info(f"规则触发: {rule.watch_text} -> {rule.tts_text}")
            
        except Exception as e:
            self.logger.error(f"处理规则触发失败: {e}")

class RulesManagePage(QWidget):
    """规则管理页面   """
    
    def __init__(self, parent):
        super().__init__()
        print("[启动日志] 进入RulesManagePage构造函数")
        self.parent = parent
        self._config_manager = None  # 延迟获取
        self.logger = logging.getLogger("RulesManagePage")
        self._data_loaded = False
        self.setup_ui()
        # 延迟加载数据，避免阻塞UI创建
        QTimer.singleShot(100, self._delayed_init)
    
    @property
    def config_manager(self):
        """动态获取配置管理器"""
        if self._config_manager is None:
            self._config_manager = getattr(self.parent, 'config_manager', None)
        return self._config_manager
        
    def setup_ui(self):
        """设置规则管理UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(24)  # 与主页面保持一致的间距
        layout.setContentsMargins(32, 32, 32, 32)  # 与主页面保持一致的边距
        
        # 标题区域 - 与主页面风格保持一致
        title_widget = QWidget()
        title_layout = QVBoxLayout(title_widget)
        title_layout.setSpacing(8)
        title_layout.setContentsMargins(0, 0, 0, 20)
        
        title = TitleLabel("规则管理")
        subtitle = BodyLabel("管理副本监控规则和TTS语音配置")
        subtitle.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        
        title_layout.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(title_widget)
        
        # 副本选择卡片
        dungeon_card = HeaderCardWidget(self)
        dungeon_card.setTitle("选择副本")
        dungeon_card.setBorderRadius(8)
        
        dungeon_widget = QWidget()
        dungeon_layout = QHBoxLayout(dungeon_widget)
        
        self.dungeon_combo = ComboBox()
        self.dungeon_combo.setMinimumWidth(200)
        self.add_dungeon_btn = PushButton("添加副本")
        dungeon_layout.addWidget(BodyLabel("副本:"))
        dungeon_layout.addWidget(self.dungeon_combo)
        dungeon_layout.addWidget(self.add_dungeon_btn)
        dungeon_layout.addStretch()
        
        dungeon_card.viewLayout.addWidget(dungeon_widget)
        layout.addWidget(dungeon_card)
        
        # 规则列表卡片
        rules_card = HeaderCardWidget(self)
        rules_card.setTitle("规则列表")
        rules_card.setBorderRadius(8)
        
        # 规则表格
        self.rules_table = TableWidget()
        self.rules_table.setColumnCount(4)
        self.rules_table.setHorizontalHeaderLabels(["监控文本", "TTS文本", "闪烁", "操作"])
        self.rules_table.horizontalHeader().setStretchLastSection(True)
        
        rules_card.viewLayout.addWidget(self.rules_table)
        layout.addWidget(rules_card)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        self.add_rule_btn = PrimaryPushButton("添加规则")
        self.edit_rule_btn = PushButton("编辑规则")
        self.delete_rule_btn = PushButton("删除规则")
        
        # 导入导出按钮
        self.import_rules_btn = PushButton("导入规则")
        self.export_rules_btn = PushButton("导出规则")
        
        button_layout.addWidget(self.add_rule_btn)
        button_layout.addWidget(self.edit_rule_btn)
        button_layout.addWidget(self.delete_rule_btn)
        button_layout.addWidget(self.import_rules_btn)
        button_layout.addWidget(self.export_rules_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        layout.addStretch()
        
        # 连接信号
        self.dungeon_combo.currentIndexChanged.connect(self.on_dungeon_changed)
        self.add_dungeon_btn.clicked.connect(self.add_dungeon)
        self.add_rule_btn.clicked.connect(self.add_rule)
        self.edit_rule_btn.clicked.connect(self.edit_rule)
        self.delete_rule_btn.clicked.connect(self.delete_rule)
        self.import_rules_btn.clicked.connect(self.import_rules)
        self.export_rules_btn.clicked.connect(self.export_rules)
        
        # 数据加载将在_delayed_init中进行
        
    def _delayed_init(self):
        """延迟初始化数据，避免阻塞UI创建"""
        if self._data_loaded:
            return
            
        try:
            self.logger.info("开始延迟加载RulesManagePage数据")
            
            # 加载副本列表
            self.load_dungeons()
            
            # 恢复上次选择的副本
            QTimer.singleShot(200, self.restore_dungeon_selection)
            
            self._data_loaded = True
            self.logger.info("RulesManagePage数据加载完成")
            
        except Exception as e:
            self.logger.error(f"RulesManagePage延迟初始化失败: {e}")
    
    def on_dungeon_changed(self):
        """副本选择变化处理"""
        # 只有在数据加载完成后才处理变化
        if not self._data_loaded:
            return
            
        # 加载规则
        self.load_rules()
        
        # 保存当前选择到系统配置
        current_dungeon = self.dungeon_combo.currentData()
        if current_dungeon != self.config_manager.system_config.current_dungeon:
            self.config_manager.update_system_config(current_dungeon=current_dungeon)
            self.logger.info(f"副本选择已保存: {current_dungeon}")
    
    def restore_dungeon_selection(self):
        """恢复上次选择的副本"""
        saved_dungeon = self.config_manager.system_config.current_dungeon
        if saved_dungeon:
            # 查找对应的下拉框索引
            for i in range(self.dungeon_combo.count()):
                if self.dungeon_combo.itemData(i) == saved_dungeon:
                    self.dungeon_combo.setCurrentIndex(i)
                    self.logger.info(f"已恢复副本选择: {saved_dungeon}")
                    break
        
    def add_dungeon(self):
        """添加副本"""
        dialog = DungeonDialog(self)
        if dialog.exec():
            dungeon_name = dialog.get_dungeon_name()
            difficulty = dialog.get_difficulty()
            
            # 检查副本是否已存在
            if dungeon_name in [self.dungeon_combo.itemText(i) for i in range(self.dungeon_combo.count())]:
                InfoBar.warning(
                    title="警告",
                    content=f"副本 '{dungeon_name}' 已存在",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=2000,
                    parent=self
                )
                return
            
            # 生成副本key
            dungeon_key = f"{dungeon_name}_{difficulty}"
            
            # 创建新的副本配置
            from .config_manager import DungeonConfig
            new_dungeon_config = DungeonConfig(
                dungeon=dungeon_name,
                difficulty=difficulty,
                rules=[]
            )
            
            # 保存副本配置
            self.config_manager.save_dungeon(dungeon_key, new_dungeon_config)
            
            # 刷新副本列表
            self.refresh_dungeon_list()
            
            # 选中新添加的副本
            for i in range(self.dungeon_combo.count()):
                if self.dungeon_combo.itemData(i) == dungeon_key:
                    self.dungeon_combo.setCurrentIndex(i)
                    break
            
            # 刷新规则表格
            self.load_rules()
            
            InfoBar.success(
                title="成功",
                content=f"副本 '{dungeon_name}' ({difficulty}) 添加成功",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
    
    def load_dungeons(self):
        """加载副本列表"""
        self.logger.info(f"开始加载副本列表，共{len(self.config_manager.dungeons)}个副本")
        
        # 异步加载副本列表，避免阻塞UI
        def load_dungeons_async():
            try:
                self.dungeon_combo.clear()
                
                # 添加默认选项
                self.dungeon_combo.addItem("请选择副本", None)
                
                # 添加副本选项 - 使用setItemData单独设置数据以兼容qfluentwidgets
                for key, config in self.config_manager.dungeons.items():
                    display_text = f"{config.dungeon} - {config.difficulty}"
                    self.dungeon_combo.addItem(display_text)
                    # 使用setItemData单独设置数据
                    item_index = self.dungeon_combo.count() - 1
                    self.dungeon_combo.setItemData(item_index, key)
                
                self.logger.info(f"副本列表加载完成，共{self.dungeon_combo.count()}项")
                
            except Exception as e:
                self.logger.error(f"副本列表加载失败: {e}")
        
        # 使用QTimer异步执行，避免阻塞UI线程
        QTimer.singleShot(50, load_dungeons_async)
        
    def refresh_dungeon_list(self):
        """刷新副本列表"""
        self.load_dungeons()
        
    def load_rules(self):
        """加载规则列表"""
        current_dungeon = self.dungeon_combo.currentData()
        if not current_dungeon:
            self.rules_table.setRowCount(0)
            return
            
        try:
            # 从ConfigManager获取副本配置
            dungeon_config = self.config_manager.dungeons.get(current_dungeon)
            if not dungeon_config:
                self.rules_table.setRowCount(0)
                return
            
            rules = dungeon_config.rules
            self.rules_table.setRowCount(len(rules))
            
            for i, rule in enumerate(rules):
                self.rules_table.setItem(i, 0, QTableWidgetItem(rule.watch_text))
                self.rules_table.setItem(i, 1, QTableWidgetItem(rule.tts_text))
                self.rules_table.setItem(i, 2, QTableWidgetItem("是" if rule.flash else "否"))
                
        except Exception as e:
            self.logger.error(f"加载规则失败: {e}")
            InfoBar.error(
                title="错误",
                content=f"加载规则失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def select_boss_name_area(self):
        """选择Boss名字识别区域"""
        from .area_selector import get_area_selector
        
        def on_area_selected(x, y, width, height):
            self.boss_name_area = (x, y, width, height)
            self.boss_name_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="Boss名字识别区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
        
        area_selector = get_area_selector()
        area_selector.select_area(on_area_selected)
    
    def select_skill_cast_area(self):
        """选择技能读条区域"""
        from .area_selector import get_area_selector
        
        def on_area_selected(x, y, width, height):
            # 恢复主界面显示
            self.parent.setWindowState(Qt.WindowState.WindowNoState)
            self.parent.show()
            self.parent.raise_()
            self.parent.activateWindow()
            
            self.skill_cast_area = (x, y, width, height)
            self.skill_cast_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="技能读条区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
        
        def on_selection_cancelled():
            # 恢复主界面显示
            self.parent.setWindowState(Qt.WindowState.WindowNoState)
            self.parent.show()
            self.parent.raise_()
            self.parent.activateWindow()
        
        # 最小化主界面以避免遮挡游戏
        self.parent.setWindowState(Qt.WindowState.WindowMinimized)
        
        selector = get_area_selector()
        selector.select_area(on_area_selected, on_selection_cancelled)
    
    def select_skill_shout_area(self):
        """选择技能喊话区域"""
        from .area_selector import get_area_selector
        
        def on_area_selected(x, y, width, height):
            # 恢复主界面显示
            self.parent.setWindowState(Qt.WindowState.WindowNoState)
            self.parent.show()
            self.parent.raise_()
            self.parent.activateWindow()
            
            self.skill_shout_area = (x, y, width, height)
            self.skill_shout_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="技能喊话区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
        
        def on_selection_cancelled():
            # 恢复主界面显示
            self.parent.setWindowState(Qt.WindowState.WindowNoState)
            self.parent.show()
            self.parent.raise_()
            self.parent.activateWindow()
            
        # 最小化主界面以避免遮挡游戏
        self.parent.setWindowState(Qt.WindowState.WindowMinimized)
        
        selector = get_area_selector()
        selector.select_area(on_area_selected, on_selection_cancelled)
    
    def select_boss_hp_area(self):
        """选择Boss血量区域"""
        from .area_selector import get_area_selector
        
        def on_area_selected(x, y, width, height):
            # 恢复主界面显示
            self.parent.show()
            self.parent.raise_()
            self.parent.activateWindow()
            
            self.boss_hp_area = (x, y, width, height)
            self.boss_hp_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="Boss血量区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
        
        def on_selection_cancelled():
            # 恢复主界面显示
            self.parent.show()
            self.parent.raise_()
            self.parent.activateWindow()
        
        # 最小化主界面以避免遮挡游戏
        self.parent.setWindowState(Qt.WindowState.WindowMinimized)
        
        selector = get_area_selector()
        selector.select_area(on_area_selected, on_selection_cancelled)
    
    def add_rule(self):
        """添加规则"""
        from .rule_dialog import RuleDialog
        
        current_dungeon = self.dungeon_combo.currentData()
        
        if not current_dungeon:
            self.logger.warning("尝试添加规则但未选择有效副本")
            InfoBar.warning(
                title="警告",
                content="请先选择副本",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        dialog = RuleDialog(self, current_dungeon)
        if dialog.exec():
            rule_data = dialog.get_rule_data()
            self.add_rule_to_table(rule_data)
            self.save_rules()
            
            InfoBar.success(
                title="成功",
                content="规则添加成功",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
    
    def edit_rule(self):
        """编辑规则"""
        current_row = self.rules_table.currentRow()
        if current_row < 0:
            InfoBar.warning(
                title="警告",
                content="请先选择要编辑的规则",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        current_dungeon = self.dungeon_combo.currentData()
        if not current_dungeon:
            InfoBar.warning(
                title="警告",
                content="请先选择副本",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        from .rule_dialog import RuleDialog
        
        # 获取当前规则数据
        dungeon_config = self.config_manager.dungeons.get(current_dungeon)
        if not dungeon_config or current_row >= len(dungeon_config.rules):
            InfoBar.error(
                title="错误",
                content="无法获取规则数据",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
            
        rule = dungeon_config.rules[current_row]
        rule_data = asdict(rule)
        
        dialog = RuleDialog(self, current_dungeon, rule_data)
        if dialog.exec():
            new_rule_data = dialog.get_rule_data()
            self.update_rule_in_table(current_row, new_rule_data)
            self.save_rules()
            
            InfoBar.success(
                title="成功",
                content="规则编辑成功",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
    
    def delete_rule(self):
        """删除规则"""
        current_row = self.rules_table.currentRow()
        if current_row < 0:
            InfoBar.warning(
                title="警告",
                content="请选择要删除的规则",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        # 确认删除
        from qfluentwidgets import MessageBox
        msg_box = MessageBox(
            title="确认删除",
            content="确定要删除选中的规则吗？",
            parent=self
        )
        if msg_box.exec():
            # 从副本配置中删除规则
            current_dungeon = self.dungeon_combo.currentData()
            if current_dungeon:
                dungeon_config = self.config_manager.dungeons.get(current_dungeon)
                if dungeon_config and current_row < len(dungeon_config.rules):
                    dungeon_config.rules.pop(current_row)
            
            # 从表格中删除行
            self.rules_table.removeRow(current_row)
            self.save_rules()
            InfoBar.success(
                title="成功",
                content="规则已删除",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
    
    def edit_rule_at_row(self, row):
        """编辑指定行的规则"""
        self.rules_table.setCurrentRow(row)
        self.edit_rule()
    
    def delete_rule_at_row(self, row):
        """删除指定行的规则"""
        self.rules_table.setCurrentRow(row)
        self.delete_rule()
    
    def import_rules(self):
        """导入规则"""
        from PySide6.QtWidgets import QFileDialog
        import json
        
        # 检查是否选择了副本
        current_dungeon = self.dungeon_combo.currentData()
        if not current_dungeon:
            InfoBar.warning(
                title="警告",
                content="请先选择一个副本",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        # 选择文件
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "导入规则",
            "",
            "JSON文件 (*.json);;所有文件 (*)"
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                rules_data = json.load(f)
            
            # 验证数据格式
            if not isinstance(rules_data, list):
                raise ValueError("规则文件格式错误：应为规则列表")
            
            # 确认导入
            from qfluentwidgets import MessageBox
            msg_box = MessageBox(
                title="确认导入",
                content=f"将导入 {len(rules_data)} 条规则到当前副本，是否继续？",
                parent=self
            )
            
            if not msg_box.exec():
                return
            
            # 导入规则
            imported_count = 0
            for rule_data in rules_data:
                try:
                    # 验证必需字段
                    if 'watch_text' not in rule_data or 'tts_text' not in rule_data:
                        continue
                    
                    # 添加规则
                    self.add_rule_to_table(rule_data)
                    imported_count += 1
                    
                except Exception as e:
                    self.logger.warning(f"导入规则失败: {e}")
                    continue
            
            # 保存配置
            self.config_manager.save_dungeons()
            
            InfoBar.success(
                title="成功",
                content=f"成功导入 {imported_count} 条规则",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
            self.logger.info(f"成功导入 {imported_count} 条规则到副本 {current_dungeon}")
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"导入规则失败: {str(e)}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            self.logger.error(f"导入规则失败: {e}")
    
    def export_rules(self):
        """导出规则"""
        from PySide6.QtWidgets import QFileDialog
        import json
        from datetime import datetime
        
        # 检查是否选择了副本
        current_dungeon = self.dungeon_combo.currentData()
        if not current_dungeon:
            InfoBar.warning(
                title="警告",
                content="请先选择一个副本",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        # 获取当前副本的规则
        dungeon_config = self.config_manager.dungeons.get(current_dungeon)
        if not dungeon_config or not dungeon_config.rules:
            InfoBar.warning(
                title="警告",
                content="当前副本没有规则可导出",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        # 选择保存位置
        default_filename = f"{current_dungeon}_rules_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出规则",
            default_filename,
            "JSON文件 (*.json);;所有文件 (*)"
        )
        
        if not file_path:
            return
        
        try:
            # 准备导出数据
            rules_data = []
            for rule in dungeon_config.rules:
                rule_dict = {
                    'boss_name': rule.boss_name,
                    'monitor_area': rule.monitor_area,
                    'watch_text': rule.watch_text,
                    'tts_text': rule.tts_text,
                    'flash': rule.flash,
                    'cooldown': rule.cooldown,
                    'hp_threshold': rule.hp_threshold
                }
                rules_data.append(rule_dict)
            
            # 保存文件
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(rules_data, f, ensure_ascii=False, indent=2)
            
            InfoBar.success(
                title="成功",
                content=f"成功导出 {len(rules_data)} 条规则",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
            self.logger.info(f"成功导出 {len(rules_data)} 条规则到文件 {file_path}")
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"导出规则失败: {str(e)}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            self.logger.error(f"导出规则失败: {e}")
    
    def add_rule_to_table(self, rule_data):
        """添加规则到表格和配置"""
        current_dungeon = self.dungeon_combo.currentData()
        if not current_dungeon:
            return
            
        # 获取当前副本配置
        dungeon_config = self.config_manager.dungeons.get(current_dungeon)
        if not dungeon_config:
            return
            
        # 创建新的Rule对象
        from .config_manager import Rule
        new_rule = Rule(
            boss_name=rule_data.get('boss_name', ''),
            monitor_area=rule_data.get('monitor_area', 'skill_cast'),
            watch_text=rule_data['watch_text'],
            tts_text=rule_data['tts_text'],
            flash=rule_data.get('flash', False),
            cooldown=rule_data.get('cooldown', 5.0),
            hp_threshold=rule_data.get('hp_threshold', 20)
        )
        
        # 添加到副本配置
        dungeon_config.rules.append(new_rule)
        
        # 添加到表格
        row = self.rules_table.rowCount()
        self.rules_table.insertRow(row)
        
        self.rules_table.setItem(row, 0, QTableWidgetItem(rule_data['watch_text']))
        self.rules_table.setItem(row, 1, QTableWidgetItem(rule_data['tts_text']))
        self.rules_table.setItem(row, 2, QTableWidgetItem("是" if rule_data.get('flash', False) else "否"))
    
    def get_rule_from_table(self, row):
        """从表格获取规则数据"""
        return {
            'watch_text': self.rules_table.item(row, 0).text(),
            'tts_text': self.rules_table.item(row, 1).text(),
            'enable_flash': self.rules_table.item(row, 2).text() == "是"
        }
    
    def update_rule_in_table(self, row, rule_data):
        """更新表格和配置中的规则"""
        current_dungeon = self.dungeon_combo.currentData()
        if current_dungeon:
            dungeon_config = self.config_manager.dungeons.get(current_dungeon)
            if dungeon_config and row < len(dungeon_config.rules):
                # 更新配置中的规则
                rule = dungeon_config.rules[row]
                rule.boss_name = rule_data.get('boss_name', '')
                rule.monitor_area = rule_data.get('monitor_area', 'skill_cast')
                rule.watch_text = rule_data['watch_text']
                rule.tts_text = rule_data['tts_text']
                rule.flash = rule_data.get('flash', False)
                rule.cooldown = rule_data.get('cooldown', 5.0)
                rule.hp_threshold = rule_data.get('hp_threshold', 20)
        
        # 更新表格显示
        self.rules_table.setItem(row, 0, QTableWidgetItem(rule_data['watch_text']))
        self.rules_table.setItem(row, 1, QTableWidgetItem(rule_data['tts_text']))
        self.rules_table.setItem(row, 2, QTableWidgetItem("是" if rule_data.get('flash', False) else "否"))
    
    def save_rules(self):
        """保存规则到配置"""
        current_dungeon = self.dungeon_combo.currentData()
        if not current_dungeon:
            return
        
        try:
            # 获取当前副本配置
            dungeon_config = self.config_manager.dungeons.get(current_dungeon)
            if not dungeon_config:
                return
            
            # 更新现有规则的表格显示字段
            for row in range(self.rules_table.rowCount()):
                if row < len(dungeon_config.rules):
                    rule = dungeon_config.rules[row]
                    rule.watch_text = self.rules_table.item(row, 0).text()
                    rule.tts_text = self.rules_table.item(row, 1).text()
                    rule.flash = self.rules_table.item(row, 2).text() == "是"
            
            # 保存到配置
            self.config_manager.save_dungeon(current_dungeon, dungeon_config)
            
            InfoBar.success(
                title="成功",
                content="规则已保存",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"保存规则失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )

class ConfigPage(QWidget):
    """配置页面   """
    
    def __init__(self, parent):
        super().__init__()
        print("[启动日志] 进入ConfigPage构造函数")
        self.parent = parent
        self._config_manager = None  # 延迟获取
        self.logger = logging.getLogger("ConfigPage")
        self._data_loaded = False
        self.setup_ui()
        # 延迟加载配置，避免阻塞UI创建
        QTimer.singleShot(150, self._delayed_init)
    
    @property
    def config_manager(self):
        """动态获取配置管理器"""
        if self._config_manager is None:
            self._config_manager = getattr(self.parent, 'config_manager', None)
        return self._config_manager
        
    def _delayed_init(self):
        """延迟初始化数据，避免阻塞UI创建"""
        if self._data_loaded:
            return
            
        try:
            self.logger.info("开始延迟加载ConfigPage数据")
            self.load_config()
            self._data_loaded = True
            self.logger.info("ConfigPage数据加载完成")
        except Exception as e:
            self.logger.error(f"ConfigPage延迟初始化失败: {e}")
        
    def setup_ui(self):
        """设置配置UI"""
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 标题区域 - 与其他页面风格保持一致
        title_widget = QWidget()
        title_layout = QVBoxLayout(title_widget)
        title_layout.setSpacing(8)
        title_layout.setContentsMargins(32, 32, 32, 20)
        
        title = TitleLabel("基础设置")
        subtitle = BodyLabel("配置常用的TTS语音、闪烁效果和监控功能")
        subtitle.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        
        title_layout.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignCenter)
        
        main_layout.addWidget(title_widget)
        
        # 创建滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        # 滚动内容容器
        scroll_content = QWidget()
        scroll_content.setStyleSheet("QWidget { background-color: transparent; }")
        layout = QVBoxLayout(scroll_content)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 10, 30, 30)
        
        # TTS配置卡片
        tts_card = HeaderCardWidget(self)
        tts_card.setTitle("TTS语音配置")
        tts_card.setBorderRadius(8)
        
        tts_widget = QWidget()
        tts_layout = QFormLayout(tts_widget)
        tts_layout.setSpacing(15)
        tts_layout.setContentsMargins(20, 15, 20, 15)
        
        self.voice_combo = ComboBox()
        self.voice_combo.addItems([
            "zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural", "zh-CN-YunjianNeural",
            "zh-CN-XiaoyiNeural", "zh-CN-YunyangNeural", "zh-CN-XiaochenNeural",
            "zh-CN-XiaohanNeural", "zh-CN-XiaomengNeural", "zh-CN-XiaomoNeural",
            "zh-CN-XiaoqiuNeural", "zh-CN-XiaoruiNeural", "zh-CN-XiaoshuangNeural",
            "zh-CN-XiaoxuanNeural", "zh-CN-XiaoyanNeural", "zh-CN-XiaoyouNeural",
            "zh-CN-XiaozhenNeural"
        ])
        
        self.rate_slider = Slider(Qt.Orientation.Horizontal)
        self.rate_slider.setRange(-50, 50)
        self.rate_slider.setValue(0)
        self.rate_label = BodyLabel("0%")
        
        rate_widget = QWidget()
        rate_layout = QHBoxLayout(rate_widget)
        rate_layout.addWidget(self.rate_slider)
        rate_layout.addWidget(self.rate_label)
        
        tts_layout.addRow(BodyLabel("语音:"), self.voice_combo)
        tts_layout.addRow(BodyLabel("语速:"), rate_widget)
        
        # TTS管理按钮区域
        tts_buttons_widget = QWidget()
        tts_buttons_layout = QHBoxLayout(tts_buttons_widget)
        tts_buttons_layout.setContentsMargins(0, 10, 0, 0)
        tts_buttons_layout.setSpacing(12)
        
        # 重新生成所有TTS按钮
        self.regenerate_tts_btn = PrimaryPushButton("🔄 重新生成所有TTS")
        self.regenerate_tts_btn.setMinimumHeight(36)
        
        # 测试TTS按钮
        self.test_tts_config_btn = PushButton("🎵 测试语音")
        self.test_tts_config_btn.setMinimumHeight(36)
        
        tts_buttons_layout.addWidget(self.regenerate_tts_btn)
        tts_buttons_layout.addWidget(self.test_tts_config_btn)
        tts_buttons_layout.addStretch()
        
        tts_layout.addRow("", tts_buttons_widget)
        
        tts_card.viewLayout.addWidget(tts_widget)
        layout.addWidget(tts_card)
        
        # 闪烁效果配置卡片
        flash_card = HeaderCardWidget(self)
        flash_card.setTitle("闪烁效果配置")
        flash_card.setBorderRadius(8)
        
        flash_widget = QWidget()
        flash_layout = QFormLayout(flash_widget)
        flash_layout.setSpacing(15)
        flash_layout.setContentsMargins(20, 15, 20, 15)
        
        self.flash_width_spin = SpinBox()
        self.flash_width_spin.setRange(1, 50)
        self.flash_width_spin.setValue(10)
        
        self.flash_opacity_slider = Slider(Qt.Orientation.Horizontal)
        self.flash_opacity_slider.setRange(10, 100)
        self.flash_opacity_slider.setValue(80)
        self.opacity_label = BodyLabel("80%")
        
        opacity_widget = QWidget()
        opacity_layout = QHBoxLayout(opacity_widget)
        opacity_layout.addWidget(self.flash_opacity_slider)
        opacity_layout.addWidget(self.opacity_label)
        
        self.flash_duration_spin = SpinBox()
        self.flash_duration_spin.setRange(500, 10000)
        self.flash_duration_spin.setValue(2000)
        self.flash_duration_spin.setSuffix(" ms")
        
        flash_layout.addRow(BodyLabel("边框宽度:"), self.flash_width_spin)
        flash_layout.addRow(BodyLabel("透明度:"), opacity_widget)
        flash_layout.addRow(BodyLabel("持续时间:"), self.flash_duration_spin)
        
        flash_card.viewLayout.addWidget(flash_widget)
        layout.addWidget(flash_card)
        
        # OCR配置卡片
        ocr_card = HeaderCardWidget(self)
        ocr_card.setTitle("OCR识别配置")
        ocr_card.setBorderRadius(8)
        
        ocr_widget = QWidget()
        ocr_layout = QFormLayout(ocr_widget)
        ocr_layout.setSpacing(15)
        ocr_layout.setContentsMargins(20, 15, 20, 15)
        
        self.ocr_interval_spin = SpinBox()
        self.ocr_interval_spin.setRange(100, 5000)
        self.ocr_interval_spin.setValue(500)
        self.ocr_interval_spin.setSuffix(" ms")
        
        self.ocr_confidence_slider = Slider(Qt.Orientation.Horizontal)
        self.ocr_confidence_slider.setRange(1, 100)  # 最小值改为1，对应0.01置信度
        self.ocr_confidence_slider.setValue(80)
        self.confidence_label = BodyLabel("0.80")
        
        confidence_widget = QWidget()
        confidence_layout = QHBoxLayout(confidence_widget)
        confidence_layout.addWidget(self.ocr_confidence_slider)
        confidence_layout.addWidget(self.confidence_label)
        
        # OCR引擎固定为标准版本
        ocr_engine_label = BodyLabel("OCR引擎: 标准版本")
        ocr_layout.addRow(ocr_engine_label)
        ocr_layout.addRow(BodyLabel("检测间隔:"), self.ocr_interval_spin)
        ocr_layout.addRow(BodyLabel("识别阈值:"), confidence_widget)
        
        # GPU加速开关
        self.gpu_acceleration_check = CheckBox("启用GPU加速")
        self.gpu_acceleration_check.setChecked(True)
        ocr_layout.addRow(BodyLabel("GPU加速:"), self.gpu_acceleration_check)
        
        # GPU内存限制
        self.gpu_memory_slider = Slider(Qt.Horizontal)
        self.gpu_memory_slider.setRange(256, 2048)  # 256MB - 2GB
        self.gpu_memory_slider.setValue(1024)
        self.gpu_memory_slider.setTickPosition(Slider.TicksBelow)
        self.gpu_memory_slider.setTickInterval(256)
        self.gpu_memory_label = BodyLabel("1024MB")
        self.gpu_memory_slider.valueChanged.connect(lambda v: self.gpu_memory_label.setText(f"{v}MB"))
        gpu_memory_widget = QWidget()
        gpu_memory_layout = QHBoxLayout(gpu_memory_widget)
        gpu_memory_layout.addWidget(self.gpu_memory_slider)
        gpu_memory_layout.addWidget(self.gpu_memory_label)
        gpu_memory_layout.setContentsMargins(0, 0, 0, 0)
        ocr_layout.addRow(BodyLabel("GPU内存限制:"), gpu_memory_widget)
        
        # GPU优先级
        self.gpu_priority_combo = ComboBox()
        self.gpu_priority_combo.addItems(["低 (游戏优先)", "普通", "高 (OCR优先)"])
        self.gpu_priority_combo.setCurrentIndex(0)  # 默认低优先级
        ocr_layout.addRow(BodyLabel("GPU优先级:"), self.gpu_priority_combo)
        
        # 低功耗模式
        self.low_power_check = CheckBox("低功耗模式")
        self.low_power_check.setChecked(False)
        ocr_layout.addRow(BodyLabel("低功耗模式:"), self.low_power_check)
        
        # 性能模式
        self.performance_mode_check = CheckBox("性能模式 (降低质量提升速度)")
        self.performance_mode_check.setChecked(False)
        ocr_layout.addRow(BodyLabel("性能模式:"), self.performance_mode_check)
        
        ocr_card.viewLayout.addWidget(ocr_widget)
        layout.addWidget(ocr_card)
        
        # GPU监控卡片
        gpu_monitor_card = HeaderCardWidget(self)
        gpu_monitor_card.setTitle("GPU性能监控")
        gpu_monitor_card.setBorderRadius(8)
        
        gpu_monitor_widget = QWidget()
        gpu_monitor_layout = QFormLayout(gpu_monitor_widget)
        
        # GPU使用率显示
        self.gpu_usage_label = BodyLabel("GPU使用率: 检测中...")
        gpu_monitor_layout.addRow(self.gpu_usage_label)
        
        # GPU内存使用显示
        self.gpu_memory_label = BodyLabel("GPU内存: 检测中...")
        gpu_monitor_layout.addRow(self.gpu_memory_label)
        
        # GPU温度显示
        self.gpu_temp_label = BodyLabel("GPU温度: 检测中...")
        gpu_monitor_layout.addRow(self.gpu_temp_label)
        
        # 优化建议
        self.gpu_suggestions_label = BodyLabel("优化建议: 检测中...")
        self.gpu_suggestions_label.setWordWrap(True)
        gpu_monitor_layout.addRow(BodyLabel("优化建议:"), self.gpu_suggestions_label)
        
        # 刷新按钮
        self.refresh_gpu_button = PushButton("刷新GPU状态")
        self.refresh_gpu_button.clicked.connect(self.refresh_gpu_status)
        gpu_monitor_layout.addRow(self.refresh_gpu_button)
        
        gpu_monitor_card.viewLayout.addWidget(gpu_monitor_widget)
        layout.addWidget(gpu_monitor_card)
        
        # 监控开关配置卡片
        monitor_card = HeaderCardWidget(self)
        monitor_card.setTitle("监控开关配置")
        monitor_card.setBorderRadius(8)
        
        monitor_widget = QWidget()
        monitor_layout = QFormLayout(monitor_widget)
        monitor_layout.setSpacing(15)
        monitor_layout.setContentsMargins(20, 15, 20, 15)
        
        # 总监控开关
        self.enable_monitoring_check = CheckBox("启用监控系统")
        self.enable_monitoring_check.setChecked(True)
        
        # 各区域监控开关
        self.enable_skill_cast_check = CheckBox("技能读条监控")
        self.enable_skill_cast_check.setChecked(True)  # 默认开启
        
        self.enable_skill_shout_check = CheckBox("技能喊话监控")
        self.enable_skill_shout_check.setChecked(False)  # 默认关闭
        
        self.enable_boss_hp_check = CheckBox("Boss血量监控")
        self.enable_boss_hp_check.setChecked(False)  # 默认关闭
        
        self.enable_boss_name_check = CheckBox("Boss名字监控")
        self.enable_boss_name_check.setChecked(False)  # 默认关闭
        
        monitor_layout.addRow(BodyLabel("总开关:"), self.enable_monitoring_check)
        monitor_layout.addRow(BodyLabel("区域监控:"), self.enable_skill_cast_check)
        monitor_layout.addRow(BodyLabel(""), self.enable_skill_shout_check)
        monitor_layout.addRow(BodyLabel(""), self.enable_boss_hp_check)
        monitor_layout.addRow(BodyLabel(""), self.enable_boss_name_check)
        
        monitor_card.viewLayout.addWidget(monitor_widget)
        layout.addWidget(monitor_card)
        
        # 缓存统计功能已移除（仅优化版OCR使用）
        
        # 连接OCR引擎切换信号
        # OCR引擎固定为标准版本，无需切换事件
        
        # 监控区域配置卡片
        area_card = HeaderCardWidget(self)
        area_card.setTitle("监控区域配置")
        area_card.setBorderRadius(8)
        
        area_widget = QWidget()
        area_layout = QVBoxLayout(area_widget)
        area_layout.setSpacing(20)
        area_layout.setContentsMargins(20, 15, 20, 15)
        
        # Boss名字识别区域
        boss_name_layout = QHBoxLayout()
        boss_name_btn = PrimaryPushButton("选择Boss名字识别区域")
        boss_name_btn.clicked.connect(self.select_boss_name_area_config)
        self.boss_name_label = BodyLabel("未设置")
        boss_name_layout.addWidget(boss_name_btn)
        boss_name_layout.addWidget(self.boss_name_label)
        boss_name_layout.addStretch()
        area_layout.addLayout(boss_name_layout)
        
        # 技能读条区域
        skill_cast_layout = QHBoxLayout()
        skill_cast_btn = PrimaryPushButton("选择技能读条区域")
        skill_cast_btn.clicked.connect(self.select_skill_cast_area)
        self.skill_cast_label = BodyLabel("未设置")
        skill_cast_layout.addWidget(skill_cast_btn)
        skill_cast_layout.addWidget(self.skill_cast_label)
        skill_cast_layout.addStretch()
        area_layout.addLayout(skill_cast_layout)
        
        # 技能喊话区域
        skill_shout_layout = QHBoxLayout()
        skill_shout_btn = PrimaryPushButton("选择技能喊话区域")
        skill_shout_btn.clicked.connect(self.select_skill_shout_area)
        self.skill_shout_label = BodyLabel("未设置")
        skill_shout_layout.addWidget(skill_shout_btn)
        skill_shout_layout.addWidget(self.skill_shout_label)
        skill_shout_layout.addStretch()
        area_layout.addLayout(skill_shout_layout)
        
        # Boss血量区域
        boss_hp_layout = QHBoxLayout()
        boss_hp_btn = PrimaryPushButton("选择Boss血量区域")
        boss_hp_btn.clicked.connect(self.select_boss_hp_area)
        self.boss_hp_label = BodyLabel("未设置")
        boss_hp_layout.addWidget(boss_hp_btn)
        boss_hp_layout.addWidget(self.boss_hp_label)
        boss_hp_layout.addStretch()
        area_layout.addLayout(boss_hp_layout)
        
        area_card.viewLayout.addWidget(area_widget)
        layout.addWidget(area_card)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        save_btn = PrimaryPushButton("保存配置")
        save_btn.clicked.connect(self.save_config)
        reset_btn = PushButton("重置配置")
        reset_btn.clicked.connect(self.reset_config)
        
        button_layout.addWidget(save_btn)
        button_layout.addWidget(reset_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        layout.addStretch()
        
        # 将滚动内容设置到滚动区域
        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)
        
        # 连接信号
        self.rate_slider.valueChanged.connect(lambda v: self.rate_label.setText(f"{v}%"))
        self.flash_opacity_slider.valueChanged.connect(lambda v: self.opacity_label.setText(f"{v}%"))
        self.ocr_confidence_slider.valueChanged.connect(lambda v: self.confidence_label.setText(f"{v/100:.2f}"))
        
        # 连接TTS按钮信号
        self.regenerate_tts_btn.clicked.connect(self.regenerate_all_tts)
        self.test_tts_config_btn.clicked.connect(self.test_tts_voice)
        
        # 初始化区域变量
        self.boss_name_area = None
        self.skill_cast_area = None
        self.skill_shout_area = None
        self.boss_hp_area = None
        
    def load_config(self):
        """加载配置"""
        try:
            config = self.config_manager.system_config
            
            # 设置TTS配置
            voice_index = self.voice_combo.findText(config.tts_voice)
            if voice_index >= 0:
                self.voice_combo.setCurrentIndex(voice_index)
            
            # 解析语速（格式：+0%）
            rate_str = config.tts_rate.replace("+", "").replace("%", "")
            try:
                rate_value = int(rate_str)
                self.rate_slider.setValue(rate_value)
            except ValueError:
                self.rate_slider.setValue(0)
            
            # 设置闪烁配置
            self.flash_width_spin.setValue(config.flash_width)
            opacity_percent = int(config.flash_opacity * 100)
            self.flash_opacity_slider.setValue(opacity_percent)
            
            # 设置OCR配置
            self.ocr_interval_spin.setValue(config.ocr_interval)
            confidence_percent = int(config.ocr_confidence * 100)
            self.ocr_confidence_slider.setValue(confidence_percent)
            
            # 设置GPU加速配置
            self.gpu_acceleration_check.setChecked(config.enable_gpu_acceleration)
            self.gpu_memory_slider.setValue(getattr(config, 'max_gpu_memory_mb', 1024))
            self.gpu_memory_label.setText(f"{getattr(config, 'max_gpu_memory_mb', 1024)}MB")
            
            # 设置GPU优先级
            priority_map = {'low': 0, 'normal': 1, 'high': 2}
            priority_index = priority_map.get(getattr(config, 'gpu_priority', 'low'), 0)
            self.gpu_priority_combo.setCurrentIndex(priority_index)
            
            # 设置性能配置
            self.low_power_check.setChecked(getattr(config, 'enable_low_power_mode', False))
            self.performance_mode_check.setChecked(getattr(config, 'enable_performance_mode', False))
            
            # 设置监控开关配置
            self.enable_monitoring_check.setChecked(config.enable_monitoring)
            self.enable_skill_cast_check.setChecked(config.enable_skill_cast_monitor)
            self.enable_skill_shout_check.setChecked(config.enable_skill_shout_monitor)
            self.enable_boss_hp_check.setChecked(config.enable_boss_hp_monitor)
            self.enable_boss_name_check.setChecked(config.enable_boss_name_monitor)
            
            # 设置监控区域配置
            if config.boss_name_area:
                self.boss_name_area = config.boss_name_area
                self.boss_name_label.setText(f"已设置 ({config.boss_name_area[0]},{config.boss_name_area[1]},{config.boss_name_area[2]},{config.boss_name_area[3]})")
            
            if config.skill_cast_area:
                self.skill_cast_area = config.skill_cast_area
                self.skill_cast_label.setText(f"已设置 ({config.skill_cast_area[0]},{config.skill_cast_area[1]},{config.skill_cast_area[2]},{config.skill_cast_area[3]})")
            
            if config.skill_shout_area:
                self.skill_shout_area = config.skill_shout_area
                self.skill_shout_label.setText(f"已设置 ({config.skill_shout_area[0]},{config.skill_shout_area[1]},{config.skill_shout_area[2]},{config.skill_shout_area[3]})")
            
            if config.boss_hp_area:
                self.boss_hp_area = config.boss_hp_area
                self.boss_hp_label.setText(f"已设置 ({config.boss_hp_area[0]},{config.boss_hp_area[1]},{config.boss_hp_area[2]},{config.boss_hp_area[3]})")
            
            # OCR引擎固定为标准版本，无需初始化切换功能
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"加载配置失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def save_config(self):
        """保存配置"""
        try:
            config = self.config_manager.system_config
            
            # 更新TTS配置
            config.tts_voice = self.voice_combo.currentText()
            rate_value = self.rate_slider.value()
            config.tts_rate = f"+{rate_value}%" if rate_value >= 0 else f"{rate_value}%"
            
            # 更新闪烁配置
            config.flash_width = self.flash_width_spin.value()
            config.flash_opacity = self.flash_opacity_slider.value() / 100.0
            
            # 更新OCR配置
            config.ocr_interval = self.ocr_interval_spin.value()
            config.ocr_confidence = self.ocr_confidence_slider.value() / 100.0
            
            # 更新GPU加速配置
            config.enable_gpu_acceleration = self.gpu_acceleration_check.isChecked()
            config.max_gpu_memory_mb = self.gpu_memory_slider.value()
            
            # 更新GPU优先级
            priority_values = ['low', 'normal', 'high']
            config.gpu_priority = priority_values[self.gpu_priority_combo.currentIndex()]
            
            # 更新性能配置
            config.enable_low_power_mode = self.low_power_check.isChecked()
            config.enable_performance_mode = self.performance_mode_check.isChecked()
            
            # 计算GPU内存分数
            config.gpu_memory_fraction = min(0.8, self.gpu_memory_slider.value() / 2048.0)
            config.gpu_batch_size = 1 if config.enable_low_power_mode else 2
            
            # 更新监控开关配置
            config.enable_monitoring = self.enable_monitoring_check.isChecked()
            config.enable_skill_cast_monitor = self.enable_skill_cast_check.isChecked()
            config.enable_skill_shout_monitor = self.enable_skill_shout_check.isChecked()
            config.enable_boss_hp_monitor = self.enable_boss_hp_check.isChecked()
            config.enable_boss_name_monitor = self.enable_boss_name_check.isChecked()
            
            # OCR引擎固定为标准版本，无需切换
            
            # 更新监控区域配置
            config.boss_name_area = self.boss_name_area
            config.skill_cast_area = self.skill_cast_area
            config.skill_shout_area = self.skill_shout_area
            config.boss_hp_area = self.boss_hp_area
            
            # 保存配置
            self.config_manager.save_system_config()
            
            # 应用配置到组件
            self.parent.configure_components()
            
            InfoBar.success(
                title="成功",
                content="配置已保存并应用",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"保存配置失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def reset_config(self):
        """重置配置"""
        try:
            # 重置为默认值
            self.voice_combo.setCurrentText("zh-CN-XiaoxiaoNeural")
            self.rate_slider.setValue(0)
            self.flash_width_spin.setValue(10)
            self.flash_opacity_slider.setValue(80)
            self.ocr_interval_spin.setValue(500)
            self.ocr_confidence_slider.setValue(80)
            # OCR引擎固定为标准版本
            
            # 重置GPU加速配置
            self.gpu_acceleration_check.setChecked(True)
            self.gpu_memory_slider.setValue(1024)
            self.gpu_memory_label.setText("1024MB")
            self.gpu_priority_combo.setCurrentIndex(0)  # 低优先级
            self.low_power_check.setChecked(False)
            self.performance_mode_check.setChecked(False)
            
            # 重置监控开关配置
            self.enable_monitoring_check.setChecked(True)
            self.enable_skill_cast_check.setChecked(True)  # 默认开启
            self.enable_skill_shout_check.setChecked(False)  # 默认关闭
            self.enable_boss_hp_check.setChecked(False)  # 默认关闭
            self.enable_boss_name_check.setChecked(False)  # 默认关闭
            
            # 重置区域配置
            self.boss_name_area = None
            self.skill_cast_area = None
            self.skill_shout_area = None
            self.boss_hp_area = None
            self.boss_name_label.setText("未设置")
            self.skill_cast_label.setText("未设置")
            self.skill_shout_label.setText("未设置")
            self.boss_hp_label.setText("未设置")
            
            InfoBar.info(
                title="提示",
                content="配置已重置，请点击保存应用",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"重置配置失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def select_skill_cast_area(self):
        """选择技能读条区域"""
        def on_area_selected(x, y, width, height):
            self.skill_cast_area = (x, y, width, height)
            self.skill_cast_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="技能读条区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            # 恢复显示主窗口
            self.setWindowState(Qt.WindowState.WindowNoState)
            self.show()
            self.raise_()
            self.activateWindow()
        
        # 最小化主界面以避免遮挡游戏
        self.setWindowState(Qt.WindowState.WindowMinimized)
        
        area_selector = get_area_selector()
        area_selector.select_area(on_area_selected)
    
    def select_skill_shout_area(self):
        """选择技能喊话区域"""
        def on_area_selected(x, y, width, height):
            self.skill_shout_area = (x, y, width, height)
            self.skill_shout_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="技能喊话区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            # 恢复显示主窗口
            self.setWindowState(Qt.WindowState.WindowNoState)
            self.show()
            self.raise_()
            self.activateWindow()
        
        # 最小化主界面以避免遮挡游戏
        self.setWindowState(Qt.WindowState.WindowMinimized)
        
        area_selector = get_area_selector()
        area_selector.select_area(on_area_selected)
    
    def select_boss_hp_area(self):
        """选择Boss血量区域"""
        def on_area_selected(x, y, width, height):
            self.boss_hp_area = (x, y, width, height)
            self.boss_hp_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="Boss血量区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            # 恢复显示主窗口
            self.setWindowState(Qt.WindowState.WindowNoState)
            self.show()
            self.raise_()
            self.activateWindow()
        
        # 最小化主界面以避免遮挡游戏
        self.setWindowState(Qt.WindowState.WindowMinimized)
        
        area_selector = get_area_selector()
        area_selector.select_area(on_area_selected)
    
    def select_boss_name_area_config(self):
        """选择Boss名字识别区域（配置页面）"""
        def on_area_selected(x, y, width, height):
            # 恢复主界面显示
            self.setWindowState(Qt.WindowState.WindowNoState)
            self.show()
            self.raise_()
            self.activateWindow()
            
            self.boss_name_area = (x, y, width, height)
            self.boss_name_label.setText(f"已设置 ({x},{y},{width},{height})")
            InfoBar.success(
                title="成功",
                content="Boss名字识别区域已设置",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
        
        def on_selection_cancelled():
            # 恢复主界面显示
            self.setWindowState(Qt.WindowState.WindowNoState)
            self.show()
            self.raise_()
        
        # 最小化主界面以避免遮挡游戏
        self.setWindowState(Qt.WindowState.WindowMinimized)
        
        area_selector = get_area_selector()
        area_selector.select_area(on_area_selected, cancel_callback=on_selection_cancelled)
    
    # OCR引擎切换功能已移除
    
    # 缓存统计功能已移除
    
    # OCR引擎切换功能已移除
    
    def refresh_gpu_status(self):
        """刷新GPU状态显示"""
        # 调用父窗口的GPU状态刷新方法
        if hasattr(self.parent, 'refresh_gpu_status'):
            self.parent.refresh_gpu_status()
        else:
            # 如果父窗口没有该方法，直接在这里实现
            try:
                # 获取GPU统计信息
                stats = self.parent.gpu_monitor.get_gpu_stats()
                
                if stats and stats.get('available', False):
                    # 更新GPU使用率
                    gpu_usage = self.parent.gpu_monitor.get_total_gpu_usage()
                    if hasattr(self, 'gpu_usage_label'):
                        self.gpu_usage_label.setText(f"GPU使用率: {gpu_usage:.1f}%")
                    
                    # 更新GPU内存
                    memory_used, memory_total = self.parent.gpu_monitor.get_total_memory_usage()
                    if memory_total > 0:
                        memory_percent = (memory_used / memory_total) * 100
                        if hasattr(self, 'gpu_memory_label'):
                            self.gpu_memory_label.setText(f"GPU内存: {memory_used:.0f}MB / {memory_total:.0f}MB ({memory_percent:.1f}%)")
                    else:
                        if hasattr(self, 'gpu_memory_label'):
                            self.gpu_memory_label.setText("GPU内存: 不可用")
                    
                    # 更新GPU温度
                    temperatures = stats.get('gpu_temperature', [])
                    if temperatures and max(temperatures) > 0:
                        max_temp = max(temperatures)
                        if hasattr(self, 'gpu_temp_label'):
                            self.gpu_temp_label.setText(f"GPU温度: {max_temp:.0f}°C")
                    else:
                        if hasattr(self, 'gpu_temp_label'):
                            self.gpu_temp_label.setText("GPU温度: 不可用")
                    
                    # 获取优化建议
                    suggestions = self.parent.gpu_monitor.get_optimization_suggestions()
                    if suggestions:
                        if hasattr(self, 'gpu_suggestions_label'):
                            self.gpu_suggestions_label.setText(f"优化建议: {'; '.join(suggestions)}")
                    else:
                        if hasattr(self, 'gpu_suggestions_label'):
                            self.gpu_suggestions_label.setText("优化建议: 当前配置良好")
                else:
                    # GPU不可用时的显示
                    if hasattr(self, 'gpu_usage_label'):
                        self.gpu_usage_label.setText("GPU使用率: 不可用")
                    if hasattr(self, 'gpu_memory_label'):
                        self.gpu_memory_label.setText("GPU内存: 不可用")
                    if hasattr(self, 'gpu_temp_label'):
                        self.gpu_temp_label.setText("GPU温度: 不可用")
                    if hasattr(self, 'gpu_suggestions_label'):
                        self.gpu_suggestions_label.setText("优化建议: GPU不可用或未检测到")
                    
            except Exception as e:
                if hasattr(self, 'logger'):
                    self.logger.error(f"刷新GPU状态时发生错误: {e}")
                elif hasattr(self.parent, 'logger'):
                    self.parent.logger.error(f"刷新GPU状态时发生错误: {e}")
                if hasattr(self, 'gpu_usage_label'):
                    self.gpu_usage_label.setText("GPU使用率: 错误")
                if hasattr(self, 'gpu_memory_label'):
                    self.gpu_memory_label.setText("GPU内存: 错误")
                if hasattr(self, 'gpu_temp_label'):
                    self.gpu_temp_label.setText("GPU温度: 错误")
                if hasattr(self, 'gpu_suggestions_label'):
                    self.gpu_suggestions_label.setText("优化建议: 无法获取GPU信息")
    
    def regenerate_all_tts(self):
        """重新生成所有TTS音频"""
        try:
            # 显示确认对话框
            from qfluentwidgets import MessageBox
            from .tts_progress_dialog import TTSProgressDialog
            
            msg_box = MessageBox(
                "确认重新生成",
                "这将删除所有现有的TTS音频文件并重新生成，可能需要较长时间。\n\n确定要继续吗？",
                self
            )
            
            if msg_box.exec():
                # 先保存当前配置
                self.save_config()
                
                # 禁用按钮防止重复点击
                self.regenerate_tts_btn.setEnabled(False)
                self.regenerate_tts_btn.setText("🔄 生成中...")
                
                # 收集所有需要生成TTS的文本
                texts_to_generate = []
                for dungeon_name, dungeon_config in self.parent.config_manager.dungeons.items():
                    for rule in dungeon_config.rules:
                        if rule.tts_text and rule.tts_text.strip():
                            texts_to_generate.append(rule.tts_text)
                
                if not texts_to_generate:
                    InfoBar.warning(
                        title="提示",
                        content="没有找到需要生成TTS的文本",
                        orient=Qt.Orientation.Horizontal,
                        isClosable=True,
                        position=InfoBarPosition.TOP,
                        duration=3000,
                        parent=self
                    )
                    # 恢复按钮状态
                    self.regenerate_tts_btn.setEnabled(True)
                    self.regenerate_tts_btn.setText("🔄 重新生成所有TTS")
                    return
                
                # 创建并显示进度对话框
                progress_dialog = TTSProgressDialog(self)
                progress_dialog.start_generation(len(texts_to_generate))
                
                # 连接TTS管理器的信号
                def on_generation_completed(text: str, success: bool):
                    """单个音频生成完成"""
                    if not progress_dialog.is_cancelled:
                        progress_dialog.update_progress(text, success)
                
                def on_batch_completed(success_count: int, total_count: int):
                    """批量生成完成"""
                    progress_dialog.complete_generation(success_count, total_count)
                    
                    # 恢复按钮状态
                    self.regenerate_tts_btn.setEnabled(True)
                    self.regenerate_tts_btn.setText("🔄 重新生成所有TTS")
                    
                    # 显示完成提示
                    if success_count == total_count:
                        InfoBar.success(
                            title="生成完成",
                            content=f"所有TTS音频文件已重新生成完成！成功 {success_count} 个",
                            orient=Qt.Orientation.Horizontal,
                            isClosable=True,
                            position=InfoBarPosition.TOP,
                            duration=3000,
                            parent=self
                        )
                    else:
                        failed_count = total_count - success_count
                        InfoBar.warning(
                            title="生成完成",
                            content=f"TTS生成完成，成功 {success_count} 个，失败 {failed_count} 个",
                            orient=Qt.Orientation.Horizontal,
                            isClosable=True,
                            position=InfoBarPosition.TOP,
                            duration=5000,
                            parent=self
                        )
                    
                    # 断开信号连接
                    try:
                        self.parent.tts_manager.generation_completed.disconnect(on_generation_completed)
                        self.parent.tts_manager.batch_generation_completed.disconnect(on_batch_completed)
                    except:
                        pass
                
                # 连接信号
                self.parent.tts_manager.generation_completed.connect(on_generation_completed)
                self.parent.tts_manager.batch_generation_completed.connect(on_batch_completed)
                
                # 显示进度对话框
                progress_dialog.show()
                
                # 开始生成
                self.parent.tts_manager.regenerate_all_audio(texts_to_generate, force=True)
                
        except Exception as e:
            self.logger.error(f"重新生成TTS时发生错误: {e}")
            InfoBar.error(
                title="错误",
                content=f"重新生成TTS失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
            # 恢复按钮状态
            self.regenerate_tts_btn.setEnabled(True)
            self.regenerate_tts_btn.setText("🔄 重新生成所有TTS")
    
    def test_tts_voice(self):
        """测试当前TTS语音配置"""
        try:
            # 先保存当前配置
            self.save_config()
            
            # 测试文本
            test_text = "这是TTS语音测试，当前语音配置正常工作。"
            
            InfoBar.info(
                title="测试中",
                content="正在测试TTS语音配置...",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            
            # 调用TTS管理器的测试方法
            self.parent.tts_manager.speak(test_text)
            
        except Exception as e:
            self.logger.error(f"测试TTS语音时发生错误: {e}")
            InfoBar.error(
                title="错误",
                content=f"测试TTS语音失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )

class LogPage(QWidget):
    """日志页面   """
    
    def __init__(self, parent):
        super().__init__()
        print("[启动日志] LogPage构造函数开始")
        self.parent = parent
        self.setup_ui()
        print("[启动日志] LogPage构造函数结束")
        
    def setup_ui(self):
        """设置日志UI"""
        layout = QVBoxLayout(self)
        layout.setSpacing(24)  # 与其他页面保持一致的间距
        layout.setContentsMargins(32, 32, 32, 32)  # 与其他页面保持一致的边距
        
        # 标题区域 - 与其他页面风格保持一致
        title_widget = QWidget()
        title_layout = QVBoxLayout(title_widget)
        title_layout.setSpacing(8)
        title_layout.setContentsMargins(0, 0, 0, 20)
        
        title = TitleLabel("运行日志")
        subtitle = BodyLabel("查看系统运行状态和错误信息")
        subtitle.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        
        title_layout.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(title_widget)
        
        # 日志卡片
        log_card = HeaderCardWidget(self)
        log_card.setTitle("实时日志")
        log_card.setBorderRadius(8)
        
        # 日志文本框
        self.text_edit = PlainTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setMinimumHeight(400)
        
        # 设置日志文本框样式
        self.text_edit.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3c3c3c;
                border-radius: 6px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 12px;
                padding: 10px;
            }
        """)
        
        log_card.viewLayout.addWidget(self.text_edit)
        layout.addWidget(log_card)
        
        # 控制按钮
        button_layout = QHBoxLayout()
        self.clear_btn = PushButton("清空日志")
        self.save_btn = PrimaryPushButton("保存日志")
        
        button_layout.addWidget(self.clear_btn)
        button_layout.addWidget(self.save_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # 连接信号
        self.clear_btn.clicked.connect(self.clear_log)
        self.save_btn.clicked.connect(self.save_log)
        
    def clear_log(self):
        """清空日志"""
        self.text_edit.clear()
        InfoBar.info(
            title="提示",
            content="日志已清空",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=1500,
            parent=self
        )
        
    def save_log(self):
        """保存日志到文件"""
        try:
            from datetime import datetime
            import os
            
            # 创建logs目录
            logs_dir = "logs"
            if not os.path.exists(logs_dir):
                os.makedirs(logs_dir)
            
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(logs_dir, f"dbm_log_{timestamp}.txt")
            
            # 保存日志内容
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(self.text_edit.toPlainText())
            
            InfoBar.success(
                title="成功",
                content=f"日志已保存到: {filename}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"保存日志失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )

class MainWindow(FluentWindow):
    """主窗口 - 使用Fluent Design"""
    def __init__(self):
        """
        主窗口构造函数，负责初始化所有核心管理器、主题、UI和系统模块。
        采用同步初始化方式，确保所有组件按正确顺序加载。
        """
        print(f"[启动] MainWindow 初始化开始")
        super().__init__()
        
        import time
        _mw_start = time.perf_counter()
        
        # 初始化日志系统
        self.logger = logging.getLogger("MainWindow")
        self.logger.info("诛仙世界DBM系统启动")
        
        # 初始化错误处理器
        self.error_handler = get_error_handler()
        
        # 初始化日志管理器
        try:
            from .fixed_log_manager import get_fixed_log_manager
            self.log_manager = get_fixed_log_manager()
            self.logger.info("日志管理器初始化完成")
        except Exception as e:
            self.logger.error(f"日志管理器初始化失败: {e}")
            self.log_manager = None
        
        # 设置窗口属性
        self.setWindowTitle("Choyeon DBM")
        self.setMinimumSize(1280, 1230)
        self.resize(1280, 1230)
        
        # 设置主题
        self.setup_theme()
        
        # 按顺序初始化所有管理器
        self._init_all_managers()
        
        # 创建UI
        self.setup_ui()
        
        # 初始化其他核心系统模块
        self.init_remaining_modules()
        
        # 配置所有组件
        self._configure_all_components()
        
        dur = time.perf_counter() - _mw_start
        self.logger.info(f"MainWindow 初始化完成, 耗时 {dur:.3f}s")
        print(f"[启动] MainWindow 初始化完成, 耗时 {dur:.3f}s")

    
    def _init_all_managers(self):
        """按顺序初始化所有管理器"""
        self.logger.info("开始初始化所有管理器")
        
        # 1. 首先初始化配置管理器
        self._init_config_manager()
        
        # 2. 初始化主题管理器（需要配置管理器）
        self._init_theme_manager()
        
        # 3. 初始化其他核心管理器
        self._init_inspector_manager()
        self._init_flash_manager()
        self._init_tts_manager()
        
        self.logger.info("所有管理器初始化完成")
            
    def _init_config_manager(self):
        """同步初始化ConfigManager"""
        try:
            from .config_manager import ConfigManager
            self.config_manager = ConfigManager()
            self.logger.info("ConfigManager初始化完成")
        except Exception as e:
            self.logger.error(f"ConfigManager初始化失败: {e}")
            # 创建一个最小配置管理器以避免None引用
            self.config_manager = None
            raise e
    
    def _init_theme_manager(self):
        """同步初始化ThemeManager"""
        try:
            self.theme_manager = initialize_theme_manager(self.config_manager)
            self.logger.info("ThemeManager初始化完成")
        except Exception as e:
            self.logger.error(f"ThemeManager初始化失败: {e}")
            self.theme_manager = None
    
    def _init_inspector_manager(self):
        """同步初始化InspectorManager"""
        try:
            from .ocr_inspector import InspectorManager
            self.inspector_manager = InspectorManager()
            self.logger.info("InspectorManager初始化完成")
        except Exception as e:
            self.logger.error(f"InspectorManager初始化失败: {e}")
            self.inspector_manager = None
    
    def _init_flash_manager(self):
        """同步初始化FlashManager"""
        try:
            from .flash_effect import get_flash_manager
            self.flash_manager = get_flash_manager()
            self.logger.info("FlashManager初始化完成")
        except Exception as e:
            self.logger.error(f"FlashManager初始化失败: {e}")
            self.flash_manager = None
        
    def _init_tts_manager(self):
        """同步初始化TTSManager"""
        try:
            from .tts_manager import TTSManager
            # 确保config_manager已初始化
            if self.config_manager and hasattr(self.config_manager, 'system_config'):
                audio_path = self.config_manager.system_config.audio_path
            else:
                audio_path = "./audio"  # 默认路径
            self.tts_manager = TTSManager(audio_path)
            self.logger.info("TTSManager初始化完成")
        except Exception as e:
            self.logger.error(f"TTSManager初始化失败: {e}")
            self.tts_manager = None
    
    def init_remaining_modules(self):
        """初始化剩余的核心系统模块"""
        try:
            # 初始化剩余的核心系统模块
            self.performance_monitor = get_performance_monitor()
            self.logger.info("性能监控器初始化完成")
            
            # 设置全局异常处理
            self.error_handler.setup_global_exception_handler()
            self.logger.info("全局异常处理器设置完成")
            
            # 初始化剩余管理器
            self.logger_manager = get_logger_manager()
            self.logger.info("日志管理器初始化完成")
            
            self.gpu_monitor = GPUMonitor()
            self.logger.info("GPU监控器初始化完成")
            
            # 设置信号连接
            self.setup_connections()
            self.logger.info("信号连接设置完成")
            
            # 设置日志
            self.setup_logging()
            self.logger.info("日志系统设置完成")
            
            # 确保窗口大小正确应用
            self.adjustSize()
            self.resize(1280, 1230)
            
            self.logger.info("所有核心系统模块初始化完成")
            
        except Exception as e:
            self.logger.error(f"核心系统模块初始化失败: {e}")
            import traceback
            traceback.print_exc()
    
    def showEvent(self, event):
        """窗口显示事件 - 确保窗口大小正确"""
        super().showEvent(event)
        # 使用QTimer延迟强制设置窗口大小，确保在窗口完全显示后执行
        QTimer.singleShot(50, self.force_window_size)
    
    def force_window_size(self):
        """强制设置窗口大小"""
        self.resize(1280, 1230)
        # 移除最小尺寸限制，允许用户自由调整窗口大小
        # self.setMinimumSize(1280, 1230)
        self.center_window()
        # 强制刷新窗口
        self.update()
        self.repaint()
    
    def center_window(self):
        """将窗口居中显示"""
        screen = QApplication.primaryScreen().geometry()
        window_geometry = self.geometry()
        x = (screen.width() - window_geometry.width()) // 2
        y = (screen.height() - window_geometry.height()) // 2
        self.move(x, y)
    
    def setup_theme(self):
        """设置Fluent主题和亚克力效果"""
        import time, traceback
        t0 = time.perf_counter()
        try:
            # 使用主题管理器设置主题
            if hasattr(self, 'theme_manager') and self.theme_manager:
                self.theme_manager.apply_theme()
                self.logger.info("使用主题管理器设置主题")
            else:
                # 回退到默认主题设置
                from qfluentwidgets import setTheme, Theme, isDarkTheme
                if isDarkTheme():
                    setTheme(Theme.DARK)
                else:
                    setTheme(Theme.LIGHT)
                self.logger.info("使用默认主题设置")
                
            # TODO: 如需恢复亚克力效果请取消以下行注释
            # self.setMicaEffectEnabled(True)
            
        except Exception as e:
            self.logger.error(f"主题设置失败: {e}")
        finally:
            dur = time.perf_counter() - t0
            print(f"[启动跟踪] setup_theme 完成, 耗时 {dur:.3f}s")
        # 移除自定义样式，使用qfluentwidgets默认主题
        # 这样可以完美支持双主题切换（浅色/暗色）
    
    def setup_ui(self):
        """设置UI - 使用Fluent导航"""
        import time
        import traceback
        try:
            t0 = time.time()
            print(f"[启动日志] 开始初始化FluentMainPage: {t0}")
            self.main_page = None
            try:
                self.main_page = FluentMainPage(self)
            except Exception as e:
                print(f"[异常] FluentMainPage初始化失败: {e}")
                traceback.print_exc()
            t1 = time.time()
            print(f"[启动日志] FluentMainPage初始化完成, 用时: {t1-t0:.3f}s")
            if self.main_page:
                self.main_page.setObjectName("main_page")
                self.addSubInterface(self.main_page, FluentIcon.HOME, "主页面")

            t2 = time.time()
            print(f"[启动日志] 开始初始化RulesManagePage: {t2}")
            self.rules_page = None
            try:
                self.rules_page = RulesManagePage(self)
            except Exception as e:
                print(f"[异常] RulesManagePage初始化失败: {e}")
                traceback.print_exc()
            t3 = time.time()
            print(f"[启动日志] RulesManagePage初始化完成, 用时: {t3-t2:.3f}s")
            if self.rules_page:
                self.rules_page.setObjectName("rules_page")
                self.addSubInterface(self.rules_page, FluentIcon.TILES, "规则管理")

            t4 = time.time()
            print(f"[启动日志] 开始初始化ConfigPage: {t4}")
            self.config_page = None
            try:
                self.config_page = ConfigPage(self)
            except Exception as e:
                print(f"[异常] ConfigPage初始化失败: {e}")
                traceback.print_exc()
            t5 = time.time()
            print(f"[启动日志] ConfigPage初始化完成, 用时: {t5-t4:.3f}s")
            if self.config_page:
                self.config_page.setObjectName("config_page")
                self.addSubInterface(self.config_page, FluentIcon.SETTING, "基础设置")

            t6 = time.time()
            print(f"[启动日志] 开始初始化AdvancedSettingsPage: {t6}")
            self.advanced_settings_page = None
            try:
                self.advanced_settings_page = AdvancedSettingsPage(self.config_manager, self)
            except Exception as e:
                print(f"[异常] AdvancedSettingsPage初始化失败: {e}")
                traceback.print_exc()
            t7 = time.time()
            print(f"[启动日志] AdvancedSettingsPage初始化完成, 用时: {t7-t6:.3f}s")
            if self.advanced_settings_page:
                self.advanced_settings_page.setObjectName("advanced_settings_page")
                self.addSubInterface(self.advanced_settings_page, FluentIcon.DEVELOPER_TOOLS, "高级设置")

            t8 = time.time()
            print(f"[启动日志] 开始初始化LogPage: {t8}")
            self.log_page = None
            try:
                self.log_page = LogPage(self)
            except Exception as e:
                print(f"[异常] LogPage初始化失败: {e}")
                traceback.print_exc()
            t9 = time.time()
            print(f"[启动日志] LogPage初始化完成, 用时: {t9-t8:.3f}s")
            if self.log_page:
                self.log_page.setObjectName("log_page")
                self.addSubInterface(self.log_page, FluentIcon.HISTORY, "运行日志")

            t10 = time.time()
            print(f"[启动日志] 开始初始化AboutPage: {t10}")
            self.about_page = None
            try:
                self.about_page = AboutPage(self)
            except Exception as e:
                print(f"[异常] AboutPage初始化失败: {e}")
                traceback.print_exc()
            t11 = time.time()
            print(f"[启动日志] AboutPage初始化完成, 用时: {t11-t10:.3f}s")
            if self.about_page:
                self.about_page.setObjectName("about_page")
                self.addSubInterface(self.about_page, FluentIcon.INFO, "关于", NavigationItemPosition.BOTTOM)

            # 设置默认页面
            if self.main_page:
                self.stackedWidget.setCurrentWidget(self.main_page)
        except Exception as e:
            print(f"[异常] setup_ui主流程异常: {e}")
            traceback.print_exc()
    
    def setup_connections(self):
        """设置信号连接"""
        # 主页面的信号连接在其自身的setup_connections中处理
        # 这里可以添加全局的信号连接
        pass
    
    def setup_logging(self):
        """设置日志系统"""
        # 确保log_page已创建后再设置text_widget
        if hasattr(self, 'log_page') and hasattr(self.log_page, 'text_edit') and self.log_manager:
            try:
                self.log_manager.set_text_widget(self.log_page.text_edit)
                self.logger.info("日志显示控件已连接")
                # 发送一条测试消息
                self.logger.info("日志系统初始化完成，开始显示实时日志")
            except Exception as e:
                self.logger.error(f"连接日志显示控件失败: {e}")
    
    def _configure_all_components(self):
        """配置所有系统组件"""
        self.logger.info("开始配置系统组件")
        
        # 检查必要的管理器是否已初始化
        if self.config_manager is None:
            self.logger.error("配置管理器未初始化，无法配置组件")
            return
            
        try:
            system_config = self.config_manager.system_config
            
            # 配置TTS
            if self.tts_manager is not None:
                self.tts_manager.set_voice_config(
                    system_config.tts_voice,
                    system_config.tts_rate
                )
                self.logger.info("TTS配置完成")
            
            # 配置闪烁效果
            if self.flash_manager is not None:
                self.flash_manager.configure(
                    width=system_config.flash_width,
                    opacity=system_config.flash_opacity
                )
                self.logger.info("闪烁效果配置完成")
            
            # 配置OCR参数
            if self.inspector_manager is not None:
                gpu_config = {
                    'memory_fraction': getattr(system_config, 'gpu_memory_fraction', 0.3),
                    'batch_size': getattr(system_config, 'gpu_batch_size', 1),
                    'priority': getattr(system_config, 'gpu_priority', 'low'),
                    'memory_growth': getattr(system_config, 'enable_gpu_memory_growth', True),
                    'max_memory_mb': getattr(system_config, 'max_gpu_memory_mb', 1024)
                }
                
                self.inspector_manager.configure_ocr(
                    interval=system_config.ocr_interval / 1000.0,  # 毫秒转秒
                    confidence=system_config.ocr_confidence,
                    enable_gpu=system_config.enable_gpu_acceleration,
                    gpu_config=gpu_config
                )
                
                # 配置监控开关
                monitor_switches = {
                    'skill_cast': system_config.enable_skill_cast_monitor,
                    'skill_shout': system_config.enable_skill_shout_monitor,
                    'boss_hp': system_config.enable_boss_hp_monitor,
                    'boss_name': system_config.enable_boss_name_monitor
                }
                self.inspector_manager.update_monitor_switches(monitor_switches)
                self.logger.info("OCR配置完成")
            
            # 启动GPU监控
            if hasattr(self, 'gpu_monitor') and system_config.enable_gpu_acceleration:
                self.gpu_monitor.start_monitoring()
                self.logger.info("GPU监控已启动")
                # 延迟刷新GPU状态
                QTimer.singleShot(1000, self.refresh_gpu_status)
            
            # 启动性能监控
            if hasattr(self, 'performance_monitor'):
                self.performance_monitor.start_monitoring()
                self.logger.info("性能监控已启动")
            
            # 配置日志管理器
            if hasattr(self, 'log_manager'):
                self.logger.info("日志系统配置完成")
            
            self.logger.info("所有系统组件配置完成")
            
        except Exception as e:
            self.logger.error(f"配置系统组件时发生错误: {e}")
            import traceback
            traceback.print_exc()
    
    def configure_components(self):
        """兼容性方法，重定向到新的配置方法"""
        self._configure_all_components()
        
        # 刷新副本列表
        if hasattr(self, 'main_page') and self.config_manager is not None:
            try:
                self.main_page.refresh_dungeon_list()
            except Exception as e:
                self.logger.error(f"刷新副本列表失败: {e}")
    def refresh_gpu_status(self):
        """刷新GPU状态显示"""
        try:
            # 获取GPU统计信息
            stats = self.gpu_monitor.get_gpu_stats()
            
            if stats and stats.get('available', False):
                # 更新GPU使用率
                gpu_usage = self.gpu_monitor.get_total_gpu_usage()
                if hasattr(self.config_page, 'gpu_usage_label'):
                    self.config_page.gpu_usage_label.setText(f"GPU使用率: {gpu_usage:.1f}%")
                
                # 更新GPU内存
                memory_used, memory_total = self.gpu_monitor.get_total_memory_usage()
                if memory_total > 0:
                    memory_percent = (memory_used / memory_total) * 100
                    if hasattr(self.config_page, 'gpu_memory_label'):
                        self.config_page.gpu_memory_label.setText(f"GPU内存: {memory_used:.0f}MB / {memory_total:.0f}MB ({memory_percent:.1f}%)")
                else:
                    if hasattr(self.config_page, 'gpu_memory_label'):
                        self.config_page.gpu_memory_label.setText("GPU内存: 不可用")
                
                # 更新GPU温度
                temperatures = stats.get('gpu_temperature', [])
                if temperatures and max(temperatures) > 0:
                    max_temp = max(temperatures)
                    if hasattr(self.config_page, 'gpu_temp_label'):
                        self.config_page.gpu_temp_label.setText(f"GPU温度: {max_temp:.0f}°C")
                else:
                    if hasattr(self.config_page, 'gpu_temp_label'):
                        self.config_page.gpu_temp_label.setText("GPU温度: 不可用")
                
                # 获取优化建议
                suggestions = self.gpu_monitor.get_optimization_suggestions()
                if suggestions:
                    if hasattr(self.config_page, 'gpu_suggestions_label'):
                        self.config_page.gpu_suggestions_label.setText(f"优化建议: {'; '.join(suggestions)}")
                else:
                    if hasattr(self.config_page, 'gpu_suggestions_label'):
                        self.config_page.gpu_suggestions_label.setText("优化建议: 当前配置良好")
            else:
                # GPU不可用时的显示
                if hasattr(self.config_page, 'gpu_usage_label'):
                    self.config_page.gpu_usage_label.setText("GPU使用率: 不可用")
                if hasattr(self.config_page, 'gpu_memory_label'):
                    self.config_page.gpu_memory_label.setText("GPU内存: 不可用")
                if hasattr(self.config_page, 'gpu_temp_label'):
                    self.config_page.gpu_temp_label.setText("GPU温度: 不可用")
                if hasattr(self.config_page, 'gpu_suggestions_label'):
                    self.config_page.gpu_suggestions_label.setText("优化建议: GPU不可用或未检测到")
                
        except Exception as e:
            self.logger.error(f"刷新GPU状态时发生错误: {e}")
            if hasattr(self.config_page, 'gpu_usage_label'):
                self.config_page.gpu_usage_label.setText("GPU使用率: 错误")
            if hasattr(self.config_page, 'gpu_memory_label'):
                self.config_page.gpu_memory_label.setText("GPU内存: 错误")
            if hasattr(self.config_page, 'gpu_temp_label'):
                self.config_page.gpu_temp_label.setText("GPU温度: 错误")
            if hasattr(self.config_page, 'gpu_suggestions_label'):
                self.config_page.gpu_suggestions_label.setText("优化建议: 无法获取GPU信息")
    
    def closeEvent(self, event):
        """关闭事件"""
        try:
            # 停止监控
            if self.main_page.is_monitoring:
                self.main_page.stop_monitoring()
            
            # 停止所有效果
            if hasattr(self, 'flash_manager') and self.flash_manager:
                self.flash_manager.stop_all_flash()
            if hasattr(self, 'tts_manager') and self.tts_manager:
                self.tts_manager.stop_playback()
            
            # 停止GPU监控
            if hasattr(self, 'gpu_monitor'):
                self.gpu_monitor.stop_monitoring()
            
            # 停止性能监控
            if hasattr(self, 'performance_monitor'):
                self.performance_monitor.stop_monitoring()
                self.log_manager.info("性能监控已停止")
            
            # 生成并保存错误报告（如果有错误）
            if hasattr(self, 'error_handler'):
                try:
                    error_report = self.error_handler.generate_error_report()
                    if error_report and error_report.get('errors'):
                        self.error_handler.export_error_report()
                        self.log_manager.info("错误报告已导出")
                except Exception as e:
                    self.log_manager.error(f"导出错误报告失败: {e}")
            
            # 清理日志管理器
            if hasattr(self, 'log_manager') and self.log_manager:
                # 检查是否有cleanup_old_logs方法
                if hasattr(self.log_manager, 'cleanup_old_logs'):
                    self.log_manager.cleanup_old_logs()
                self.log_manager.info("诛仙世界DBM系统关闭")
            
            if hasattr(self, 'logger') and self.logger:
                self.logger.info("诛仙世界DBM系统关闭")
            
            # 清理全局启动画面引用
            try:
                import main
                if hasattr(main, 'clear_global_splash'):
                    main.clear_global_splash()
            except Exception as e:
                print(f"清理启动画面时出错: {e}")
            
            event.accept()
            
        except Exception as e:
            if hasattr(self, 'log_manager') and self.log_manager:
                self.log_manager.error(f"关闭应用时发生错误: {e}")
            elif hasattr(self, 'logger') and self.logger:
                self.logger.error(f"关闭应用时发生错误: {e}")
            else:
                print(f"关闭应用时发生错误: {e}")
            event.accept()
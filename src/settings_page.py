# -*- coding: utf-8 -*-
"""
设置页面模块

提供分类清晰的设置界面，包括基础设置、高级设置、性能优化等。
"""

import logging
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QFileDialog, QMessageBox
)
from qfluentwidgets import (
    HeaderCardWidget, SimpleCardWidget, BodyLabel, TitleLabel, SubtitleLabel,
    ComboBox, Slider, SpinBox, DoubleSpinBox, SwitchButton, PushButton,
    PrimaryPushButton, FluentIcon as FIF, InfoBar, InfoBarPosition,
    ScrollArea, ExpandLayout, SettingCardGroup, ComboBoxSettingCard,
    RangeSettingCard, SwitchSettingCard, PushSettingCard, HyperlinkCard,
    ColorSettingCard, FolderListSettingCard, RangeConfigItem, RangeValidator
)
from .theme_manager import get_theme_manager


class AdvancedSettingsPage(QWidget):
    """高级设置页面"""
    
    # 信号定义
    config_changed = Signal()
    
    def __init__(self, config_manager=None, parent=None):
        super().__init__()
        print("[启动日志] AdvancedSettingsPage构造函数开始")
        self.config_manager = config_manager
        self.parent = parent
        self.logger = logging.getLogger("AdvancedSettingsPage")
        
        # 获取主题管理器
        self.theme_manager = get_theme_manager(config_manager)
        
        self._data_loaded = False
        self.setup_ui()
        self._setup_theme_connections()
        # 延迟加载配置，避免阻塞UI创建
        QTimer.singleShot(200, self._delayed_init)
        print("[启动日志] AdvancedSettingsPage构造函数结束")
        
    def _delayed_init(self):
        """延迟初始化数据，避免阻塞UI创建"""
        if self._data_loaded:
            return
            
        try:
            self.logger.info("开始延迟加载AdvancedSettingsPage数据")
            self.load_config()
            self._data_loaded = True
            self.logger.info("AdvancedSettingsPage数据加载完成")
        except Exception as e:
            self.logger.error(f"AdvancedSettingsPage延迟初始化失败: {e}")
        
    def setup_ui(self):
        """设置UI界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 标题区域
        title_widget = QWidget()
        title_layout = QVBoxLayout(title_widget)
        title_layout.setSpacing(8)
        title_layout.setContentsMargins(32, 32, 32, 20)
        
        title = TitleLabel("高级设置")
        subtitle = BodyLabel("配置系统的高级功能和性能参数")
        subtitle.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        
        title_layout.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignCenter)
        
        main_layout.addWidget(title_widget)
        
        # 创建滚动区域
        scroll_area = ScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # 滚动内容
        scroll_content = QWidget()
        self.expand_layout = ExpandLayout(scroll_content)
        self.expand_layout.setSpacing(20)
        self.expand_layout.setContentsMargins(30, 10, 30, 30)
        
        # 创建设置组
        self._create_ocr_settings()
        self._create_tts_settings()
        self._create_performance_settings()
        self._create_ui_settings()
        self._create_monitoring_settings()
        self._create_advanced_features()
        self._create_backup_settings()
        
        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)
        
    def _create_ocr_settings(self):
        """创建OCR设置组"""
        group = SettingCardGroup("OCR识别设置", self)
        
        # OCR引擎选择 - 使用简单的ComboBox
        ocr_engine_widget = QWidget()
        ocr_engine_layout = QHBoxLayout(ocr_engine_widget)
        ocr_engine_layout.setContentsMargins(16, 8, 16, 8)
        
        ocr_engine_label = BodyLabel("OCR引擎")
        ocr_engine_desc = BodyLabel("选择OCR识别引擎")
        ocr_engine_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.ocr_engine_combo = ComboBox()
        self.ocr_engine_combo.addItems(["PaddleOCR", "EasyOCR", "TesseractOCR"])
        
        ocr_engine_left = QVBoxLayout()
        ocr_engine_left.addWidget(ocr_engine_label)
        ocr_engine_left.addWidget(ocr_engine_desc)
        
        ocr_engine_layout.addLayout(ocr_engine_left)
        ocr_engine_layout.addStretch()
        ocr_engine_layout.addWidget(self.ocr_engine_combo)
        
        self.ocr_engine_card = SimpleCardWidget(group)
        self.ocr_engine_card.setFixedHeight(70)
        card_layout = QHBoxLayout(self.ocr_engine_card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.addWidget(ocr_engine_widget)
        
        # 识别语言
        ocr_language_widget = QWidget()
        ocr_language_layout = QHBoxLayout(ocr_language_widget)
        ocr_language_layout.setContentsMargins(16, 8, 16, 8)
        
        ocr_language_label = BodyLabel("识别语言")
        ocr_language_desc = BodyLabel("设置OCR识别的语言")
        ocr_language_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.ocr_language_combo = ComboBox()
        self.ocr_language_combo.addItems(["中文", "英文", "中英文混合"])
        
        ocr_language_left = QVBoxLayout()
        ocr_language_left.addWidget(ocr_language_label)
        ocr_language_left.addWidget(ocr_language_desc)
        
        ocr_language_layout.addLayout(ocr_language_left)
        ocr_language_layout.addStretch()
        ocr_language_layout.addWidget(self.ocr_language_combo)
        
        self.ocr_language_card = SimpleCardWidget(group)
        self.ocr_language_card.setFixedHeight(70)
        card_layout2 = QHBoxLayout(self.ocr_language_card)
        card_layout2.setContentsMargins(0, 0, 0, 0)
        card_layout2.addWidget(ocr_language_widget)
        
        # 识别精度
        ocr_precision_widget = QWidget()
        ocr_precision_layout = QHBoxLayout(ocr_precision_widget)
        ocr_precision_layout.setContentsMargins(16, 8, 16, 8)
        
        ocr_precision_label = BodyLabel("识别精度")
        ocr_precision_desc = BodyLabel("设置OCR识别精度，精度越高速度越慢")
        ocr_precision_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.ocr_precision_combo = ComboBox()
        self.ocr_precision_combo.addItems(["快速", "标准", "精确", "超精确"])
        
        ocr_precision_left = QVBoxLayout()
        ocr_precision_left.addWidget(ocr_precision_label)
        ocr_precision_left.addWidget(ocr_precision_desc)
        
        ocr_precision_layout.addLayout(ocr_precision_left)
        ocr_precision_layout.addStretch()
        ocr_precision_layout.addWidget(self.ocr_precision_combo)
        
        self.ocr_precision_card = SimpleCardWidget(group)
        self.ocr_precision_card.setFixedHeight(70)
        card_layout3 = QHBoxLayout(self.ocr_precision_card)
        card_layout3.setContentsMargins(0, 0, 0, 0)
        card_layout3.addWidget(ocr_precision_widget)
        
        # 识别间隔
        ocr_interval_config = RangeConfigItem("OCR", "Interval", 500, RangeValidator(100, 5000))
        self.ocr_interval_card = RangeSettingCard(
            ocr_interval_config,
            FIF.SYNC,
            "识别间隔",
            "设置OCR识别的时间间隔（毫秒）",
            parent=group
        )
        
        # 识别阈值
        ocr_threshold_config = RangeConfigItem("OCR", "Threshold", 0.8, RangeValidator(0.1, 1.0))
        self.ocr_threshold_card = RangeSettingCard(
            ocr_threshold_config,
            FIF.ACCEPT,
            "识别阈值",
            "设置OCR识别的置信度阈值",
            parent=group
        )
        
        # GPU加速
        self.gpu_acceleration_card = SwitchSettingCard(
            FIF.SPEED_HIGH,
            "GPU加速",
            "启用GPU加速OCR识别（需要CUDA支持）",
            parent=group
        )
        
        # 预处理选项
        self.ocr_preprocess_card = SwitchSettingCard(
            FIF.PHOTO,
            "图像预处理",
            "启用图像预处理以提高识别准确率",
            parent=group
        )
        
        group.addSettingCard(self.ocr_engine_card)
        group.addSettingCard(self.ocr_language_card)
        group.addSettingCard(self.ocr_precision_card)
        group.addSettingCard(self.ocr_interval_card)
        group.addSettingCard(self.ocr_threshold_card)
        group.addSettingCard(self.gpu_acceleration_card)
        group.addSettingCard(self.ocr_preprocess_card)
        
        self.expand_layout.addWidget(group)
        
    def _create_tts_settings(self):
        """创建TTS设置组"""
        group = SettingCardGroup("TTS语音设置", self)
        
        # TTS引擎
        tts_engine_widget = QWidget()
        tts_engine_layout = QHBoxLayout(tts_engine_widget)
        tts_engine_layout.setContentsMargins(16, 8, 16, 8)
        
        tts_engine_label = BodyLabel("TTS引擎")
        tts_engine_desc = BodyLabel("选择文字转语音引擎")
        tts_engine_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.tts_engine_combo = ComboBox()
        self.tts_engine_combo.addItems(["Edge-TTS", "Azure TTS", "百度TTS", "讯飞TTS"])
        
        tts_engine_left = QVBoxLayout()
        tts_engine_left.addWidget(tts_engine_label)
        tts_engine_left.addWidget(tts_engine_desc)
        
        tts_engine_layout.addLayout(tts_engine_left)
        tts_engine_layout.addStretch()
        tts_engine_layout.addWidget(self.tts_engine_combo)
        
        self.tts_engine_card = SimpleCardWidget(group)
        self.tts_engine_card.setFixedHeight(70)
        tts_engine_card_layout = QHBoxLayout(self.tts_engine_card)
        tts_engine_card_layout.setContentsMargins(0, 0, 0, 0)
        tts_engine_card_layout.addWidget(tts_engine_widget)
        
        # 语音角色
        tts_voice_widget = QWidget()
        tts_voice_layout = QHBoxLayout(tts_voice_widget)
        tts_voice_layout.setContentsMargins(16, 8, 16, 8)
        
        tts_voice_label = BodyLabel("语音角色")
        tts_voice_desc = BodyLabel("选择TTS语音角色")
        tts_voice_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.tts_voice_combo = ComboBox()
        self.tts_voice_combo.addItems(["晓晓", "云希", "云扬", "晓伊", "云健"])
        
        tts_voice_left = QVBoxLayout()
        tts_voice_left.addWidget(tts_voice_label)
        tts_voice_left.addWidget(tts_voice_desc)
        
        tts_voice_layout.addLayout(tts_voice_left)
        tts_voice_layout.addStretch()
        tts_voice_layout.addWidget(self.tts_voice_combo)
        
        self.tts_voice_card = SimpleCardWidget(group)
        self.tts_voice_card.setFixedHeight(70)
        tts_voice_card_layout = QHBoxLayout(self.tts_voice_card)
        tts_voice_card_layout.setContentsMargins(0, 0, 0, 0)
        tts_voice_card_layout.addWidget(tts_voice_widget)
        
        # 语音速度
        tts_speed_config = RangeConfigItem("TTS", "Speed", 1.0, RangeValidator(0.5, 2.0))
        self.tts_speed_card = RangeSettingCard(
            tts_speed_config,
            FIF.SPEED_OFF,
            "语音速度",
            "设置TTS语音播放速度",
            parent=group
        )
        
        # 语音音量
        tts_volume_config = RangeConfigItem("TTS", "Volume", 0.8, RangeValidator(0.0, 1.0))
        self.tts_volume_card = RangeSettingCard(
            tts_volume_config,
            FIF.VOLUME,
            "语音音量",
            "设置TTS语音播放音量",
            parent=group
        )
        
        # 语音音调
        tts_pitch_config = RangeConfigItem("TTS", "Pitch", 0, RangeValidator(-50, 50))
        self.tts_pitch_card = RangeSettingCard(
            tts_pitch_config,
            FIF.MUSIC,
            "语音音调",
            "设置TTS语音音调高低",
            parent=group
        )
        
        # 自动播放
        self.tts_auto_play_card = SwitchSettingCard(
            FIF.PLAY,
            "自动播放",
            "检测到目标时自动播放TTS语音",
            parent=group
        )
        
        # 重复播放
        self.tts_repeat_card = SwitchSettingCard(
            FIF.SYNC,
            "重复播放",
            "重要提醒重复播放多次",
            parent=group
        )
        
        # 测试TTS
        self.test_tts_card = PushSettingCard(
            "测试语音",
            FIF.PLAY,
            "测试TTS",
            "播放测试语音以验证设置",
            parent=group
        )
        self.test_tts_card.clicked.connect(self._test_tts)
        
        group.addSettingCard(self.tts_engine_card)
        group.addSettingCard(self.tts_voice_card)
        group.addSettingCard(self.tts_speed_card)
        group.addSettingCard(self.tts_volume_card)
        group.addSettingCard(self.tts_pitch_card)
        group.addSettingCard(self.tts_auto_play_card)
        group.addSettingCard(self.tts_repeat_card)
        group.addSettingCard(self.test_tts_card)
        
        self.expand_layout.addWidget(group)
        
    def _create_performance_settings(self):
        """创建性能设置组"""
        group = SettingCardGroup("性能优化设置", self)
        
        # 性能模式
        performance_widget = QWidget()
        performance_layout = QHBoxLayout(performance_widget)
        performance_layout.setContentsMargins(16, 8, 16, 8)
        
        performance_label = BodyLabel("性能模式")
        performance_desc = BodyLabel("选择系统性能模式")
        performance_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.performance_mode_combo = ComboBox()
        self.performance_mode_combo.addItems(["节能模式", "平衡模式", "高性能模式", "极限模式"])
        
        performance_left = QVBoxLayout()
        performance_left.addWidget(performance_label)
        performance_left.addWidget(performance_desc)
        
        performance_layout.addLayout(performance_left)
        performance_layout.addStretch()
        performance_layout.addWidget(self.performance_mode_combo)
        
        self.performance_mode_card = SimpleCardWidget(group)
        self.performance_mode_card.setFixedHeight(70)
        card_layout = QHBoxLayout(self.performance_mode_card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.addWidget(performance_widget)
        
        # CPU优先级
        cpu_widget = QWidget()
        cpu_layout = QHBoxLayout(cpu_widget)
        cpu_layout.setContentsMargins(16, 8, 16, 8)
        
        cpu_label = BodyLabel("CPU优先级")
        cpu_desc = BodyLabel("设置程序的CPU优先级")
        cpu_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.cpu_priority_combo = ComboBox()
        self.cpu_priority_combo.addItems(["低", "正常", "高", "实时"])
        
        cpu_left = QVBoxLayout()
        cpu_left.addWidget(cpu_label)
        cpu_left.addWidget(cpu_desc)
        
        cpu_layout.addLayout(cpu_left)
        cpu_layout.addStretch()
        cpu_layout.addWidget(self.cpu_priority_combo)
        
        self.cpu_priority_card = SimpleCardWidget(group)
        self.cpu_priority_card.setFixedHeight(70)
        card_layout2 = QHBoxLayout(self.cpu_priority_card)
        card_layout2.setContentsMargins(0, 0, 0, 0)
        card_layout2.addWidget(cpu_widget)
        
        # 内存限制
        memory_limit_config = RangeConfigItem("Performance", "MemoryLimit", 2048, RangeValidator(512, 8192))
        self.memory_limit_card = RangeSettingCard(
            memory_limit_config,
            FIF.SAVE,
            "内存限制",
            "设置程序最大内存使用量（MB）",
            parent=group
        )
        
        # 线程数量
        thread_count_config = RangeConfigItem("Performance", "ThreadCount", 4, RangeValidator(1, 16))
        self.thread_count_card = RangeSettingCard(
            thread_count_config,
            FIF.TILES,
            "工作线程数",
            "设置并行处理的线程数量",
            parent=group
        )
        
        # 缓存大小
        cache_size_config = RangeConfigItem("Performance", "CacheSize", 512, RangeValidator(100, 2048))
        self.cache_size_card = RangeSettingCard(
            cache_size_config,
            FIF.FOLDER,
            "缓存大小",
            "设置图像和音频缓存大小（MB）",
            parent=group
        )
        
        # 低功耗模式
        self.low_power_card = SwitchSettingCard(
            FIF.SPEED_OFF,
            "低功耗模式",
            "启用低功耗模式以延长电池续航",
            parent=group
        )
        
        # 后台运行
        self.background_mode_card = SwitchSettingCard(
            FIF.MINIMIZE,
            "后台运行",
            "最小化到系统托盘时继续运行",
            parent=group
        )
        
        # 自动清理
        self.auto_cleanup_card = SwitchSettingCard(
            FIF.DELETE,
            "自动清理",
            "自动清理临时文件和过期缓存",
            parent=group
        )
        
        group.addSettingCard(self.performance_mode_card)
        group.addSettingCard(self.cpu_priority_card)
        group.addSettingCard(self.memory_limit_card)
        group.addSettingCard(self.thread_count_card)
        group.addSettingCard(self.cache_size_card)
        group.addSettingCard(self.low_power_card)
        group.addSettingCard(self.background_mode_card)
        group.addSettingCard(self.auto_cleanup_card)
        
        self.expand_layout.addWidget(group)
        
    def _create_ui_settings(self):
        """创建界面设置组"""
        group = SettingCardGroup("界面设置", self)
        
        # 主题模式
        theme_widget = QWidget()
        theme_layout = QHBoxLayout(theme_widget)
        theme_layout.setContentsMargins(16, 8, 16, 8)
        
        theme_label = BodyLabel("主题模式")
        theme_desc = BodyLabel("选择应用程序主题")
        theme_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.theme_mode_combo = ComboBox()
        self.theme_mode_combo.addItems(["跟随系统", "浅色模式", "深色模式"])
        
        theme_left = QVBoxLayout()
        theme_left.addWidget(theme_label)
        theme_left.addWidget(theme_desc)
        
        theme_layout.addLayout(theme_left)
        theme_layout.addStretch()
        theme_layout.addWidget(self.theme_mode_combo)
        
        self.theme_mode_card = SimpleCardWidget(group)
        self.theme_mode_card.setFixedHeight(70)
        card_layout = QHBoxLayout(self.theme_mode_card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.addWidget(theme_widget)
        
        # 主题色彩
        self.theme_color_card = ColorSettingCard(
            FIF.PALETTE,
            "主题色彩",
            "选择应用程序的主题色彩",
            parent=group
        )
        
        # 界面语言
        ui_language_widget = QWidget()
        ui_language_layout = QHBoxLayout(ui_language_widget)
        ui_language_layout.setContentsMargins(16, 8, 16, 8)
        
        ui_language_label = BodyLabel("界面语言")
        ui_language_desc = BodyLabel("选择用户界面语言")
        ui_language_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.ui_language_combo = ComboBox()
        self.ui_language_combo.addItems(["简体中文", "繁体中文", "English"])
        
        ui_language_left = QVBoxLayout()
        ui_language_left.addWidget(ui_language_label)
        ui_language_left.addWidget(ui_language_desc)
        
        ui_language_layout.addLayout(ui_language_left)
        ui_language_layout.addStretch()
        ui_language_layout.addWidget(self.ui_language_combo)
        
        self.ui_language_card = SimpleCardWidget(group)
        self.ui_language_card.setFixedHeight(70)
        ui_language_card_layout = QHBoxLayout(self.ui_language_card)
        ui_language_card_layout.setContentsMargins(0, 0, 0, 0)
        ui_language_card_layout.addWidget(ui_language_widget)
        
        # 字体大小
        font_size_widget = QWidget()
        font_size_layout = QHBoxLayout(font_size_widget)
        font_size_layout.setContentsMargins(16, 8, 16, 8)
        
        font_size_label = BodyLabel("字体大小")
        font_size_desc = BodyLabel("设置界面字体大小")
        font_size_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.font_size_combo = ComboBox()
        self.font_size_combo.addItems(["小", "标准", "大", "超大"])
        
        font_size_left = QVBoxLayout()
        font_size_left.addWidget(font_size_label)
        font_size_left.addWidget(font_size_desc)
        
        font_size_layout.addLayout(font_size_left)
        font_size_layout.addStretch()
        font_size_layout.addWidget(self.font_size_combo)
        
        self.font_size_card = SimpleCardWidget(group)
        self.font_size_card.setFixedHeight(70)
        font_size_card_layout = QHBoxLayout(self.font_size_card)
        font_size_card_layout.setContentsMargins(0, 0, 0, 0)
        font_size_card_layout.addWidget(font_size_widget)
        
        # 窗口透明度
        window_opacity_config = RangeConfigItem("UI", "WindowOpacity", 1.0, RangeValidator(0.3, 1.0))
        self.window_opacity_card = RangeSettingCard(
            window_opacity_config,
            FIF.TRANSPARENT,
            "窗口透明度",
            "设置主窗口的透明度",
            parent=group
        )
        
        # 动画效果
        self.animation_card = SwitchSettingCard(
            FIF.MOVIE,
            "动画效果",
            "启用界面动画效果",
            parent=group
        )
        
        # 启动时最小化
        self.start_minimized_card = SwitchSettingCard(
            FIF.MINIMIZE,
            "启动时最小化",
            "程序启动时自动最小化到系统托盘",
            parent=group
        )
        
        # 显示系统托盘
        self.system_tray_card = SwitchSettingCard(
            FIF.HIDE,
            "系统托盘图标",
            "在系统托盘显示程序图标",
            parent=group
        )
        
        group.addSettingCard(self.theme_mode_card)
        group.addSettingCard(self.theme_color_card)
        group.addSettingCard(self.ui_language_card)
        group.addSettingCard(self.font_size_card)
        group.addSettingCard(self.window_opacity_card)
        group.addSettingCard(self.animation_card)
        group.addSettingCard(self.start_minimized_card)
        group.addSettingCard(self.system_tray_card)
        
        self.expand_layout.addWidget(group)
        
    def _create_monitoring_settings(self):
        """创建监控设置组"""
        group = SettingCardGroup("监控设置", self)
        
        # 监控模式
        monitor_widget = QWidget()
        monitor_layout = QHBoxLayout(monitor_widget)
        monitor_layout.setContentsMargins(16, 8, 16, 8)
        
        monitor_label = BodyLabel("监控模式")
        monitor_desc = BodyLabel("选择屏幕监控模式")
        monitor_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.monitor_mode_combo = ComboBox()
        self.monitor_mode_combo.addItems(["全屏监控", "窗口监控", "区域监控", "智能监控"])
        
        monitor_left = QVBoxLayout()
        monitor_left.addWidget(monitor_label)
        monitor_left.addWidget(monitor_desc)
        
        monitor_layout.addLayout(monitor_left)
        monitor_layout.addStretch()
        monitor_layout.addWidget(self.monitor_mode_combo)
        
        self.monitor_mode_card = SimpleCardWidget(group)
        self.monitor_mode_card.setFixedHeight(70)
        card_layout = QHBoxLayout(self.monitor_mode_card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.addWidget(monitor_widget)
        
        # 监控频率
        monitor_frequency_config = RangeConfigItem("Monitor", "Frequency", 10, RangeValidator(1, 60))
        self.monitor_frequency_card = RangeSettingCard(
            monitor_frequency_config,
            FIF.SPEED_OFF,
            "监控频率",
            "设置屏幕监控的频率（FPS）",
            parent=group
        )
        
        # 检测灵敏度
        detection_sensitivity_config = RangeConfigItem("Monitor", "Sensitivity", 0.7, RangeValidator(0.1, 1.0))
        self.detection_sensitivity_card = RangeSettingCard(
            detection_sensitivity_config,
            FIF.ZOOM,
            "检测灵敏度",
            "设置目标检测的灵敏度",
            parent=group
        )
        
        # 误报过滤
        self.false_positive_filter_card = SwitchSettingCard(
            FIF.FILTER,
            "误报过滤",
            "启用智能误报过滤算法",
            parent=group
        )
        
        # 连续检测
        self.continuous_detection_card = SwitchSettingCard(
            FIF.SYNC,
            "连续检测",
            "启用连续检测模式以提高准确性",
            parent=group
        )
        
        # 区域自适应
        self.adaptive_region_card = SwitchSettingCard(
            FIF.ZOOM_FIT,
            "区域自适应",
            "根据游戏窗口自动调整监控区域",
            parent=group
        )
        
        # 多显示器支持
        self.multi_monitor_card = SwitchSettingCard(
            FIF.DESKTOP,
            "多显示器支持",
            "支持多显示器环境下的监控",
            parent=group
        )
        
        # 日志级别
        log_level_widget = QWidget()
        log_level_layout = QHBoxLayout(log_level_widget)
        log_level_layout.setContentsMargins(16, 8, 16, 8)
        
        log_level_label = BodyLabel("日志级别")
        log_level_desc = BodyLabel("设置系统日志的详细程度")
        log_level_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.log_level_combo = ComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        
        log_level_left = QVBoxLayout()
        log_level_left.addWidget(log_level_label)
        log_level_left.addWidget(log_level_desc)
        
        log_level_layout.addLayout(log_level_left)
        log_level_layout.addStretch()
        log_level_layout.addWidget(self.log_level_combo)
        
        self.log_level_card = SimpleCardWidget(group)
        self.log_level_card.setFixedHeight(70)
        log_level_card_layout = QHBoxLayout(self.log_level_card)
        log_level_card_layout.setContentsMargins(0, 0, 0, 0)
        log_level_card_layout.addWidget(log_level_widget)
        
        # 日志输出
        self.log_output_card = SwitchSettingCard(
            FIF.SAVE,
            "日志文件输出",
            "将日志保存到文件中",
            parent=group
        )
        
        # 控制台日志
        self.console_log_card = SwitchSettingCard(
            FIF.COMMAND_PROMPT,
            "控制台日志",
            "在控制台显示日志信息",
            parent=group
        )
        
        group.addSettingCard(self.monitor_mode_card)
        group.addSettingCard(self.monitor_frequency_card)
        group.addSettingCard(self.detection_sensitivity_card)
        group.addSettingCard(self.false_positive_filter_card)
        group.addSettingCard(self.continuous_detection_card)
        group.addSettingCard(self.adaptive_region_card)
        group.addSettingCard(self.multi_monitor_card)
        group.addSettingCard(self.log_level_card)
        group.addSettingCard(self.log_output_card)
        group.addSettingCard(self.console_log_card)
        
        self.expand_layout.addWidget(group)
        
    def _create_advanced_features(self):
        """创建高级功能组"""
        group = SettingCardGroup("高级功能", self)
        
        # 自动更新
        self.auto_update_card = SwitchSettingCard(
            FIF.UPDATE,
            "自动更新",
            "启用自动检查和下载更新",
            parent=group
        )
        
        # 错误报告
        self.error_reporting_card = SwitchSettingCard(
            FIF.SEND,
            "错误报告",
            "自动发送错误报告以帮助改进软件",
            parent=group
        )
        
        # 使用统计
        self.usage_statistics_card = SwitchSettingCard(
            FIF.PIE_SINGLE,
            "使用统计",
            "收集匿名使用统计信息",
            parent=group
        )
        
        # 开发者模式
        self.developer_mode_card = SwitchSettingCard(
            FIF.CODE,
            "开发者模式",
            "启用开发者调试功能",
            parent=group
        )
        
        # 实验性功能
        self.experimental_features_card = SwitchSettingCard(
            FIF.EXPERIMENT,
            "实验性功能",
            "启用实验性功能（可能不稳定）",
            parent=group
        )
        
        # API接口
        self.api_interface_card = SwitchSettingCard(
            FIF.LINK,
            "API接口",
            "启用HTTP API接口供第三方调用",
            parent=group
        )
        
        # 插件系统
        self.plugin_system_card = SwitchSettingCard(
            FIF.APPLICATION,
            "插件系统",
            "启用插件系统支持",
            parent=group
        )
        
        group.addSettingCard(self.auto_update_card)
        group.addSettingCard(self.error_reporting_card)
        group.addSettingCard(self.usage_statistics_card)
        group.addSettingCard(self.developer_mode_card)
        group.addSettingCard(self.experimental_features_card)
        group.addSettingCard(self.api_interface_card)
        group.addSettingCard(self.plugin_system_card)
        
        self.expand_layout.addWidget(group)
        
    def _create_backup_settings(self):
        """创建备份设置组"""
        group = SettingCardGroup("备份与恢复", self)
        
        # 自动备份
        self.auto_backup_card = SwitchSettingCard(
            FIF.SAVE_AS,
            "自动备份",
            "定期自动备份配置和数据",
            parent=group
        )
        
        # 备份频率
        backup_frequency_widget = QWidget()
        backup_frequency_layout = QHBoxLayout(backup_frequency_widget)
        backup_frequency_layout.setContentsMargins(16, 8, 16, 8)
        
        backup_frequency_label = BodyLabel("备份频率")
        backup_frequency_desc = BodyLabel("设置自动备份的频率")
        backup_frequency_desc.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        self.backup_frequency_combo = ComboBox()
        self.backup_frequency_combo.addItems(["每小时", "每天", "每周", "每月"])
        
        backup_frequency_left = QVBoxLayout()
        backup_frequency_left.addWidget(backup_frequency_label)
        backup_frequency_left.addWidget(backup_frequency_desc)
        
        backup_frequency_layout.addLayout(backup_frequency_left)
        backup_frequency_layout.addStretch()
        backup_frequency_layout.addWidget(self.backup_frequency_combo)
        
        self.backup_frequency_card = SimpleCardWidget(group)
        self.backup_frequency_card.setFixedHeight(70)
        backup_frequency_card_layout = QHBoxLayout(self.backup_frequency_card)
        backup_frequency_card_layout.setContentsMargins(0, 0, 0, 0)
        backup_frequency_card_layout.addWidget(backup_frequency_widget)
        
        # 备份保留
        backup_retention_config = RangeConfigItem("Backup", "Retention", 10, RangeValidator(1, 50))
        self.backup_retention_card = RangeSettingCard(
            backup_retention_config,
            FIF.HISTORY,
            "备份保留",
            "设置保留的备份文件数量",
            parent=group
        )
        
        # 备份位置
        self.backup_location_card = FolderListSettingCard(
            FIF.FOLDER,
            "备份位置",
            "选择备份文件存储位置",
            parent=group
        )
        
        # 立即备份
        self.backup_now_card = PushSettingCard(
            "立即备份",
            FIF.SAVE,
            "备份配置",
            "立即创建配置备份",
            parent=group
        )
        self.backup_now_card.clicked.connect(self._backup_now)
        
        # 恢复备份
        self.restore_backup_card = PushSettingCard(
            "恢复备份",
            FIF.SYNC,
            "恢复配置",
            "从备份文件恢复配置",
            parent=group
        )
        self.restore_backup_card.clicked.connect(self._restore_backup)
        
        # 重置设置
        self.reset_settings_card = PushSettingCard(
            "重置设置",
            FIF.DELETE,
            "重置所有设置",
            "将所有设置恢复为默认值",
            parent=group
        )
        self.reset_settings_card.clicked.connect(self._reset_settings)
        
        group.addSettingCard(self.auto_backup_card)
        group.addSettingCard(self.backup_frequency_card)
        group.addSettingCard(self.backup_retention_card)
        group.addSettingCard(self.backup_location_card)
        group.addSettingCard(self.backup_now_card)
        group.addSettingCard(self.restore_backup_card)
        group.addSettingCard(self.reset_settings_card)
        
        self.expand_layout.addWidget(group)
        
    def _setup_theme_connections(self):
        """设置主题相关的连接"""
        if self.theme_manager:
            # 连接主题切换信号
            self.theme_manager.theme_changed.connect(self._on_theme_changed)
            
            # 连接主题模式下拉框事件
            if hasattr(self, 'theme_mode_combo'):
                self.theme_mode_combo.currentTextChanged.connect(self._on_theme_mode_changed)
            
    def _on_theme_changed(self, theme):
        """主题切换时的处理"""
        try:
            # 更新主题模式下拉框
            if hasattr(self, 'theme_mode_combo'):
                current_theme = self.theme_manager.get_current_theme()
                if current_theme == 'auto':
                    self.theme_mode_combo.setCurrentText('跟随系统')
                elif current_theme == 'light':
                    self.theme_mode_combo.setCurrentText('浅色模式')
                elif current_theme == 'dark':
                    self.theme_mode_combo.setCurrentText('深色模式')
                    
            self.logger.info(f"主题已切换到: {theme}")
        except Exception as e:
            self.logger.error(f"主题切换处理失败: {e}")
    
    def _on_theme_mode_changed(self, text):
        """主题模式下拉框变化时的处理"""
        try:
            if not self.theme_manager:
                return
                
            # 映射UI文本到主题模式
            theme_map = {
                '跟随系统': 'auto',
                '浅色模式': 'light',
                '深色模式': 'dark'
            }
            
            theme_mode = theme_map.get(text)
            if theme_mode:
                self.theme_manager.set_theme(theme_mode)
                self.logger.info(f"用户切换主题模式到: {text}")
                
        except Exception as e:
            self.logger.error(f"主题模式切换失败: {e}")
        
    def load_config(self):
        """加载配置"""
        if not self.config_manager:
            return
            
        try:
            config = self.config_manager.get_config()
            
            # OCR设置
            ocr_config = config.get('ocr', {})
            self.ocr_engine_combo.setCurrentText(ocr_config.get('engine', 'PaddleOCR'))
            self.ocr_language_combo.setCurrentText(ocr_config.get('language', '中文'))
            self.ocr_precision_combo.setCurrentText(ocr_config.get('precision', '标准'))
            self.ocr_interval_card.setValue(ocr_config.get('interval', 500))
            self.ocr_threshold_card.setValue(ocr_config.get('threshold', 0.8))
            self.gpu_acceleration_card.setChecked(ocr_config.get('gpu_acceleration', False))
            self.ocr_preprocess_card.setChecked(ocr_config.get('preprocess', True))
            
            # TTS设置
            tts_config = config.get('tts', {})
            self.tts_engine_combo.setCurrentText(tts_config.get('engine', 'Edge-TTS'))
            self.tts_voice_combo.setCurrentText(tts_config.get('voice', '晓晓'))
            self.tts_speed_card.setValue(tts_config.get('speed', 1.0))
            self.tts_volume_card.setValue(tts_config.get('volume', 0.8))
            self.tts_pitch_card.setValue(tts_config.get('pitch', 0))
            self.tts_auto_play_card.setChecked(tts_config.get('auto_play', True))
            self.tts_repeat_card.setChecked(tts_config.get('repeat', False))
            
            # 性能设置
            performance_config = config.get('performance', {})
            self.performance_mode_combo.setCurrentText(performance_config.get('mode', '平衡模式'))
            self.cpu_priority_combo.setCurrentText(performance_config.get('cpu_priority', '正常'))
            self.memory_limit_card.setValue(performance_config.get('memory_limit', 2048))
            self.thread_count_card.setValue(performance_config.get('thread_count', 4))
            self.cache_size_card.setValue(performance_config.get('cache_size', 512))
            self.low_power_card.setChecked(performance_config.get('low_power', False))
            self.background_mode_card.setChecked(performance_config.get('background_mode', True))
            self.auto_cleanup_card.setChecked(performance_config.get('auto_cleanup', True))
            
            # UI设置
            ui_config = config.get('ui', {})
            
            # 从主题管理器加载主题设置
            if self.theme_manager:
                current_theme = self.theme_manager.get_current_theme()
                if current_theme == 'auto':
                    self.theme_mode_combo.setCurrentText('跟随系统')
                elif current_theme == 'light':
                    self.theme_mode_combo.setCurrentText('浅色模式')
                elif current_theme == 'dark':
                    self.theme_mode_combo.setCurrentText('深色模式')
            else:
                self.theme_mode_combo.setCurrentText(ui_config.get('theme_mode', '跟随系统'))
                
            self.ui_language_combo.setCurrentText(ui_config.get('language', '简体中文'))
            self.font_size_combo.setCurrentText(ui_config.get('font_size', '标准'))
            self.window_opacity_card.setValue(ui_config.get('opacity', 1.0))
            self.animation_card.setChecked(ui_config.get('animation', True))
            self.start_minimized_card.setChecked(ui_config.get('start_minimized', False))
            self.system_tray_card.setChecked(ui_config.get('system_tray', True))
            
            # 监控设置
            monitor_config = config.get('monitoring', {})
            self.monitor_mode_combo.setCurrentText(monitor_config.get('mode', '区域监控'))
            self.monitor_frequency_card.setValue(monitor_config.get('frequency', 10))
            self.detection_sensitivity_card.setValue(monitor_config.get('sensitivity', 0.7))
            self.false_positive_filter_card.setChecked(monitor_config.get('false_positive_filter', True))
            self.continuous_detection_card.setChecked(monitor_config.get('continuous_detection', False))
            self.adaptive_region_card.setChecked(monitor_config.get('adaptive_region', True))
            self.multi_monitor_card.setChecked(monitor_config.get('multi_monitor', False))
            self.log_level_combo.setCurrentText(monitor_config.get('log_level', 'INFO'))
            self.log_output_card.setChecked(monitor_config.get('log_output', True))
            self.console_log_card.setChecked(monitor_config.get('console_log', True))
            
            # 高级功能
            advanced_config = config.get('advanced', {})
            self.auto_update_card.setChecked(advanced_config.get('auto_update', True))
            self.error_reporting_card.setChecked(advanced_config.get('error_reporting', True))
            self.usage_statistics_card.setChecked(advanced_config.get('usage_statistics', False))
            self.developer_mode_card.setChecked(advanced_config.get('developer_mode', False))
            self.experimental_features_card.setChecked(advanced_config.get('experimental_features', False))
            self.api_interface_card.setChecked(advanced_config.get('api_interface', False))
            self.plugin_system_card.setChecked(advanced_config.get('plugin_system', False))
            
            # 备份设置
            backup_config = config.get('backup', {})
            self.auto_backup_card.setChecked(backup_config.get('auto_backup', True))
            self.backup_frequency_combo.setCurrentText(backup_config.get('frequency', '每天'))
            self.backup_retention_card.setValue(backup_config.get('retention', 10))
            
        except Exception as e:
            self.logger.error(f"加载配置失败: {e}")
            
    def save_config(self):
        """保存配置"""
        if not self.config_manager:
            return
            
        try:
            config = {
                'ocr': {
                    'engine': self.ocr_engine_combo.currentText(),
                    'language': self.ocr_language_combo.currentText(),
                    'precision': self.ocr_precision_combo.currentText(),
                    'interval': self.ocr_interval_card.value(),
                    'threshold': self.ocr_threshold_card.value(),
                    'gpu_acceleration': self.gpu_acceleration_card.isChecked(),
                    'preprocess': self.ocr_preprocess_card.isChecked()
                },
                'tts': {
                    'engine': self.tts_engine_combo.currentText(),
                    'voice': self.tts_voice_combo.currentText(),
                    'speed': self.tts_speed_card.value(),
                    'volume': self.tts_volume_card.value(),
                    'pitch': self.tts_pitch_card.value(),
                    'auto_play': self.tts_auto_play_card.isChecked(),
                    'repeat': self.tts_repeat_card.isChecked()
                },
                'performance': {
                    'mode': self.performance_mode_combo.currentText(),
                    'cpu_priority': self.cpu_priority_combo.currentText(),
                    'memory_limit': self.memory_limit_card.value(),
                    'thread_count': self.thread_count_card.value(),
                    'cache_size': self.cache_size_card.value(),
                    'low_power': self.low_power_card.isChecked(),
                    'background_mode': self.background_mode_card.isChecked(),
                    'auto_cleanup': self.auto_cleanup_card.isChecked()
                },
                'ui': {
                    'theme_mode': self.theme_mode_combo.currentText(),
                    'language': self.ui_language_combo.currentText(),
                    'font_size': self.font_size_combo.currentText(),
                    'opacity': self.window_opacity_card.value(),
                    'animation': self.animation_card.isChecked(),
                    'start_minimized': self.start_minimized_card.isChecked(),
                    'system_tray': self.system_tray_card.isChecked()
                },
                'monitoring': {
                    'mode': self.monitor_mode_combo.currentText(),
                    'frequency': self.monitor_frequency_card.value(),
                    'sensitivity': self.detection_sensitivity_card.value(),
                    'false_positive_filter': self.false_positive_filter_card.isChecked(),
                    'continuous_detection': self.continuous_detection_card.isChecked(),
                    'adaptive_region': self.adaptive_region_card.isChecked(),
                    'multi_monitor': self.multi_monitor_card.isChecked(),
                    'log_level': self.log_level_combo.currentText(),
                    'log_output': self.log_output_card.isChecked(),
                    'console_log': self.console_log_card.isChecked()
                },
                'advanced': {
                    'auto_update': self.auto_update_card.isChecked(),
                    'error_reporting': self.error_reporting_card.isChecked(),
                    'usage_statistics': self.usage_statistics_card.isChecked(),
                    'developer_mode': self.developer_mode_card.isChecked(),
                    'experimental_features': self.experimental_features_card.isChecked(),
                    'api_interface': self.api_interface_card.isChecked(),
                    'plugin_system': self.plugin_system_card.isChecked()
                },
                'backup': {
                    'auto_backup': self.auto_backup_card.isChecked(),
                    'frequency': self.backup_frequency_combo.currentText(),
                    'retention': self.backup_retention_card.value()
                }
            }
            
            self.config_manager.update_config(config)
            self.config_changed.emit()
            
            # 同时保存主题设置到主题管理器
            if self.theme_manager:
                theme_map = {
                    '跟随系统': 'auto',
                    '浅色模式': 'light',
                    '深色模式': 'dark'
                }
                theme_mode = theme_map.get(self.theme_mode_combo.currentText())
                if theme_mode:
                    self.theme_manager.set_theme(theme_mode)
            
            InfoBar.success(
                title="成功",
                content="配置已保存",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            
        except Exception as e:
            self.logger.error(f"保存配置失败: {e}")
            InfoBar.error(
                title="错误",
                content=f"保存配置失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
    def _test_tts(self):
        """测试TTS"""
        try:
            if hasattr(self.parent, 'tts_manager') and self.parent.tts_manager:
                test_text = "这是TTS语音测试，当前设置工作正常。"
                self.parent.tts_manager.play_text(test_text)
                
                InfoBar.success(
                    title="测试成功",
                    content="TTS语音测试播放中",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=2000,
                    parent=self
                )
            else:
                InfoBar.warning(
                    title="提示",
                    content="TTS管理器未初始化",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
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
            
    def _backup_now(self):
        """立即备份"""
        try:
            from datetime import datetime
            import shutil
            import tempfile
            
            # 选择保存位置
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "保存备份",
                f"DBM_Backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                "压缩文件 (*.zip)"
            )
            
            if file_path:
                # 创建备份
                with tempfile.TemporaryDirectory() as temp_dir:
                    temp_path = Path(temp_dir)
                    
                    # 复制配置文件
                    config_dir = Path("./config")
                    if config_dir.exists():
                        shutil.copytree(config_dir, temp_path / "config")
                    
                    # 复制规则文件
                    rules_dir = Path("./rules")
                    if rules_dir.exists():
                        shutil.copytree(rules_dir, temp_path / "rules")
                    
                    # 创建压缩包
                    shutil.make_archive(file_path.replace('.zip', ''), 'zip', temp_dir)
                    
                InfoBar.success(
                    title="成功",
                    content=f"备份已保存到: {file_path}",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"备份失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
    def _restore_backup(self):
        """恢复备份"""
        try:
            # 选择备份文件
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "选择备份文件",
                "",
                "压缩文件 (*.zip)"
            )
            
            if file_path:
                # 确认恢复
                reply = QMessageBox.question(
                    self,
                    "确认恢复",
                    "恢复备份将覆盖当前配置，是否继续？",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                
                if reply == QMessageBox.StandardButton.Yes:
                    import zipfile
                    import tempfile
                    
                    # 解压备份文件
                    with tempfile.TemporaryDirectory() as temp_dir:
                        with zipfile.ZipFile(file_path, 'r') as zip_ref:
                            zip_ref.extractall(temp_dir)
                        
                        # 恢复配置
                        temp_config = Path(temp_dir) / "config"
                        if temp_config.exists():
                            config_dir = Path("./config")
                            if config_dir.exists():
                                shutil.rmtree(config_dir)
                            shutil.copytree(temp_config, config_dir)
                        
                        # 恢复规则
                        temp_rules = Path(temp_dir) / "rules"
                        if temp_rules.exists():
                            rules_dir = Path("./rules")
                            if rules_dir.exists():
                                shutil.rmtree(rules_dir)
                            shutil.copytree(temp_rules, rules_dir)
                    
                    # 重新加载配置
                    self.load_config()
                    
                    InfoBar.success(
                        title="成功",
                        content="备份恢复完成，请重启程序以应用更改",
                        orient=Qt.Orientation.Horizontal,
                        isClosable=True,
                        position=InfoBarPosition.TOP,
                        duration=5000,
                        parent=self
                    )
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"恢复备份失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
    def _reset_settings(self):
        """重置设置"""
        reply = QMessageBox.question(
            self,
            "确认重置",
            "这将重置所有设置为默认值，是否继续？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                if self.config_manager:
                    self.config_manager.reset_to_defaults()
                    self.load_config()
                    
                InfoBar.success(
                    title="成功",
                    content="设置已重置为默认值",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
            except Exception as e:
                InfoBar.error(
                    title="错误",
                    content=f"重置设置失败: {e}",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
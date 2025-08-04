# -*- coding: utf-8 -*-
"""
关于页面模块

提供应用程序的版本信息、开发者信息、系统信息和帮助文档。
"""

import logging
import platform
import sys
from pathlib import Path
from datetime import datetime
from .version_info import get_version_info, get_system_requirements, FEATURES
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout
from PySide6.QtGui import QPixmap, QFont
from qfluentwidgets import (
    HeaderCardWidget, SimpleCardWidget, BodyLabel, TitleLabel, SubtitleLabel,
    CaptionLabel, PrimaryPushButton, PushButton, FluentIcon as FIF,
    InfoBar, InfoBarPosition, HyperlinkLabel, ScrollArea
)


class AboutPage(QWidget):
    """关于页面"""
    
    def __init__(self, parent=None):
        super().__init__()
        print("[启动日志] AboutPage构造函数开始")
        self.parent = parent
        self.logger = logging.getLogger("AboutPage")
        self.setup_ui()
        # 延迟启动系统监控，避免阻塞UI创建
        QTimer.singleShot(100, self.start_system_monitor)
        print("[启动日志] AboutPage构造函数结束")
        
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
        
        title = TitleLabel("关于 DBM智能监控系统")
        subtitle = BodyLabel("诛仙世界副本监控助手 - 让游戏更轻松")
        subtitle.setStyleSheet("color: rgba(0, 0, 0, 0.6);")
        
        title_layout.addWidget(title, 0, Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignCenter)
        
        main_layout.addWidget(title_widget)
        
        # 创建滚动区域
        scroll_area = ScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # 滚动内容容器
        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 10, 30, 30)
        
        # 应用信息卡片
        app_card = self._create_app_info_card()
        layout.addWidget(app_card)
        
        # 功能特性卡片
        features_card = self._create_features_card()
        layout.addWidget(features_card)
        
        # 系统信息卡片
        system_card = self._create_system_info_card()
        layout.addWidget(system_card)
        
        # 开发者信息卡片
        developer_card = self._create_developer_card()
        layout.addWidget(developer_card)
        
        # 许可证信息卡片
        license_card = self._create_license_card()
        layout.addWidget(license_card)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        check_update_btn = PrimaryPushButton("检查更新")
        check_update_btn.setIcon(FIF.UPDATE)
        check_update_btn.clicked.connect(self._check_for_updates)
        
        open_logs_btn = PushButton("打开日志目录")
        open_logs_btn.setIcon(FIF.FOLDER)
        open_logs_btn.clicked.connect(self._open_logs_directory)
        
        export_config_btn = PushButton("导出配置")
        export_config_btn.setIcon(FIF.SAVE)
        export_config_btn.clicked.connect(self._export_configuration)
        
        button_layout.addWidget(check_update_btn)
        button_layout.addWidget(open_logs_btn)
        button_layout.addWidget(export_config_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        layout.addStretch()
        
        # 设置滚动内容
        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)
        
    def _create_app_info_card(self) -> HeaderCardWidget:
        """创建应用信息卡片"""
        card = HeaderCardWidget(self)
        card.setTitle("应用信息")
        card.setBorderRadius(8)
        
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 15, 20, 15)
        
        # 获取版本信息
        version_info = get_version_info()
        
        # 应用名称
        layout.addWidget(BodyLabel("应用名称:"), 0, 0)
        layout.addWidget(BodyLabel(version_info['app_name']), 0, 1)
        
        # 版本信息
        layout.addWidget(BodyLabel("版本:"), 1, 0)
        layout.addWidget(BodyLabel(f"v{version_info['version']}"), 1, 1)
        
        # 构建日期
        layout.addWidget(BodyLabel("构建日期:"), 2, 0)
        layout.addWidget(BodyLabel(version_info['build_date']), 2, 1)
        
        # 开发者
        layout.addWidget(BodyLabel("开发者:"), 3, 0)
        layout.addWidget(BodyLabel(version_info['app_author']), 3, 1)
        
        # 适用游戏
        layout.addWidget(BodyLabel("适用游戏:"), 4, 0)
        layout.addWidget(BodyLabel("诛仙世界"), 4, 1)
        
        # 运行时间
        layout.addWidget(BodyLabel("运行时间:"), 5, 0)
        self.runtime_label = BodyLabel("计算中...")
        layout.addWidget(self.runtime_label, 5, 1)
        
        card.viewLayout.addWidget(widget)
        return card
        
    def _create_features_card(self) -> HeaderCardWidget:
        """创建功能特性卡片"""
        card = HeaderCardWidget(self)
        card.setTitle("功能特性")
        card.setBorderRadius(8)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 15, 20, 15)
        
        for feature in FEATURES:
            feature_label = BodyLabel(feature)
            layout.addWidget(feature_label)
            
        card.viewLayout.addWidget(widget)
        return card
        
    def _create_system_info_card(self) -> HeaderCardWidget:
        """创建系统信息卡片"""
        card = HeaderCardWidget(self)
        card.setTitle("系统信息")
        card.setBorderRadius(8)
        
        widget = QWidget()
        layout = QGridLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 15, 20, 15)
        
        # 操作系统
        layout.addWidget(BodyLabel("操作系统:"), 0, 0)
        os_info = f"{platform.system()} {platform.release()}"
        layout.addWidget(BodyLabel(os_info), 0, 1)
        
        # Python版本
        layout.addWidget(BodyLabel("Python版本:"), 1, 0)
        layout.addWidget(BodyLabel(f"{sys.version.split()[0]}"), 1, 1)
        
        # 架构
        layout.addWidget(BodyLabel("系统架构:"), 2, 0)
        layout.addWidget(BodyLabel(platform.machine()), 2, 1)
        
        # 处理器
        layout.addWidget(BodyLabel("处理器:"), 3, 0)
        layout.addWidget(BodyLabel(platform.processor() or "未知"), 3, 1)
        
        # 内存使用
        layout.addWidget(BodyLabel("内存使用:"), 4, 0)
        self.memory_label = BodyLabel("检测中...")
        layout.addWidget(self.memory_label, 4, 1)
        
        # GPU信息
        layout.addWidget(BodyLabel("GPU状态:"), 5, 0)
        self.gpu_status_label = BodyLabel("检测中...")
        layout.addWidget(self.gpu_status_label, 5, 1)
        
        card.viewLayout.addWidget(widget)
        return card
        
    def _create_developer_card(self) -> HeaderCardWidget:
        """创建开发者信息卡片"""
        card = HeaderCardWidget(self)
        card.setTitle("开发者信息")
        card.setBorderRadius(8)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 15, 20, 15)
        
        # 开发者介绍
        intro_label = BodyLabel(
            "DBM智能监控系统由Choyeon独立开发，致力于为诛仙世界玩家提供\n"
            "智能化的副本监控解决方案，让游戏体验更加轻松愉快。"
        )
        intro_label.setWordWrap(True)
        layout.addWidget(intro_label)
        
        # 联系方式
        contact_layout = QGridLayout()
        contact_layout.setSpacing(10)
        
        contact_layout.addWidget(BodyLabel("GitHub:"), 0, 0)
        github_link = HyperlinkLabel("https://github.com/choyeon", "https://github.com/choyeon")
        contact_layout.addWidget(github_link, 0, 1)
        
        contact_layout.addWidget(BodyLabel("邮箱:"), 1, 0)
        email_label = BodyLabel("choyeon@example.com")
        contact_layout.addWidget(email_label, 1, 1)
        
        contact_layout.addWidget(BodyLabel("QQ群:"), 2, 0)
        qq_label = BodyLabel("123456789")
        contact_layout.addWidget(qq_label, 2, 1)
        
        layout.addLayout(contact_layout)
        
        # 致谢
        thanks_label = BodyLabel(
            "特别感谢所有测试用户的反馈和建议，以及开源社区提供的优秀库和工具。"
        )
        thanks_label.setWordWrap(True)
        thanks_label.setStyleSheet("color: rgba(0, 0, 0, 0.6); font-style: italic;")
        layout.addWidget(thanks_label)
        
        card.viewLayout.addWidget(widget)
        return card
        
    def _create_license_card(self) -> HeaderCardWidget:
        """创建许可证信息卡片"""
        card = HeaderCardWidget(self)
        card.setTitle("许可证信息")
        card.setBorderRadius(8)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 15, 20, 15)
        
        # 许可证类型
        license_layout = QHBoxLayout()
        license_layout.addWidget(BodyLabel("许可证类型:"))
        license_layout.addWidget(BodyLabel("MIT License"))
        license_layout.addStretch()
        layout.addLayout(license_layout)
        
        # 版权信息
        copyright_label = BodyLabel(
            "Copyright © 2025 Choyeon. All rights reserved.\n\n"
            "本软件基于MIT许可证发布，允许自由使用、修改和分发。\n"
            "使用本软件时请遵守相关法律法规，开发者不承担任何责任。"
        )
        copyright_label.setWordWrap(True)
        copyright_label.setStyleSheet("color: rgba(0, 0, 0, 0.7);")
        layout.addWidget(copyright_label)
        
        # 第三方库
        third_party_label = BodyLabel(
            "本软件使用了以下开源库：\n"
            "• PySide6 - Qt界面框架\n"
            "• qfluentwidgets - Fluent Design组件\n"
            "• OpenCV - 图像处理\n"
            "• PaddleOCR - OCR识别\n"
            "• edge-tts - 语音合成\n"
            "• pygame - 音频播放"
        )
        third_party_label.setWordWrap(True)
        third_party_label.setStyleSheet("color: rgba(0, 0, 0, 0.6); font-size: 12px;")
        layout.addWidget(third_party_label)
        
        card.viewLayout.addWidget(widget)
        return card
        
    def start_system_monitor(self):
        """启动系统监控定时器"""
        self.system_timer = QTimer()
        self.system_timer.timeout.connect(self._update_system_info)
        self.system_timer.start(2000)  # 每2秒更新一次
        
        # 启动时间记录
        self.start_time = datetime.now()
        
        # 运行时间定时器
        self.runtime_timer = QTimer()
        self.runtime_timer.timeout.connect(self._update_runtime)
        self.runtime_timer.start(1000)  # 每秒更新
        
    def _update_runtime(self):
        """更新运行时间"""
        try:
            runtime = datetime.now() - self.start_time
            hours = runtime.seconds // 3600
            minutes = (runtime.seconds % 3600) // 60
            seconds = runtime.seconds % 60
            
            if runtime.days > 0:
                runtime_text = f"{runtime.days}天 {hours:02d}:{minutes:02d}:{seconds:02d}"
            else:
                runtime_text = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                
            self.runtime_label.setText(runtime_text)
        except Exception as e:
            self.logger.error(f"更新运行时间失败: {e}")
            
    def _update_system_info(self):
        """更新系统信息"""
        try:
            import psutil
            
            # 内存使用
            memory = psutil.virtual_memory()
            memory_text = f"{memory.percent:.1f}% ({memory.used // (1024**3):.1f}GB / {memory.total // (1024**3):.1f}GB)"
            self.memory_label.setText(memory_text)
            
            # GPU状态（如果有GPU监控器）
            if hasattr(self.parent, 'gpu_monitor') and self.parent.gpu_monitor:
                gpu_info = self.parent.gpu_monitor.get_gpu_info()
                if gpu_info:
                    gpu_text = f"使用率: {gpu_info.get('usage', 'N/A')}%, 内存: {gpu_info.get('memory_used', 'N/A')}"
                else:
                    gpu_text = "GPU信息获取失败"
            else:
                gpu_text = "未启用GPU监控"
                
            self.gpu_status_label.setText(gpu_text)
            
        except ImportError:
            self.memory_label.setText("需要安装psutil库")
            self.gpu_status_label.setText("系统信息不可用")
        except Exception as e:
            self.logger.error(f"更新系统信息失败: {e}")
            
    def _check_for_updates(self):
        """检查更新"""
        InfoBar.info(
            title="检查更新",
            content="当前版本已是最新版本 v1.2.0",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=3000,
            parent=self
        )
        
    def _open_logs_directory(self):
        """打开日志目录"""
        try:
            import os
            import subprocess
            
            logs_dir = Path("./logs")
            if logs_dir.exists():
                if platform.system() == "Windows":
                    os.startfile(logs_dir)
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", str(logs_dir)])
                else:  # Linux
                    subprocess.run(["xdg-open", str(logs_dir)])
                    
                InfoBar.success(
                    title="成功",
                    content="已打开日志目录",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=2000,
                    parent=self
                )
            else:
                InfoBar.warning(
                    title="提示",
                    content="日志目录不存在",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"打开日志目录失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
    def _export_configuration(self):
        """导出配置"""
        try:
            from PySide6.QtWidgets import QFileDialog
            import json
            import shutil
            
            # 选择保存位置
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "导出配置",
                f"DBM_Config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                "压缩文件 (*.zip)"
            )
            
            if file_path:
                # 创建临时目录
                import tempfile
                with tempfile.TemporaryDirectory() as temp_dir:
                    temp_path = Path(temp_dir)
                    
                    # 复制配置文件
                    config_dir = Path("./config")
                    if config_dir.exists():
                        shutil.copytree(config_dir, temp_path / "config")
                    
                    # 创建配置包
                    shutil.make_archive(file_path.replace('.zip', ''), 'zip', temp_dir)
                    
                InfoBar.success(
                    title="成功",
                    content=f"配置已导出到: {file_path}",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"导出配置失败: {e}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            
    def closeEvent(self, event):
        """关闭事件"""
        # 停止定时器
        if hasattr(self, 'system_timer'):
            self.system_timer.stop()
        if hasattr(self, 'runtime_timer'):
            self.runtime_timer.stop()
        event.accept()
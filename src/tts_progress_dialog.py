# -*- coding: utf-8 -*-
"""
TTS生成进度对话框

提供TTS音频生成过程的进度显示和用户反馈。
"""

import logging
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from qfluentwidgets import (
    ProgressBar, PrimaryPushButton, PushButton, 
    FluentIcon as FIF, InfoBar, InfoBarPosition
)


class TTSProgressDialog(QDialog):
    """TTS生成进度对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("TTS音频生成进度")
        self.setFixedSize(400, 200)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowTitleHint)
        self.setModal(True)
        
        self.total_count = 0
        self.current_count = 0
        self.success_count = 0
        self.is_cancelled = False
        
        self.logger = logging.getLogger("TTSProgressDialog")
        
        self._setup_ui()
        
    def _setup_ui(self):
        """设置UI界面"""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 标题
        title_label = QLabel("正在生成TTS音频文件...")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # 进度信息
        self.progress_label = QLabel("准备开始...")
        self.progress_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(self.progress_label)
        
        # 进度条
        self.progress_bar = ProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # 详细进度
        self.detail_label = QLabel("0 / 0")
        self.detail_label.setStyleSheet("color: #888; font-size: 11px;")
        self.detail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.detail_label)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.cancel_btn = PushButton("取消")
        self.cancel_btn.setIcon(FIF.CANCEL)
        self.cancel_btn.clicked.connect(self._on_cancel)
        button_layout.addWidget(self.cancel_btn)
        
        self.close_btn = PrimaryPushButton("完成")
        self.close_btn.setIcon(FIF.ACCEPT)
        self.close_btn.clicked.connect(self.accept)
        self.close_btn.setVisible(False)
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
        
    def start_generation(self, total_count: int):
        """开始生成进度"""
        self.total_count = total_count
        self.current_count = 0
        self.success_count = 0
        self.is_cancelled = False
        
        self.progress_bar.setMaximum(total_count)
        self.progress_bar.setValue(0)
        self.detail_label.setText(f"0 / {total_count}")
        self.progress_label.setText("开始生成TTS音频...")
        
        self.cancel_btn.setVisible(True)
        self.close_btn.setVisible(False)
        
        self.logger.info(f"开始TTS生成进度跟踪，总数: {total_count}")
        
    def update_progress(self, text: str, success: bool = True):
        """更新进度"""
        if self.is_cancelled:
            return
            
        self.current_count += 1
        if success:
            self.success_count += 1
            
        # 更新进度条
        self.progress_bar.setValue(self.current_count)
        
        # 更新标签
        self.detail_label.setText(f"{self.current_count} / {self.total_count}")
        
        # 更新当前处理的文本（截断显示）
        display_text = text[:30] + "..." if len(text) > 30 else text
        status = "✓" if success else "✗"
        self.progress_label.setText(f"{status} {display_text}")
        
        self.logger.debug(f"进度更新: {self.current_count}/{self.total_count}, 成功: {success}")
        
    def complete_generation(self, success_count: int, total_count: int):
        """完成生成"""
        self.success_count = success_count
        self.total_count = total_count
        
        # 更新UI状态
        self.progress_bar.setValue(total_count)
        self.detail_label.setText(f"{total_count} / {total_count}")
        
        if success_count == total_count:
            self.progress_label.setText(f"✅ 全部生成完成！成功 {success_count} 个")
            self.progress_label.setStyleSheet("color: #10b981; font-size: 12px; font-weight: bold;")
        else:
            failed_count = total_count - success_count
            self.progress_label.setText(f"⚠️ 生成完成，成功 {success_count} 个，失败 {failed_count} 个")
            self.progress_label.setStyleSheet("color: #f59e0b; font-size: 12px; font-weight: bold;")
        
        # 切换按钮
        self.cancel_btn.setVisible(False)
        self.close_btn.setVisible(True)
        
        self.logger.info(f"TTS生成完成: 成功 {success_count}/{total_count}")
        
    def _on_cancel(self):
        """取消生成"""
        self.is_cancelled = True
        self.progress_label.setText("❌ 用户取消生成")
        self.progress_label.setStyleSheet("color: #ef4444; font-size: 12px;")
        
        self.cancel_btn.setVisible(False)
        self.close_btn.setVisible(True)
        self.close_btn.setText("关闭")
        
        self.logger.info("用户取消TTS生成")
        
    def closeEvent(self, event):
        """关闭事件"""
        if not self.close_btn.isVisible() and not self.is_cancelled:
            # 如果还在生成中，询问是否取消
            self._on_cancel()
        event.accept()
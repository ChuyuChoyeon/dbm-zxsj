import logging
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from qfluentwidgets import (
    MessageBox, TitleLabel, BodyLabel, LineEdit, ComboBox,
    PrimaryPushButton, PushButton,
    InfoBar, InfoBarPosition
)

class DungeonDialog(MessageBox):
    """副本编辑对话框"""
    
    def __init__(self, parent, dungeon_name: str = "", difficulty: str = "普通"):
        title = "编辑副本" if dungeon_name else "添加副本"
        super().__init__(title, "", parent)
        self.dungeon_name = dungeon_name
        self.difficulty = difficulty
        self.logger = logging.getLogger("DungeonDialog")
        
        self.setup_ui()
        self.load_data()
        
    def setup_ui(self):
        """设置UI"""
        # 创建内容区域
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(15)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # 副本名称输入
        name_label = BodyLabel("副本名称:")
        self.name_edit = LineEdit()
        self.name_edit.setPlaceholderText("输入副本名称...")
        
        content_layout.addWidget(name_label)
        content_layout.addWidget(self.name_edit)
        
        # 难度选择
        difficulty_label = BodyLabel("副本难度:")
        self.difficulty_combo = ComboBox()
        self.difficulty_combo.addItems(["普通", "困难", "噩梦", "大秘境"])
        
        content_layout.addWidget(difficulty_label)
        content_layout.addWidget(self.difficulty_combo)
        
        # 设置内容区域
        self.textLayout.addWidget(content_widget)
        
        # 设置按钮
        self.yesButton.setText("保存")
        self.cancelButton.setText("取消")
        
        # 连接信号
        self.yesButton.clicked.connect(self.validate_and_accept)
        self.cancelButton.clicked.connect(self.reject)
        
    def load_data(self):
        """加载数据"""
        if self.dungeon_name:
            self.name_edit.setText(self.dungeon_name)
        
        # 设置难度
        difficulty_index = self.difficulty_combo.findText(self.difficulty)
        if difficulty_index >= 0:
            self.difficulty_combo.setCurrentIndex(difficulty_index)
    
    def get_dungeon_name(self) -> str:
        """获取副本名称"""
        return self.name_edit.text().strip()
    
    def get_difficulty(self) -> str:
        """获取副本难度"""
        return self.difficulty_combo.currentText()
    
    def validate_and_accept(self):
        """验证并确认保存"""
        name = self.get_dungeon_name()
        
        # 验证数据
        if not name:
            InfoBar.warning(
                title="警告",
                content="请输入副本名称",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self.parent()
            )
            return
        
        self.accept()
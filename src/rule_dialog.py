import logging
from typing import Optional, Dict, Any
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from qfluentwidgets import (
    MessageBox, TitleLabel, BodyLabel, LineEdit, PlainTextEdit,
    CheckBox, PrimaryPushButton, PushButton, ComboBox, SpinBox,
    InfoBar, InfoBarPosition
)

class Rule:
    """规则数据类"""
    
    def __init__(self, boss_name: str = "", monitor_area: str = "skill_cast", 
                 watch_text: str = "", tts_text: str = "", flash: bool = False, 
                 cooldown: float = 5.0, hp_threshold: int = 20):
        self.boss_name = boss_name
        self.monitor_area = monitor_area
        self.watch_text = watch_text
        self.tts_text = tts_text
        self.flash = flash
        self.cooldown = cooldown
        self.hp_threshold = hp_threshold
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'boss_name': self.boss_name,
            'monitor_area': self.monitor_area,
            'watch_text': self.watch_text,
            'tts_text': self.tts_text,
            'flash': self.flash,
            'cooldown': self.cooldown,
            'hp_threshold': self.hp_threshold
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Rule':
        """从字典创建规则"""
        return cls(
            boss_name=data.get('boss_name', ''),
            monitor_area=data.get('monitor_area', 'skill_cast'),
            watch_text=data.get('watch_text', ''),
            tts_text=data.get('tts_text', ''),
            flash=data.get('flash', False),
            cooldown=data.get('cooldown', 5.0),
            hp_threshold=data.get('hp_threshold', 20)
        )

class RuleDialog(MessageBox):
    """规则编辑对话框"""
    
    def __init__(self, parent, dungeon_name: str, rule_data: Optional[Dict[str, Any]] = None):
        title = f"规则编辑 - {dungeon_name}"
        super().__init__(title, "", parent)
        self.dungeon_name = dungeon_name
        self.rule_data = rule_data or {}
        self.logger = logging.getLogger("RuleDialog")
        
        self.setup_ui()
        self.load_data()
        
    def setup_ui(self):
        """设置UI"""
        # 创建内容区域
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(15)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # Boss名字
        boss_label = BodyLabel("Boss名字:")
        self.boss_name_edit = LineEdit()
        self.boss_name_edit.setPlaceholderText("输入Boss名字...")
        
        content_layout.addWidget(boss_label)
        content_layout.addWidget(self.boss_name_edit)
        
        # 监控区域
        area_label = BodyLabel("监控区域:")
        self.monitor_area_combo = ComboBox()
        self.monitor_area_combo.addItems(["技能读条", "技能喊话", "Boss血量"])
        self.monitor_area_combo.setCurrentText("技能读条")
        
        content_layout.addWidget(area_label)
        content_layout.addWidget(self.monitor_area_combo)
        
        # 监控文本
        watch_label = BodyLabel("监控文本:")
        self.watch_text_edit = LineEdit()
        self.watch_text_edit.setPlaceholderText("输入要监控的文本内容...")
        
        content_layout.addWidget(watch_label)
        content_layout.addWidget(self.watch_text_edit)
        
        # TTS文本
        tts_label = BodyLabel("TTS文本:")
        self.tts_text_edit = PlainTextEdit()
        self.tts_text_edit.setPlaceholderText("输入TTS播报的文本内容...")
        self.tts_text_edit.setMaximumHeight(100)
        
        content_layout.addWidget(tts_label)
        content_layout.addWidget(self.tts_text_edit)
        
        # 启用闪烁
        self.flash_check = CheckBox("启用屏幕闪烁提醒")
        content_layout.addWidget(self.flash_check)
        
        # 冷却时间
        cooldown_label = BodyLabel("冷却时间(秒):")
        self.cooldown_spin = SpinBox()
        self.cooldown_spin.setRange(1, 60)
        self.cooldown_spin.setValue(5)
        
        content_layout.addWidget(cooldown_label)
        content_layout.addWidget(self.cooldown_spin)
        
        # Boss血量阈值（仅在Boss血量监控时显示）
        self.hp_threshold_label = BodyLabel("血量阈值(%):")
        self.hp_threshold_spin = SpinBox()
        self.hp_threshold_spin.setRange(1, 100)
        self.hp_threshold_spin.setValue(20)
        
        content_layout.addWidget(self.hp_threshold_label)
        content_layout.addWidget(self.hp_threshold_spin)
        
        # 连接监控区域变化信号
        self.monitor_area_combo.currentTextChanged.connect(self.on_monitor_area_changed)
        
        # 初始化显示状态
        self.on_monitor_area_changed()
        
        # 设置内容区域
        self.textLayout.addWidget(content_widget)
        
        # 设置按钮
        self.yesButton.setText("保存")
        self.cancelButton.setText("取消")
        
        # 连接信号
        self.yesButton.clicked.connect(self.validate_and_accept)
        self.cancelButton.clicked.connect(self.reject)
    
    def on_monitor_area_changed(self):
        """监控区域变化时的处理"""
        is_boss_hp = self.monitor_area_combo.currentText() == "Boss血量"
        self.hp_threshold_label.setVisible(is_boss_hp)
        self.hp_threshold_spin.setVisible(is_boss_hp)
        
    def load_data(self):
        """加载数据"""
        if self.rule_data:
            self.boss_name_edit.setText(self.rule_data.get('boss_name', ''))
            
            # 设置监控区域
            monitor_area = self.rule_data.get('monitor_area', 'skill_cast')
            area_map = {
                'skill_cast': '技能读条',
                'skill_shout': '技能喊话', 
                'boss_hp': 'Boss血量'
            }
            self.monitor_area_combo.setCurrentText(area_map.get(monitor_area, '技能读条'))
            
            self.watch_text_edit.setText(self.rule_data.get('watch_text', ''))
            self.tts_text_edit.setPlainText(self.rule_data.get('tts_text', ''))
            self.flash_check.setChecked(self.rule_data.get('flash', False))
            self.cooldown_spin.setValue(self.rule_data.get('cooldown', 5.0))
            self.hp_threshold_spin.setValue(self.rule_data.get('hp_threshold', 20))
            
            # 更新显示状态
            self.on_monitor_area_changed()
    
    def get_rule_data(self) -> Dict[str, Any]:
        """获取规则数据"""
        # 监控区域映射
        area_map = {
            '技能读条': 'skill_cast',
            '技能喊话': 'skill_shout',
            'Boss血量': 'boss_hp'
        }
        
        return {
            'boss_name': self.boss_name_edit.text().strip(),
            'monitor_area': area_map.get(self.monitor_area_combo.currentText(), 'skill_cast'),
            'watch_text': self.watch_text_edit.text().strip(),
            'tts_text': self.tts_text_edit.toPlainText().strip(),
            'flash': self.flash_check.isChecked(),
            'cooldown': self.cooldown_spin.value(),
            'hp_threshold': self.hp_threshold_spin.value()
        }
    
    def validate_and_accept(self):
        """验证并确认保存"""
        rule_data = self.get_rule_data()
        
        # 验证数据 - Boss名字现在是可选的
        # if not rule_data['boss_name']:
        #     InfoBar.warning(
        #         title="警告",
        #         content="请输入Boss名字",
        #         orient=Qt.Orientation.Horizontal,
        #         isClosable=True,
        #         position=InfoBarPosition.TOP,
        #         duration=2000,
        #         parent=self.parent()
        #     )
        #     return
            
        if not rule_data['watch_text']:
            InfoBar.warning(
                title="警告",
                content="请输入监控文本",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self.parent()
            )
            return
        
        if not rule_data['tts_text']:
            InfoBar.warning(
                title="警告",
                content="请输入TTS文本",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self.parent()
            )
            return
        
        self.accept()
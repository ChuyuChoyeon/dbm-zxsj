"""配置管理模块

本模块负责管理DBM智能监控系统的所有配置数据，包括:
- 副本规则配置的存储和读取
- 系统设置的管理
- 检查器区域配置
- 配置文件的序列化和反序列化

采用数据类(dataclass)设计模式，确保类型安全和代码可维护性。
所有配置数据以JSON格式存储在config目录下。

作者: Choyeon
版本: 1.0.0
"""

import json
import os
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path

@dataclass
class Rule:
    """
    监控规则配置数据类
    
    定义单个监控规则的所有参数，包括监控条件、触发行为和冷却时间等。
    每个规则对应一个特定的游戏事件监控。
    
    Attributes:
        boss_name (str): Boss名称，用于规则分类和显示
        monitor_area (str): 监控区域类型，可选值:
            - 'skill_cast': 技能读条区域
            - 'skill_shout': 技能喊话区域  
            - 'boss_hp': Boss血量区域
        watch_text (str): 需要监控的关键文本内容
        tts_text (str): 触发时的TTS语音播报内容
        flash (bool): 是否启用屏幕闪烁特效
        cooldown (float): 防重复触发的冷却时间(秒)
        hp_threshold (int): Boss血量阈值百分比(仅monitor_area为boss_hp时有效)
    """
    boss_name: str
    monitor_area: str
    watch_text: str
    tts_text: str
    flash: bool
    cooldown: float
    hp_threshold: int = 20

@dataclass
class DungeonConfig:
    """
    副本配置数据类
    
    存储单个副本的完整配置信息，包括基本信息和所有监控规则。
    每个副本配置对应一个特定的游戏副本和难度组合。
    
    Attributes:
        dungeon (str): 副本名称(如"邪宗天罚"、"潜渊古龙陵")
        difficulty (str): 副本难度(如"普通"、"困难"、"地狱")
        rules (List[Rule]): 该副本的所有监控规则列表
    """
    dungeon: str
    difficulty: str
    rules: List[Rule]

@dataclass
class InspectorArea:
    """
    检查器监控区域配置数据类
    
    定义屏幕上需要进行OCR识别的矩形区域坐标和尺寸。
    用于精确控制OCR检查器的监控范围。
    
    Attributes:
        x (int): 区域左上角X坐标(像素)
        y (int): 区域左上角Y坐标(像素)
        width (int): 区域宽度(像素)
        height (int): 区域高度(像素)
    """
    x: int
    y: int
    width: int
    height: int

@dataclass
class SystemConfig:
    """系统配置"""
    audio_path: str = "audio"
    flash_width: int = 10
    flash_opacity: float = 0.8
    flash_duration: int = 2000
    ocr_engine: str = "standard"
    ocr_interval: int = 500
    ocr_confidence: float = 0.8
    tts_voice: str = "zh-CN-XiaoxiaoNeural"
    tts_rate: str = "+0%"
    current_dungeon: Optional[str] = None
    
    # 监控开关配置
    enable_monitoring: bool = True
    enable_skill_cast_monitor: bool = True
    enable_skill_shout_monitor: bool = False
    enable_boss_hp_monitor: bool = False
    enable_boss_name_monitor: bool = False
    
    # GPU加速配置
    enable_gpu_acceleration: bool = True
    gpu_memory_fraction: float = 0.3  # 降低默认GPU内存占用
    gpu_batch_size: int = 1  # GPU批处理大小
    gpu_priority: str = "low"  # GPU优先级: low, normal, high
    enable_gpu_memory_growth: bool = True  # 启用GPU内存增长
    max_gpu_memory_mb: int = 1024  # 最大GPU内存使用(MB)
    
    # OCR性能配置
    ocr_thread_count: int = 1  # OCR线程数量
    ocr_queue_size: int = 5  # OCR队列大小
    enable_ocr_cache: bool = True  # 启用OCR缓存
    ocr_cache_size: int = 100  # OCR缓存大小
    
    # 性能优化配置
    enable_performance_mode: bool = False  # 性能模式（降低质量提升速度）
    cpu_thread_count: int = 2  # CPU线程数量
    memory_limit_mb: int = 512  # 内存限制(MB)
    enable_low_power_mode: bool = False  # 低功耗模式
    
    # 监控区域配置
    boss_name_area: Optional[Tuple[int, int, int, int]] = None
    skill_cast_area: Optional[Tuple[int, int, int, int]] = None
    skill_shout_area: Optional[Tuple[int, int, int, int]] = None
    boss_hp_area: Optional[Tuple[int, int, int, int]] = None
    
    def __post_init__(self):
        """初始化后处理"""
        # 设置默认监控区域
        if self.boss_name_area is None:
            self.boss_name_area = (100, 100, 400, 150)
        if self.skill_cast_area is None:
            self.skill_cast_area = (100, 200, 400, 250)
        if self.skill_shout_area is None:
            self.skill_shout_area = (100, 300, 400, 350)
        if self.boss_hp_area is None:
            self.boss_hp_area = (100, 400, 400, 450)

class ConfigManager:
    """配置管理器"""
    
    def __init__(self):
        self.config_dir = Path("./config")
        self.dungeons_file = self.config_dir / "dungeons.json"
        self.system_file = self.config_dir / "system.json"
        self.audio_dir = Path("./audio")
        self.logs_dir = Path("./logs")
        self.logger = logging.getLogger("ConfigManager")
        
        # 确保目录存在
        self._ensure_directories()
        
        # 加载配置
        self.dungeons: Dict[str, DungeonConfig] = self._load_dungeons()
        self.system_config: SystemConfig = self._load_system_config()
    
    def _ensure_directories(self):
        """确保必要的目录存在"""
        for directory in [self.config_dir, self.audio_dir, self.logs_dir]:
            directory.mkdir(exist_ok=True)
    
    def _load_dungeons(self) -> Dict[str, DungeonConfig]:
        """加载副本配置"""
        if not self.dungeons_file.exists():
            return {}
        
        try:
            with open(self.dungeons_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            dungeons = {}
            for key, dungeon_data in data.items():
                rules = [Rule(**rule_data) for rule_data in dungeon_data['rules']]
                dungeons[key] = DungeonConfig(
                    dungeon=dungeon_data['dungeon'],
                    difficulty=dungeon_data['difficulty'],
                    rules=rules
                )
            return dungeons
        except Exception as e:
            self.logger.error(f"加载副本配置失败: {e}")
            return {}
    
    def _load_system_config(self) -> SystemConfig:
        """加载系统配置"""
        if not self.system_file.exists():
            config = SystemConfig()
            self._save_system_config(config)
            return config
        
        try:
            with open(self.system_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 移除旧的inspector_areas字段
            if 'inspector_areas' in data:
                del data['inspector_areas']
            if 'boss_hp_threshold' in data:
                del data['boss_hp_threshold']
            
            return SystemConfig(**data)
        except Exception as e:
            self.logger.error(f"加载系统配置失败: {e}")
            return SystemConfig()
    
    def save_dungeon(self, key: str, config: DungeonConfig):
        """保存副本配置"""
        self.dungeons[key] = config
        self._save_dungeons()
    
    def _save_dungeons(self):
        """保存所有副本配置到文件"""
        try:
            data = {}
            for key, dungeon in self.dungeons.items():
                data[key] = {
                    'dungeon': dungeon.dungeon,
                    'difficulty': dungeon.difficulty,
                    'rules': [asdict(rule) for rule in dungeon.rules]
                }
            
            with open(self.dungeons_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.error(f"保存副本配置失败: {e}")
    
    def _save_system_config(self, config: SystemConfig):
        """保存系统配置到文件"""
        try:
            data = asdict(config)
            
            with open(self.system_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.error(f"保存系统配置失败: {e}")
    
    def save_system_config(self):
        """保存系统配置（公共方法）"""
        self._save_system_config(self.system_config)
    
    def update_system_config(self, **kwargs):
        """更新系统配置"""
        try:
            for key, value in kwargs.items():
                if hasattr(self.system_config, key):
                    setattr(self.system_config, key, value)
            self._save_system_config(self.system_config)
        except Exception as e:
            self.logger.error(f"更新系统配置失败: {e}")
    
    def get_ui_config(self) -> dict:
        """获取UI配置
        
        Returns:
            包含UI相关配置的字典
        """
        try:
            # 从系统配置文件中读取UI配置
            if self.system_file.exists():
                with open(self.system_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('ui_config', {
                        'theme_mode': '跟随系统',
                        'theme_color': '#0078d4',
                        'language': '简体中文',
                        'font_size': '标准',
                        'opacity': 1.0,
                        'animation': True,
                        'start_minimized': False,
                        'system_tray': True
                    })
            else:
                # 返回默认UI配置
                return {
                    'theme_mode': '跟随系统',
                    'theme_color': '#0078d4',
                    'language': '简体中文',
                    'font_size': '标准',
                    'opacity': 1.0,
                    'animation': True,
                    'start_minimized': False,
                    'system_tray': True
                }
        except Exception as e:
            self.logger.error(f"获取UI配置失败: {e}")
            return {
                'theme_mode': '跟随系统',
                'theme_color': '#0078d4',
                'language': '简体中文',
                'font_size': '标准',
                'opacity': 1.0,
                'animation': True,
                'start_minimized': False,
                'system_tray': True
            }
    
    def update_ui_config(self, **kwargs):
        """更新UI配置
        
        Args:
            **kwargs: UI配置参数
        """
        try:
            # 读取现有配置
            if self.system_file.exists():
                with open(self.system_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            else:
                data = {}
            
            # 获取或创建UI配置
            ui_config = data.get('ui_config', {})
            
            # 更新UI配置
            for key, value in kwargs.items():
                ui_config[key] = value
            
            # 保存回配置文件
            data['ui_config'] = ui_config
            
            with open(self.system_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"UI配置已更新: {kwargs}")
            
        except Exception as e:
            self.logger.error(f"更新UI配置失败: {e}")
    
    def get_dungeon_list(self) -> List[str]:
        """获取副本列表"""
        return [f"{config.dungeon} - {config.difficulty}" for config in self.dungeons.values()]
    
    def get_dungeon_by_display_name(self, display_name: str) -> DungeonConfig:
        """根据显示名称获取副本配置"""
        for config in self.dungeons.values():
            if f"{config.dungeon} - {config.difficulty}" == display_name:
                return config
        return None
    
    def delete_dungeon(self, key: str):
        """删除副本配置"""
        try:
            if key in self.dungeons:
                del self.dungeons[key]
                self._save_dungeons()
        except Exception as e:
            self.logger.error(f"删除副本配置失败: {e}")
    
    def export_dungeon(self, key: str, file_path: str):
        """导出副本配置"""
        try:
            if key in self.dungeons:
                config = self.dungeons[key]
                data = {
                    'dungeon': config.dungeon,
                    'difficulty': config.difficulty,
                    'rules': [asdict(rule) for rule in config.rules]
                }
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.error(f"导出副本配置失败: {e}")
            raise
    
    def import_dungeon(self, file_path: str) -> str:
        """导入副本配置，返回生成的key"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            rules = [Rule(**rule_data) for rule_data in data['rules']]
            config = DungeonConfig(
                dungeon=data['dungeon'],
                difficulty=data['difficulty'],
                rules=rules
            )
            
            key = f"{config.dungeon}_{config.difficulty}"
            self.save_dungeon(key, config)
            return key
        except Exception as e:
            self.logger.error(f"导入副本配置失败: {e}")
            raise
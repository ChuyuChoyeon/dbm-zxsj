# 诛仙世界DBM
# 版本: 1.0.0

"""
诛仙世界DBM智能监控系统核心模块

提供以下功能模块:
- config_manager: 配置管理
- logger_manager: 日志管理
- ocr_inspector: OCR检测
- tts_manager: 语音播报
- flash_effect: 闪烁特效
- gpu_monitor: GPU监控
- area_selector: 区域选择
- main_window: 主窗口
- animated_splash: 启动画面
- rule_dialog: 规则对话框
- dungeon_dialog: 副本对话框
"""

# 导入核心模块，确保在编译后能正确找到
try:
    from . import config_manager
    from . import logger_manager
    from . import ocr_inspector
    from . import tts_manager
    from . import flash_effect
    from . import gpu_monitor
    from . import area_selector
    from . import main_window
    from . import animated_splash
    from . import rule_dialog
    from . import dungeon_dialog
except ImportError as e:
    # 在开发环境中可能会出现导入错误，这是正常的
    pass

__version__ = "1.0.0"
__author__ = "Choyeon"
__description__ = "诛仙世界DBM智能监控系统"

# 导出主要类和函数
__all__ = [
    'config_manager',
    'logger_manager', 
    'ocr_inspector',
    'tts_manager',
    'flash_effect',
    'gpu_monitor',
    'area_selector',
    'main_window',
    'animated_splash',
    'rule_dialog',
    'dungeon_dialog'
]

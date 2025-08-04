"""简化版日志管理器，用于测试"""
import logging
from pathlib import Path

class SimpleLogManager:
    """简化版日志管理器"""
    
    def __init__(self, log_dir: str = "./logs", app_name: str = "DBM-Monitor"):
        print(f"[DEBUG] SimpleLogManager __init__ 开始")
        
        self.log_dir = Path(log_dir)
        self.app_name = app_name
        
        # 创建日志目录
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 设置基本日志配置
        logging.basicConfig(
            level=logging.INFO,
            format='[%(asctime)s] %(levelname)-8s %(name)-12s %(filename)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        print(f"[DEBUG] SimpleLogManager __init__ 完成")

# 全局实例
_simple_log_manager = None

def get_simple_log_manager() -> SimpleLogManager:
    """获取简化版日志管理器实例"""
    print(f"[DEBUG] get_simple_log_manager 函数开始")
    global _simple_log_manager
    if _simple_log_manager is None:
        print(f"[DEBUG] 创建新的 SimpleLogManager 实例")
        _simple_log_manager = SimpleLogManager()
        print(f"[DEBUG] SimpleLogManager 实例创建完成")
    else:
        print(f"[DEBUG] 使用已有的 SimpleLogManager 实例")
    print(f"[DEBUG] get_simple_log_manager 函数结束")
    return _simple_log_manager
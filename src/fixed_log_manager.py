"""修复版日志管理器"""
import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict, deque
from PySide6.QtCore import QObject, Signal

class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL

@dataclass
class LogEntry:
    """日志条目数据类"""
    timestamp: float
    level: str
    logger_name: str
    message: str
    module: str = ""
    function: str = ""
    line_number: int = 0
    thread_id: int = 0
    process_id: int = 0
    exception_info: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'timestamp': self.timestamp,
            'level': self.level,
            'logger_name': self.logger_name,
            'message': self.message,
            'module': self.module,
            'function': self.function,
            'line_number': self.line_number,
            'thread_id': self.thread_id,
            'process_id': self.process_id,
            'exception_info': self.exception_info
        }

class CustomFormatter(logging.Formatter):
    """自定义日志格式化器"""
    
    def __init__(self, include_colors: bool = True):
        super().__init__()
        self.include_colors = include_colors
        
        # 颜色代码
        self.colors = {
            'DEBUG': '\033[36m',    # 青色
            'INFO': '\033[32m',     # 绿色
            'WARNING': '\033[33m',  # 黄色
            'ERROR': '\033[31m',    # 红色
            'CRITICAL': '\033[35m', # 紫色
            'RESET': '\033[0m'      # 重置
        }
        
    def format(self, record):
        # 基本格式
        log_format = '[%(asctime)s] %(levelname)-8s %(name)-12s %(filename)s:%(lineno)d - %(message)s'
        
        if self.include_colors and hasattr(record, 'levelname'):
            color = self.colors.get(record.levelname, '')
            reset = self.colors['RESET']
            log_format = f'{color}{log_format}{reset}'
            
        formatter = logging.Formatter(
            log_format,
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        return formatter.format(record)

class GUILogHandler(logging.Handler):
    """GUI日志处理器，用于发射信号到GUI"""
    
    def __init__(self, log_manager):
        super().__init__()
        self.log_manager = log_manager
        
    def emit(self, record):
        """发射日志记录到GUI"""
        try:
            message = record.getMessage()
            level = record.levelno
            self.log_manager.log_message.emit(message, level)
        except Exception:
            # 避免在日志处理中出现异常
            pass

class LogCollector(logging.Handler):
    """日志收集器"""
    
    def __init__(self, max_entries: int = 1000):
        super().__init__()
        self.max_entries = max_entries
        self.entries = deque(maxlen=max_entries)
        self.stats = defaultdict(int)
        
    def emit(self, record):
        """处理日志记录"""
        try:
            entry = LogEntry(
                timestamp=record.created,
                level=record.levelname,
                logger_name=record.name,
                message=record.getMessage(),
                module=getattr(record, 'module', ''),
                function=getattr(record, 'funcName', ''),
                line_number=getattr(record, 'lineno', 0),
                thread_id=getattr(record, 'thread', 0),
                process_id=getattr(record, 'process', 0),
                exception_info=self.format(record) if record.exc_info else None
            )
            
            self.entries.append(entry)
            self.stats[record.levelname] += 1
            
        except Exception:
            self.handleError(record)
            
    def get_entries(self, level: Optional[str] = None, 
                   logger_name: Optional[str] = None,
                   limit: Optional[int] = None) -> List[LogEntry]:
        """获取日志条目"""
        entries = list(self.entries)
        
        if level:
            entries = [e for e in entries if e.level == level]
        if logger_name:
            entries = [e for e in entries if e.logger_name == logger_name]
        if limit:
            entries = entries[-limit:]
            
        return entries
        
    def get_stats(self) -> Dict[str, int]:
        """获取统计信息"""
        return dict(self.stats)
        
    def clear(self):
        """清空收集器"""
        self.entries.clear()
        self.stats.clear()

class FixedLogManager(QObject):
    """修复版日志管理器"""
    
    # 信号
    log_message = Signal(str, int)  # 消息, 级别
    
    def __init__(self, log_dir: str = "./logs", app_name: str = "DBM-Monitor"):
        super().__init__()
        print(f"[DEBUG] FixedLogManager __init__ 开始")
        
        self.log_dir = Path(log_dir)
        self.app_name = app_name
        self.handlers = []
        
        # 创建日志目录
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 日志文件路径
        self.main_log_file = self.log_dir / f"{app_name.lower().replace('-', '_')}_main.log"
        self.error_log_file = self.log_dir / f"{app_name.lower().replace('-', '_')}_error.log"
        
        # 日志收集器
        self.collector = LogCollector(max_entries=1000)
        
        # 配置
        self.config = {
            'level': LogLevel.INFO,
            'enable_console': True,
            'enable_file': True,
            'max_file_size': 10 * 1024 * 1024,  # 10MB
            'backup_count': 5
        }
        
        print(f"[DEBUG] 准备初始化日志系统")
        self._setup_logging()
        print(f"[DEBUG] 日志系统初始化完成")
        
        print(f"[DEBUG] FixedLogManager __init__ 完成")
        
    def _setup_logging(self):
        """设置日志系统"""
        print(f"[DEBUG] _setup_logging 开始")
        
        # 获取根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(self.config['level'].value)
        
        # 清除现有处理器
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
            
        self.handlers.clear()
        
        # 控制台处理器
        if self.config['enable_console']:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.config['level'].value)
            console_handler.setFormatter(CustomFormatter(include_colors=True))
            root_logger.addHandler(console_handler)
            self.handlers.append(console_handler)
            
        # 文件处理器
        if self.config['enable_file']:
            # 主日志文件
            main_handler = logging.handlers.RotatingFileHandler(
                self.main_log_file,
                maxBytes=self.config['max_file_size'],
                backupCount=self.config['backup_count'],
                encoding='utf-8'
            )
            main_handler.setLevel(logging.INFO)
            main_handler.setFormatter(CustomFormatter(include_colors=False))
            root_logger.addHandler(main_handler)
            self.handlers.append(main_handler)
            
            # 错误日志文件
            error_handler = logging.handlers.RotatingFileHandler(
                self.error_log_file,
                maxBytes=self.config['max_file_size'],
                backupCount=self.config['backup_count'],
                encoding='utf-8'
            )
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(CustomFormatter(include_colors=False))
            root_logger.addHandler(error_handler)
            self.handlers.append(error_handler)
                
        # 日志收集器
        self.collector.setLevel(logging.DEBUG)  # 收集所有级别
        root_logger.addHandler(self.collector)
        
        # GUI处理器 - 用于发射信号到GUI
        self.gui_handler = GUILogHandler(self)
        self.gui_handler.setLevel(logging.DEBUG)
        root_logger.addHandler(self.gui_handler)
        self.handlers.append(self.gui_handler)
        
        # 配置第三方库日志级别
        print(f"[DEBUG] 准备配置第三方库日志级别")
        self._configure_third_party_loggers()
        print(f"[DEBUG] 第三方库日志级别配置完成")
        
        logging.info(f"日志系统初始化完成 - 级别: {self.config['level'].name}")
        print(f"[DEBUG] _setup_logging 完成")
        
    def _configure_third_party_loggers(self):
        """配置第三方库日志级别"""
        print(f"[DEBUG] 开始配置第三方库日志级别")
        # 设置常见第三方库的日志级别
        third_party_loggers = {
            'urllib3': logging.WARNING,
            'requests': logging.WARNING,
            'PIL': logging.WARNING,
            'matplotlib': logging.WARNING,
            'tensorflow': logging.ERROR,
            'torch': logging.WARNING,
            'cv2': logging.WARNING
        }
        
        for logger_name, level in third_party_loggers.items():
            print(f"[DEBUG] 配置日志器: {logger_name}")
            logger = logging.getLogger(logger_name)
            logger.setLevel(level)
            print(f"[DEBUG] 日志器 {logger_name} 配置完成")
            
        print(f"[DEBUG] 所有第三方库日志级别配置完成")
        
    def set_level(self, level: Union[LogLevel, str]):
        """设置日志级别"""
        if isinstance(level, str):
            level = LogLevel[level.upper()]
        
        self.config['level'] = level
        
        # 更新所有处理器的级别
        root_logger = logging.getLogger()
        root_logger.setLevel(level.value)
        
        for handler in self.handlers:
            if isinstance(handler, logging.StreamHandler):
                handler.setLevel(level.value)
                
    def get_log_entries(self, level: Optional[str] = None,
                       logger_name: Optional[str] = None,
                       limit: Optional[int] = None) -> List[LogEntry]:
        """获取日志条目"""
        return self.collector.get_entries(level, logger_name, limit)
        
    def get_log_stats(self) -> Dict[str, Any]:
        """获取日志统计信息"""
        return {
            'total_entries': len(self.collector.entries),
            'level_stats': self.collector.get_stats(),
            'log_files': {
                'main': str(self.main_log_file),
                'error': str(self.error_log_file)
            }
        }
        
    def clear_logs(self):
        """清空日志"""
        self.collector.clear()
        
    def set_text_widget(self, text_widget):
        """设置文本控件用于显示日志"""
        self.text_widget = text_widget
        # 连接信号到文本控件
        self.log_message.connect(self._append_to_widget)
        
    def _append_to_widget(self, message: str, level: int):
        """将日志消息添加到文本控件"""
        if hasattr(self, 'text_widget') and self.text_widget:
            from datetime import datetime
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            level_name = logging.getLevelName(level)
            formatted_message = f"[{timestamp}] [{level_name}] {message}\n"
            self.text_widget.appendPlainText(formatted_message)
        
    def debug(self, message: str):
        """记录调试级别日志"""
        logging.debug(message)
        
    def info(self, message: str):
        """记录信息级别日志"""
        logging.info(message)
        
    def warning(self, message: str):
        """记录警告级别日志"""
        logging.warning(message)
        
    def error(self, message: str):
        """记录错误级别日志"""
        logging.error(message)
        
    def critical(self, message: str):
        """记录严重错误级别日志"""
        logging.critical(message)

# 全局实例
_fixed_log_manager = None

def get_fixed_log_manager() -> FixedLogManager:
    """获取修复版日志管理器实例"""
    print(f"[DEBUG] get_fixed_log_manager 函数开始")
    global _fixed_log_manager
    if _fixed_log_manager is None:
        print(f"[DEBUG] 创建新的 FixedLogManager 实例")
        _fixed_log_manager = FixedLogManager()
        print(f"[DEBUG] FixedLogManager 实例创建完成")
    else:
        print(f"[DEBUG] 使用已有的 FixedLogManager 实例")
    print(f"[DEBUG] get_fixed_log_manager 函数结束")
    return _fixed_log_manager
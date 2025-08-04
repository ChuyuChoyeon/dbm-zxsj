# -*- coding: utf-8 -*-
"""
日志管理模块

提供统一的日志记录、分级管理、文件轮转和日志分析功能。
"""

import logging
import logging.handlers
import os
import sys
import json
import gzip
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum
import threading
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
            'datetime': datetime.fromtimestamp(self.timestamp).isoformat(),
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
            'DEBUG': '\033[36m',     # 青色
            'INFO': '\033[32m',      # 绿色
            'WARNING': '\033[33m',   # 黄色
            'ERROR': '\033[31m',     # 红色
            'CRITICAL': '\033[35m',  # 紫色
            'RESET': '\033[0m'       # 重置
        }
        
        # 格式模板
        self.format_template = (
            "{color}[{asctime}] {levelname:8} {name:15} "
            "{filename}:{lineno:3} - {message}{reset}"
        )
        
    def format(self, record):
        """格式化日志记录"""
        # 获取颜色
        color = self.colors.get(record.levelname, '') if self.include_colors else ''
        reset = self.colors['RESET'] if self.include_colors else ''
        
        # 格式化时间
        record.asctime = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')
        
        # 应用格式
        formatted = self.format_template.format(
            color=color,
            reset=reset,
            asctime=record.asctime,
            levelname=record.levelname,
            name=record.name[:15],
            filename=record.filename,
            lineno=record.lineno,
            message=record.getMessage()
        )
        
        # 添加异常信息
        if record.exc_info:
            formatted += '\n' + self.formatException(record.exc_info)
            
        return formatted


class JsonFormatter(logging.Formatter):
    """JSON格式化器"""
    
    def format(self, record):
        """格式化为JSON"""
        log_entry = LogEntry(
            timestamp=record.created,
            level=record.levelname,
            logger_name=record.name,
            message=record.getMessage(),
            module=record.module if hasattr(record, 'module') else '',
            function=record.funcName,
            line_number=record.lineno,
            thread_id=record.thread,
            process_id=record.process,
            exception_info=self.formatException(record.exc_info) if record.exc_info else None
        )
        
        return json.dumps(log_entry.to_dict(), ensure_ascii=False)


class LogCollector(logging.Handler):
    """日志收集器"""
    
    def __init__(self, max_entries: int = 1000):
        super().__init__()
        self.max_entries = max_entries
        self.entries = deque(maxlen=max_entries)
        self.lock = threading.Lock()
        
        # 统计信息
        self.stats = defaultdict(int)
        
    def emit(self, record):
        """处理日志记录"""
        try:
            with self.lock:
                # 创建日志条目
                entry = LogEntry(
                    timestamp=record.created,
                    level=record.levelname,
                    logger_name=record.name,
                    message=record.getMessage(),
                    module=record.module if hasattr(record, 'module') else '',
                    function=record.funcName,
                    line_number=record.lineno,
                    thread_id=record.thread,
                    process_id=record.process,
                    exception_info=self.format(record) if record.exc_info else None
                )
                
                # 添加到集合
                self.entries.append(entry)
                
                # 更新统计
                self.stats[record.levelname] += 1
                self.stats['total'] += 1
                
        except Exception:
            self.handleError(record)
            
    def get_entries(self, level: Optional[str] = None, 
                   logger_name: Optional[str] = None,
                   limit: Optional[int] = None) -> List[LogEntry]:
        """获取日志条目"""
        with self.lock:
            entries = list(self.entries)
            
        # 过滤
        if level:
            entries = [e for e in entries if e.level == level]
            
        if logger_name:
            entries = [e for e in entries if logger_name in e.logger_name]
            
        # 限制数量
        if limit:
            entries = entries[-limit:]
            
        return entries
        
    def get_stats(self) -> Dict[str, int]:
        """获取统计信息"""
        with self.lock:
            return dict(self.stats)
            
    def clear(self):
        """清空日志"""
        with self.lock:
            self.entries.clear()
            self.stats.clear()


class LogManager:
    """日志管理器"""
    
    # 移除Qt信号，避免在没有QApplication时出现问题
    # log_entry_added = Signal(object)  # LogEntry
    # log_file_rotated = Signal(str)    # 新文件路径
    # log_error_occurred = Signal(str)  # 错误信息
    
    def __init__(self, log_dir: str = "./logs", app_name: str = "DBM-Monitor"):
        # super().__init__()  # 移除QObject初始化
        
        self.log_dir = Path(log_dir)
        self.app_name = app_name
        
        # 创建日志目录
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 日志文件路径
        self.main_log_file = self.log_dir / f"{app_name.lower()}.log"
        self.error_log_file = self.log_dir / f"{app_name.lower()}_error.log"
        self.debug_log_file = self.log_dir / f"{app_name.lower()}_debug.log"
        
        # 日志收集器
        self.collector = LogCollector(max_entries=2000)
        
        # 配置参数
        self.config = {
            'level': LogLevel.INFO,
            'max_file_size': 10 * 1024 * 1024,  # 10MB
            'backup_count': 5,
            'enable_console': True,
            'enable_file': True,
            'enable_json': False,
            'enable_compression': True,
            'auto_cleanup_days': 30
        }
        
        # 处理器列表
        self.handlers = []
        
        # 初始化日志系统
        print(f"[DEBUG] 准备初始化日志系统")
        self._setup_logging()
        print(f"[DEBUG] 日志系统初始化完成")
        
        # 暂时禁用清理任务进行测试
        print(f"[DEBUG] 跳过清理任务启动")
        # self._schedule_cleanup()
        print(f"[DEBUG] LogManager初始化完全完成")
        
    def _setup_logging(self):
        """设置日志系统"""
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
            
            # 调试日志文件
            if self.config['level'] == LogLevel.DEBUG:
                debug_handler = logging.handlers.RotatingFileHandler(
                    self.debug_log_file,
                    maxBytes=self.config['max_file_size'],
                    backupCount=self.config['backup_count'],
                    encoding='utf-8'
                )
                debug_handler.setLevel(logging.DEBUG)
                debug_handler.setFormatter(CustomFormatter(include_colors=False))
                root_logger.addHandler(debug_handler)
                self.handlers.append(debug_handler)
                
        # JSON处理器
        if self.config['enable_json']:
            json_file = self.log_dir / f"{self.app_name.lower()}.json"
            json_handler = logging.handlers.RotatingFileHandler(
                json_file,
                maxBytes=self.config['max_file_size'],
                backupCount=self.config['backup_count'],
                encoding='utf-8'
            )
            json_handler.setLevel(self.config['level'].value)
            json_handler.setFormatter(JsonFormatter())
            root_logger.addHandler(json_handler)
            self.handlers.append(json_handler)
            
        # 日志收集器
        self.collector.setLevel(logging.DEBUG)  # 收集所有级别
        root_logger.addHandler(self.collector)
        
        # 配置第三方库日志级别
        print(f"[DEBUG] 准备配置第三方库日志级别")
        self._configure_third_party_loggers()
        print(f"[DEBUG] 第三方库日志级别配置完成")
        
        logging.info(f"日志系统初始化完成 - 级别: {self.config['level'].name}")
        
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
            logging.getLogger(logger_name).setLevel(level)
            print(f"[DEBUG] 日志器 {logger_name} 配置完成")
        
        print(f"[DEBUG] 所有第三方库日志级别配置完成")
            
    def set_level(self, level: Union[LogLevel, str]):
        """设置日志级别"""
        if isinstance(level, str):
            level = LogLevel[level.upper()]
            
        self.config['level'] = level
        
        # 更新所有处理器
        root_logger = logging.getLogger()
        root_logger.setLevel(level.value)
        
        for handler in self.handlers:
            if not isinstance(handler, logging.handlers.RotatingFileHandler) or 'error' not in str(handler.baseFilename):
                handler.setLevel(level.value)
                
        logging.info(f"日志级别已设置为: {level.name}")
        
    def enable_json_logging(self, enable: bool = True):
        """启用/禁用JSON日志"""
        self.config['enable_json'] = enable
        self._setup_logging()
        
    def enable_console_logging(self, enable: bool = True):
        """启用/禁用控制台日志"""
        self.config['enable_console'] = enable
        self._setup_logging()
        
    def enable_file_logging(self, enable: bool = True):
        """启用/禁用文件日志"""
        self.config['enable_file'] = enable
        self._setup_logging()
        
    def get_log_entries(self, level: Optional[str] = None,
                       logger_name: Optional[str] = None,
                       limit: Optional[int] = None,
                       since: Optional[datetime] = None) -> List[LogEntry]:
        """获取日志条目"""
        entries = self.collector.get_entries(level, logger_name, limit)
        
        # 时间过滤
        if since:
            since_timestamp = since.timestamp()
            entries = [e for e in entries if e.timestamp >= since_timestamp]
            
        return entries
        
    def get_log_stats(self) -> Dict[str, Any]:
        """获取日志统计信息"""
        stats = self.collector.get_stats()
        
        # 添加文件信息
        file_stats = {}
        for log_file in [self.main_log_file, self.error_log_file, self.debug_log_file]:
            if log_file.exists():
                stat = log_file.stat()
                file_stats[log_file.name] = {
                    'size_mb': stat.st_size / (1024 * 1024),
                    'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                }
                
        return {
            'entry_stats': stats,
            'file_stats': file_stats,
            'config': {
                'level': self.config['level'].name,
                'console_enabled': self.config['enable_console'],
                'file_enabled': self.config['enable_file'],
                'json_enabled': self.config['enable_json']
            }
        }
        
    def export_logs(self, file_path: str, 
                   level: Optional[str] = None,
                   since: Optional[datetime] = None,
                   format_type: str = 'json') -> bool:
        """导出日志"""
        try:
            entries = self.get_log_entries(level=level, since=since)
            
            export_path = Path(file_path)
            export_path.parent.mkdir(parents=True, exist_ok=True)
            
            if format_type.lower() == 'json':
                # JSON格式
                data = {
                    'export_time': datetime.now().isoformat(),
                    'total_entries': len(entries),
                    'filter_level': level,
                    'filter_since': since.isoformat() if since else None,
                    'entries': [entry.to_dict() for entry in entries]
                }
                
                with open(export_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                    
            elif format_type.lower() == 'csv':
                # CSV格式
                import csv
                with open(export_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['时间', '级别', '日志器', '消息', '模块', '函数', '行号'])
                    
                    for entry in entries:
                        writer.writerow([
                            datetime.fromtimestamp(entry.timestamp).strftime('%Y-%m-%d %H:%M:%S'),
                            entry.level,
                            entry.logger_name,
                            entry.message,
                            entry.module,
                            entry.function,
                            entry.line_number
                        ])
                        
            else:
                # 文本格式
                with open(export_path, 'w', encoding='utf-8') as f:
                    f.write(f"日志导出时间: {datetime.now()}\n")
                    f.write(f"总条目数: {len(entries)}\n")
                    f.write(f"过滤级别: {level or '全部'}\n")
                    f.write(f"起始时间: {since or '全部'}\n")
                    f.write("=" * 80 + "\n\n")
                    
                    for entry in entries:
                        timestamp_str = datetime.fromtimestamp(entry.timestamp).strftime('%Y-%m-%d %H:%M:%S')
                        f.write(f"[{timestamp_str}] {entry.level:8} {entry.logger_name:15} ")
                        f.write(f"{entry.module}:{entry.line_number:3} - {entry.message}\n")
                        
                        if entry.exception_info:
                            f.write(f"异常信息: {entry.exception_info}\n")
                        f.write("\n")
                        
            logging.info(f"日志已导出到: {file_path}")
            return True
            
        except Exception as e:
            logging.error(f"导出日志失败: {e}")
            # self.log_error_occurred.emit(str(e))  # 移除信号发射
            pass
            return False
            
    def clear_logs(self, keep_files: bool = True):
        """清空日志"""
        try:
            # 清空内存中的日志
            self.collector.clear()
            
            if not keep_files:
                # 删除日志文件
                for log_file in [self.main_log_file, self.error_log_file, self.debug_log_file]:
                    if log_file.exists():
                        log_file.unlink()
                        
                # 删除备份文件
                for backup_file in self.log_dir.glob("*.log.*"):
                    backup_file.unlink()
                    
                # 重新设置日志系统
                self._setup_logging()
                
            logging.info("日志已清空")
            
        except Exception as e:
            logging.error(f"清空日志失败: {e}")
            # self.log_error_occurred.emit(str(e))  # 移除信号发射
            pass
            
    def _schedule_cleanup(self):
        """安排日志清理任务"""
        print(f"[DEBUG] _schedule_cleanup 开始")
        def cleanup_old_logs():
            print(f"[DEBUG] cleanup_old_logs 函数开始")
            try:
                cutoff_date = datetime.now() - timedelta(days=self.config['auto_cleanup_days'])
                cutoff_timestamp = cutoff_date.timestamp()
                
                # 清理旧的日志文件
                for log_file in self.log_dir.glob("*.log.*"):
                    if log_file.stat().st_mtime < cutoff_timestamp:
                        log_file.unlink()
                        logging.info(f"已删除旧日志文件: {log_file}")
                        
                # 暂时禁用压缩功能进行测试
                # if self.config['enable_compression']:
                #     self._compress_large_files()
                    
            except Exception as e:
                logging.error(f"日志清理失败: {e}")
                
        # 使用定时器定期清理
        print(f"[DEBUG] 准备创建定时器")
        import threading
        cleanup_timer = threading.Timer(3600, cleanup_old_logs)  # 每小时检查一次
        cleanup_timer.daemon = True
        print(f"[DEBUG] 准备启动定时器")
        cleanup_timer.start()
        print(f"[DEBUG] 定时器启动完成")
        
    def _compress_large_files(self):
        """压缩大文件"""
        try:
            for log_file in self.log_dir.glob("*.log.*"):
                if log_file.suffix != '.gz' and log_file.stat().st_size > self.config['max_file_size']:
                    compressed_file = log_file.with_suffix(log_file.suffix + '.gz')
                    
                    with open(log_file, 'rb') as f_in:
                        with gzip.open(compressed_file, 'wb') as f_out:
                            f_out.writelines(f_in)
                            
                    log_file.unlink()
                    logging.info(f"已压缩日志文件: {log_file} -> {compressed_file}")
                    
        except Exception as e:
            logging.error(f"压缩日志文件失败: {e}")
            
    def get_log_files(self) -> List[Dict[str, Any]]:
        """获取日志文件列表"""
        files = []
        
        try:
            for log_file in sorted(self.log_dir.glob("*.log*")):
                stat = log_file.stat()
                files.append({
                    'name': log_file.name,
                    'path': str(log_file),
                    'size_mb': stat.st_size / (1024 * 1024),
                    'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'is_compressed': log_file.suffix == '.gz'
                })
                
        except Exception as e:
            logging.error(f"获取日志文件列表失败: {e}")
            
        return files
        
    def analyze_logs(self, hours: int = 24) -> Dict[str, Any]:
        """分析日志"""
        try:
            since = datetime.now() - timedelta(hours=hours)
            entries = self.get_log_entries(since=since)
            
            if not entries:
                return {'error': '没有找到日志数据'}
                
            # 统计分析
            level_counts = defaultdict(int)
            logger_counts = defaultdict(int)
            hourly_counts = defaultdict(int)
            error_messages = []
            
            for entry in entries:
                level_counts[entry.level] += 1
                logger_counts[entry.logger_name] += 1
                
                # 按小时统计
                hour = datetime.fromtimestamp(entry.timestamp).strftime('%Y-%m-%d %H:00')
                hourly_counts[hour] += 1
                
                # 收集错误消息
                if entry.level in ['ERROR', 'CRITICAL']:
                    error_messages.append({
                        'timestamp': entry.timestamp,
                        'level': entry.level,
                        'message': entry.message,
                        'logger': entry.logger_name
                    })
                    
            return {
                'analysis_period_hours': hours,
                'total_entries': len(entries),
                'level_distribution': dict(level_counts),
                'logger_distribution': dict(sorted(logger_counts.items(), key=lambda x: x[1], reverse=True)[:10]),
                'hourly_distribution': dict(sorted(hourly_counts.items())),
                'error_count': level_counts['ERROR'] + level_counts['CRITICAL'],
                'recent_errors': error_messages[-10:],  # 最近10个错误
                'most_active_logger': max(logger_counts.items(), key=lambda x: x[1])[0] if logger_counts else None
            }
            
        except Exception as e:
            logging.error(f"日志分析失败: {e}")
            return {'error': f'分析失败: {str(e)}'}


# 全局日志管理器实例
_log_manager = None

def get_log_manager() -> LogManager:
    """获取全局日志管理器实例"""
    print(f"[DEBUG] get_log_manager 函数开始")
    global _log_manager
    if _log_manager is None:
        print(f"[DEBUG] 创建新的 LogManager 实例")
        _log_manager = LogManager()
        print(f"[DEBUG] LogManager 实例创建完成")
    else:
        print(f"[DEBUG] 使用已有的 LogManager 实例")
    print(f"[DEBUG] get_log_manager 函数结束")
    return _log_manager


def setup_logging(level: Union[LogLevel, str] = LogLevel.INFO, 
                 log_dir: str = "./logs",
                 app_name: str = "DBM-Monitor"):
    """设置日志系统"""
    global _log_manager
    _log_manager = LogManager(log_dir=log_dir, app_name=app_name)
    _log_manager.set_level(level)
    return _log_manager
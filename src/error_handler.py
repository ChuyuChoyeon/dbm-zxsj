# -*- coding: utf-8 -*-
"""
错误处理模块

提供统一的错误处理、异常捕获和错误报告功能。
"""

import logging
import traceback
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable
from functools import wraps

from PySide6.QtWidgets import QMessageBox, QApplication
from PySide6.QtCore import QObject, Signal
from qfluentwidgets import InfoBar, InfoBarPosition


class ErrorHandler(QObject):
    """错误处理器"""
    
    # 信号定义
    error_occurred = Signal(str, str)  # 错误类型, 错误信息
    critical_error = Signal(str)  # 严重错误
    
    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("ErrorHandler")
        self.error_log_file = Path("./logs/errors.log")
        self.crash_dump_dir = Path("./logs/crashes")
        
        # 创建目录
        self.error_log_file.parent.mkdir(parents=True, exist_ok=True)
        self.crash_dump_dir.mkdir(parents=True, exist_ok=True)
        
        # 不在初始化时设置全局异常处理，等待显式调用
        self._original_excepthook = sys.excepthook
        self._global_handler_enabled = False
        
    def handle_exception(self, exc_type, exc_value, exc_traceback):
        """处理未捕获的异常"""
        if issubclass(exc_type, KeyboardInterrupt):
            # 允许Ctrl+C正常退出
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
            
        # 记录异常信息
        error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        self.logger.critical(f"未捕获的异常: {error_msg}")
        
        # 保存崩溃转储
        self._save_crash_dump(exc_type, exc_value, exc_traceback)
        
        # 发射信号
        self.critical_error.emit(str(exc_value))
        
        # 显示错误对话框（非阻塞方式）
        try:
            self._show_critical_error_dialog(exc_type, exc_value)
        except Exception:
            # 如果显示对话框失败，不要阻塞程序
            pass
    
    def setup_global_exception_handler(self):
        """设置全局异常处理器"""
        if not self._global_handler_enabled:
            sys.excepthook = self.handle_exception
            self._global_handler_enabled = True
            self.logger.info("全局异常处理器已启用")
    
    def disable_global_exception_handler(self):
        """禁用全局异常处理器"""
        if self._global_handler_enabled:
            sys.excepthook = self._original_excepthook
            self._global_handler_enabled = False
            self.logger.info("全局异常处理器已禁用")
        
    def _save_crash_dump(self, exc_type, exc_value, exc_traceback):
        """保存崩溃转储文件"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            dump_file = self.crash_dump_dir / f"crash_{timestamp}.txt"
            
            with open(dump_file, 'w', encoding='utf-8') as f:
                f.write(f"崩溃时间: {datetime.now()}\n")
                f.write(f"异常类型: {exc_type.__name__}\n")
                f.write(f"异常信息: {exc_value}\n\n")
                f.write("详细堆栈信息:\n")
                f.write(''.join(traceback.format_exception(exc_type, exc_value, exc_traceback)))
                f.write("\n\n系统信息:\n")
                f.write(self._get_system_info())
                
            self.logger.info(f"崩溃转储已保存到: {dump_file}")
        except Exception as e:
            self.logger.error(f"保存崩溃转储失败: {e}")
            
    def _get_system_info(self) -> str:
        """获取系统信息"""
        try:
            import platform
            info = []
            info.append(f"操作系统: {platform.system()} {platform.release()}")
            info.append(f"Python版本: {sys.version}")
            info.append(f"架构: {platform.machine()}")
            info.append(f"处理器: {platform.processor()}")
            
            try:
                import psutil
                memory = psutil.virtual_memory()
                info.append(f"内存: {memory.total // (1024**3)}GB (使用率: {memory.percent}%)")
            except ImportError:
                info.append("内存信息: 无法获取 (需要psutil)")
                
            return "\n".join(info)
        except Exception as e:
            return f"获取系统信息失败: {e}"
            
    def _show_critical_error_dialog(self, exc_type, exc_value):
        """显示严重错误对话框（非阻塞）"""
        try:
            app = QApplication.instance()
            if app:
                # 使用非阻塞方式显示错误信息
                self.logger.critical(f"严重错误: {exc_type.__name__} - {exc_value}")
                # 不显示模态对话框，避免阻塞应用启动
        except Exception as e:
            self.logger.error(f"显示错误对话框失败: {e}")
            
    def log_error(self, error_type: str, error_msg: str, exception: Optional[Exception] = None):
        """记录错误"""
        try:
            # 记录到日志
            if exception:
                self.logger.error(f"{error_type}: {error_msg}", exc_info=exception)
            else:
                self.logger.error(f"{error_type}: {error_msg}")
                
            # 记录到错误日志文件
            with open(self.error_log_file, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"[{timestamp}] {error_type}: {error_msg}\n")
                if exception:
                    f.write(f"异常详情: {str(exception)}\n")
                f.write("\n")
                
            # 发射信号
            self.error_occurred.emit(error_type, error_msg)
            
        except Exception as e:
            print(f"记录错误失败: {e}")
            
    def log_warning(self, warning_msg: str):
        """记录警告"""
        self.logger.warning(warning_msg)
        
    def log_info(self, info_msg: str):
        """记录信息"""
        self.logger.info(info_msg)
        
    def show_error_notification(self, title: str, message: str, parent=None):
        """显示错误通知"""
        try:
            InfoBar.error(
                title=title,
                content=message,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=5000,
                parent=parent
            )
        except Exception as e:
            self.logger.error(f"显示错误通知失败: {e}")
            
    def show_warning_notification(self, title: str, message: str, parent=None):
        """显示警告通知"""
        try:
            InfoBar.warning(
                title=title,
                content=message,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=parent
            )
        except Exception as e:
            self.logger.error(f"显示警告通知失败: {e}")
            
    def show_success_notification(self, title: str, message: str, parent=None):
        """显示成功通知"""
        try:
            if parent:
                InfoBar.success(
                    title=title,
                    content=message,
                    orient=Qt.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=parent
                )
        except Exception as e:
            self.logger.error(f"显示成功通知失败: {e}")
            
    def generate_error_report(self) -> Dict[str, Any]:
        """生成错误报告"""
        try:
            error_reporter = ErrorReporter()
            return error_reporter.generate_error_report()
        except Exception as e:
            self.logger.error(f"生成错误报告失败: {e}")
            return {"error": f"生成报告失败: {str(e)}"}
            
    def export_error_report(self, file_path: str = None) -> bool:
        """导出错误报告到文件"""
        try:
            if file_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = f"./logs/error_report_{timestamp}.json"
            
            error_reporter = ErrorReporter()
            return error_reporter.export_error_report(file_path)
        except Exception as e:
            self.logger.error(f"导出错误报告失败: {e}")
            return False


# 全局错误处理器实例
_error_handler = None

def get_error_handler() -> ErrorHandler:
    """获取全局错误处理器实例"""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler


def safe_execute(func: Callable, *args, **kwargs) -> Any:
    """安全执行函数，捕获异常"""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        error_handler = get_error_handler()
        error_handler.log_error("函数执行错误", f"执行 {func.__name__} 时发生错误: {str(e)}", e)
        return None


def error_handler_decorator(error_type: str = "操作错误", show_notification: bool = True):
    """错误处理装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()
                error_msg = f"执行 {func.__name__} 时发生错误: {str(e)}"
                error_handler.log_error(error_type, error_msg, e)
                
                if show_notification:
                    # 尝试从args中获取parent对象
                    parent = None
                    for arg in args:
                        if hasattr(arg, 'show_error_notification') or hasattr(arg, 'parent'):
                            parent = arg
                            break
                    
                    error_handler.show_error_notification(
                        title=error_type,
                        message=f"操作失败: {str(e)}",
                        parent=parent
                    )
                return None
        return wrapper
    return decorator


def critical_section(func: Callable) -> Callable:
    """关键代码段装饰器，用于重要操作"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        error_handler = get_error_handler()
        try:
            error_handler.log_info(f"开始执行关键操作: {func.__name__}")
            result = func(*args, **kwargs)
            error_handler.log_info(f"关键操作完成: {func.__name__}")
            return result
        except Exception as e:
            error_msg = f"关键操作失败: {func.__name__} - {str(e)}"
            error_handler.log_error("关键操作错误", error_msg, e)
            
            # 关键操作失败时显示详细错误信息
            try:
                app = QApplication.instance()
                if app:
                    msg_box = QMessageBox()
                    msg_box.setIcon(QMessageBox.Icon.Warning)
                    msg_box.setWindowTitle("关键操作失败")
                    msg_box.setText(f"关键操作 '{func.__name__}' 执行失败。\n\n错误信息: {str(e)}")
                    msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
                    msg_box.exec()
            except Exception:
                pass
                
            raise  # 重新抛出异常
    return wrapper


class ErrorReporter:
    """错误报告器"""
    
    def __init__(self):
        self.logger = logging.getLogger("ErrorReporter")
        
    def generate_error_report(self) -> Dict[str, Any]:
        """生成错误报告"""
        try:
            from .version_info import get_version_info, get_system_requirements
            import platform
            
            report = {
                "timestamp": datetime.now().isoformat(),
                "app_info": get_version_info(),
                "system_info": {
                    "os": f"{platform.system()} {platform.release()}",
                    "python_version": sys.version,
                    "architecture": platform.machine(),
                    "processor": platform.processor()
                },
                "error_logs": self._get_recent_errors(),
                "crash_dumps": self._get_recent_crashes()
            }
            
            try:
                import psutil
                memory = psutil.virtual_memory()
                report["system_info"]["memory"] = {
                    "total_gb": memory.total // (1024**3),
                    "available_gb": memory.available // (1024**3),
                    "percent_used": memory.percent
                }
            except ImportError:
                report["system_info"]["memory"] = "无法获取 (需要psutil)"
                
            return report
        except Exception as e:
            self.logger.error(f"生成错误报告失败: {e}")
            return {"error": f"生成报告失败: {str(e)}"}
            
    def _get_recent_errors(self, max_lines: int = 100) -> list:
        """获取最近的错误日志"""
        try:
            error_log_file = Path("./logs/errors.log")
            if error_log_file.exists():
                with open(error_log_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    return lines[-max_lines:] if len(lines) > max_lines else lines
            return []
        except Exception as e:
            return [f"读取错误日志失败: {str(e)}"]
            
    def _get_recent_crashes(self, max_files: int = 5) -> list:
        """获取最近的崩溃转储"""
        try:
            crash_dir = Path("./logs/crashes")
            if crash_dir.exists():
                crash_files = sorted(crash_dir.glob("crash_*.txt"), key=lambda x: x.stat().st_mtime, reverse=True)
                recent_crashes = []
                for crash_file in crash_files[:max_files]:
                    try:
                        with open(crash_file, 'r', encoding='utf-8') as f:
                            recent_crashes.append({
                                "file": crash_file.name,
                                "content": f.read()
                            })
                    except Exception as e:
                        recent_crashes.append({
                            "file": crash_file.name,
                            "error": f"读取失败: {str(e)}"
                        })
                return recent_crashes
            return []
        except Exception as e:
            return [{"error": f"获取崩溃转储失败: {str(e)}"}]
            
    def export_error_report(self, file_path: str) -> bool:
        """导出错误报告到文件"""
        try:
            import json
            report = self.generate_error_report()
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            self.logger.error(f"导出错误报告失败: {e}")
            return False
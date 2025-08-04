import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional
from PySide6.QtCore import QObject, Signal, QMutex, QMutexLocker
from PySide6.QtWidgets import QTextEdit
from PySide6.QtGui import QTextCursor, QColor
from PySide6.QtCore import Qt

class QtLogHandler(logging.Handler, QObject):
    """Qt日志处理器 - 将日志输出到QTextEdit控件"""
    
    # 定义信号用于跨线程更新UI
    log_signal = Signal(str, QColor)
    
    def __init__(self, text_widget: Optional[QTextEdit] = None):
        logging.Handler.__init__(self)
        QObject.__init__(self)
        self.text_widget = text_widget
        self.mutex = QMutex()
        
        # 连接信号到槽
        self.log_signal.connect(self._append_colored_text)
        
        # 设置日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        self.setFormatter(formatter)
    
    def set_text_widget(self, text_widget: QTextEdit):
        """设置文本控件"""
        with QMutexLocker(self.mutex):
            self.text_widget = text_widget
    
    def emit(self, record):
        """发送日志记录"""
        if not self.text_widget:
            return
        
        try:
            with QMutexLocker(self.mutex):
                # 格式化日志消息
                msg = self.format(record)
                
                # 根据日志级别设置颜色
                color = self._get_level_color(record.levelno)
                
                # 使用信号槽机制，自动处理跨线程调用
                self.log_signal.emit(msg, color)
        except Exception as e:
            print(f"日志处理器错误: {e}")
    
    def _get_level_color(self, level: int) -> QColor:
        """根据日志级别获取颜色"""
        if level >= logging.ERROR:
            return QColor(255, 100, 100)  # 红色
        elif level >= logging.WARNING:
            return QColor(255, 165, 0)    # 橙色
        elif level >= logging.INFO:
            return QColor(100, 150, 255)  # 蓝色
        else:
            return QColor(128, 128, 128)  # 灰色
    
    def _append_colored_text(self, text: str, color: QColor):
        """添加带颜色的文本"""
        if not self.text_widget:
            return
        
        # 移动光标到末尾
        cursor = self.text_widget.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        
        # 设置文本颜色
        format = cursor.charFormat()
        format.setForeground(color)
        cursor.setCharFormat(format)
        
        # 插入文本
        cursor.insertText(text + "\n")
        
        # 自动滚动到底部
        self.text_widget.setTextCursor(cursor)
        self.text_widget.ensureCursorVisible()
        
        # 限制文本长度，避免内存占用过大
        self._limit_text_length()
    
    def _limit_text_length(self, max_lines: int = 1000):
        """限制文本长度"""
        if not self.text_widget:
            return
        
        document = self.text_widget.document()
        if document.lineCount() > max_lines:
            # 删除前面的行
            cursor = QTextCursor(document)
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            
            # 选择要删除的行数
            lines_to_remove = document.lineCount() - max_lines + 100
            for _ in range(lines_to_remove):
                cursor.select(QTextCursor.SelectionType.LineUnderCursor)
                cursor.removeSelectedText()
                cursor.deleteChar()  # 删除换行符

class LoggerManager(QObject):
    """日志管理器"""
    
    # 信号定义
    log_message = Signal(str, int)  # message, level
    
    def __init__(self, logs_dir: str = "./logs/"):
        super().__init__()
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(exist_ok=True)
        
        # Qt日志处理器
        self.qt_handler = QtLogHandler()
        
        # 文件日志处理器
        self.file_handler = None
        
        # 当前日志级别
        self.log_level = logging.INFO
        
        # 初始化日志系统
        self._setup_logging()
    
    def _setup_logging(self):
        """设置日志系统"""
        # 获取根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        
        # 清除现有处理器
        root_logger.handlers.clear()
        
        # 添加控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # 添加Qt处理器
        self.qt_handler.setLevel(self.log_level)
        root_logger.addHandler(self.qt_handler)
        
        # 添加文件处理器
        self._setup_file_handler()
        
        # 设置特定模块的日志级别
        logging.getLogger("paddleocr").setLevel(logging.WARNING)
        logging.getLogger("PIL").setLevel(logging.WARNING)
        logging.getLogger("pygame").setLevel(logging.WARNING)
    
    def _setup_file_handler(self):
        """设置文件日志处理器"""
        # 生成日志文件名（按日期）
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.logs_dir / f"dbm_zxsj_{today}.log"
        
        try:
            # 创建文件处理器
            self.file_handler = logging.FileHandler(
                log_file, 
                mode='a', 
                encoding='utf-8'
            )
            self.file_handler.setLevel(logging.DEBUG)
            
            # 设置文件日志格式
            file_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s - [%(filename)s:%(lineno)d]'
            )
            self.file_handler.setFormatter(file_formatter)
            
            # 添加到根日志器
            logging.getLogger().addHandler(self.file_handler)
            
            logging.info(f"日志文件已创建: {log_file}")
            
        except Exception as e:
            print(f"创建文件日志处理器失败: {e}")
    
    def set_text_widget(self, text_widget: QTextEdit):
        """设置日志显示控件"""
        self.qt_handler.set_text_widget(text_widget)
        logging.info("日志显示控件已设置")
    
    def set_log_level(self, level: int):
        """设置日志级别"""
        self.log_level = level
        self.qt_handler.setLevel(level)
        
        level_name = logging.getLevelName(level)
        logging.info(f"日志级别已设置为: {level_name}")
    
    def clear_logs(self, text_widget: Optional[QTextEdit] = None):
        """清除日志显示"""
        if text_widget:
            text_widget.clear()
        elif self.qt_handler.text_widget:
            self.qt_handler.text_widget.clear()
        
        logging.info("日志显示已清除")
    
    def get_log_files(self) -> list:
        """获取日志文件列表"""
        try:
            log_files = []
            for file in self.logs_dir.glob("*.log"):
                log_files.append({
                    'name': file.name,
                    'path': str(file),
                    'size': file.stat().st_size,
                    'modified': datetime.fromtimestamp(file.stat().st_mtime)
                })
            
            # 按修改时间排序
            log_files.sort(key=lambda x: x['modified'], reverse=True)
            return log_files
            
        except Exception as e:
            logging.error(f"获取日志文件列表失败: {e}")
            return []
    
    def read_log_file(self, file_path: str, max_lines: int = 1000) -> str:
        """读取日志文件内容"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # 如果行数过多，只返回最后的部分
            if len(lines) > max_lines:
                lines = lines[-max_lines:]
            
            return ''.join(lines)
            
        except Exception as e:
            logging.error(f"读取日志文件失败: {e}")
            return f"读取日志文件失败: {e}"
    
    def cleanup_old_logs(self, days: int = 30):
        """清理旧日志文件"""
        try:
            from datetime import timedelta
            cutoff_date = datetime.now() - timedelta(days=days)
            
            removed_count = 0
            for file in self.logs_dir.glob("*.log"):
                file_time = datetime.fromtimestamp(file.stat().st_mtime)
                if file_time < cutoff_date:
                    file.unlink()
                    removed_count += 1
            
            if removed_count > 0:
                logging.info(f"清理了 {removed_count} 个旧日志文件")
            
        except Exception as e:
            logging.error(f"清理旧日志文件失败: {e}")
    
    def export_logs(self, export_path: str, days: int = 7):
        """导出最近几天的日志"""
        try:
            from datetime import timedelta
            import zipfile
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with zipfile.ZipFile(export_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file in self.logs_dir.glob("*.log"):
                    file_time = datetime.fromtimestamp(file.stat().st_mtime)
                    if file_time >= cutoff_date:
                        zipf.write(file, file.name)
            
            logging.info(f"日志已导出到: {export_path}")
            
        except Exception as e:
            logging.error(f"导出日志失败: {e}")

# 全局日志管理器实例
_logger_manager_instance = None

def get_logger_manager() -> LoggerManager:
    """获取全局日志管理器实例"""
    global _logger_manager_instance
    if _logger_manager_instance is None:
        _logger_manager_instance = LoggerManager()
    return _logger_manager_instance

def setup_logging(text_widget: Optional[QTextEdit] = None):
    """设置日志系统"""
    manager = get_logger_manager()
    if text_widget:
        manager.set_text_widget(text_widget)
    return manager
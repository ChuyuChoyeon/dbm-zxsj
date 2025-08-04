import logging
import threading
import time
from typing import Callable, Optional
from PySide6.QtCore import QObject, Signal, QTimer, QThread
from PySide6.QtWidgets import QApplication


class StartupTask:
    """启动任务定义"""
    def __init__(self, name: str, func: Callable, weight: int = 1, blocking: bool = True):
        self.name = name
        self.func = func
        self.weight = weight  # 任务权重，用于计算进度
        self.blocking = blocking  # 是否阻塞主线程
        self.completed = False
        self.error = None


class AsyncTaskWorker(QThread):
    """异步任务工作线程"""
    task_completed = Signal(str, bool, str)  # task_name, success, error_msg
    
    def __init__(self, task: StartupTask):
        super().__init__()
        self.task = task
        
    def run(self):
        try:
            self.task.func()
            self.task_completed.emit(self.task.name, True, "")
        except Exception as e:
            error_msg = str(e)
            self.task_completed.emit(self.task.name, False, error_msg)


class StartupManager(QObject):
    """启动管理器 - 管理应用程序的启动流程"""
    
    progress_updated = Signal(int, str)  # progress, status_text
    startup_completed = Signal(bool, str)  # success, error_msg
    
    def __init__(self):
        super().__init__()
        self.tasks = []
        self.current_progress = 0
        self.total_weight = 0
        self.completed_weight = 0
        self.logger = logging.getLogger("StartupManager")
        self.app = None
        self.main_window = None
        self.active_workers = []
        
    def add_task(self, name: str, func: Callable, weight: int = 1, blocking: bool = True):
        """添加启动任务"""
        task = StartupTask(name, func, weight, blocking)
        self.tasks.append(task)
        self.total_weight += weight
        
    def start_startup(self, app: QApplication):
        """开始启动流程"""
        self.app = app
        self.logger.info(f"开始启动流程，共{len(self.tasks)}个任务")
        self._execute_next_task()
        
    def _execute_next_task(self):
        """执行下一个任务"""
        # 找到下一个未完成的任务
        next_task = None
        for task in self.tasks:
            if not task.completed:
                next_task = task
                break
                
        if not next_task:
            # 所有任务完成
            self._on_all_tasks_completed()
            return
            
        self.logger.info(f"执行任务: {next_task.name}")
        self.progress_updated.emit(self.current_progress, f"正在{next_task.name}...")
        
        if next_task.blocking:
            # 阻塞任务在主线程执行
            try:
                next_task.func()
                self._on_task_completed(next_task.name, True, "")
            except Exception as e:
                self._on_task_completed(next_task.name, False, str(e))
        else:
            # 非阻塞任务在工作线程执行
            worker = AsyncTaskWorker(next_task)
            worker.task_completed.connect(self._on_task_completed)
            worker.finished.connect(lambda: self._cleanup_worker(worker))
            self.active_workers.append(worker)
            worker.start()
            
    def _on_task_completed(self, task_name: str, success: bool, error_msg: str):
        """任务完成回调"""
        # 找到对应的任务
        task = None
        for t in self.tasks:
            if t.name == task_name:
                task = t
                break
                
        if not task:
            return
            
        task.completed = True
        
        if success:
            self.logger.info(f"任务完成: {task_name}")
            self.completed_weight += task.weight
            self.current_progress = int((self.completed_weight / self.total_weight) * 100)
        else:
            self.logger.error(f"任务失败: {task_name} - {error_msg}")
            task.error = error_msg
            # 对于关键任务失败，可以选择终止启动
            if task.name in ["初始化基础管理器", "创建UI界面"]:
                self.startup_completed.emit(False, f"关键任务失败: {task_name} - {error_msg}")
                return
                
        # 处理应用程序事件，保持界面响应
        if self.app:
            self.app.processEvents()
            
        # 继续执行下一个任务
        QTimer.singleShot(50, self._execute_next_task)  # 短暂延迟，让界面更新
        
    def _cleanup_worker(self, worker):
        """清理工作线程"""
        if worker in self.active_workers:
            self.active_workers.remove(worker)
            
    def _on_all_tasks_completed(self):
        """所有任务完成"""
        # 检查是否有任务失败
        failed_tasks = [task for task in self.tasks if task.error]
        
        if failed_tasks:
            error_msg = f"部分任务失败: {', '.join([task.name for task in failed_tasks])}"
            self.logger.warning(error_msg)
            # 对于非关键任务失败，仍然可以继续启动
            self.startup_completed.emit(True, error_msg)
        else:
            self.logger.info("所有启动任务完成")
            self.startup_completed.emit(True, "")
            
    def get_main_window(self):
        """获取主窗口实例"""
        return self.main_window
        
    def set_main_window(self, window):
        """设置主窗口实例"""
        self.main_window = window
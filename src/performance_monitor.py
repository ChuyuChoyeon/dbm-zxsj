# -*- coding: utf-8 -*-
"""
性能监控模块

提供系统性能监控、资源使用统计和性能优化建议功能。
"""

import time
import threading
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
from collections import deque
import json
from pathlib import Path

from PySide6.QtCore import QObject, Signal, QTimer

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    
try:
    import GPUtil
    GPUTIL_AVAILABLE = True
except ImportError:
    GPUTIL_AVAILABLE = False


@dataclass
class PerformanceMetrics:
    """性能指标数据类"""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    memory_available_mb: float
    disk_io_read_mb: float = 0.0
    disk_io_write_mb: float = 0.0
    network_sent_mb: float = 0.0
    network_recv_mb: float = 0.0
    gpu_percent: float = 0.0
    gpu_memory_percent: float = 0.0
    gpu_memory_used_mb: float = 0.0
    gpu_temperature: float = 0.0
    process_count: int = 0
    thread_count: int = 0
    

@dataclass
class PerformanceAlert:
    """性能警报数据类"""
    timestamp: float
    alert_type: str  # 'cpu', 'memory', 'gpu', 'disk', 'network'
    severity: str    # 'warning', 'critical'
    message: str
    value: float
    threshold: float
    

class PerformanceMonitor(QObject):
    """性能监控器"""
    
    # 信号定义
    metrics_updated = Signal(object)  # PerformanceMetrics
    alert_triggered = Signal(object)  # PerformanceAlert
    optimization_suggested = Signal(str, str)  # 优化类型, 建议内容
    
    def __init__(self, update_interval: int = 1000):
        super().__init__()
        self.logger = logging.getLogger("PerformanceMonitor")
        
        # 配置参数
        self.update_interval = update_interval  # 更新间隔(毫秒)
        self.history_size = 300  # 保留历史数据点数量(5分钟)
        
        # 性能阈值
        self.thresholds = {
            'cpu_warning': 70.0,
            'cpu_critical': 85.0,
            'memory_warning': 75.0,
            'memory_critical': 90.0,
            'gpu_warning': 80.0,
            'gpu_critical': 95.0,
            'gpu_memory_warning': 80.0,
            'gpu_memory_critical': 95.0,
            'gpu_temperature_warning': 75.0,
            'gpu_temperature_critical': 85.0
        }
        
        # 数据存储
        self.metrics_history: deque = deque(maxlen=self.history_size)
        self.alerts_history: deque = deque(maxlen=100)
        
        # 监控状态
        self.is_monitoring = False
        self.last_disk_io = None
        self.last_network_io = None
        
        # 定时器
        self.timer = QTimer()
        self.timer.timeout.connect(self._collect_metrics)
        
        # 性能统计
        self.stats = {
            'start_time': time.time(),
            'total_alerts': 0,
            'cpu_peaks': [],
            'memory_peaks': [],
            'gpu_peaks': []
        }
        
        # 检查依赖
        self._check_dependencies()
        
    def _check_dependencies(self):
        """检查依赖库"""
        if not PSUTIL_AVAILABLE:
            self.logger.warning("psutil 未安装，部分系统监控功能将不可用")
            
        if not GPUTIL_AVAILABLE:
            self.logger.warning("GPUtil 未安装，GPU监控功能将不可用")
            
    def start_monitoring(self):
        """开始性能监控"""
        if not self.is_monitoring:
            self.is_monitoring = True
            self.stats['start_time'] = time.time()
            self.timer.start(self.update_interval)
            self.logger.info("性能监控已启动")
            
    def stop_monitoring(self):
        """停止性能监控"""
        if self.is_monitoring:
            self.is_monitoring = False
            self.timer.stop()
            self.logger.info("性能监控已停止")
            
    def _collect_metrics(self):
        """收集性能指标"""
        try:
            metrics = self._get_current_metrics()
            
            # 添加到历史记录
            self.metrics_history.append(metrics)
            
            # 检查警报
            self._check_alerts(metrics)
            
            # 更新统计信息
            self._update_stats(metrics)
            
            # 发射信号
            self.metrics_updated.emit(metrics)
            
        except Exception as e:
            self.logger.error(f"收集性能指标失败: {e}")
            
    def _get_current_metrics(self) -> PerformanceMetrics:
        """获取当前性能指标"""
        timestamp = time.time()
        
        # 初始化指标
        metrics = PerformanceMetrics(
            timestamp=timestamp,
            cpu_percent=0.0,
            memory_percent=0.0,
            memory_used_mb=0.0,
            memory_available_mb=0.0
        )
        
        if PSUTIL_AVAILABLE:
            # CPU使用率
            metrics.cpu_percent = psutil.cpu_percent(interval=None)
            
            # 内存使用情况
            memory = psutil.virtual_memory()
            metrics.memory_percent = memory.percent
            metrics.memory_used_mb = memory.used / (1024 * 1024)
            metrics.memory_available_mb = memory.available / (1024 * 1024)
            
            # 磁盘IO
            try:
                disk_io = psutil.disk_io_counters()
                if disk_io and self.last_disk_io:
                    read_diff = disk_io.read_bytes - self.last_disk_io.read_bytes
                    write_diff = disk_io.write_bytes - self.last_disk_io.write_bytes
                    time_diff = timestamp - self.last_disk_io.timestamp if hasattr(self.last_disk_io, 'timestamp') else 1
                    
                    metrics.disk_io_read_mb = (read_diff / (1024 * 1024)) / time_diff
                    metrics.disk_io_write_mb = (write_diff / (1024 * 1024)) / time_diff
                    
                if disk_io:
                    disk_io.timestamp = timestamp
                    self.last_disk_io = disk_io
            except Exception as e:
                self.logger.debug(f"获取磁盘IO失败: {e}")
                
            # 网络IO
            try:
                net_io = psutil.net_io_counters()
                if net_io and self.last_network_io:
                    sent_diff = net_io.bytes_sent - self.last_network_io.bytes_sent
                    recv_diff = net_io.bytes_recv - self.last_network_io.bytes_recv
                    time_diff = timestamp - self.last_network_io.timestamp if hasattr(self.last_network_io, 'timestamp') else 1
                    
                    metrics.network_sent_mb = (sent_diff / (1024 * 1024)) / time_diff
                    metrics.network_recv_mb = (recv_diff / (1024 * 1024)) / time_diff
                    
                if net_io:
                    net_io.timestamp = timestamp
                    self.last_network_io = net_io
            except Exception as e:
                self.logger.debug(f"获取网络IO失败: {e}")
                
            # 进程和线程数
            try:
                metrics.process_count = len(psutil.pids())
                current_process = psutil.Process()
                metrics.thread_count = current_process.num_threads()
            except Exception as e:
                self.logger.debug(f"获取进程信息失败: {e}")
                
        # GPU信息
        if GPUTIL_AVAILABLE:
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu = gpus[0]  # 使用第一个GPU
                    metrics.gpu_percent = gpu.load * 100
                    metrics.gpu_memory_percent = gpu.memoryUtil * 100
                    metrics.gpu_memory_used_mb = gpu.memoryUsed
                    metrics.gpu_temperature = gpu.temperature
            except Exception as e:
                self.logger.debug(f"获取GPU信息失败: {e}")
                
        return metrics
        
    def _check_alerts(self, metrics: PerformanceMetrics):
        """检查性能警报"""
        alerts = []
        
        # CPU警报
        if metrics.cpu_percent >= self.thresholds['cpu_critical']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='cpu',
                severity='critical',
                message=f'CPU使用率过高: {metrics.cpu_percent:.1f}%',
                value=metrics.cpu_percent,
                threshold=self.thresholds['cpu_critical']
            ))
        elif metrics.cpu_percent >= self.thresholds['cpu_warning']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='cpu',
                severity='warning',
                message=f'CPU使用率较高: {metrics.cpu_percent:.1f}%',
                value=metrics.cpu_percent,
                threshold=self.thresholds['cpu_warning']
            ))
            
        # 内存警报
        if metrics.memory_percent >= self.thresholds['memory_critical']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='memory',
                severity='critical',
                message=f'内存使用率过高: {metrics.memory_percent:.1f}%',
                value=metrics.memory_percent,
                threshold=self.thresholds['memory_critical']
            ))
        elif metrics.memory_percent >= self.thresholds['memory_warning']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='memory',
                severity='warning',
                message=f'内存使用率较高: {metrics.memory_percent:.1f}%',
                value=metrics.memory_percent,
                threshold=self.thresholds['memory_warning']
            ))
            
        # GPU警报
        if metrics.gpu_percent >= self.thresholds['gpu_critical']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='gpu',
                severity='critical',
                message=f'GPU使用率过高: {metrics.gpu_percent:.1f}%',
                value=metrics.gpu_percent,
                threshold=self.thresholds['gpu_critical']
            ))
        elif metrics.gpu_percent >= self.thresholds['gpu_warning']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='gpu',
                severity='warning',
                message=f'GPU使用率较高: {metrics.gpu_percent:.1f}%',
                value=metrics.gpu_percent,
                threshold=self.thresholds['gpu_warning']
            ))
            
        # GPU内存警报
        if metrics.gpu_memory_percent >= self.thresholds['gpu_memory_critical']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='gpu_memory',
                severity='critical',
                message=f'GPU内存使用率过高: {metrics.gpu_memory_percent:.1f}%',
                value=metrics.gpu_memory_percent,
                threshold=self.thresholds['gpu_memory_critical']
            ))
        elif metrics.gpu_memory_percent >= self.thresholds['gpu_memory_warning']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='gpu_memory',
                severity='warning',
                message=f'GPU内存使用率较高: {metrics.gpu_memory_percent:.1f}%',
                value=metrics.gpu_memory_percent,
                threshold=self.thresholds['gpu_memory_warning']
            ))
            
        # GPU温度警报
        if metrics.gpu_temperature >= self.thresholds['gpu_temperature_critical']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='gpu_temperature',
                severity='critical',
                message=f'GPU温度过高: {metrics.gpu_temperature:.1f}°C',
                value=metrics.gpu_temperature,
                threshold=self.thresholds['gpu_temperature_critical']
            ))
        elif metrics.gpu_temperature >= self.thresholds['gpu_temperature_warning']:
            alerts.append(PerformanceAlert(
                timestamp=metrics.timestamp,
                alert_type='gpu_temperature',
                severity='warning',
                message=f'GPU温度较高: {metrics.gpu_temperature:.1f}°C',
                value=metrics.gpu_temperature,
                threshold=self.thresholds['gpu_temperature_warning']
            ))
            
        # 处理警报
        for alert in alerts:
            self.alerts_history.append(alert)
            self.stats['total_alerts'] += 1
            self.alert_triggered.emit(alert)
            
            # 生成优化建议
            self._generate_optimization_suggestion(alert)
            
    def _generate_optimization_suggestion(self, alert: PerformanceAlert):
        """生成优化建议"""
        suggestions = {
            'cpu': {
                'warning': "建议关闭不必要的后台程序，降低OCR检测频率",
                'critical': "建议立即关闭其他应用程序，启用低功耗模式"
            },
            'memory': {
                'warning': "建议清理内存缓存，减少OCR缓存大小",
                'critical': "建议立即释放内存，重启应用程序"
            },
            'gpu': {
                'warning': "建议降低GPU批处理大小，减少GPU内存占用",
                'critical': "建议禁用GPU加速，使用CPU模式"
            },
            'gpu_memory': {
                'warning': "建议减少GPU内存分配，降低批处理大小",
                'critical': "建议切换到CPU模式，释放GPU内存"
            },
            'gpu_temperature': {
                'warning': "建议检查GPU散热，降低GPU使用率",
                'critical': "建议立即停止GPU使用，检查散热系统"
            }
        }
        
        if alert.alert_type in suggestions and alert.severity in suggestions[alert.alert_type]:
            suggestion = suggestions[alert.alert_type][alert.severity]
            self.optimization_suggested.emit(alert.alert_type, suggestion)
            
    def _update_stats(self, metrics: PerformanceMetrics):
        """更新统计信息"""
        # 记录峰值
        if metrics.cpu_percent > 80:
            self.stats['cpu_peaks'].append({
                'timestamp': metrics.timestamp,
                'value': metrics.cpu_percent
            })
            
        if metrics.memory_percent > 80:
            self.stats['memory_peaks'].append({
                'timestamp': metrics.timestamp,
                'value': metrics.memory_percent
            })
            
        if metrics.gpu_percent > 80:
            self.stats['gpu_peaks'].append({
                'timestamp': metrics.timestamp,
                'value': metrics.gpu_percent
            })
            
        # 限制峰值记录数量
        for peak_list in [self.stats['cpu_peaks'], self.stats['memory_peaks'], self.stats['gpu_peaks']]:
            if len(peak_list) > 50:
                peak_list.pop(0)
                
    def get_current_metrics(self) -> Optional[PerformanceMetrics]:
        """获取当前性能指标"""
        if self.metrics_history:
            return self.metrics_history[-1]
        return None
        
    def get_metrics_history(self, minutes: int = 5) -> List[PerformanceMetrics]:
        """获取指定时间范围内的性能历史"""
        if not self.metrics_history:
            return []
            
        cutoff_time = time.time() - (minutes * 60)
        return [m for m in self.metrics_history if m.timestamp >= cutoff_time]
        
    def get_alerts_history(self, hours: int = 1) -> List[PerformanceAlert]:
        """获取指定时间范围内的警报历史"""
        if not self.alerts_history:
            return []
            
        cutoff_time = time.time() - (hours * 3600)
        return [a for a in self.alerts_history if a.timestamp >= cutoff_time]
        
    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        if not self.metrics_history:
            return {}
            
        recent_metrics = self.get_metrics_history(5)  # 最近5分钟
        
        if not recent_metrics:
            return {}
            
        # 计算平均值
        avg_cpu = sum(m.cpu_percent for m in recent_metrics) / len(recent_metrics)
        avg_memory = sum(m.memory_percent for m in recent_metrics) / len(recent_metrics)
        avg_gpu = sum(m.gpu_percent for m in recent_metrics) / len(recent_metrics)
        
        # 计算峰值
        max_cpu = max(m.cpu_percent for m in recent_metrics)
        max_memory = max(m.memory_percent for m in recent_metrics)
        max_gpu = max(m.gpu_percent for m in recent_metrics)
        
        # 运行时间
        uptime = time.time() - self.stats['start_time']
        
        return {
            'uptime_seconds': uptime,
            'uptime_formatted': self._format_uptime(uptime),
            'avg_cpu_percent': avg_cpu,
            'avg_memory_percent': avg_memory,
            'avg_gpu_percent': avg_gpu,
            'max_cpu_percent': max_cpu,
            'max_memory_percent': max_memory,
            'max_gpu_percent': max_gpu,
            'total_alerts': self.stats['total_alerts'],
            'recent_alerts': len(self.get_alerts_history(1)),
            'cpu_peaks_count': len(self.stats['cpu_peaks']),
            'memory_peaks_count': len(self.stats['memory_peaks']),
            'gpu_peaks_count': len(self.stats['gpu_peaks'])
        }
        
    def _format_uptime(self, seconds: float) -> str:
        """格式化运行时间"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        
    def export_performance_report(self, file_path: str) -> bool:
        """导出性能报告"""
        try:
            report = {
                'export_time': datetime.now().isoformat(),
                'summary': self.get_performance_summary(),
                'recent_metrics': [asdict(m) for m in self.get_metrics_history(60)],  # 最近1小时
                'recent_alerts': [asdict(a) for a in self.get_alerts_history(24)],   # 最近24小时
                'thresholds': self.thresholds,
                'stats': self.stats
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
                
            self.logger.info(f"性能报告已导出到: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出性能报告失败: {e}")
            return False
            
    def set_thresholds(self, thresholds: Dict[str, float]):
        """设置性能阈值"""
        self.thresholds.update(thresholds)
        self.logger.info(f"性能阈值已更新: {thresholds}")
        
    def clear_history(self):
        """清空历史数据"""
        self.metrics_history.clear()
        self.alerts_history.clear()
        self.stats = {
            'start_time': time.time(),
            'total_alerts': 0,
            'cpu_peaks': [],
            'memory_peaks': [],
            'gpu_peaks': []
        }
        self.logger.info("性能监控历史数据已清空")


# 全局性能监控器实例
_performance_monitor = None

def get_performance_monitor() -> PerformanceMonitor:
    """获取全局性能监控器实例"""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor
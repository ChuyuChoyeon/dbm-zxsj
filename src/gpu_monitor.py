import time
import threading
import logging
from typing import Dict, Optional
from PySide6.QtCore import QObject, Signal

class GPUMonitor(QObject):
    """GPU性能监控器"""
    
    # 信号定义
    gpu_stats_updated = Signal(dict)  # GPU统计信息更新
    
    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("GPUMonitor")
        self.is_monitoring = False
        self.monitor_thread = None
        self.monitor_interval = 2.0  # 监控间隔（秒）
        
        # GPU统计信息
        self.gpu_stats = {
            'gpu_count': 0,
            'gpu_usage': [],
            'gpu_memory_used': [],
            'gpu_memory_total': [],
            'gpu_temperature': [],
            'gpu_power': [],
            'available': False
        }
        
        # 检测GPU支持
        self._detect_gpu_support()
    
    def _detect_gpu_support(self):
        """检测GPU支持情况"""
        try:
            # 尝试导入GPUtil
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                self.gpu_stats['gpu_count'] = len(gpus)
                self.gpu_stats['available'] = True
                self.logger.info(f"检测到 {len(gpus)} 个GPU设备")
                for i, gpu in enumerate(gpus):
                    self.logger.info(f"GPU {i}: {gpu.name} ({gpu.memoryTotal}MB)")
            else:
                self.logger.info("未检测到GPU设备")
        except ImportError:
            self.logger.warning("GPUtil未安装，无法监控GPU")
        except Exception as e:
            self.logger.error(f"GPU检测失败: {e}")
    
    def start_monitoring(self):
        """开始GPU监控"""
        if self.is_monitoring or not self.gpu_stats['available']:
            return
        
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        self.logger.info("GPU监控已启动")
    
    def stop_monitoring(self):
        """停止GPU监控"""
        self.is_monitoring = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=2)
        self.logger.info("GPU监控已停止")
    
    def _monitor_loop(self):
        """GPU监控循环"""
        while self.is_monitoring:
            try:
                self._update_gpu_stats()
                time.sleep(self.monitor_interval)
            except Exception as e:
                self.logger.error(f"GPU监控循环异常: {e}")
                time.sleep(1)
    
    def _update_gpu_stats(self):
        """更新GPU统计信息"""
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            
            if not gpus:
                return
            
            # 重置统计数据
            self.gpu_stats.update({
                'gpu_usage': [],
                'gpu_memory_used': [],
                'gpu_memory_total': [],
                'gpu_temperature': [],
                'gpu_power': []
            })
            
            # 收集每个GPU的统计信息
            for gpu in gpus:
                self.gpu_stats['gpu_usage'].append(gpu.load * 100)  # 转换为百分比
                self.gpu_stats['gpu_memory_used'].append(gpu.memoryUsed)
                self.gpu_stats['gpu_memory_total'].append(gpu.memoryTotal)
                self.gpu_stats['gpu_temperature'].append(gpu.temperature)
                
                # 计算内存使用率
                memory_usage = (gpu.memoryUsed / gpu.memoryTotal) * 100 if gpu.memoryTotal > 0 else 0
                
                # 记录详细信息
                self.logger.debug(
                    f"GPU {gpu.id}: 使用率={gpu.load*100:.1f}%, "
                    f"内存={gpu.memoryUsed}/{gpu.memoryTotal}MB ({memory_usage:.1f}%), "
                    f"温度={gpu.temperature}°C"
                )
            
            # 发送更新信号
            self.gpu_stats_updated.emit(self.gpu_stats.copy())
            
        except Exception as e:
            self.logger.error(f"更新GPU统计信息失败: {e}")
    
    def get_gpu_stats(self) -> Dict:
        """获取当前GPU统计信息"""
        return self.gpu_stats.copy()
        
    def get_gpu_info(self) -> Dict:
        """获取GPU信息（兼容性方法）"""
        return self.get_gpu_stats()
    
    def is_gpu_available(self) -> bool:
        """检查GPU是否可用"""
        return self.gpu_stats['available']
    
    def get_gpu_count(self) -> int:
        """获取GPU数量"""
        return self.gpu_stats['gpu_count']
    
    def get_total_gpu_usage(self) -> float:
        """获取总GPU使用率"""
        if not self.gpu_stats['gpu_usage']:
            return 0.0
        return sum(self.gpu_stats['gpu_usage']) / len(self.gpu_stats['gpu_usage'])
    
    def get_total_memory_usage(self) -> tuple:
        """获取总GPU内存使用情况 (已使用, 总计)"""
        if not self.gpu_stats['gpu_memory_used']:
            return 0, 0
        
        total_used = sum(self.gpu_stats['gpu_memory_used'])
        total_memory = sum(self.gpu_stats['gpu_memory_total'])
        return total_used, total_memory
    
    def is_high_usage(self, threshold: float = 80.0) -> bool:
        """检查GPU使用率是否过高"""
        return self.get_total_gpu_usage() > threshold
    
    def get_optimization_suggestions(self) -> list:
        """获取优化建议"""
        suggestions = []
        
        if not self.is_gpu_available():
            suggestions.append("未检测到GPU，建议使用CPU模式")
            return suggestions
        
        gpu_usage = self.get_total_gpu_usage()
        memory_used, memory_total = self.get_total_memory_usage()
        memory_usage = (memory_used / memory_total * 100) if memory_total > 0 else 0
        
        if gpu_usage > 90:
            suggestions.append("GPU使用率过高，建议降低GPU优先级或启用低功耗模式")
        elif gpu_usage > 70:
            suggestions.append("GPU使用率较高，建议适当降低GPU内存限制")
        
        if memory_usage > 90:
            suggestions.append("GPU内存使用率过高，建议降低GPU内存限制")
        elif memory_usage > 70:
            suggestions.append("GPU内存使用率较高，建议启用内存增长模式")
        
        if gpu_usage < 20 and memory_usage < 30:
            suggestions.append("GPU使用率较低，可以适当提高性能设置")
        
        # 检查温度（如果可用）
        if self.gpu_stats['gpu_temperature']:
            max_temp = max(self.gpu_stats['gpu_temperature'])
            if max_temp > 80:
                suggestions.append(f"GPU温度过高({max_temp}°C)，建议降低GPU使用率")
        
        if not suggestions:
            suggestions.append("GPU使用情况良好，无需优化")
        
        return suggestions
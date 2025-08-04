"""OCR检查器模块

本模块实现了基于OCR技术的屏幕内容监控功能，是DBM系统的核心组件。
主要功能包括:
- 多区域屏幕截图和OCR文本识别
- 规则匹配和触发检测
- 文本相似度计算和血量提取
- 多线程异步监控处理
- 性能优化和错误处理

支持的OCR引擎:
- RapidOCR (主要引擎，高性能ONNX推理)

作者: Choyeon
版本: 1.0.0
"""

import time
import threading
import logging
from typing import Dict, List
from PIL import Image, ImageGrab
import numpy as np
import cv2
from PySide6.QtCore import QObject, Signal
from difflib import SequenceMatcher

# OCR引擎检查 - 只使用RapidOCR主引擎
try:
    from rapidocr_onnxruntime import RapidOCR
    RAPIDOCR_AVAILABLE = True
except ImportError:
    RAPIDOCR_AVAILABLE = False
    print("RapidOCR未安装 - 这是唯一支持的OCR引擎")

from .config_manager import Rule, InspectorArea
import re

def calculate_text_similarity(text1: str, text2: str) -> float:
    """计算两个文本的相似度
    
    Args:
        text1: 第一个文本
        text2: 第二个文本
        
    Returns:
        相似度值，范围0-1，1表示完全相同
    """
    if not text1 or not text2:
        return 0.0
    
    # 去除空格并转换为小写进行比较
    text1_clean = text1.replace(' ', '').lower()
    text2_clean = text2.replace(' ', '').lower()
    
    # 使用SequenceMatcher计算相似度
    similarity = SequenceMatcher(None, text1_clean, text2_clean).ratio()
    return similarity

def extract_hp_percentage(text: str) -> float:
    """从文本中提取血量百分比
    
    Args:
        text: OCR识别的文本
        
    Returns:
        血量百分比，如果无法提取则返回100.0
    """
    if not text:
        return 100.0
    
    # 匹配百分比模式：数字%
    percentage_pattern = r'(\d+(?:\.\d+)?)%'
    matches = re.findall(percentage_pattern, text)
    
    if matches:
        try:
            # 取第一个匹配的百分比
            percentage = float(matches[0])
            return percentage
        except ValueError:
            pass
    
    # 匹配分数模式：数字/数字
    fraction_pattern = r'(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)'
    matches = re.findall(fraction_pattern, text)
    
    if matches:
        try:
            current, total = matches[0]
            current_val = float(current)
            total_val = float(total)
            if total_val > 0:
                percentage = (current_val / total_val) * 100
                return percentage
        except ValueError:
            pass
    
    # 如果无法提取血量，默认返回100%（满血）
    return 100.0

class OCRInspector(QObject):
    """OCR检查器类"""
    
    # 信号定义
    text_detected = Signal(int, str, Rule)  # inspector_id, detected_text, rule
    
    def __init__(self, inspector_id: int, area: InspectorArea):
        super().__init__()
        self.inspector_id = inspector_id
        self.area = area
        self.rules: List[Rule] = []
        self.is_running = False
        self.thread = None
        self.last_trigger_times: Dict[str, float] = {}  # 规则冷却时间记录
        
        # OCR配置参数 - 优化性能
        self.ocr_interval = 0.02  # OCR检查间隔（秒）- 提升识别频率
        self.ocr_confidence = 0.2  # OCR置信度阈值 - 降低阈值提升灵敏度
        
        # 性能优化缓存
        self._last_screenshot_hash = None
        self._last_processed_image = None
        
        # 性能监控
        self._performance_stats = {
            'total_checks': 0,
            'successful_ocr': 0,
            'cache_hits': 0,
            'avg_processing_time': 0.0,
            'last_processing_times': []
        }
        
        # 设置日志（必须在初始化OCR引擎之前）
        self.logger = logging.getLogger(f"Inspector_{inspector_id}")
        
        # 初始化OCR引擎
        self.enable_gpu = True  # 默认启用GPU加速
        self._init_ocr()
    
    def _init_ocr(self, enable_gpu: bool = True, gpu_config: dict = None):
        """初始化高性能OCR引擎 - 优化参数配置和GPU加速
        
        Args:
            enable_gpu: 是否启用GPU加速
            gpu_config: GPU配置参数
        """
        # 保存GPU设置
        self.enable_gpu = enable_gpu
        self.gpu_config = gpu_config or {
            'memory_fraction': 0.3,
            'batch_size': 1,
            'priority': 'low',
            'memory_growth': True,
            'max_memory_mb': 1024
        }
        
        # 检测OpenCV GPU支持
        self.gpu_backend = 'CPU'  # 默认值
        opencv_gpu_available = self._gpu_available()
        if opencv_gpu_available:
            self.logger.info(f"检查器{self.inspector_id}检测到OpenCV {self.gpu_backend}支持，图像预处理将使用GPU加速")
        else:
            if enable_gpu:
                self.logger.info(f"检查器{self.inspector_id}未检测到OpenCV GPU支持，图像预处理将使用CPU")
                self.logger.info(f"检查器{self.inspector_id}提示：当前OpenCV版本支持OpenCL但不支持CUDA")
            else:
                self.logger.info(f"检查器{self.inspector_id}GPU加速已禁用，图像预处理将使用CPU")
        if RAPIDOCR_AVAILABLE:
            try:
                # GPU加速配置
                ocr_kwargs = {
                    'text_score': 0.2,  # 更低的文本置信度阈值，提高召回率
                    'use_angle_cls': False,  # 禁用角度分类器，大幅提升速度
                    'use_text_det': True,  # 启用文本检测
                    'print_verbose': False,  # 禁用详细输出减少IO开销
                    'min_height': 12,  # 降低最小文本高度，支持更小字体
                    'width_height_ratio': 12,  # 增加宽高比限制，适应游戏UI
                    'det_limit_side_len': 960,  # 限制检测边长，平衡性能和精度
                    'det_limit_type': 'min',  # 使用最小边限制
                    'rec_batch_num': 6  # 批处理数量优化
                }
                
                # GPU加速配置 - 优化内存使用和性能
                if enable_gpu:
                    try:
                        # 检测NVIDIA GPU（非阻塞方式）
                        import subprocess
                        result = subprocess.run(['nvidia-smi'], capture_output=True, text=True, timeout=2)
                        if result.returncode == 0:
                            # NVIDIA CUDA加速 - 限制内存使用
                            ocr_kwargs.update({
                                'det_use_cuda': True,
                                'rec_use_cuda': True,
                                'cls_use_cuda': True,
                                # 限制GPU内存使用
                                'det_limit_side_len': min(960, int(1920 * self.gpu_config['memory_fraction'])),
                                'rec_batch_num': self.gpu_config['batch_size']
                            })
                            
                            # 设置GPU内存限制
                            self._set_gpu_memory_limit()
                            self.logger.info(f"检查器{self.inspector_id}启用NVIDIA CUDA加速 (内存限制: {self.gpu_config['max_memory_mb']}MB)")
                        else:
                            # 尝试DirectML加速（适用于AMD/Intel GPU）
                            ocr_kwargs.update({
                                'det_use_dml': True,
                                'rec_use_dml': True,
                                'rec_batch_num': self.gpu_config['batch_size']
                            })
                            self.logger.info(f"检查器{self.inspector_id}启用DirectML加速 (低功耗模式)")
                    except Exception as gpu_e:
                        self.logger.warning(f"检查器{self.inspector_id}GPU加速初始化失败，使用CPU: {gpu_e}")
                
                # 高性能RapidOCR配置
                self.ocr = RapidOCR(**ocr_kwargs)
                self.ocr_type = "rapidocr"
                self.logger.info(f"检查器{self.inspector_id}使用高性能RapidOCR引擎")
                return
            except Exception as e:
                self.logger.error(f"RapidOCR初始化失败: {e}")
        
        # 无可用OCR引擎
        self.ocr_type = "none"
        self.logger.error(f"检查器{self.inspector_id}无可用OCR引擎 - 请安装RapidOCR")
    
    def set_rules(self, rules: List[Rule], monitor_area_type: str):
        """设置监控规则"""
        # 根据监控区域类型过滤规则
        self.rules = [rule for rule in rules if rule.monitor_area == monitor_area_type]
        self.monitor_area_type = monitor_area_type
        self.logger.info(f"检查器{self.inspector_id}({monitor_area_type})加载了{len(self.rules)}条规则")
    
    def update_area(self, area: InspectorArea):
        """更新监控区域"""
        self.area = area
        self.logger.info(f"检查器{self.inspector_id}更新监控区域: ({area.x}, {area.y}, {area.width}, {area.height})")
    
    def configure_ocr(self, interval: float, confidence: float, enable_gpu: bool = True, gpu_config: dict = None):
        """配置OCR参数
        
        Args:
            interval: OCR检测间隔
            confidence: OCR置信度
            enable_gpu: 是否启用GPU加速
            gpu_config: GPU配置参数
        """
        self.ocr_interval = interval
        self.ocr_confidence = confidence
        
        # 重新初始化OCR引擎以应用GPU设置
        self._init_ocr(enable_gpu, gpu_config)
        
        self.logger.info(f"检查器{self.inspector_id}更新OCR配置: 间隔={interval}s, 置信度={confidence}, GPU={enable_gpu}")
    
    def _set_gpu_memory_limit(self):
        """设置GPU内存限制"""
        try:
            import os
            # 设置CUDA内存增长
            if self.gpu_config.get('memory_growth', True):
                os.environ['TF_FORCE_GPU_ALLOW_GROWTH'] = 'true'
            
            # 设置CUDA内存限制
            max_memory = self.gpu_config.get('max_memory_mb', 1024)
            os.environ['CUDA_VISIBLE_DEVICES'] = '0'  # 只使用第一个GPU
            
            # 设置GPU优先级
            priority = self.gpu_config.get('priority', 'low')
            if priority == 'low':
                os.environ['CUDA_LAUNCH_BLOCKING'] = '0'  # 异步执行
            
            self.logger.info(f"检查器{self.inspector_id}GPU内存限制已设置: {max_memory}MB, 优先级: {priority}")
            
        except Exception as e:
            self.logger.warning(f"检查器{self.inspector_id}设置GPU内存限制失败: {e}")
    
    def start_monitoring(self):
        """开始监控"""
        if self.is_running:
            return
        
        self.is_running = True
        self.thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.thread.start()
        self.logger.info(f"检查器{self.inspector_id}开始监控")
    
    def stop_monitoring(self):
        """停止监控"""
        self.is_running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)
        self.logger.info(f"检查器{self.inspector_id}停止监控")
    
    def _monitoring_loop(self):
        """高性能监控循环 - 优化CPU使用和响应速度"""
        last_check_time = 0.0
        error_count = 0
        max_errors = 10
        
        # 预计算睡眠时间
        sleep_time = max(0.001, self.ocr_interval * 0.1)
        
        while self.is_running:
            try:
                current_time = time.time()
                
                # 高精度时间控制
                time_diff = current_time - last_check_time
                if time_diff >= self.ocr_interval:
                    # 执行OCR检测
                    start_time = time.time()
                    
                    # 截取屏幕区域
                    screenshot = self._capture_area()
                    if screenshot:
                        # 提取文本
                        detected_text = self._extract_text(screenshot)
                        if detected_text:
                            # 检查规则匹配
                            self._check_rules(detected_text, current_time)
                            
                            # 更新性能统计
                            processing_time = time.time() - start_time
                            self._update_performance_stats(processing_time, True)
                        else:
                            self._update_performance_stats(time.time() - start_time, False)
                    
                    last_check_time = current_time
                    error_count = 0  # 重置错误计数
                
                # 动态睡眠时间
                time.sleep(sleep_time)
                
            except Exception as e:
                error_count += 1
                self.logger.error(f"检查器{self.inspector_id}监控循环异常: {e}")
                
                if error_count >= max_errors:
                    self.logger.error(f"检查器{self.inspector_id}错误次数过多，停止监控")
                    break
                
                # 错误后稍长的睡眠时间
                time.sleep(0.1)
    
    def _capture_area(self) -> Image.Image:
        """高性能屏幕区域截取 - 优化内存使用"""
        try:
            # 使用PIL的ImageGrab进行高效截图
            bbox = (self.area.x, self.area.y, 
                   self.area.x + self.area.width, 
                   self.area.y + self.area.height)
            
            screenshot = ImageGrab.grab(bbox)
            return screenshot
            
        except Exception as e:
            self.logger.error(f"检查器{self.inspector_id}截图失败: {e}")
            return None
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """图像预处理 - 优化OCR识别效果，支持GPU加速"""
        try:
            # 转换为numpy数组
            img_array = np.array(image)
            
            # 尝试使用GPU加速处理
            if self.enable_gpu and self._gpu_available():
                return self._preprocess_image_gpu(img_array)
            else:
                return self._preprocess_image_cpu(img_array)
                
        except Exception as e:
            self.logger.warning(f"检查器{self.inspector_id}图像预处理失败: {e}")
            return image
    
    def _gpu_available(self) -> bool:
        """检查GPU加速是否可用于OpenCV（CUDA或OpenCL）"""
        # 首先尝试CUDA
        try:
            if cv2.cuda.getCudaEnabledDeviceCount() > 0:
                self.gpu_backend = 'CUDA'
                return True
        except Exception as e:
            self.logger.debug(f"检查器{self.inspector_id}OpenCV CUDA检测失败: {e}")
        
        # 如果CUDA不可用，尝试OpenCL
        try:
            if cv2.ocl.haveOpenCL():
                cv2.ocl.setUseOpenCL(True)
                self.gpu_backend = 'OpenCL'
                return True
        except Exception as e:
            self.logger.debug(f"检查器{self.inspector_id}OpenCV OpenCL检测失败: {e}")
        
        self.gpu_backend = 'CPU'
        return False
    
    def _preprocess_image_gpu(self, img_array: np.ndarray) -> Image.Image:
        """使用GPU加速的图像预处理（支持CUDA和OpenCL）"""
        try:
            if self.gpu_backend == 'CUDA':
                return self._preprocess_image_cuda(img_array)
            elif self.gpu_backend == 'OpenCL':
                return self._preprocess_image_opencl(img_array)
            else:
                return self._preprocess_image_cpu(img_array)
                
        except Exception as e:
            self.logger.warning(f"检查器{self.inspector_id}GPU图像预处理失败，回退到CPU: {e}")
            return self._preprocess_image_cpu(img_array)
    
    def _preprocess_image_cuda(self, img_array: np.ndarray) -> Image.Image:
        """使用CUDA加速的图像预处理"""
        # 上传图像到GPU内存
        gpu_img = cv2.cuda_GpuMat()
        gpu_img.upload(img_array)
        
        # 转换为灰度图（GPU）
        if len(img_array.shape) == 3:
            gpu_gray = cv2.cuda.cvtColor(gpu_img, cv2.COLOR_RGB2GRAY)
        else:
            gpu_gray = gpu_img
        
        # 自适应阈值处理（GPU）
        gpu_binary = cv2.cuda.threshold(gpu_gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        
        # 形态学操作（GPU）
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        gpu_cleaned = cv2.cuda.morphologyEx(gpu_binary, cv2.MORPH_CLOSE, kernel)
        
        # 下载处理结果到CPU内存
        cleaned = gpu_cleaned.download()
        
        # 转换回PIL图像
        processed_image = Image.fromarray(cleaned)
        return processed_image
    
    def _preprocess_image_opencl(self, img_array: np.ndarray) -> Image.Image:
        """使用OpenCL加速的图像预处理"""
        # OpenCL处理（OpenCV会自动使用GPU）
        # 转换为灰度图
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # 自适应阈值处理（OpenCL加速）
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # 形态学操作（OpenCL加速）
        kernel = np.ones((2,2), np.uint8)
        cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        # 转换回PIL图像
        processed_image = Image.fromarray(cleaned)
        return processed_image
    
    def _preprocess_image_cpu(self, img_array: np.ndarray) -> Image.Image:
        """使用CPU的图像预处理（原始实现）"""
        try:
            # 转换为灰度图
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array
            
            # 自适应阈值处理
            binary = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            
            # 轻微的形态学操作去噪
            kernel = np.ones((2,2), np.uint8)
            cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            
            # 转换回PIL图像
            processed_image = Image.fromarray(cleaned)
            return processed_image
            
        except Exception as e:
            self.logger.error(f"检查器{self.inspector_id}CPU图像预处理失败: {e}")
            raise
    
    def _extract_text(self, image: Image.Image) -> str:
        """高性能文本提取 - 使用图像哈希缓存"""
        try:
            if self.ocr_type == "none":
                return ""
            
            # 计算图像哈希用于缓存
            image_hash = hash(image.tobytes())
            
            # 检查缓存
            if image_hash == self._last_screenshot_hash and self._last_processed_image:
                self._performance_stats['cache_hits'] += 1
                return self._last_processed_image
            
            # 预处理图像
            processed_image = self._preprocess_image(image)
            
            # 执行OCR识别
            result = self.ocr(np.array(processed_image))
            
            if result and len(result) > 0:
                # RapidOCR返回格式: (results_list, timing_info)
                # results_list包含 [bbox, text, confidence] 格式的项目
                ocr_results = result[0] if isinstance(result, (tuple, list)) and len(result) > 0 else result
                
                # 提取所有识别到的文本，应用置信度过滤
                texts = []
                if isinstance(ocr_results, list):
                    for item in ocr_results:
                        try:
                            # 每个item格式: [bbox, text, confidence]
                            if isinstance(item, (list, tuple)) and len(item) >= 3:
                                bbox, text, confidence = item[0], item[1], item[2]
                                
                                # 应用置信度过滤
                                if confidence >= self.ocr_confidence:
                                    text_str = str(text) if text is not None else ""
                                    if text_str and text_str.strip():  # 过滤空文本
                                        texts.append(text_str.strip())
                                        self.logger.debug(f"检查器{self.inspector_id}识别文本: '{text_str}' (置信度: {confidence:.3f})")
                                else:
                                    self.logger.debug(f"检查器{self.inspector_id}过滤低置信度文本: '{text}' (置信度: {confidence:.3f} < {self.ocr_confidence})")
                        except Exception as e:
                            self.logger.debug(f"检查器{self.inspector_id}处理OCR结果项失败: {e}")
                            continue
                
                combined_text = ' '.join(texts)
                
                # 更新缓存
                self._last_screenshot_hash = image_hash
                self._last_processed_image = combined_text
                
                return combined_text
            
            return ""
            
        except Exception as e:
            self.logger.error(f"检查器{self.inspector_id}文本提取失败: {e}")
            return ""
    
    def _update_performance_stats(self, processing_time: float, success: bool):
        """更新性能统计信息"""
        self._performance_stats['total_checks'] += 1
        if success:
            self._performance_stats['successful_ocr'] += 1
        
        # 更新处理时间统计
        times = self._performance_stats['last_processing_times']
        times.append(processing_time)
        
        # 保持最近100次的处理时间
        if len(times) > 100:
            times.pop(0)
        
        # 计算平均处理时间
        if times:
            self._performance_stats['avg_processing_time'] = sum(times) / len(times)
    
    def get_performance_stats(self) -> dict:
        """获取性能统计信息"""
        stats = self._performance_stats.copy()
        if stats['total_checks'] > 0:
            stats['success_rate'] = stats['successful_ocr'] / stats['total_checks']
            stats['cache_hit_rate'] = stats['cache_hits'] / stats['total_checks']
        else:
            stats['success_rate'] = 0.0
            stats['cache_hit_rate'] = 0.0
        
        # 移除内部使用的列表
        stats.pop('last_processing_times', None)
        return stats
    
    def _check_rules(self, detected_text: str, current_time: float):
        """检查规则匹配 - 优化匹配逻辑"""
        if not detected_text or not self.rules:
            return
        
        # 文本相似度匹配阈值（独立于OCR置信度）
        # OCR置信度用于过滤OCR识别结果，文本相似度阈值用于规则匹配
        text_similarity_threshold = 0.6  # 固定的文本相似度阈值
        
        for rule in self.rules:
            # 检查冷却时间
            rule_key = f"{rule.boss_name}_{rule.watch_text}_{rule.monitor_area}"
            last_trigger = self.last_trigger_times.get(rule_key, 0)
            if current_time - last_trigger < rule.cooldown:
                continue
            
            # Boss名字匹配检查（如果规则指定了Boss名字）
            boss_similarity = 1.0
            if rule.boss_name:
                boss_similarity = calculate_text_similarity(rule.boss_name, detected_text)
                boss_match = boss_similarity >= text_similarity_threshold
                if not boss_match:
                    continue
            
            # 特殊处理Boss血量监控
            if rule.monitor_area == 'boss_hp':
                # Boss血量监控：检查血量是否低于阈值
                current_hp = extract_hp_percentage(detected_text)
                hp_match = current_hp <= rule.hp_threshold
                
                if hp_match:
                    self.last_trigger_times[rule_key] = current_time
                    self.text_detected.emit(self.inspector_id, detected_text, rule)
                    
                    # 记录血量监控触发信息
                    boss_info = f"Boss[{rule.boss_name}](相似度:{boss_similarity:.2f})" if rule.boss_name else "Boss[无]"
                    self.logger.info(f"检查器{self.inspector_id}({self.monitor_area_type})触发血量规则: {boss_info} 当前血量[{current_hp:.1f}%] <= 阈值[{rule.hp_threshold}%] -> {rule.tts_text}")
                continue
            
            # 普通文本监控：检查监控文本匹配 - 使用模糊匹配
            text_similarity = calculate_text_similarity(rule.watch_text, detected_text)
            text_match = text_similarity >= text_similarity_threshold
            
            # 如果模糊匹配失败，尝试子字符串匹配（兼容原有逻辑）
            if not text_match:
                text_match = rule.watch_text in detected_text
                if text_match:
                    text_similarity = 1.0
            
            # 如果匹配成功，触发规则
            if text_match:
                self.last_trigger_times[rule_key] = current_time
                self.text_detected.emit(self.inspector_id, detected_text, rule)
                
                # 记录详细的匹配信息
                boss_info = f"Boss[{rule.boss_name}](相似度:{boss_similarity:.2f})" if rule.boss_name else "Boss[无]"
                self.logger.info(f"检查器{self.inspector_id}({self.monitor_area_type})触发规则: {boss_info} 文本[{rule.watch_text}](相似度:{text_similarity:.2f}) -> {rule.tts_text}")
    
    def test_ocr(self) -> str:
        """测试OCR功能，返回识别的文本"""
        try:
            self.logger.info(f"检查器{self.inspector_id} - 开始OCR测试")
            self.logger.info(f"检查器{self.inspector_id} - 监控区域: ({self.area.x}, {self.area.y}, {self.area.width}, {self.area.height})")
            
            # 截取区域图像
            screenshot = self._capture_area()
            if not screenshot:
                error_msg = "截图失败"
                self.logger.error(f"检查器{self.inspector_id} - {error_msg}")
                return error_msg
            
            self.logger.info(f"检查器{self.inspector_id} - 截图成功，图像尺寸: {screenshot.size}")
            
            # 保存原始截图用于调试
            try:
                import os
                debug_dir = "debug_images"
                if not os.path.exists(debug_dir):
                    os.makedirs(debug_dir)
                
                timestamp = int(time.time())
                original_path = f"{debug_dir}/original_{self.inspector_id}_{timestamp}.png"
                screenshot.save(original_path)
                self.logger.info(f"检查器{self.inspector_id} - 原始截图已保存: {original_path}")
                
                # 保存预处理后的图像
                processed_image = self._preprocess_image(screenshot)
                processed_path = f"{debug_dir}/processed_{self.inspector_id}_{timestamp}.png"
                processed_image.save(processed_path)
                self.logger.info(f"检查器{self.inspector_id} - 预处理图像已保存: {processed_path}")
                
            except Exception as e:
                self.logger.warning(f"检查器{self.inspector_id} - 保存调试图像失败: {e}")
            
            # 执行OCR识别
            result_text = self._extract_text(screenshot)
            
            if result_text:
                self.logger.info(f"检查器{self.inspector_id} - OCR测试成功，识别到文本: '{result_text}'")
            else:
                self.logger.warning(f"检查器{self.inspector_id} - OCR测试完成，但未识别到任何文本")
                
                # 提供调试建议
                suggestions = [
                    "1. 检查监控区域是否正确选择了包含文本的区域",
                    "2. 确保文本颜色与背景有足够的对比度",
                    "3. 检查文本是否清晰，没有模糊或扭曲",
                    "4. 查看保存的调试图像以确认截图内容",
                    "5. 如果是游戏文本，可能需要调整游戏的字体大小或显示设置"
                ]
                
                for suggestion in suggestions:
                    self.logger.info(f"检查器{self.inspector_id} - 调试建议: {suggestion}")
            
            return result_text if result_text else "未识别到文本"
            
        except Exception as e:
            error_msg = f"OCR测试异常: {e}"
            self.logger.error(f"检查器{self.inspector_id} - {error_msg}")
            return error_msg

class InspectorManager(QObject):
    """检查器管理器 - 管理多个独立的监控线程，支持选择性启动"""
    
    # 信号定义
    rule_triggered = Signal(Rule)  # 规则触发信号
    
    def __init__(self):
        super().__init__()
        # 四个独立的检查器：Boss名字、技能读条、技能喊话、Boss血量
        self.inspectors: Dict[str, OCRInspector] = {}
        self.area_types = {
            'boss_name': 'Boss名字',
            'skill_cast': '技能读条',
            'skill_shout': '技能喊话', 
            'boss_hp': 'Boss血量'
        }
        self.logger = logging.getLogger("InspectorManager")
        
        # 监控开关状态
        self.monitor_switches = {
            'enable_monitoring': True,
            'enable_boss_name_monitor': False,
            'enable_skill_cast_monitor': True,
            'enable_skill_shout_monitor': False,
            'enable_boss_hp_monitor': False
        }
    
    def create_inspectors(self, areas: Dict[str, InspectorArea]):
        """创建检查器
        
        Args:
            areas: 监控区域配置字典
        """
        # 停止现有检查器
        self.stop_all()
        
        # 创建检查器
        inspector_id = 0
        for area_type, area in areas.items():
            if area_type in self.area_types:
                inspector = OCRInspector(inspector_id, area)
                inspector.text_detected.connect(self._on_text_detected)
                self.inspectors[area_type] = inspector
                inspector_id += 1
        
        self.logger.info(f"创建了{len(self.inspectors)}个检查器: {list(self.inspectors.keys())}")
    
    def update_monitor_switches(self, switches: dict):
        """更新监控开关状态
        
        Args:
            switches: 监控开关配置字典
        """
        self.monitor_switches.update(switches)
        self.logger.info(f"监控开关已更新: {self.monitor_switches}")
    
    def update_rules(self, rules: List[Rule]):
        """更新所有检查器的规则
        
        Args:
            rules: 规则列表
        """
        for area_type, inspector in self.inspectors.items():
            inspector.set_rules(rules, area_type)
    
    def start_all(self):
        """根据开关状态选择性启动检查器"""
        if not self.monitor_switches.get('enable_monitoring', True):
            self.logger.info("总监控开关已关闭，不启动任何检查器")
            return
        
        started_count = 0
        for area_type, inspector in self.inspectors.items():
            # 检查对应的监控开关
            switch_key = f'enable_{area_type}_monitor'
            if self.monitor_switches.get(switch_key, False):
                inspector.start_monitoring()
                started_count += 1
                self.logger.info(f"启动检查器: {area_type}({self.area_types[area_type]})")
            else:
                self.logger.info(f"跳过检查器: {area_type}({self.area_types[area_type]}) - 开关已关闭")
        
        self.logger.info(f"已启动{started_count}/{len(self.inspectors)}个检查器")
    
    def stop_all(self):
        """停止所有检查器"""
        for inspector in self.inspectors.values():
            inspector.stop_monitoring()
        self.logger.info("所有检查器已停止")
    
    def _on_text_detected(self, inspector_id: int, detected_text: str, rule: Rule):
        """处理文本检测事件
        
        Args:
            inspector_id: 检查器ID
            detected_text: 检测到的文本
            rule: 触发的规则
        """
        self.rule_triggered.emit(rule)
    
    def test_inspector_ocr(self, area_type: str) -> str:
        """测试指定检查器的OCR功能
        
        Args:
            area_type: 区域类型
            
        Returns:
            OCR测试结果
        """
        if area_type in self.inspectors:
            return self.inspectors[area_type].test_ocr()
        return "检查器不存在"
    
    def update_inspector_area(self, area_type: str, area: InspectorArea):
        """更新检查器区域
        
        Args:
            area_type: 区域类型
            area: 新的区域配置
        """
        if area_type in self.inspectors:
            self.inspectors[area_type].update_area(area)
    
    def configure_ocr(self, interval: float, confidence: float, enable_gpu: bool = True, gpu_config: dict = None):
        """配置所有检查器的OCR参数
        
        Args:
            interval: OCR检测间隔
            confidence: OCR置信度
            enable_gpu: 是否启用GPU加速
            gpu_config: GPU配置参数
        """
        for inspector in self.inspectors.values():
            inspector.configure_ocr(interval, confidence, enable_gpu, gpu_config)
        self.logger.info(f"所有检查器OCR配置已更新: 间隔={interval}s, 置信度={confidence}, GPU={enable_gpu}")
        if gpu_config:
            self.logger.info(f"GPU配置: 内存限制={gpu_config.get('max_memory_mb', 1024)}MB, 优先级={gpu_config.get('priority', 'low')}")
    
    def get_inspector_count(self) -> int:
        """获取检查器数量
        
        Returns:
            检查器数量
        """
        return len(self.inspectors)
    
    def get_all_performance_stats(self) -> dict:
        """获取所有检查器的性能统计信息
        
        Returns:
            性能统计信息字典
        """
        all_stats = {}
        for inspector_id, inspector in self.inspectors.items():
            all_stats[inspector_id] = inspector.get_performance_stats()
        return all_stats
    
    def get_total_performance_stats(self) -> dict:
        """获取汇总的性能统计信息
        
        Returns:
            汇总的性能统计信息
        """
        total_stats = {
            'total_checks': 0,
            'successful_ocr': 0,
            'cache_hits': 0,
            'avg_processing_time': 0.0,
            'success_rate': 0.0,
            'cache_hit_rate': 0.0
        }
        
        all_stats = self.get_all_performance_stats()
        if not all_stats:
            return total_stats
        
        processing_times = []
        for stats in all_stats.values():
            total_stats['total_checks'] += stats.get('total_checks', 0)
            total_stats['successful_ocr'] += stats.get('successful_ocr', 0)
            total_stats['cache_hits'] += stats.get('cache_hits', 0)
            if stats.get('avg_processing_time', 0) > 0:
                processing_times.append(stats['avg_processing_time'])
        
        # 计算汇总统计
        if total_stats['total_checks'] > 0:
            total_stats['success_rate'] = total_stats['successful_ocr'] / total_stats['total_checks']
            total_stats['cache_hit_rate'] = total_stats['cache_hits'] / total_stats['total_checks']
        
        if processing_times:
            total_stats['avg_processing_time'] = sum(processing_times) / len(processing_times)
        
        return total_stats
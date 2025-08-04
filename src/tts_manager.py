"""TTS语音管理模块

本模块负责DBM系统的文本转语音(TTS)功能，提供高质量的中文语音播报。
主要功能包括:
- Microsoft Edge TTS引擎集成
- 音频文件智能缓存管理
- 异步语音生成和播放
- 多种中文语音支持
- 语速和音量动态调节
- 线程安全的音频播放

技术特性:
- 基于edge-tts的云端TTS服务
- pygame音频播放引擎
- 文件哈希缓存机制
- 多线程异步处理

作者: Choyeon
版本: 1.0.0
"""

import asyncio
import os
import hashlib
import logging
from pathlib import Path
from typing import Dict, Optional
import threading
from concurrent.futures import ThreadPoolExecutor

try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    print("edge-tts未安装，将使用备用TTS方案")

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    print("pygame未安装，音频播放功能受限")

from PySide6.QtCore import QObject, Signal, QThread

class TTSGenerator(QObject):
    """TTS语音生成器"""
    
    # 信号定义
    generation_progress = Signal(str, int)  # text, progress
    generation_completed = Signal(str, bool)  # text, success
    
    def __init__(self, audio_dir: str = "./audio/"):
        super().__init__()
        self.audio_dir = Path(audio_dir)
        self.audio_dir.mkdir(exist_ok=True)
        
        # TTS配置
        self.voice = "zh-CN-XiaoxiaoNeural"
        self.rate = "+0%"
        self.volume = "+0%"
        
        # 缓存已生成的音频文件
        self.audio_cache: Dict[str, str] = {}
        
        # 线程池用于异步生成
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        self.logger = logging.getLogger("TTSGenerator")
        
        # 初始化pygame mixer (在单独线程中进行，避免阻塞)
        self.pygame_initialized = False
        if PYGAME_AVAILABLE:
            self._init_pygame_async()
        
    def _init_pygame_async(self):
        """异步初始化pygame音频系统"""
        def init_pygame():
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
                self.pygame_initialized = True
                self.logger.info("Pygame音频系统初始化成功")
            except Exception as e:
                self.pygame_initialized = False
                self.logger.error(f"Pygame音频系统初始化失败: {e}")
        
        # 在单独线程中初始化pygame
        init_thread = threading.Thread(target=init_pygame, daemon=True)
        init_thread.start()
    
    def set_voice_config(self, voice: str, rate: str = "+0%", volume: str = "+0%"):
        """设置语音配置"""
        self.voice = voice
        self.rate = rate
        self.volume = volume
        self.logger.info(f"TTS配置更新: voice={voice}, rate={rate}, volume={volume}")
    
    def _get_audio_filename(self, text: str) -> str:
        """根据文本生成音频文件名"""
        # 使用文本和配置的哈希值作为文件名
        config_str = f"{text}_{self.voice}_{self.rate}_{self.volume}"
        hash_obj = hashlib.md5(config_str.encode('utf-8'))
        filename = f"tts_{hash_obj.hexdigest()[:12]}.mp3"
        return str(self.audio_dir / filename)
    
    async def _generate_audio_async(self, text: str, output_file: str) -> bool:
        """异步生成音频文件"""
        if not EDGE_TTS_AVAILABLE:
            self.logger.error("Edge TTS不可用")
            return False
        
        try:
            # 创建TTS通信对象
            communicate = edge_tts.Communicate(
                text=text,
                voice=self.voice,
                rate=self.rate,
                volume=self.volume
            )
            
            # 生成音频
            await communicate.save(output_file)
            return True
            
        except Exception as e:
            self.logger.error(f"生成音频失败: {e}")
            return False
    
    def generate_audio(self, text: str) -> str:
        """生成音频文件（同步接口）"""
        if not text.strip():
            return ""
        
        output_file = self._get_audio_filename(text)
        
        # 检查缓存
        if text in self.audio_cache and os.path.exists(self.audio_cache[text]):
            return self.audio_cache[text]
        
        # 检查文件是否已存在
        if os.path.exists(output_file):
            self.audio_cache[text] = output_file
            return output_file
        
        # 生成新音频文件
        try:
            # 在新的事件循环中运行异步函数
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            success = loop.run_until_complete(self._generate_audio_async(text, output_file))
            loop.close()
            
            if success:
                self.audio_cache[text] = output_file
                self.logger.info(f"音频生成成功: {text} -> {output_file}")
                return output_file
            else:
                self.logger.error(f"音频生成失败: {text}")
                return ""
                
        except Exception as e:
            self.logger.error(f"音频生成异常: {e}")
            return ""
    
    def generate_audio_async(self, text: str):
        """异步生成音频文件"""
        def _generate():
            self.generation_progress.emit(text, 0)
            result = self.generate_audio(text)
            success = bool(result)
            self.generation_progress.emit(text, 100)
            self.generation_completed.emit(text, success)
        
        self.executor.submit(_generate)
    
    def batch_generate(self, texts: list) -> Dict[str, str]:
        """批量生成音频文件"""
        results = {}
        total = len(texts)
        
        for i, text in enumerate(texts):
            if text.strip():
                self.generation_progress.emit(f"生成中 ({i+1}/{total})", int((i+1)/total*100))
                audio_file = self.generate_audio(text)
                if audio_file:
                    results[text] = audio_file
        
        return results
    
    def create_test_audio(self) -> str:
        """创建测试音频文件"""
        test_text = "诛仙世界DBM系统测试，语音播报功能正常"
        test_file = str(self.audio_dir / "tts_test.mp3")
        
        if os.path.exists(test_file):
            return test_file
        
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            success = loop.run_until_complete(self._generate_audio_async(test_text, test_file))
            loop.close()
            
            if success:
                self.logger.info(f"测试音频创建成功: {test_file}")
                return test_file
            else:
                self.logger.error("测试音频创建失败")
                return ""
        except Exception as e:
            self.logger.error(f"创建测试音频异常: {e}")
            return ""

class AudioPlayer(QObject):
    """音频播放器"""
    
    # 信号定义
    playback_started = Signal(str)  # filename
    playback_finished = Signal(str)  # filename
    playback_error = Signal(str, str)  # filename, error
    
    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("AudioPlayer")
        self.is_playing = False
        
        # 检查音频系统可用性
        if not PYGAME_AVAILABLE:
            self.logger.warning("Pygame不可用，音频播放功能受限")
    
    def play_audio(self, audio_file: str):
        """播放音频文件"""
        if not os.path.exists(audio_file):
            self.logger.error(f"音频文件不存在: {audio_file}")
            self.playback_error.emit(audio_file, "文件不存在")
            return
        
        if not PYGAME_AVAILABLE:
            self.logger.error("Pygame不可用，无法播放音频")
            self.playback_error.emit(audio_file, "播放器不可用")
            return
        
        try:
            # 停止当前播放
            if self.is_playing:
                pygame.mixer.music.stop()
            
            # 播放新音频
            pygame.mixer.music.load(audio_file)
            pygame.mixer.music.play()
            self.is_playing = True
            
            self.playback_started.emit(audio_file)
            self.logger.info(f"开始播放音频: {audio_file}")
            
            # 启动监控线程检查播放状态
            threading.Thread(target=self._monitor_playback, args=(audio_file,), daemon=True).start()
            
        except Exception as e:
            self.logger.error(f"播放音频失败: {e}")
            self.playback_error.emit(audio_file, str(e))
    
    def _monitor_playback(self, audio_file: str):
        """监控播放状态"""
        try:
            while pygame.mixer.music.get_busy():
                threading.Event().wait(0.1)
            
            self.is_playing = False
            self.playback_finished.emit(audio_file)
            self.logger.info(f"音频播放完成: {audio_file}")
            
        except Exception as e:
            self.logger.error(f"播放监控异常: {e}")
    
    def stop_audio(self):
        """停止播放"""
        if PYGAME_AVAILABLE and self.is_playing:
            pygame.mixer.music.stop()
            self.is_playing = False
            self.logger.info("音频播放已停止")

class TTSManager(QObject):
    """TTS管理器"""
    
    # 信号定义
    audio_generated = Signal(str, str)  # text, audio_file
    audio_played = Signal(str)  # audio_file
    generation_progress = Signal(str, int)  # text, progress
    generation_completed = Signal(str, bool)  # text, success
    batch_generation_completed = Signal(int, int)  # success_count, total_count
    
    def __init__(self, audio_dir: str = "./audio/"):
        super().__init__()
        self.generator = TTSGenerator(audio_dir)
        self.player = AudioPlayer()
        
        # 连接信号
        self.generator.generation_completed.connect(self._on_generation_completed)
        self.generator.generation_progress.connect(self.generation_progress)
        self.player.playback_started.connect(self.audio_played)
        
        self.logger = logging.getLogger("TTSManager")
    
    def set_voice_config(self, voice: str, rate: str = "+0%", volume: str = "+0%"):
        """设置语音配置"""
        self.generator.set_voice_config(voice, rate, volume)
    
    def speak(self, text: str):
        """播报文本"""
        if not text.strip():
            return
        
        # 生成音频文件
        audio_file = self.generator.generate_audio(text)
        if audio_file:
            # 播放音频
            self.player.play_audio(audio_file)
        else:
            self.logger.error(f"无法生成音频: {text}")
    
    def generate_batch_audio(self, texts: list):
        """批量生成音频"""
        def _generate():
            self.generator.batch_generate(texts)
        
        threading.Thread(target=_generate, daemon=True).start()
    
    def regenerate_all_audio(self, texts: list, force: bool = True):
        """重新生成所有音频文件
        
        Args:
            texts: 需要生成音频的文本列表
            force: 是否强制重新生成（删除现有文件）
        """
        def _regenerate():
            total = len(texts)
            success_count = 0
            
            for i, text in enumerate(texts):
                if not text.strip():
                    continue
                    
                try:
                    # 如果强制重新生成，删除现有文件
                    if force:
                        audio_file = self.generator._get_audio_filename(text)
                        if os.path.exists(audio_file):
                            os.remove(audio_file)
                            self.logger.info(f"删除旧音频文件: {audio_file}")
                    
                    # 发送进度信号
                    progress = int((i + 1) / total * 100)
                    self.generator.generation_progress.emit(f"重新生成音频 ({i+1}/{total}): {text[:20]}...", progress)
                    
                    # 生成新音频
                    audio_file = self.generator.generate_audio(text)
                    if audio_file:
                        success_count += 1
                        self.logger.info(f"成功重新生成音频: {text[:30]}...")
                        # 发射单个文件生成完成信号
                        self.generation_completed.emit(text, True)
                    else:
                        self.logger.error(f"重新生成音频失败: {text[:30]}...")
                        # 发射单个文件生成失败信号
                        self.generation_completed.emit(text, False)
                        
                except Exception as e:
                    self.logger.error(f"重新生成音频异常: {text[:30]}... - {e}")
                    # 发射单个文件生成异常信号
                    self.generation_completed.emit(text, False)
            
            # 完成信号
            self.batch_generation_completed.emit(success_count, total)
            self.generation_completed.emit(f"批量重新生成完成: {success_count}/{total}", success_count > 0)
            self.logger.info(f"批量重新生成完成: 成功 {success_count}/{total}")
        
        threading.Thread(target=_regenerate, daemon=True).start()
    
    def create_test_audio(self) -> str:
        """创建测试音频"""
        return self.generator.create_test_audio()
    
    def play_test_audio(self):
        """播放测试音频"""
        test_file = self.create_test_audio()
        if test_file:
            self.player.play_audio(test_file)
    
    def _on_generation_completed(self, text: str, success: bool):
        """音频生成完成回调"""
        if success:
            audio_file = self.generator.audio_cache.get(text, "")
            self.audio_generated.emit(text, audio_file)
    
    def stop_playback(self):
        """停止播放"""
        self.player.stop_audio()
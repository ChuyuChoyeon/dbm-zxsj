"""
诛仙世界DBM智能监控系统
主程序入口

功能:
- 智能OCR文本识别监控
- Edge TTS语音播报
- 屏幕闪烁特效提示
- 现代化图形界面

作者: Choyeon
版本: 1.0.0
"""

import sys
import os
import logging
from pathlib import Path

# 添加src目录到Python路径
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt, QTimer

def create_animated_splash_screen():
    """创建动画启动画面"""
    try:
        # 尝试多种导入方式以确保编译后正常工作
        try:
            from src.animated_splash import AnimatedSplashScreen
        except ImportError:
            import src.animated_splash
            AnimatedSplashScreen = src.animated_splash.AnimatedSplashScreen
        return AnimatedSplashScreen(500, 350)
    except ImportError:
        # 如果导入失败，返回None，后续会跳过启动画面
        return None

def check_dependencies():
    """
    检查系统依赖项
    
    检查必需和可选依赖包的安装状态，确保程序能够正常运行。
    必需依赖缺失时会阻止程序启动，可选依赖缺失时仅发出警告。
    
    Returns:
        tuple: (是否通过检查, 检查结果消息)
            - bool: True表示所有必需依赖都已安装
            - str: 检查结果的详细信息
    """
    missing_deps = []
    
    # 检查GUI框架依赖
    try:
        import PySide6
    except ImportError:
        missing_deps.append("PySide6")
    
    # 检查图像处理依赖
    try:
        import PIL
    except ImportError:
        missing_deps.append("Pillow")
    
    # 检查数值计算依赖
    try:
        import numpy
    except ImportError:
        missing_deps.append("numpy")
    
    # 检查可选功能依赖
    optional_missing = []
    
    # OCR文字识别功能
    try:
        import paddleocr
    except ImportError:
        optional_missing.append("paddleocr")
    
    # TTS语音播报功能
    try:
        import edge_tts
    except ImportError:
        optional_missing.append("edge-tts")
    
    # 音频播放功能
    try:
        import pygame
    except ImportError:
        optional_missing.append("pygame")
    
    # 检查结果处理
    if missing_deps:
        return False, f"缺少必需依赖: {', '.join(missing_deps)}"
    
    if optional_missing:
        print(f"警告: 缺少可选依赖: {', '.join(optional_missing)}")
        print("某些功能可能受限，建议安装完整依赖")
    
    return True, "依赖检查通过"

def setup_environment():
    """
    设置程序运行环境
    
    初始化程序运行所需的目录结构、环境变量和日志配置。
    确保程序在各种环境下都能正常运行。
    
    功能包括:
    - 创建必要的目录结构
    - 配置Qt应用程序环境变量
    - 初始化日志系统
    """
    # 创建程序运行所需的目录结构
    required_directories = ["config", "audio", "logs"]
    for directory in required_directories:
        dir_path = Path(directory)
        dir_path.mkdir(exist_ok=True)
        print(f"确保目录存在: {dir_path.absolute()}")
    
    # 配置Qt应用程序环境变量
    # 启用自动DPI缩放以适应高分辨率显示器
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    
    # 初始化日志系统
    # 配置统一的日志格式和输出方式
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)  # 输出到控制台
        ]
    )
    
    print("环境初始化完成")

# 全局启动画面引用
_global_splash = None

def get_global_splash():
    """获取全局启动画面引用"""
    return _global_splash

def clear_global_splash():
    """清理全局启动画面引用"""
    global _global_splash
    if _global_splash:
        try:
            if hasattr(_global_splash, 'close_immediately'):
                _global_splash.close_immediately()
            else:
                _global_splash.close()
                _global_splash.deleteLater()
        except Exception as e:
            print(f"清理启动画面时出错: {e}")
        finally:
            _global_splash = None

def main():
    """主函数"""
    global _global_splash
    
    # 设置环境
    setup_environment()
    
    # 检查依赖
    deps_ok, deps_msg = check_dependencies()
    if not deps_ok:
        print(f"依赖检查失败: {deps_msg}")
        return
    
    # 创建Qt应用程序
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    
    # 设置应用程序属性
    app.setApplicationName("DBM助手")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("DBM Team")
    
    # 创建启动画面
    try:
        splash = create_animated_splash_screen()
        _global_splash = splash  # 保存全局引用
        if splash:
            splash.show()
            app.processEvents()
    except Exception as e:
        print(f"创建启动画面失败: {e}")
        splash = None
        _global_splash = None
    
    # 创建启动管理器
    try:
        from src.startup_manager import StartupManager
        startup_manager = StartupManager()
        
        # 定义启动任务
        def init_basic_managers():
            """初始化基础管理器"""
            pass  # 基础管理器已在环境设置中初始化
            
        def import_main_window():
            """导入主窗口模块"""
            try:
                from src.main_window import MainWindow
                startup_manager._MainWindow = MainWindow
            except ImportError:
                import src.main_window
                startup_manager._MainWindow = src.main_window.MainWindow
                
        def create_main_window():
            """创建主窗口实例"""
            MainWindow = startup_manager._MainWindow
            main_window = MainWindow()
            startup_manager.set_main_window(main_window)
            
        def setup_window_properties():
            """设置窗口属性"""
            main_window = startup_manager.get_main_window()
            if main_window:
                main_window.resize(1280, 1230)
                # 移除最小尺寸限制，允许用户自由调整窗口大小
                # main_window.setMinimumSize(1280, 1230)
                
        def finalize_startup():
            """完成启动"""
            main_window = startup_manager.get_main_window()
            if main_window:
                # 居中显示主窗口
                screen = app.primaryScreen().geometry()
                window_rect = main_window.geometry()
                x = (screen.width() - window_rect.width()) // 2
                y = (screen.height() - window_rect.height()) // 2
                main_window.move(x, y)
                
                main_window.show()
                main_window.raise_()
                main_window.activateWindow()
        
        # 添加启动任务
        startup_manager.add_task("初始化基础管理器", init_basic_managers, weight=10)
        startup_manager.add_task("导入主窗口模块", import_main_window, weight=20)
        startup_manager.add_task("创建主窗口实例", create_main_window, weight=40)
        startup_manager.add_task("设置窗口属性", setup_window_properties, weight=10)
        startup_manager.add_task("完成启动", finalize_startup, weight=20)
        
        # 连接信号
        def on_progress_updated(progress, status_text):
            if splash:
                splash.set_progress(progress, status_text)
                
        def on_startup_completed(success, error_msg):
            if success:
                print("启动完成")
                if error_msg:
                    print(f"警告: {error_msg}")
            else:
                print(f"启动失败: {error_msg}")
                QMessageBox.critical(None, "启动错误", f"启动失败: {error_msg}")
                app.quit()
                return
                
            # 立即关闭启动画面，避免滞留
            def close_splash():
                if splash:
                    try:
                        if hasattr(splash, 'close_immediately'):
                            splash.close_immediately()
                        elif hasattr(splash, 'close_with_fade'):
                            splash.close_with_fade()
                        else:
                            splash.close()
                            splash.deleteLater()
                    except Exception as e:
                        print(f"关闭启动画面时出错: {e}")
                        
            # 立即关闭，不延迟
            close_splash()
        
        startup_manager.progress_updated.connect(on_progress_updated)
        startup_manager.startup_completed.connect(on_startup_completed)
        
        # 开始启动流程
        QTimer.singleShot(100, lambda: startup_manager.start_startup(app))
        
    except Exception as e:
        print(f"启动管理器初始化失败: {e}")
        if splash:
            splash.close()
        QMessageBox.critical(None, "启动错误", f"启动管理器初始化失败: {e}")
        return
    
    # 运行应用程序
    try:
        sys.exit(app.exec())
    except KeyboardInterrupt:
        print("\n用户中断程序")
        main_window = startup_manager.get_main_window() if 'startup_manager' in locals() else None
        if main_window:
            main_window.close()
        app.quit()

if __name__ == "__main__":
    import traceback
    try:
        main()
    except Exception:
        print("[致命错误] 程序发生未捕获异常:")
        traceback.print_exc()
        sys.exit(1)
#!/usr/bin/env python3
"""DBM-ZXSJ 构建脚本

本脚本用于构建DBM智能监控系统的可执行文件。
支持使用Nuitka进行Python到可执行文件的编译。

使用方法:
    python build.py

作者: Choyeon
版本: 1.0.0
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def check_nuitka():
    """检查Nuitka是否已安装"""
    try:
        result = subprocess.run([sys.executable, "-m", "nuitka", "--version"], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✓ Nuitka已安装: {result.stdout.strip()}")
            return True
        else:
            print("✗ Nuitka未正确安装")
            return False
    except Exception as e:
        print(f"✗ 检查Nuitka时出错: {e}")
        return False


def install_nuitka():
    """安装Nuitka"""
    print("正在安装Nuitka...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "nuitka"], check=True)
        print("✓ Nuitka安装成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Nuitka安装失败: {e}")
        return False


def clean_build():
    """清理构建目录"""
    build_dirs = ["build", "dist", "main.dist", "main.build"]
    for dir_name in build_dirs:
        if os.path.exists(dir_name):
            print(f"清理目录: {dir_name}")
            shutil.rmtree(dir_name)


def copy_resources():
    """复制资源文件到构建目录"""
    dist_dir = Path("dist/main.dist")
    if not dist_dir.exists():
        print("✗ 构建目录不存在，请先运行构建")
        return False
    
    # 复制配置文件
    config_src = Path("config")
    config_dst = dist_dir / "config"
    if config_src.exists():
        shutil.copytree(config_src, config_dst, dirs_exist_ok=True)
        print("✓ 配置文件已复制")
    
    # 复制音频文件
    audio_src = Path("audio")
    audio_dst = dist_dir / "audio"
    if audio_src.exists():
        shutil.copytree(audio_src, audio_dst, dirs_exist_ok=True)
        print("✓ 音频文件已复制")
    
    # 创建日志和调试目录
    (dist_dir / "logs").mkdir(exist_ok=True)
    (dist_dir / "debug_images").mkdir(exist_ok=True)
    print("✓ 目录结构已创建")
    
    return True


def build_executable():
    """构建可执行文件"""
    print("开始构建可执行文件...")
    
    # Nuitka构建命令
    cmd = [
        sys.executable, "-m", "nuitka",
        "--standalone",
        "--onefile",
        "--output-filename=DBM-ZXSJ.exe",
        "--output-dir=dist",
        "--enable-plugin=pyside6",
        "--windows-console-mode=disable",
        "--windows-icon-from-ico=icon.svg",  # 如果有ICO文件的话
        "--include-data-dir=config=config",
        "--include-data-dir=audio=audio",
        "--follow-imports",
        "--assume-yes-for-downloads",
        "main.py"
    ]
    
    try:
        print("执行构建命令...")
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✓ 构建成功完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ 构建失败: {e}")
        print(f"错误输出: {e.stderr}")
        return False


def main():
    """主函数"""
    print("=== DBM-ZXSJ 构建脚本 ===")
    print()
    
    # 检查当前目录
    if not os.path.exists("main.py"):
        print("✗ 未找到main.py文件，请在项目根目录运行此脚本")
        sys.exit(1)
    
    # 检查Nuitka
    if not check_nuitka():
        print("正在安装Nuitka...")
        if not install_nuitka():
            print("✗ 无法安装Nuitka，构建失败")
            sys.exit(1)
    
    # 清理旧的构建文件
    print("\n清理构建目录...")
    clean_build()
    
    # 构建可执行文件
    print("\n开始构建...")
    if not build_executable():
        print("✗ 构建失败")
        sys.exit(1)
    
    # 复制资源文件
    print("\n复制资源文件...")
    if not copy_resources():
        print("⚠ 资源文件复制失败，但构建已完成")
    
    print("\n=== 构建完成 ===")
    print("可执行文件位置: dist/DBM-ZXSJ.exe")
    print("\n使用说明:")
    print("1. 将dist目录中的所有文件复制到目标位置")
    print("2. 运行DBM-ZXSJ.exe启动程序")
    print("3. 首次运行时请配置监控区域和副本规则")


if __name__ == "__main__":
    main()
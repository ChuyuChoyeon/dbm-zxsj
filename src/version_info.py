# -*- coding: utf-8 -*-
"""
版本信息模块

包含应用程序的版本信息、构建信息和元数据。
"""

from datetime import datetime
from typing import Dict, Any

# 版本信息
VERSION = "1.2.0"
VERSION_MAJOR = 1
VERSION_MINOR = 2
VERSION_PATCH = 0
VERSION_BUILD = "20250104"

# 应用信息
APP_NAME = "DBM智能监控系统"
APP_DISPLAY_NAME = "诛仙世界副本监控助手"
APP_DESCRIPTION = "智能化的诛仙世界副本监控解决方案"
APP_AUTHOR = "Choyeon"
APP_COPYRIGHT = "Copyright © 2025 Choyeon. All rights reserved."
APP_LICENSE = "MIT License"

# 构建信息
BUILD_DATE = "2025-01-04"
BUILD_TIME = "12:00:00"
BUILD_TIMESTAMP = datetime(2025, 1, 4, 12, 0, 0)

# 支持信息
SUPPORT_EMAIL = "choyeon@example.com"
SUPPORT_QQ_GROUP = "123456789"
GITHUB_URL = "https://github.com/choyeon/dbm-zxsj"
DOCS_URL = "https://github.com/choyeon/dbm-zxsj/wiki"
ISSUES_URL = "https://github.com/choyeon/dbm-zxsj/issues"

# 系统要求
MIN_PYTHON_VERSION = "3.8"
RECOMMENDED_PYTHON_VERSION = "3.11"
SUPPORTED_OS = ["Windows 10", "Windows 11"]
MIN_MEMORY_MB = 2048
RECOMMENDED_MEMORY_MB = 4096

# 功能特性
FEATURES = [
    "🎯 智能OCR文字识别，支持GPU加速",
    "🔊 TTS语音播报，多种音色可选",
    "⚡ 屏幕闪烁提醒，自定义效果",
    "📊 实时GPU性能监控",
    "🎮 多副本规则管理",
    "⚙️ 灵活的配置系统",
    "📝 详细的运行日志",
    "🎨 现代化Fluent Design界面",
    "🚀 高性能多线程架构",
    "💾 配置导入导出功能"
]

# 依赖库信息
DEPENDENCIES = {
    "PySide6": "6.6.0+",
    "qfluentwidgets": "1.4.0+",
    "opencv-python": "4.8.0+",
    "paddleocr": "2.7.0+",
    "edge-tts": "6.1.0+",
    "pygame": "2.5.0+",
    "Pillow": "10.0.0+",
    "numpy": "1.24.0+",
    "psutil": "5.9.0+"
}

# 更新日志
CHANGELOG = {
    "1.2.0": {
        "date": "2025-01-04",
        "changes": [
            "新增关于页面，显示详细的应用信息",
            "新增高级设置页面，提供更多配置选项",
            "优化设置页面布局和分类",
            "改进TTS重新生成功能，添加进度显示",
            "修复配置管理器的异常处理",
            "优化GPU监控性能",
            "改进错误处理和日志记录",
            "提升界面响应速度",
            "增强系统稳定性"
        ]
    },
    "1.1.0": {
        "date": "2024-12-15",
        "changes": [
            "新增GPU性能监控功能",
            "优化OCR识别准确率",
            "改进TTS语音质量",
            "修复内存泄漏问题",
            "优化界面布局"
        ]
    },
    "1.0.0": {
        "date": "2024-11-01",
        "changes": [
            "首次发布",
            "基础OCR识别功能",
            "TTS语音播报",
            "屏幕闪烁提醒",
            "规则管理系统",
            "配置管理功能"
        ]
    }
}

def get_version_string() -> str:
    """获取版本字符串"""
    return f"v{VERSION}"

def get_full_version_string() -> str:
    """获取完整版本字符串"""
    return f"{APP_NAME} v{VERSION} (Build {VERSION_BUILD})"

def get_version_info() -> Dict[str, Any]:
    """获取版本信息字典"""
    return {
        "version": VERSION,
        "version_major": VERSION_MAJOR,
        "version_minor": VERSION_MINOR,
        "version_patch": VERSION_PATCH,
        "version_build": VERSION_BUILD,
        "app_name": APP_NAME,
        "app_display_name": APP_DISPLAY_NAME,
        "app_description": APP_DESCRIPTION,
        "app_author": APP_AUTHOR,
        "app_copyright": APP_COPYRIGHT,
        "app_license": APP_LICENSE,
        "build_date": BUILD_DATE,
        "build_time": BUILD_TIME,
        "build_timestamp": BUILD_TIMESTAMP,
        "support_email": SUPPORT_EMAIL,
        "support_qq_group": SUPPORT_QQ_GROUP,
        "github_url": GITHUB_URL,
        "docs_url": DOCS_URL,
        "issues_url": ISSUES_URL,
        "features": FEATURES,
        "dependencies": DEPENDENCIES,
        "changelog": CHANGELOG
    }

def get_system_requirements() -> Dict[str, Any]:
    """获取系统要求信息"""
    return {
        "min_python_version": MIN_PYTHON_VERSION,
        "recommended_python_version": RECOMMENDED_PYTHON_VERSION,
        "supported_os": SUPPORTED_OS,
        "min_memory_mb": MIN_MEMORY_MB,
        "recommended_memory_mb": RECOMMENDED_MEMORY_MB
    }

def check_python_version() -> bool:
    """检查Python版本是否满足要求"""
    import sys
    current_version = sys.version_info
    min_version = tuple(map(int, MIN_PYTHON_VERSION.split('.')))
    return current_version >= min_version

def get_latest_changelog() -> Dict[str, Any]:
    """获取最新版本的更新日志"""
    return CHANGELOG.get(VERSION, {})
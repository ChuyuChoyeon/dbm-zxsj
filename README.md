# 诛仙世界DBM智能监控系统

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![PySide6](https://img.shields.io/badge/PySide6-6.0+-green.svg)](https://pypi.org/project/PySide6/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

一个专为诛仙世界游戏设计的智能监控系统，通过先进的OCR文本识别、TTS语音播报和屏幕闪烁特效，为玩家提供实时的副本战斗辅助。

## 🌟 项目亮点

- 🎯 **精准监控**: 三区域同时监控，毫秒级响应
- 🧠 **智能识别**: 基于PaddleOCR的高精度中文文本识别
- 🔊 **语音提醒**: Microsoft Edge TTS引擎，自然流畅的中文播报
- ✨ **视觉反馈**: 非侵入式屏幕闪烁提示
- 🎨 **现代界面**: Fluent Design风格，用户体验优秀
- 📦 **便携部署**: 支持一键打包，无需Python环境

## 功能特性

### 🔍 智能监控
- **三区域监控**: 支持同时监控3个屏幕区域（Boss血量、技能读条、技能喊话）
- **实时OCR识别**: 使用PaddleOCR进行高精度中文文本识别
- **规则匹配**: 支持自定义监控规则，精确匹配关键文本

### 🔊 语音播报
- **Edge TTS**: 使用微软Edge TTS引擎，支持多种中文语音
- **智能缓存**: 自动生成和缓存音频文件，提高响应速度
- **可配置**: 支持调节语速、音量和选择不同讲述人

### ✨ 视觉提示
- **屏幕闪烁**: 在屏幕边缘显示红色闪烁提示
- **非侵入式**: 闪烁区域不超过1厘米，不影响游戏视野
- **可配置**: 支持调节闪烁强度、持续时间和位置

### 🎮 现代界面
- **Fluent Design**: 采用现代化设计风格
- **标签页布局**: 主页面、规则管理、配置、日志四大模块
- **实时反馈**: 提供详细的状态信息和日志记录

## 系统要求

- **操作系统**: Windows 10/11
- **Python**: 3.8+
- **内存**: 建议4GB以上
- **显卡**: 支持硬件加速的显卡（可选）

## 📦 安装指南

### 🚀 直接运行（推荐开发者）

1. **安装Python和uv**
   ```bash
   # 安装Python 3.8+
   # 从 https://python.org 下载并安装
   
   # 安装uv包管理器
   pip install uv
   ```

2. **获取项目**
   ```bash
   git clone <repository-url>
   cd dbm-zxsj
   ```

3. **安装依赖**
   ```bash
   # 创建虚拟环境并安装依赖
   uv sync
   
   # 安装可选依赖（根据需要）
   uv add --group dev      # 开发工具
   uv add --group gpu      # GPU加速
   uv add --group ocr-advanced  # 高级OCR引擎
   ```

4. **运行程序**
   ```bash
   # 使用uv运行
   uv run python main.py
   
   # 或者激活虚拟环境后运行
   .venv\Scripts\activate  # Windows
   python main.py
   ```

### 📦 使用预编译版本（推荐普通用户）

1. **下载预编译版本**
   - 从Releases页面下载最新版本的压缩包
   - 解压到任意目录

2. **运行程序**
   - 双击`DBM-ZXSJ.exe`启动程序
   - 首次运行会自动创建配置文件

### 🔨 自行构建

如果您想自行构建可执行文件：

```bash
# 安装构建依赖
uv add --group dev

# 运行构建脚本
python build.py

# 构建完成后，可执行文件位于 dist/DBM-ZXSJ.exe
```

> 💡 **提示**: 预编译版本无需安装Python环境，开箱即用

## 使用指南

### 首次使用

1. **启动程序**: 运行`python main.py`
2. **配置区域**: 在配置页面设置三个监控区域的坐标
3. **创建副本**: 在规则管理页面创建新的副本配置
4. **添加规则**: 为每个检查器添加监控规则
5. **开始监控**: 在主页面选择副本并开始监控

### 主要功能

#### 主页面
- **副本选择**: 从下拉菜单选择要监控的副本
- **监控控制**: 开始/停止监控功能
- **功能测试**: 测试TTS、OCR和闪烁功能
- **实时信息**: 查看当前监控状态和触发信息

#### 规则管理
- **新建副本**: 创建新的副本配置（名称+难度）
- **规则编辑**: 为每个检查器添加监控规则
- **导入导出**: 支持副本配置的导入导出

#### 配置页面
- **区域设置**: 配置三个检查器的监控区域
- **TTS设置**: 调节语音播报参数
- **闪烁设置**: 配置屏幕闪烁效果

#### 日志页面
- **实时日志**: 查看系统运行日志
- **日志筛选**: 按级别筛选日志信息

### 规则配置示例

```json
{
  "dungeon": "邪宗天罚",
  "difficulty": "普通",
  "rules": [
    {
      "inspector_id": 1,
      "watch_text": "寒冰护盾",
      "tts_text": "注意冰盾技能",
      "flash": true,
      "cooldown": 3.0
    },
    {
      "inspector_id": 2,
      "watch_text": "阳炎烈火",
      "tts_text": "远离boss",
      "flash": false,
      "cooldown": 3.0
    }
  ]
}
```

## 目录结构

```
dbm-zxsj/
├── main.py                 # 主程序入口
├── pyproject.toml          # 项目配置文件
├── README.md               # 项目说明文档
├── src/                    # 源代码目录
│   ├── __init__.py
│   ├── config_manager.py   # 配置管理模块
│   ├── ocr_inspector.py    # OCR检查器模块
│   ├── tts_manager.py      # TTS语音管理模块
│   ├── flash_effect.py     # 屏幕闪烁特效模块
│   ├── logger_manager.py   # 日志管理模块
│   ├── area_selector.py    # 区域选择器模块
│   └── main_window.py      # 主界面模块
├── config/                 # 配置文件目录
│   ├── dungeons.json       # 副本配置文件
│   └── system.json         # 系统配置文件
├── audio/                  # 音频文件目录
└── logs/                   # 日志文件目录
```

## 技术架构

### 核心组件

1. **ConfigManager**: 配置管理器，负责副本规则和系统设置的存储
2. **OCRInspector**: OCR检查器，负责屏幕区域监控和文本识别
3. **TTSManager**: TTS管理器，负责语音生成和播放
4. **FlashEffect**: 闪烁特效管理器，负责屏幕提示效果
5. **LoggerManager**: 日志管理器，负责日志记录和显示

### 技术栈

- **GUI框架**: PySide6 (Qt6)
- **OCR引擎**: PaddleOCR
- **TTS引擎**: Microsoft Edge TTS
- **图像处理**: PIL (Pillow)
- **音频播放**: Pygame
- **数据处理**: NumPy

## 常见问题

### Q: OCR识别不准确怎么办？
A: 
1. 确保监控区域设置正确
2. 检查游戏字体大小和清晰度
3. 尝试调整监控区域大小
4. 确保PaddleOCR正确安装

### Q: TTS播报没有声音？
A:
1. 检查系统音量设置
2. 确保edge-tts和pygame正确安装
3. 测试TTS功能是否正常
4. 检查音频文件是否生成

### Q: 屏幕闪烁看不到？
A:
1. 检查闪烁设置中的透明度
2. 确保闪烁功能已启用
3. 尝试调整闪烁宽度和颜色
4. 检查是否被其他窗口遮挡

### Q: 程序启动失败？
A:
1. 检查Python版本是否为3.8+
2. 确保所有依赖都已正确安装
3. 查看错误日志获取详细信息
4. 尝试重新安装依赖包

## 开发计划

- [ ] 规则管理页面完整实现
- [ ] 配置页面图形化界面
- [ ] 支持更多OCR引擎
- [ ] 添加快捷键支持
- [ ] 支持多显示器
- [ ] 云端规则分享

## 贡献指南

欢迎提交Issue和Pull Request来改进项目。

## 许可证

本项目采用MIT许可证。

## 联系方式

如有问题或建议，请通过以下方式联系：

- 提交Issue: [GitHub Issues]()
- 邮箱: choyeon@foxmail.com

---

**注意**: 本工具仅用于辅助游戏体验，请遵守游戏相关规定，合理使用。
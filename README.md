<div align="center">

# 🎨 函本 ICO 转换绿色版 (PNG2ICO GUI)

**一款轻量、免安装、高分屏锐利渲染的 Windows 桌面图标制作与提取工具**

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pillow](https://img.shields.io/badge/Pillow-Image%20Processing-blue)](https://python-pillow.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D6?logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Packager](https://img.shields.io/badge/Build-Nuitka%20Onefile-green)](https://nuitka.net/)

</div>

---

## 📖 项目简介

**函本 ICO 转换绿色版** 是一个基于 Python `tkinter` + `Pillow` + Win32 原生 API 打造的便携式桌面图标工具。  
无需安装复杂环境或大型图像软件，支持从本地图片、剪贴板截图乃至现有 `.exe` / `.dll` 程序中一键获取图像，并自动封装为包含全套标准分辨率的 Windows `.ico` 图标文件。

---

## ✨ 核心功能

- **多源图像导入**
  - **本地文件导入**：支持 `PNG`、`JPG` / `JPEG`、`WebP`、`BMP` 以及现有 `ICO` 文件，导入后统一转换为 `RGBA` 32 位透明通道处理。
  - **剪贴板一键粘贴 (`Ctrl+V`)**：支持直接读取微信/QQ/系统截图后的剪贴板位图，也兼容在资源管理器中复制图片文件（`Ctrl+C`）后直接粘贴加载。
  - **EXE / DLL 图标提取**：调用 Windows 原生 `user32.PrivateExtractIconsW` 与 `gdi32.GetDIBits` 接口，直接解析 PE 文件中最高 `256×256` 的 32 位带透明通道图标（已完整声明 64 位 `ctypes` 指针签名，避免句柄溢出）。
- **标准全尺寸自动封装**
  - 导出时自动采用 `Image.Resampling.LANCZOS` 高质量抗锯齿重采样，一次封装 6 级常用 Windows 图标尺寸：
    - `256×256`（高分屏 / 资源管理器超大图标）
    - `128×128`
    - `64×64`
    - `48×48`（桌面与大图标视图）
    - `32×32`（标准桌面图标）
    - `16×16`（任务栏 / 窗口标题栏 / Favicon）
- **文件夹批量转换**
  - 支持一次性多选多张静态图像（`PNG`/`JPG`/`JPEG`/`WebP`/`BMP`），自动按原文件名批量输出为全尺寸 `.ico` 至指定目录，并在完成后弹出处理统计报告。
- **双栏实时透明通道预览**
  - 左侧展示原始输入图像与原始分辨率，右侧实时展示 `256×256` 主图层重采样渲染结果，并附青色边界框线。
  - 内置 4 倍超采样抗锯齿圆角遮罩的暗色透明棋盘格底纹，方便检查透明边缘。
- **现代化无边框圆角 UI & 高分屏适配**
  - 深邃蓝灰主题（`#161E29` / `#222D3C`）配合钴蓝主按钮（`#3B6FF6`）与青色霓虹高光点缀（`#38E8FF`）。
  - 无边框圆角窗口，支持按住标题栏任意位置拖拽移动、任务栏图标正常显示（`WS_EX_APPWINDOW`）与最小化/关闭控制。
  - 启动前自动调用 `SetProcessDpiAwareness(1)` 开启 Windows 高 DPI 感知，所有布局与圆角坐标按系统缩放倍率动态换算，在 125% / 150% / 200% 缩放屏下文字与边缘依然清晰锐利。
- **内置「更多工具」联系与支持弹窗**
  - 点击右上角 `✦ 更多工具` 可查看技术支持信息，支持一键复制微信号、邮箱（按钮内即时状态反馈，无弹窗焦点死锁）及点击直达官网合集。

---

## 🛠️ 技术栈

| 模块 | 实现方案 | 用途说明 |
| :--- | :--- | :--- |
| **开发语言** | Python 3.8+ | 主程序逻辑 |
| **GUI 框架** | `tkinter` (Canvas 自绘) | 无边框圆角窗口、自定义按钮与双栏预览布局 |
| **图像处理** | `Pillow (PIL)` | 图像解码、剪贴板读取、超采样圆角棋盘格、LANCZOS 缩放与多尺寸 ICO 导出 |
| **系统接口** | `ctypes` / `wintypes` | 高 DPI 感知、任务栏样式修正、64 位 EXE/DLL 图标提取 |
| **网页跳转** | `webbrowser` | 在「更多工具」弹窗中唤起默认浏览器访问链接 |
| **打包工具** | Nuitka | C 后端静态编译为无控制台单文件 `PNG2ICO.exe` |

---

## 🚀 运行与使用

### 1. 源码直接运行或下载单exe文件直接运行

**安装依赖：**
```bash
pip install Pillow

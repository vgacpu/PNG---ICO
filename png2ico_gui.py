import ctypes
from ctypes import wintypes
import os
import struct
import tkinter as tk
from tkinter import filedialog, messagebox
import webbrowser
from PIL import Image, ImageDraw, ImageGrab, ImageTk


def _enable_high_dpi():
    """在创建 Tk 实例前开启 Windows 高 DPI 感知，彻底消除高分屏字体拉伸模糊"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class PngToIcoApp:

    def __init__(self, root):
        self.root = root
        self.transparent_key = "#010203"

        # 计算当前屏幕 DPI 缩放比例（96 DPI 为 1.0）
        self.dpi_scale = self.root.winfo_fpixels("1i") / 96.0
        if self.dpi_scale < 1.0:
            self.dpi_scale = 1.0

        self.win_w = self.s(840)
        self.win_h = self.s(516)  # 收紧底部多余留白，使上下边距对称平衡

        self.root.title("函本ICO转换绿色版")
        self.root.overrideredirect(True)
        self.root.configure(bg=self.transparent_key)
        self.root.wm_attributes("-transparentcolor", self.transparent_key)

        # 居中显示窗口
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        pos_x = (screen_w - self.win_w) // 2
        pos_y = (screen_h - self.win_h) // 2
        self.root.geometry(f"{self.win_w}x{self.win_h}+{pos_x}+{pos_y}")

        # 深色现代 UI 调色板
        self.colors = {
            "bg_main": "#161E29",            # 深邃蓝灰主背景
            "bg_card": "#222D3C",            # 预览卡片底色
            "bg_canvas": "#1B2432",          # 预览画布底色
            "border": "#314155",             # 细边框与分隔线
            "text_primary": "#F0F4F8",       # 主标题高亮白
            "text_secondary": "#8E9BAE",     # 次要说明文字灰蓝
            "btn_default": "#DCE3EC",        # 浅灰白辅助按钮
            "btn_default_hover": "#FFFFFF",
            "btn_default_fg": "#18202C",
            "btn_active": "#3B6FF6",         # 钴蓝主操作按钮
            "btn_active_hover": "#5282FF",
            "btn_disabled": "#2A3648",       # 禁用态深灰蓝
            "btn_disabled_fg": "#5A6B82",
            "accent_cyan": "#38E8FF",        # 青色霓虹高光点缀
            "close_hover": "#C43838",
        }

        self.current_img = None
        self.source_name = "icon"
        self.input_photo = None
        self.output_photo = None
        self._drag_x = 0
        self._drag_y = 0
        self._more_dlg = None

        # 默认标准全尺寸组
        self.icon_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]

        # 按当前 DPI 缩放生成高清圆角棋盘格底图
        self.checker_w = self.s(346)
        self.checker_h = self.s(236)
        self.checker_photo = self._create_rounded_checkerboard(
            self.checker_w, self.checker_h, radius=self.s(10), cell=self.s(12)
        )

        self._build_ui()
        self._setup_taskbar_icon()

        self.root.bind("<Control-v>", lambda e: self.paste_from_clipboard())
        self.root.bind("<Control-V>", lambda e: self.paste_from_clipboard())

    def s(self, val):
        """将逻辑像素按系统 DPI 缩放转换为真实物理像素"""
        return max(1, int(round(val * self.dpi_scale)))

    def _setup_taskbar_icon(self):
        self.root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        GWL_EXSTYLE = -20
        WS_EX_APPWINDOW = 0x00040000
        WS_EX_TOOLWINDOW = 0x00000080
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        self.root.withdraw()
        self.root.after(10, self.root.deiconify)

    def _draw_round_rect(self, canvas, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]
        return canvas.create_polygon(points, smooth=True, **kwargs)

    def _create_rounded_checkerboard(self, width, height, radius=10, cell=12):
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        c1 = (26, 34, 46, 255)   # #1A222E
        c2 = (33, 43, 58, 255)   # #212B3A
        for y in range(0, height, cell):
            for x in range(0, width, cell):
                color = c1 if ((x // cell + y // cell) % 2 == 0) else c2
                draw.rectangle([x, y, x + cell, y + cell], fill=color)

        scale = 4
        mask = Image.new("L", (width * scale, height * scale), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle(
            [0, 0, width * scale - 1, height * scale - 1],
            radius=radius * scale,
            fill=255,
        )
        mask = mask.resize((width, height), Image.Resampling.LANCZOS)
        img.putalpha(mask)
        return ImageTk.PhotoImage(img)

    def _create_round_button(
        self,
        parent,
        text,
        command,
        width,
        height,
        bg,
        fg,
        hover_bg,
        font,
        radius=12,
        outline="",
        parent_bg=None,
    ):
        if parent_bg is None:
            parent_bg = self.colors["bg_main"]
        w_px = self.s(width)
        h_px = self.s(height)
        r_px = self.s(radius)

        btn_canvas = tk.Canvas(
            parent,
            width=w_px,
            height=h_px,
            bg=parent_bg,
            highlightthickness=0,
            cursor="hand2",
        )
        rect_id = self._draw_round_rect(
            btn_canvas, 1, 1, w_px - 1, h_px - 1, r_px, fill=bg, outline=outline, width=1
        )
        text_id = btn_canvas.create_text(
            w_px // 2, h_px // 2, text=text, fill=fg, font=font
        )

        btn_state = {
            "enabled": True,
            "bg": bg,
            "hover_bg": hover_bg,
            "fg": fg,
            "outline": outline,
        }

        def on_enter(_e):
            if btn_state["enabled"]:
                btn_canvas.itemconfig(rect_id, fill=btn_state["hover_bg"])
                if btn_state["outline"]:
                    btn_canvas.itemconfig(rect_id, outline=self.colors["accent_cyan"])

        def on_leave(_e):
            if btn_state["enabled"]:
                btn_canvas.itemconfig(rect_id, fill=btn_state["bg"], outline=btn_state["outline"])

        def on_click(_e):
            if btn_state["enabled"] and command:
                command()

        btn_canvas.bind("<Enter>", on_enter)
        btn_canvas.bind("<Leave>", on_leave)
        btn_canvas.bind("<Button-1>", on_click)

        def set_style(new_bg, new_fg, new_hover, new_outline="", enabled=True):
            btn_state["bg"] = new_bg
            btn_state["fg"] = new_fg
            btn_state["hover_bg"] = new_hover
            btn_state["outline"] = new_outline
            btn_state["enabled"] = enabled
            btn_canvas.itemconfig(rect_id, fill=new_bg, outline=new_outline)
            btn_canvas.itemconfig(text_id, fill=new_fg)
            btn_canvas.config(cursor="hand2" if enabled else "arrow")

        btn_canvas.set_style = set_style
        return btn_canvas

    def _start_drag(self, event):
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def _do_drag(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def _minimize_window(self):
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("", self._restore_frameless)

    def _restore_frameless(self, _event):
        if self.root.state() == "normal":
            self.root.overrideredirect(True)
            self._setup_taskbar_icon()
            self.root.unbind("")

    def _build_ui(self):
        self.root_canvas = tk.Canvas(
            self.root,
            width=self.win_w,
            height=self.win_h,
            bg=self.transparent_key,
            highlightthickness=0,
        )
        self.root_canvas.pack(fill=tk.BOTH, expand=True)

        # 绘制深邃蓝灰主背景大圆角外框
        self._draw_round_rect(
            self.root_canvas,
            2,
            2,
            self.win_w - 2,
            self.win_h - 2,
            r=self.s(18),
            fill=self.colors["bg_main"],
            outline=self.colors["border"],
            width=1,
        )

        # 1. 自定义无边框标题栏（整体下移至 y=20，顶部留出舒适呼吸感）
        title_bar = tk.Frame(self.root_canvas, bg=self.colors["bg_main"])
        self.root_canvas.create_window(
            self.s(20),
            self.s(20),
            window=title_bar,
            anchor="nw",
            width=self.win_w - self.s(40),
            height=self.s(36),
        )

        icon_lbl = tk.Label(
            title_bar,
            text="●",
            fg=self.colors["accent_cyan"],
            bg=self.colors["bg_main"],
            font=("Microsoft YaHei", 11),
        )
        icon_lbl.pack(side=tk.LEFT, padx=(self.s(4), self.s(8)))

        title_lbl = tk.Label(
            title_bar,
            text="函本ICO转换绿色版",
            fg=self.colors["text_primary"],
            bg=self.colors["bg_main"],
            font=("Microsoft YaHei", 13, "bold"),
        )
        title_lbl.pack(side=tk.LEFT)

        sub_lbl = tk.Label(
            title_bar,
            text="  |  全尺寸封装 · 剪贴板直读 · EXE图标提取",
            fg=self.colors["text_secondary"],
            bg=self.colors["bg_main"],
            font=("Microsoft YaHei", 9),
        )
        sub_lbl.pack(side=tk.LEFT, pady=(self.s(2), 0))

        for widget in (title_bar, icon_lbl, title_lbl, sub_lbl):
            widget.bind("<Button-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._do_drag)

        # 右上角窗口控制按钮组
        close_btn = self._create_round_button(
            title_bar,
            text="✕",
            command=self.root.destroy,
            width=32,
            height=28,
            bg=self.colors["bg_card"],
            fg=self.colors["text_secondary"],
            hover_bg=self.colors["close_hover"],
            font=("Microsoft YaHei", 10, "bold"),
            radius=8,
            parent_bg=self.colors["bg_main"],
        )
        close_btn.pack(side=tk.RIGHT, padx=(self.s(6), 0))

        min_btn = self._create_round_button(
            title_bar,
            text="一",
            command=self._minimize_window,
            width=32,
            height=28,
            bg=self.colors["bg_card"],
            fg=self.colors["text_secondary"],
            hover_bg=self.colors["border"],
            font=("Microsoft YaHei", 10, "bold"),
            radius=8,
            parent_bg=self.colors["bg_main"],
        )
        min_btn.pack(side=tk.RIGHT, padx=(self.s(8), 0))

        more_tools_btn = self._create_round_button(
            title_bar,
            text="✦ 更多工具",
            command=self.show_more_tools_dialog,
            width=96,
            height=28,
            bg=self.colors["bg_card"],
            fg=self.colors["accent_cyan"],
            hover_bg=self.colors["border"],
            font=("Microsoft YaHei", 9, "bold"),
            radius=8,
            outline=self.colors["border"],
            parent_bg=self.colors["bg_main"],
        )
        more_tools_btn.pack(side=tk.RIGHT)

        # 2. 顶部快捷功能按钮栏（同步下移至 y=64）
        action_bar = tk.Frame(self.root_canvas, bg=self.colors["bg_main"])
        self.root_canvas.create_window(
            self.s(20),
            self.s(64),
            window=action_bar,
            anchor="nw",
            width=self.win_w - self.s(40),
            height=self.s(36),
        )

        self._create_round_button(
            action_bar,
            text="📋 剪贴板粘贴 (Ctrl+V)",
            command=self.paste_from_clipboard,
            width=174,
            height=32,
            bg=self.colors["bg_card"],
            fg=self.colors["text_primary"],
            hover_bg=self.colors["border"],
            font=("Microsoft YaHei", 9, "bold"),
            radius=10,
            outline=self.colors["border"],
            parent_bg=self.colors["bg_main"],
        ).pack(side=tk.LEFT, padx=(0, self.s(10)))

        self._create_round_button(
            action_bar,
            text="📦 提取 EXE 图标",
            command=self.extract_from_exe,
            width=142,
            height=32,
            bg=self.colors["bg_card"],
            fg=self.colors["text_primary"],
            hover_bg=self.colors["border"],
            font=("Microsoft YaHei", 9, "bold"),
            radius=10,
            outline=self.colors["border"],
            parent_bg=self.colors["bg_main"],
        ).pack(side=tk.LEFT, padx=(0, self.s(10)))

        self._create_round_button(
            action_bar,
            text="⚡ 文件夹批量转换",
            command=self.batch_convert,
            width=152,
            height=32,
            bg=self.colors["bg_card"],
            fg=self.colors["text_primary"],
            hover_bg=self.colors["border"],
            font=("Microsoft YaHei", 9, "bold"),
            radius=10,
            outline=self.colors["border"],
            parent_bg=self.colors["bg_main"],
        ).pack(side=tk.LEFT)

        # 3. 左右双预览卡片（同步下移至 y=112，底部结束于 y=428）
        card_w = self.s(386)
        card_h = self.s(316)
        self.left_canvas, self.left_meta = self._create_round_preview_card(
            x=self.s(20),
            y=self.s(112),
            w=card_w,
            h=card_h,
            title="输入源预览 (PNG / 剪贴板 / EXE)",
            badge_color=self.colors["text_secondary"],
        )

        self.right_canvas, self.right_meta = self._create_round_preview_card(
            x=self.s(20) + card_w + self.s(28),
            y=self.s(112),
            w=card_w,
            h=card_h,
            title="输出预览 (256×256 主图层效果)",
            badge_color=self.colors["accent_cyan"],
        )

        # 4. 底部状态提示与双态圆角胶囊按钮（紧贴卡片底部 y=442，间距仅 14px）
        footer = tk.Frame(self.root_canvas, bg=self.colors["bg_main"])
        self.root_canvas.create_window(
            self.s(20),
            self.s(442),
            window=footer,
            anchor="nw",
            width=self.win_w - self.s(40),
            height=self.s(48),
        )

        self.status_var = tk.StringVar(
            value="请选择一张透明背景的 PNG 图片，或按 Ctrl+V 粘贴截图开始..."
        )
        tk.Label(
            footer,
            textvariable=self.status_var,
            fg=self.colors["text_secondary"],
            bg=self.colors["bg_main"],
            font=("Microsoft YaHei", 9),
            anchor="w",
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.convert_btn = self._create_round_button(
            footer,
            text="导出为 ICO",
            command=self.export_ico,
            width=150,
            height=42,
            bg=self.colors["btn_disabled"],
            fg=self.colors["btn_disabled_fg"],
            hover_bg=self.colors["btn_active_hover"],
            font=("Microsoft YaHei", 10, "bold"),
            radius=16,
            outline="",
            parent_bg=self.colors["bg_main"],
        )
        self.convert_btn.set_style(
            self.colors["btn_disabled"],
            self.colors["btn_disabled_fg"],
            self.colors["btn_disabled"],
            new_outline="",
            enabled=False,
        )
        self.convert_btn.pack(side=tk.RIGHT, padx=(self.s(12), 0))

        self.select_btn = self._create_round_button(
            footer,
            text="选择图像文件",
            command=self.select_file,
            width=142,
            height=42,
            bg=self.colors["btn_default"],
            fg=self.colors["btn_default_fg"],
            hover_bg=self.colors["btn_default_hover"],
            font=("Microsoft YaHei", 10, "bold"),
            radius=16,
            outline="",
            parent_bg=self.colors["bg_main"],
        )
        self.select_btn.pack(side=tk.RIGHT)

    def show_more_tools_dialog(self):
        """高 DPI 适配的「更多工具与技术支持」弹窗"""
        if self._more_dlg is not None and self._more_dlg.winfo_exists():
            self._more_dlg.lift()
            self._more_dlg.focus_force()
            return

        dlg = tk.Toplevel(self.root)
        self._more_dlg = dlg
        dlg.title("更多绿色软件与技术支持")
        dlg_w, dlg_h = self.s(540), self.s(360)
        dlg.configure(bg=self.colors["bg_main"])
        dlg.resizable(False, False)
        dlg.transient(self.root)

        rx = self.root.winfo_x() + (self.win_w - dlg_w) // 2
        ry = self.root.winfo_y() + (self.win_h - dlg_h) // 2
        dlg.geometry(f"{dlg_w}x{dlg_h}+{rx}+{ry}")

        card = tk.Frame(
            dlg,
            bg=self.colors["bg_card"],
            highlightbackground=self.colors["border"],
            highlightthickness=1,
        )
        card.pack(fill=tk.BOTH, expand=True, padx=self.s(18), pady=(self.s(18), self.s(12)))

        body = tk.Frame(card, bg=self.colors["bg_card"])
        body.pack(fill=tk.BOTH, expand=True, padx=self.s(18), pady=self.s(16))

        tk.Label(
            body,
            text="感谢您使用【函本】系列解压即用产品。",
            fg=self.colors["accent_cyan"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 10, "bold"),
            anchor="w",
        ).pack(fill=tk.X, pady=(0, self.s(8)))

        desc_text = (
            "如果您在使用我们的产品时遇到任何技术问题（包括ComfyUI搭建，功能操作、"
            "系统配置、性能优化、功能建议）远程协助或有定制开发需求，欢迎通过以下方式与我们取得联系："
        )
        tk.Label(
            body,
            text=desc_text,
            fg=self.colors["text_primary"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 9),
            justify=tk.LEFT,
            wraplength=dlg_w - self.s(80),
            anchor="w",
        ).pack(fill=tk.X, pady=(0, self.s(14)))

        # 联系方式行 1：微信
        row_wx = tk.Frame(body, bg=self.colors["bg_card"])
        row_wx.pack(fill=tk.X, pady=self.s(4))
        tk.Label(
            row_wx,
            text="- 微信：vgacpu",
            fg=self.colors["text_primary"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 9, "bold"),
        ).pack(side=tk.LEFT)

        btn_copy_wx = tk.Button(
            row_wx,
            text="复制微信号",
            font=("Microsoft YaHei", 8, "bold"),
            bg=self.colors["bg_main"],
            fg=self.colors["accent_cyan"],
            activebackground=self.colors["border"],
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            padx=self.s(10),
            pady=self.s(2),
            cursor="hand2",
        )
        btn_copy_wx.config(
            command=lambda: self._copy_contact("vgacpu", "微信号", btn_copy_wx, "复制微信号")
        )
        btn_copy_wx.pack(side=tk.RIGHT)

        # 联系方式行 2：邮箱
        row_mail = tk.Frame(body, bg=self.colors["bg_card"])
        row_mail.pack(fill=tk.X, pady=self.s(4))
        tk.Label(
            row_mail,
            text="- 邮箱：vgacpu@outlook.com",
            fg=self.colors["text_primary"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 9, "bold"),
        ).pack(side=tk.LEFT)

        btn_copy_mail = tk.Button(
            row_mail,
            text="复制邮箱",
            font=("Microsoft YaHei", 8, "bold"),
            bg=self.colors["bg_main"],
            fg=self.colors["accent_cyan"],
            activebackground=self.colors["border"],
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            padx=self.s(10),
            pady=self.s(2),
            cursor="hand2",
        )
        btn_copy_mail.config(
            command=lambda: self._copy_contact("vgacpu@outlook.com", "邮箱", btn_copy_mail, "复制邮箱")
        )
        btn_copy_mail.pack(side=tk.RIGHT)

        # 联系方式行 3：更多绿色软件网址
        row_web = tk.Frame(body, bg=self.colors["bg_card"])
        row_web.pack(fill=tk.X, pady=self.s(4))
        tk.Label(
            row_web,
            text="- 更多绿色软件：",
            fg=self.colors["text_primary"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 9, "bold"),
        ).pack(side=tk.LEFT)

        link_lbl = tk.Label(
            row_web,
            text="https://vgacpu.dpdns.org/",
            fg=self.colors["accent_cyan"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 9, "bold underline"),
            cursor="hand2",
        )
        link_lbl.pack(side=tk.LEFT)
        link_lbl.bind("<Button-1>", lambda _e: webbrowser.open("https://vgacpu.dpdns.org/"))

        # 底部操作栏
        footer_dlg = tk.Frame(dlg, bg=self.colors["bg_main"])
        footer_dlg.pack(fill=tk.X, padx=self.s(18), pady=(0, self.s(14)))

        tk.Button(
            footer_dlg,
            text="访问官网合集",
            command=lambda: webbrowser.open("https://vgacpu.dpdns.org/"),
            font=("Microsoft YaHei", 9, "bold"),
            bg=self.colors["btn_active"],
            fg="#FFFFFF",
            activebackground=self.colors["btn_active_hover"],
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            padx=self.s(16),
            pady=self.s(6),
            cursor="hand2",
        ).pack(side=tk.RIGHT, padx=(self.s(10), 0))

        tk.Button(
            footer_dlg,
            text="关闭窗口",
            command=dlg.destroy,
            font=("Microsoft YaHei", 9, "bold"),
            bg=self.colors["bg_card"],
            fg=self.colors["text_primary"],
            activebackground=self.colors["border"],
            activeforeground="#FFFFFF",
            relief=tk.FLAT,
            padx=self.s(16),
            pady=self.s(6),
            cursor="hand2",
        ).pack(side=tk.RIGHT)

        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        dlg.focus_force()

    def _copy_contact(self, text, label_name, btn_widget, default_text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_var.set(f"已复制{label_name}到剪贴板: {text}")
        btn_widget.config(text="✓ 已复制", fg="#4ADE80")
        btn_widget.after(
            1500,
            lambda: btn_widget.config(text=default_text, fg=self.colors["accent_cyan"])
            if btn_widget.winfo_exists()
            else None,
        )

    def _create_round_preview_card(self, x, y, w, h, title, badge_color):
        self._draw_round_rect(
            self.root_canvas,
            x,
            y,
            x + w,
            y + h,
            r=self.s(14),
            fill=self.colors["bg_card"],
            outline=self.colors["border"],
            width=1,
        )

        header = tk.Frame(self.root_canvas, bg=self.colors["bg_card"])
        self.root_canvas.create_window(
            x + self.s(18),
            y + self.s(12),
            window=header,
            anchor="nw",
            width=w - self.s(36),
            height=self.s(24),
        )
        tk.Label(
            header,
            text="▪",
            fg=badge_color,
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 10),
        ).pack(side=tk.LEFT, padx=(0, self.s(6)))
        tk.Label(
            header,
            text=title,
            fg=self.colors["text_primary"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 9, "bold"),
        ).pack(side=tk.LEFT)

        canvas = tk.Canvas(
            self.root_canvas,
            width=self.checker_w,
            height=self.checker_h,
            bg=self.colors["bg_card"],
            highlightthickness=0,
        )
        self.root_canvas.create_window(
            x + self.s(20), y + self.s(42), window=canvas, anchor="nw"
        )
        canvas.create_image(0, 0, anchor="nw", image=self.checker_photo)
        canvas.create_text(
            self.checker_w // 2,
            self.checker_h // 2,
            text="暂无图像",
            fill=self.colors["text_secondary"],
            font=("Microsoft YaHei", 9),
        )

        meta_var = tk.StringVar(value="尺寸: -- × --")
        meta_lbl = tk.Label(
            self.root_canvas,
            textvariable=meta_var,
            fg=self.colors["text_secondary"],
            bg=self.colors["bg_card"],
            font=("Microsoft YaHei", 8),
            anchor="w",
        )
        self.root_canvas.create_window(
            x + self.s(20),
            y + h - self.s(28),
            window=meta_lbl,
            anchor="nw",
            width=w - self.s(40),
            height=self.s(20),
        )

        return canvas, meta_var

    def _load_image_into_workspace(self, pil_img, source_label, default_name):
        self.current_img = pil_img.convert("RGBA")
        self.source_name = default_name
        orig_w, orig_h = self.current_img.size

        cx = self.checker_w // 2
        cy = self.checker_h // 2
        thumb_limit = self.s(196)

        # 左侧输入预览
        preview_in = self.current_img.copy()
        preview_in.thumbnail((thumb_limit, thumb_limit), Image.Resampling.LANCZOS)
        self.input_photo = ImageTk.PhotoImage(preview_in)

        self.left_canvas.delete("all")
        self.left_canvas.create_image(0, 0, anchor="nw", image=self.checker_photo)
        self.left_canvas.create_image(cx, cy, image=self.input_photo)
        self.left_meta.set(f"来源: {source_label}  |  原始尺寸: {orig_w} × {orig_h} px")

        # 右侧 256x256 主图层输出预览
        rendered = self.current_img.resize((256, 256), Image.Resampling.LANCZOS)
        display_img = rendered.copy()
        display_img.thumbnail((thumb_limit, thumb_limit), Image.Resampling.LANCZOS)
        self.output_photo = ImageTk.PhotoImage(display_img)

        self.right_canvas.delete("all")
        self.right_canvas.create_image(0, 0, anchor="nw", image=self.checker_photo)
        self.right_canvas.create_image(cx, cy, image=self.output_photo)

        # 青色霓虹高光输出框线
        half = thumb_limit // 2 + self.s(5)
        self._draw_round_rect(
            self.right_canvas,
            cx - half,
            cy - half,
            cx + half,
            cy + half,
            r=self.s(8),
            fill="",
            outline=self.colors["accent_cyan"],
            width=1,
        )
        self.right_meta.set("目标规格: 256×256 主图层 + 5 级自适应小尺寸 (RGBA 32位)")

        self.status_var.set(f"已选: {source_label}，点击右侧「导出为 ICO」生成图标")
        self.convert_btn.set_style(
            self.colors["btn_active"],
            "#FFFFFF",
            self.colors["btn_active_hover"],
            new_outline="",
            enabled=True,
        )

    def select_file(self):
        file_path = filedialog.askopenfilename(
            title="选择图像文件",
            filetypes=[
                ("常用图像", "*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.ico"),
                ("所有文件", "*.*"),
            ],
        )
        if not file_path:
            return
        try:
            img = Image.open(file_path)
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            self._load_image_into_workspace(img, os.path.basename(file_path), base_name)
        except Exception as e:
            messagebox.showerror("读取失败", f"无法打开该文件：\n{e}")

    def paste_from_clipboard(self):
        try:
            clip = ImageGrab.grabclipboard()
            if isinstance(clip, Image.Image):
                self._load_image_into_workspace(clip, "剪贴板图像", "clipboard_icon")
            elif isinstance(clip, list) and len(clip) > 0:
                first_file = clip[0]
                if os.path.isfile(first_file):
                    img = Image.open(first_file)
                    base_name = os.path.splitext(os.path.basename(first_file))[0]
                    self._load_image_into_workspace(
                        img, f"剪贴板文件: {os.path.basename(first_file)}", base_name
                    )
                    return
            else:
                messagebox.showinfo(
                    "剪贴板为空",
                    "剪贴板中没有检测到图片或图像文件。\n请先截图或复制图片后再试。",
                )
        except Exception as e:
            messagebox.showerror("粘贴失败", f"读取剪贴板出错：\n{e}")

    def extract_from_exe(self):
        exe_path = filedialog.askopenfilename(
            title="选择要提取图标的程序或 DLL",
            filetypes=[("可执行程序 / 动态库", "*.exe;*.dll")],
        )
        if not exe_path:
            return
        try:
            img = self._extract_largest_icon_from_pe(exe_path)
            if img is None:
                messagebox.showwarning("未找到图标", "该 EXE/DLL 文件中未包含可提取的图标资源。")
                return
            base_name = os.path.splitext(os.path.basename(exe_path))[0]
            self._load_image_into_workspace(
                img, f"EXE提取: {os.path.basename(exe_path)}", base_name
            )
        except Exception as e:
            messagebox.showerror("提取失败", f"解析程序图标时出错：\n{e}")

    def _extract_largest_icon_from_pe(self, pe_path):
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32

        user32.PrivateExtractIconsW.argtypes = [
            wintypes.LPCWSTR, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            ctypes.POINTER(wintypes.HICON), ctypes.POINTER(wintypes.UINT),
            wintypes.UINT, wintypes.UINT
        ]
        user32.PrivateExtractIconsW.restype = wintypes.UINT

        user32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.c_void_p]
        user32.GetIconInfo.restype = wintypes.BOOL

        user32.DestroyIcon.argtypes = [wintypes.HICON]
        user32.DestroyIcon.restype = wintypes.BOOL

        user32.GetDC.argtypes = [wintypes.HWND]
        user32.GetDC.restype = wintypes.HDC

        user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
        user32.ReleaseDC.restype = ctypes.c_int

        gdi32.GetObjectW.argtypes = [wintypes.HGDIOBJ, ctypes.c_int, ctypes.c_void_p]
        gdi32.GetObjectW.restype = ctypes.c_int

        gdi32.GetDIBits.argtypes = [
            wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
            ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT
        ]
        gdi32.GetDIBits.restype = ctypes.c_int

        gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
        gdi32.DeleteObject.restype = wintypes.BOOL

        large_icons = (wintypes.HICON * 1)()
        count = user32.PrivateExtractIconsW(pe_path, 0, 256, 256, large_icons, None, 1, 0)
        if count <= 0 or not large_icons[0]:
            return None

        hicon = large_icons[0]
        try:
            class ICONINFO(ctypes.Structure):
                _fields_ = [
                    ("fIcon", wintypes.BOOL),
                    ("xHotspot", wintypes.DWORD),
                    ("yHotspot", wintypes.DWORD),
                    ("hbmMask", wintypes.HBITMAP),
                    ("hbmColor", wintypes.HBITMAP),
                ]

            class BITMAP(ctypes.Structure):
                _fields_ = [
                    ("bmType", ctypes.c_long),
                    ("bmWidth", ctypes.c_long),
                    ("bmHeight", ctypes.c_long),
                    ("bmWidthBytes", ctypes.c_long),
                    ("bmPlanes", ctypes.c_ushort),
                    ("bmBitsPixel", ctypes.c_ushort),
                    ("bmBits", ctypes.c_void_p),
                ]

            info = ICONINFO()
            if not user32.GetIconInfo(hicon, ctypes.byref(info)):
                return None

            bmp = BITMAP()
            gdi32.GetObjectW(info.hbmColor, ctypes.sizeof(BITMAP), ctypes.byref(bmp))
            w, h = bmp.bmWidth, bmp.bmHeight

            bi = struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, w * h * 4, 0, 0, 0, 0)
            buf = ctypes.create_string_buffer(w * h * 4)
            hdc = user32.GetDC(None)
            gdi32.GetDIBits(hdc, info.hbmColor, 0, h, buf, bi, 0)
            user32.ReleaseDC(None, hdc)

            if info.hbmColor:
                gdi32.DeleteObject(info.hbmColor)
            if info.hbmMask:
                gdi32.DeleteObject(info.hbmMask)

            return Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).copy()
        finally:
            user32.DestroyIcon(hicon)

    def batch_convert(self):
        files = filedialog.askopenfilenames(
            title="批量选择要转换的图片 (可多选)",
            filetypes=[("图像文件", "*.png;*.jpg;*.jpeg;*.webp;*.bmp")],
        )
        if not files:
            return

        out_dir = filedialog.askdirectory(title="选择批量导出 ICO 的保存文件夹")
        if not out_dir:
            return

        success_cnt = 0
        fail_list = []
        for f in files:
            try:
                img = Image.open(f).convert("RGBA")
                out_name = os.path.splitext(os.path.basename(f))[0] + ".ico"
                img.save(os.path.join(out_dir, out_name), format="ICO", sizes=self.icon_sizes)
                success_cnt += 1
            except Exception as e:
                fail_list.append(f"{os.path.basename(f)}: {e}")

        msg = f"批量转换完成！\n成功：{success_cnt} 个\n保存目录：{out_dir}"
        if fail_list:
            msg += f"\n\n失败 {len(fail_list)} 个：\n" + "\n".join(fail_list[:5])
        messagebox.showinfo("批量处理报告", msg)
        self.status_var.set(f"批量转换完成：成功生成 {success_cnt} 个 ICO 文件")

    def export_ico(self):
        if self.current_img is None:
            return

        save_path = filedialog.asksaveasfilename(
            title="保存 ICO 文件",
            initialfile=f"{self.source_name}.ico",
            defaultextension=".ico",
            filetypes=[("Windows 图标", "*.ico")],
        )
        if not save_path:
            return

        try:
            self.current_img.save(save_path, format="ICO", sizes=self.icon_sizes)
            self.status_var.set(f"已导出: {save_path}")
            messagebox.showinfo("导出成功", f"ICO 图标已成功生成！\n\n保存路径：\n{save_path}")
        except Exception as e:
            messagebox.showerror("导出失败", f"发生错误：\n{e}")


if __name__ == "__main__":
    _enable_high_dpi()
    root = tk.Tk()
    app = PngToIcoApp(root)
    root.mainloop()
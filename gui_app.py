"""桌面可视化弹窗界面（Tkinter）- 增强版：集成DeepPresenter功能。"""

from __future__ import annotations

import os
import json
import subprocess
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import requests


MODE_OPTIONS = [
    ("解析PPT内容（输出JSON）", "parse"),
    ("全局格式修复（输出PPT）", "format"),
    ("页面布局重排（输出PPT）", "layout"),
    ("批量AI文案优化（输出JSON）", "ai-batch"),
    ("全流程优化（输出PPT）", "full"),
]


class PptGuiApp:
    """PPT 工具可视化窗口（增强版：集成DeepPresenter核心机制）。"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("商业化 AI 智能 PPT 工具 - DeepPresenter增强版")
        self.root.geometry("1000x750")
        self.root.minsize(900, 650)
        self.root.resizable(True, True)

        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.mode_label_var = tk.StringVar(value=MODE_OPTIONS[-1][0])
        self.enable_ai_var = tk.BooleanVar(value=False)
        self.enable_visual_feedback_var = tk.BooleanVar(value=True)  # 新增：视觉反馈
        self.enhanced_ai_var = tk.BooleanVar(value=True)  # 新增：增强AI
        self.max_iterations_var = tk.StringVar(value="3")  # 新增：最大迭代次数
        self.status_var = tk.StringVar(value="就绪")
        self.api_key_var = tk.StringVar()
        self.api_url_var = tk.StringVar(value="https://api.deepseek.com/chat/completions")
        self.model_var = tk.StringVar(value="deepseek-v4-flash")
        self.temp_var = tk.StringVar(value="0.2")
        self.is_running = False
        self.config_path = Path(".gui_model_config.json")
        
        # 新增功能配置
        self.enable_pdf_parsing_var = tk.BooleanVar(value=False)
        self.pdf_backend_var = tk.StringVar(value="auto")
        self.enable_image_generation_var = tk.BooleanVar(value=False)
        self.image_backend_var = tk.StringVar(value="auto")
        self.enable_evaluation_var = tk.BooleanVar(value=True)
        self.enable_multimodal_eval_var = tk.BooleanVar(value=False)
        
        self._load_model_config()

        self._setup_style()
        self._build_ui()

    def _setup_style(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Header.TLabel", font=("Microsoft YaHei UI", 16, "bold"))
        style.configure("Subtle.TLabel", foreground="#666666")
        style.configure("Highlight.TCheckbutton", font=("Microsoft YaHei UI", 9, "bold"))

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=12)
        container.grid(row=0, column=0, sticky="nsew")
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)
        container.columnconfigure(0, weight=1)

        title = ttk.Label(
            container,
            text="商业化 AI 智能 PPT 修改工具 - DeepPresenter增强版",
            style="Header.TLabel",
        )
        title.grid(row=0, column=0, sticky="w", pady=(0, 8))

        paned = ttk.Panedwindow(container, orient=tk.VERTICAL)
        paned.grid(row=1, column=0, sticky="nsew")

        top_frame = ttk.Frame(paned, padding=2)
        bottom_frame = ttk.Frame(paned, padding=2)
        paned.add(top_frame, weight=3)
        paned.add(bottom_frame, weight=2)
        top_frame.columnconfigure(0, weight=1)
        top_frame.rowconfigure(5, weight=1)
        bottom_frame.columnconfigure(0, weight=1)
        bottom_frame.rowconfigure(0, weight=1)

        # 文件选择区域
        file_frame = ttk.LabelFrame(top_frame, text="文件选择", padding=10)
        file_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        file_frame.columnconfigure(1, weight=1)
        self._build_file_row(file_frame, 0, "输入PPT文件", self.input_var, self._pick_input)
        self._build_file_row(file_frame, 1, "输出路径(可选)", self.output_var, self._pick_output)

        # 运行模式区域
        mode_frame = ttk.LabelFrame(top_frame, text="运行模式", padding=10)
        mode_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        mode_names = [name for name, _ in MODE_OPTIONS]
        self.mode_combo = ttk.Combobox(
            mode_frame,
            textvariable=self.mode_label_var,
            values=mode_names,
            state="readonly",
        )
        self.mode_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.mode_combo.bind("<<ComboboxSelected>>", self._on_mode_changed)

        self.ai_check = ttk.Checkbutton(
            mode_frame,
            text="启用 AI（仅 full 模式有效）",
            variable=self.enable_ai_var,
        )
        self.ai_check.pack(side=tk.LEFT, padx=(12, 0))

        # DeepPresenter功能区域（新增）
        deeppresenter_frame = ttk.LabelFrame(top_frame, text="DeepPresenter 增强功能", padding=10)
        deeppresenter_frame.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        
        # 视觉反馈选项
        self.visual_feedback_check = ttk.Checkbutton(
            deeppresenter_frame,
            text="视觉反馈优化（生成-渲染-审视-修正闭环）",
            variable=self.enable_visual_feedback_var,
            style="Highlight.TCheckbutton",
        )
        self.visual_feedback_check.pack(anchor=tk.W, pady=(0, 5))
        
        # 增强AI选项
        self.enhanced_ai_check = ttk.Checkbutton(
            deeppresenter_frame,
            text="增强AI生成（深度内容探索）",
            variable=self.enhanced_ai_var,
            style="Highlight.TCheckbutton",
        )
        self.enhanced_ai_check.pack(anchor=tk.W, pady=(0, 5))
        
        # 最大迭代次数
        iter_frame = ttk.Frame(deeppresenter_frame)
        iter_frame.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(iter_frame, text="视觉反馈最大迭代次数：").pack(side=tk.LEFT)
        self.max_iter_spinbox = ttk.Spinbox(
            iter_frame,
            from_=1,
            to=10,
            textvariable=self.max_iterations_var,
            width=5,
            state="readonly",
        )
        self.max_iter_spinbox.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Label(iter_frame, text="次", foreground="#666666").pack(side=tk.LEFT, padx=(5, 0))
        
        # ========== 新增功能区域 ==========
        new_features_frame = ttk.LabelFrame(top_frame, text="🆕 新增功能（PDF解析·文生图·增强评估）", padding=10)
        new_features_frame.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        
        # PDF解析选项
        pdf_frame = ttk.Frame(new_features_frame)
        pdf_frame.pack(fill=tk.X, pady=(0, 5))
        self.pdf_parsing_check = ttk.Checkbutton(
            pdf_frame,
            text="PDF解析（从PDF提取内容生成PPT）",
            variable=self.enable_pdf_parsing_var,
            style="Highlight.TCheckbutton",
        )
        self.pdf_parsing_check.pack(side=tk.LEFT)
        ttk.Label(pdf_frame, text="后端：").pack(side=tk.LEFT, padx=(10, 0))
        self.pdf_backend_combo = ttk.Combobox(
            pdf_frame,
            textvariable=self.pdf_backend_var,
            values=["auto", "mineru_api", "mineru_local", "pdfplumber", "pypdf2"],
            state="readonly",
            width=15,
        )
        self.pdf_backend_combo.pack(side=tk.LEFT, padx=(5, 0))
        
        # 文生图选项
        img_frame = ttk.Frame(new_features_frame)
        img_frame.pack(fill=tk.X, pady=(0, 5))
        self.image_gen_check = ttk.Checkbutton(
            img_frame,
            text="文生图（为PPT页面自动生成配图）",
            variable=self.enable_image_generation_var,
            style="Highlight.TCheckbutton",
        )
        self.image_gen_check.pack(side=tk.LEFT)
        ttk.Label(img_frame, text="后端：").pack(side=tk.LEFT, padx=(10, 0))
        self.image_backend_combo = ttk.Combobox(
            img_frame,
            textvariable=self.image_backend_var,
            values=["auto", "openai", "stable_diffusion", "cogview", "sd_webui"],
            state="readonly",
            width=15,
        )
        self.image_backend_combo.pack(side=tk.LEFT, padx=(5, 0))
        
        # 增强评估选项
        eval_frame = ttk.Frame(new_features_frame)
        eval_frame.pack(fill=tk.X, pady=(0, 5))
        self.evaluation_check = ttk.Checkbutton(
            eval_frame,
            text="增强评估（多维度质量评分）",
            variable=self.enable_evaluation_var,
            style="Highlight.TCheckbutton",
        )
        self.evaluation_check.pack(side=tk.LEFT)
        self.multimodal_eval_check = ttk.Checkbutton(
            eval_frame,
            text="启用多模态AI评估（需要API密钥）",
            variable=self.enable_multimodal_eval_var,
        )
        self.multimodal_eval_check.pack(side=tk.LEFT, padx=(20, 0))

        # 模型配置区域
        llm_frame = ttk.LabelFrame(top_frame, text="模型配置（可视化）", padding=10)
        llm_frame.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        self._build_llm_row(llm_frame, "API Key", self.api_key_var, show="*")
        self._build_llm_row(llm_frame, "API URL", self.api_url_var)
        self._build_llm_row(llm_frame, "Model", self.model_var)
        self._build_llm_row(llm_frame, "Temperature", self.temp_var)
        llm_btn_row = ttk.Frame(llm_frame)
        llm_btn_row.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(llm_btn_row, text="保存模型配置", command=self._save_model_config).pack(
            side=tk.LEFT
        )
        self.test_model_btn = ttk.Button(
            llm_btn_row, text="检测模型配置", command=self._validate_model_config
        )
        self.test_model_btn.pack(side=tk.LEFT, padx=(10, 0))
        ttk.Label(
            llm_btn_row,
            text="DeepSeek 示例模型：deepseek-v4-flash（可按你的网关要求修改）",
            foreground="#666666",
        ).pack(side=tk.LEFT, padx=(10, 0))

        # 运行按钮区域
        run_frame = ttk.Frame(top_frame)
        run_frame.grid(row=4, column=0, sticky="ew", pady=(0, 6))

        self.run_btn = ttk.Button(run_frame, text="开始执行", command=self._run_task)
        self.run_btn.pack(side=tk.LEFT)

        self.open_output_btn = ttk.Button(
            run_frame, text="打开输出目录", command=self._open_output_dir
        )
        self.open_output_btn.pack(side=tk.LEFT, padx=(10, 0))
        self.clear_log_btn = ttk.Button(run_frame, text="清空日志", command=self._clear_logs)
        self.clear_log_btn.pack(side=tk.LEFT, padx=(10, 0))

        hint = ttk.Label(
            top_frame,
            text="提示：DeepPresenter增强功能已启用，将自动进行视觉反馈优化。",
            style="Subtle.TLabel",
        )
        hint.grid(row=5, column=0, sticky="w")

        # 日志区域
        log_frame = ttk.LabelFrame(bottom_frame, text="运行日志（支持拖动分割条自由缩放）", padding=8)
        log_frame.grid(row=0, column=0, sticky="nsew")
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        text_wrap = tk.NONE
        self.log_text = tk.Text(log_frame, wrap=text_wrap, font=("Consolas", 10))
        self.log_text.grid(row=0, column=0, sticky="nsew")
        y_scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll = ttk.Scrollbar(log_frame, orient=tk.HORIZONTAL, command=self.log_text.xview)
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.log_text.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.log_text.configure(state=tk.DISABLED)

        # 状态栏
        status_bar = ttk.Frame(container)
        status_bar.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        status_bar.columnconfigure(0, weight=1)
        ttk.Label(status_bar, textvariable=self.status_var, style="Subtle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Sizegrip(status_bar).grid(row=0, column=1, sticky="e")

    def _build_file_row(self, parent, row_idx: int, label_text, variable, cmd) -> None:
        ttk.Label(parent, text=label_text, width=16).grid(row=row_idx, column=0, sticky="w", pady=4)
        ttk.Entry(parent, textvariable=variable).grid(row=row_idx, column=1, sticky="ew", pady=4)
        ttk.Button(parent, text="浏览", command=cmd).grid(row=row_idx, column=2, sticky="e", padx=(8, 0), pady=4)

    def _build_llm_row(self, parent, label_text, variable, show: str | None = None) -> None:
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=3)
        ttk.Label(row, text=label_text, width=12).pack(side=tk.LEFT)
        entry = ttk.Entry(row, textvariable=variable, show=show if show else "")
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _on_mode_changed(self, _event=None) -> None:
        mode = self._selected_mode_value()
        self.ai_check.configure(state=tk.NORMAL if mode == "full" else tk.DISABLED)
        if mode != "full":
            self.enable_ai_var.set(False)
        
        # 视觉反馈和增强AI只在full模式可用
        deeppresenter_enabled = mode == "full"
        state = tk.NORMAL if deeppresenter_enabled else tk.DISABLED
        self.visual_feedback_check.configure(state=state)
        self.enhanced_ai_check.configure(state=state)
        self.max_iter_spinbox.configure(state="readonly" if deeppresenter_enabled else "disabled")
        
        # 新增功能只在full模式可用
        new_features_enabled = mode == "full"
        new_state = tk.NORMAL if new_features_enabled else tk.DISABLED
        self.pdf_parsing_check.configure(state=new_state)
        self.pdf_backend_combo.configure(state="readonly" if new_features_enabled else "disabled")
        self.image_gen_check.configure(state=new_state)
        self.image_backend_combo.configure(state="readonly" if new_features_enabled else "disabled")
        self.evaluation_check.configure(state=new_state)
        self.multimodal_eval_check.configure(state=new_state)

    def _selected_mode_value(self) -> str:
        selected = self.mode_label_var.get()
        for label, value in MODE_OPTIONS:
            if label == selected:
                return value
        return "full"

    def _pick_input(self) -> None:
        path = filedialog.askopenfilename(
            title="选择 PPT 文件",
            filetypes=[("PowerPoint 文件", "*.pptx"), ("所有文件", "*.*")],
        )
        if path:
            self.input_var.set(path)

    def _pick_output(self) -> None:
        mode = self._selected_mode_value()
        ext = ".json" if mode in {"parse", "ai-batch"} else ".pptx"
        path = filedialog.asksaveasfilename(
            title="选择输出文件",
            defaultextension=ext,
            filetypes=[("JSON 文件", "*.json"), ("PPTX 文件", "*.pptx"), ("所有文件", "*.*")],
        )
        if path:
            self.output_var.set(path)

    def _run_task(self) -> None:
        if self.is_running:
            return
        input_path = self.input_var.get().strip()
        if not input_path:
            messagebox.showwarning("提示", "请先选择输入 PPT 文件。")
            return
        if not Path(input_path).exists():
            messagebox.showerror("错误", "输入文件不存在，请重新选择。")
            return

        mode = self._selected_mode_value()
        output_path = self._normalize_output_path(mode, self.output_var.get().strip())
        if output_path != self.output_var.get().strip():
            self.output_var.set(output_path)

        command = [sys.executable, "main.py", "--mode", mode, "--input", input_path]
        if output_path:
            command.extend(["--output", output_path])
        
        # Full模式下的增强选项
        if mode == "full":
            if self.enable_ai_var.get():
                command.append("--enable-ai")
            
            # 视觉反馈选项
            if self.enable_visual_feedback_var.get():
                command.append("--enable-visual-feedback")
            else:
                command.append("--disable-visual-feedback")
            
            # 最大迭代次数
            command.extend(["--max-iterations", self.max_iterations_var.get()])
            
            # 增强AI选项
            if self.enhanced_ai_var.get():
                command.append("--enhanced-ai")
            
            # 新增功能选项
            if self.enable_pdf_parsing_var.get():
                command.append("--enable-pdf-parsing")
                command.extend(["--pdf-backend", self.pdf_backend_var.get()])
            
            if self.enable_image_generation_var.get():
                command.append("--enable-image-generation")
                command.extend(["--image-backend", self.image_backend_var.get()])
            
            if self.enable_evaluation_var.get():
                command.append("--enable-evaluation")
                
                if self.enable_multimodal_eval_var.get():
                    command.append("--enable-multimodal-eval")

        env = self._build_runtime_env(mode)
        if env is None:
            return

        self._append_log("-" * 72)
        self._append_log(f">>> 开始执行: {' '.join(command)}")
        if mode == "full":
            self._append_log(f">>> DeepPresenter功能：")
            self._append_log(f"    - 视觉反馈：{'启用' if self.enable_visual_feedback_var.get() else '禁用'}")
            self._append_log(f"    - 增强AI：{'启用' if self.enhanced_ai_var.get() else '禁用'}")
            self._append_log(f"    - 最大迭代：{self.max_iterations_var.get()}次")
        self._append_log("-" * 72)
        
        self.status_var.set("执行中...")
        self.is_running = True
        self.run_btn.configure(state=tk.DISABLED)
        threading.Thread(target=self._execute_command, args=(command, env), daemon=True).start()

    def _execute_command(self, command, env) -> None:
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=os.path.dirname(os.path.abspath(__file__)),
                env=env,
            )
            assert process.stdout is not None
            for line in process.stdout:
                self._append_log(line.rstrip())
            code = process.wait()
            if code == 0:
                self._append_log(">>> 执行完成")
                self.status_var.set("执行完成")
                self.root.after(0, lambda: messagebox.showinfo("完成", "任务执行完成。"))
            else:
                self._append_log(f">>> 执行失败，退出码: {code}")
                self.status_var.set(f"执行失败，退出码: {code}")
                self.root.after(0, lambda: messagebox.showerror("失败", f"任务执行失败，退出码: {code}"))
        except Exception as exc:
            self._append_log(f">>> 运行异常: {exc}")
            self.status_var.set("运行异常")
            self.root.after(0, lambda: messagebox.showerror("异常", str(exc)))
        finally:
            self.root.after(0, self._reset_running_state)

    def _reset_running_state(self) -> None:
        self.is_running = False
        self.run_btn.configure(state=tk.NORMAL)
        if self.status_var.get() == "执行中...":
            self.status_var.set("就绪")

    def _append_log(self, text: str) -> None:
        def _append():
            self.log_text.configure(state=tk.NORMAL)
            now = datetime.now().strftime("%H:%M:%S")
            self.log_text.insert(tk.END, f"[{now}] {text}\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)

        self.root.after(0, _append)

    def _clear_logs(self) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)
        self.status_var.set("日志已清空")

    def _build_runtime_env(self, mode: str):
        env = os.environ.copy()
        ai_required = mode == "ai-batch" or (mode == "full" and self.enable_ai_var.get())
        if not ai_required:
            return env

        api_key = self.api_key_var.get().strip()
        api_url = self.api_url_var.get().strip()
        model = self.model_var.get().strip()
        temp = self.temp_var.get().strip() or "0.2"

        if not api_key or not api_url or not model:
            messagebox.showerror(
                "模型配置不完整",
                "请在界面中完整填写 API Key、API URL、Model 后再执行 AI 模式。",
            )
            return None

        env["LLM_ENABLED"] = "true"
        env["LLM_API_KEY"] = api_key
        env["LLM_API_URL"] = api_url
        env["LLM_MODEL"] = model
        env["LLM_TEMPERATURE"] = temp
        
        # 增强AI选项
        env["ENHANCED_AI_ENABLED"] = "true" if self.enhanced_ai_var.get() else "false"
        
        # 新增功能环境变量
        env["ENABLE_PDF_PARSING"] = "true" if self.enable_pdf_parsing_var.get() else "false"
        env["PDF_BACKEND"] = self.pdf_backend_var.get()
        env["ENABLE_IMAGE_GENERATION"] = "true" if self.enable_image_generation_var.get() else "false"
        env["IMAGE_BACKEND"] = self.image_backend_var.get()
        env["ENABLE_EVALUATION"] = "true" if self.enable_evaluation_var.get() else "false"
        env["ENABLE_MULTIMODAL_EVAL"] = "true" if self.enable_multimodal_eval_var.get() else "false"
        
        return env

    def _normalize_output_path(self, mode: str, output_path: str) -> str:
        if not output_path:
            return output_path
        expected_ext = ".json" if mode in {"parse", "ai-batch"} else ".pptx"
        root, ext = os.path.splitext(output_path)
        if ext.lower() == expected_ext:
            return output_path
        return root + expected_ext

    def _save_model_config(self) -> None:
        data = {
            "api_url": self.api_url_var.get().strip(),
            "model": self.model_var.get().strip(),
            "temperature": self.temp_var.get().strip(),
            "api_key": self.api_key_var.get().strip(),
            "enable_visual_feedback": self.enable_visual_feedback_var.get(),
            "enhanced_ai": self.enhanced_ai_var.get(),
            "max_iterations": self.max_iterations_var.get(),
            # 新增功能配置
            "enable_pdf_parsing": self.enable_pdf_parsing_var.get(),
            "pdf_backend": self.pdf_backend_var.get(),
            "enable_image_generation": self.enable_image_generation_var.get(),
            "image_backend": self.image_backend_var.get(),
            "enable_evaluation": self.enable_evaluation_var.get(),
            "enable_multimodal_eval": self.enable_multimodal_eval_var.get(),
        }
        self.config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        self._append_log(">>> 模型配置已保存")
        messagebox.showinfo("完成", "模型配置已保存。")

    def _validate_model_config(self) -> None:
        api_key = self.api_key_var.get().strip()
        api_url = self.api_url_var.get().strip()
        model = self.model_var.get().strip()
        if not api_key or not api_url or not model:
            messagebox.showerror("配置不完整", "请先填写 API Key、API URL、Model。")
            return

        self.test_model_btn.configure(state=tk.DISABLED)
        self._append_log(">>> 开始检测模型配置...")
        threading.Thread(
            target=self._validate_model_config_worker,
            args=(api_key, api_url, model),
            daemon=True,
        ).start()

    def _validate_model_config_worker(self, api_key: str, api_url: str, model: str) -> None:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "请回复：ok"}],
            "temperature": 0.1,
            "max_tokens": 16,
        }
        try:
            resp = requests.post(api_url, headers=headers, json=payload, timeout=30)
            if resp.status_code >= 400:
                detail = resp.text[:500]
                self._append_log(f">>> 模型检测失败 HTTP {resp.status_code}: {detail}")
                self.root.after(
                    0,
                    lambda: messagebox.showerror(
                        "检测失败",
                        f"模型接口不可用（HTTP {resp.status_code}）。\n请检查 API URL / Key / Model。\n\n{detail}",
                    ),
                )
                return

            data = resp.json()
            content = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            self._append_log(">>> 模型配置检测通过")
            self.root.after(
                0,
                lambda: messagebox.showinfo(
                    "检测成功",
                    f"模型可用。\nModel: {model}\n返回示例: {content or '(空内容，但接口可达)'}",
                ),
            )
        except Exception as exc:
            self._append_log(f">>> 模型检测异常: {exc}")
            self.root.after(
                0,
                lambda: messagebox.showerror(
                    "检测失败",
                    f"模型配置检测异常，请检查网络、URL 与模型名。\n\n{exc}",
                ),
            )
        finally:
            self.root.after(0, lambda: self.test_model_btn.configure(state=tk.NORMAL))

    def _load_model_config(self) -> None:
        if not self.config_path.exists():
            return
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            self.api_url_var.set(data.get("api_url", self.api_url_var.get()))
            self.model_var.set(data.get("model", self.model_var.get()))
            self.temp_var.set(data.get("temperature", self.temp_var.get()))
            self.api_key_var.set(data.get("api_key", ""))
            self.enable_visual_feedback_var.set(data.get("enable_visual_feedback", True))
            self.enhanced_ai_var.set(data.get("enhanced_ai", True))
            self.max_iterations_var.set(str(data.get("max_iterations", 3)))
            
            # 新增功能配置
            self.enable_pdf_parsing_var.set(data.get("enable_pdf_parsing", False))
            self.pdf_backend_var.set(data.get("pdf_backend", "auto"))
            self.enable_image_generation_var.set(data.get("enable_image_generation", False))
            self.image_backend_var.set(data.get("image_backend", "auto"))
            self.enable_evaluation_var.set(data.get("enable_evaluation", True))
            self.enable_multimodal_eval_var.set(data.get("enable_multimodal_eval", False))
        except Exception:
            pass

    @staticmethod
    def _open_output_dir() -> None:
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        os.startfile(output_dir.resolve())  # type: ignore[attr-defined]


def main() -> None:
    root = tk.Tk()
    app = PptGuiApp(root)
    app._on_mode_changed()
    root.mainloop()


if __name__ == "__main__":
    main()

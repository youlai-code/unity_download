#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unity 下载地址查询 —— 桌面版
============================

在输入框填版本号（如 2020.3.29f1 或 2020.3），点「查询」即可看到对应版本的
changeset、发布日期与官方下载链接；选中某行后，下方详情区会把编辑器和各平台
模块的下载链接逐条列出来，每条都带「打开 / 复制」按钮，点一下就能跳转下载。

依赖：同目录下的 unity_downloader.py（查询逻辑），以及 Python 自带的 tkinter。
启动：双击 run_gui.bat，或执行 python unity_downloader_gui.py
自检：python unity_downloader_gui.py --selftest   （不弹窗，跑一遍查询验证）
"""

import os
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import unity_downloader as ud  # noqa: E402  (需要先修正 sys.path)

PLATFORMS = ["WINDOWS", "MAC_OS", "LINUX"]
DEFAULT_VERSION = "2020.3.29f1"


def query_records(version, platform, with_modules):
    """查询并整理结果（纯逻辑，不涉及界面，便于自检）。"""
    releases = ud.fetch_releases(version or None, platform, "X86_64")
    releases = [
        release for release in releases
        if ud.version_matches(release.get("version") or "", version)
    ]
    return ud.to_records(releases, platform, with_modules)


def format_status(record):
    """把 stream / 停止支持标记拼成一行状态文本。"""
    parts = []
    if record["stream"]:
        parts.append(record["stream"])
    if record["supportEnded"]:
        parts.append("已停止支持")
    return " / ".join(parts)


class App:
    def __init__(self, root):
        self.root = root
        self.records = []

        root.title("Unity 下载地址查询")
        root.geometry("1000x780")
        root.minsize(820, 600)

        self._setup_font()
        self._build_widgets()

    # ---------- 界面 ----------

    def _setup_font(self):
        try:
            tkfont.nametofont("TkDefaultFont").configure(family="Microsoft YaHei UI", size=10)
            tkfont.nametofont("TkTextFont").configure(family="Microsoft YaHei UI", size=10)
        except tk.TclError:
            pass

    def _build_widgets(self):
        top = ttk.Frame(self.root, padding=(12, 12, 12, 6))
        top.pack(fill="x")

        ttk.Label(top, text="版本号").pack(side="left")
        self.version_var = tk.StringVar(value=DEFAULT_VERSION)
        self.entry = ttk.Entry(top, textvariable=self.version_var, width=24)
        self.entry.pack(side="left", padx=(6, 14))
        self.entry.bind("<Return>", lambda _event: self.on_query())
        self.entry.focus_set()

        ttk.Label(top, text="平台").pack(side="left")
        self.platform_var = tk.StringVar(value=PLATFORMS[0])
        ttk.Combobox(
            top, textvariable=self.platform_var, values=PLATFORMS,
            state="readonly", width=10,
        ).pack(side="left", padx=(6, 14))

        self.modules_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            top, text="包含平台模块链接", variable=self.modules_var,
        ).pack(side="left", padx=(0, 14))

        self.query_button = ttk.Button(top, text="查询", command=self.on_query)
        self.query_button.pack(side="left")

        # 结果表
        mid = ttk.Frame(self.root, padding=(12, 0, 12, 0))
        mid.pack(fill="both", expand=True)

        columns = ("version", "changeset", "date", "status", "url")
        self.tree = ttk.Treeview(mid, columns=columns, show="headings", selectmode="browse")
        for key, text, width in (
            ("version", "版本", 130),
            ("changeset", "changeset", 120),
            ("date", "发布日期", 100),
            ("status", "状态", 140),
            ("url", "下载链接", 520),
        ):
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="w", stretch=(key == "url"))

        scrollbar = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", self.on_open)

        # 详情：可滚动的链接按钮列表
        detail_frame = ttk.LabelFrame(
            self.root, text="详情 —— 每条链接都可点「打开」直接下载", padding=8,
        )
        detail_frame.pack(fill="x", padx=12, pady=(8, 0))

        self.detail_canvas = tk.Canvas(detail_frame, height=250, highlightthickness=0)
        detail_scroll = ttk.Scrollbar(
            detail_frame, orient="vertical", command=self.detail_canvas.yview,
        )
        self.detail_canvas.configure(yscrollcommand=detail_scroll.set)
        self.detail_canvas.pack(side="left", fill="both", expand=True)
        detail_scroll.pack(side="right", fill="y")

        self.detail_body = ttk.Frame(self.detail_canvas)
        self._detail_window = self.detail_canvas.create_window(
            (0, 0), window=self.detail_body, anchor="nw",
        )
        self.detail_body.bind(
            "<Configure>",
            lambda _event: self.detail_canvas.configure(
                scrollregion=self.detail_canvas.bbox("all")
            ),
        )
        self.detail_canvas.bind(
            "<Configure>",
            lambda event: self.detail_canvas.itemconfigure(
                self._detail_window, width=event.width
            ),
        )
        self.detail_canvas.bind("<Enter>", self._bind_wheel)
        self.detail_canvas.bind("<Leave>", self._unbind_wheel)

        self._render_detail(None)

        # 底部按钮
        buttons = ttk.Frame(self.root, padding=(12, 8, 12, 4))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="复制选中下载链接", command=self.on_copy_url).pack(side="left")
        ttk.Button(buttons, text="浏览器打开选中项", command=self.on_open).pack(side="left", padx=6)
        ttk.Button(buttons, text="复制 changeset", command=self.on_copy_changeset).pack(side="left")
        ttk.Button(buttons, text="导出 CSV", command=self.on_export_csv).pack(side="left", padx=6)

        self.status_var = tk.StringVar(
            value="填入版本号后点「查询」；选中结果里的某一行，下方会列出该版本的全部下载链接"
        )
        ttk.Label(
            self.root, textvariable=self.status_var, anchor="w", padding=(12, 4),
        ).pack(fill="x")

    # ---------- 详情区 ----------

    def _bind_wheel(self, _event=None):
        self.detail_canvas.bind_all("<MouseWheel>", self._on_wheel)

    def _unbind_wheel(self, _event=None):
        self.detail_canvas.unbind_all("<MouseWheel>")

    def _on_wheel(self, event):
        self.detail_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _render_detail(self, record):
        """重建详情区：信息行 + 每个下载链接一行（打开 / 复制 按钮 + 文字）。"""
        for child in self.detail_body.winfo_children():
            child.destroy()

        if not record:
            ttk.Label(
                self.detail_body, foreground="#666", wraplength=900, justify="left",
                text="在上面的列表里点一行，这里就会列出该版本的全部下载链接"
                     "（编辑器安装包 + Android / iOS / WebGL 等平台模块），"
                     "每条链接都有「打开」按钮，点一下即用浏览器开始下载。",
            ).pack(anchor="w", padx=6, pady=6)
            return

        for label, value in (
            ("版本", record["version"]),
            ("changeset", record["changeset"]),
            ("发布日期", record["releaseDate"]),
            ("Hub 链接", record["unity_hub"]),
        ):
            self._add_text_row(label, value)

        links = []
        if record["download_url"]:
            links.append(("编辑器安装包", record["download_url"]))
        modules = record.get("modules") or {}
        for key in sorted(modules):
            links.append(("模块 " + key, modules[key]))

        if links:
            ttk.Separator(self.detail_body, orient="horizontal").pack(
                fill="x", padx=6, pady=(6, 4)
            )
        for title, url in links:
            self._add_link_row(title, url)

    def _add_text_row(self, label, value):
        row = ttk.Frame(self.detail_body)
        row.pack(fill="x", padx=6, pady=1)
        ttk.Label(row, text=label + " :", width=11, anchor="w").pack(side="left")
        entry = ttk.Entry(row)
        entry.insert(0, value or "")
        entry.configure(state="readonly")
        entry.pack(side="left", fill="x", expand=True)

    def _add_link_row(self, title, url):
        row = ttk.Frame(self.detail_body)
        row.pack(fill="x", padx=6, pady=2)

        ttk.Button(
            row, text="打开", width=5, command=lambda u=url: self._open_url(u),
        ).pack(side="left")
        ttk.Button(
            row, text="复制", width=5, command=lambda u=url: self._copy(u),
        ).pack(side="left", padx=(4, 8))
        ttk.Label(row, text=title, width=16, anchor="w").pack(side="left")

        entry = ttk.Entry(row)
        entry.insert(0, url)
        entry.configure(state="readonly")
        entry.pack(side="left", fill="x", expand=True)

    def _open_url(self, url):
        webbrowser.open(url)
        self.status_var.set("已用浏览器打开：" + url)

    # ---------- 查询 ----------

    def on_query(self):
        version = self.version_var.get().strip()
        platform = self.platform_var.get()
        with_modules = self.modules_var.get()

        self.tree.delete(*self.tree.get_children())
        self.records = []
        self._render_detail(None)
        self.query_button.configure(state="disabled")
        self.status_var.set(
            "查询中…" if version
            else "未填版本号，正在拉取全部版本（1500+ 个），请稍候…"
        )

        threading.Thread(
            target=self._worker, args=(version, platform, with_modules), daemon=True,
        ).start()

    def _worker(self, version, platform, with_modules):
        try:
            records = query_records(version, platform, with_modules)
        except Exception as exc:  # 把任何异常反馈到界面，而不是让线程静默死掉
            message = "{}: {}".format(type(exc).__name__, exc)
            self.root.after(0, lambda msg=message: self._on_error(msg))
            return
        self.root.after(0, lambda recs=records: self._on_done(recs))

    def _on_done(self, records):
        self.query_button.configure(state="normal")
        self.records = records

        if not records:
            self.status_var.set("没有找到匹配的版本，请检查版本号写法（f1 要小写）")
            return

        for record in records:
            self.tree.insert("", "end", values=(
                record["version"],
                record["changeset"],
                record["releaseDate"],
                format_status(record),
                record["download_url"] or "",
            ))
        self.status_var.set(
            "共 {} 个版本（平台 {}）；点一行看它的全部下载链接".format(
                len(records), self.platform_var.get()
            )
        )

    def _on_error(self, message):
        self.query_button.configure(state="normal")
        self.status_var.set("查询失败：" + message)
        messagebox.showerror("查询失败", message)

    # ---------- 交互 ----------

    def selected_record(self):
        selection = self.tree.selection()
        if not selection:
            return None
        index = self.tree.index(selection[0])
        if 0 <= index < len(self.records):
            return self.records[index]
        return None

    def on_select(self, _event=None):
        self._render_detail(self.selected_record())

    def _copy(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_var.set("已复制：" + text)

    def on_copy_url(self):
        record = self.selected_record()
        if not record or not record["download_url"]:
            self.status_var.set("请先在列表里选中一行")
            return
        self._copy(record["download_url"])

    def on_copy_changeset(self):
        record = self.selected_record()
        if not record or not record["changeset"]:
            self.status_var.set("请先在列表里选中一行")
            return
        self._copy(record["changeset"])

    def on_open(self, _event=None):
        record = self.selected_record()
        if not record or not record["download_url"]:
            self.status_var.set("请先在列表里选中一行")
            return
        self._open_url(record["download_url"])

    def on_export_csv(self):
        if not self.records:
            self.status_var.set("还没有可导出的结果，请先查询")
            return

        path = filedialog.asksaveasfilename(
            title="导出 CSV",
            defaultextension=".csv",
            initialfile="unity_versions.csv",
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")],
        )
        if not path:
            return

        try:
            ud.export_csv(self.records, path, self.modules_var.get())
        except Exception as exc:
            messagebox.showerror("导出失败", "{}: {}".format(type(exc).__name__, exc))
            return
        self.status_var.set("已导出：" + path)


def selftest():
    """不弹窗自检：验证查询逻辑与 Tk 环境。"""
    failures = []

    def check(name, condition, detail=""):
        print("[{}] {}{}".format("PASS" if condition else "FAIL", name,
                                 "  ->  " + detail if detail else ""))
        if not condition:
            failures.append(name)

    print("== 查询逻辑 ==")

    single = query_records("2020.3.29f1", "WINDOWS", False)
    check("单版本查询返回 1 条", len(single) == 1, "实际 {} 条".format(len(single)))
    if single:
        check("changeset 为 2ff179115da0",
              single[0]["changeset"] == "2ff179115da0", str(single[0]["changeset"]))
        check("Windows 链接为 UnitySetup64-*.exe",
              (single[0]["download_url"] or "").endswith(
                  "/Windows64EditorInstaller/UnitySetup64-2020.3.29f1.exe"),
              single[0]["download_url"] or "")

    series = query_records("2020.3", "WINDOWS", False)
    check("系列查询返回 51 条", len(series) == 51, "实际 {} 条".format(len(series)))

    mac = query_records("2020.3.29f1", "MAC_OS", False)
    check("MAC_OS 链接为 .pkg",
          bool(mac) and (mac[0]["download_url"] or "").endswith(".pkg"),
          mac[0]["download_url"] if mac else "(空)")

    with_modules = query_records("2020.3.29f1", "WINDOWS", True)
    modules = with_modules[0].get("modules") if with_modules else {}
    check("模块链接含 android",
          bool(modules) and "android" in modules,
          ",".join(sorted(modules or {})))

    print("== Tk 环境 ==")
    try:
        root = tk.Tk()
        root.withdraw()
        app = App(root)

        # 详情区按钮渲染：选中一条带模块的记录，检查是否生成了「打开」按钮
        app.records = with_modules
        app._render_detail(with_modules[0] if with_modules else None)
        root.update()

        buttons = [w for w in _walk(app.detail_body) if isinstance(w, ttk.Button)]
        entries = [w for w in _walk(app.detail_body) if isinstance(w, ttk.Entry)]
        expected = (1 if (with_modules and with_modules[0]["download_url"]) else 0) + len(modules)
        check("详情区生成了链接行按钮",
              len(buttons) == expected * 2,
              "按钮 {} 个 / 预期 {} 个（{} 条链接 × 打开+复制）".format(
                  len(buttons), expected * 2, expected))
        check("详情区保留了链接文字",
              len(entries) >= expected,
              "只读输入框 {} 个 / 预期至少 {} 个".format(len(entries), expected))

        root.destroy()
        check("窗口创建/销毁", True)
    except Exception as exc:
        check("窗口创建/销毁", False, "{}: {}".format(type(exc).__name__, exc))

    print()
    if failures:
        print("自检失败 {} 项：{}".format(len(failures), ", ".join(failures)))
        return 1
    print("自检全部通过")
    return 0


def _walk(widget):
    """递归遍历所有子控件。"""
    children = widget.winfo_children()
    for child in children:
        yield child
        for grandchild in _walk(child):
            yield grandchild


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--selftest" in argv:
        ud.setup_output_encoding()
        return selftest()

    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())

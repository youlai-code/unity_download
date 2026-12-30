**简体中文** | [English](README.en.md) · [下载桌面版](https://github.com/youlai-code/unity_download/releases/latest) · [命令行用法](#命令行用法) · [提交问题](https://github.com/youlai-code/unity_download/issues)

[![Unity 国际版下载地址获取工具，支持 Windows 和 macOS](docs/images/cover.jpg)](https://github.com/youlai-code/unity_download/releases/latest)

# Unity 国际版下载地址获取工具

输入 `2021.3.45f2` 查对应的编辑器安装包，或输入 `2021.3` 对比同一系列的版本。选中一行后，就能复制编辑器和 Android、iOS、WebGL 等构建模块的下载链接，或在浏览器中打开。

本工具由社区独立开发，通过 [Unity Release API](https://docs.unity.com/en-us/oas-release/1.0.0) 查询版本信息。浏览器负责下载，项目不托管 Unity 编辑器或模块安装包。

## 快速开始

在 [GitHub Releases](https://github.com/youlai-code/unity_download/releases/latest) 的 **Assets** 中下载适合你电脑的文件。桌面版无需另装 Python 或 Unity Hub。

| 运行工具的电脑 | 下载文件 | 启动方式 |
| --- | --- | --- |
| Windows 64 位 | [UnityDownloader.exe](https://github.com/youlai-code/unity_download/releases/latest/download/UnityDownloader.exe) | 双击运行 |
| Mac（Apple 芯片） | [UnityDownloader-macOS-arm64.zip](https://github.com/youlai-code/unity_download/releases/latest/download/UnityDownloader-macOS-arm64.zip) | 解压后打开 `.app` |
| Mac（Intel 芯片） | [UnityDownloader-macOS-x86_64.zip](https://github.com/youlai-code/unity_download/releases/latest/download/UnityDownloader-macOS-x86_64.zip) | 解压后打开 `.app` |

当前 Windows 版未进行发布者签名，macOS 版未使用 Apple Developer ID 签名或公证，首次运行时系统可能提示安全警告。

## 查找项目所需的版本

![Windows 上查询 2021.3 系列，选中 2021.3.45f2 后显示编辑器和模块链接](docs/images/unity-downloader.png)

1. 打开项目里的 `ProjectSettings/ProjectVersion.txt`，复制 `m_EditorVersion` 后面的完整版本号。只想浏览时，可以输入 `2021.3` 这样的系列号。
2. 选择**运行编辑器的电脑平台**。例如，在 Windows 上开发 Android 游戏，选 `WINDOWS` 并勾选「包含平台模块链接」。
3. 点击「查询」或按回车。点选结果行，核对完整版本号和修订号（changeset）。双击结果行会直接用浏览器打开编辑器链接。

![查询栏标注，依次填写版本号、平台、模块选项并点击查询](docs/images/query.png)

4. 在「详情」里找到「编辑器安装包」或需要的模块。点该行「打开」开始下载，或点「复制」获取完整地址。向下滚动可查看更多模块。
5. 需要把结果分享给团队时，点击「导出 CSV」保存本次查询的全部记录。底部的「复制选中下载链接」只复制编辑器地址。

![详情区标注，分别定位修订号、编辑器安装包、Android 模块和 CSV 导出按钮](docs/images/downloads.png)

> 桌面版固定查询 `X86_64` 编辑器，即使工具本身运行在 Apple 芯片上也是如此。要查找原生 Apple 芯片版编辑器，请用下方的 `MAC_OS` 和 `ARM64` 命令。不同版本可用的平台、架构和模块以 API 返回为准。

## 从源码运行

Linux 用户、命令行用户和开发者可以[下载源码 ZIP](https://github.com/youlai-code/unity_download/archive/refs/heads/main.zip) 并解压，或使用 Git 获取项目。建议使用 [Python 3.12](https://www.python.org/downloads/) 或更新版本。命令行只用标准库，桌面界面还需要 Tkinter。

```bash
git clone https://github.com/youlai-code/unity_download.git
cd unity_download
```

在包含两个 `.py` 文件的目录中运行下面的命令。Windows 也可以双击 `run_gui.bat`，macOS 和 Linux 可将命令中的 `python` 换为 `python3`。

```bash
python unity_downloader_gui.py
```

## 命令行用法

```bash
# 查 Windows 编辑器和匹配的构建模块
python unity_downloader.py -v 2021.3.45f2 --modules

# 查 Apple 芯片版 macOS 编辑器
python unity_downloader.py -v 2022.3.21f1 -p MAC_OS -a ARM64

# 查 Linux 编辑器
python unity_downloader.py -v 2021.3.45f2 -p LINUX

# 导出同一系列的 LTS 版本和模块，CSV 适合表格查看，JSON 适合脚本处理
python unity_downloader.py -v 2021.3 --lts --modules --csv versions.csv --json versions.json

# 只保存编辑器链接，每行一个
python unity_downloader.py -v 2021.3 --urls > urls.txt
```

运行 `python unity_downloader.py -v 2021.3.45f2` 的输出示例

```text
2021.3.45f2  [LTS, 已停止支持]
    changeset : 88f88f591b2e
    发布日期  : 2025-10-03
    下载地址  : https://download.unity3d.com/download_unity/88f88f591b2e/Windows64EditorInstaller/UnitySetup64-2021.3.45f2.exe
    Hub 链接  : unityhub://2021.3.45f2/88f88f591b2e

共 1 个版本（平台 WINDOWS）
```

| 参数 | 用途 |
| --- | --- |
| `-v` / `--version` | 指定完整版本号或前缀，区分大小写 |
| `--all` | 未指定版本时显式查询全部版本，需多次分页请求 |
| `-p` / `--platform` | `WINDOWS`（默认）、`MAC_OS`、`LINUX` |
| `-a` / `--arch` | `X86_64`（默认）、`ARM64` |
| `--lts` | 筛选 LTS 版本，包含已停止支持的版本 |
| `--modules` | 在结果中加入可用的平台模块链接 |
| `--urls` | 仅列出编辑器地址，不列出模块地址 |
| `--csv FILE` | 导出带 UTF-8 BOM 的 CSV，可用 Excel 打开 |
| `--json FILE` | 导出 UTF-8 JSON |

## 数据来源与常见问题

**链接是怎么找到的？** [查询逻辑](unity_downloader.py) 每页请求 25 条记录，再按版本前缀筛选。程序从 `shortRevision` 读取修订号，优先采用 `downloads` 中匹配平台的 URL。若没有匹配项，会尝试其他可用 URL。若接口未提供任何地址，则按平台和修订号拼接备用路径。备用地址未经下载验证，请核对平台、架构和文件名，必要时对照 [Unity 编辑器发布存档](https://unity.com/releases/editor/archive)。

**查不到或请求失败？** 检查 `f1`、`f2` 的大小写、目标平台和架构，以及网络能否访问 `services.api.unity.com`。桌面版留空会拉取全部版本，建议优先指定版本号。[接口文档](https://docs.unity.com/en-us/oas-release/1.0.0) 列出的每个端点限额为每秒 10 次、每 30 分钟 1000 次。遇到 HTTP 429 请暂停请求，稍后再试。

**双击脚本没有反应？** 在项目目录运行 `python unity_downloader_gui.py` 查看错误。两个 Python 文件要放在同一目录。`python -m tkinter` 可检查图形环境。若缺少 Tkinter，请安装对应 Python 版本的 Tk 支持，或直接使用命令行。

## 开发与自检

[桌面版](unity_downloader_gui.py) 和命令行共用查询与导出逻辑。以下自检需要联网和可用的图形环境，会检查版本、平台、模块链接及界面控件。最后显示「自检全部通过」表示成功。

```bash
python unity_downloader_gui.py --selftest
```

如需自行生成 Windows 单文件程序，在 Windows 上执行以下命令，输出为 `dist/UnityDownloader.exe`。仅打包时需要 PyInstaller。

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name UnityDownloader unity_downloader_gui.py
```

欢迎提交 Issue 或 Pull Request。报告问题时请注明操作系统、Python 版本、查询参数和错误信息，隐去个人路径与账号信息。

## 许可证与商标

项目原创代码及配套文档采用 [MIT 许可证](LICENSE)。该许可不涵盖 Unity 编辑器、模块、商标或第三方服务。下载、安装和使用相关软件时，请遵守适用的 [Unity 服务条款](https://unity.com/legal/terms-of-service)及软件许可。

本项目为独立开发的非官方工具，未获 Unity Technologies 或其关联公司赞助，与其无隶属关系。

This project is not sponsored by or affiliated with Unity Technologies or its affiliates. Unity is a trademark or registered trademark of Unity Technologies or its affiliates in the U.S. and elsewhere.

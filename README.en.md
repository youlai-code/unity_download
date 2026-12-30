[简体中文](README.md) | **English** · [Download the app](https://github.com/youlai-code/unity_download/releases/latest) · [Command line](#command-line) · [Report an issue](https://github.com/youlai-code/unity_download/issues)

[![Unity Editor Download Finder for Windows and macOS](docs/images/cover-en.jpg)](https://github.com/youlai-code/unity_download/releases/latest)

# Unity Editor Download Finder

Find official download links for the international version of the Unity Editor and matching build modules such as Android, iOS, and WebGL. Enter `2021.3.45f2` for a specific release or `2021.3` to compare versions in the same series.

This independent tool reads release information from the [Unity Release API](https://docs.unity.com/en-us/oas-release/1.0.0). Your browser handles downloads. The project does not host Unity installers or modules.

## Quick start

Choose the file for the computer that will run the tool. The desktop app works without a separate Python or Unity Hub installation. You can also find these files under **Assets** on the [latest release](https://github.com/youlai-code/unity_download/releases/latest).

| Computer | Download | Launch |
| --- | --- | --- |
| Windows x64 | [UnityDownloader.exe](https://github.com/youlai-code/unity_download/releases/latest/download/UnityDownloader.exe) | Double-click the executable |
| Mac with Apple silicon | [UnityDownloader-macOS-arm64.zip](https://github.com/youlai-code/unity_download/releases/latest/download/UnityDownloader-macOS-arm64.zip) | Unzip and open the app |
| Intel Mac | [UnityDownloader-macOS-x86_64.zip](https://github.com/youlai-code/unity_download/releases/latest/download/UnityDownloader-macOS-x86_64.zip) | Unzip and open the app |

Windows builds lack a publisher signature. The macOS builds have no Apple Developer ID signature or notarization. Your operating system may display a warning on first launch.

## Find the right version for your project

The app currently uses Simplified Chinese. The steps below include the labels you’ll see on screen.

![The Windows app lists the 2021.3 series and shows downloads for the selected version, 2021.3.45f2](docs/images/unity-downloader.png)

1. Open `ProjectSettings/ProjectVersion.txt` in your Unity project. Copy the value of `m_EditorVersion` into **版本号** (Version). To browse a release series, enter a prefix such as `2021.3`.
2. Under **平台** (Platform), choose the operating system that will run the Editor. For example, to build an Android game on Windows, select `WINDOWS` and check **包含平台模块链接** (Include module links).
3. Click **查询** (Search) or press Enter. Select a row and check the full version and changeset. Double-clicking a row opens the Editor installer link in your browser.

![Search controls from left to right — version, platform, module links, and search](docs/images/query.png)

4. Under **详情** (Details), find **编辑器安装包** (Editor installer) or a module. Click **打开** (Open) or **复制** (Copy) on that row. Scroll down for more modules.
5. Click **导出 CSV** (Export CSV) to save all results. The bottom **复制选中下载链接** button copies only the selected Editor link.

![The details pane shows the version and changeset, Editor installer, Android module, and CSV export](docs/images/downloads.png)

> The desktop app always queries `X86_64` Editor builds, even when the app itself runs on Apple silicon. For a native Apple silicon Editor, use the [command-line example](#command-line) with `MAC_OS` and `ARM64`. Available builds and modules vary by release.

## Run from source

For Linux, command-line use, or development, [download and extract the source ZIP](https://github.com/youlai-code/unity_download/archive/refs/heads/main.zip) or clone the repository. We recommend [Python 3.12](https://www.python.org/downloads/) or later. The CLI uses only the standard library. The desktop interface also requires Tkinter.

```bash
git clone https://github.com/youlai-code/unity_download.git
cd unity_download
```

Run the following command from the directory containing both Python files. On Windows, you can also double-click `run_gui.bat`. On macOS and Linux, use `python3` if needed.

```bash
python unity_downloader_gui.py
```

## Command line

```bash
# Windows Editor and matching platform modules
python unity_downloader.py -v 2021.3.45f2 --modules

# Native macOS Editor for Apple silicon
python unity_downloader.py -v 2022.3.21f1 -p MAC_OS -a ARM64

# Linux Editor
python unity_downloader.py -v 2021.3.45f2 -p LINUX

# Export LTS releases and module links to CSV and JSON
python unity_downloader.py -v 2021.3 --lts --modules --csv versions.csv --json versions.json

# Save only Editor URLs, one per line
python unity_downloader.py -v 2021.3 --urls > urls.txt
```

The CLI prints status messages in Chinese. For a language-independent result, run `python unity_downloader.py -v 2021.3.45f2 --urls` to get the installer URL.

```text
https://download.unity3d.com/download_unity/88f88f591b2e/Windows64EditorInstaller/UnitySetup64-2021.3.45f2.exe
```

| Option | Purpose |
| --- | --- |
| `-v` / `--version` | Match a full version or a case-sensitive prefix |
| `--all` | Fetch all releases when no version is specified. This requires multiple requests. |
| `-p` / `--platform` | Choose `WINDOWS` (default), `MAC_OS`, or `LINUX` |
| `-a` / `--arch` | Choose `X86_64` (default) or `ARM64` |
| `--lts` | Include only LTS releases, even those that have reached end of support |
| `--modules` | Include available platform module links |
| `--urls` | Print only Editor URLs, excluding module URLs |
| `--csv FILE` | Export CSV with a UTF-8 BOM for Excel |
| `--json FILE` | Export UTF-8 JSON |

## Data source and troubleshooting

**How does the tool choose an installer?** The [query code](unity_downloader.py) fetches 25 releases per page, filters by version prefix, and reads the changeset from `shortRevision`. It prefers a URL matching the requested platform. If none matches, it tries the first available URL. If there are no URLs, it builds a fallback link from the platform, version, and changeset. Check the filename, platform, and architecture before downloading. You can cross-check unverified links in the [Unity Editor archive](https://unity.com/releases/editor/archive).

**Getting an error or no results?** Check the case of suffixes such as `f1`, the platform and architecture, and access to `services.api.unity.com`. Leaving the version field blank fetches the entire catalog. The [API documentation](https://docs.unity.com/en-us/oas-release/1.0.0) lists limits of 10 requests per second and 1,000 requests per 30 minutes per endpoint. If you see HTTP 429, pause and try again later.

**The launch script does nothing.** Run `python unity_downloader_gui.py` from the source directory to see the error. Keep both Python files together. Run `python -m tkinter` to check Tk support. If it’s missing, install the Tk package for your Python version or use the CLI.

## Development and testing

The [desktop app](unity_downloader_gui.py) and CLI share query and export code. The self-test needs internet access and a graphical session. It checks release data, platform URLs, module links, and GUI controls. The final message `自检全部通过` means all checks passed.

```bash
python unity_downloader_gui.py --selftest
```

To build a standalone Windows executable at `dist/UnityDownloader.exe`, run these commands on Windows. PyInstaller is only required for packaging.

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --noconsole --name UnityDownloader unity_downloader_gui.py
```

Issues and pull requests are welcome. When reporting a problem, include your operating system, Python version if applicable, query options, and error message. Remove personal paths and account details first.

## License and trademarks

The [MIT License](LICENSE) covers the project's original code and documentation. It grants no rights to the Unity Editor, modules, trademarks, or third-party services. Follow the [Unity Terms of Service](https://unity.com/legal/terms-of-service) and applicable software licenses when downloading, installing, or using the software.

This project is not sponsored by or affiliated with Unity Technologies or its affiliates. Unity is a trademark or registered trademark of Unity Technologies or its affiliates in the U.S. and elsewhere.

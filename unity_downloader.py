#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unity 编辑器下载地址查询工具
============================

数据来源：Unity 官方 Releases API
    https://services.api.unity.com/unity/editor/release/v1/releases

只依赖 Python 标准库，Python 3.7+ 即可运行，不需要安装任何第三方包。

用法示例
--------
    python unity_downloader.py -v 2020.3.29f1        # 只查这一个版本
    python unity_downloader.py -v 2020.3             # 列出 2020.3 系列全部版本
    python unity_downloader.py --all                 # 列出全部版本（1500+ 个，较慢）
    python unity_downloader.py -v 2021.3 --lts       # 只看 2021.3 系列里的 LTS
    python unity_downloader.py -v 2020.3 --modules   # 附带 Android/iOS/WebGL 等模块链接
    python unity_downloader.py -v 2020.3 -p MAC_OS   # 查 macOS 安装包
    python unity_downloader.py -v 2020.3 --csv unity.csv
    python unity_downloader.py -v 2020.3 --urls > urls.txt
"""

import argparse
import csv
import http.client
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://services.api.unity.com/unity/editor/release/v1/releases"
DOWNLOAD_HOST = "https://download.unity3d.com/download_unity"
PAGE_SIZE = 25
REQUEST_ATTEMPTS = 3

# 官方下载地址的路径模板（API 没有返回 url 时用于本地拼装）
PLATFORM_PATHS = {
    "WINDOWS": "Windows64EditorInstaller/UnitySetup64-{version}.exe",
    "MAC_OS": "MacEditorInstaller/Unity-{version}.pkg",
    "LINUX": "LinuxEditorInstaller/Unity-{version}.tar.xz",
}


def http_get_json(url, params, timeout=60, attempts=REQUEST_ATTEMPTS):
    """带重试的 JSON GET。

    Unity 这个接口偶发会直接断开连接（http.client.RemoteDisconnected），
    连续分页请求时更容易撞上，重试几次即可恢复。
    """
    full_url = url + "?" + urllib.parse.urlencode(params)
    last_error = None

    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(
            full_url,
            headers={"User-Agent": "unity-downloader/1.0", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError:
            raise  # 4xx/5xx 是明确的接口答复，重试没有意义
        except (urllib.error.URLError, http.client.HTTPException, OSError,
                TimeoutError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(1.5 * attempt)

    raise last_error


def fetch_releases(version, platform, architecture, quiet=True):
    """分页拉取版本列表，返回 API 原始的 release 对象列表。"""
    releases = []
    offset = 0
    while True:
        params = {
            "limit": PAGE_SIZE,
            "offset": offset,
            "platform": platform,
            "architecture": architecture,
        }
        if version:
            params["version"] = version

        data = http_get_json(API_BASE, params)
        page = data.get("results") or []
        releases.extend(page)

        total = int(data.get("total") or 0)
        if not quiet and total > PAGE_SIZE:
            print(
                "  已拉取 {}/{} ...".format(min(len(releases), total), total),
                file=sys.stderr,
            )

        offset += PAGE_SIZE
        if not page or offset >= total:
            break
    return releases


def version_matches(actual, wanted):
    """API 的 version 参数是模糊匹配，这里再做一次本地校验。"""
    if not wanted:
        return True
    return actual == wanted or actual.startswith(wanted)


def fallback_editor_url(version, changeset, platform):
    """已知 changeset 时按官方路径规则本地拼装下载地址。"""
    template = PLATFORM_PATHS.get(platform)
    if not version or not changeset or not template:
        return None
    return "{}/{}/{}".format(DOWNLOAD_HOST, changeset, template.format(version=version))


def pick_editor_url(release, platform):
    for item in release.get("downloads") or []:
        if item.get("platform") == platform and item.get("url"):
            return item["url"]
    for item in release.get("downloads") or []:
        if item.get("url"):
            return item["url"]
    return fallback_editor_url(
        release.get("version"), release.get("shortRevision"), platform
    )


def platform_modules(release):
    """取出 Android / iOS / WebGL 等平台模块的下载地址。"""
    modules = []
    for item in release.get("downloads") or []:
        for module in item.get("modules") or []:
            if module.get("category") == "PLATFORM" and module.get("url"):
                modules.append(module)
    return modules


def to_records(releases, platform, with_modules):
    records = []
    for release in releases:
        record = {
            "version": release.get("version"),
            "changeset": release.get("shortRevision"),
            "releaseDate": (release.get("releaseDate") or "")[:10],
            "stream": release.get("stream") or "",
            "supportEnded": bool(release.get("hasSupportEnded")),
            "download_url": pick_editor_url(release, platform),
            "unity_hub": release.get("unityHubDeepLink") or "",
        }
        if with_modules:
            record["modules"] = {
                module.get("id") or "?": module.get("url") for module in platform_modules(release)
            }
        records.append(record)
    return records


def print_records(records):
    for record in records:
        tags = []
        if record["stream"]:
            tags.append(record["stream"])
        if record["supportEnded"]:
            tags.append("已停止支持")
        suffix = "  [" + ", ".join(tags) + "]" if tags else ""

        print("{}{}".format(record["version"], suffix))
        print("    changeset : {}".format(record["changeset"]))
        if record["releaseDate"]:
            print("    发布日期  : {}".format(record["releaseDate"]))
        print("    下载地址  : {}".format(record["download_url"] or "(无)"))
        if record["unity_hub"]:
            print("    Hub 链接  : {}".format(record["unity_hub"]))
        for module_id, module_url in (record.get("modules") or {}).items():
            print("      模块 {:<26} {}".format(module_id, module_url or ""))
        print("")


def export_json(records, path):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, indent=2)


def export_csv(records, path, with_modules):
    fields = [
        "version",
        "changeset",
        "releaseDate",
        "stream",
        "supportEnded",
        "download_url",
        "unity_hub",
    ]
    if with_modules:
        fields.append("modules")

    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for record in records:
            row = dict(record)
            if with_modules:
                row["modules"] = "; ".join(
                    "{}={}".format(key, value)
                    for key, value in (record.get("modules") or {}).items()
                )
            writer.writerow(row)


def build_parser():
    parser = argparse.ArgumentParser(
        description="查询 Unity 各版本的官方下载地址（数据来自 Unity Releases API）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  python unity_downloader.py -v 2020.3\n"
            "  python unity_downloader.py -v 2020.3.29f1\n"
            "  python unity_downloader.py -v 2021.3 --lts --modules\n"
            "  python unity_downloader.py -v 2020.3 --csv unity.csv\n"
            "  python unity_downloader.py -v 2020.3 --urls\n"
            "  python unity_downloader.py --all\n"
        ),
    )
    parser.add_argument(
        "-v", "--version",
        help="版本号或系列，如 2020.3 或 2020.3.29f1",
    )
    parser.add_argument(
        "--all", action="store_true",
        help="列出全部版本（1500+ 个，较慢）；不指定 -v 时必须显式加这个参数",
    )
    parser.add_argument(
        "-p", "--platform", default="WINDOWS", choices=sorted(PLATFORM_PATHS),
        help="目标平台，默认 WINDOWS",
    )
    parser.add_argument(
        "-a", "--arch", default="X86_64", choices=["X86_64", "ARM64"],
        help="架构，默认 X86_64（macOS 可填 ARM64）",
    )
    parser.add_argument("--lts", action="store_true", help="只显示 LTS 版本")
    parser.add_argument(
        "--modules", action="store_true",
        help="附带 Android / iOS / WebGL 等平台模块的下载地址",
    )
    parser.add_argument(
        "--urls", action="store_true",
        help="只输出编辑器下载地址，每行一个（方便重定向到文件）",
    )
    parser.add_argument("--json", dest="json_path", metavar="FILE", help="导出 JSON 到文件")
    parser.add_argument("--csv", dest="csv_path", metavar="FILE", help="导出 CSV 到文件")
    return parser


def setup_output_encoding():
    """stdout/stderr 被重定向到管道或文件时改用 UTF-8 输出。

    交互式终端下保持 Python 默认（跟随控制台代码页），这样在 cp936 与 UTF-8
    终端里都能正常显示中文；重定向场景固定 UTF-8，避免不同环境下的乱码。
    """
    for stream in (sys.stdout, sys.stderr):
        if stream is None:
            continue
        try:
            if not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None):
    setup_output_encoding()

    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.version and not args.all:
        parser.print_usage(sys.stderr)
        print(
            "错误：请用 -v 指定版本号或系列（例如 -v 2020.3），"
            "或用 --all 列出全部版本（1500+ 个，较慢）。",
            file=sys.stderr,
        )
        return 2

    try:
        releases = fetch_releases(
            args.version, args.platform, args.arch, quiet=not args.all
        )
    except urllib.error.HTTPError as exc:
        print("请求失败：HTTP {} {}".format(exc.code, exc.reason), file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print("网络错误：{}".format(exc.reason), file=sys.stderr)
        return 1
    except TimeoutError:
        print("请求超时，请检查网络。", file=sys.stderr)
        return 1

    releases = [
        release for release in releases
        if version_matches(release.get("version") or "", args.version)
    ]
    if args.lts:
        releases = [release for release in releases if release.get("stream") == "LTS"]

    if not releases:
        print("没有找到匹配的版本。", file=sys.stderr)
        return 1

    records = to_records(releases, args.platform, args.modules)

    if args.urls:
        for record in records:
            if record["download_url"]:
                print(record["download_url"])
    else:
        print_records(records)
        print("共 {} 个版本（平台 {}）".format(len(records), args.platform))

    if args.json_path:
        export_json(records, args.json_path)
        print("已导出 JSON: {}".format(args.json_path))
    if args.csv_path:
        export_csv(records, args.csv_path, args.modules)
        print("已导出 CSV : {}".format(args.csv_path))

    return 0


if __name__ == "__main__":
    sys.exit(main())

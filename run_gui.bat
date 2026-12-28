@echo off
rem 双击启动「Unity 下载地址查询」桌面程序（无控制台窗口）
cd /d "%~dp0"

rem 优先用本机安装的 Python 3.14；找不到就退回 PATH 里的 pythonw
set "PYW=%LOCALAPPDATA%\Programs\Python\Python314\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw"

start "" "%PYW%" "%~dp0unity_downloader_gui.py"

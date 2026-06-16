@echo off
chcp 65001 >nul
title Web Bug 本地实验服务器
echo ============================================
echo Web Bug / Web Beacon 本地实验服务器
echo 只监听 127.0.0.1:8000
echo 新增：脚本化像素 / Beacon API 实验
echo ============================================
echo.
python --version >nul 2>nul
if errorlevel 1 (
    echo 未检测到 python 命令。
    echo 请先安装 Python 3，并勾选 "Add Python to PATH"。
    echo 也可以尝试用 py -3 app.py 启动。
    pause
    exit /b 1
)
python app.py
pause

@echo off
chcp 65001 >nul
title 运维Agent - 智能构建打包工具
echo ================================================
echo 运维Agent - 智能构建打包工具
echo ================================================
echo.

:: 检查Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] 正在安装 Python...
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe' -OutFile '%temp%\python-installer.exe'"
    start /wait "" "%temp%\python-installer.exe" /quiet InstallAllUsers=1 PrependPath=1
    del "%temp%\python-installer.exe"
    echo [OK] Python 安装完成
    echo.
)

:: 提示输入项目路径
set /p PROJECT_PATH=请输入后端项目路径: 

:: 运行构建脚本
python build.py "%PROJECT_PATH%"

:: 保持窗口打开
echo.
echo ================================================
echo 按任意键退出...
pause >nul

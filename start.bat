@echo off
cd /d %~dp0
echo ==================================================
echo   AI 题目生成器
echo ==================================================
echo.
echo 正在启动服务...
echo.
python backend\main.py
if %errorlevel% neq 0 (
    echo.
    echo 启动失败，请确保已安装依赖：
    echo pip install -r backend\requirements.txt
    pause
)

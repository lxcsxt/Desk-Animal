@echo off
title 桌面幽灵
python "%~dp0ghost_pet.py"
if errorlevel 1 (
    echo.
    echo 请先安装依赖: pip install Pillow
    pause
)

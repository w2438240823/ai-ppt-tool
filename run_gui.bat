@echo off
chcp 65001 >nul
setlocal

python gui_app.py

if errorlevel 1 (
  echo.
  echo 启动失败，请先确认 Python 与依赖已安装：
  echo   pip install -r requirements.txt
  echo.
  pause
)

endlocal

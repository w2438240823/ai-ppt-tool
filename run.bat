@echo off
chcp 65001 >nul
setlocal

echo ================================
echo 商业化 AI 智能 PPT 工具 一键菜单
echo ================================
echo 1. 解析PPT内容（输出JSON）
echo 2. 全局格式修复（输出PPT）
echo 3. 页面布局重排（输出PPT）
echo 4. 批量AI文案优化（输出JSON）
echo 5. 全流程优化（输出PPT）
echo.
set /p MODE=请输入模式编号(1-5): 
set /p INPUT=请输入PPT文件路径（例如 samples\demo.pptx）: 

if "%MODE%"=="1" (
  python main.py --mode parse --input "%INPUT%"
  goto :end
)
if "%MODE%"=="2" (
  python main.py --mode format --input "%INPUT%"
  goto :end
)
if "%MODE%"=="3" (
  python main.py --mode layout --input "%INPUT%"
  goto :end
)
if "%MODE%"=="4" (
  echo 注意：请先配置 LLM_API_KEY / LLM_MODEL / LLM_API_URL 环境变量。
  python main.py --mode ai-batch --input "%INPUT%"
  goto :end
)
if "%MODE%"=="5" (
  set /p ENABLE_AI=是否启用AI改写？(y/n): 
  if /i "%ENABLE_AI%"=="y" (
    python main.py --mode full --input "%INPUT%" --enable-ai
  ) else (
    python main.py --mode full --input "%INPUT%"
  )
  goto :end
)

echo 模式输入无效，请重新运行 run.bat

:end
echo.
pause
endlocal

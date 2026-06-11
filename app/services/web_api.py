"""
Web API服务（FastAPI）。

提供RESTful API接口，支持远程调用PPT处理功能。
"""

from __future__ import annotations

import os
import uuid
import shutil
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from app.core.pipeline import PipelineConfig, PptOptimizationPipeline
from app.core.theme_manager import list_themes, get_theme


app = FastAPI(
    title="AI PPT Optimization API",
    description="商业化AI智能PPT修改工具 - Web API服务",
    version="1.0.0",
)

# 临时文件目录
UPLOAD_DIR = Path("uploads")
OUTPUT_DIR = Path("output/api")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ========== 数据模型 ==========

class ProcessRequest(BaseModel):
    """处理请求模型。"""
    mode: str = "full"
    enable_ai: bool = False
    theme: str = "classic_blue"
    enable_visual_feedback: bool = True
    max_iterations: int = 3
    enable_pdf_parsing: bool = False
    enable_image_generation: bool = False
    enable_evaluation: bool = True


class ProcessResponse(BaseModel):
    """处理响应模型。"""
    task_id: str
    status: str
    message: str
    output_url: Optional[str] = None


class ThemeInfo(BaseModel):
    """主题信息。"""
    name: str
    display_name: str
    description: str


# ========== API端点 ==========

@app.get("/")
def root():
    """根路径。"""
    return {
        "service": "AI PPT Optimization API",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/themes", response_model=List[ThemeInfo])
def get_available_themes():
    """获取可用主题列表。"""
    themes = list_themes()
    return [ThemeInfo(**theme) for theme in themes]


@app.post("/process", response_model=ProcessResponse)
async def process_ppt(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
):
    """
    上传并处理PPT文件。
    
    - **file**: PPT文件（.pptx）
    """
    # 验证文件类型
    if not file.filename.endswith(".pptx"):
        raise HTTPException(status_code=400, detail="Only .pptx files are supported")
    
    # 生成任务ID
    task_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存上传文件
    input_path = UPLOAD_DIR / f"{task_id}_{timestamp}.pptx"
    try:
        with open(input_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    
    # 生成输出路径
    output_filename = f"{task_id}_optimized.pptx"
    output_path = OUTPUT_DIR / output_filename
    
    # 创建配置
    cfg = PipelineConfig(
        input_path=str(input_path),
        output_path=str(output_path),
        enable_ai=False,  # API模式默认不启用AI（需要额外配置）
        theme_name="classic_blue",
    )
    
    # 异步处理
    def process_task():
        try:
            pipeline = PptOptimizationPipeline(cfg)
            pipeline.run()
        except Exception as e:
            print(f"[API] Processing failed: {e}")
    
    if background_tasks:
        background_tasks.add_task(process_task)
    else:
        process_task()
    
    return ProcessResponse(
        task_id=task_id,
        status="processing",
        message="PPT processing started",
        output_url=f"/download/{task_id}",
    )


@app.get("/download/{task_id}")
def download_result(task_id: str):
    """
    下载处理结果。
    
    - **task_id**: 任务ID
    """
    # 查找输出文件
    output_files = list(OUTPUT_DIR.glob(f"{task_id}_*.pptx"))
    
    if not output_files:
        raise HTTPException(status_code=404, detail="Result not found or still processing")
    
    output_path = output_files[0]
    
    return FileResponse(
        path=str(output_path),
        filename=output_path.name,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )


@app.get("/status/{task_id}")
def check_status(task_id: str):
    """
    检查任务状态。
    
    - **task_id**: 任务ID
    """
    output_files = list(OUTPUT_DIR.glob(f"{task_id}_*.pptx"))
    
    if output_files:
        return {
            "task_id": task_id,
            "status": "completed",
            "output_url": f"/download/{task_id}",
        }
    else:
        return {
            "task_id": task_id,
            "status": "processing",
        }


@app.delete("/cleanup/{task_id}")
def cleanup_task(task_id: str):
    """
    清理任务文件。
    
    - **task_id**: 任务ID
    """
    # 删除输入文件
    input_files = list(UPLOAD_DIR.glob(f"{task_id}_*.pptx"))
    for f in input_files:
        f.unlink(missing_ok=True)
    
    # 删除输出文件
    output_files = list(OUTPUT_DIR.glob(f"{task_id}_*.pptx"))
    for f in output_files:
        f.unlink(missing_ok=True)
    
    return {"status": "cleaned", "task_id": task_id}


@app.get("/health")
def health_check():
    """健康检查。"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


# ========== 启动命令 ==========

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

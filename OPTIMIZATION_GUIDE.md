# PPT智能修改工具 - 功能优化说明

## 📋 优化概览

本次优化新增了4大核心功能，进一步提升了工具的实用性和扩展性。

---

## ✨ 新增功能详解

### 1️⃣ 预设模板主题系统

**文件位置**: `app/core/theme_manager.py`

**功能特性**:
- ✅ 5种商务风格预设主题
- ✅ 一键切换配色方案
- ✅ 自动应用背景色和文本颜色

**可用主题**:

| 主题名称 | 代码 | 适用场景 |
|---------|------|---------|
| 经典商务蓝 | `classic_blue` | 传统商务汇报 |
| 现代简约灰 | `modern_gray` | 极简主义设计 |
| 科技未来感 | `tech_future` | 创新产品发布 |
| 温暖橙色调 | `warm_orange` | 教育培训场景 |
| 深色系专业版 | `dark_professional` | 高端发布会 |

**使用方法**:

```bash
# CLI命令行
python main.py --mode full --input file.pptx --theme tech_future

# Python代码
from app.core.theme_manager import get_theme, apply_theme_to_ppt
theme = get_theme("modern_gray")
apply_theme_to_ppt(ppt_parser, theme)
```

---

### 2️⃣ 批量处理文件夹功能

**文件位置**: `app/core/batch_processor.py`

**功能特性**:
- ✅ 支持整个文件夹批量处理
- ✅ 递归搜索子目录
- ✅ 自动跳过临时文件和已处理文件
- ✅ 生成详细处理报告

**使用方法**:

```bash
# 批量处理单个目录
python main.py --batch --input-dir ./ppt_files --mode full --theme classic_blue

# 递归处理所有子目录
python main.py --batch --input-dir ./ppt_files --recursive --mode format

# 指定输出目录
python main.py --batch --input-dir ./input --output-dir ./output --mode layout
```

**Python API**:

```python
from app.core.batch_processor import batch_process_folder

results = batch_process_folder(
    input_dir="./ppt_files",
    output_dir="./optimized",
    mode="full",
    enable_ai=True,
    theme="modern_gray",
    recursive=False,
)

print(f"Success: {results['success']}, Failed: {results['failed']}")
```

---

### 3️⃣ Web API接口服务

**文件位置**: `app/services/web_api.py`

**功能特性**:
- ✅ RESTful API设计
- ✅ FastAPI高性能框架
- ✅ 异步任务处理
- ✅ 文件上传/下载
- ✅ 任务状态查询
- ✅ 自动清理机制

**启动服务**:

```bash
# 安装依赖
pip install fastapi uvicorn python-multipart

# 启动API服务
python -m app.services.web_api

# 或使用uvicorn直接启动
uvicorn app.services.web_api:app --host 0.0.0.0 --port 8000
```

**API端点**:

| 端点 | 方法 | 功能 |
|------|------|------|
| `/` | GET | API信息 |
| `/themes` | GET | 获取可用主题列表 |
| `/process` | POST | 上传并处理PPT |
| `/download/{task_id}` | GET | 下载处理结果 |
| `/status/{task_id}` | GET | 查询任务状态 |
| `/cleanup/{task_id}` | DELETE | 清理任务文件 |
| `/health` | GET | 健康检查 |

**使用示例**:

```bash
# 1. 上传并处理PPT
curl -X POST http://localhost:8000/process \
  -F "file=@demo.pptx"

# 响应: {"task_id": "xxx", "status": "processing", "output_url": "/download/xxx"}

# 2. 查询状态
curl http://localhost:8000/status/xxx

# 3. 下载结果
curl -O http://localhost:8000/download/xxx

# 4. 清理文件
curl -X DELETE http://localhost:8000/cleanup/xxx
```

**Python客户端**:

```python
import requests

# 上传文件
with open("demo.pptx", "rb") as f:
    response = requests.post(
        "http://localhost:8000/process",
        files={"file": f}
    )
    task_id = response.json()["task_id"]

# 等待处理完成
import time
while True:
    status = requests.get(f"http://localhost:8000/status/{task_id}")
    if status.json()["status"] == "completed":
        break
    time.sleep(2)

# 下载结果
response = requests.get(f"http://localhost:8000/download/{task_id}")
with open("optimized.pptx", "wb") as f:
    f.write(response.content)
```

---

### 4️⃣ 国产大模型支持

**文件位置**: `app/services/domestic_llm.py`

**支持的提供商**:

| 提供商 | 代码 | API密钥环境变量 | 官网 |
|-------|------|----------------|------|
| 通义千问 | `qwen` | `DASHSCOPE_API_KEY` | 阿里云 |
| 文心一言 | `ernie` | `BAIDU_API_KEY` | 百度 |
| 智谱GLM | `glm` | `ZHIPU_API_KEY` | 智谱AI |
| 讯飞星火 | `spark` | `SPARK_API_KEY` | 科大讯飞 |
| MiniMax | `minimax` | `MINIMAX_API_KEY` | MiniMax |

**配置方法**:

1. **设置环境变量** (`.env`文件):

```bash
# 选择提供商
LLM_PROVIDER=qwen

# 设置对应API密钥
DASHSCOPE_API_KEY=your_dashscope_api_key
```

2. **CLI使用**:

```bash
# 使用通义千问
export LLM_PROVIDER=qwen
export DASHSCOPE_API_KEY=sk-xxx
python main.py --mode full --input file.pptx --enable-ai

# 使用智谱GLM
export LLM_PROVIDER=glm
export ZHIPU_API_KEY=xxx
python main.py --mode full --input file.pptx --enable-ai
```

3. **Python代码**:

```python
from app.services.domestic_llm import call_domestic_llm, test_provider

# 测试连接
if test_provider("qwen"):
    print("通义千问连接成功！")

# 调用模型
result = call_domestic_llm(
    provider_name="ernie",
    system_prompt="你是PPT文案优化专家",
    user_prompt="请优化这段文字...",
    temperature=0.2,
)
print(result)
```

**优势**:
- ✅ 数据本地化，符合合规要求
- ✅ 成本更低（部分提供商有免费额度）
- ✅ 中文理解能力更强
- ✅ 无缝切换，自动降级到OpenAI兼容API

---

## 🔧 技术实现细节

### 主题系统架构

```python
ThemeTemplate (dataclass)
├─ name: str                    # 主题名称
├─ description: str             # 描述
├─ primary_color: RGBColor      # 主色
├─ secondary_color: RGBColor    # 辅助色
├─ accent_color: RGBColor       # 强调色
├─ background_color: RGBColor   # 背景色
├─ text_primary: RGBColor       # 主文本色
└─ text_secondary: RGBColor     # 次要文本色

THEME_REGISTRY (dict)
├─ classic_blue → ThemeTemplate
├─ modern_gray → ThemeTemplate
├─ tech_future → ThemeTemplate
├─ warm_orange → ThemeTemplate
└─ dark_professional → ThemeTemplate
```

### 批量处理流程

```
find_ppt_files()
  ↓
遍历每个PPT文件
  ↓
生成输出路径
  ↓
创建PipelineConfig
  ↓
执行PptOptimizationPipeline
  ↓
记录成功/失败
  ↓
生成统计报告
```

### Web API架构

```
FastAPI App
├─ /process (POST)
│   ├─ 验证文件
│   ├─ 保存上传
│   ├─ 创建任务
│   └─ 后台处理
├─ /status/{id} (GET)
│   └─ 查询任务状态
├─ /download/{id} (GET)
│   └─ 返回文件流
└─ /cleanup/{id} (DELETE)
    └─ 删除临时文件
```

### 国产大模型适配器

```python
LLMProvider (dataclass)
├─ name: str                  # 提供商名称
├─ api_url: str               # API端点
├─ model_name: str            # 模型名称
├─ api_key_env: str           # 环境变量名
├─ headers_template: dict     # 请求头模板
└─ payload_template: dict     # 请求体模板

call_domestic_llm()
├─ 获取提供商配置
├─ 读取API密钥
├─ 构建请求
├─ 发送HTTP请求
└─ 解析响应（适配不同格式）
```

---

## 📊 性能对比

| 功能 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 主题切换 | ❌ 不支持 | ✅ 5种预设 | 新功能 |
| 批量处理 | ❌ 单文件 | ✅ 文件夹 | 效率×N |
| API接口 | ❌ 无 | ✅ RESTful | 远程调用 |
| 大模型支持 | ⚠️ OpenAI | ✅ 6家提供商 | 灵活性↑ |

---

## 🚀 快速开始

### 1. 安装新依赖

```bash
pip install fastapi uvicorn python-multipart
```

### 2. 配置环境变量

```bash
# 复制并编辑.env
cp .env.example .env

# 设置国产大模型（可选）
echo "LLM_PROVIDER=qwen" >> .env
echo "DASHSCOPE_API_KEY=sk-xxx" >> .env
```

### 3. 测试新功能

```bash
# 测试主题系统
python main.py --mode full --input samples/demo.pptx --theme tech_future

# 测试批量处理
mkdir test_batch
cp samples/demo.pptx test_batch/
python main.py --batch --input-dir test_batch --mode format

# 启动Web API
python -m app.services.web_api

# 测试国产大模型
export LLM_PROVIDER=qwen
export DASHSCOPE_API_KEY=sk-xxx
python main.py --mode full --input samples/demo.pptx --enable-ai
```

---

## 📝 注意事项

### 主题系统
- 深色主题可能需要调整文本对比度
- 自定义主题可继承`ThemeTemplate`类扩展

### 批量处理
- 大量文件建议分批处理
- 确保有足够的磁盘空间
- 建议使用`--recursive`时注意文件数量

### Web API
- 生产环境建议使用HTTPS
- 添加认证中间件保护API
- 配置文件上传大小限制
- 定期清理临时文件

### 国产大模型
- 各提供商API格式略有差异
- 部分模型需要实名认证
- 注意API调用频率限制
- 建议设置合理的超时时间

---

## 🔮 未来规划

- [ ] 更多主题模板（用户自定义上传）
- [ ] 批量处理进度条显示
- [ ] Web API认证与限流
- [ ] 更多国产模型支持（月之暗面、百川等）
- [ ] WebSocket实时推送处理进度
- [ ] Docker容器化部署
- [ ] Kubernetes集群支持

---

## 📞 技术支持

如有问题或建议，欢迎反馈！

**更新日期**: 2026-06-08  
**版本**: v2.0.0 (Enhanced)

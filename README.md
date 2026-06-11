# 商业化 AI 智能 PPT 修改工具

基于 `Python + python-pptx` 的本地可运行工具，面向职场商务办公场景，自动完成文案、文字、排版、布局、视觉的克制化优化，并保持原生 `.pptx` 可二次编辑。

参考 [中科院 DeepPresenter](https://arxiv.org/abs/2504.13305) 论文设计，实现「生成 → 渲染 → 审视 → 修正」的视觉反馈迭代优化闭环。

## 核心设计原则

- 专业、克制、商用优先
- 严禁篡改核心业务信息、关键数据
- 全程编辑原生 PPT 元素，不破坏图片/图表/表格
- 输出仍为标准 `.pptx`，100% 可继续编辑

## 项目结构

```
├── main.py                      # 统一 CLI 入口
├── gui_app.py                   # 桌面 GUI（Tkinter）
├── run.bat                      # Windows CLI 一键菜单
├── run_gui.bat                  # Windows GUI 启动脚本
│
├── parse_ppt.py                 # 独立 PPT 解析脚本
├── format_ppt.py                # 独立格式修复脚本
├── layout_ppt.py                # 独立布局重排脚本
├── batch_ai_optimize.py         # 独立 AI 批量优化脚本
├── create_test_ppt.py           # 创建测试 PPT
│
├── app/                         # 核心模块
│   ├── core/                    # 核心处理模块
│   │   ├── ppt_parser.py        # PPT 解析器
│   │   ├── formatter.py         # 格式统一模块
│   │   ├── layout_engine.py     # 布局重排模块
│   │   ├── beautifier.py        # 视觉统一与美化导出
│   │   ├── pipeline.py          # 全流程编排
│   │   ├── batch_processor.py   # 批量处理工具
│   │   ├── theme_manager.py     # 预设主题系统（5 种商务风格）
│   │   ├── hq_renderer.py       # 高质量 PPT 渲染器（300 DPI）
│   │   ├── opencv_analyzer.py   # OpenCV 布局分析器
│   │   ├── visual_feedback.py   # 视觉反馈迭代优化系统
│   │   └── evaluator.py         # 增强评估系统（PPTEval）
│   ├── services/                # 外部服务模块
│   │   ├── ai_rewriter.py       # AI 文案改写服务（通用 LLM）
│   │   ├── enhanced_ai_rewriter.py  # 增强版 AI 生成器
│   │   ├── domestic_llm.py      # 国产大模型适配器（5 家）
│   │   ├── multimodal_ai.py     # 多模态 AI 视觉分析器
│   │   ├── pdf_parser.py        # PDF 解析工具（多种后端）
│   │   ├── image_generator.py   # 文生图功能（DALL-E/SD/CogView）
│   │   └── web_api.py           # Web API 服务（FastAPI）
│   └── rules/                   # 商用规则库
│       └── business_rules.py    # 颜色/字体/布局规则定义
│
├── samples/                     # 测试样例
│   └── demo.pptx
├── output/                      # 输出目录
├── requirements.txt             # Python 依赖
└── README.md                    # 本文件
```

## 快速开始

### 1) 安装依赖

```bash
pip install -r requirements.txt
```

### 2) 统一入口执行（推荐）

```bash
python main.py --mode full --input "samples/demo.pptx"
```

### 3) 启用 AI 文案优化（可选）

- 复制 `.env.example` 的变量到你的环境
- 设置 `LLM_ENABLED=true` 和 `LLM_API_KEY`
- 运行：

```bash
python main.py --mode full --input "samples/demo.pptx" --enable-ai
```

## 运行模式

| 模式 | 说明 | 输出格式 |
|------|------|----------|
| `parse` | 解析 PPT 文本与元素 | JSON |
| `format` | 全局格式修复 | PPTX |
| `layout` | 页面布局重排 | PPTX |
| `ai-batch` | 批量 AI 文案改写 | JSON |
| `full` | 全流程优化（文案+格式+布局+视觉） | PPTX |

示例：

```bash
python main.py --mode parse --input "samples/demo.pptx"
python main.py --mode format --input "samples/demo.pptx"
python main.py --mode layout --input "samples/demo.pptx"
python main.py --mode ai-batch --input "samples/demo.pptx"
python main.py --mode full --input "samples/demo.pptx" --enable-ai
```

## DeepPresenter 增强功能

### 视觉反馈迭代优化

参考 DeepPresenter 论文实现「生成 → 渲染 → 审视 → 修正」闭环：

```bash
# 启用视觉反馈（默认开启）
python main.py --mode full --input file.pptx --enable-visual-feedback

# 设置最大迭代次数
python main.py --mode full --input file.pptx --max-iterations 5

# 禁用视觉反馈
python main.py --mode full --input file.pptx --disable-visual-feedback
```

核心机制：
- **HQ Renderer**：300 DPI 高质量渲染每页幻灯片
- **OpenCV Analyzer**：分析布局、对齐、对比度、文本重叠等
- **Multimodal AI**：利用 GPT-4V 等多模态模型进行视觉评估
- **迭代修正**：根据分析结果自动修正问题，最多迭代 N 次

### 增强 AI 生成

```bash
# 启用深度内容探索（默认开启）
python main.py --mode full --input file.pptx --enhanced-ai
```

## v2.0 新增功能

### 1. 预设主题系统（5 种商务风格一键切换）

```bash
# 应用科技未来感主题
python main.py --mode full --input file.pptx --theme tech_future

# 可用主题
# classic_blue   - 经典蓝白商务
# modern_gray    - 现代灰色极简
# tech_future    - 科技未来感
# warm_orange    - 温暖橙色活力
# dark_professional - 暗色专业风
```

### 2. 批量处理

```bash
# 批量处理整个文件夹
python main.py --batch --input-dir ./ppt_files --mode full --theme classic_blue

# 递归处理子目录
python main.py --batch --input-dir ./ppt_files --recursive --mode format
```

### 3. Web API 服务

```bash
# 安装依赖
pip install fastapi uvicorn python-multipart

# 启动 API 服务
python -m app.services.web_api

# 访问 http://localhost:8000/docs 查看 API 文档
```

API 端点：
- `POST /process` — 提交 PPT 处理任务
- `GET /download/{id}` — 下载处理结果
- `GET /status/{id}` — 查询任务状态
- `GET /themes` — 获取可用主题列表
- `GET /health` — 健康检查

### 4. 国产大模型支持

```bash
# 配置通义千问
export LLM_PROVIDER=qwen
export DASHSCOPE_API_KEY=sk-xxx

# 支持的提供商
# qwen    - 通义千问
# ernie   - 文心一言
# glm     - 智谱 GLM
# spark   - 讯飞星火
# minimax - MiniMax

python main.py --mode full --input file.pptx --enable-ai
```

### 5. PDF 解析

```bash
# 从 PDF 提取内容生成 PPT
python main.py --mode full --input report.pdf --enable-pdf-parsing --pdf-backend pdfplumber

# 可用后端: auto, mineru_api, mineru_local, pdfplumber, pypdf2
```

### 6. 文生图

```bash
# 为 PPT 页面自动生成配图
python main.py --mode full --input file.pptx --enable-image-generation --image-backend openai

# 可用后端: auto, openai (DALL-E), stable_diffusion, cogview, sd_webui
```

### 7. 增强评估系统

```bash
# 启用多维度质量评分
python main.py --mode full --input file.pptx --enable-evaluation

# 启用多模态 AI 评估
python main.py --mode full --input file.pptx --enable-evaluation --enable-multimodal-eval
```

评估维度：内容质量、设计质量、连贯性，输出 0-100 评分。

## Windows 一键菜单

项目根目录提供 `run.bat`，双击后按提示选择模式并输入文件路径即可运行。

## 可视化弹窗界面

项目提供桌面 GUI：

```bash
python gui_app.py
```

或在 Windows 下直接双击：

- `run_gui.bat`

界面能力：

- 文件选择（输入 PPT、可选输出路径）
- 模式切换（解析/格式/布局/AI 批量/全流程）
- AI 开关（full 模式可选）
- DeepPresenter 增强选项（视觉反馈、增强 AI、迭代次数）
- PDF 解析 / 文生图 / 增强评估开关
- API 配置面板（支持 DeepSeek 等兼容 OpenAI 接口的模型）
- 实时日志显示
- 执行完成弹窗提示

## 独立工具脚本

以下脚本可单独运行，不依赖 main.py：

| 脚本 | 功能 |
|------|------|
| `parse_ppt.py` | 解析 PPT 为结构化 JSON |
| `format_ppt.py` | 统一全文档文字样式 |
| `layout_ppt.py` | 重排所有幻灯片布局 |
| `batch_ai_optimize.py` | AI 批量优化文案 |
| `create_test_ppt.py` | 生成 3 页测试 PPT |

## 说明与边界

- 本版本默认采用"安全重排"策略，优先保证信息不丢失和结构稳定
- 对复杂图示页、异形组合页采用温和调整，避免激进改动导致版式损坏
- 建议先在副本文件上执行，结合人工复核形成企业级标准流程

## License

MIT

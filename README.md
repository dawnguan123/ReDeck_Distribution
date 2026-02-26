# ReDeck 🎨
> Make your NotebookLM slides editable in seconds.

将 NotebookLM 生成的 PDF（图片格式）转换为可编辑的 PowerPoint 文件。

## 安装

```bash
pip install pymupdf paddlepaddle paddleocr python-pptx
```

**首次运行**时会自动下载 OCR 模型（约100MB），请确保网络畅通。

## 使用方法

### 命令行

```bash
cd ReDeck_Distribution
python main.py your_file.pdf output.pptx
```

### Python API

```python
from main import run_conversion

result = run_conversion('input.pdf', 'output.pptx')

if result.success:
    print(f"生成成功: {result.pages_generated} 页")
```

## 项目结构

```
ReDeck_Distribution/
├── main.py               # 入口脚本
├── redeck_vision.py      # 核心视觉识别 (OCR)
├── redeck_refiner.py     # 数据精炼 (文本合并、坐标转换)
├── redeck_generator.py   # PPT生成
└── README.md             # 本说明文件
```

## 工作流程

```
NotebookLM PDF (图片式)
       ↓
   PyMuPDF 渲染 (150 DPI)
       ↓
  PaddleOCR 识别文字+位置
       ↓
  ReDeckRefiner 合并文本行
  提取图片区域
       ↓
  ReDeckGenerator 生成PPT
       ↓
   可编辑的 .pptx
```

## 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| input_pdf | (必填) | 输入PDF文件路径 |
| output_pptx | output.pptx | 输出PPT文件路径 |
| dpi | 150 | 渲染DPI，越高越精确但越慢 |
| ocr_lang | 'en' | OCR语言 ('en', 'ch', 'ch_sim') |

## 注意事项

1. **首次运行** - PaddleOCR 会自动下载模型，请确保网络畅通
2. **内存** - 大型PDF可能需要较多内存，建议16GB+
3. **输出** - 会在当前目录生成 `output/` 文件夹存放图片素材

## 问题排查

如果遇到问题：
```bash
# 重新安装依赖
pip install --upgrade pymupdf paddlepaddle paddleocr python-pptx
```

## License

MIT

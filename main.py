#!/usr/bin/env python3
"""
ReDeck - Main Entry Point
PDF to Editable PPT Converter

Usage:
    python main.py <input_pdf> [output_pptx]
    
    Or programmatically:
    from main import run_conversion
    result = run_conversion('input.pdf', 'output.pptx')
"""

import os
import sys
from typing import Optional

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from redeck_vision import ReDeckVision
from redeck_refiner import ReDeckRefiner, RefinedPage, TextBlock, ImageBlock
from redeck_generator import ReDeckGenerator, GenerationResult


def print_banner():
    """打印横幅"""
    print("=" * 60)
    print("🚀 ReDeck - Make NotebookLM Slides Editable in Seconds")
    print("=" * 60)
    print()


def print_usage():
    """打印使用说明"""
    print("用法:")
    print("  python main.py <input_pdf> [output_pptx]")
    print()
    print("参数:")
    print("  input_pdf   - 输入的PDF文件路径（NotebookLM生成的PDF）")
    print("  output_pptx - 输出的PPT文件路径（可选，默认 output.pptx）")
    print()
    print("示例:")
    print("  python main.py slides.pdf")
    print("  python main.py slides.pdf my_presentation.pptx")
    print()


def run_conversion(
    input_pdf: str, 
    output_pptx: str = "output.pptx",
    dpi: int = 300,
    ocr_lang: str = 'en',
    extract_images: bool = True,
    output_dir: str = "output"
) -> GenerationResult:
    """
    运行完整的PDF到PPT转换流程
    
    Args:
        input_pdf: 输入PDF文件路径
        output_pptx: 输出PPT文件路径
        dpi: OCR渲染DPI（默认300）
        ocr_lang: OCR语言 ('en', 'ch', 'ch_sim' 等)
        extract_images: 是否提取图片
        output_dir: 输出目录
        
    Returns:
        GenerationResult - 包含转换结果详情
    """
    # 打印配置
    print(f"📄 输入文件: {input_pdf}")
    print(f"📄 输出文件: {output_pptx}")
    print(f"🔧 DPI: {dpi}")
    print(f"🌐 OCR语言: {ocr_lang}")
    print()
    
    # ========== Step 1: Vision - OCR识别 ==========
    print("🔍 [Step 1/4] 初始化OCR引擎...")
    
    # 检查文件存在
    if not os.path.exists(input_pdf):
        print(f"❌ 错误: 文件不存在 - {input_pdf}")
        return GenerationResult(
            success=False,
            output_path=output_pptx,
            pages_generated=0,
            texts_added=0,
            images_added=0,
            errors=[f"File not found: {input_pdf}"]
        )
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    assets_dir = os.path.join(output_dir, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    
    try:
        vision = ReDeckVision(dpi=dpi, lang=ocr_lang)
        print("   ✅ OCR引擎初始化完成")
    except Exception as e:
        print(f"   ❌ OCR引擎初始化失败: {e}")
        return GenerationResult(
            success=False,
            output_path=output_pptx,
            pages_generated=0,
            texts_added=0,
            images_added=0,
            errors=[f"OCR init failed: {str(e)}"]
        )
    
    # 渲染PDF为图片
    print("📑 [Step 2/4] 渲染PDF页面...")
    try:
        page_images = vision.render_pdf_to_images(input_pdf)
        print(f"   ✅ 渲染完成: {len(page_images)} 页")
    except Exception as e:
        print(f"   ❌ PDF渲染失败: {e}")
        return GenerationResult(
            success=False,
            output_path=output_pptx,
            pages_generated=0,
            texts_added=0,
            images_added=0,
            errors=[f"PDF render failed: {str(e)}"]
        )
    
    # OCR识别
    print("🔍 [Step 2/4] OCR识别中...")
    try:
        pages_data = vision.process_pdf(input_pdf)
        print(f"   ✅ OCR完成: 识别了 {len(pages_data)} 页")
    except Exception as e:
        print(f"   ❌ OCR识别失败: {e}")
        return GenerationResult(
            success=False,
            output_path=output_pptx,
            pages_generated=0,
            texts_added=0,
            images_added=0,
            errors=[f"OCR failed: {str(e)}"]
        )
    
    # ========== Step 2: Refiner - 数据精炼 ==========
    print("⚙️  [Step 3/4] 数据精炼...")
    try:
        refiner = ReDeckRefiner(dpi=dpi)
        refined_pages = refiner.refine_all_pages(
            pages_data, 
            page_images,
            output_dir=assets_dir
        )
        
        # 转换为PPT数据
        pptx_data = refiner.to_pptx_data(refined_pages)
        
        # 统计
        total_texts = sum(len(s['texts']) for s in pptx_data['slides'])
        total_images = sum(len(s['images']) for s in pptx_data['slides'])
        
        print(f"   ✅ 精炼完成")
        print(f"   📊 文本块: {total_texts}")
        print(f"   📊 图片块: {total_images}")
        
    except Exception as e:
        print(f"   ❌ 数据精炼失败: {e}")
        return GenerationResult(
            success=False,
            output_path=output_pptx,
            pages_generated=0,
            texts_added=0,
            images_added=0,
            errors=[f"Refiner failed: {str(e)}"]
        )
    
    # ========== Step 3: Generator - PPT生成 ==========
    print("🎨 [Step 4/4] 生成PPT...")
    try:
        generator = ReDeckGenerator()
        result = generator.generate(pptx_data, output_pptx)
    except Exception as e:
        print(f"   ❌ PPT生成失败: {e}")
        return GenerationResult(
            success=False,
            output_path=output_pptx,
            pages_generated=0,
            texts_added=0,
            images_added=0,
            errors=[f"Generator failed: {str(e)}"]
        )
    
    # 打印结果
    print()
    print("=" * 60)
    if result.success:
        print("✅ 转换成功!")
        print(f"   📄 输出: {result.output_path}")
        print(f"   📑 幻灯片: {result.pages_generated}")
        print(f"   📝 文本框: {result.texts_added}")
        print(f"   🖼️  图片: {result.images_added}")
    else:
        print("❌ 转换失败")
        for err in result.errors:
            print(f"   错误: {err}")
    print("=" * 60)
    
    return result


def main():
    """主入口函数"""
    print_banner()
    
    # 检查命令行参数
    if len(sys.argv) < 2:
        print_usage()
        
        # 交互模式
        print("进入交互模式...")
        input_pdf = input("请输入PDF文件路径: ").strip()
        if not input_pdf:
            print("未输入文件路径，退出")
            return
        
        output_pptx = input("请输入输出PPT路径 (直接回车使用 output.pptx): ").strip()
        if not output_pptx:
            output_pptx = "output.pptx"
    else:
        input_pdf = sys.argv[1]
        output_pptx = sys.argv[2] if len(sys.argv) > 2 else "output.pptx"
    
    # 运行转换
    run_conversion(input_pdf, output_pptx, dpi=150)  # 使用150 DPI加快处理速度


# 允许直接导入
if __name__ == "__main__":
    main()

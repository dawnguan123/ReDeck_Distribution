"""
ReDeck Generator Module
PPT file generation from refined data
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
import os


# 默认字体配置
HEADING_FONT_SIZE = Pt(32)
BODY_FONT_SIZE = Pt(18)
HEADING_COLOR = RGBColor(0, 0, 0)
BODY_COLOR = RGBColor(50, 50, 50)


@dataclass
class GenerationResult:
    success: bool
    output_path: str
    pages_generated: int
    texts_added: int
    images_added: int
    errors: List[str]


class ReDeckGenerator:
    def __init__(self, template_path: Optional[str] = None):
        self.template_path = template_path
        self.prs: Optional[Presentation] = None
        
    def _load_template(self) -> Presentation:
        if self.template_path and os.path.exists(self.template_path):
            return Presentation(self.template_path)
        return Presentation()
    
    def _set_slide_size(self, prs: Presentation, page_size: Tuple[float, float]):
        """设置幻灯片尺寸（points）"""
        width_inches = page_size[0] / 72
        height_inches = page_size[1] / 72
        prs.slide_width = Inches(width_inches)
        prs.slide_height = Inches(height_inches)
    
    def _points_to_emus(self, points: float) -> int:
        """Points转EMU"""
        return int(points * 12700)
    
    def generate_slide(self, slide_data: Dict[str, Any], slide_index: int = 0) -> bool:
        """生成单张幻灯片"""
        if self.prs is None:
            self.prs = self._load_template()
        
        # 添加新幻灯片
        blank_layout = self.prs.slide_layouts[6]
        self.prs.slides.add_slide(blank_layout)
        
        # 设置页面尺寸
        if slide_index == 0 and 'page_size' in slide_data:
            ps = slide_data['page_size']
            if ps and len(ps) == 2 and ps[0] > 0 and ps[1] > 0:
                self._set_slide_size(self.prs, ps)
        
        # 先添加图片（底层）
        if 'images' in slide_data:
            for img_data in slide_data['images']:
                left = float(img_data.get('left', 0))
                top = float(img_data.get('top', 0))
                width = float(img_data.get('width', 100))
                height = float(img_data.get('height', 100))
                
                self._add_image(left, top, width, height, img_data.get('path', ''))
        
        # 再添加文本（顶层）
        if 'texts' in slide_data:
            for text_data in slide_data['texts']:
                left = float(text_data.get('left', 0))
                top = float(text_data.get('top', 0))
                width = float(text_data.get('width', 200))
                height = float(text_data.get('height', 50))
                text = text_data.get('text', '')
                is_heading = text_data.get('is_heading', False)
                
                self._create_textbox(left, top, width, height, text, is_heading)
        
        return True
    
    def _create_textbox(self, left: float, top: float, width: float, height: float, 
                       text: str, is_heading: bool = False) -> bool:
        """创建文本框"""
        if not text or not text.strip():
            return False
        
        if width <= 0 or height <= 0:
            width = 200
            height = 50
        
        # 转换坐标
        left_emu = self._points_to_emus(left)
        top_emu = self._points_to_emus(top)
        width_emu = self._points_to_emus(width)
        height_emu = self._points_to_emus(height)
        
        try:
            slide = self.prs.slides[-1]
            txBox = slide.shapes.add_textbox(left_emu, top_emu, width_emu, height_emu)
            tf = txBox.text_frame
            tf.word_wrap = True
            
            # 清空并添加文本
            tf.clear()
            p = tf.paragraphs[0]
            p.text = text.strip()
            
            # 设置字体
            font = p.font
            font.name = 'Arial'
            font.size = HEADING_FONT_SIZE if is_heading else BODY_FONT_SIZE
            
            if is_heading:
                font.bold = True
                font.color.rgb = HEADING_COLOR
            else:
                font.color.rgb = BODY_COLOR
            
            return True
        except Exception as e:
            print(f"Error creating textbox: {e}")
            return False
    
    def _add_image(self, left: float, top: float, width: float, height: float, image_path: str) -> bool:
        """添加图片"""
        if not os.path.exists(image_path):
            return False
        
        try:
            left_emu = self._points_to_emus(left)
            top_emu = self._points_to_emus(top)
            width_emu = self._points_to_emus(width)
            height_emu = self._points_to_emus(height)
            
            slide = self.prs.slides[-1]
            slide.shapes.add_picture(image_path, left_emu, top_emu, width=width_emu, height=height_emu)
            return True
        except Exception as e:
            print(f"Error adding image: {e}")
            return False
    
    def generate(self, pptx_data: Dict[str, Any], output_path: str) -> GenerationResult:
        """生成完整的PPT文件"""
        self.prs = self._load_template()
        
        slides_data = pptx_data.get('slides', [])
        
        if not slides_data:
            return GenerationResult(
                success=False,
                output_path=output_path,
                pages_generated=0,
                texts_added=0,
                images_added=0,
                errors=["No slide data found"]
            )
        
        total_texts = 0
        total_images = 0
        
        for i, slide_data in enumerate(slides_data):
            self.generate_slide(slide_data, i)
            total_texts += len(slide_data.get('texts', []))
            total_images += len(slide_data.get('images', []))
        
        # 保存文件
        try:
            os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
            self.prs.save(output_path)
            success = True
        except Exception as e:
            success = False
            print(f"Save error: {e}")
        
        return GenerationResult(
            success=success,
            output_path=output_path,
            pages_generated=len(slides_data),
            texts_added=total_texts,
            images_added=total_images,
            errors=[]
        )


if __name__ == "__main__":
    # 测试
    test_data = {
        'slides': [
            {
                'page_index': 0,
                'page_size': (720, 405),
                'texts': [
                    {'text': 'Test Heading', 'left': 50, 'top': 50, 'width': 400, 'height': 40, 'is_heading': True},
                    {'text': 'This is a test paragraph.', 'left': 50, 'top': 100, 'width': 500, 'height': 30, 'is_heading': False}
                ],
                'images': []
            }
        ]
    }
    
    gen = ReDeckGenerator()
    result = gen.generate(test_data, 'test.pptx')
    print(f'Result: {result}')

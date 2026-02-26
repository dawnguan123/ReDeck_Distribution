"""
ReDeck Refiner Module
Text line merging and data refinement
"""

import numpy as np
import cv2
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Optional


@dataclass
class TextBlock:
    text: str
    x: float
    y: float
    width: float
    height: float
    is_heading: bool = False
    font_size: float = 0.0


@dataclass
class ImageBlock:
    x: float
    y: float
    width: float
    height: float
    image_path: Optional[str] = None


@dataclass
class RefinedPage:
    page_index: int
    page_size: tuple
    text_blocks: List[TextBlock] = field(default_factory=list)
    images: List[ImageBlock] = field(default_factory=list)


class ReDeckRefiner:
    Y_TOLERANCE = 10
    X_GAP_TOLERANCE = 20
    
    def __init__(self, dpi: int = 150):
        self.dpi = dpi
    
    def pixel_to_points(self, pixel_coord: float) -> float:
        """像素坐标转PPT Points"""
        return (pixel_coord / self.dpi) * 72
    
    def convert_bbox_points(self, bbox: List[List[float]]) -> Dict[str, float]:
        """转换bbox到PPT坐标"""
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        
        left = self.pixel_to_points(min(xs))
        top = self.pixel_to_points(min(ys))
        right = self.pixel_to_points(max(xs))
        bottom = self.pixel_to_points(max(ys))
        
        return {
            'left': left,
            'top': top,
            'width': right - left,
            'height': bottom - top
        }
    
    def _merge_text_elements(self, elements: List[Any]) -> List[TextBlock]:
        """合并文本元素"""
        if not elements:
            return []
        
        # 按Y坐标排序
        sorted_elements = sorted(elements, key=lambda e: e.box[0][1] if e.box else 0)
        
        blocks = []
        
        for elem in sorted_elements:
            if not elem.content or not elem.content.strip():
                continue
            
            coords = self.convert_bbox_points(elem.box)
            
            block = TextBlock(
                text=elem.content.strip(),
                x=coords['left'],
                y=coords['top'],
                width=coords['width'],
                height=coords['height'],
                is_heading=elem.is_heading,
                font_size=elem.font_size
            )
            blocks.append(block)
        
        return blocks
    
    def refine_page(self, page_data: Any, page_image: np.ndarray, output_dir: str = "assets") -> RefinedPage:
        """精炼单个页面"""
        # 合并文本
        text_blocks = self._merge_text_elements(page_data.elements)
        
        # 使用原始PDF页面尺寸
        page_size = page_data.page_size
        
        return RefinedPage(
            page_index=page_data.page_index,
            page_size=page_size,
            text_blocks=text_blocks,
            images=[]
        )
    
    def refine_all_pages(self, pages_data: List[Any], page_images: List[np.ndarray],
                        output_dir: str = "assets") -> List[RefinedPage]:
        """精炼所有页面"""
        results = []
        
        for page_data, page_image in zip(pages_data, page_images):
            refined = self.refine_page(page_data, page_image, output_dir)
            results.append(refined)
        
        return results
    
    def to_pptx_data(self, refined_pages: List[RefinedPage]) -> Dict[str, Any]:
        """转换为python-pptx数据"""
        slides = []
        
        for page in refined_pages:
            slide_data = {
                'page_index': page.page_index,
                'page_size': page.page_size,
                'texts': [],
                'images': []
            }
            
            # 转换文本块
            for block in page.text_blocks:
                slide_data['texts'].append({
                    'text': block.text,
                    'left': block.x,
                    'top': block.y,
                    'width': max(block.width, 50),
                    'height': max(block.height, 20),
                    'is_heading': block.is_heading,
                    'font_size': block.font_size
                })
            
            slides.append(slide_data)
        
        return {'slides': slides}


if __name__ == "__main__":
    print("ReDeckRefiner ready")

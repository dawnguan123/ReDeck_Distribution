"""
ReDeck Vision Module
PDF to Image rendering + PaddleOCR integration
"""

import fitz  # PyMuPDF
import numpy as np
from paddleocr import PaddleOCR
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import os


@dataclass
class TextElement:
    """单个文本元素"""
    type: str = "text"  # "text" or "image"
    content: str = ""
    box: List[List[float]] = None  # 4个顶点坐标 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
    confidence: float = 0.0
    is_heading: bool = False
    font_size: float = 0.0  # 估算的字体大小
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "content": self.content,
            "box": self.box,
            "confidence": self.confidence,
            "is_heading": self.is_heading,
            "font_size": self.font_size
        }


@dataclass
class PageData:
    """单页数据"""
    page_index: int
    page_size: tuple  # (width, height)
    elements: List[TextElement]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "page_index": self.page_index,
            "page_size": self.page_size,
            "elements": [e.to_dict() for e in self.elements]
        }


class ReDeckVision:
    """PDF视觉识别核心类"""
    
    DEFAULT_DPI = 150  # 降低DPI加快处理速度
    
    def __init__(self, dpi: int = DEFAULT_DPI, lang: str = 'en'):
        """
        初始化
        """
        self.dpi = dpi
        self.lang = lang
        
        # 初始化PaddleOCR
        print(f"Initializing PaddleOCR (lang={lang})...")
        self.ocr = PaddleOCR(lang=lang)
        print("PaddleOCR initialized.")
    
    def render_pdf_to_images(self, pdf_path: str) -> List[np.ndarray]:
        """将PDF每一页渲染为高清图片"""
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        doc = fitz.open(pdf_path)
        images = []
        
        for page_index in range(len(doc)):
            page = doc[page_index]
            
            # 计算缩放因子
            zoom = self.dpi / 72.0
            mat = fitz.Matrix(zoom, zoom)
            
            # 渲染为图片
            pix = page.get_pixmap(matrix=mat)
            
            # 转换为numpy数组 (RGB)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
                pix.height, pix.width, pix.n
            )
            
            # 如果是RGBA，转为RGB
            if pix.n == 4:
                img = img[:, :, :3]
            
            images.append(img)
        
        doc.close()
        self.page_sizes = [(page.rect.width, page.rect.height) for page in fitz.open(pdf_path)]
        
        return images
    
    def _estimate_font_size(self, bbox: List[List[float]]) -> float:
        """根据bbox估算字体大小"""
        y_coords = [point[1] for point in bbox]
        height = max(y_coords) - min(y_coords)
        return height
    
    def _detect_headings(self, elements: List[TextElement], page_size: tuple) -> List[TextElement]:
        """简单的标题检测"""
        if not elements:
            return elements
        
        font_sizes = [e.font_size for e in elements if e.content.strip()]
        if not font_sizes:
            return elements
        
        avg_font_size = sum(font_sizes) / len(font_sizes)
        heading_threshold = avg_font_size * 1.3
        page_height = page_size[1]
        
        for elem in elements:
            if elem.font_size >= heading_threshold:
                y_coords = [point[1] for point in elem.box]
                avg_y = sum(y_coords) / len(y_coords)
                
                if avg_y < page_height * 0.5:
                    elem.is_heading = True
        
        return elements
    
    def analyze_page(self, image: np.ndarray, page_index: int, page_size: tuple) -> PageData:
        """分析单个页面"""
        print(f"      Processing page {page_index + 1}...")
        
        # 调用PaddleOCR
        result = self.ocr.ocr(image)
        
        elements = []
        
        # 解析OCR结果 - 兼容新旧版本
        try:
            if result and len(result) > 0:
                ocr_result = result[0]
                
                # 新版PaddleOCR: dict with keys
                if isinstance(ocr_result, dict):
                    rec_texts = ocr_result.get('rec_texts', [])
                    rec_scores = ocr_result.get('rec_scores', [])
                    rec_polys = ocr_result.get('rec_polys', [])
                    rec_boxes = ocr_result.get('rec_boxes', [])
                    
                    print(f"      Found {len(rec_texts)} text elements")
                    
                    for i, text in enumerate(rec_texts):
                        if not text:
                            continue
                        
                        # 获取坐标
                        bbox = None
                        if i < len(rec_polys) and rec_polys[i] is not None:
                            poly = rec_polys[i]
                            if hasattr(poly, 'tolist'):
                                poly = poly.tolist()
                            if len(poly) >= 4:
                                bbox = [[int(p[0]), int(p[1])] for p in poly[:4]]
                        elif i < len(rec_boxes) and rec_boxes[i] is not None:
                            box = rec_boxes[i]
                            if hasattr(box, 'tolist'):
                                box = box.tolist()
                            if len(box) >= 4:
                                # rec_boxes format: [x1, y1, x2, y1, x2, y2, x1, y2]
                                bbox = [
                                    [int(box[0]), int(box[1])],
                                    [int(box[2]), int(box[3])],
                                    [int(box[4]), int(box[5])],
                                    [int(box[6]), int(box[7])]
                                ]
                        
                        if bbox is None:
                            continue
                        
                        score = rec_scores[i] if i < len(rec_scores) else 0.0
                        font_size = self._estimate_font_size(bbox)
                        
                        element = TextElement(
                            type="text",
                            content=str(text),
                            box=bbox,
                            confidence=float(score),
                            is_heading=False,
                            font_size=font_size
                        )
                        elements.append(element)
                
                # 旧版格式: list
                elif isinstance(ocr_result, list) and ocr_result:
                    for line in ocr_result:
                        try:
                            bbox = line[0]
                            text_info = line[1]
                            
                            if isinstance(text_info, (list, tuple)):
                                text = str(text_info[0]) if text_info else ""
                                confidence = float(text_info[1]) if len(text_info) > 1 else 0.0
                            else:
                                text = str(text_info)
                                confidence = 0.0
                            
                            font_size = self._estimate_font_size(bbox)
                            
                            element = TextElement(
                                type="text",
                                content=text,
                                box=bbox,
                                confidence=confidence,
                                is_heading=False,
                                font_size=font_size
                            )
                            elements.append(element)
                        except:
                            continue
        
        except Exception as e:
            print(f"      OCR parsing error: {e}")
            import traceback
            traceback.print_exc()
        
        # 标题检测
        elements = self._detect_headings(elements, page_size)
        
        print(f"      Page {page_index + 1}: {len(elements)} elements recognized")
        
        return PageData(
            page_index=page_index,
            page_size=page_size,
            elements=elements
        )
    
    def process_pdf(self, pdf_path: str) -> List[PageData]:
        """处理完整的PDF文件"""
        print(f"Rendering PDF: {pdf_path}")
        images = self.render_pdf_to_images(pdf_path)
        
        results = []
        total_pages = len(images)
        
        for i, img in enumerate(images):
            print(f"Processing page {i + 1}/{total_pages}...")
            page_size = self.page_sizes[i] if i < len(self.page_sizes) else (img.shape[1] * 72 / self.dpi, img.shape[0] * 72 / self.dpi)
            page_data = self.analyze_page(img, i, page_size)
            results.append(page_data)
        
        return results
    
    def to_dict(self, pages: List[PageData]) -> Dict[str, Any]:
        """转换为标准化的字典输出"""
        return {
            "page_count": len(pages),
            "dpi": self.dpi,
            "pages": [p.to_dict() for p in pages]
        }


if __name__ == "__main__":
    import json
    
    # 测试
    vision = ReDeckVision(dpi=150, lang='en')
    
    test_pdf = "test.pdf"
    if os.path.exists(test_pdf):
        results = vision.process_pdf(test_pdf)
        output = vision.to_dict(results)
        
        with open("ocr_result.json", "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        
        print(f"\n处理完成！共 {len(results)} 页")

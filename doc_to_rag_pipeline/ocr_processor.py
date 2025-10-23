#!/usr/bin/env python3
"""
OCR 處理模組
支援 EasyOCR 和 Tesseract 兩種 OCR 引擎
用於處理掃描版 PDF 和圖片文件的文字識別
"""

import logging
import tempfile
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
import fitz  # PyMuPDF
from PIL import Image, ImageEnhance

# 設定日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OCRProcessor:
    """OCR 處理器，支援多種 OCR 引擎"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化 OCR 處理器
        
        Args:
            config: OCR 配置，包含引擎選擇和參數
        """
        self.config = config
        self.ocr_settings = config.get('ocr_settings', {})
        self.enabled = self.ocr_settings.get('enabled', False)
        self.default_engine = self.ocr_settings.get('default_engine', 'easyocr')
        
        # 初始化 OCR 引擎
        self.easyocr_reader = None
        self.tesseract_available = False
        
        if self.enabled:
            self._initialize_engines()
    
    def _initialize_engines(self):
        """初始化可用的 OCR 引擎"""
        # 檢查 EasyOCR
        try:
            import easyocr
            engine_config = self.ocr_settings.get('engines', {}).get('easyocr', {})
            languages = engine_config.get('languages', ['ch_tra', 'en'])
            gpu = engine_config.get('gpu', False)
            
            print("🔄 正在初始化 EasyOCR...")
            self.easyocr_reader = easyocr.Reader(languages, gpu=gpu)
            print("✅ EasyOCR 初始化完成")
        except ImportError:
            print("⚠️  EasyOCR 未安裝，請執行: pip install easyocr")
        except Exception as e:
            print(f"⚠️  EasyOCR 初始化失敗: {e}")
        
        # 檢查 Tesseract
        try:
            import pytesseract
            # 嘗試執行 tesseract 來檢查是否安裝
            pytesseract.get_tesseract_version()
            self.tesseract_available = True
            print("✅ Tesseract 可用")
        except ImportError:
            print("⚠️  pytesseract 未安裝，請執行: pip install pytesseract")
        except Exception as e:
            print("⚠️  Tesseract 未安裝或配置錯誤")
            print("   macOS 安裝: brew install tesseract tesseract-lang")
    
    def is_available(self) -> bool:
        """檢查 OCR 功能是否可用"""
        return self.enabled and (self.easyocr_reader is not None or self.tesseract_available)
    
    def get_available_engines(self) -> List[str]:
        """取得可用的 OCR 引擎列表"""
        engines = []
        if self.easyocr_reader is not None:
            engines.append('easyocr')
        if self.tesseract_available:
            engines.append('tesseract')
        return engines
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """圖片預處理以提高 OCR 準確率"""
        try:
            preprocessing = self.ocr_settings.get('image_preprocessing', {})
            
            # 調整大小
            resize_factor = preprocessing.get('resize_factor', 2.0)
            if resize_factor != 1.0:
                new_size = (int(image.width * resize_factor), int(image.height * resize_factor))
                image = image.resize(new_size, Image.Resampling.LANCZOS)
            
            # 增強對比度
            if preprocessing.get('enhance_contrast', True):
                enhancer = ImageEnhance.Contrast(image)
                image = enhancer.enhance(1.5)
            
            return image
        except Exception as e:
            logger.warning(f"圖片預處理失敗: {e}")
            return image
    
    def ocr_with_easyocr(self, image_path: str) -> str:
        """使用 EasyOCR 進行文字識別"""
        if self.easyocr_reader is None:
            raise RuntimeError("EasyOCR 未初始化")
        
        try:
            engine_config = self.ocr_settings.get('engines', {}).get('easyocr', {})
            confidence_threshold = engine_config.get('confidence_threshold', 0.5)
            
            # 進行 OCR 識別
            results = self.easyocr_reader.readtext(image_path)
            
            # 提取文字（過濾低信心度結果）
            text_parts = []
            for (bbox, text, confidence) in results:
                if confidence >= confidence_threshold:
                    text_parts.append(text)
            
            return '\n'.join(text_parts)
        except Exception as e:
            logger.error(f"EasyOCR 處理失敗: {e}")
            return ""
    
    def ocr_with_tesseract(self, image_path: str) -> str:
        """使用 Tesseract 進行文字識別"""
        if not self.tesseract_available:
            raise RuntimeError("Tesseract 未安裝")
        
        try:
            import pytesseract
            from PIL import Image
            
            engine_config = self.ocr_settings.get('engines', {}).get('tesseract', {})
            config = engine_config.get('config', '--oem 3 --psm 6')
            
            # 載入並預處理圖片
            image = Image.open(image_path)
            image = self._preprocess_image(image)
            
            # 進行 OCR 識別
            text = pytesseract.image_to_string(image, config=config)
            return text.strip()
        except Exception as e:
            logger.error(f"Tesseract 處理失敗: {e}")
            return ""
    
    def process_pdf_with_ocr(self, pdf_path: Path, engine: Optional[str] = None) -> str:
        """
        使用 OCR 處理掃描版 PDF
        
        Args:
            pdf_path: PDF 文件路徑
            engine: 指定使用的 OCR 引擎，None 則使用預設
            
        Returns:
            str: 識別出的文字內容
        """
        if not self.is_available():
            raise RuntimeError("OCR 功能未啟用或無可用引擎")
        
        # 選擇 OCR 引擎
        if engine is None:
            engine = self.default_engine
        
        available_engines = self.get_available_engines()
        if engine not in available_engines:
            if available_engines:
                engine = available_engines[0]
                print(f"⚠️  指定的引擎 {engine} 不可用，改用 {available_engines[0]}")
            else:
                raise RuntimeError("沒有可用的 OCR 引擎")
        
        print(f"🔍 使用 {engine.upper()} 處理掃描版 PDF: {pdf_path.name}")
        
        try:
            # 開啟 PDF
            doc = fitz.open(str(pdf_path))
            max_pages = self.ocr_settings.get('max_pages_per_pdf', 20)
            total_pages = min(len(doc), max_pages)
            
            if len(doc) > max_pages:
                print(f"⚠️  PDF 共 {len(doc)} 頁，僅處理前 {max_pages} 頁")
            
            all_text = []
            temp_dir = tempfile.mkdtemp()
            
            try:
                for page_num in range(total_pages):
                    print(f"   處理第 {page_num + 1}/{total_pages} 頁...")
                    
                    # 將頁面轉換為圖片
                    page = doc[page_num]
                    mat = fitz.Matrix(2.0, 2.0)  # 放大2倍提高解析度
                    pix = page.get_pixmap(matrix=mat)
                    
                    # 儲存為臨時圖片
                    img_path = Path(temp_dir) / f"page_{page_num}.png"
                    pix.save(str(img_path))
                    
                    # 進行 OCR
                    if engine == 'easyocr':
                        page_text = self.ocr_with_easyocr(str(img_path))
                    elif engine == 'tesseract':
                        page_text = self.ocr_with_tesseract(str(img_path))
                    else:
                        raise ValueError(f"不支援的 OCR 引擎: {engine}")
                    
                    if page_text.strip():
                        all_text.append(f"--- 第 {page_num + 1} 頁 ---\n{page_text}")
                
                doc.close()
                
                # 清理臨時文件
                shutil.rmtree(temp_dir)
                
                result = '\n\n'.join(all_text)
                if result.strip():
                    print(f"✅ OCR 完成，共提取 {len(result)} 個字符")
                    return result
                else:
                    print("⚠️  OCR 未能提取到任何文字")
                    return ""
                    
            except Exception as e:
                # 確保清理臨時文件
                if temp_dir:
                    shutil.rmtree(temp_dir)
                raise e
                
        except Exception as e:
            logger.error(f"OCR 處理 PDF 失敗: {e}")
            return ""
    
    def interactive_ocr_choice(self, pdf_path: Path) -> Optional[str]:
        """
        互動式 OCR 選擇
        讓使用者選擇是否使用 OCR 以及使用哪種引擎
        """
        if not self.is_available():
            print("❌ OCR 功能未啟用或無可用引擎")
            return None
        
        print(f"\n🔍 發現掃描版 PDF: {pdf_path.name}")
        print("是否使用 OCR 進行文字識別？")
        
        available_engines = self.get_available_engines()
        options = []
        
        for i, engine in enumerate(available_engines, 1):
            engine_name = engine.upper()
            if engine == 'easyocr':
                engine_name += " (推薦，高準確率)"
            elif engine == 'tesseract':
                engine_name += " (快速，離線)"
            options.append(f"[{i}] 使用 {engine_name}")
            
        options.append(f"[{len(options)+1}] 跳過此文件")
        
        for option in options:
            print(option)
        
        try:
            choice = input("請選擇: ").strip()
            choice_num = int(choice)
            
            if 1 <= choice_num <= len(available_engines):
                selected_engine = available_engines[choice_num - 1]
                return self.process_pdf_with_ocr(pdf_path, selected_engine)
            elif choice_num == len(options):
                print("⏭️  跳過此文件")
                return None
            else:
                print("❌ 無效選擇，跳過此文件")
                return None
                
        except (ValueError, KeyboardInterrupt):
            print("⏭️  取消處理，跳過此文件")
            return None


def create_ocr_processor(config: Dict[str, Any]) -> OCRProcessor:
    """建立 OCR 處理器實例"""
    return OCRProcessor(config)

"""
OpenCV 布局分析器（参考DeepPresenter的视觉分析能力）。

使用计算机视觉技术分析PPT页面的：
1. 布局结构（文本框位置、对齐、间距）
2. 视觉元素（图片、形状、线条）
3. 可读性问题（重叠、过小文本、对比度）
4. 整体质量评分
"""

from __future__ import annotations

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Any
import logging

logger = logging.getLogger(__name__)


class OpenCVLayoutAnalyzer:
    """使用OpenCV进行布局分析。"""
    
    def __init__(self, min_text_height: int = 20, min_contrast: float = 0.3):
        """
        初始化分析器。
        
        Args:
            min_text_height: 最小文本高度（像素）
            min_contrast: 最小对比度阈值
        """
        self.min_text_height = min_text_height
        self.min_contrast = min_contrast
    
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """
        分析单张图片的布局问题。
        
        Args:
            image_path: 图片路径
        
        Returns:
            分析结果字典，包含：
            - layout_score: 布局质量评分 (0-100)
            - issues: 检测到的问题列表
            - elements: 检测到的元素信息
            - suggestions: 改进建议
        """
        # 读取图片
        img = cv2.imread(image_path)
        if img is None:
            logger.error(f"Cannot read image: {image_path}")
            return {"error": "Cannot read image"}
        
        # 转换为RGB
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # 执行各项分析
        results = {
            "image_path": image_path,
            "image_size": img.shape[:2],
            "layout_score": 0,
            "issues": [],
            "elements": {},
            "suggestions": [],
        }
        
        # 1. 检测文本区域
        text_regions = self._detect_text_regions(img)
        results["elements"]["text_regions"] = text_regions
        
        # 2. 检测形状/图形元素
        shape_elements = self._detect_shapes(img)
        results["elements"]["shapes"] = shape_elements
        
        # 3. 分析对齐和间距
        alignment_issues = self._analyze_alignment(text_regions, shape_elements)
        results["issues"].extend(alignment_issues)
        
        # 4. 检测重叠
        overlap_issues = self._detect_overlaps(text_regions, shape_elements)
        results["issues"].extend(overlap_issues)
        
        # 5. 分析对比度
        contrast_issues = self._analyze_contrast(img_rgb)
        results["issues"].extend(contrast_issues)
        
        # 6. 检测过小文本
        small_text_issues = self._detect_small_text(text_regions)
        results["issues"].extend(small_text_issues)
        
        # 7. 分析空白区域
        whitespace_analysis = self._analyze_whitespace(img)
        results["elements"]["whitespace"] = whitespace_analysis
        
        # 8. 计算布局评分
        results["layout_score"] = self._calculate_layout_score(results)
        
        # 9. 生成改进建议
        results["suggestions"] = self._generate_suggestions(results)
        
        logger.info(f"Analyzed {image_path}: score={results['layout_score']}, issues={len(results['issues'])}")
        
        return results
    
    def _detect_text_regions(self, img: np.ndarray) -> List[Dict]:
        """检测文本区域（使用MSER或轮廓检测）。"""
        # 转换为灰度图
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 使用MSER (Maximally Stable Extremal Regions) 检测文本
        mser = cv2.MSER_create()
        regions, _ = mser.detectRegions(gray)
        
        # 将区域转换为边界框
        text_regions = []
        for region in regions:
            x, y, w, h = cv2.boundingRect(region)
            
            # 过滤太小的区域
            if h >= self.min_text_height:
                text_regions.append({
                    "type": "text",
                    "bbox": [int(x), int(y), int(x + w), int(y + h)],
                    "width": int(w),
                    "height": int(h),
                    "area": int(w * h),
                })
        
        # 合并重叠的边界框
        text_regions = self._merge_overlapping_boxes(text_regions)
        
        return text_regions
    
    def _detect_shapes(self, img: np.ndarray) -> List[Dict]:
        """检测形状/图形元素。"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 边缘检测
        edges = cv2.Canny(gray, 50, 150)
        
        # 查找轮廓
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        shapes = []
        for contour in contours:
            # 计算边界框
            x, y, w, h = cv2.boundingRect(contour)
            
            # 计算轮廓面积
            area = cv2.contourArea(contour)
            
            # 过滤太小的形状
            if area > 1000:
                # 判断形状类型
                shape_type = self._classify_shape(contour)
                
                shapes.append({
                    "type": shape_type,
                    "bbox": [int(x), int(y), int(x + w), int(y + h)],
                    "width": int(w),
                    "height": int(h),
                    "area": int(area),
                })
        
        return shapes
    
    def _classify_shape(self, contour: np.ndarray) -> str:
        """分类形状类型（矩形/圆形/三角形等）。"""
        # 近似轮廓
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        
        # 根据顶点数量判断
        if len(approx) == 3:
            return "triangle"
        elif len(approx) == 4:
            return "rectangle"
        elif len(approx) > 10:
            return "circle"
        else:
            return "polygon"
    
    def _analyze_alignment(
        self,
        text_regions: List[Dict],
        shape_elements: List[Dict],
    ) -> List[str]:
        """分析对齐问题。"""
        issues = []
        
        all_elements = text_regions + shape_elements
        
        if len(all_elements) < 2:
            return issues
        
        # 检查左对齐
        left_positions = [e["bbox"][0] for e in all_elements]
        left_std = np.std(left_positions)
        
        if left_std > 50:  # 标准差太大，对齐不一致
            issues.append({
                "type": "alignment",
                "severity": "medium",
                "message": f"Left alignment inconsistent (std={left_std:.1f}px)",
                "details": "Elements are not properly left-aligned",
            })
        
        # 检查右对齐
        right_positions = [e["bbox"][2] for e in all_elements]
        right_std = np.std(right_positions)
        
        if right_std > 50:
            issues.append({
                "type": "alignment",
                "severity": "medium",
                "message": f"Right alignment inconsistent (std={right_std:.1f}px)",
                "details": "Elements are not properly right-aligned",
            })
        
        return issues
    
    def _detect_overlaps(
        self,
        text_regions: List[Dict],
        shape_elements: List[Dict],
    ) -> List[str]:
        """检测元素重叠。"""
        issues = []
        
        all_elements = text_regions + shape_elements
        
        # 检查所有元素对
        for i in range(len(all_elements)):
            for j in range(i + 1, len(all_elements)):
                box1 = all_elements[i]["bbox"]
                box2 = all_elements[j]["bbox"]
                
                # 计算IoU (Intersection over Union)
                iou = self._calculate_iou(box1, box2)
                
                if iou > 0.1:  # 有重叠
                    issues.append({
                        "type": "overlap",
                        "severity": "high",
                        "message": f"Overlap detected between elements (IoU={iou:.2f})",
                        "details": f"Element {i} and Element {j} overlap",
                        "element1": all_elements[i],
                        "element2": all_elements[j],
                    })
        
        return issues
    
    def _calculate_iou(self, box1: List[int], box2: List[int]) -> float:
        """计算两个边界框的IoU。"""
        # 计算交集
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])
        
        if x2 < x1 or y2 < y1:
            return 0.0
        
        intersection = (x2 - x1) * (y2 - y1)
        
        # 计算并集
        area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
        area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def _analyze_contrast(self, img_rgb: np.ndarray) -> List[str]:
        """分析对比度问题。"""
        issues = []
        
        # 转换为LAB颜色空间（更好地表示感知对比度）
        lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
        
        # 计算亮度通道的标准差
        l_channel = lab[:, :, 0]
        contrast = np.std(l_channel) / 255.0
        
        if contrast < self.min_contrast:
            issues.append({
                "type": "contrast",
                "severity": "medium",
                "message": f"Low contrast detected (score={contrast:.2f})",
                "details": "Text may be hard to read",
            })
        
        return issues
    
    def _detect_small_text(self, text_regions: List[Dict]) -> List[str]:
        """检测过小的文本。"""
        issues = []
        
        for region in text_regions:
            height = region["height"]
            
            if height < self.min_text_height:
                issues.append({
                    "type": "small_text",
                    "severity": "high",
                    "message": f"Text too small (height={height}px)",
                    "details": "Text may be unreadable when projected",
                    "element": region,
                })
        
        return issues
    
    def _analyze_whitespace(self, img: np.ndarray) -> Dict:
        """分析空白区域。"""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 检测白色区域（像素值 > 240）
        white_mask = gray > 240
        white_ratio = np.sum(white_mask) / white_mask.size
        
        return {
            "white_ratio": float(white_ratio),
            "has_sufficient_whitespace": white_ratio > 0.3,
        }
    
    def _merge_overlapping_boxes(self, boxes: List[Dict]) -> List[Dict]:
        """合并重叠的边界框。"""
        if not boxes:
            return boxes
        
        # 按面积排序
        boxes_sorted = sorted(boxes, key=lambda x: x["area"], reverse=True)
        
        merged = []
        for box in boxes_sorted:
            is_merged = False
            for m in merged:
                iou = self._calculate_iou(box["bbox"], m["bbox"])
                if iou > 0.5:
                    # 合并边界框
                    m["bbox"] = [
                        min(box["bbox"][0], m["bbox"][0]),
                        min(box["bbox"][1], m["bbox"][1]),
                        max(box["bbox"][2], m["bbox"][2]),
                        max(box["bbox"][3], m["bbox"][3]),
                    ]
                    is_merged = True
                    break
            
            if not is_merged:
                merged.append(box)
        
        return merged
    
    def _calculate_layout_score(self, results: Dict) -> float:
        """计算布局质量评分 (0-100)。"""
        score = 100.0
        
        # 根据问题数量扣分
        num_issues = len(results["issues"])
        score -= num_issues * 10
        
        # 根据问题严重程度扣分
        for issue in results["issues"]:
            if issue["severity"] == "high":
                score -= 15
            elif issue["severity"] == "medium":
                score -= 10
            else:
                score -= 5
        
        # 确保分数在0-100之间
        return max(0.0, min(100.0, score))
    
    def _generate_suggestions(self, results: Dict) -> List[str]:
        """生成改进建议。"""
        suggestions = []
        
        for issue in results["issues"]:
            if issue["type"] == "overlap":
                suggestions.append("Reposition overlapping elements")
            elif issue["type"] == "alignment":
                suggestions.append("Align elements consistently")
            elif issue["type"] == "contrast":
                suggestions.append("Increase contrast between text and background")
            elif issue["type"] == "small_text":
                suggestions.append("Increase font size for better readability")
        
        return list(set(suggestions))  # 去重


def analyze_ppt_images(image_paths: List[str]) -> List[Dict]:
    """
    便捷函数：分析多张PPT图片。
    
    Args:
        image_paths: 图片路径列表
    
    Returns:
        分析结果列表
    """
    analyzer = OpenCVLayoutAnalyzer()
    results = []
    
    for path in image_paths:
        result = analyzer.analyze_image(path)
        results.append(result)
    
    return results


if __name__ == "__main__":
    # 测试
    import logging
    logging.basicConfig(level=logging.INFO)
    
    analyzer = OpenCVLayoutAnalyzer()
    
    # 分析测试图片
    test_image = "output/preview_hq/slide_0000.png"
    if os.path.exists(test_image):
        result = analyzer.analyze_image(test_image)
        print(f"Layout Score: {result['layout_score']}")
        print(f"Issues: {len(result['issues'])}")
        for issue in result["issues"][:3]:
            print(f"  - {issue['type']}: {issue['message']}")
    else:
        print(f"Test image not found: {test_image}")

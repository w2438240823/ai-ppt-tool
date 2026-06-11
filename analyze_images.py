"""
分析图片的像素分布，找出背景色特征
"""
import os
import numpy as np
from PIL import Image

source_dir = r"C:\Users\24382\Desktop\透明背景\透明背景"

# 分析前几张图片的边缘像素（通常是背景）
images = [
    "b2115a7afe6f52e93d527ae66be8ae8c.jpg",
    "微信图片_20260607091847_566_26.png",
    "微信图片_20260607092107_577_26.png",
]

for img_name in images:
    img_path = os.path.join(source_dir, img_name)
    if not os.path.exists(img_path):
        print(f"文件不存在: {img_path}")
        continue
    
    img = Image.open(img_path).convert("RGBA")
    data = np.array(img)
    h, w = data.shape[:2]
    
    print(f"\n{'='*60}")
    print(f"图片: {img_name}")
    print(f"尺寸: {w} x {h}")
    
    # 采样四角和四边中间的像素
    samples = []
    positions = [
        (0, 0), (0, w//2), (0, w-1),           # 顶部
        (h//2, 0), (h//2, w-1),                  # 左右中
        (h-1, 0), (h-1, w//2), (h-1, w-1),      # 底部
        (h//2, w//2),                             # 中心
    ]
    
    for y, x in positions:
        y = min(y, h-1)
        x = min(x, w-1)
        px = data[y, x]
        samples.append(px)
        print(f"  位置({x},{y}): RGBA=({px[0]},{px[1]},{px[2]},{px[3]})")
    
    # 分析边缘区域的像素分布
    border_width = 5
    border_pixels = []
    
    # 顶部和底部边缘
    for x in range(0, w, 5):
        for y in range(border_width):
            border_pixels.append(data[y, x])
        for y in range(h - border_width, h):
            border_pixels.append(data[y, x])
    
    # 左右边缘
    for y in range(0, h, 5):
        for x in range(border_width):
            border_pixels.append(data[y, x])
        for x in range(w - border_width, w):
            border_pixels.append(data[y, x])
    
    border_pixels = np.array(border_pixels)
    
    # 统计常见颜色
    from collections import Counter
    # 将颜色量化以找出最常见的背景色
    quantized = []
    for px in border_pixels:
        r, g, b = px[0]//10*10, px[1]//10*10, px[2]//10*10
        quantized.append((r, g, b))
    
    counter = Counter(quantized)
    print(f"\n  边缘区域最常见的颜色 (Top 10):")
    for color, count in counter.most_common(10):
        pct = count / len(quantized) * 100
        print(f"    RGB({color[0]},{color[1]},{color[2]}) - {count}次 ({pct:.1f}%)")
    
    # 分析alpha通道
    if data.shape[2] == 4:
        alpha = data[:,:,3]
        unique_alpha = np.unique(alpha)
        print(f"\n  Alpha通道唯一值: {unique_alpha[:20]}")
        print(f"  透明像素比例: {np.sum(alpha == 0) / alpha.size * 100:.1f}%")
        print(f"  完全不透明像素比例: {np.sum(alpha == 255) / alpha.size * 100:.1f}%")
        print(f"  半透明像素比例: {np.sum((alpha > 0) & (alpha < 255)) / alpha.size * 100:.1f}%")
    
    # 检查是否有纯色背景
    # 查看第一行像素的颜色
    first_row = data[0, :]
    print(f"\n  第一行像素采样 (每{w//10}个):")
    for i in range(0, w, max(1, w//10)):
        px = first_row[i]
        print(f"    ({i},{0}): RGB({px[0]},{px[1]},{px[2]}) A={px[3]}")

print("\n" + "="*60)
print("分析完成！")

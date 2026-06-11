"""
快速验证处理后的图片透明效果
"""
import os
import numpy as np
from PIL import Image

output_dir = r"d:\cursor\Ppt\output\transparent"

images = [f for f in os.listdir(output_dir) if f.endswith("_transparent.png")]

print(f"共 {len(images)} 张处理后的图片:\n")
print(f"{'图片':<50} {'尺寸':<15} {'透明比例':<12}")
print("-" * 80)

for img_name in sorted(images):
    img_path = os.path.join(output_dir, img_name)
    img = Image.open(img_path)
    data = np.array(img)
    
    if data.shape[2] >= 4:
        alpha = data[:,:,3]
        transparent_pct = np.sum(alpha == 0) / alpha.size * 100
        print(f"{img_name:<50} {data.shape[1]}x{data.shape[0]:<7} {transparent_pct:>6.1f}%")
    else:
        print(f"{img_name:<50} {data.shape[1]}x{data.shape[0]:<7} 无alpha通道")

print("\n处理方式: rembg AI (u2net 深度学习模型)")
print("输出目录:", output_dir)

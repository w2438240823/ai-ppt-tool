"""
使用 rembg (AI抠图) 批量去除图片背景
基于深度学习模型，智能识别前景/背景
"""
import os
import numpy as np
from PIL import Image
from rembg import remove, new_session
import io

def remove_background_ai(input_path, output_path):
    """
    使用 rembg AI 模型去除背景
    返回处理结果
    """
    with open(input_path, "rb") as f:
        input_data = f.read()
    
    # 使用 rembg 的默认模型 (u2net) 去除背景
    output_data = remove(input_data)
    
    # 保存结果
    with open(output_path, "wb") as f:
        f.write(output_data)
    
    return True

def post_process_edges(output_path):
    """
    后处理：优化边缘，去除残留的白色光晕
    """
    img = Image.open(output_path).convert("RGBA")
    data = np.array(img)
    
    r, g, b, a = data[:,:,0], data[:,:,1], data[:,:,2], data[:,:,3]
    
    # 找到半透明像素（可能是边缘残留）
    semi_transparent = (a > 0) & (a < 200)
    
    # 对于半透明的浅色像素，进一步降低其不透明度
    light_pixels = (r > 200) & (g > 200) & (b > 200) & semi_transparent
    data[light_pixels, 3] = (data[light_pixels, 3] * 0.3).astype(np.uint8)
    
    # 对于半透明但颜色较暗的像素，保持其alpha
    # 不做额外处理
    
    result = Image.fromarray(data)
    result.save(output_path, "PNG")
    return output_path

def main():
    source_dir = r"C:\Users\24382\Desktop\透明背景\透明背景"
    
    # 用户指定的17张图片
    images = [
        "b2115a7afe6f52e93d527ae66be8ae8c.jpg",
        "微信图片_20260607091847_566_26.png",
        "微信图片_20260607091849_567_26.png",
        "微信图片_20260607091852_568_26.png",
        "微信图片_20260607092044_571_26.png",
        "微信图片_20260607092054_573_26.png",
        "微信图片_20260607092057_574_26.png",
        "微信图片_20260607092101_575_26.png",
        "微信图片_20260607092107_577_26.png",
        "微信图片_20260607092108_578_26.png",
        "微信图片_20260607092109_579_26.png",
        "微信图片_20260607092111_580_26.png",
        "微信图片_20260607092112_581_26.png",
        "微信图片_20260607092115_582_26.png",
        "微信图片_20260607092119_583_26.png",
        "微信图片_20260607092124_585_26.png",
        "微信图片_20260607092210_588_26.png",
    ]
    
    # 创建输出目录
    output_dir = r"d:\cursor\Ppt\output\transparent"
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"使用 rembg AI 抠图处理 {len(images)} 张图片...\n")
    print("=" * 60)
    
    processed = 0
    failed = []
    
    for i, img_name in enumerate(images):
        input_path = os.path.join(source_dir, img_name)
        
        if not os.path.exists(input_path):
            print(f"[跳过] 文件不存在: {img_name}")
            failed.append(img_name)
            continue
        
        base_name = os.path.splitext(img_name)[0]
        output_path = os.path.join(output_dir, f"{base_name}_transparent.png")
        
        print(f"[{i+1}/{len(images)}] 处理中: {img_name}...", end=" ")
        
        try:
            remove_background_ai(input_path, output_path)
            post_process_edges(output_path)
            
            # 验证结果
            result_img = Image.open(output_path)
            result_data = np.array(result_img)
            if result_data.shape[2] >= 4:
                alpha = result_data[:,:,3]
                transparent_pct = np.sum(alpha == 0) / alpha.size * 100
                print(f"OK (透明: {transparent_pct:.1f}%)")
            else:
                print("OK")
            
            processed += 1
        except Exception as e:
            print(f"失败: {e}")
            failed.append(img_name)
    
    print("\n" + "=" * 60)
    print(f"处理完成！成功: {processed}/{len(images)}")
    if failed:
        print(f"失败: {failed}")
    print(f"输出目录: {output_dir}")


if __name__ == "__main__":
    main()

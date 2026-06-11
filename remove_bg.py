"""
批量去除图片背景，将图片转换为透明背景PNG格式
"""
import os
from PIL import Image
import numpy as np

def remove_background(input_path, output_path, threshold=250):
    """
    去除图片背景（白色或接近白色的像素设为透明）
    对于已经有alpha通道的图片，保持原有透明度
    """
    img = Image.open(input_path).convert("RGBA")
    
    data = np.array(img)
    
    # 检查是否已有alpha通道且有透明区域
    if data.shape[2] == 3:
        # 如果没有alpha通道，添加一个
        alpha = np.ones((data.shape[0], data.shape[1]), dtype=np.uint8) * 255
        data = np.dstack((data, alpha))
    
    r, g, b, a = data[:,:,0], data[:,:,1], data[:,:,2], data[:,:,3]
    
    # 识别接近白色/浅色的背景像素
    # 条件：RGB值都较高，且当前alpha通道不透明
    white_mask = (r > threshold) & (g > threshold) & (b > threshold) & (a > 128)
    
    # 对于棋盘格透明背景的图片，检测典型的透明背景颜色模式
    # 检测灰白色棋盘格区域 (接近 #f0f0f0 或 #e8e8e8 等典型值)
    light_gray_mask = (
        ((r > 230) & (r < 255)) &
        ((g > 230) & (g < 255)) &
        ((b > 230) & (b < 255))
    )
    
    # 组合所有需要透明的区域
    transparent_mask = white_mask | light_gray_mask
    
    # 将检测到的背景设为透明
    data[transparent_mask, 3] = 0
    
    # 创建结果图像
    result = Image.fromarray(data)
    
    # 保存为PNG（支持透明）
    result.save(output_path, "PNG")
    
    print(f"已处理: {os.path.basename(input_path)} -> {os.path.basename(output_path)}")
    return output_path


def main():
    # 输入图片路径列表（用户提供的17张图片）
    source_dir = r"C:\Users\24382\Desktop\透明背景\透明背景"
    
    images = [
        os.path.join(source_dir, "b2115a7afe6f52e93d527ae66be8ae8c.jpg"),
        os.path.join(source_dir, "微信图片_20260607091847_566_26.png"),
        os.path.join(source_dir, "微信图片_20260607091849_567_26.png"),
        os.path.join(source_dir, "微信图片_20260607091852_568_26.png"),
        os.path.join(source_dir, "微信图片_20260607092044_571_26.png"),
        os.path.join(source_dir, "微信图片_20260607092054_573_26.png"),
        os.path.join(source_dir, "微信图片_20260607092057_574_26.png"),
        os.path.join(source_dir, "微信图片_20260607092101_575_26.png"),
        os.path.join(source_dir, "微信图片_20260607092107_577_26.png"),
        os.path.join(source_dir, "微信图片_20260607092108_578_26.png"),
        os.path.join(source_dir, "微信图片_20260607092109_579_26.png"),
        os.path.join(source_dir, "微信图片_20260607092111_580_26.png"),
        os.path.join(source_dir, "微信图片_20260607092112_581_26.png"),
        os.path.join(source_dir, "微信图片_20260607092115_582_26.png"),
        os.path.join(source_dir, "微信图片_20260607092119_583_26.png"),
        os.path.join(source_dir, "微信图片_20260607092124_585_26.png"),
        os.path.join(source_dir, "微信图片_20260607092210_588_26.png"),
    ]
    
    # 创建输出目录
    output_dir = r"d:\cursor\Ppt\output\transparent"
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"开始处理 {len(images)} 张图片...\n")
    
    processed = []
    for i, img_path in enumerate(images):
        if os.path.exists(img_path):
            base_name = os.path.splitext(os.path.basename(img_path))[0]
            output_path = os.path.join(output_dir, f"{base_name}_transparent.png")
            try:
                result = remove_background(img_path, output_path)
                processed.append(result)
            except Exception as e:
                print(f"处理失败: {img_path}, 错误: {e}")
        else:
            print(f"文件不存在: {img_path}")
    
    print(f"\n处理完成！共成功处理 {len(processed)} 张图片")
    print(f"输出目录: {output_dir}")
    
    return processed


if __name__ == "__main__":
    main()

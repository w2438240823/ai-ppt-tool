"""
创建测试用的PPT文件。
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN


def create_test_ppt():
    """创建一个简单的测试PPT。"""
    prs = Presentation()
    
    # 第1页：标题页
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    
    title.text = "测试PPT"
    subtitle.text = "DeepPresenter功能测试"
    
    # 第2页：内容页（有布局问题）
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    title = slide.shapes.title
    title.text = "布局问题示例"
    
    # 添加几个文本框（故意制造重叠和对齐问题）
    left = Inches(1)
    top = Inches(2)
    width = Inches(4)
    height = Inches(1)
    
    textbox1 = slide.shapes.add_textbox(left, top, width, height)
    textbox1.text = "这是一个文本框，位置比较靠左"
    
    textbox2 = slide.shapes.add_textbox(left + Inches(3.5), top, width, height)
    textbox2.text = "这是另一个文本框，与第一个有重叠"
    
    textbox3 = slide.shapes.add_textbox(left, top + Inches(1.5), width + Inches(2), height)
    textbox3.text = "这是一个很长的文本框，文本内容比较多，可能会超出边界"
    
    # 第3页：正常内容页
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    title = slide.shapes.title
    title.text = "正常内容页"
    
    body = slide.placeholders[1]
    body.text = "这是一个正常的内容页\n\n- 要点1\n- 要点2\n- 要点3"
    
    # 保存
    output_path = "samples/demo.pptx"
    prs.save(output_path)
    print(f"测试PPT已创建: {output_path}")
    
    return output_path


if __name__ == "__main__":
    create_test_ppt()

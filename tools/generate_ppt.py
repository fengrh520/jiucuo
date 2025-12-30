from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
import os

TITLE_FONT = "Microsoft YaHei"
BODY_FONT = "Microsoft YaHei"
PRIMARY = RGBColor(59, 130, 246)  # #3b82f6
ACCENT = RGBColor(34, 197, 94)    # #22c55e
TEXT_DARK = RGBColor(17, 24, 39)  # #111827
TEXT_LIGHT = RGBColor(229, 231, 235)  # #e5e7eb

def set_bg(slide, dark=False):
    fill = slide.background.fill
    fill.solid()
    if dark:
        fill.fore_color.rgb = RGBColor(11, 15, 25)  # 深色背景
    else:
        fill.fore_color.rgb = RGBColor(245, 247, 251)  # 浅色背景

def add_title(prs, title, subtitle=None, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # blank
    set_bg(slide, dark)
    left = Inches(0.8)
    top = Inches(1.2)
    width = Inches(8.0)
    height = Inches(1.2)
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    p.alignment = PP_ALIGN.LEFT
    run.font.name = TITLE_FONT
    run.font.size = Pt(40)
    run.font.bold = True
    run.font.color.rgb = PRIMARY if not dark else TEXT_LIGHT
    if subtitle:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = subtitle
        p2.alignment = PP_ALIGN.LEFT
        r2.font.name = BODY_FONT
        r2.font.size = Pt(20)
        r2.font.color.rgb = ACCENT if not dark else TEXT_LIGHT
    # logo
    logo_path = os.path.join(os.path.dirname(__file__), "..", "static", "img", "logo.png")
    if os.path.exists(logo_path):
        slide.shapes.add_picture(logo_path, Inches(9.0), Inches(0.6), height=Inches(0.9))
    return slide

def add_bullet_slide(prs, title, items, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    set_bg(slide, dark)
    # title
    tbox = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(8.5), Inches(1.0))
    ttf = tbox.text_frame
    ttf.clear()
    p = ttf.paragraphs[0]
    r = p.add_run()
    r.text = title
    p.alignment = PP_ALIGN.LEFT
    r.font.name = TITLE_FONT
    r.font.size = Pt(30)
    r.font.bold = True
    r.font.color.rgb = PRIMARY if not dark else TEXT_LIGHT
    # bullets
    b = slide.shapes.add_textbox(Inches(0.8), Inches(1.7), Inches(8.5), Inches(5.0))
    bf = b.text_frame
    bf.clear()
    for idx, it in enumerate(items):
        par = bf.add_paragraph() if idx > 0 else bf.paragraphs[0]
        par.text = it
        par.level = 0
        par.font.name = BODY_FONT
        par.font.size = Pt(20)
        par.font.color.rgb = TEXT_DARK if not dark else TEXT_LIGHT
    return slide

def main():
    prs = Presentation()
    # 封面
    add_title(prs, "中文智能纠错系统", "产品说明（背景/核心/展望）", dark=False)
    # 模块一：背景与目的
    add_bullet_slide(prs, "背景与目的", [
        "降低中文文本错别字、标点与语法错误的发布风险",
        "提供在线纠错与文档批量纠错，提升写作与出版效率",
        "支持企业运营上线场景：后台管理、日志与监控面板",
    ], dark=False)
    # 模块二：核心模块
    add_bullet_slide(prs, "核心模块", [
        "在线纠错：段落/句子纠错、详细对比、复制采纳",
        "文档纠错：支持 TXT/DOCX，生成纠错报告",
        "系统设置：自定义词典（白名单）、云端增强配置",
        "模型训练：MacBERT 微调，活跃模型一键切换",
        "监控面板：ECharts 仪表盘、TensorBoard 训练可视化",
        "技术栈：Django + MacBERT + ECharts + TensorBoard + MySQL",
    ], dark=False)
    # 模块三：未来展望（结合行业能力）
    add_bullet_slide(prs, "未来展望", [
        "扩展错误类别：同音/形近/搭配/成语/语法/语义/标点匹配",
        "高级检查：大小写修正、逻辑一致性、分子式与专业文本修正",
        "生成增强：总结、扩写、提纲、邮件回复、语气改写",
        "多语言转换：文言文/繁体/英文/中文等跨域转换",
        "移动端与API：开放 REST API，优化手机端交互与性能",
        "生产化：HTTPS、限流与审计、云数据库与备份、可观测性完善",
    ], dark=False)
    # 深色版摘要（可选，便于演示）
    add_title(prs, "系统摘要（暗色）", "适配深色模式的快速要点", dark=True)
    add_bullet_slide(prs, "要点", [
        "全局暗色适配：输入框、上传区、卡片、背景统一切换",
        "Toast 通知替代弹窗，交互更连贯",
        "品牌 Logo 与主题色一致，风格与企业站齐平",
    ], dark=True)
    out_path = os.path.join(os.path.dirname(__file__), "..", "中文智能纠错系统-产品说明.pptx")
    prs.save(out_path)
    print("PPT 已生成：", out_path)

if __name__ == "__main__":
    main()

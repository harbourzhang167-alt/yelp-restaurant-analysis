"""Generate two editable reports, with a shared numerical source for Markdown."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from chapters import pages, OUTPUTS, OUT, CHARTS

NAVY, MUTED, TEAL, LIGHT = "16334A", "435E72", "007367", "EAF5F3"
WIDTH = 165


def element(name, **attrs):
    obj = OxmlElement("w:"+name)
    for attr, value in attrs.items():
        obj.set(qn("w:"+attr), str(value))
    return obj


def fmt(run, size, color=NAVY, bold=False):
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    return run


def style(p, top=0, bottom=0, spacing=14):
    f = p.paragraph_format
    f.space_before, f.space_after = Pt(top), Pt(bottom)
    f.line_spacing = Pt(spacing)
    f.widow_control = False
    f.keep_with_next = False
    return p


def line(d, text, size=11, color=NAVY, bold=False, top=0, bottom=0, spacing=15, kind=None):
    p = style(d.add_paragraph(style=kind), top, bottom, spacing)
    fmt(p.add_run(text),size,color,bold)
    return p


def table(d, page, zh):
    tab = d.add_table(rows=0, cols=len(page.columns))
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.autofit = False
    w = {3:[44,61,67],4:[46,37,34,48],5:[38,29,30,35,33]}[len(page.columns)]
    for col, width in zip(tab.columns,w):
        col.width = Mm(width)
    for i, values in enumerate([page.columns]+page.rows):
        row = tab.add_row()
        row.height = Pt(20)
        tr = row._tr.get_or_add_trPr()
        tr.append(element("cantSplit"))
        if i==0:
            tr.append(element("tblHeader"))
        for k,(cell,value) in enumerate(zip(row.cells,values)):
            cell.width = Mm(w[k])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell._tc.get_or_add_tcPr().append(element("shd",fill=NAVY if not i else ("EAF1F4" if i%2 else "F6F9FA")))
            p = style(cell.paragraphs[0],spacing=14)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if k==0 else WD_ALIGN_PARAGRAPH.RIGHT
            fmt(p.add_run(str(value)),9 if zh else 10,"FFFFFF" if not i else NAVY, i==0 or k==0)


def add_chart(d, filename, alt, width):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    f = p.paragraph_format
    f.line_spacing = 1.0
    f.space_before, f.space_after = Pt(5), Pt(7)
    shape=p.add_run().add_picture(str(CHARTS/filename),width=Mm(width))
    shape._inline.docPr.set("descr",alt)


def build_word(lang,sections):
    zh=lang=="zh"
    title="Yelp 餐厅研究   /   断评与复评" if zh else "Yelp restaurant study   /   Review gaps and returns"
    d=Document()
    d.core_properties.title=title+"   /   V3"
    d.core_properties.author="BDAO Group 4"
    for key in ["Normal","Title","Heading 1","Header","Footer"]:
        style_obj=d.styles[key]
        style_obj.font.name="Times New Roman"
        f=style_obj.element.get_or_add_rPr().rFonts
        for prop in list(f.attrib):
            if "theme" in prop.lower(): del f.attrib[prop]
        f.set(qn("w:eastAsia"),"Microsoft YaHei")
        for border in style_obj.element.xpath("./w:pPr/w:pBdr/w:bottom"):
            border.set(qn("w:val"),"nil")
    section=d.sections[0]
    section.page_width,section.page_height=Mm(215.9),Mm(279.4)
    section.left_margin=section.right_margin=Mm(25.4)
    section.top_margin=section.bottom_margin=Mm(25.4)
    section.header_distance=section.footer_distance=Mm(13.5)
    hp=style(section.header.paragraphs[0],spacing=14)
    hp.style = d.styles['Normal']
    hp.paragraph_format.tab_stops.add_tab_stop(Mm(163),WD_TAB_ALIGNMENT.RIGHT)
    fmt(hp.add_run(title),10,NAVY,True)
    fmt(hp.add_run("\tV3    /    BDAO"),10,TEAL,True)
    fp=style(section.footer.paragraphs[0],spacing=14)
    fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fp._p.append(element("fldSimple",instr="PAGE"))
    for i,page in enumerate(sections):
        p=line(d,page.title,18 if i==0 else 16,"111111",True,0,6,26,"Title" if not i else "Heading 1")
        p.paragraph_format.page_break_before=bool(i)
        p.paragraph_format.keep_with_next=True
        line(d,page.lead,11.5 if zh else 12,NAVY,False,1,4,17)
        add_chart(d,OUTPUTS[i],page.title,163)
        table(d,page,zh)
        line(d,page.method,10.5 if zh else 11,MUTED,False,10,5,15.5)
        line(d,"如何解读" if zh else "Interpretation",11,TEAL,True,4,2,15)
        line(d,page.decision,11 if zh else 12,NAVY,False,1,2,16.5)
    d.save(OUT/f"report-{lang}.docx")


def build_md(lang,sections):
    zh=lang=="zh"
    name="FINDINGS.md" if zh else "FINDINGS_EN.md"
    content=["# Yelp 餐厅研究 V3　评论中断预警与复评预测" if zh else "# Yelp restaurant study V3 — forecasting review gaps and returns",
        "[English](FINDINGS_EN.md) / [中文 Word 报告](report-zh.docx)" if zh else "[中文](FINDINGS.md) / [English Word report](report-en.docx)",
        "断评指一整年没有 Yelp 餐厅评论，复评指随后一年重新出现评论。模型只用于跟踪平台活动。" if zh else
        "A gap means no restaurant reviews for a full calendar year. A return means at least one review in the following year. Both targets describe activity on Yelp."]
    for i,page in enumerate(sections):
        content.extend([f"## {i+1}　{page.title}",page.lead,f"![{page.title}](charts/{OUTPUTS[i]})"])
        rows=[page.columns,["---"]+["---:"]*(len(page.columns)-1)]+page.rows
        content.append("\n".join("| "+" | ".join(row)+" |" for row in rows))
        content.extend([page.method,"> "+page.decision,
            f"[{'相关汇总表' if zh else 'Supporting table'}](tables/{page.evidence}.csv)"])
    content.extend(["## 核验与限制" if zh else "## Checks and limitations",
        "从导出表读取评论日期、打卡时间和短评时间。975,546 条完整期门店季度计数与逐日评论汇总一致。断评回测从结果年 2008 年起构造训练历史，复评从 2013 年起。完整模型为带岭惩罚的逻辑回归，填补和标准化只用训练折。按结果年分别训练与留出，对照模型只用前两个完整结果年。" if zh else
        "We reconciled 975,546 complete-period store-quarter counts with daily reviews. Training history begins with outcome year 2008 for gaps and 2013 for returns. The ridge logistic models use training-fold imputation and scaling. Each test holds out a later year. The recent alternative uses only the two preceding complete outcome years.",
        "图 5 的每个区间来自同一年度内配对重抽，未调整多重比较。图 7 仅显示合并年度后至少 30 次预测的概率分组，汇总表包含全部非空分组。按门店聚类的 Brier 差异区间保留重复观测，未涵盖模型重训的不确定性。" if zh else
        "Figure 5 uses paired resampling within year without adjustment for multiple comparisons. Figure 7 shows pooled probability bands with at least 30 predictions. All occupied bands are in the tables. Brier difference intervals cluster by store and hold fitted predictions fixed.",
        "[Input audit](tables/inputs.csv) / [Activity](tables/stream.csv) / [Markets](tables/markets.csv) / [Strata](tables/adjusted.csv) / [Capacity](tables/capacity.csv) / [Reliability](tables/calibration_bins.csv)"])
    (OUT/name).write_text("\n\n".join(content)+"\n",encoding="utf-8",newline="\n")


if __name__=="__main__":
    for lang in ("zh","en"):
        sections=pages(lang)
        build_word(lang,sections)
        build_md(lang,sections)
        print("Built",lang,len(sections),"sections")

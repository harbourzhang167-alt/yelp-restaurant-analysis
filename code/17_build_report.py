"""Generate two editable reports, with a shared numerical source for Markdown."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reports import make_pages, meta, FILES, TITLES
from v2 import OUT, CHARTS, read

NAVY, MUTED, TEAL, LIGHT = "16334A", "435E72", "007367", "EAF5F3"
WIDTH = 172


def element(name, **attrs):
    obj = OxmlElement("w:"+name)
    for attr, value in attrs.items():
        obj.set(qn("w:"+attr), str(value))
    return obj


def fmt(run, size, color=NAVY, bold=False):
    run.font.name = "Calibri"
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
    w = {3:[44,61,67],4:[48,37,36,51],5:[36,33,33,33,37]}[len(page.columns)]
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
            fmt(p.add_run(str(value)),9.5 if zh else 10,"FFFFFF" if not i else NAVY, i==0 or k==0)


def add_chart(d, filename, alt, width):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    f = p.paragraph_format
    f.line_spacing = 1.0
    f.space_before, f.space_after = Pt(5), Pt(7)
    shape=p.add_run().add_picture(str(CHARTS/filename),width=Mm(width))
    shape._inline.docPr.set("descr",alt)


def build_word(lang, pages):
    zh=lang=="zh"
    title = "Yelp 餐厅研究" if zh else "Yelp restaurant study"
    d = Document()
    d.core_properties.title = title + "  /  V2"
    d.core_properties.author = "BDAO Group 4"
    section = d.sections[0]
    section.page_width, section.page_height = Mm(210),Mm(297)
    section.left_margin = section.right_margin = Mm(19)
    section.top_margin, section.bottom_margin = Mm(19),Mm(18)
    section.header_distance = section.footer_distance = Mm(10)
    for obj, left, right in [
            (section.header, title.upper(), "BDAO     /     UNIVERSITY OF AUCKLAND"),
            (section.footer, "Yelp Academic Dataset     /     Group 4     •     V2", " ") ]:
        p = style(obj.paragraphs[0],spacing=13)
        p.paragraph_format.tab_stops.add_tab_stop(Mm(WIDTH-1),WD_TAB_ALIGNMENT.RIGHT)
        fmt(p.add_run(left),9,MUTED,True)
        fmt(p.add_run("\t"+right),9,TEAL,True)
        if right==" ":
            p._p.append(element("fldSimple",instr="PAGE"))
    s = meta("03_scope")
    window=meta("08_scope")
    line(d,"研究摘要     /     V2" if zh else "RESEARCH BRIEF     /     V2",11,TEAL,True,14,9)
    line(d,"密集商圈的餐厅表现如何？" if zh else "What changes in dense areas?",26,NAVY,True,0,9,37,"Title")
    line(d, f"Yelp 收录的 {s['stores']:,} 家餐厅  ·  评论截至 {window['cutoff']}" if zh else
         f"{s['stores']:,} restaurants in the Yelp sample     /     Reviews through {window['cutoff']}",12,MUTED,False,0,10,18)
    line(d, pages[2].lead,13,NAVY,False,2,3,20)
    add_chart(d,"fig20_method_chain.png","分析设计" if zh else "Study design",165)
    line(d,"如何解读结果" if zh else "Reading the results",14,TEAL,True,8,5,20)
    line(d,"快照记录某一时点的营业状态。打卡记录平台活动，盈利情景依赖假设。评论中断可以用时间序列检验，但无法证实闭店。核实具体门店时，还需营业日期、订单和租金等独立资料。" if zh else
         "A snapshot records status at a point in time. Check-ins measure platform activity. Modeled returns depend on assumptions. Review gaps can be tested over time, but cannot confirm closure. A venue-level decision requires independent trading dates, orders and lease terms.",11,NAVY,False,0,8,16)
    for i,topic in enumerate(TITLES[lang]):
        p = line(d,topic,11,MUTED,False,1,1,15)
        p.paragraph_format.tab_stops.add_tab_stop(Mm(170),WD_TAB_ALIGNMENT.RIGHT)
        fmt(p.add_run(f"\t{2*i+2:02d}  –  {2*i+3:02d}"),10,TEAL,True)
    for i,page in enumerate(pages):
        p = line(d,f"{i//2+1:02d}     /     {page.topic.upper()}",10,TEAL,True,0,4,15)
        p.paragraph_format.page_break_before = True
        line(d,page.title,19 if zh else 21,NAVY,True,0,5,28,"Heading 1")
        line(d,page.lead,11.5 if zh else 12,NAVY,False,1,2,17)
        add_chart(d,page.fig,page.title,169)
        table(d,page,zh)
        line(d,page.method,10.5 if zh else 11,MUTED,False,10,5,16)
        line(d,"解读" if zh else "Interpretation",11,TEAL,True,5,2,16)
        line(d,page.takeaway,11,NAVY,False,0,2,16)
    d.save(OUT/f"report-{lang}.docx")


def write(name, text):
    (OUT/name).write_text(text.strip()+"\n",encoding="utf-8",newline="\n")


def build_markdown(lang,pages):
    zh = lang=="zh"
    for i, name in enumerate(FILES[lang]):
        other = "en" if zh else "zh"
        links = [f"[{TITLES[lang][j]}]({fname})" for j,fname in enumerate(FILES[lang]) if j!=i]
        links.append(f"[{'English' if zh else '中文'}]({FILES[other][i]})")
        links.append(f"[{'完整报告' if zh else 'Full report'}](report-{lang}.docx)")
        content = [f"# {TITLES[lang][i]} · V2", "  ·  ".join(links)]
        for page in pages[2*i:2*i+2]:
            content.extend([f"## {page.title}",page.lead,f"![{page.title}](charts/{page.fig})"])
            data = [page.columns,["---"]+["---:"]*(len(page.columns)-1)]+page.rows
            content.append("\n".join("| "+" | ".join(row)+" |" for row in data))
            content.extend([page.method,"> "+page.takeaway])
        if i==0:
            content.append("[城市内密度比较](charts/fig12_density_within_city.png) · [校准图](charts/fig10_risk_deciles.png)" if zh else
                           "[Within-city comparisons](charts/fig12_density_within_city.png) · [Calibration](charts/fig10_risk_deciles.png)")
        if i==2:
            content.extend(["### 收支模型" if zh else "### Scenario arithmetic",
                "V 和 M 分别为各组的打卡总次数中位数和观测月数中位数，t 是平均价格档位，c 是每次打卡对应的假设到店量。m 是贡献毛利率，F 是每月租金以外的固定成本。租金按密度组等比递增，k 是 D10 相对 D1 的租金倍数，j 从 1 至 10。" if zh else
                "V and M are separate medians of total check-ins and observed months. t is mean price tier and c is assumed visits per check-in. m denotes the contribution margin and F monthly non-rent fixed costs. Rent rises geometrically across bands j from 1 to 10, with a D10 to D1 ratio k.",
                "`Net(j) = c × V(j) × 15 × [1 + 0.5 × (t(j) − 2)] × m − M(j) × [F + 8000 × k^((j−1)/9)]`",
                "[两种口径对照](charts/fig27_survival_vs_profit.png) · [固定成本](charts/fig29_fixed_cost_irrelevance.png)" if zh else
                "[Comparing the two populations](charts/fig27_survival_vs_profit.png) · [Fixed costs](charts/fig29_fixed_cost_irrelevance.png)"])
        if i==3:
            content.append("[各年度预测与实际值](charts/fig32_baseline_hazard.png)" if zh else "[Predicted and observed shares](charts/fig32_baseline_hazard.png)")
        content.append("[数据核验记录](01_profile.md)" if zh else "[Export checks](01_profile.md)")
        write(name,"\n\n".join(content))


if __name__ == "__main__":
    from project_notes import make_notes
    for lang in FILES:
        pages = make_pages(lang)
        build_word(lang,pages)
        build_markdown(lang,pages)
        print(lang, "Word and four chapters written")
    make_notes()

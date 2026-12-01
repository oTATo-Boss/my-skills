"""Editable DOCX and standalone, escaped HTML with character name color blocks."""
from io import BytesIO
from html import escape
from presentation import NameMatcher, foreground
import screenplay as s


def rows(data,eps,language='all',color_mode='names'):
    """Yield semantic paragraphs as (style, [(text, character_id), ...])."""
    p=data['project']; film=p['format']=='film'; chars={c['id']:c['name'] for c in data['characters']}; matcher=NameMatcher(data['characters'])
    def plain(t): return [(t,None)]
    def name(cid,t=None): return [(t or chars[cid],cid if color_mode!='none' else None)]
    def mentions(t): return list(matcher.spans(t)) if color_mode=='names' else plain(t)
    yield 'Title',plain('《'+p['title']+'》')
    if 'author' in p: yield 'Meta',plain('编剧：'+p['author'])
    if 'version' in p: yield 'Meta',plain('版本：'+p['version'])
    if color_mode!='none':
        used={cid for ep in eps for sc in ep['scenes'] for cid in sc['character_ids']}
        legend=plain('人物色标：')
        for cid in chars:
            if cid in used: legend+=name(cid)+plain('  ')
        yield 'Legend',legend
    for ep in eps:
        if not film: yield 'Episode',plain(f'第{ep["number"]:02d}集'+(' '+ep['title'] if 'title' in ep else ''))
        for sc in ep['scenes']:
            yield 'Scene',plain(f'{s.scene_number(ep,sc,film)} {s.heading(sc,True)}')
            cast=plain('人物：')
            for i,cid in enumerate(sc['character_ids']):
                if i: cast+=plain('、')
                cast+=name(cid)
            if sc['cast_status']=='incomplete': cast+=plain(('、' if sc['character_ids'] else '')+'待确认')
            elif not sc['character_ids']: cast+=plain('无')
            yield 'Cast',cast
            for e in sc['elements']:
                t=e['type']
                if t=='action': yield 'Action',plain('△ ')+mentions(e['text'])
                elif t=='dialogue':
                    cid=e['character_id']; cue=s.cue(e,chars,True); cue_suffix=cue[len(chars[cid]):]
                    label=name(cid)+plain(cue_suffix+'：')
                    if 'parenthetical' in e: label+=plain('（')+mentions(e['parenthetical'])+plain('）')
                    variants=s.text_variants(e,p,language)
                    if len(variants)==1: yield 'Dialogue',label+plain(variants[0][1])
                    else:
                        yield 'Cue',label
                        for i,(lang,txt) in enumerate(variants): yield ('TranslationLast' if i==len(variants)-1 else 'Translation'),plain(f'[{lang}] '+txt)
                else: yield 'Element',plain(s.label_text(e,True,p,language))
        if ep['status']=='complete': yield 'Ending',plain('（全剧完）' if film else '（本集完）')


def html(data,eps,language='all',color_mode='names'):
    colors={c['id']:c['color'] for c in data['characters']}
    out=['<!doctype html><html lang="'+escape(data['project']['language'],quote=True)+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(data['project']['title'])+'</title>',
         '<style>body{font:16px/1.7 system-ui,sans-serif;color:#20252b;max-width:780px;margin:32px auto;padding:0 24px}p{margin:0 0 7px;white-space:pre-wrap;overflow-wrap:anywhere}.Title{font-size:25px;font-weight:700}.Episode{font-size:20px;font-weight:700;margin:22px 0 10px}.Scene{font-size:17px;font-weight:700;border-bottom:1px solid #c8cdd3;margin:18px 0 6px;break-after:avoid}.Cast,.Legend,.Meta{font-size:14px;color:#47515d}.Dialogue,.Cue,.Translation,.TranslationLast{padding-left:1.25em}.Cue,.Translation{break-after:avoid}.Translation,.TranslationLast{margin-left:1em}.role{border-radius:3px;padding:1px 3px;box-decoration-break:clone;-webkit-box-decoration-break:clone}.Ending{text-align:center;margin-top:18px}@media print{body{margin:0;max-width:none}.role{print-color-adjust:exact;-webkit-print-color-adjust:exact}}</style></head><body>']
    for kind,spans in rows(data,eps,language,color_mode):
        fragments=[]
        for txt,cid in spans:
            v=escape(txt)
            if cid: v=f'<span class="role" data-character-id="{escape(cid,quote=True)}" style="background:{colors[cid]};color:{foreground(colors[cid])}">{v}</span>'
            fragments.append(v)
        tag='h1' if kind=='Title' else 'h2' if kind=='Episode' else 'h3' if kind=='Scene' else 'p'
        out.append(f'<{tag} class="{kind}">'+''.join(fragments)+f'</{tag}>')
    out.append('</body></html>')
    return '\n'.join(out)+'\n'


def docx(data,eps,language='all',color_mode='names'):
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.style import WD_STYLE_TYPE
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    d=Document(); sec=d.sections[0]; sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.left_margin=sec.right_margin=Cm(2.15);sec.top_margin=sec.bottom_margin=Cm(1.8)
    normal=d.styles['Normal'];normal.font.name='Arial';normal.font.size=Pt(11.5);normal.font.color.rgb=RGBColor.from_string('20252B')
    normal.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Noto Sans CJK SC')
    normal.paragraph_format.line_spacing=1.19;normal.paragraph_format.space_after=Pt(5);normal.paragraph_format.widow_control=True
    configs={'Title':(20,True,0,10),'Meta':(10,False,0,3),'Legend':(10,False,0,6),'Episode':(15,True,8,6),'Scene':(12,True,9,4),'Cast':(10.5,False,0,6),'Action':(11.5,False,0,3.5),'Dialogue':(11.5,False,0,5),'Cue':(11.5,False,0,1),'Translation':(11,False,0,2),'TranslationLast':(11,False,0,4),'Element':(11,False,0,4),'Ending':(11,False,7,0)}
    for kind,(size,bold,before,after) in configs.items():
        st=d.styles.add_style('Script'+kind,WD_STYLE_TYPE.PARAGRAPH);st.base_style=normal;st.font.size=Pt(size);st.font.bold=bold
        pf=st.paragraph_format;pf.space_before=Pt(before);pf.space_after=Pt(after)
        pf.keep_with_next=kind in ('Title','Meta','Legend','Episode','Scene','Cast','Cue','Translation')
        pf.keep_together=kind in ('Title','Episode','Scene','Cast','Dialogue','Cue','Translation','TranslationLast')
        if kind in ('Dialogue','Cue'): pf.left_indent=Cm(.5)
        if kind in ('Translation','TranslationLast'): pf.left_indent=Cm(.9)
        if kind=='Ending': pf.alignment=WD_ALIGN_PARAGRAPH.CENTER
    colors={c['id']:c['color'] for c in data['characters']}
    previous=None
    for kind,spans in rows(data,eps,language,color_mode):
        if kind=='Ending' and previous is not None: previous.paragraph_format.keep_with_next=True
        p=d.add_paragraph(style='Script'+kind)
        previous=p
        for text,cid in spans:
            r=p.add_run(text)
            if cid:
                r.font.bold=True;r.font.color.rgb=RGBColor.from_string(foreground(colors[cid])[1:]);shd=OxmlElement('w:shd');shd.set(qn('w:val'),'clear');shd.set(qn('w:color'),'auto');shd.set(qn('w:fill'),colors[cid][1:].upper());r._r.get_or_add_rPr().append(shd)
    footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run=footer.add_run('第 ');run.font.size=Pt(9);fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld);footer.add_run(' 页').font.size=Pt(9)
    d.core_properties.title=data['project']['title'];d.core_properties.author=data['project'].get('author','')
    buf=BytesIO();d.save(buf);return buf.getvalue()

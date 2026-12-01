#!/usr/bin/env python3
"""Validate canonical screenplay JSON and export common screenplay formats."""
import argparse
import json
import re
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
from jsonschema import Draft202012Validator
from migration import migrate
from presentation import assign_colors

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'assets' / 'screenplay.schema.json'
SET_CN = {'INT':'内','EXT':'外','INT_EXT':'内外','UNSPECIFIED':'待确认'}
SET_EN = {'INT':'INT.','EXT':'EXT.','INT_EXT':'INT./EXT.','UNSPECIFIED':'SETTING UNSPECIFIED'}
TIME_CN = {'DAY':'日','NIGHT':'夜','DAWN':'黎明','DUSK':'黄昏','MORNING':'上午','AFTERNOON':'下午','EVENING':'傍晚','UNSPECIFIED':'待确认'}
VOICE = {'on_screen':'','off_screen':'O.S.','voice_over':'V.O.','unspecified':'画面内外待确认'}
LABEL = {'sfx':'音效','on_screen_text':'字幕','transition':'转场'}


def no_duplicates(pairs):
    d = {}
    for k,v in pairs:
        if k in d:
            raise ValueError(f'JSON 键重复：{k}')
        d[k]=v
    return d


def bad_constant(value):
    raise ValueError(f'非标准 JSON 常量：{value}')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=no_duplicates, parse_constant=bad_constant)


def validate_analysis(data):
    schema = load(ROOT / 'assets' / 'basic-analysis.schema.json')
    Draft202012Validator.check_schema(schema)
    errors = [
        f'{error.json_path}: {error.message}'
        for error in Draft202012Validator(schema).iter_errors(data)
    ]
    if errors:
        return errors

    labels = {('market', data['market']), ('productionType', data['productionType'])}
    for field in ('audiences', 'genres'):
        labels.update((field, value) for value in data[field])
        if '待确认' in data[field]:
            errors.append(f'{field}: 无依据的标签应省略。')

    seen = set()
    for row in data['classificationEvidence']:
        key = row['field'], row['value']
        if key not in labels:
            errors.append(f'{key}: 依据引用了未选择的标签。')
        if key in seen:
            errors.append(f'{key}: 标签依据重复。')
        if (row['value'] == '待确认') != (row['basis'] == 'unknown'):
            errors.append(f'{key}: 待确认值与 unknown 依据须配对。')
        seen.add(key)
    for key in sorted(labels - seen):
        errors.append(f'{key}: 缺少分类依据。')
    return errors


def validate(data):
    errors, warnings = [], []
    schema = load(SCHEMA)
    Draft202012Validator.check_schema(schema)
    for e in sorted(Draft202012Validator(schema).iter_errors(data), key=lambda x: tuple(map(str,x.absolute_path))):
        path = '/'.join(map(str,e.absolute_path)) or '/'
        # oneOf errors become useful by reporting the matching type's branch errors.
        if e.validator == 'oneOf' and isinstance(e.instance,dict) and e.instance.get('type') in ('action','dialogue','sfx','on_screen_text','transition'):
            idx = ('action','dialogue','sfx','on_screen_text','transition').index(e.instance['type'])
            matched=[c for c in e.context if list(c.schema_path)[0:1]==[idx]]
            for c in matched:
                errors.append(f'{"/".join(map(str,c.absolute_path)) or "/"}: {c.message}')
            if matched:
                continue
        errors.append(f'{path}: {e.message}')
    if errors:
        return errors,warnings
    ids=set()
    names={}
    characters={}
    project=data['project']
    langs=project['dialogue_languages']
    if len({l.casefold() for l in langs})!=len(langs): errors.append('对白语言标签重复（忽略大小写）')
    colors={}
    def register(node):
        nid=node['id']
        if nid in ids: errors.append(f'{nid}: ID 重复')
        ids.add(nid)
    def state(node):
        if node.get('status') in ('draft','partial'):
            warnings.append(f'{node["id"]}: 内容状态 {node["status"]}')
        for q in node.get('open_questions',[]):
            warnings.append(f'{node["id"]}: 待确认：{q}')
    def check_text(node,path=''):
        if isinstance(node,str):
            # XML 1.0 disallows most control characters, lone surrogates, and U+FFFE/U+FFFF.
            if any(ord(c)<32 and c not in '\n\t\r' or 0xD800<=ord(c)<=0xDFFF or ord(c) in (0xFFFE,0xFFFF) for c in node):
                errors.append(f'{path}: 包含不可交付的控制字符或非法 Unicode')
            if any(c in node for c in ('\x85','\u2028','\u2029')):
                errors.append(f'{path}: 请使用标准 LF 换行')
        elif isinstance(node,dict):
            for k,v in node.items(): check_text(v,f'{path}/{k}')
        elif isinstance(node,list):
            for i,v in enumerate(node): check_text(v,f'{path}/{i}')
    check_text(data)
    register(project); state(project)
    for c in data['characters']:
        register(c); characters[c['id']]=c
        color=c['color'].upper()
        if color in colors: errors.append(f'{c["id"]}: 颜色与 {colors[color]} 重复：{color}')
        colors[color]=c['id']
        for n in [c['name'],*c.get('aliases',[])]:
            key=n.strip().casefold()
            if key in names and names[key]!=c['id']:
                warnings.append(f'{c["id"]}: 名称/别名与 {names[key]} 重合：{n}')
            names[key]=c['id']
    eps=data['episodes']; epnums=set()
    if project['format']=='film' and (len(eps)>1 or any(e['number']!=1 for e in eps) or project.get('total_episodes',1)!=1):
        errors.append('电影仅允许单个 number=1 的 episode 容器')
    if project['status']=='complete' and not eps:
        errors.append('完整项目必须包含剧本正文')
    total=project.get('total_episodes')
    for ep in eps:
        register(ep); state(ep)
        n=ep['number']; complete=ep['status']=='complete'
        if n in epnums: errors.append(f'{ep["id"]}: 集号 {n} 重复')
        epnums.add(n)
        if total is not None and n>total: errors.append(f'{ep["id"]}: 集号超过 total_episodes={total}')
        if project['status']=='complete' and not complete: errors.append(f'{ep["id"]}: 完整项目含未完成集')
        if complete and not ep['scenes']: errors.append(f'{ep["id"]}: 完整集没有场次')
        nums=set()
        for s in ep['scenes']:
            register(s); state(s); sn=s['number']; sid=s['id']
            if sn in nums: errors.append(f'{sid}: 同一集场号 {sn} 重复')
            nums.add(sn)
            if s['setting']=='UNSPECIFIED' or s['location'] is None or s['time_of_day']=='UNSPECIFIED':
                warnings.append(f'{sid}: 场景内外景、地点或时间待确认')
            if s['cast_status']=='incomplete': warnings.append(f'{sid}: 参与人物名单不完整')
            cast=set(s['character_ids'])
            for c in sorted(cast-characters.keys()): errors.append(f'{sid}: 未登记的参与角色 {c}')
            if not s['elements']:
                (errors if complete else warnings).append(f'{sid}: 无正文元素')
            for e in s['elements']:
                register(e); eid=e['id']
                texts=e.get('texts')
                values=texts.values() if texts is not None else [e['text']]
                if any(not line.strip() for v in values for line in v.split('\n')):
                    errors.append(f'{eid}: 元素中出现空白段')
                if texts is not None:
                    if e['source_language'] not in texts: errors.append(f'{eid}: source_language 在 texts 中不存在')
                    if len({l.casefold() for l in texts})!=len(texts): errors.append(f'{eid}: 文本语言标签重复（忽略大小写）')
                    if e['type']=='dialogue':
                        for l in texts:
                            if l not in langs: errors.append(f'{eid}: 未登记的对白语言 {l}')
                        for l in langs:
                            if l not in texts: warnings.append(f'{eid}: 缺少对白语言 {l}（未提供，不自动补译）')
                if e['type']=='dialogue':
                    cid=e['character_id']
                    if cid not in characters: errors.append(f'{eid}: 对白角色 {cid} 未登记')
                    if cid not in cast: errors.append(f'{eid}: 对白角色 {cid} 不在本场参与名单中')
                    if e['voice']=='unspecified': warnings.append(f'{eid}: 对白声音类型待确认')
                if e['type']=='on_screen_text' and e['presentation']=='unspecified': warnings.append(f'{eid}: 画面文字来源待确认')
    if project['status']=='complete' and total is not None and (len(epnums)!=total or (epnums and (min(epnums)!=1 or max(epnums)!=total))):
        errors.append('完整项目实际集号与 total_episodes 不一致')
    return errors,warnings


def scene_number(ep,s,film):
    return s['number'] if film else f'{ep["number"]}-{s["number"]}'


def heading(s,cn):
    time=(TIME_CN if cn else {**{k:k for k in TIME_CN},'UNSPECIFIED':'TIME UNSPECIFIED'})[s['time_of_day']]
    extra=' '.join(s[k] for k in ('time_detail','context') if k in s)
    loc=s['location'] if s['location'] is not None else '待确认'
    if cn: return f'{SET_CN[s["setting"]]} {loc} {time}'+(f'（{extra}）' if extra else '')
    return f'{SET_EN[s["setting"]]} {loc} - {time}'+(f' ({extra})' if extra else '')


def cue(e,chars,cn):
    name=chars[e['character_id']]
    tags=[v for v in (VOICE[e['voice']],e.get('voice_source','')) if v]
    if tags:
        return name+('（'+'；'.join(tags)+'）' if cn else ' ('+'; '.join(tags)+')')
    return name


def text_variants(e,project,language=None):
    """Return ordered (language tag, text) pairs; None indicates ordinary nonlocalized text."""
    if 'texts' not in e: return [(None,e['text'])]
    texts=e['texts']; source=e['source_language']
    if language and language!='all':
        if language in texts: return [(language,texts[language])]
        if e['type']=='on_screen_text' and 'und' in texts: return [('und',texts['und'])]
        return [(language,f'【{language} 原文未提供】')]
    keys=[source]+[k for k in project['dialogue_languages'] if k!=source and (e['type']=='dialogue' or k in texts)]+[k for k in texts if k!=source and k not in project['dialogue_languages']]
    return [(k,texts.get(k,f'【{k} 原文未提供】')) for k in keys]


def element_text(e,project,language=None):
    variants=text_variants(e,project,language)
    return '\n'.join((f'[{k}] ' if len(variants)>1 else '')+v for k,v in variants)


def label_text(e,cn,project,language=None):
    label=LABEL[e['type']]
    extra=''
    if e['type']=='on_screen_text':
        extra={'diegetic':'画面内文字：','overlay':'叠加文字：','unspecified':'来源待确认：'}[e['presentation']]
    return (f'【{label}】' if cn else f'{label}：')+extra+element_text(e,project,language)


def chinese(data,eps,language=None):
    p=data['project']; film=p['format']=='film'; chars={c['id']:c['name'] for c in data['characters']}
    blocks=[f'《{p["title"]}》'+('' if 'author' not in p else '\n编剧：'+p['author'])+('' if 'version' not in p else '\n版本：'+p['version'])]
    for ep in eps:
        if not film: blocks.append(f'第{ep["number"]:02d}集'+(' '+ep['title'] if 'title' in ep else ''))
        for s in ep['scenes']:
            cast='、'.join(chars[c] for c in s['character_ids'])
            if s['cast_status']=='incomplete': cast=(cast+'、' if cast else '')+'待确认'
            blocks.append(f'{scene_number(ep,s,film)} {heading(s,True)}\n人物：{cast or "无"}')
            for e in s['elements']:
                if e['type']=='action': blocks.append('△ '+e['text'])
                elif e['type']=='dialogue':
                    par=f'（{e["parenthetical"]}）' if 'parenthetical' in e else ''
                    blocks.append(cue(e,chars,True)+'：'+par+element_text(e,p,language))
                else: blocks.append(label_text(e,True,p,language))
        if ep['status']=='complete': blocks.append('（全剧完）' if film else '（本集完）')
    return '\n\n'.join(blocks)+'\n'


def fountain_literal(s):
    if any(x in s for x in ('[[',']]','/*','*/')):
        raise ValueError('Fountain 注释或废稿界符可能吞掉正文；请使用 JSON/TXT/FDX 保留原文。')
    return s.replace('\\','\\\\').replace('*','\\*').replace('_','\\_')


def fountain(data,ep,language=None):
    p=data['project']; film=p['format']=='film'; chars={c['id']:c['name'] for c in data['characters']}
    title=p['title']+(f' 第{ep["number"]:02d}集' if not film else '')
    blocks=['\n'.join(['Title: '+fountain_literal(title)]+(['Author: '+fountain_literal(p['author'])] if 'author' in p else [])+(['Draft: '+fountain_literal(p['version'])] if 'version' in p else []))]
    for s in ep['scenes']:
        h=heading(s,False)
        if '#' in h: raise ValueError(f'{s["id"]}: 场头含 Fountain 场号界符 #，请使用 JSON/TXT/FDX。')
        blocks.append(('.' if s['setting']=='UNSPECIFIED' else '')+fountain_literal(h)+f' #{scene_number(ep,s,film)}#')
        for e in s['elements']:
            t=e['type']; text=element_text(e,p,language)
            if t=='dialogue':
                c=cue(e,chars,False)
                if c.endswith('^') or c.startswith('@') or chars[e['character_id']].endswith(')'):
                    raise ValueError(f'{e["id"]}: 角色名可能被 Fountain 解释为特殊标记。')
                lines=['@'+fountain_literal(c)]
                if 'parenthetical' in e:
                    par=e['parenthetical']
                    if '(' in par or ')' in par: raise ValueError(f'{e["id"]}: Fountain 括注包含嵌套括号。')
                    lines.append('('+fountain_literal(par)+')')
                for l in text.split('\n'):
                    stripped=l.strip()
                    if stripped.startswith(('(', '@', '!', '>', '#', '=', '~')) or re.match(r'(?i)^(?:INT|EXT|EST|I/E)(?:[. /])',stripped):
                        raise ValueError(f'{e["id"]}: 对白行可能被 Fountain 误读为非对白；请使用 JSON/TXT/FDX。')
                    lines.append(fountain_literal(l))
                blocks.append('\n'.join(lines))
            elif t=='transition':
                if '\n' in text or text.endswith('<'): raise ValueError(f'{e["id"]}: Fountain 不支持此多行或歧义转场。')
                blocks.append('>'+fountain_literal(text))
            else:
                action=text if t=='action' else label_text(e,False,p,language)
                blocks.extend('!'+fountain_literal(l) for l in action.split('\n'))
    return '\n\n'.join(blocks)+'\n'


def fdx(data,ep,language=None):
    p=data['project']; film=data['project']['format']=='film'; chars={c['id']:c['name'] for c in data['characters']}
    root=ET.Element('FinalDraft',{'DocumentType':'Script','Template':'No','Version':'1'})
    content=ET.SubElement(root,'Content')
    def paragraph(t,text,**attrs):
        for line in text.split('\n'):
            el=ET.SubElement(content,'Paragraph',{'Type':t,**attrs}); ET.SubElement(el,'Text').text=line
    for s in ep['scenes']:
        paragraph('Scene Heading',heading(s,False),Number=scene_number(ep,s,film))
        for e in s['elements']:
            t=e['type']
            if t=='dialogue':
                paragraph('Character',cue(e,chars,False))
                if 'parenthetical' in e: paragraph('Parenthetical','('+e['parenthetical']+')')
                # Preserve multiline dialogue in a single paragraph rather than repeating the cue.
                el=ET.SubElement(content,'Paragraph',{'Type':'Dialogue'}); ET.SubElement(el,'Text').text=element_text(e,p,language)
            elif t=='transition': paragraph('Transition',e['text'])
            else: paragraph('Action',e['text'] if t=='action' else label_text(e,False,p,language))
    ET.indent(root,space='  ')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)+b'\n'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='command',required=True)
    analysis = sub.add_parser('validate-analysis', help='校验工作台基础分析及其分类依据')
    analysis.add_argument('input', type=Path)
    migration=sub.add_parser('migrate'); migration.add_argument('input',type=Path); migration.add_argument('--output',type=Path,required=True); migration.add_argument('--dialogue-languages',help='逗号分隔的语言标签'); migration.add_argument('--mapping',type=Path); migration.add_argument('--overwrite',action='store_true')
    colors=sub.add_parser('colors'); colors.add_argument('input',type=Path); colors.add_argument('--output',type=Path,required=True); colors.add_argument('--overwrite',action='store_true')
    for cmd in ('validate','export'):
        sp=sub.add_parser(cmd); sp.add_argument('input',type=Path); sp.add_argument('--strict',action='store_true')
        if cmd=='export':
            sp.add_argument('--format',choices=['chinese','fountain','fdx','docx','html'],required=True)
            sp.add_argument('--language',default='all',help='all 或指定语言标签；仅作用于对白和画面文字'); sp.add_argument('--color-mode',choices=['names','speaker','none'],default='names'); sp.add_argument('--episode',type=int); sp.add_argument('--output',type=Path,required=True); sp.add_argument('--overwrite',action='store_true')
    a=ap.parse_args()
    try:
        d=load(a.input)
        if a.command == 'validate-analysis':
            errors = validate_analysis(d)
            for error in errors:
                print('ERROR:', error, file=sys.stderr)
            if errors:
                return 1
            print('PASS: 基础分析及分类依据有效')
            return 0
        if a.command in ('migrate','colors'):
            if a.output.suffix.lower()!='.json' or a.output.resolve()==a.input.resolve(): raise ValueError('请指定不同于输入的 .json 输出文件。')
            if a.command=='migrate': d=migrate(d,a.dialogue_languages.split(',') if a.dialogue_languages else None,load(a.mapping) if a.mapping else None)
            else: assign_colors(d['characters'])
            errors,warnings=validate(d)
            for w in warnings: print('WARNING:',w,file=sys.stderr)
            for e in errors: print('ERROR:',e,file=sys.stderr)
            if errors: return 1
            a.output.parent.mkdir(parents=True,exist_ok=True)
            with a.output.open('w' if a.overwrite else 'x',encoding='utf-8') as f: json.dump(d,f,ensure_ascii=False,indent=2); f.write('\n')
            print('EXPORTED:',a.output); return 0
        if d.get('schema_version')=='1.0': raise ValueError('旧版数据请先运行 migrate，双语旧稿请提供显式语言映射。')
        errors,warnings=validate(d)
        for w in warnings: print('WARNING:',w,file=sys.stderr)
        for e in errors: print('ERROR:',e,file=sys.stderr)
        if errors or (a.strict and warnings): return 1
        if a.command=='validate': print(f'PASS: 结构有效（{len(warnings)} 条警告）'); return 0
        eps=[e for e in d['episodes'] if a.episode is None or e['number']==a.episode]
        if not eps or not any(s['elements'] for e in eps for s in e['scenes']): raise ValueError('指定范围内没有剧本正文。')
        if a.format in ('fountain','fdx') and len(eps)!=1: raise ValueError('Fountain/FDX 需通过 --episode 指定单集。')
        if a.language!='all' and a.language not in d['project']['dialogue_languages'] and a.language!=d['project']['language']: raise ValueError('未登记的导出语言：'+a.language)
        if a.language!='all':
            missing=[e['id'] for ep in eps for sc in ep['scenes'] for e in sc['elements'] if 'texts' in e and a.language not in e['texts'] and not (e['type']=='on_screen_text' and 'und' in e['texts'])]
            if missing: print(f'WARNING: {a.language} 文本缺失：'+', '.join(missing)+'；输出保留缺失标记。',file=sys.stderr)
            if a.strict and missing: return 1
        expected={'chinese':'.txt','fountain':'.fountain','fdx':'.fdx','docx':'.docx','html':'.html'}[a.format]
        if a.output.suffix.lower()!=expected: raise ValueError(f'输出扩展名必须为 {expected}')
        if a.output.resolve()==a.input.resolve(): raise ValueError('不得覆盖输入文件。')
        if a.format in ('docx','html'):
            from rich_export import docx,html
            payload=(docx if a.format=='docx' else html)(d,eps,a.language,a.color_mode)
        else: payload=chinese(d,eps,a.language) if a.format=='chinese' else fountain(d,eps[0],a.language) if a.format=='fountain' else fdx(d,eps[0],a.language)
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with a.output.open('wb' if a.overwrite else 'xb') as f: f.write(payload if isinstance(payload,bytes) else payload.encode('utf-8'))
        print('EXPORTED:',a.output); return 0
    except (OSError,ValueError,TypeError,KeyError,ImportError) as exc:
        print('ERROR:',exc,file=sys.stderr); return 1

if __name__=='__main__': sys.exit(main())

"""Explicit v1.0 to v1.1 migration without guessing where a translation begins."""
import copy
from presentation import assign_colors


def migrate(data,languages=None,mapping=None):
    if data.get('schema_version')!='1.0': raise ValueError('migrate 仅支持 v1.0 数据。')
    data=copy.deepcopy(data); mapping=copy.deepcopy(mapping or {})
    if not isinstance(mapping,dict): raise ValueError('语言映射必须为以元素 ID 为键的 JSON 对象。')
    p=data['project']; langs=languages or [p['language']]
    data['schema_version']='1.1'; p['dialogue_languages']=langs
    assign_colors(data['characters'])
    for ep in data['episodes']:
        for s in ep['scenes']:
            for e in s['elements']:
                if e['type'] not in ('dialogue','on_screen_text'): continue
                old=e.pop('text'); entry=mapping.pop(e['id'],None)
                if entry is not None:
                    if not isinstance(entry,dict) or set(entry)!={'source_language','texts'} or not isinstance(entry['texts'],dict):
                        raise ValueError(f'{e["id"]}: 语言映射字段不合法。')
                    source=entry['source_language']; texts=entry['texts']
                    if source not in texts or '\n'.join(texts.values())!=old:
                        raise ValueError(f'{e["id"]}: 映射需保留全部原文，并按原文出现顺序列出 texts。')
                    e.update(entry)
                else:
                    if len(langs)>1 and '\n' in old:
                        raise ValueError(f'{e["id"]}: 多语言旧稿中的多行内容需显式语言映射。')
                    e.update(source_language=p['language'],texts={p['language']:old})
    if mapping: raise ValueError('语言映射包含不存在或不可映射的元素：'+', '.join(mapping))
    return data

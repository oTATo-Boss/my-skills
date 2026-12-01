import copy
import unittest
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from docx import Document
import screenplay as s
from presentation import assign_colors, foreground, luminance, NameMatcher
from migration import migrate
from rich_export import rows, docx, html


class NewFeatures(unittest.TestCase):
    def setUp(self):
        self.d=s.load(s.ROOT/'assets'/'example.json'); self.ep=self.d['episodes'][0];self.sc=self.ep['scenes'][0];self.e=self.sc['elements'][2]
    def bilingual(self):
        self.d['project']['dialogue_languages']=['zh-CN','en'];self.e['texts']['en']='You are finally home.'
    def test_language_validation_and_missing(self):
        self.bilingual();errors,warnings=s.validate(self.d)
        self.assertFalse(errors);self.assertTrue(any('缺少对白语言 en' in x for x in warnings))
        self.e['source_language']='fr';self.assertTrue(any('source_language' in x for x in s.validate(self.d)[0]))
    def test_unregistered_language(self):
        self.e['texts']['fr']='Salut.';self.assertTrue(any('未登记的对白语言' in x for x in s.validate(self.d)[0]))
    def test_language_case_duplicates(self):
        self.d['project']['dialogue_languages']=['zh-CN','ZH-cn'];self.assertTrue(s.validate(self.d)[0])
    def test_export_all_and_language_selection(self):
        self.bilingual()
        txt=s.chinese(self.d,[self.ep]);self.assertIn('[zh-CN] 你终于回来了。\n[en] You are finally home.',txt)
        out=s.chinese(self.d,[self.ep],'en');self.assertIn('You are finally home.',out);self.assertNotIn('你终于回来了。',out);self.assertIn('【en 原文未提供】',out)
        self.assertIn('You are finally home.',s.fountain(self.d,self.ep,'en'))
        self.assertNotIn('你终于回来了。',s.fountain(self.d,self.ep,'en'))
        self.assertIn('You are finally home.',s.fdx(self.d,self.ep,'en').decode())
    def test_neutral_screen_text(self):
        e=self.sc['elements'][9];e.update(source_language='und',texts={'und':'LIN'})
        self.assertEqual(s.text_variants(e,self.d['project'],'en'),[('und','LIN')])
    def test_duplicate_color(self):
        self.d['characters'][1]['color']=self.d['characters'][0]['color'].lower();self.assertTrue(any('颜色' in x for x in s.validate(self.d)[0]))
    def test_persistent_colors_and_large_cast(self):
        chars=[{'id':str(i),'name':str(i)} for i in range(120)];assign_colors(chars);before={c['id']:c['color'] for c in chars};chars.reverse();chars.append({'id':'new','name':'new'});assign_colors(chars)
        self.assertEqual(before,{c['id']:c['color'] for c in chars if c['id']!='new'});self.assertEqual(len({c['color'] for c in chars}),len(chars))
        for c in chars:
            bg=luminance(c['color']);fg=luminance(foreground(c['color']));self.assertGreaterEqual((max(bg,fg)+.05)/(min(bg,fg)+.05),4.5)
    def test_name_matching(self):
        chars=[{'id':'C1','name':'Ann','aliases':['Ann Lee','A']},{'id':'C2','name':'Lee','aliases':['A']},{'id':'C3','name':'林晚'}]
        txt='Ann Lee and Ann, Anna, A，林晚。';parts=list(NameMatcher(chars).spans(txt));self.assertEqual(''.join(t for t,_ in parts),txt);self.assertEqual([(t,c) for t,c in parts if c],[('Ann Lee','C1'),('Ann','C1'),('林晚','C3')])
    def test_identity_not_dialogue_mention(self):
        self.e['texts']['zh-CN']='陈默。';r=list(rows(self.d,[self.ep]));line=next(sp for k,sp in r if k=='Dialogue' and any(t=='陈默。' for t,c in sp));self.assertEqual([cid for t,cid in line if cid],[self.e['character_id']])
    def test_color_modes(self):
        for k,sp in rows(self.d,[self.ep],color_mode='none'): self.assertFalse(any(c for t,c in sp))
        self.assertFalse(any(c for k,sp in rows(self.d,[self.ep],color_mode='speaker') if k=='Action' for t,c in sp))
        self.assertTrue(any(c for k,sp in rows(self.d,[self.ep],color_mode='names') if k=='Action' for t,c in sp))
    def test_docx_and_html_shading(self):
        self.bilingual();b=docx(self.d,[self.ep]);d=Document(BytesIO(b));self.assertTrue(any('You are finally home.' in p.text for p in d.paragraphs));self.assertTrue(any('[zh-CN]' in p.text for p in d.paragraphs))
        with ZipFile(BytesIO(b)) as z:
            root=ET.fromstring(z.read('word/document.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};fills={n.get('{'+ns['w']+'}fill') for n in root.findall('.//w:rPr/w:shd',ns)}
            self.assertEqual(fills,{c['color'][1:].upper() for c in self.d['characters']})
        self.e['texts']['en']='<script>&';h=html(self.d,[self.ep]);self.assertIn('&lt;script&gt;&amp;',h);self.assertNotIn('<script>',h);self.assertIn('data-character-id="C001"',h);self.assertNotIn('data-character-id=',html(self.d,[self.ep],color_mode='none'))
    def test_migrate_preserves_text_and_ids(self):
        old=copy.deepcopy(self.d);old['schema_version']='1.0';old['project'].pop('dialogue_languages');
        for c in old['characters']: c.pop('color')
        for e in old['episodes'][0]['scenes'][0]['elements']:
            if 'texts' in e:e['text']=e.pop('texts')['zh-CN'];e.pop('source_language')
        e=old['episodes'][0]['scenes'][0]['elements'][2];e['text']+='\nHello.'
        with self.assertRaises(ValueError):migrate(old,['zh-CN','en'])
        m={e['id']:{'source_language':'zh-CN','texts':{'zh-CN':'你终于回来了。','en':'Hello.'}}}
        new=migrate(old,['zh-CN','en'],m);self.assertEqual(new['episodes'][0]['scenes'][0]['elements'][2]['texts']['en'],'Hello.');self.assertFalse(s.validate(new)[0]);self.assertEqual(old['schema_version'],'1.0')
        m[e['id']]['texts']['en']='Changed.'
        with self.assertRaises(ValueError):migrate(old,['zh-CN','en'],m)

if __name__=='__main__': unittest.main()

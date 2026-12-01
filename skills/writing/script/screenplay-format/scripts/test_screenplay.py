import copy
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
import screenplay as s


class ScreenplayTests(unittest.TestCase):
    def setUp(self):
        self.d=s.load(s.ROOT/'assets'/'example.json')
        self.ep=self.d['episodes'][0]
        self.sc=self.ep['scenes'][0]

    def test_example(self):
        errors,warnings=s.validate(self.d)
        self.assertFalse(errors)
        self.assertTrue(warnings) # complete first episode, partial project

    def test_duplicate_id(self):
        self.sc['elements'][1]['id']=self.sc['elements'][0]['id']
        self.assertTrue(any('ID 重复' in e for e in s.validate(self.d)[0]))

    def test_duplicate_scene_number(self):
        scene=copy.deepcopy(self.sc); scene['id']='SC002'; scene['elements']=[]
        self.ep['scenes'].append(scene)
        self.assertTrue(any('场号' in e for e in s.validate(self.d)[0]))

    def test_bad_character(self):
        self.sc['elements'][2]['character_id']='C999'
        self.assertTrue(any('未登记' in e for e in s.validate(self.d)[0]))

    def test_missing_required(self):
        del self.sc['location']
        self.assertTrue(s.validate(self.d)[0])

    def test_unknown_location(self):
        self.sc['location']=None
        errors,warnings=s.validate(self.d)
        self.assertFalse(errors)
        self.assertTrue(any('场景内外景' in w for w in warnings))

    def test_blank_line(self):
        self.sc['elements'][2]['texts']['zh-CN']='你好\n\n再见'
        self.assertTrue(s.validate(self.d)[0])

    def test_chinese(self):
        out=s.chinese(self.d,[self.ep])
        self.assertIn('1-1 内 林晚公寓·客厅 夜',out)
        self.assertIn('人物：林晚、陈默',out)
        self.assertIn('陈默：（疑惑）怎么了？',out)
        self.assertIn('（本集完）',out)
        self.assertLess(out.index('手机铃声'),out.index('你到底是谁'))

    def test_fountain(self):
        out=s.fountain(self.d,self.ep)
        self.assertIn('INT. 林晚公寓·客厅 - NIGHT #1-1#',out)
        self.assertIn('@陈默\n(疑惑)\n怎么了？',out)
        self.assertIn('!陈默推门而入。',out)
        self.sc['elements'][0]['text']='有[[注释]]的文字'
        with self.assertRaises(ValueError): s.fountain(self.d,self.ep)

    def test_fdx(self):
        r=ET.fromstring(s.fdx(self.d,self.ep))
        self.assertEqual(r.tag,'FinalDraft')
        ps=r.findall('./Content/Paragraph')
        self.assertEqual(ps[0].get('Number'),'1-1')
        self.assertTrue(any(p.get('Type')=='Parenthetical' and p.findtext('Text')=='(疑惑)' for p in ps))
        self.assertEqual(ps[-1].findtext('Text'),'你到底是谁？')

    def test_film(self):
        self.d['project'].update(format='film',status='complete',total_episodes=1)
        self.assertEqual(s.validate(self.d),([],[]))
        out=s.chinese(self.d,[self.ep])
        self.assertNotIn('第01集',out)
        self.assertIn('1 内 林晚公寓·客厅 夜',out)
        self.assertIn('（全剧完）',out)

    def test_voice_modes(self):
        e=self.sc['elements'][2]; e['voice']='voice_over'; e['voice_source']='电话'
        self.assertIn('林晚（V.O.；电话）：',s.chinese(self.d,[self.ep]))
        self.assertIn('@林晚 (V.O.; 电话)',s.fountain(self.d,self.ep))

    def test_xml_special_chars(self):
        e=self.sc['elements'][0]; e['text']='显示 A < B & C > D。'
        r=ET.fromstring(s.fdx(self.d,self.ep))
        self.assertEqual(r.findall('./Content/Paragraph')[1].findtext('Text'),e['text'])

if __name__=='__main__': unittest.main()

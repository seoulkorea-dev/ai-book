import unittest
import xml.etree.ElementTree as ET
from check_svg_regressions import check_svg,defaults,complete_dashes

GUIDE='''| F3 | result | #FFFFFF | #625D52 | #78716C, 1.6px 실선 | title |
| F5 | error | #F8FAFC | 없음 | #94A3B8, 1.6px 점선(7 5) | text |
폭 960px SVG 기준으로 마지막 직선 연결 구간의 유효 길이 22px 이상이다.
560px 웹 출력에서 가장 작은 글자는 11px 이상을 기본값으로 한다.'''
MARK='<defs><marker id="arrow" viewBox="0 0 10 10" markerWidth="5" markerHeight="5" markerUnits="strokeWidth"><path d="M0 0 L10 5 L0 10 Z"/></marker></defs>'
CARD='<rect id="body" fill="#FFFFFF" stroke="#78716C" stroke-width="1.6"/><rect id="head" fill="#625D52"/><text id="title" fill="#FFFFFF" font-size="22" font-weight="700">End</text><text id="desc" font-size="20">Return result</text>'
SPEC=[dict(type='F3',body_id='body',header_id='head',title_id='title',description_id='desc')]

class SvgTests(unittest.TestCase):
    def run_check(self,content,spec=None,guide=GUIDE):
        return check_svg(ET.fromstring('<svg viewBox="0 0 960 300">'+MARK+content+'</svg>'),spec,defaults(guide))
    def statuses(self,rows,rule):return [r['status'] for r in rows if r['rule']==rule]
    def test_valid_terminal(self):self.assertEqual(self.statuses(self.run_check(CARD,SPEC),'F-015'),['PASS'])
    def test_missing_header(self):self.assertEqual(self.statuses(self.run_check(CARD.replace('id="head"','id="other"'),SPEC),'F-015'),['FAIL'])
    def test_wrong_color(self):self.assertEqual(self.statuses(self.run_check(CARD.replace('#78716C','#0284C7'),SPEC),'F-015'),['FAIL'])
    def test_missing_description(self):self.assertEqual(self.statuses(self.run_check(CARD.replace('id="desc"','id="other"'),SPEC),'F-015'),['FAIL'])
    def test_undeclared_terminal(self):self.assertEqual(self.statuses(self.run_check(CARD),'F-015'),['UNVERIFIED'])
    def test_f5(self):self.assertEqual(self.statuses(self.run_check('<rect id="b" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.6" stroke-dasharray="7 5"/>',[dict(type='F5',body_id='b')]),'F-015'),['PASS'])
    def test_inherited_short_arrow(self):self.assertEqual(self.statuses(self.run_check('<g marker-end="url(#arrow)" stroke-width="2"><path d="M0 0 H25"/></g>'),'F-013'),['CANDIDATE'])
    def test_inherited_long_arrow(self):self.assertEqual(self.statuses(self.run_check('<g marker-end="url(#arrow)" stroke-width="2"><path d="M0 0 H40"/></g>'),'F-013'),['PASS'])
    def test_dashed(self):self.assertEqual(self.statuses(self.run_check('<path d="M0 0 H50" marker-end="url(#arrow)" stroke-width="2" stroke-dasharray="7 5"/>'),'F-013'),['PASS'])
    def test_dash_clipped(self):self.assertEqual(complete_dashes([30],10,[7,5],0),2)
    def test_transform(self):self.assertEqual(self.statuses(self.run_check('<g transform="scale(.5)"><text font-size="24">text</text></g>'),'F-021'),['UNVERIFIED'])
    def test_small_inherited_font(self):self.assertEqual(self.statuses(self.run_check('<g font-size="18"><text>text</text></g>'),'F-021'),['FAIL'])
    def test_guide_change(self):self.assertEqual(self.statuses(self.run_check('<text font-size="20">text</text>',guide=GUIDE.replace('11px 이상','12px 이상')),'F-021'),['FAIL'])
    def test_unknown_guide(self):
        with self.assertRaises(ValueError):defaults('unrecognized')

if __name__=='__main__':unittest.main()

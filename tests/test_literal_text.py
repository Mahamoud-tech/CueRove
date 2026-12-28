import unittest
from types import SimpleNamespace
from screen_text import search,read_index
from result_sections import visual_sections
class LiteralTests(unittest.TestCase):
 def test_literal_cases(self):
  e=SimpleNamespace(source_id='a',name='test.mp4')
  r={'a':{'rows':[dict(start=42,end=43,text='SILENT',score=.99),dict(start=0,end=1,text='To STREET',score=.99),dict(start=3,end=4,text='ABC 123',score=.9)]}}
  for q in ['silent','SILENT','sign says silent','sign "SILENT"']:
   self.assertEqual([h.start for h in search([e],r,q)],[42])
  self.assertFalse(search([e],r,'sil'));self.assertEqual(search([e],r,'ABC-123')[0].start,3)
  hit=search([e],r,'silent')[0];v=visual_sections({'text_matches':[hit],'nearest':[]});self.assertEqual(v['text'],[hit]);self.assertFalse(v['best'])
 def test_actual_clip(self):
  i='2002f429ec2c3436b8f4a249655064c47afa0717ae789b469a431b26f980b5ea'
  record=read_index('data/ocr',i)
  if record is None:self.skipTest('Local New York regression recording is not distributed')
  hits=search([SimpleNamespace(source_id=i,name='New York')],{i:record},'silent')
  self.assertTrue(hits);self.assertEqual(hits[0].start,43.)
if __name__=='__main__':unittest.main()

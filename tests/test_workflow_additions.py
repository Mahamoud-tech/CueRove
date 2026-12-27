from pathlib import Path
import hashlib,sqlite3,tempfile,unittest
import xml.etree.ElementTree as ET
import cv2,numpy as np
from contextlib import closing
from library import Hit
from condition_search import require_conditions
from face_edits import FaceEdits
from preview_strip import preview_frames
from editor_export import editorial_sequence
from screen_text import search


def fixture(root):
    path=root/'a & b.avi';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
    for i in range(80):writer.write(np.full((48,64,3),i*3,np.uint8))
    writer.release();identity=hashlib.sha256(path.read_bytes()).hexdigest();return path,identity


class WorkflowAdditionsTests(unittest.TestCase):
    def test_both_conditions_exclude_other_sources_and_nonoverlapping_speech(self):
        visual=[Hit('a','a','car','car','visual',.8,2,4)]
        spoken=[Hit('b','b','leave','leave','speech',0,2,3),Hit('a','a','leave','leave','speech',0,5,6)]
        self.assertEqual(require_conditions(visual,spoken,'car and leave'),[])
        result=require_conditions(visual,spoken,'car and leave',1)
        self.assertEqual(len(result),1);self.assertEqual((result[0].start,result[0].end),(2,6));self.assertEqual(result[0].kind,'both_conditions')
        with self.assertRaises(ValueError):require_conditions(visual,spoken,'x',float('nan'))

    def test_face_edits_persist_split_merge_and_restore_without_touching_models(self):
        members=[dict(source_id='a',number=i,start=float(i),end=i+1,thumbnail='unused') for i in range(3)]
        raw=[dict(members=members,source_count=1)]
        with tempfile.TemporaryDirectory() as folder:
            edits=FaceEdits(Path(folder)/'faces.db');original=edits.apply(raw)[0]
            edits.assign(members,original['id'],'My group');edits.assign([members[0]],'manual-separate','Separate')
            reopened=FaceEdits(edits.path);groups=reopened.apply(raw);self.assertEqual(sorted(len(g['members']) for g in groups),[1,2])
            self.assertEqual({g['label'] for g in groups},{'My group','Separate'})
            reopened.assign([members[0]],original['id']);self.assertEqual(len(reopened.apply(raw)),1)
            reopened.reset(members);self.assertEqual(len(reopened.apply(raw)),1)
            with closing(sqlite3.connect(edits.path)) as db:self.assertEqual([r[0] for r in db.execute('SELECT name FROM sqlite_master WHERE type="table"')],['memberships','labels'])

    def test_preview_frames_have_source_times_reuse_cache_and_repair_missing_image(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path,identity=fixture(root);rows=preview_frames(path,'.avi',identity,2,6,8,root/'strip')
            self.assertEqual(len(rows),5);self.assertEqual(rows[0][0],2);self.assertLess(rows[-1][0],6)
            stamp=rows[0][1].stat().st_mtime_ns;again=preview_frames(path,'.avi',identity,2,6,8,root/'strip');self.assertEqual(again[0][1].stat().st_mtime_ns,stamp)
            self.assertLess(cv2.imread(str(rows[0][1])).mean(),cv2.imread(str(rows[-1][1])).mean())
            rows[-1][1].unlink();self.assertTrue(preview_frames(path,'.avi',identity,2,6,8,root/'strip')[-1][1].exists())
            with self.assertRaises(ValueError):preview_frames(path,'.avi','bad',0,1,8,root/'strip')

    def test_editor_sequence_preserves_selection_order_and_source_offsets(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path,identity=fixture(root)
            first=Hit(identity,path.name,'','one','visual',.5,4,6);second=Hit(identity,path.name,'','two','speech',0,1,2)
            data=editorial_sequence([(first,'A & B'),(second,'second')],lambda _:path,30);xml=ET.fromstring(data)
            clips=xml.findall('./sequence/media/video/track/clipitem')
            self.assertEqual([c.findtext('in') for c in clips],['40','10']);self.assertEqual([c.findtext('start') for c in clips],['0','60'])
            self.assertEqual(xml.findtext('./sequence/duration'),'90');self.assertEqual(clips[0].findtext('comments'),'A & B');self.assertEqual(clips[0].findtext('file/pathurl'),path.resolve().as_uri())
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),identity)
            with self.assertRaises(ValueError):editorial_sequence([(first,'')],lambda _:path,29)

    def test_screen_text_requires_all_words_and_coalesces_adjacent_identical_text(self):
        from types import SimpleNamespace
        entry=SimpleNamespace(source_id='a',name='slides.mp4')
        rows=[dict(start=0,end=2,text='WELCOME HOME',score=.99),dict(start=2,end=4,text='WELCOME HOME',score=.9),dict(start=4,end=6,text='GOOD BYE',score=.8)]
        hits=search([entry],{'a':{'rows':rows}},'welcome home');self.assertEqual(len(hits),1);self.assertEqual((hits[0].start,hits[0].end),(0,4))
        self.assertEqual(search([entry],{'a':{'rows':rows}},'welcome bye'),[])


if __name__=='__main__':unittest.main()

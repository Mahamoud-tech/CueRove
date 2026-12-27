"""Candidate retention, engine provenance and preservation of edge evidence."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch,Mock
import cv2
import numpy as np
from library import search_library,export_library_result,broaden_library,VideoEntry
from search_engine import sample_video
from search_engine import Match
from test_library import FakeCache,FakeModel,FakeVerifier
from videoprism_backend import VideoPrismEmbeddings
import studio


class RetrievalRepairTests(unittest.TestCase):
    def test_shortlist_budget_is_not_wasted_on_duplicate_overlap_windows(self):
        ranges=np.array([[float(i),float(i+2)] for i in range(6)])
        cache=SimpleNamespace(load=lambda key:(np.zeros((6,8,2,2,3),np.uint8),ranges))
        model=SimpleNamespace(search=lambda *args:[Match(1-i/10,*r,i) for i,r in enumerate(ranges)])
        entry=VideoEntry('first','a.mp4','key',7.)
        result=search_library([entry],cache,model,None,'walking',descriptions=['walking'],candidate_limit=3,advisory=True)
        self.assertEqual([hit.start for hit in result['nearest']],[0.,2.,4.])

    def test_primary_search_is_never_replaced_with_a_normalized_phrase(self):
        self.assertEqual(studio.search_descriptions('crying'),['crying'])
        self.assertEqual(studio.search_descriptions('slaps','a person slapping another person'),['slaps','a person slapping another person'])
        self.assertEqual(studio.search_descriptions('not picking up a red charger'),['not picking up a red charger'])

    def test_optional_no_does_not_erase_candidates_or_exceed_global_budget(self):
        entries=[VideoEntry('first','a.mp4','1',4),VideoEntry('second','b.mp4','2',4)]
        checker=FakeVerifier(lambda marker,query:False)
        model=FakeModel();model.model_id='test-engine';model.revision='pinned-test'
        result=search_library(entries,FakeCache(),model,checker,'walking',descriptions=['walking'],candidate_limit=2,advisory=True)
        self.assertEqual(len(checker.calls),2)
        self.assertEqual(len(result['nearest']),2)
        self.assertFalse(result['direct'])
        self.assertTrue(all(hit.kind=='unconfirmed' for hit in result['nearest']))
        exported=json.loads(export_library_result(result))
        self.assertEqual(exported['model'],'test-engine')
        self.assertEqual(exported['revision'],'pinned-test')
        self.assertEqual(len(exported['candidates']),2)
        self.assertFalse(exported['human_verified'])

    def test_related_search_needs_no_checker_and_preserves_original_request(self):
        entries=[VideoEntry('first','a.mp4','1',4)]
        result=search_library(entries,FakeCache(),FakeModel(),None,'slapping',descriptions=['slapping'],candidate_limit=2,advisory=True)
        expanded=broaden_library(result,entries,FakeCache(),FakeModel(),None,['hand touching a face'],candidate_limit=2,advisory=True)
        self.assertEqual(expanded['query'],'slapping')
        self.assertTrue(expanded['related'])
        self.assertTrue(all(h.kind=='related' and h.query=='slapping' for h in expanded['related']))
        self.assertEqual(expanded['nearest'],result['nearest'])

    def test_full_picture_sampler_keeps_both_edges(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'wide.avi'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(160,40))
            self.assertTrue(writer.isOpened())
            picture=np.zeros((40,160,3),dtype=np.uint8)
            picture[:,:20]=(0,0,255);picture[:,-20:]=(0,255,0)
            for _ in range(20):writer.write(picture)
            writer.release()
            frames,ranges=sample_video(path,2)
            self.assertEqual(frames.shape,(1,16,288,288,3))
            self.assertGreater(frames[0,:,130:155,5:25,0].mean(),220)
            self.assertGreater(frames[0,:,130:155,263:283,1].mean(),220)
            self.assertEqual(int(frames[0,:,0].max()),0)

    def test_videoprism_rejects_silent_text_truncation(self):
        backend=VideoPrismEmbeddings.__new__(VideoPrismEmbeddings)
        backend.processor=SimpleNamespace(tokenizer=lambda *a,**k:{'input_ids':list(range(65))})
        backend._encode=Mock()
        with self.assertRaisesRegex(ValueError,'too long'):backend.text_vectors(['person is not picking up a bottle'])
        backend._encode.assert_not_called()

    def test_legacy_crop_is_upgraded_even_when_its_intervals_are_fine(self):
        entry=VideoEntry('source','a.mp4','old',2)
        asset=studio.Asset('source','a.mp4',b'video',entry)
        cache=Mock()
        cache.load.return_value=(np.zeros((1,8,224,224,3),np.uint8),np.array([[0.,2.]]))
        cache.prepare.return_value=('new',(np.zeros((1,16,288,288,3),np.uint8),np.array([[0.,2.]])))
        with patch.object(studio,'st',SimpleNamespace(session_state={'studio_assets':{'source':asset}})),patch.object(studio,'CACHE',cache),patch.object(studio,'prepare_thumbnails'):
            upgraded=studio.ensure_visual_samples([entry])
        self.assertEqual(upgraded[0].source_id,entry.source_id)
        self.assertEqual(asset.entry.cache_key,'new')
        cache.prepare.assert_called_once_with(b'video','.mp4',2)

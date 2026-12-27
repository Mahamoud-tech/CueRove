"""Retrieval migration preserves ranking, bounds and constrained GPU residency."""
from types import SimpleNamespace
from unittest.mock import Mock,patch
from pathlib import Path
import tempfile
import unittest
import numpy as np
from search_engine import SearchModel
from model_runtime import register_model,active_model


class QwenRetrievalTests(unittest.TestCase):
    def test_video_cache_reuses_embeddings_but_changes_with_source_timing(self):
        with tempfile.TemporaryDirectory() as folder:
            model=SearchModel.__new__(SearchModel)
            model.embedding_dim=2;model.vector_root=Path(folder)
            compute=Mock(return_value=np.array([[1.,0.]],dtype=np.float32))
            model.backend=SimpleNamespace(video_vectors=compute)
            frames=np.zeros((1,8,4,4,3),dtype=np.uint8);ranges=np.array([[0.,2.]])
            model.video_vectors(frames,ranges);model.video_vectors(frames,ranges)
            self.assertEqual(compute.call_count,1)
            model.video_vectors(frames,np.array([[0.,4.]]))
            self.assertEqual(compute.call_count,2)
            for path in Path(folder).glob('*.npy'):path.write_bytes(b'broken')
            model.video_vectors(frames,ranges)
            self.assertEqual(compute.call_count,3)
            model.revision='another-retrieval-engine'
            model.video_vectors(frames,ranges);model.video_vectors(frames,ranges)
            self.assertEqual(compute.call_count,4)
            del model.revision
            model.video_vectors(frames,ranges)
            self.assertEqual(compute.call_count,4)

    def test_paraphrase_rankings_use_real_shared_video_vectors_and_source_ranges(self):
        model=SearchModel.__new__(SearchModel)
        videos=Mock(return_value=np.eye(2,dtype=np.float32))
        model.backend=SimpleNamespace(text_vectors=lambda q:np.array([[1.,0.],[0.,1.]]),video_vectors=videos)
        ranges=np.array([[4.,6.],[5.,7.]])
        rankings=model.rank_queries(np.zeros((2,8,4,4,3),dtype=np.uint8),ranges,['first','second','first'])
        self.assertEqual(videos.call_count,1)
        self.assertEqual([max(r,key=lambda m:m.score).section for r in rankings],[0,1])
        self.assertEqual((rankings[0][0].start,rankings[0][0].end),(4.,6.))
        for queries in [[],['a','b','c','d'],['x'*501]]:
            with self.assertRaises(ValueError):model.rank_queries([],[],queries)

    def test_only_one_registered_visual_model_resides_on_cuda(self):
        class Owner:
            device='cuda'
            def __init__(self):self.model=Mock();self._on_cuda=False
        first,second=Owner(),Owner()
        register_model(first);register_model(second)
        with patch('torch.cuda.empty_cache'):
            with active_model(first):self.assertTrue(first._on_cuda)
            with active_model(second):
                self.assertFalse(first._on_cuda)
                self.assertTrue(second._on_cuda)
            first.model.to.assert_any_call('cpu')
            with active_model(first):
                self.assertTrue(first._on_cuda)
                self.assertFalse(second._on_cuda)


if __name__=='__main__':unittest.main()

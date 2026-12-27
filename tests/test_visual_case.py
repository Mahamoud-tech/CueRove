from types import SimpleNamespace
import unittest
import numpy as np
from library import VideoEntry,search_library
from query_language import visual_model_text
from search_engine import SearchModel
from videoprism_backend import VideoPrismEmbeddings


class VisualCaseTests(unittest.TestCase):
    def test_normalization_keeps_objects_negation_counts_and_direction(self):
        text='  NOT  picking up 2 RED cups with the LEFT hand\t'
        self.assertEqual(visual_model_text(text),'not picking up 2 red cups with the left hand')
        self.assertNotEqual(visual_model_text('left hand'),visual_model_text('right hand'))
        self.assertNotEqual(visual_model_text('one hand'),visual_model_text('two hands'))

    @staticmethod
    def model():
        backend=VideoPrismEmbeddings.__new__(VideoPrismEmbeddings)
        backend.processor=SimpleNamespace(tokenizer=lambda text,**kwargs:{'input_ids':list(range(len(text.split())+1))})
        backend._encode=lambda **kwargs:np.asarray([[1.,0.] if q=='handshake' else [0.,1.] for q in kwargs['text']],dtype=np.float32)
        backend.video_vectors=lambda *args,**kwargs:np.asarray([[1.,0.],[0.,1.]],np.float32)
        model=SearchModel.__new__(SearchModel);model.backend=backend;model.model_id='fixture';model.revision='fixture'
        return model

    def test_case_and_spacing_do_not_change_rankings(self):
        model=self.model();frames=np.zeros((2,16,2,2,3),np.uint8);ranges=np.array([[4.,6.],[18.,20.]])
        queries=['HANDSHAKE','handshake','HandShake','  HANDSHAKE\t']
        for query in queries:
            with self.subTest(query=query):
                result=model.search(frames,ranges,query)
                self.assertEqual(result[0].start,4.)
                self.assertEqual(result[0].score,1.)

    def test_original_query_is_preserved_in_library_results(self):
        model=self.model();frames=np.zeros((2,16,2,2,3),np.uint8);ranges=np.array([[4.,6.],[18.,20.]])
        cache=SimpleNamespace(load=lambda key:(frames,ranges));entry=VideoEntry('fixture','sample.mp4','unused',30.)
        result=search_library([entry],cache,model,None,'HANDSHAKE',descriptions=['HANDSHAKE'],candidate_limit=12,advisory=True)
        self.assertEqual(result['query'],'HANDSHAKE')
        self.assertEqual(result['nearest'][0].query,'HANDSHAKE')
        self.assertEqual(result['nearest'][0].description,'HANDSHAKE')
        self.assertEqual(result['nearest'][0].start,4.)

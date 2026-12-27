import unittest
import json
import tempfile
from pathlib import Path
from library import VideoEntry
from speech import VERSION, cache_path, read_cached, search_transcripts, tokens, transcribe


class SpeechTests(unittest.TestCase):
    def setUp(self):
        self.entries = [VideoEntry('a','one.mp4','key',60),VideoEntry('b','two.mp4','key2',60)]

    def test_case_punctuation_repeats_and_multiple_sources(self):
        words = [dict(text=t,start=i,end=i+.5) for i,t in enumerate([' Oh,',' my',' God!',' oh',' my',' god'])]
        results = search_transcripts(self.entries,{'a':{'words':words},'b':{'words':words}},'OH MY GOD')
        self.assertEqual(len(results),4)
        self.assertEqual((results[0].start,results[0].end),(0,2.5))
        self.assertEqual(len({r.identity for r in results}),4)

    def test_does_not_join_across_long_silence_or_confuse_words(self):
        words = [dict(text=' good',start=0,end=1),dict(text=' god',start=20,end=21)]
        self.assertEqual(search_transcripts(self.entries,{'a':{'words':words}},'good god'),[])
        self.assertEqual(len(search_transcripts(self.entries,{'a':{'words':words}},'god')),1)

    def test_unicode_and_empty_phrase(self):
        self.assertEqual(tokens('HÉLLO, العالم!'),['héllo','العالم'])
        with self.assertRaises(ValueError):
            search_transcripts(self.entries,{},'!!!')

    def test_cache_separates_model_language_source(self):
        paths = {cache_path('cache',source,profile,language) for source in ['a','b']
                 for profile in ['Quality · large-v3','Fast · turbo'] for language in [None,'en']}
        self.assertEqual(len(paths),8)

    def test_corrupt_transcripts_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'cache.json'
            for content in ('broken','[]','{"source_id":"a","version":1}',json.dumps(dict(source_id='a',version=1,
                status='ready',duration=10,segments=[dict(text='bad',start=4,end=2)],words=[],recognition_gain_db=0))):
                path.write_text(content,encoding='utf-8')
                self.assertIsNone(read_cached(path,'a'))
            valid=dict(source_id='a',version=VERSION,status='ready',duration=10,
                segments=[dict(text='hello',start=1,end=2)],words=[dict(text='hello',start=1,end=2)],recognition_gain_db=0)
            path.write_text(json.dumps(valid),encoding='utf-8')
            self.assertEqual(read_cached(path,'a'),valid)
            path.write_text(json.dumps(dict(valid,version=VERSION-1)),encoding='utf-8')
            self.assertIsNone(read_cached(path,'a'))
            for gain in ('broken',float('nan'),41):
                path.write_text(json.dumps(dict(valid,recognition_gain_db=gain)),encoding='utf-8')
                self.assertIsNone(read_cached(path,'a'))

    def test_apostrophes_and_unicode_composition(self):
        self.assertEqual(tokens("Quilter’s"),tokens("QUILTER'S"))
        self.assertEqual(tokens('he\u0301llo'),tokens('héllo'))

    def test_invalid_duration_and_source_rejected_before_processing(self):
        for duration in (float('nan'),0,601):
            with self.assertRaises(ValueError):
                transcribe(b'x','.mp4','wrong',duration,'unused','Quality · large-v3')
        with self.assertRaises(ValueError):
            transcribe(b'x','.mp4','wrong',10,'unused','Quality · large-v3')


if __name__ == '__main__':
    unittest.main()

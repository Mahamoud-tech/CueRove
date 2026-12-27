import unittest
import numpy as np
from speech_audio import anchor_first_word, context_windows, prepare_levels,detect_regions


class SpeechLevelTests(unittest.TestCase):
    def test_digital_silence_is_removed_only_for_detection_and_source_clock_is_restored(self):
        samples=np.zeros(100000,np.float32);samples[80000:81000]=.1;seen=[]
        def detector(audio,options):
            seen.append(len(audio));return [dict(start=350,end=1350)]
        self.assertEqual(detect_regions(samples,detector,None,sample_rate=1000),[dict(start=80000,end=81000)])
        self.assertEqual(seen,[1700]);self.assertEqual(samples.size,100000)

    def test_silent_input_never_reaches_speech_detector(self):
        def detector(*args):raise AssertionError('No invented speech')
        self.assertEqual(detect_regions(np.zeros(100),detector,None),[])
    def test_first_word_does_not_snap_to_added_leading_context(self):
        self.assertEqual(anchor_first_word(1.81,2.4,1.81,2.16),2.16)

    def test_first_word_anchor_preserves_real_earlier_or_later_alignment(self):
        self.assertEqual(anchor_first_word(1.95,2.4,1.81,2.16),1.95)
        self.assertEqual(anchor_first_word(1.81,2.1,1.81,2.16),1.81)
        self.assertEqual(anchor_first_word(0.,.4,0.,0.),0.)
    def test_context_keeps_nearby_fragments_and_their_pause(self):
        windows=context_windows([dict(start=1000,end=2000),dict(start=2500,end=3500)],10000,1000)
        self.assertEqual(windows,[dict(start=650,end=3850)])

    def test_context_does_not_join_distant_utterances(self):
        windows=context_windows([dict(start=1000,end=2000),dict(start=5000,end=6000)],10000,1000)
        self.assertEqual(windows,[dict(start=650,end=2350),dict(start=4650,end=6350)])

    def test_context_stays_inside_source_and_decoder_limits(self):
        self.assertEqual(context_windows([dict(start=0,end=1000)],1000,1000),[dict(start=0,end=1000)])
        windows=context_windows([dict(start=0,end=28000),dict(start=28500,end=40000)],40000,1000)
        self.assertEqual(len(windows),2)
        self.assertTrue(all(w['end']-w['start']<=30000 for w in windows))
        self.assertLessEqual(windows[0]['end'],windows[1]['start'])
        self.assertEqual(context_windows([],0),[])
        for regions in [[dict(start=-1,end=20)],[dict(start=10,end=2000)],
                        [dict(start=100,end=200),dict(start=20,end=30)]]:
            with self.assertRaises(ValueError): context_windows(regions,1000,1000)
    def test_quiet_recording_lift_preserves_relative_samples(self):
        original=np.array([0.,.002,-.004,.001],dtype=np.float32)
        saved=original.copy()
        adjusted,db,silent=prepare_levels(original)
        self.assertFalse(silent)
        self.assertAlmostEqual(db,40.)
        np.testing.assert_allclose(adjusted,original*100)
        np.testing.assert_array_equal(original,saved)

    def test_normal_audio_is_unchanged(self):
        original=np.array([.3,-.5,0.],dtype=np.float32)
        adjusted,db,silent=prepare_levels(original)
        self.assertFalse(silent)
        self.assertEqual(db,0.)
        np.testing.assert_array_equal(adjusted,original)
        moderate=np.array([.02,-.04,0.],dtype=np.float32)
        adjusted,db,silent=prepare_levels(moderate)
        self.assertEqual(db,0.)
        np.testing.assert_array_equal(adjusted,moderate)

    def test_silence_stays_silent(self):
        adjusted,db,silent=prepare_levels(np.zeros(16000,dtype=np.float32))
        self.assertTrue(silent)
        self.assertEqual(db,0.)
        self.assertFalse(adjusted.any())

    def test_invalid_audio_is_rejected(self):
        for samples in ([float('nan')],np.zeros((2,2)),[float('inf')]):
            with self.assertRaises(ValueError): prepare_levels(samples)

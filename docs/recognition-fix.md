# Recognition fix and expanded testing

**The original missed radio phrase now works in Quality.** In the browser, “giant leap for mankind” returned one match at approximately **5.68–7.64 seconds**, played in the source and exported as an MP4. The absent query “red bicycle” returned no match. Timestamp boundaries remain estimates.

![Recovered radio phrase in CueRove](recognition-radio-result.png)

## What changed

Very short speech-detector fragments were decoded separately, depriving the recognizer of phrase context. Quality now groups nearby fragments while retaining the original audio between them. Context windows include bounded surrounding audio, preserve original source time and stay within a 30-second decoding span. Long pauses remain separate; no audio islands are stitched together.

A narrow timing guard prevents the first word from being pinned to added leading context when its alignment snaps to the window boundary. The delayed-speech regression starts its first word at 2.16 seconds after this guard. It does not establish exact phoneme-level alignment.

Fast retains its previous speech-island segmentation. Applying the context candidate to Fast lost four previously found test phrases and failed a long-repeat count. That candidate was rejected for Fast. Model weights and revisions are unchanged. No source phrase was supplied to the recognizer as a prompt, vocabulary hint or correction.

Transcript cache format is now version 5, so previously prepared videos need **Prepare speech** once more. Old results are not silently reused, and original media is unchanged.

## Measured results

The comparison ran **112 worker evaluations**: 28 recordings/conditions × two profiles × previous/candidate processing. Eight additional speech samples were downloaded: five NASA recordings and three LibriSpeech samples. The set also includes the original failure, earlier read speech, near/distant meeting recordings, quiet/telephone/clipped variants, repeated phrases, leading silence and non-speech controls. Several conditions derive from the same utterance; these are not 28 independent speakers.

| Development-set measurement | Previous setup | Selected setup |
|---|---:|---:|
| Expected phrases found | 39 / 50 | 42 / 50 |
| Quality-profile phrases found | 19 / 25 | 22 / 25 |
| Fast-profile phrases found | 20 / 25 | 20 / 25 |
| Word errors against available references | 115 / 586 words | 107 / 586 words |
| Absent-phrase checks rejected | 168 / 168 | 168 / 168 |
| Non-speech cases with no recognized words | 6 / 6 | 6 / 6 |
| Repeated-phrase count checks passed | 4 / 4 | 4 / 4 |

The selected setup combines Quality context processing with unchanged Fast segmentation. Its results above use those respective branches of the comparison; they are not the results of applying context universally. No previously found test phrase was lost under the selected policy. Word error counts use case/punctuation/apostrophe normalization, not numeric-format normalization. The 586 reference words include the same source material evaluated in both profiles.

**Fifteen additional final-policy checks passed** through the actual project phrase matcher, covering the timing guard, repeated phrases, non-speech and the preserved Fast cases. The browser confirmed upload, uncached Quality preparation, search, playback, JSON and MP4 downloads, and an absent query. The optional `smoke_speech.py` real-model test also passed. All **53 automated tests** and the selected Ruff checks passed.

These are development regression checks used to choose the policy, not an independent held-out accuracy benchmark. The first comparison was completed before the first-word timing guard; the 15 subsequent final-policy checks and browser test verify that guard and the chosen routing. Runtime model instances were reused in the worker comparison to avoid repeatedly loading weights; this is not a cold-start performance benchmark.

## Remaining weaknesses

Quality still misses the tested “had a problem” radio phrase and one distant-meeting phrase. A date expressed in words also fails literal search when the transcript uses digits. Fast still misses the original “giant leap” phrase, so use Quality for that case. Noisy recordings can still contain omitted or extra words, and some individual transcripts worsened even while the aggregate improved. Non-English recognition and general real-world accuracy were not established by these English fixtures. Known dependency advisories remain unchanged.

## Reproduce the focused regression

After local setup, run:

```powershell
./.venv/Scripts/python.exe smoke_speech.py
```

This opt-in test downloads the credited NASA fixture, checks its content checksum, prepares English speech, searches the recovered phrase and exports a source clip. It needs model files or a first-run model download. `--profile fast` checks the opening phrase instead; it does not claim Fast recovers the later radio phrase. Unit tests do not download media or model weights.

## Evidence and sources

- [Structured summary](recognition-summary.json)
- [NASA/JPL-Caltech original Earth-version radio clip](https://science.nasa.gov/resource/sounds-of-mars-one-small-step/)
- [NASA NSSDCA additional speech recordings](https://nssdc.gsfc.nasa.gov/planetary/sound/index.html)
- [NASA media-use guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)
- [LibriSpeech source and CC BY 4.0 license](https://www.openslr.org/12) — Vassil Panayotov, Guoguo Chen, Daniel Povey and Sanjeev Khudanpur; original LibriVox readers.
- [AMI source and licensing](https://groups.inf.ed.ac.uk/ami/download/) — Jean Carletta and AMI project collaborators; previously downloaded CC BY 4.0 meeting samples.
- [VOiCES](https://iqtlabs.github.io/voices/Lab41-SRI-VOiCES_README/) — SRI International, Lab41 and In-Q-Tel; previously downloaded room-response control.
- [Faster-whisper VAD and transcription documentation](https://github.com/SYSTRAN/faster-whisper) and [Silero VAD parameters](https://github.com/snakers4/silero-vad/blob/master/src/silero_vad/utils_vad.py).

Media is used for factual local testing, without implying endorsement. No new speech or music was generated. Raw recordings, model files and personal media are excluded from the local source bundle. Interface wording and GitHub were not changed.

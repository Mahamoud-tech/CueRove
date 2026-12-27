# Capitalization-dependent visual ranking repair

## Reproduced report

The user searched HANDSHAKE in a newly imported 30.17-second animation. Inspection of source frames at half-second intervals showed a handshake from approximately four seconds through the later opening shot. Prepared frames contained it, so this was not a preparation miss.

The exact uppercase query ranked 18-20, 13-15 and 16-18 seconds first. Its 5-7-second handshake candidate appeared fourth after overlap suppression, outside the default three-item shortlist. Lowercase handshake instead ranked 4-6 seconds first. The earlier result-layout change separated candidates but did not change this underlying text-embedding behavior.

## Change

VideoPrism text input now collapses whitespace and applies Unicode case folding before tokenization/embedding. This is an application input policy supported by the observed local regression, not a claim that the vendor mandates it. The user's original query remains in the form, result descriptions, saved searches and exports. The operation does not add a synonym, remove negation, change a side/count/object qualifier, promote a particular action, or favor opening timestamps.

The runtime revision advances once to replace cached instances of the old implementation. Saved or already displayed searches should be rerun for refreshed rankings. Video frames, video embeddings, weights and model revision are unchanged; no video re-encoding or extra model download is required. The scope is visual embedding input, including callers sharing that backend, rather than literal speech phrase rewriting.

## Executed evaluation

- After the change, HANDSHAKE, handshake and a mixed-case/extra-space variant produced the same ranking, starting at 4-6 seconds. The next result was 7-9 seconds, also covering the handshake. A third 25-27-second scene remained unrelated. This does not make all top-ranked results accurate.
- Nine uppercase/lowercase or spacing pairs produced equal embeddings and matching result orders on the provided video. Controls included shaking hands, eating at a table, walking down stairs, carrying a briefcase, talking, driving a car and opening an umbrella.
- The absent driving/umbrella descriptions still returned unconfirmed candidates. Input normalization is not an absence detector or calibrated confidence estimate.
- A real browser imported the same source, prepared it, searched HANDSHAKE and then handshake, and verified identical top-three time ranges with 4-6 seconds first. The form retained the user's exact original capitalization, the source checksum was unchanged and there were no rendering exceptions.
- New automated tests cover case/spacing invariant ranking, preservation of the original query, and retention of negation, object, count and direction text. The full application suite ran 191 tests: 189 passed and two optional protocol cases were skipped. The unchanged isolated protocol suite had previously passed those cases. Ruff correctness checks passed.

The [official VideoPrism model card](https://huggingface.co/google/videoprism-lvt-base-f16r288) identifies the video-text retrieval model. The capitalization measurements above are this application's own execution results. They are not a general accuracy claim for VideoPrism, other domains or arbitrary actions. The original footage, inspected frames, local paths and full diagnostic caches remain outside the source package.

[Structured validation](visual-case-results.json).

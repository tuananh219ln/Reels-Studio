# 2026-12-04 — Build PC scenes follow the narration's phrases, measured on the MP3

Asked by the owner (2026-12-03): "khớp âm thanh kiểu gì", and the main voice is VieNeu. Until now a scene's hits were
placed by equal shares of its length (a feature every `seconds / n`), so a picture could arrive well before or after the
word it shows.

## Decision

- **Not word timestamps.** ElevenLabs' `with-timestamps` (`tts.words_from_alignment`) gives them, but VieNeu answers with
  the audio only. The sync therefore reads the finished MP3, whichever voice made it.
- **Phrases, measured by pauses** (`audio_cues.py`): the narration is cut at `, . ; : ! ?`, FFmpeg's `silencedetect`
  (-35 dB, 0.18 s) finds where speech starts again, and when there is exactly one such start per phrase they are the
  phrases' starts. Any other count (a voice that does not pause at a comma, or pauses inside a phrase) spreads the
  starts by each phrase's text length over the spoken seconds. FFmpeg missing or failing means no cues: the scene is made
  as before.
- **Which scenes**: only "features" in this PR (`buildpc_scenes.CUED`). Its narration "Điểm đáng chú ý: a, b, c." has a
  lead phrase and one per feature; each feature's zoom, highlights, line and title begin 0.15 s before its word
  (`buildpc.CUE_LEAD`), and its click sound lands with its picture. A narration a member edited into another shape (a
  different number of phrases) or cues that leave a feature too little time keep the equal shares.
- Cues are measured when the scene's motion is queued and again when its sounds are placed; nothing is stored, so
  editing the narration needs no migration and the next "Dựng cảnh" measures the new MP3.

## Not done

- The other scenes (`refprice`, `deal`, `parts`, `fitfor`) still use fixed seconds: a price counting up at the word
  "giá" needs the same cues and a decision on which phrase each hit follows.
- Word-by-word alignment (Whisper or forced alignment) is not built; it would need a model in the worker image. Only
  worth it if a person finds phrase timing too loose on a rendered episode.
- Whether the lead (0.15 s) and the pause threshold feel right with VieNeu's pauses needs a person to watch an episode.

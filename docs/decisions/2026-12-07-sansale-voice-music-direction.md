# 2026-12-07 — Sansale sound is fixed at the mix; the voice and music are made in the voice-music PR

Asked by the owner after [the audio peak fix](2026-12-07-sansale-audio-peak.md) and the first Tính năng render of video 887.

## Decision

- **The sound goes back to being fixed at the mix, not left to the compressor.** The audio peak decision put the fix in the
  finish (`postfx.sh`: a compressor with threshold 0.1, then `loudnorm` at −14 LUFS and −3 dBTP) and said the template's mix
  keeps its levels. That held for the peak, but the whole track is pressed (RMS about −20.7 dBFS before the finish, a LRA of 2.8–3.4 LU
  after it). The direction is now:
  - **Each sound effect peaks at −6 dBFS or lower before the mix.** Measured in `remotion/sansale/public`: `boom` 0.0, `click` −2.2,
    `ting` −4.3 and `kaching` −4.9 dBFS are lowered; `whoosh` (−14.0) and `ticks` (−22.1) stay as they are.
  - **While a line is spoken, the effects drop another 3–4 dB**, and the music sits about 18–20 dB under the voice (attack about
    100 ms, release about 300 ms); the voice peaks around −6 dBFS.
  - **The beat and the voice are raised** so the mix before the finish has an RMS of about −16 to −14 dBFS.
- **`postfx.sh` stays as the safety net** of [the audio peak decision](2026-12-07-sansale-audio-peak.md): −14 LUFS and a true peak of −1.5 dBTP
  or lower after the AAC encode. Once the mix is fixed, a lighter compressor (threshold 0.2–0.3) is tried again on the six
  old samples and the voice ones; it replaces threshold 0.1 only when every sample ends at −14 ±1 LUFS and −1.5 dBTP or lower,
  and the LRA of each is reported (the aim is 4 LU or more). The result goes into the audio peak decision.
- **The sansale voice and music are made in the PR on the branch `feature/sansale-voice-music`** (voice lines per scene, the
  video's voice and music settings, scenes that stretch to the voice, ducking). That branch and its files are the voice session's;
  this note changes no code. The voice itself ([the features decision](2026-12-06-sansale-features.md) left it undone) is decided
  there; its decision file will say how.
- **Real voices for the CI samples**: CI has no ElevenLabs or VieNeu key and AGENTS.md forbids calling the real APIs from
  tests, so the owner makes the voice lines in the production app (videos "Tự viết") and pins the MP3s into the PR as fixtures;
  CI renders the two `Features-TufB760M-voice` samples from them (`vieneu:Trí Phương` and ElevenLabs), with no API call.
- **A person listens to these renders** (AGENTS.md) before the voice-music PR is merged.

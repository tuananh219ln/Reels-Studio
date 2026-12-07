# 2026-12-07 — A Sansale video can be read by a voice and have music; its scenes last as long as the voice

Asked by the owner after [the audio peak fix](2026-12-07-sansale-audio-peak.md). It ends the "voice and music block: not done
yet" of [the video kind](2026-12-05-sansale-video-kind.md) and the "the scene lasts as long as its audio is still not made" of
[the features decision](2026-12-06-sansale-features.md).

## Decision

- **Which scenes are read.** `sansale_voice.LINE_KEYS`: hook (`captions[0]`), product (`captions[1]`), price (`captions[2]`), every
  Tính năng scene (`f1`–`f3`, its caption), "Hợp với ai" (its caption), the closing scene (`captions[3]`). A scene with no text is
  not read. What is *said* is `episode.voice.lines[key]` when typed, else the caption; so the caption can say "2,9 triệu" and "DDR4"
  while the voice says "hai củ chín" and "đê đê rê bốn". `episode.voice = {on, lines}` is stored only when on or when a line is
  typed, so a video that never used it keeps the fingerprint of its last render.
- **One voice source: the ones the tool has.** ElevenLabs (a voice id) and VieNeu (`vieneu:<name>`), made by the same functions as a
  scene video's (`jobs._narrate_with_keys`: the team's keys in order, the usage counted). Order: the video's `options.voice_id`, else
  `vieneu:Trí Phương` (`sansale_voice.DEFAULT_VOICE`); the speed is the video's `voice_speed`. A new Sansale video is created with
  `vieneu:Trí Phương` in `options.voice_id`, whatever voice its group reads scene videos with (the group's own voice is unchanged
  for those). A video made before this keeps the voice it has.
- **Fallback.** A chosen voice (ElevenLabs) that fails or is out of characters is replaced, line by line, by `vieneu:Trí Phương`; the
  line records `fallback` and the page's "Cần xem lại" says which lines were read by the fallback (`voice_fallback`, a warning).
- **One MP3 per line**, kept in `videos.sansale["voice_made"][key]` (`file`, `sig`, `seconds`, `words`, `voice`, `fallback`), with the
  signature `tts.voice_signature(text, chosen voice, speed)`: editing one line makes only that line again. `POST /api/sansale/{id}/voice`
  queues the existing `voice` job kind for it; the render job makes the missing lines first. `GET /api/sansale/{id}/voice/{key}.mp3`
  plays one. The cost is shown before it is spent: ElevenLabs by characters, VieNeu "không tính ký tự" (the tool does not count it).
- **Length follows the voice.** A scene lasts `max(its fixed length, audio + 0.4 s)` (`sansale_voice.timeline`; fixed lengths: hook 77,
  product 103, price 120, feature 96/120, fit 90, closing 150 frames). The api sends the template `timing`; every mark after a scene
  (transitions, flares, impacts, sounds, captions) moves with `layout(ep)` in `episodes.ts`. Without `timing` the layout is the old
  0–77–180–300 and the video renders as before (the marks are the same numbers). **This reverses the "fixed lengths of the first three
  scenes" of the features decision**, as the owner asked; their fixed lengths remain the minimum.
- **Captions follow the voice.** Each caption word is lit at its real second: ElevenLabs' own timings when the service gives them, else
  the words spread over the part of the file that is not silence (`silencedetect`), longer words and the ones before a comma taking
  more. The caption's words take their place in the spoken words by position, so a caption that differs from what is said still runs.
- **Music.** The video's own `music_key`, `music_volume`, `music_start` (the existing library/link/upload routes and `set_audio`); none
  chosen: the template's `beat.wav`. A chosen track is prepared for the video's length (`prepared_music`: from `music_start`, looped
  with a 1.5 s equal-power crossfade at the join, brought to −16 LUFS). The last 0.8 s fade out when there is a voice or a chosen track
  (the bare preset ends as it did).
- **Ducking.** Under a line the music sits 19 dB below the voice (each line is first brought to −16 LUFS; the duck level comes from
  the measured loudness of the music and of the lines, never above the music's own level); it goes down in 6 frames before the line
  and up in 12 after. Sound effects drop 3.5 dB under a line.
- **Template sounds.** The effects' peaks are −6 dBFS or lower (boom 0.0 → −6.0, click −2.2 → −6.0, ting −4.3 → −6.0, kaching −4.9 →
  −6.0; `make-sfx.sh` keeps that on a rebuild) and the preset bed is raised from 0.45 to 0.6. **A person listens** (AGENTS.md): this changes
  the sound of every Sansale video, with or without a voice.
- **The finish stays** (`postfx.sh`: compressor threshold 0.1, `loudnorm` −14 / TP −3, AAC). The owner asked to try a lighter
  compressor after the new mix; CI prints a table (`sansale_audio_trial`: none, 0.1, 0.2, 0.3, 0.5) with loudness, LRA and true peak,
  and the threshold is changed only if it shows a better one. This does not reverse [the audio peak decision](2026-12-07-sansale-audio-peak.md),
  which measured the old mix.
- **MCP.** `update_sansale_voice` writes `enabled`, the lines (`voice` and/or `caption` per key), `voice_id`, `voice_speed`, and with
  `generate` queues the voice job; "Đọc video" returns `sansale.voice` with each line's made seconds and the cost.
- **CI samples.** `Features-TufB760M-voice` (same content, every scene but "Hợp với ai" read, a 22 s test track under it, made in CI by ffmpeg (`samples/make-test-music.sh`: 120 BPM, a kick and a chord change every 2 s bar,
  so the loop join and the ducking are heard; no third-party music is committed, the repository is public) is rendered from MP3s made in the app and kept in `remotion/sansale/samples/voice/` (`voice-trifuong-01..07`: hook, product, price,
  features 1–3, closing). **Only the voice of Trí Phương (VieNeu) has MP3s; there is no ElevenLabs sample** (the owner dropped it), and the
  step still lists `voice-eleven`, which it skips while `voice-eleven-01.mp3` is absent. No secret and no call to a voice service in CI; the step skips a
  sample whose MP3s are not in the repository yet. It prints each MP4's length, LUFS, LRA and true peak. Tests use the fake services.

## Not done

- Nobody has listened to a voiced render yet; not merged until the owner has heard both samples.
- The features and "Hợp với ai" texts are still not editable on the page (only through MCP): their lines show their caption read-only.
- A `voice_enabled`/`ducking` option of scene videos is not used: the voice is on only by `episode.voice.on`.

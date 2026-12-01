# 2026-12-01 — "Whisper" in "Clone video": the script from what the video says

Asked for by the owner (2026-12-01). Changes two points of
[the clone decision](2026-11-18-competitor-clone-video.md), which otherwise stands.

- **A competitor's sound may be downloaded to the member's own computer, for the length of one transcription.** Only
  when the member presses "Whisper"; the file is in a temporary folder that is deleted when the words are read. The
  server downloads nothing and stores no competitor media. (Before: nothing of it was downloaded or copied.)
- **"Y hệt" may mean the spoken words.** "Whisper" replaces the title and script built from the caption with ones
  built from the transcript, word for word, by code (`clone.transcript_script`): no AI writes or translates, and it
  costs nothing. The member reads and corrects it before "Tạo video". Without pressing it, a clone is made from the
  caption as before; a video without a caption still cannot be cloned.
- **The extension is the bridge, through Chrome Native Messaging.** It asks a small program on that computer
  ([whisper_host.py](../../api/scripts/whisper_host.py), registered once by
  [install-whisper-host.ps1](../../api/scripts/install-whisper-host.ps1)) that uses a Whisper already installed
  there. Chrome starts it for each video, so nothing has to be left running; no port is opened. It accepts only
  `https://www.facebook.com/` links, from this extension only, one at a time, videos of at most 10 minutes.
- **Not chosen:** Whisper on the server (Facebook often asks a server to log in, and it needs CPU or a paid API),
  Whisper inside the extension (it would have to take the sound out of Facebook's page, which breaks easily), and
  importing the transcript's file by hand.
- The extension gains the `nativeMessaging` permission (version 1.9.0).

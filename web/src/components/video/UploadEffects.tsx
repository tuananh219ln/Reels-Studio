"use client";

import { App, Card } from "antd";
import { useState } from "react";
import { api, errorMessage, type VideoDetail, type VideoOptions } from "@/lib/api";
import { useEditor } from "./AutoSaveField";
import EffectsCard from "./EffectsCard";

/** "Hiệu ứng" of a finished MP4, under "Nhạc nền": a colour look, brightness fix, film grain and a vignette that
 * "Xuất video" puts on the picture (before the texts). Each change saves at once and marks the video to be exported. */
export default function UploadEffects({ video }: { video: VideoDetail }) {
  const { message } = App.useApp();
  const editor = useEditor();
  const [busy, setBusy] = useState(false);

  function save(options: Partial<VideoOptions>) {
    setBusy(true);
    const saving = api<VideoDetail>(`/videos/${video.id}`, "PATCH", { options })
      .then(editor.onSaved)
      .catch((err) => void message.error(errorMessage(err)))
      .finally(() => setBusy(false));
    editor.track(saving);
  }

  return (
    <Card size="small" title="Hiệu ứng" data-testid="upload-effects">
      <EffectsCard values={video.options} onChange={save} disabled={editor.locked || busy} />
    </Card>
  );
}

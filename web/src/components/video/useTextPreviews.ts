import { useEffect, useState } from "react";
import { api, errorMessage, type UploadTextPreview, type VideoDetail } from "@/lib/api";

const WAIT_MS = 350;

export type TextPreviews = Record<string, { preview?: UploadTextPreview; error?: string }>;

/** Each text's box as the export will draw it, by its words; asked again when the words or the video's look change.
 * A text that cannot be drawn has the reason instead. */
export function useTextPreviews(video: VideoDetail, words: string[]): TextPreviews {
  const look = JSON.stringify([video.options, video.layout.profile]);
  const wanted = JSON.stringify([...new Set(words.filter((one) => one.trim()))]);
  const [drawn, setDrawn] = useState<{ look: string; boxes: TextPreviews }>({ look, boxes: {} });
  // The boxes of an older look stay on screen until the new ones arrive.
  const fresh = drawn.look === look ? drawn.boxes : {};
  const missing = JSON.stringify((JSON.parse(wanted) as string[]).filter((one) => !Object.hasOwn(fresh, one)));

  useEffect(() => {
    const asked = JSON.parse(missing) as string[];
    if (asked.length === 0) return;
    let live = true;
    const timer = window.setTimeout(() => {
      void Promise.all(
        asked.map((text) =>
          api<UploadTextPreview>(`/videos/${video.id}/mp4-text-preview`, "POST", { text })
            .then((preview) => [text, { preview }] as const)
            .catch((err) => [text, { error: errorMessage(err) }] as const),
        ),
      ).then((found) => {
        if (!live) return;
        setDrawn((before) => ({
          look,
          boxes: { ...(before.look === look ? before.boxes : {}), ...Object.fromEntries(found) },
        }));
      });
    }, WAIT_MS);
    return () => {
      live = false;
      window.clearTimeout(timer);
    };
  }, [video.id, look, missing]);

  return drawn.boxes;
}

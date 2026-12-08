"use client";

import { App, Flex } from "antd";
import { useCallback, useEffect, useRef } from "react";
import { api, type VideoDetail } from "@/lib/api";
import { PLATFORM_LABELS } from "@/lib/postResults";
import { useEditor } from "./AutoSaveField";
import { PostRows } from "./PublishCard";
import { usePostRound, type PostOutcome } from "./postRound";
import { Platforms } from "./StatusCard";

/** The note after a round: where it went, and which platforms failed. */
function summary(outcomes: PostOutcome[]): { ok: boolean; text: string } {
  const out = outcomes.filter((outcome) => outcome.ok);
  const failed = outcomes.filter((outcome) => !outcome.ok);
  const names = (list: PostOutcome[]) => list.map((outcome) => PLATFORM_LABELS[outcome.platform]).join(", ");
  if (failed.length === 0) {
    return { ok: true, text: `Đã ${out.every((outcome) => outcome.scheduled) ? "hẹn giờ" : "đăng"}: ${names(out)}` };
  }
  const lines = failed.map((outcome) => `${PLATFORM_LABELS[outcome.platform]}: ${outcome.error ?? "lỗi"}`).join("; ");
  return { ok: false, text: `Đã đăng ${out.length}/${outcomes.length} nền tảng. Lỗi: ${lines}` };
}

/**
 * "Đăng lên N nền tảng" inside a drawer (a video list's "Đăng bài", the Săn Sale page): the same platform rows as the
 * video page's status card (docs/decisions/2026-12-08-multi-platform-drawer.md), sent one after another. The drawer has
 * no polling of its own, so this reads the video every 2 s while a round or a job runs.
 */
export default function MultiPost({ video }: { video: VideoDetail }) {
  const { message } = App.useApp();
  const editor = useEditor();
  const onSaved = useRef(editor.onSaved);
  useEffect(() => {
    onSaved.current = editor.onSaved;
  }, [editor.onSaved]);
  const receive = useCallback((next: VideoDetail) => onSaved.current(next), []);
  const finished = useCallback(
    (outcomes: PostOutcome[]) => {
      const note = summary(outcomes);
      if (note.ok) message.success(note.text);
      else message.error(note.text);
    },
    [message],
  );
  const round = usePostRound(video, receive, finished);
  const busy = round.running || video.active_job !== null;
  useEffect(() => {
    if (!busy) return;
    const timer = setInterval(() => {
      api<VideoDetail>(`/videos/${video.id}`).then(receive, () => undefined);
    }, 2000);
    return () => clearInterval(timer);
  }, [busy, video.id, receive]);
  const tried = video.publications.length + video.tiktok_posts.length + video.manual_posts.length > 0;
  return (
    <Flex vertical gap={12} data-testid="multi-post">
      {tried && <PostRows video={video} />}
      <Platforms video={video} posting={round.running} onPost={round.start} compact={tried} />
    </Flex>
  );
}

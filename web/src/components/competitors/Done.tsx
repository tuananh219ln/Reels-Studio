"use client";

import { CheckCircleFilled, CheckCircleOutlined } from "@ant-design/icons";
import { App, Button, Tag, Tooltip } from "antd";
import Link from "next/link";
import { useState, type CSSProperties } from "react";
import { api, errorMessage, formatDayTime } from "@/lib/api";
import type { Done, VideoRow } from "./types";

/*
 * A competitor's video the team has made already (docs/decisions/2026-12-01-competitor-done-marks.md): its tag in the
 * list and the button that marks one by hand.
 */

/** Who made or marked it, and when, a line each. */
export function doneText(done: Done): string[] {
  const clones = done.clones.map((clone) =>
    [`${clone.by ?? "Bạn"} đã clone ${formatDayTime(clone.at)}`, clone.group ? `nhóm ${clone.group}` : ""]
      .filter(Boolean)
      .join(", "),
  );
  const mark = done.mark ? [`${done.mark.by ?? "Một thành viên"} đánh dấu đã làm ${formatDayTime(done.mark.at)}`] : [];
  return [...clones, ...mark];
}

/** "Đã clone" (a link to the newest of our videos) or "Đã làm" (marked by hand). */
export function DoneTag({ done }: { done: Done }) {
  const [newest] = done.clones;
  const lines = doneText(done).map((line) => <div key={line}>{line}</div>);
  return (
    <Tooltip title={lines}>
      <Tag color={newest ? "success" : "default"} style={{ flex: "none", marginInlineEnd: 0 }}>
        {newest ? (
          <Link prefetch={false} href={`/videos/${newest.video_id}`}>
            Đã clone
          </Link>
        ) : (
          "Đã làm"
        )}
      </Tag>
    </Tooltip>
  );
}

/** "Đánh dấu đã làm", pressed again to take the mark off. Not shown for a video the app already knows was cloned. */
export function DoneMarkButton({
  competitorId,
  video,
  style,
  onChange,
}: {
  competitorId: number;
  video: VideoRow;
  style?: CSSProperties;
  onChange: (done: Done | null) => void;
}) {
  const { message } = App.useApp();
  const [saving, setSaving] = useState(false);
  const marked = Boolean(video.done?.mark);
  if (video.done?.clones.length && !marked) return null;
  const title = marked ? "Bỏ đánh dấu đã làm" : "Đánh dấu đã làm";

  async function toggle() {
    setSaving(true);
    try {
      const path = `/competitors/${competitorId}/videos/${video.fb_video_id}/mark`;
      const answer = await api<{ done: Done | null }>(path, marked ? "DELETE" : "PUT");
      onChange(answer.done);
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <Tooltip title={title}>
      <Button
        type="text"
        size="small"
        icon={marked ? <CheckCircleFilled /> : <CheckCircleOutlined />}
        loading={saving}
        style={style}
        aria-label={`${title} …${video.fb_video_id.slice(-6)}`}
        aria-pressed={marked}
        onClick={toggle}
      />
    </Tooltip>
  );
}

"use client";

import { Flex, Segmented, Typography } from "antd";
import { useState, type PointerEvent, type RefObject } from "react";
import type { UploadText, VideoDetail } from "@/lib/api";
import { FRAME_HEIGHT, FRAME_WIDTH, placeBox } from "./TextPositionModal";
import type { TextPreviews } from "./useTextPreviews";

type Point = [number, number];
type Drag = { index: number; from: Point; centre: Point; now: Point };

/** The corner of a text's box on the 1080×1920 frame, as the export places it (reels_render.finish.corner). */
function cornerOf(text: UploadText, shown: { width: number; height: number; area: Parameters<typeof placeBox>[3] }) {
  let centre: Point | null = null;
  if (text.x !== undefined && text.y !== undefined) centre = [text.x, text.y];
  else if (text.position === "middle") centre = [FRAME_WIDTH / 2, FRAME_HEIGHT / 2];
  else if (text.position === "bottom") {
    centre = [FRAME_WIDTH / 2, shown.area.bottom - Math.floor(shown.height / 2)];
  }
  return placeBox(shown, centre, false, shown.area);
}

/** The player of a finished MP4. "Xem trước" plays the sent file with each text over it for its seconds, to be dragged
 * into place; "Bản đã xuất" plays the MP4 as it will be posted. */
export default function UploadStage({
  video,
  texts,
  previews,
  pending,
  player,
  frozen,
  onMove,
}: {
  video: VideoDetail;
  texts: UploadText[];
  previews: TextPreviews;
  /** Something chosen is not in the exported MP4 yet. */
  pending: boolean;
  player: RefObject<HTMLVideoElement | null>;
  frozen: boolean;
  onMove: (index: number, centre: Point) => void;
}) {
  // A view picked here holds until something is changed or exported; else the preview while something waits to be
  // exported or nothing was added, and the exported file after that.
  const stamp = JSON.stringify([texts, video.options, video.music, video.mp4?.url]);
  const [chosen, setChosen] = useState<{ view: "preview" | "done"; stamp: string } | null>(null);
  const [second, setSecond] = useState(0);
  const [drag, setDrag] = useState<Drag | null>(null);
  const added = texts.length > 0 || video.music !== null;
  const view = chosen?.stamp === stamp ? chosen.view : pending || !added ? "preview" : "done";
  const width = video.media_info?.width ?? FRAME_WIDTH;
  const height = video.media_info?.height ?? FRAME_HEIGHT;
  // The frame scaled into the video and centred, as the export does.
  const scale = Math.min(width / FRAME_WIDTH, height / FRAME_HEIGHT);
  const offset: Point = [(width - FRAME_WIDTH * scale) / 2, (height - FRAME_HEIGHT * scale) / 2];
  const url = view === "preview" ? video.upload?.source_url : video.mp4?.url;

  function pointer(event: PointerEvent<HTMLElement>): Point {
    const shown = event.currentTarget.parentElement!.getBoundingClientRect();
    return [
      (((event.clientX - shown.left) / shown.width) * width - offset[0]) / scale,
      (((event.clientY - shown.top) / shown.height) * height - offset[1]) / scale,
    ];
  }

  return (
    <Flex vertical gap={8} align="flex-start" style={{ width: "100%" }}>
      {added && (
        <Segmented
          aria-label="Xem video nào"
          options={[
            { value: "preview", label: "Xem trước" },
            { value: "done", label: "Bản đã xuất" },
          ]}
          value={view}
          onChange={(value) => setChosen({ view: value as "preview" | "done", stamp })}
        />
      )}
      <div
        data-testid="upload-stage"
        style={{
          position: "relative",
          width: "100%",
          maxWidth: Math.min(360, Math.round((640 * width) / height)),
          aspectRatio: `${width} / ${height}`,
          overflow: "hidden",
          borderRadius: 8,
          background: "#000",
        }}
      >
        {url && (
          <video
            key={url}
            ref={player}
            src={url}
            poster={view === "done" ? (video.thumbnail_url ?? undefined) : undefined}
            controls
            playsInline
            preload="metadata"
            onLoadedMetadata={() => setSecond(0)}
            onTimeUpdate={(event) => setSecond(event.currentTarget.currentTime)}
            onSeeked={(event) => setSecond(event.currentTarget.currentTime)}
            style={{ width: "100%", height: "100%", display: "block" }}
            data-testid="uploaded-player"
          />
        )}
        {view === "preview" &&
          texts.map((text, index) => {
            const shown = previews[text.text]?.preview;
            if (!shown || second < text.start || (text.end !== null && second > text.end)) return null;
            const corner = drag?.index === index ? placeBox(shown, drag.now, false, shown.area) : cornerOf(text, shown);
            return (
              // eslint-disable-next-line @next/next/no-img-element -- the exact box image the export overlays
              <img
                key={index}
                src={shown.image}
                alt={`Chữ ${index + 1} trên video`}
                draggable={false}
                onPointerDown={(event) => {
                  if (frozen) return;
                  event.preventDefault();
                  event.currentTarget.setPointerCapture(event.pointerId);
                  const centre: Point = [
                    corner[0] + Math.floor(shown.width / 2),
                    corner[1] + Math.floor(shown.height / 2),
                  ];
                  setDrag({ index, from: pointer(event), centre, now: centre });
                }}
                onPointerMove={(event) => {
                  if (drag?.index !== index) return;
                  const at = pointer(event);
                  setDrag({
                    ...drag,
                    now: [
                      Math.round(drag.centre[0] + at[0] - drag.from[0]),
                      Math.round(drag.centre[1] + at[1] - drag.from[1]),
                    ],
                  });
                }}
                onPointerUp={() => {
                  if (drag?.index !== index) return;
                  if (drag.now[0] !== drag.centre[0] || drag.now[1] !== drag.centre[1]) {
                    const kept = placeBox(shown, drag.now, false, shown.area);
                    onMove(index, [kept[0] + Math.floor(shown.width / 2), kept[1] + Math.floor(shown.height / 2)]);
                  }
                  setDrag(null);
                }}
                onPointerCancel={() => setDrag(null)}
                style={{
                  position: "absolute",
                  left: `${((offset[0] + corner[0] * scale) / width) * 100}%`,
                  top: `${((offset[1] + corner[1] * scale) / height) * 100}%`,
                  width: `${((shown.width * scale) / width) * 100}%`,
                  cursor: frozen ? "default" : "move",
                  touchAction: "none",
                  userSelect: "none",
                }}
              />
            );
          })}
      </div>
      {view === "preview" && (
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          {texts.length > 0 ? "Kéo chữ để đặt chỗ. " : ""}
          {video.music ? "Nhạc nghe được ở “Bản đã xuất”." : ""}
        </Typography.Text>
      )}
    </Flex>
  );
}

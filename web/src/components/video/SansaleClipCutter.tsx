"use client";

import { Button, Flex, Modal, Slider, Typography } from "antd";
import { useEffect, useRef, useState } from "react";

const MIN_SECONDS = 2;
const MAX_SECONDS = 4;
const round = (value: number) => Math.round(value * 10) / 10;
const text = (value: number) =>
  `${value.toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`;

/**
 * "Chọn đoạn clip": the chosen file plays in a loop between the two handles of a slider, which is kept 2–4 seconds apart
 * (docs/decisions/2026-12-09-feature-clips.md). "Cắt và dùng" sends the start and the length; the server cuts the clip.
 */
export default function SansaleClipCutter({
  file,
  onCancel,
  onCut,
}: {
  /** The clip the member picked; null: closed. */
  file: File | null;
  onCancel: () => void;
  onCut: (file: File, start: number, seconds: number) => void;
}) {
  // Mounted only while a file is chosen, so each pick starts from a fresh state.
  return file ? <Cutter file={file} onCancel={onCancel} onCut={onCut} /> : null;
}

function Cutter({
  file,
  onCancel,
  onCut,
}: {
  file: File;
  onCancel: () => void;
  onCut: (file: File, start: number, seconds: number) => void;
}) {
  const [url] = useState(() => URL.createObjectURL(file));
  const [duration, setDuration] = useState<number | null>(null);
  const [range, setRange] = useState<[number, number]>([0, 3]);
  const video = useRef<HTMLVideoElement>(null);

  useEffect(() => () => URL.revokeObjectURL(url), [url]);

  function loaded() {
    const total = round(video.current?.duration ?? 0);
    setDuration(total);
    setRange([0, Math.min(3, total)]);
  }

  /** The handle that moved decides: the other follows so the length stays between 2 and 4 seconds and inside the clip. */
  function change(next: number[]) {
    if (duration === null) return;
    let [lo, hi] = [round(next[0]), round(next[1])];
    if (lo !== range[0]) {
      lo = Math.min(lo, Math.max(0, duration - MIN_SECONDS));
      hi = Math.min(Math.max(hi, lo + MIN_SECONDS), lo + MAX_SECONDS, duration);
    } else {
      hi = Math.max(hi, MIN_SECONDS);
      lo = Math.max(0, Math.min(Math.max(lo, hi - MAX_SECONDS), hi - MIN_SECONDS));
      hi = Math.min(hi, lo + MAX_SECONDS);
    }
    setRange([round(lo), round(hi)]);
    if (video.current) video.current.currentTime = lo;
  }

  function loop() {
    const element = video.current;
    if (element && element.currentTime >= range[1]) element.currentTime = range[0];
  }

  const tooShort = duration !== null && duration < MIN_SECONDS;
  return (
    <Modal
      open
      title="Chọn đoạn clip cho cảnh"
      onCancel={onCancel}
      footer={[
        <Button key="cancel" onClick={onCancel}>
          Bỏ
        </Button>,
        <Button
          key="cut"
          type="primary"
          data-testid="sansale-clip-cut"
          disabled={duration === null || tooShort}
          onClick={() => onCut(file, range[0], round(range[1] - range[0]))}
        >
          Cắt và dùng
        </Button>,
      ]}
    >
      <Flex vertical gap={12}>
        <Typography.Text type="secondary">{file.name}</Typography.Text>
        {
          <video
            ref={video}
            src={url}
            muted
            loop
            autoPlay
            playsInline
            controls={false}
            data-testid="sansale-clip-cutter-video"
            onLoadedMetadata={loaded}
            onTimeUpdate={loop}
            style={{ maxHeight: 300, maxWidth: "100%", borderRadius: 8, alignSelf: "center", background: "#000" }}
          />
        }
        {tooShort && (
          <Typography.Text type="danger">Clip ngắn hơn {MIN_SECONDS} giây, hãy chọn clip khác.</Typography.Text>
        )}
        {duration !== null && !tooShort && (
          <>
            <Slider
              range
              min={0}
              max={duration}
              step={0.1}
              value={range}
              onChange={change}
              tooltip={{ formatter: (value) => (value === undefined ? "" : text(value)) }}
              aria-label="Đoạn clip"
            />
            <Typography.Text data-testid="sansale-clip-range">
              Từ {text(range[0])} đến {text(range[1])} · dài {text(range[1] - range[0])} (chọn 2–4 giây)
            </Typography.Text>
          </>
        )}
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          Clip được cắt thành đoạn này, bỏ tiếng, rồi lặp lại trong cảnh tính năng.
        </Typography.Text>
      </Flex>
    </Modal>
  );
}

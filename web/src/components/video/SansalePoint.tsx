"use client";

import { Button, Flex, Typography } from "antd";
import type { SansalePoint as Point } from "@/lib/api";

/**
 * Where a scene's pointer line ends, set by clicking the picture (docs/decisions/2026-12-07-sansale-pointer.md). The
 * box is the picture itself, so the click is the same fraction of it the video reads.
 */
export default function SansalePoint({
  url,
  point,
  onChange,
}: {
  url: string;
  point?: Point | null;
  onChange: (point: Point | null) => void;
}) {
  const clamp = (value: number) => Math.round(Math.min(1, Math.max(0, value)) * 10000) / 10000;
  return (
    <Flex vertical gap={4} align="start" data-testid="sansale-point">
      <Typography.Text style={{ fontSize: 13 }}>Điểm chỉ: bấm vào bộ phận cần chỉ trên ảnh</Typography.Text>
      <button
        type="button"
        className="sansale-point"
        aria-label="Đặt điểm chỉ trên ảnh"
        onClick={(event) => {
          const box = event.currentTarget.getBoundingClientRect();
          // A click from the keyboard has no place: the middle of the picture, to be moved with the mouse.
          const placed = event.detail > 0;
          onChange({
            x: placed ? clamp((event.clientX - box.left) / box.width) : 0.5,
            y: placed ? clamp((event.clientY - box.top) / box.height) : 0.5,
          });
        }}
      >
        {/* eslint-disable-next-line @next/next/no-img-element -- behind the login, served by the api */}
        <img src={url} alt="" />
        {point && (
          <span data-testid="sansale-point-dot" style={{ left: `${point.x * 100}%`, top: `${point.y * 100}%` }} />
        )}
      </button>
      {point ? (
        <Button size="small" onClick={() => onChange(null)}>
          Bỏ điểm chỉ
        </Button>
      ) : null}
    </Flex>
  );
}

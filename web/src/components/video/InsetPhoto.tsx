"use client";

import type { HTMLAttributes } from "react";
import { CORNER_RADIUS, type InsetPlan } from "./preview/inset";
import { FRAME_HEIGHT, FRAME_WIDTH } from "./preview/layers";

const percent = (value: number, of: number) => `${(value / of) * 100}%`;

/**
 * A full-width inset photo on a frame, cut and placed as `plan` says (preview/inset.ts): the whole photo moved inside a
 * window, so a slider or a drag shows the result at once. Its parent is the frame, positioned.
 */
export default function InsetPhoto({
  url,
  photo,
  plan,
  style,
  ...rest
}: {
  url: string;
  /** The photo's own size. */
  photo: [number, number];
  plan: InsetPlan;
} & HTMLAttributes<HTMLDivElement>) {
  const [, from, , to] = plan.crop;
  const rounded = plan.width < FRAME_WIDTH;
  return (
    <div
      {...rest}
      style={{
        position: "absolute",
        overflow: "hidden",
        left: percent(plan.left, FRAME_WIDTH),
        top: percent(plan.top, FRAME_HEIGHT),
        width: percent(plan.width, FRAME_WIDTH),
        height: percent(plan.height, FRAME_HEIGHT),
        borderRadius: rounded ? `${percent(CORNER_RADIUS, plan.width)} / ${percent(CORNER_RADIUS, plan.height)}` : 0,
        ...style,
      }}
    >
      {/* eslint-disable-next-line @next/next/no-img-element -- the photo itself, served by the api */}
      <img
        src={url}
        alt=""
        draggable={false}
        style={{
          position: "absolute",
          left: 0,
          width: "100%",
          maxWidth: "none",
          height: percent(photo[1], to - from),
          top: percent(-from, to - from),
          pointerEvents: "none",
        }}
      />
    </div>
  );
}

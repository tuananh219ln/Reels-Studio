/**
 * Where a full-width "Ảnh chèn" goes, worked out on the page so it follows a slider or a drag before anything is saved.
 * The render core decides (worker/src/reels_render/inset.py, plan_inset): keep the two in step.
 */

import { FRAME_HEIGHT, FRAME_WIDTH } from "./layers";

export const GAP_MIN = 0;
export const GAP_MAX = 300;
export const WIDTH_MIN = 30;
export const WIDTH_MAX = 100;
export const MIN_ROOM = 320;
const MAX_CROP_RATIO = 0.2;
/** Its rounded corners while it is narrower than the frame (layers.HALF_RADIUS). */
export const CORNER_RADIUS = 36;

export type InsetFit = "auto_crop" | "no_crop";

export type InsetValues = {
  width_pct: number;
  gap_px: number;
  fit: InsetFit;
  /** Where the cut sits down the photo, 0 to 100; null: the middle. */
  crop_pct: number | null;
  /** Its top edge when placed by hand; null: under the text. */
  top: number | null;
};

export type InsetPlan = {
  left: number;
  top: number;
  width: number;
  height: number;
  case: "whole" | "cropped" | "shrunk";
  /** The part of the photo shown, in its own pixels: left, top, right, bottom. */
  crop: [number, number, number, number];
  /** The room it was fitted into: the frame "Chỉnh khung" drags. */
  boxHeight: number;
};

export function planInset([photoWidth, photoHeight]: [number, number], textBottom: number, values: InsetValues) {
  const { width_pct, gap_px, fit, crop_pct, top } = values;
  const room = top === null ? FRAME_HEIGHT - textBottom - 2 * gap_px : FRAME_HEIGHT - top - gap_px;
  const box = Math.max(room, MIN_ROOM);
  const wide = Math.round((FRAME_WIDTH * Math.min(Math.max(width_pct, WIDTH_MIN), WIDTH_MAX)) / 100);
  const full = (wide * photoHeight) / photoWidth;
  let crop: InsetPlan["crop"] = [0, 0, photoWidth, photoHeight];
  let width = wide;
  let height = box;
  let kind: InsetPlan["case"];
  if (Math.round(full) <= box) {
    kind = "whole";
    height = Math.max(1, Math.round(full));
  } else if (fit === "auto_crop" && (full - box) / full <= MAX_CROP_RATIO + 1e-9) {
    kind = "cropped";
    const used = Math.min(photoHeight, Math.round((photoWidth * box) / wide));
    const slide = crop_pct === null ? 0.5 : Math.min(Math.max(crop_pct, 0), 100) / 100;
    const start = Math.round((photoHeight - used) * slide);
    crop = [0, start, photoWidth, start + used];
  } else {
    kind = "shrunk";
    width = Math.max(1, Math.round((box * photoWidth) / photoHeight));
  }
  const at = top ?? textBottom + Math.floor((FRAME_HEIGHT - textBottom - height) / 2);
  const plan: InsetPlan = {
    left: Math.floor((FRAME_WIDTH - width) / 2),
    top: Math.min(Math.max(at, 0), FRAME_HEIGHT - height),
    width,
    height,
    case: kind,
    crop,
    boxHeight: box,
  };
  return plan;
}

"use client";

import { ExpandOutlined, ScissorOutlined, UndoOutlined } from "@ant-design/icons";
import { Button, Flex, InputNumber, Modal, Select, Slider, Typography } from "antd";
import { useRef, useState } from "react";
import { COLORS } from "@/app/theme";
import type { SceneLayer } from "@/lib/api";
import { GAP_MAX, GAP_MIN, WIDTH_MAX, WIDTH_MIN, planInset, type InsetPlan, type InsetValues } from "./preview/inset";
import { FRAME_HEIGHT } from "./preview/layers";

const FITS = [
  { value: "auto_crop", label: "Tự động (cắt theo vùng trống)" },
  { value: "no_crop", label: "Không cắt" },
];

/** A laid-out inset's values, with what is being moved but not saved yet. */
export function insetValues(layer: SceneLayer, moving: Partial<InsetValues> = {}): InsetValues | null {
  const inset = layer.inset;
  if (!inset) return null;
  return {
    width_pct: inset.width_pct,
    gap_px: inset.gap_px,
    fit: inset.fit,
    crop_pct: layer.inset_crop_pct ?? null,
    top: layer.inset_layout === "manual" ? (layer.inset_top_px ?? null) : null,
    ...moving,
  };
}

/** Where a laid-out inset goes with those values; null while its photo is not there. */
export function insetPlanOf(layer: SceneLayer, moving: Partial<InsetValues> = {}): InsetPlan | null {
  const values = insetValues(layer, moving);
  return values && layer.inset?.photo ? planInset(layer.inset.photo, layer.inset.text_bottom, values) : null;
}

/**
 * The controls of a full-width "Ảnh chèn": "Cỡ ảnh" (with "Full ngang"), "Khung ảnh", "Vị trí cắt" and "Chỉnh khung"
 * while the photo is really cut, and "Lề trên/dưới", or "Mép trên" once it was placed by hand. A slider reports each
 * value while it moves (`onMoving`) and saves it once let go (`onSave`).
 */
export default function InsetControls({
  layer,
  disabled,
  onMoving,
  onSave,
}: {
  layer: SceneLayer;
  disabled: boolean;
  onMoving?: (values: Partial<InsetValues>) => void;
  /** Saves the layer's fields; `label` names the change for "Hoàn tác". A promise settles once the saved video shows. */
  onSave: (label: string, body: Record<string, unknown>) => unknown;
}) {
  const [moving, setMoving] = useState<Partial<InsetValues>>({});
  const [cropping, setCropping] = useState(false);
  const values = insetValues(layer, moving);
  if (!values || !layer.inset) return null;
  const plan = insetPlanOf(layer, moving);
  const manual = layer.inset_layout === "manual";

  function preview(next: Partial<InsetValues>) {
    setMoving(next);
    onMoving?.(next);
  }

  /** What was being moved is kept on screen until the save settles, so it does not jump back meanwhile. */
  function save(label: string, body: Record<string, unknown>) {
    void Promise.resolve(onSave(label, body)).finally(() => preview({}));
  }

  return (
    <Flex vertical gap={10} data-testid="inset-controls">
      <div>
        <Flex align="center" justify="space-between" gap={8} wrap>
          <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="inset-size">
            Cỡ ảnh: {values.width_pct}%{values.width_pct === WIDTH_MAX ? " (full ngang)" : ""}
          </Typography.Text>
          <Button
            size="small"
            icon={<ExpandOutlined />}
            disabled={disabled || values.width_pct === WIDTH_MAX}
            onClick={() => save("đổi cỡ ảnh chèn", { inset_width_pct: WIDTH_MAX })}
          >
            Full ngang
          </Button>
        </Flex>
        <Slider
          ariaLabelForHandle="Cỡ ảnh"
          min={WIDTH_MIN}
          max={WIDTH_MAX}
          value={values.width_pct}
          disabled={disabled}
          tooltip={{ formatter: (value) => `${value}%` }}
          style={{ margin: "4px 6px" }}
          onChange={(width_pct) => preview({ width_pct })}
          onChangeComplete={(width_pct) => save("đổi cỡ ảnh chèn", { inset_width_pct: width_pct })}
        />
      </div>
      <Flex align="center" gap={8} wrap>
        <Typography.Text style={{ fontSize: 12 }}>Khung ảnh</Typography.Text>
        <Select
          aria-label="Khung ảnh chèn"
          size="small"
          style={{ flex: "1 1 180px", minWidth: 0 }}
          value={values.fit}
          options={FITS}
          disabled={disabled}
          onChange={(fit) => save("đổi khung ảnh chèn", { inset_fit: fit })}
        />
      </Flex>
      {plan?.case === "cropped" && (
        <div data-testid="inset-crop">
          <Flex align="center" justify="space-between" gap={8} wrap>
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              Vị trí cắt
            </Typography.Text>
            <Button size="small" icon={<ScissorOutlined />} disabled={disabled} onClick={() => setCropping(true)}>
              Chỉnh khung
            </Button>
          </Flex>
          <Slider
            ariaLabelForHandle="Vị trí cắt"
            min={0}
            max={100}
            marks={{ 0: "Trên", 100: "Dưới" }}
            included={false}
            value={values.crop_pct ?? 50}
            disabled={disabled}
            tooltip={{ formatter: (value) => `${value}%` }}
            style={{ margin: "4px 14px 22px" }}
            onChange={(crop_pct) => preview({ crop_pct })}
            onChangeComplete={(crop_pct) => save("đổi chỗ cắt ảnh chèn", { inset_crop_pct: crop_pct })}
          />
        </div>
      )}
      <Flex align="center" gap={8} wrap>
        <Typography.Text style={{ fontSize: 12 }}>{manual ? "Mép trên" : "Lề trên/dưới"}</Typography.Text>
        {manual ? (
          <>
            <PixelInput
              label="Mép trên của ảnh chèn"
              value={layer.inset_top_px ?? 0}
              max={FRAME_HEIGHT - 1}
              disabled={disabled}
              onSave={(top) => save("di chuyển ảnh chèn", { inset_top_px: top })}
            />
            <Button
              size="small"
              icon={<UndoOutlined />}
              disabled={disabled}
              onClick={() => save("đưa ảnh chèn về vị trí gốc", { inset_layout: "auto", inset_top_px: null })}
            >
              Vị trí gốc
            </Button>
          </>
        ) : (
          <PixelInput
            label="Lề trên/dưới của ảnh chèn"
            value={values.gap_px}
            max={GAP_MAX}
            disabled={disabled}
            onSave={(gap) => save("đổi lề ảnh chèn", { inset_gap_px: gap })}
          />
        )}
      </Flex>
      <Typography.Text type="secondary" style={{ fontSize: 12 }}>
        {manual
          ? "Đang đặt tay: đổi chữ không làm ảnh nhảy. “Vị trí gốc” để ảnh tự căn dưới chữ."
          : "Tự căn dưới chữ của cảnh, lề trên bằng lề dưới."}
      </Typography.Text>
      {cropping && plan && layer.inset.photo && layer.inset.photo_url && (
        <CropModal
          url={layer.inset.photo_url}
          photo={layer.inset.photo}
          plan={plan}
          onClose={() => setCropping(false)}
          onSave={(crop_pct) => {
            setCropping(false);
            save("đổi chỗ cắt ảnh chèn", { inset_crop_pct: crop_pct });
          }}
        />
      )}
    </Flex>
  );
}

/** A number of frame pixels, saved when the box is left or Enter pressed. */
function PixelInput({
  label,
  value,
  max,
  disabled,
  onSave,
}: {
  label: string;
  value: number;
  max: number;
  disabled: boolean;
  onSave: (value: number) => void;
}) {
  const [typed, setTyped] = useState<number | null>(null);
  function commit() {
    if (typed !== null && typed !== value) onSave(typed);
    setTyped(null);
  }
  return (
    <InputNumber
      aria-label={label}
      size="small"
      min={GAP_MIN}
      max={max}
      precision={0}
      step={10}
      value={typed ?? value}
      disabled={disabled}
      suffix="px"
      style={{ width: 110 }}
      onChange={setTyped}
      onBlur={commit}
      onPressEnter={commit}
    />
  );
}

const SHOWN_WIDTH = 270;
const KEY_STEP = 5; // percent an arrow key slides the cut

/** "Chỉnh khung": the whole photo with the part that shows, as wide as the photo and as tall as its room, dragged only
 * up and down. */
function CropModal({
  url,
  photo: [photoWidth, photoHeight],
  plan,
  onClose,
  onSave,
}: {
  url: string;
  photo: [number, number];
  plan: InsetPlan;
  onClose: () => void;
  onSave: (percent: number) => void;
}) {
  const used = plan.crop[3] - plan.crop[1];
  const free = Math.max(1, photoHeight - used);
  const [at, setAt] = useState((plan.crop[1] / free) * 100);
  const drag = useRef<{ pointer: number; at: number } | null>(null);
  const scale = SHOWN_WIDTH / photoWidth;
  const keep = (value: number) => Math.min(Math.max(value, 0), 100);
  const top = (at / 100) * free * scale;
  return (
    <Modal
      open
      title="Chỉnh khung ảnh chèn"
      okText="Lưu"
      cancelText="Huỷ"
      width={360}
      centered
      mask={{ closable: false }}
      onCancel={onClose}
      onOk={() => onSave(Math.round(at * 10) / 10)}
      destroyOnHidden
    >
      <Flex vertical gap={8} align="center" data-testid="inset-crop-modal">
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          Kéo khung lên hoặc xuống (hoặc dùng phím mũi tên) để chọn phần ảnh giữ lại.
        </Typography.Text>
        <div style={{ position: "relative", width: SHOWN_WIDTH, height: photoHeight * scale, overflow: "hidden" }}>
          {/* eslint-disable-next-line @next/next/no-img-element -- the photo itself, served by the api */}
          <img src={url} alt="" draggable={false} style={{ width: "100%", display: "block" }} />
          <div
            role="slider"
            tabIndex={0}
            aria-label="Khung cắt"
            aria-orientation="vertical"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(at)}
            onPointerDown={(event) => {
              event.currentTarget.setPointerCapture(event.pointerId);
              drag.current = { pointer: event.clientY, at };
            }}
            onPointerMove={(event) => {
              const from = drag.current;
              if (from) setAt(keep(from.at + ((event.clientY - from.pointer) / (free * scale)) * 100));
            }}
            onPointerUp={() => (drag.current = null)}
            onKeyDown={(event) => {
              const step = { ArrowUp: -1, ArrowDown: 1 }[event.key];
              if (step) {
                event.preventDefault();
                setAt(keep(at + step * KEY_STEP));
              }
            }}
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              top,
              height: used * scale,
              cursor: "ns-resize",
              touchAction: "none",
              outline: `2px dashed ${COLORS.primary}`,
              outlineOffset: -2,
              // Everything outside the frame darkened.
              boxShadow: "0 0 0 2000px rgba(0, 0, 0, 0.55)",
            }}
          />
        </div>
      </Flex>
    </Modal>
  );
}

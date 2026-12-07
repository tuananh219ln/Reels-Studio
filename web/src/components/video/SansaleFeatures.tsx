"use client";

import { ArrowDownOutlined, ArrowUpOutlined, DeleteOutlined, PlusOutlined } from "@ant-design/icons";
import { Button, Flex, Input, Select, Typography } from "antd";
import { useRef, useState, type PointerEvent } from "react";
import type { SansaleEpisode, SansaleFeature, SansaleFocus } from "@/lib/api";

const TOUCH = { minHeight: 44 } as const;
const MAX_FEATURES = 3;
const MAX_TAGS = 3;
const LABEL_MAX = 16;
/** A box smaller than this on either side is a stray click, not a region. */
const MIN_BOX = 0.05;
const STYLES = [
  { value: "zoom", label: "Zoom vào vùng nhấn" },
  { value: "callout", label: "Callout (đường chỉ)" },
  { value: "split", label: "Chia đôi màn" },
];
const ICONS = [
  { value: "none", label: "Không có" },
  { value: "wifi", label: "Wi-Fi" },
  { value: "ram", label: "RAM" },
  { value: "vrm", label: "VRM" },
  { value: "m2", label: "M.2" },
  { value: "pcie", label: "PCIe" },
  { value: "fan", label: "Quạt" },
  { value: "size", label: "Kích thước" },
  { value: "power", label: "Nguồn" },
];

/** Drag on the product's picture to draw the region a feature scene looks at. */
function FocusBox({
  photo,
  focus,
  number,
  onChange,
}: {
  photo: number;
  focus: SansaleFocus | null;
  number: number;
  onChange: (focus: SansaleFocus | null) => void;
}) {
  const [draft, setDraft] = useState<SansaleFocus | null>(null);
  const start = useRef<{ x: number; y: number } | null>(null);
  function point(event: PointerEvent<HTMLDivElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const unit = (value: number) => Math.min(1, Math.max(0, value));
    return { x: unit((event.clientX - box.left) / box.width), y: unit((event.clientY - box.top) / box.height) };
  }
  function boxTo(event: PointerEvent<HTMLDivElement>): SansaleFocus {
    const from = start.current!;
    const to = point(event);
    const round = (value: number) => Math.round(value * 1000) / 1000;
    return {
      x: round(Math.min(from.x, to.x)),
      y: round(Math.min(from.y, to.y)),
      w: round(Math.abs(to.x - from.x)),
      h: round(Math.abs(to.y - from.y)),
    };
  }
  const shown = draft ?? focus;
  return (
    <Flex vertical gap={4} align="flex-start">
      <Typography.Text style={{ fontSize: 13 }}>Vùng nhấn · kéo trên ảnh để chọn</Typography.Text>
      <div
        data-testid={`sansale-focus-${number}`}
        style={{ position: "relative", maxWidth: 240, touchAction: "none", cursor: "crosshair", userSelect: "none" }}
        onPointerDown={(event) => {
          event.currentTarget.setPointerCapture(event.pointerId);
          start.current = point(event);
        }}
        onPointerMove={(event) => {
          if (start.current) setDraft(boxTo(event));
        }}
        onPointerUp={(event) => {
          if (!start.current) return;
          const next = boxTo(event);
          start.current = null;
          setDraft(null);
          if (next.w >= MIN_BOX && next.h >= MIN_BOX) onChange(next);
        }}
      >
        {/* The app's own copy of the product picture; next/image would add a second, resizing copy. */}
        {/* eslint-disable-next-line @next/next/no-img-element -- behind the login, served by the api */}
        <img
          src={`/api/affiliate-products/${photo}/image/large`}
          alt={`Ảnh sản phẩm để chọn vùng nhấn của tính năng ${number}`}
          draggable={false}
          style={{ display: "block", width: "100%" }}
        />
        {shown && (
          <div
            style={{
              position: "absolute",
              left: `${shown.x * 100}%`,
              top: `${shown.y * 100}%`,
              width: `${shown.w * 100}%`,
              height: `${shown.h * 100}%`,
              border: "2px solid #fa541c",
              boxShadow: "0 0 0 999px rgb(0 0 0 / 35%)",
              pointerEvents: "none",
            }}
          />
        )}
      </div>
      {focus && (
        <Button size="small" onClick={() => onChange(null)}>
          Bỏ vùng nhấn
        </Button>
      )}
    </Flex>
  );
}

/** The "Tính năng" and "Hợp với ai" scenes of a Build PC episode, saved through the page's own save (the same one
 * `update_sansale_features` uses: docs/decisions/2026-12-06-sansale-features.md). */
export default function SansaleFeatures({
  episode,
  onChange,
}: {
  episode: SansaleEpisode;
  onChange: (patch: Partial<SansaleEpisode>) => void;
}) {
  const features = episode.features ?? [];
  const fit = episode.fit ?? { tags: [], note: "", caption: "" };

  function editFeature(index: number, patch: Partial<SansaleFeature>) {
    onChange({ features: features.map((item, at) => (at === index ? { ...item, ...patch } : item)) });
  }
  /** Reorder or delete: the spoken text typed for a scene (f1…f3) goes with its feature, not with its number. */
  function arrange(order: number[]) {
    const patch: Partial<SansaleEpisode> = { features: order.map((at) => features[at]) };
    const lines = episode.voice?.lines ?? {};
    if (["f1", "f2", "f3"].some((key) => lines[key])) {
      const moved = { ...lines };
      for (let at = 0; at < MAX_FEATURES; at += 1) {
        moved[`f${at + 1}`] = at < order.length ? (lines[`f${order[at] + 1}`] ?? "") : "";
      }
      patch.voice = { on: episode.voice?.on ?? false, lines: moved };
    }
    onChange(patch);
  }
  function swap(index: number, other: number) {
    const order = features.map((_, at) => at);
    [order[index], order[other]] = [order[other], order[index]];
    arrange(order);
  }
  const editFit = (patch: Partial<typeof fit>) => onChange({ fit: { ...fit, ...patch } });

  return (
    <>
      <Flex vertical gap={8} className="panel-card" data-testid="sansale-features">
        <Flex justify="space-between" align="center" gap={8} wrap>
          <Typography.Text strong>
            Tính năng ({features.length}/{MAX_FEATURES})
          </Typography.Text>
          {features.length > 0 && (
            <Select
              aria-label="Kiểu cảnh tính năng"
              value={episode.variants.features ?? "zoom"}
              options={STYLES}
              onChange={(style) => onChange({ variants: { ...episode.variants, features: style } })}
              style={{ ...TOUCH, minWidth: 200 }}
            />
          )}
        </Flex>
        {features.map((feature, index) => {
          const number = index + 1;
          const id = `sansale-feature-${number}`;
          return (
            <Flex
              key={number}
              vertical
              gap={8}
              style={{ borderTop: "1px solid #f0f0f0", paddingTop: 8 }}
              data-testid={id}
            >
              <Flex justify="space-between" align="center">
                <Typography.Text strong style={{ fontSize: 13 }}>
                  Cảnh tính năng {number}
                </Typography.Text>
                <Flex gap={4}>
                  <Button
                    icon={<ArrowUpOutlined />}
                    aria-label={`Đưa tính năng ${number} lên`}
                    disabled={index === 0}
                    onClick={() => swap(index, index - 1)}
                  />
                  <Button
                    icon={<ArrowDownOutlined />}
                    aria-label={`Đưa tính năng ${number} xuống`}
                    disabled={index === features.length - 1}
                    onClick={() => swap(index, index + 1)}
                  />
                  <Button
                    danger
                    icon={<DeleteOutlined />}
                    aria-label={`Xoá tính năng ${number}`}
                    onClick={() => arrange(features.map((_, at) => at).filter((at) => at !== index))}
                  />
                </Flex>
              </Flex>
              <Flex gap={8} wrap align="end">
                <Flex vertical gap={4} style={{ flex: "1 1 160px" }}>
                  <label htmlFor={`${id}-label`} style={{ fontSize: 13 }}>
                    Chữ lớn
                  </label>
                  <Input
                    id={`${id}-label`}
                    value={feature.label}
                    maxLength={LABEL_MAX}
                    showCount
                    onChange={(event) => editFeature(index, { label: event.target.value })}
                    style={TOUCH}
                  />
                </Flex>
                <Flex vertical gap={4} style={{ flex: "1 1 160px" }}>
                  <label htmlFor={`${id}-sub`} style={{ fontSize: 13 }}>
                    Dòng phụ (tối đa 4 từ)
                  </label>
                  <Input
                    id={`${id}-sub`}
                    value={feature.sub}
                    maxLength={40}
                    onChange={(event) => editFeature(index, { sub: event.target.value })}
                    style={TOUCH}
                  />
                </Flex>
                <Flex vertical gap={4} style={{ flex: "0 1 140px" }}>
                  <label htmlFor={`${id}-icon`} style={{ fontSize: 13 }}>
                    Biểu tượng
                  </label>
                  <Select
                    id={`${id}-icon`}
                    value={feature.icon}
                    options={ICONS}
                    onChange={(icon) => editFeature(index, { icon })}
                    style={TOUCH}
                  />
                </Flex>
              </Flex>
              <Flex vertical gap={4}>
                <label htmlFor={`${id}-caption`} style={{ fontSize: 13 }}>
                  Phụ đề (tối đa 20 từ)
                </label>
                <Input.TextArea
                  id={`${id}-caption`}
                  value={feature.caption}
                  maxLength={160}
                  autoSize={{ minRows: 1 }}
                  onPressEnter={(event) => event.preventDefault()}
                  onChange={(event) => editFeature(index, { caption: event.target.value })}
                  style={TOUCH}
                />
              </Flex>
              {episode.photo ? (
                <FocusBox
                  photo={episode.photo}
                  focus={feature.focus}
                  number={number}
                  onChange={(focus) => editFeature(index, { focus })}
                />
              ) : (
                <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                  Tập này chưa dùng ảnh sản phẩm nên chưa chọn được vùng nhấn.
                </Typography.Text>
              )}
            </Flex>
          );
        })}
        <Button
          icon={<PlusOutlined />}
          disabled={features.length >= MAX_FEATURES}
          onClick={() =>
            onChange({ features: [...features, { label: "", sub: "", caption: "", focus: null, icon: "none" }] })
          }
          style={TOUCH}
          data-testid="sansale-add-feature"
        >
          Thêm tính năng
        </Button>
      </Flex>

      <Flex vertical gap={8} className="panel-card" data-testid="sansale-fit">
        <Typography.Text strong>Hợp với ai</Typography.Text>
        <Flex vertical gap={4}>
          <label htmlFor="sansale-fit-tags" style={{ fontSize: 13 }}>
            Chip (tối đa {MAX_TAGS}, mỗi chip {LABEL_MAX} ký tự; gõ rồi Enter)
          </label>
          <Select
            id="sansale-fit-tags"
            mode="tags"
            open={false}
            suffixIcon={null}
            maxCount={MAX_TAGS}
            value={fit.tags}
            onChange={(tags: string[]) => editFit({ tags: tags.map((tag) => tag.slice(0, LABEL_MAX)) })}
            style={TOUCH}
          />
          {fit.tags.length === 0 && (
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              Chưa có chip thì video không có cảnh này, lưu ý và phụ đề cũng không được lưu.
            </Typography.Text>
          )}
        </Flex>
        <Flex vertical gap={4}>
          <label htmlFor="sansale-fit-note" style={{ fontSize: 13 }}>
            Dòng lưu ý
          </label>
          <Input
            id="sansale-fit-note"
            value={fit.note}
            maxLength={40}
            onChange={(event) => editFit({ note: event.target.value })}
            style={TOUCH}
          />
        </Flex>
        <Flex vertical gap={4}>
          <label htmlFor="sansale-fit-caption" style={{ fontSize: 13 }}>
            Phụ đề (tối đa 20 từ)
          </label>
          <Input.TextArea
            id="sansale-fit-caption"
            value={fit.caption}
            maxLength={160}
            autoSize={{ minRows: 1 }}
            onPressEnter={(event) => event.preventDefault()}
            onChange={(event) => editFit({ caption: event.target.value })}
            style={TOUCH}
          />
        </Flex>
      </Flex>
    </>
  );
}

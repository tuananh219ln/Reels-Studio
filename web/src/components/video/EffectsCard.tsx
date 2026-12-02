"use client";

import { DeleteOutlined, InfoCircleOutlined } from "@ant-design/icons";
import { App, Button, Flex, Input, Popconfirm, Popover, Segmented, Select, Switch, Tooltip, Typography } from "antd";
import { useCallback, useEffect, useState } from "react";
import { COLORS } from "@/app/theme";
import { api, errorMessage, type ColorLook, type EffectPreset, type GrainLevel, type VideoOptions } from "@/lib/api";

type Effects = Pick<VideoOptions, "color_look" | "auto_brightness" | "normalize_scenes" | "grain" | "vignette">;

const URL = "/settings/effect-presets";

// Same names as the api (reels_render.grade.COLOR_LOOKS); a look is a preset, never a slider.
const LOOKS: { value: ColorLook; label: string; hint: string }[] = [
  { value: "none", label: "Không", hint: "Giữ màu gốc của ảnh và clip." },
  {
    value: "product_true",
    label: "Chuẩn màu SP",
    hint: "Video bán hàng, cần màu vải đúng. Khuyên dùng cho Affiliate.",
  },
  { value: "lookbook_warm", label: "Lookbook ấm", hint: "Áo dài, đồ truyền thống, phố cổ." },
  { value: "editorial_clean", label: "Editorial trong", hint: "Đồ công sở, váy sáng màu." },
  {
    value: "vintage_film",
    label: "Vintage film",
    hint: "Nội dung cảm xúc, hoài cổ. Không khuyên dùng cho clip chốt đơn vì lệch màu sản phẩm.",
  },
];
const GRAINS: { value: GrainLevel; label: string }[] = [
  { value: "off", label: "Tắt" },
  { value: "light", label: "Nhẹ" },
  { value: "medium", label: "Vừa" },
  { value: "strong", label: "Rõ" },
];
const KEYS = ["color_look", "auto_brightness", "normalize_scenes", "grain", "vignette"] as const;

/** The values a video copies from a team style; later edits to either leave the other alone. */
export function presetEffects(preset: EffectPreset): Effects {
  return Object.fromEntries(KEYS.map((key) => [key, preset[key]])) as Effects;
}

/** The panel's closed-state line: what is on, or "Không". */
export function effectsSummary(values: Effects): string {
  const parts = [
    values.color_look !== "none" ? LOOKS.find((look) => look.value === values.color_look)?.label : null,
    values.auto_brightness ? "Tự cân sáng" : null,
    values.normalize_scenes ? "Làm đều sáng" : null,
    values.grain !== "off" ? `Hạt ${GRAINS.find((grain) => grain.value === values.grain)?.label.toLowerCase()}` : null,
    values.vignette ? "Viền tối" : null,
  ].filter(Boolean);
  return parts.length ? parts.join(", ") : "Không";
}

function Hint({ text }: { text: string }) {
  return (
    <Tooltip title={text}>
      <InfoCircleOutlined aria-label={text} style={{ fontSize: 12, color: COLORS.textSecondary }} />
    </Tooltip>
  );
}

/**
 * "Hiệu ứng" of the video's "Thiết lập" tab: a colour look, an automatic brightness fix, film grain and a vignette,
 * all drawn on the pictures before the text goes on. A look turns "Tự cân sáng" on with it ("Không" turns it off);
 * the member can still switch it either way. A team style fills every field in at once.
 */
export default function EffectsCard({
  values,
  disabled,
  onChange,
}: {
  values: Effects;
  disabled?: boolean;
  onChange: (changes: Partial<Effects>) => void;
}) {
  const { message } = App.useApp();
  const [presets, setPresets] = useState<EffectPreset[] | null>(null);
  const [naming, setNaming] = useState(false);
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);

  const reload = useCallback(() => {
    api<EffectPreset[]>(URL)
      .then(setPresets)
      .catch((err) => message.error(errorMessage(err)));
  }, [message]);
  useEffect(reload, [reload]);

  const chosen = presets?.find((preset) => KEYS.every((key) => preset[key] === values[key]));

  async function saveAsPreset() {
    setSaving(true);
    try {
      await api<EffectPreset>(URL, "POST", { name: name.trim(), ...presetBody(values) });
      setNaming(false);
      setName("");
      reload();
      message.success("Đã lưu kiểu hiệu ứng của đội");
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function removePreset(preset: EffectPreset) {
    try {
      await api(`${URL}/${preset.id}`, "DELETE");
      reload();
    } catch (err) {
      message.error(errorMessage(err));
    }
  }

  return (
    <Flex vertical gap={12} data-testid="effects-settings">
      <Flex vertical gap={4}>
        <Flex gap={4} align="center">
          <Typography.Text type="secondary">Mẫu màu</Typography.Text>
          <Hint text={LOOKS.find((look) => look.value === values.color_look)?.hint ?? ""} />
        </Flex>
        <Segmented
          aria-label="Mẫu màu"
          className="segmented-wrap"
          value={values.color_look}
          disabled={disabled}
          options={LOOKS.map(({ value, label }) => ({ value, label }))}
          onChange={(color_look) => onChange({ color_look, auto_brightness: color_look !== "none" })}
        />
      </Flex>
      <Flex gap={8} align="center">
        <Switch
          aria-label="Tự cân sáng"
          checked={values.auto_brightness}
          disabled={disabled}
          onChange={(auto_brightness) => onChange({ auto_brightness })}
        />
        <Typography.Text>Tự cân sáng</Typography.Text>
        <Hint text="Đưa video tối hoặc sáng về cùng một độ sáng chuẩn." />
      </Flex>
      <Flex gap={8} align="center">
        <Switch
          aria-label="Làm đều sáng giữa các cảnh"
          checked={values.normalize_scenes}
          disabled={disabled}
          onChange={(normalize_scenes) => onChange({ normalize_scenes })}
        />
        <Typography.Text>Làm đều sáng giữa các cảnh</Typography.Text>
        <Hint text="Dùng khi video ghép nhiều cảnh sáng tối khác nhau." />
      </Flex>
      <Flex vertical gap={4}>
        <Typography.Text type="secondary">Hạt phim</Typography.Text>
        <Segmented
          aria-label="Hạt phim"
          value={values.grain}
          disabled={disabled}
          options={GRAINS}
          onChange={(grain) => onChange({ grain })}
        />
      </Flex>
      <Flex gap={8} align="center">
        <Switch
          aria-label="Viền tối nhẹ"
          checked={values.vignette}
          disabled={disabled}
          onChange={(vignette) => onChange({ vignette })}
        />
        <Typography.Text>Viền tối nhẹ (vignette)</Typography.Text>
      </Flex>
      <Flex vertical gap={6}>
        <Typography.Text type="secondary">Kiểu của đội</Typography.Text>
        <Flex gap={8} wrap align="center">
          <Select
            aria-label="Kiểu hiệu ứng của đội"
            placeholder={presets?.length === 0 ? "Chưa có kiểu nào" : "Chọn một kiểu"}
            style={{ minWidth: 200 }}
            disabled={disabled || !presets?.length}
            value={chosen?.id ?? null}
            options={(presets ?? []).map((preset) => ({ value: preset.id, label: preset.name }))}
            onChange={(id) => {
              const preset = presets?.find((item) => item.id === id);
              if (preset) onChange(presetEffects(preset));
            }}
            optionRender={(option) => {
              const preset = presets?.find((item) => item.id === option.value);
              return (
                <Flex justify="space-between" align="center" gap={8}>
                  <span>{option.label}</span>
                  {preset && (
                    <Popconfirm
                      title={`Xoá kiểu “${preset.name}”?`}
                      description="Video đã dùng kiểu này vẫn giữ nguyên hiệu ứng."
                      okText="Xoá"
                      cancelText="Giữ"
                      onConfirm={() => void removePreset(preset)}
                    >
                      <Button
                        size="small"
                        type="text"
                        icon={<DeleteOutlined />}
                        aria-label={`Xoá kiểu ${preset.name}`}
                        onClick={(event) => event.stopPropagation()}
                      />
                    </Popconfirm>
                  )}
                </Flex>
              );
            }}
          />
          <Popover
            open={naming}
            onOpenChange={setNaming}
            trigger="click"
            title="Tên kiểu hiệu ứng"
            content={
              <Flex gap={8}>
                <Input
                  autoFocus
                  value={name}
                  maxLength={40}
                  placeholder="Ví dụ: Áo dài – Hồ Gươm"
                  onChange={(event) => setName(event.target.value)}
                  onPressEnter={() => name.trim() && void saveAsPreset()}
                />
                <Button type="primary" loading={saving} disabled={!name.trim()} onClick={() => void saveAsPreset()}>
                  Lưu
                </Button>
              </Flex>
            }
          >
            <Button disabled={disabled}>Lưu thành kiểu của đội</Button>
          </Popover>
        </Flex>
      </Flex>
    </Flex>
  );
}

const presetBody = (values: Effects): Effects => presetEffects(values as EffectPreset);

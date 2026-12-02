"use client";

import { DeleteOutlined, PlusOutlined, VideoCameraOutlined } from "@ant-design/icons";
import { App, Button, Card, Flex, Input, InputNumber, Segmented, Spin, Typography } from "antd";
import { useState } from "react";
import { COLORS } from "@/app/theme";
import { api, errorMessage, type UploadText, type VideoDetail } from "@/lib/api";
import { useEditor } from "./AutoSaveField";
import MusicCard from "./MusicCard";
import UploadEffects from "./UploadEffects";
import UploadTextSettings from "./UploadTextSettings";
import type { TextPreviews } from "./useTextPreviews";

const MAX_TEXTS = 10;
const MAX_SECONDS = 90;
// A new text leaves by itself after this long.
const NEW_TEXT_SECONDS = 3;

const POSITIONS: { value: UploadText["position"]; label: string }[] = [
  { value: "top", label: "Trên" },
  { value: "middle", label: "Giữa" },
  { value: "bottom", label: "Dưới" },
];

const tenth = (value: number) => Math.round(value * 10) / 10;
/** The second a text shown for `seconds` from `start` leaves at; null: it stays to the end. */
const endAfter = (start: number, seconds: number | null) =>
  seconds === null ? null : Math.min(MAX_SECONDS, tenth(start + seconds));
const lasting = (text: UploadText) => (text.end === null ? null : tenth(text.end - text.start));

/** All a finished MP4 can have added: words over the picture, their look, background music and "Hiệu ứng", put on the file by
 * "Xuất video". The words are kept on the page until then; the look and the music save as they are chosen. */
export default function UploadEdit({
  video,
  texts,
  unsaved,
  previews,
  onChange,
  onFocusText,
  onExport,
}: {
  video: VideoDetail;
  texts: UploadText[];
  /** The words differ from the saved ones. */
  unsaved: boolean;
  previews: TextPreviews;
  /** Null: back to the saved words. */
  onChange: (texts: UploadText[] | null) => void;
  /** A text is being edited: the player goes to where it shows. */
  onFocusText: (start: number) => void;
  onExport: () => Promise<void>;
}) {
  const { message } = App.useApp();
  const editor = useEditor();
  const [busy, setBusy] = useState(false);
  const exporting = video.active_job?.kind === "render";
  const frozen = editor.locked || busy;
  const pending = unsaved || video.mp4_outdated;

  function change(index: number, next: UploadText) {
    onChange(texts.map((one, at) => (at === index ? next : one)));
  }

  async function exportVideo() {
    setBusy(true);
    try {
      if (unsaved) {
        const kept = texts.filter((one) => one.text.trim());
        editor.onSaved(await api<VideoDetail>(`/videos/${video.id}/mp4-texts`, "PUT", { texts: kept }));
      }
      onChange(null);
      await onExport();
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Flex vertical gap={16} style={{ flex: "1 1 320px", minWidth: 0 }} data-testid="upload-edit">
      <Card size="small" title="Chữ trên video">
        <Flex vertical gap={12} align="stretch">
          {texts.map((one, index) => (
            <Flex
              vertical
              gap={6}
              key={index}
              data-testid="upload-text"
              onFocus={(event) => {
                // Only on coming into the row, not on moving between its fields.
                if (!event.currentTarget.contains(event.relatedTarget)) onFocusText(one.start);
              }}
            >
              <Input.TextArea
                aria-label={`Chữ ${index + 1}`}
                autoSize={{ minRows: 1, maxRows: 4 }}
                maxLength={200}
                placeholder="Ví dụ: Giá chỉ *99k*"
                value={one.text}
                disabled={frozen}
                onChange={(event) => change(index, { ...one, text: event.target.value })}
              />
              {previews[one.text]?.error && (
                <Typography.Text type="danger" style={{ fontSize: 12 }}>
                  {previews[one.text].error}
                </Typography.Text>
              )}
              <Flex wrap gap={8} align="center">
                <Segmented
                  aria-label={`Vị trí chữ ${index + 1}`}
                  options={
                    one.x === undefined ? POSITIONS : [...POSITIONS, { value: "dragged" as const, label: "Đã kéo" }]
                  }
                  value={one.x === undefined ? one.position : "dragged"}
                  disabled={frozen}
                  onChange={(position) => {
                    if (position === "dragged") return;
                    // A place picked here takes over from where the box was dragged.
                    change(index, {
                      text: one.text,
                      start: one.start,
                      end: one.end,
                      position: position as UploadText["position"],
                    });
                  }}
                />
                <InputNumber
                  aria-label={`Chữ ${index + 1} hiện từ giây`}
                  prefix="Từ giây"
                  min={0}
                  max={MAX_SECONDS}
                  step={0.5}
                  value={one.start}
                  disabled={frozen}
                  style={{ width: 140 }}
                  onChange={(value) => {
                    const start = value ?? 0;
                    change(index, { ...one, start, end: endAfter(start, lasting(one)) });
                    onFocusText(start);
                  }}
                />
                <InputNumber
                  aria-label={`Chữ ${index + 1} tự tắt sau`}
                  prefix="Tắt sau"
                  suffix="s"
                  placeholder="không"
                  min={0.5}
                  max={MAX_SECONDS}
                  step={0.5}
                  value={lasting(one)}
                  disabled={frozen}
                  style={{ width: 150 }}
                  onChange={(seconds) => change(index, { ...one, end: endAfter(one.start, seconds) })}
                />
                <Button
                  type="text"
                  danger
                  icon={<DeleteOutlined />}
                  aria-label={`Bỏ chữ ${index + 1}`}
                  disabled={frozen}
                  onClick={() => onChange(texts.filter((_, at) => at !== index))}
                />
              </Flex>
            </Flex>
          ))}
          <Button
            icon={<PlusOutlined />}
            disabled={frozen || texts.length >= MAX_TEXTS}
            style={{ alignSelf: "flex-start" }}
            onClick={() => onChange([...texts, { text: "", position: "top", start: 0, end: NEW_TEXT_SECONDS }])}
          >
            Thêm chữ
          </Button>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            Xuống dòng để ngắt dòng; bọc *dấu sao* quanh chữ cần tô màu nổi. Để trống “Tắt sau” thì chữ ở tới hết video.
          </Typography.Text>
        </Flex>
      </Card>
      <UploadTextSettings video={video} />
      <Card size="small" title="Nhạc nền">
        <Flex vertical gap={8}>
          <MusicCard video={video} />
          {video.music && (
            <Flex gap={8} align="center">
              <Typography.Text>Phát bài nhạc từ giây</Typography.Text>
              <InputNumber
                key={video.music_start}
                aria-label="Phát bài nhạc từ giây"
                min={0}
                max={3600}
                step={1}
                defaultValue={video.music_start}
                disabled={frozen}
                onBlur={(event) => {
                  const start = Number(event.target.value.replace(",", "."));
                  if (!Number.isFinite(start) || start === video.music_start) return;
                  const save = api<VideoDetail>(`/videos/${video.id}`, "PATCH", { music_start: start })
                    .then(editor.onSaved)
                    .catch((err) => void message.error(errorMessage(err)));
                  editor.track(save);
                }}
              />
            </Flex>
          )}
        </Flex>
      </Card>
      <UploadEffects video={video} />
      {/* In view however far the settings are scrolled. */}
      <Flex
        vertical
        gap={6}
        align="flex-start"
        style={{ position: "sticky", bottom: 0, zIndex: 2, padding: "8px 0", background: COLORS.layout }}
      >
        {exporting ? (
          <Flex gap={8} align="center" data-testid="upload-exporting">
            <Spin size="small" />
            <Typography.Text>Đang xuất video…</Typography.Text>
          </Flex>
        ) : (
          <>
            <Button
              type="primary"
              icon={<VideoCameraOutlined />}
              loading={busy}
              disabled={editor.locked || !pending}
              onClick={() => void exportVideo()}
            >
              Xuất video
            </Button>
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              {pending
                ? "Thay đổi chưa được xuất: bấm “Xuất video”, xem “Bản đã xuất” rồi duyệt."
                : "Thêm hoặc sửa chữ, nhạc rồi bấm “Xuất video”."}
            </Typography.Text>
          </>
        )}
      </Flex>
    </Flex>
  );
}

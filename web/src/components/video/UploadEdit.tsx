"use client";

import { DeleteOutlined, PlusOutlined, VideoCameraOutlined } from "@ant-design/icons";
import { App, Button, Card, Flex, Input, InputNumber, Segmented, Select, Spin, Typography } from "antd";
import { useState } from "react";
import { api, errorMessage, type UploadText, type UploadTextStyle, type VideoDetail } from "@/lib/api";
import { useEditor } from "./AutoSaveField";
import MusicCard from "./MusicCard";

const MAX_TEXTS = 10;

const POSITIONS: { value: UploadText["position"]; label: string }[] = [
  { value: "top", label: "Trên" },
  { value: "middle", label: "Giữa" },
  { value: "bottom", label: "Dưới" },
];

const STYLES: { value: UploadTextStyle; label: string }[] = [
  { value: "yellow", label: "Hộp vàng" },
  { value: "white", label: "Hộp trắng" },
  { value: "none", label: "Chữ viền, không hộp" },
];

type Draft = { texts: UploadText[]; style: UploadTextStyle };

/** All a finished MP4 can have added: words over the picture and background music, put on the file by "Xuất video".
 * The words are kept here until then; the music saves as it is chosen. */
export default function UploadEdit({ video, onExport }: { video: VideoDetail; onExport: () => Promise<void> }) {
  const { message } = App.useApp();
  const editor = useEditor();
  const saved: Draft = { texts: video.upload?.texts ?? [], style: video.upload?.text_style ?? "yellow" };
  // Null until something is typed: the saved words are then shown, a teammate's change included.
  const [draft, setDraft] = useState<Draft | null>(null);
  const [busy, setBusy] = useState(false);
  const shown = draft ?? saved;
  const unsaved = draft !== null && JSON.stringify(draft) !== JSON.stringify(saved);
  const exporting = video.active_job?.kind === "render";
  const frozen = editor.locked || busy;

  function change(index: number, part: Partial<UploadText>) {
    setDraft({ ...shown, texts: shown.texts.map((one, at) => (at === index ? { ...one, ...part } : one)) });
  }

  async function exportVideo() {
    setBusy(true);
    try {
      if (unsaved) {
        editor.onSaved(await api<VideoDetail>(`/videos/${video.id}/mp4-texts`, "PUT", draft));
      }
      setDraft(null);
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
          {shown.texts.map((one, index) => (
            <Flex vertical gap={6} key={index} data-testid="upload-text">
              <Input.TextArea
                aria-label={`Chữ ${index + 1}`}
                autoSize={{ minRows: 1, maxRows: 4 }}
                maxLength={200}
                placeholder="Ví dụ: Giá chỉ *99k*"
                value={one.text}
                disabled={frozen}
                onChange={(event) => change(index, { text: event.target.value })}
              />
              <Flex wrap gap={8} align="center">
                <Segmented
                  aria-label={`Vị trí chữ ${index + 1}`}
                  options={POSITIONS}
                  value={one.position}
                  disabled={frozen}
                  onChange={(position) => change(index, { position })}
                />
                <InputNumber
                  aria-label={`Chữ ${index + 1} hiện từ giây`}
                  prefix="Từ"
                  suffix="s"
                  min={0}
                  max={90}
                  step={0.5}
                  value={one.start}
                  disabled={frozen}
                  style={{ width: 110 }}
                  onChange={(start) => change(index, { start: start ?? 0 })}
                />
                <InputNumber
                  aria-label={`Chữ ${index + 1} hiện đến giây`}
                  prefix="Đến"
                  suffix="s"
                  placeholder="hết"
                  min={0.5}
                  max={90}
                  step={0.5}
                  value={one.end}
                  disabled={frozen}
                  style={{ width: 120 }}
                  onChange={(end) => change(index, { end })}
                />
                <Button
                  type="text"
                  danger
                  icon={<DeleteOutlined />}
                  aria-label={`Bỏ chữ ${index + 1}`}
                  disabled={frozen}
                  onClick={() => setDraft({ ...shown, texts: shown.texts.filter((_, at) => at !== index) })}
                />
              </Flex>
            </Flex>
          ))}
          <Flex wrap gap={8} align="center" justify="space-between">
            <Button
              icon={<PlusOutlined />}
              disabled={frozen || shown.texts.length >= MAX_TEXTS}
              onClick={() =>
                setDraft({ ...shown, texts: [...shown.texts, { text: "", position: "top", start: 0, end: null }] })
              }
            >
              Thêm chữ
            </Button>
            {shown.texts.length > 0 && (
              <Select
                aria-label="Kiểu chữ"
                options={STYLES}
                value={shown.style}
                disabled={frozen}
                style={{ width: 200 }}
                onChange={(style) => setDraft({ ...shown, style })}
              />
            )}
          </Flex>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            Xuống dòng để ngắt dòng; bọc *dấu sao* quanh chữ cần tô màu nổi.
          </Typography.Text>
        </Flex>
      </Card>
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
      {exporting ? (
        <Flex gap={8} align="center" data-testid="upload-exporting">
          <Spin size="small" />
          <Typography.Text>Đang xuất video…</Typography.Text>
        </Flex>
      ) : (
        <Flex vertical gap={6} align="flex-start">
          <Button
            type="primary"
            icon={<VideoCameraOutlined />}
            loading={busy}
            disabled={editor.locked || (!unsaved && !video.mp4_outdated)}
            onClick={() => void exportVideo()}
          >
            Xuất video
          </Button>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            {unsaved || video.mp4_outdated
              ? "Video bên cạnh chưa có thay đổi mới: bấm “Xuất video”, xem lại rồi duyệt."
              : "Thêm hoặc sửa chữ, nhạc rồi bấm “Xuất video”."}
          </Typography.Text>
        </Flex>
      )}
    </Flex>
  );
}

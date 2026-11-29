"use client";

import { UploadOutlined } from "@ant-design/icons";
import { Alert, App, Button, Flex, Form, Input, Switch, Tooltip, Typography, Upload, type FormInstance } from "antd";
import { useCallback, useEffect, useRef, useState, type DragEvent } from "react";
import { api, errorMessage, upload, type ScriptImport, type ScriptPreview, type ScriptSplit } from "@/lib/api";

const MAX_IMPORT_BYTES = 50 * 1024;
const PREVIEW_DELAY_MS = 400;
const SPLIT_POLL_MS = 2000;

const SCRIPT_HINT = `Mỗi đoạn (cách nhau một dòng trống) là một cảnh. Dòng “Đọc:” là lời đọc, dòng “Tìm:” là từ khóa tìm ảnh (cụ thể nhất trước), các dòng khác là chữ trên màn hình.

1. VỪNG ĐEN
*Giàu canxi*
Đọc: Vừng đen giàu canxi, giúp xương chắc khỏe hơn.
Tìm: vừng đen, mè đen, black sesame

2. CÁ HỒI
*Đỡ đau khớp*
Đọc: Omega 3 trong cá hồi giúp khớp bớt đau.`;

/** What the create dialog needs to know: whether "Tạo video" must wait, and the title scene's text as the api reads
 * it (null until it has). */
export type ScriptState = { blocked: boolean; title: string | null };
export const SCRIPT_IDLE: ScriptState = { blocked: false, title: null };

type Waiting = { id: number; file: ScriptImport };

/**
 * "Tự viết" in the create dialog: the script box, "Import .txt" (picked or dropped on it) with its optional AI split,
 * and what the api reads from the two boxes. Nothing here creates a video; the api is the only parser.
 */
export default function ScriptFields({
  form,
  onChange,
}: {
  form: FormInstance;
  onChange: (state: ScriptState) => void;
}) {
  const { message } = App.useApp();
  const topic: string = Form.useWatch("topic", form) ?? "";
  const script: string = Form.useWatch("script", form) ?? "";
  const groupId: number | undefined = Form.useWatch("knowledge_topic_id", form);
  const [preview, setPreview] = useState<ScriptPreview | null>(null);
  const [importing, setImporting] = useState(false);
  const [useAi, setUseAi] = useState(false);
  const [waiting, setWaiting] = useState<Waiting | null>(null);
  const [splitWarnings, setSplitWarnings] = useState<string[]>([]);

  useEffect(() => {
    let live = true;
    const timer = setTimeout(() => {
      if (!topic.trim() && !script.trim()) {
        setPreview(null);
        return;
      }
      api<ScriptPreview>("/video-scripts/preview", "POST", { topic, script, knowledge_topic_id: groupId ?? null })
        .then((found) => live && setPreview(found))
        // Only a preview: the api reads the boxes again when the video is made.
        .catch(() => live && setPreview(null));
    }, PREVIEW_DELAY_MS);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [topic, script, groupId]);

  useEffect(() => {
    onChange({ blocked: Boolean(preview?.error) || waiting !== null, title: preview?.title.text || null });
  }, [preview, waiting, onChange]);

  /** Imported text counts as typed, so closing the dialog asks before dropping it. */
  const fill = useCallback(
    (values: Record<string, string>) =>
      form.setFields(Object.entries(values).map(([name, value]) => ({ name, value, touched: true, errors: [] }))),
    [form],
  );
  const paste = useCallback((file: ScriptImport) => fill({ script: file.text, source_note: file.name }), [fill]);

  useEffect(() => {
    if (!waiting) {
      return;
    }
    let live = true;
    let timer: ReturnType<typeof setTimeout>;
    const ask = () =>
      api<ScriptSplit>(`/video-scripts/split/${waiting.id}`).then(
        (job) => {
          if (!live) return;
          if (job.status === "done" && job.result) {
            fill({ topic: job.result.topic, script: job.result.script, source_note: waiting.file.name });
            setSplitWarnings(job.result.warnings);
            setWaiting(null);
          } else if (job.status === "failed" || job.status === "cancelled") {
            message.error(`${job.error ?? "AI chưa chia được cảnh"}. Đã dán nguyên văn file vào ô Kịch bản.`);
            paste(waiting.file);
            setWaiting(null);
          } else {
            timer = setTimeout(ask, SPLIT_POLL_MS);
          }
        },
        () => {
          if (live) timer = setTimeout(ask, SPLIT_POLL_MS * 2);
        },
      );
    timer = setTimeout(ask, SPLIT_POLL_MS);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [waiting, fill, paste, message]);

  // A dialog closed (or switched to another way of writing) while a split waits cancels it, so it costs nothing and
  // does not hold up the next one; a job already running is left to finish.
  const unfinished = useRef<number | null>(null);
  useEffect(() => {
    unfinished.current = waiting?.id ?? null;
  }, [waiting]);
  useEffect(
    () => () => {
      if (unfinished.current !== null) {
        void api(`/jobs/${unfinished.current}/cancel`, "POST").catch(() => undefined);
      }
      onChange(SCRIPT_IDLE);
    },
    [onChange],
  );

  async function importFile(file: File) {
    if (importing || waiting) return;
    if (!file.name.toLowerCase().endsWith(".txt")) {
      message.error("Chỉ nhận file .txt");
      return;
    }
    if (file.size > MAX_IMPORT_BYTES) {
      message.error("File lớn quá, tối đa 50 KB");
      return;
    }
    setImporting(true);
    try {
      const found = await upload<ScriptImport>("/video-scripts/import", file);
      setSplitWarnings([]);
      if (found.formatted) {
        fill({ topic: found.topic, script: found.script, source_note: found.name });
        message.success("Đã điền Chủ đề và Kịch bản từ file. Xem lại rồi bấm Tạo video.");
      } else if (!useAi) {
        paste(found);
        message.info("File chưa chia cảnh: đã dán nguyên văn vào ô Kịch bản.");
      } else if (!groupId) {
        paste(found);
        message.error("Chưa chọn nhóm chủ đề: đã dán nguyên văn. Chọn nhóm rồi import lại để AI chia cảnh.");
      } else {
        try {
          const job = await api<ScriptSplit>("/video-scripts/split", "POST", {
            text: found.text,
            knowledge_topic_id: groupId,
          });
          setWaiting({ id: job.id, file: found });
        } catch (err) {
          message.error(`${errorMessage(err)}. Đã dán nguyên văn file vào ô Kịch bản.`);
          paste(found);
        }
      }
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setImporting(false);
    }
  }

  function stopWaiting() {
    if (!waiting) return;
    void api(`/jobs/${waiting.id}/cancel`, "POST").catch(() => undefined);
    paste(waiting.file);
    setWaiting(null);
  }

  const dragged = (event: DragEvent) => event.dataTransfer.types.includes("Files");

  return (
    <div
      data-testid="script-fields"
      onDragOver={(event) => {
        if (dragged(event)) event.preventDefault();
      }}
      onDrop={(event) => {
        if (!dragged(event)) return;
        event.preventDefault();
        const file = event.dataTransfer.files[0];
        if (file) void importFile(file);
      }}
    >
      <Flex justify="space-between" align="center" wrap gap={8} style={{ marginBottom: 8 }}>
        <Typography.Text>Kịch bản (không bắt buộc)</Typography.Text>
        <Flex align="center" wrap gap={12}>
          <Tooltip title="Cho file chưa chia cảnh (không có dòng “Đọc:”): model AI trong Cài đặt sửa lỗi nhận dạng, chia cảnh, viết chữ và từ khóa. Tính phí theo model đó.">
            <Flex align="center" gap={6}>
              <Switch size="small" checked={useAi} onChange={setUseAi} aria-label="Dùng AI chia cảnh" />
              <Typography.Text style={{ fontSize: 13 }}>Dùng AI chia cảnh</Typography.Text>
            </Flex>
          </Tooltip>
          <Upload
            accept=".txt,text/plain"
            showUploadList={false}
            disabled={waiting !== null}
            beforeUpload={(file) => {
              void importFile(file);
              return false;
            }}
          >
            <Button size="small" icon={<UploadOutlined />} loading={importing} disabled={waiting !== null}>
              Import .txt
            </Button>
          </Upload>
        </Flex>
      </Flex>
      {waiting && (
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 8 }}
          data-testid="script-splitting"
          title="AI đang chia cảnh từ file…"
          action={
            <Button size="small" onClick={stopWaiting}>
              Thôi, dán nguyên văn
            </Button>
          }
        />
      )}
      <Form.Item
        name="script"
        style={{ marginBottom: 8 }}
        extra="Để trống thì video có cảnh tiêu đề và một cảnh trống để viết trên trang video. Kéo thả file .txt (tối đa 50 KB) vào đây cũng được."
      >
        <Input.TextArea
          autoSize={{ minRows: 6, maxRows: 14 }}
          maxLength={5000}
          placeholder={SCRIPT_HINT}
          aria-label="Kịch bản"
          disabled={waiting !== null}
        />
      </Form.Item>
      <Form.Item name="source_note" hidden>
        <Input />
      </Form.Item>
      {splitWarnings.length > 0 && (
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 8 }}
          data-testid="split-warnings"
          title="Cần soát lại sau khi AI chia cảnh"
          description={<Lines items={splitWarnings} />}
        />
      )}
      {preview && (preview.error || script.trim()) && (
        <div style={{ marginBottom: 16 }} data-testid="script-preview">
          {preview.error ? (
            <Alert type="error" showIcon title={preview.error} />
          ) : (
            <Typography.Text type="secondary" style={{ fontSize: 13 }}>
              Xem trước: {preview.scene_count} cảnh{preview.closing_scene ? " và cảnh kết của nhóm" : ""}, khoảng{" "}
              {Math.round(preview.seconds)} giây
            </Typography.Text>
          )}
          {preview.warnings.length > 0 && (
            <details style={{ marginTop: 4, fontSize: 13 }}>
              <summary style={{ cursor: "pointer" }}>{preview.warnings.length} cảnh báo (vẫn tạo được video)</summary>
              <Lines items={preview.warnings} />
            </details>
          )}
        </div>
      )}
    </div>
  );
}

function Lines({ items }: { items: string[] }) {
  return (
    <ul style={{ margin: "4px 0 0", paddingInlineStart: 20 }}>
      {items.map((item, index) => (
        <li key={`${index}-${item}`}>{item}</li>
      ))}
    </ul>
  );
}

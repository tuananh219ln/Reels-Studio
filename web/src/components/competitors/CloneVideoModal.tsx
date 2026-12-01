"use client";

import Hint from "@/components/Hint";
import { App, Button, Flex, Input, Modal, Segmented, Select, Skeleton, Typography, type SelectProps } from "antd";
import Link from "next/link";
import { useEffect, useState } from "react";
import EmptyState from "@/components/EmptyState";
import { api, errorMessage, formatDayTime, type Knowledge, type KnowledgeTopic } from "@/lib/api";
import { loadLastChoices, saveLastChoice } from "@/lib/lastChoices";
import { transcribeVideo, useWhisper } from "@/lib/whisperExtension";
import { doneText } from "./Done";
import type { Done, VideoRow } from "./types";

/** GET /competitors/{id}/videos/{fb_video_id}/clone-preview (api routes_competitors.clone_preview). */
type Preview = {
  topic: string;
  script: string;
  scenes: number;
  thin: boolean;
  comment_count: number;
  can_scan_comments: boolean;
  comments_scan: { id: number; status: "queued" | "running" } | null;
  draft: Draft | null;
  muse_groups: number[];
};

/** What a member saved for this video ("Lưu", "Lưu nháp"). */
type Draft = {
  topic: string;
  script: string;
  transcript: string;
  build: Build;
  knowledge_topic_id: number | null;
  muse_prompt: string;
  by: string | null;
  at: string;
};

/** Built in the app from the script, or by Muse outside it and uploaded as a finished MP4. */
type Build = "studio" | "muse";

const BUILDS: { value: Build; label: string }[] = [
  { value: "studio", label: "Dựng trong tool" },
  { value: "muse", label: "Dựng bằng Muse" },
];

const EMPTY: Preview = {
  topic: "",
  script: "",
  scenes: 0,
  thin: false,
  comment_count: 0,
  can_scan_comments: false,
  comments_scan: null,
  draft: null,
  muse_groups: [],
};

type Made = { video_id: number; url: string; scenes: number; thin: boolean; has_comments: boolean };

type Mode = "group" | "slides" | "single";

const MODES: { value: Mode; label: string }[] = [
  { value: "group", label: "Theo nhóm" },
  { value: "slides", label: "Slide ảnh" },
  { value: "single", label: "Video xuyên suốt" },
];

function groupOptions(topics: KnowledgeTopic[]): NonNullable<SelectProps["options"]> {
  const option = (topic: KnowledgeTopic) => ({ value: topic.id, label: topic.name });
  const mine = topics.filter((topic) => topic.mine).map(option);
  const others = topics.filter((topic) => !topic.mine).map(option);
  if (mine.length === 0 || others.length === 0) return [...mine, ...others];
  return [
    { label: "Nhóm của tôi", title: "Nhóm của tôi", options: mine },
    { label: "Nhóm khác", title: "Nhóm khác", options: others },
  ];
}

/** Whisper's whole result, to correct, copy to an assistant or keep as a file; "[id]" in its name says which video. */
function WhisperResult({
  text,
  videoId,
  disabled,
  onChange,
}: {
  text: string;
  videoId: string;
  disabled: boolean;
  onChange: (text: string) => void;
}) {
  const { message } = App.useApp();
  function download() {
    const url = URL.createObjectURL(new Blob(["\ufeff", text], { type: "text/plain;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `Whisper [${videoId}].txt`;
    link.click();
    URL.revokeObjectURL(url);
  }
  return (
    <Flex vertical gap={4}>
      <Flex justify="space-between" align="center" gap={8} wrap>
        <Typography.Text strong>Bản Whisper</Typography.Text>
        <Flex gap={8}>
          <Button
            size="small"
            onClick={() => void navigator.clipboard?.writeText(text).then(() => message.success("Đã sao chép"))}
          >
            Sao chép
          </Button>
          <Button size="small" onClick={download}>
            Tải .txt
          </Button>
        </Flex>
      </Flex>
      <Input.TextArea
        aria-label="Bản Whisper"
        value={text}
        maxLength={100_000}
        disabled={disabled}
        autoSize={{ minRows: 4, maxRows: 10 }}
        onChange={(event) => onChange(event.target.value)}
      />
    </Flex>
  );
}

/**
 * "Clone video": a "Tự viết" video built in code from the competitor's caption, or with "Whisper" from what the video
 * says (no AI, no cost); the member checks the title and script, picks the group, and gets a link to the new video,
 * where photos and clips are added by hand. "Dựng bằng Muse" keeps only what Muse needs (Whisper's result and its
 * prompt) and makes no video: one appears when Muse uploads it.
 */
export default function CloneVideoModal({
  competitorId,
  video,
  onMade,
  onSaved,
  onClose,
}: {
  competitorId: number;
  video: VideoRow;
  onMade: (clone: Done["clones"][number]) => void;
  /** The draft was saved; `forMuse`: it waits for Muse. */
  onSaved: (forMuse: boolean) => void;
  onClose: () => void;
}) {
  const { message, notification } = App.useApp();
  const base = `/competitors/${competitorId}/videos/${video.fb_video_id}`;
  const [preview, setPreview] = useState<Preview | null>(null);
  const [failed, setFailed] = useState("");
  const [topics, setTopics] = useState<KnowledgeTopic[] | null>(null);
  const [groupId, setGroupId] = useState<number | null>(null);
  const [mode, setMode] = useState<Mode>("group");
  const [topic, setTopic] = useState("");
  const [script, setScript] = useState("");
  const [saving, setSaving] = useState(false);
  const [queueing, setQueueing] = useState(false);
  const whisper = useWhisper();
  const [listening, setListening] = useState(false);
  const [spoken, setSpoken] = useState(false);
  // The saved draft, and whether the boxes still show it (until "Dùng bản theo caption").
  const [draft, setDraft] = useState<Draft | null>(null);
  const [fromDraft, setFromDraft] = useState(false);
  const [keeping, setKeeping] = useState(false);
  // The way chosen in this dialog; null follows the saved draft, else what the group last used.
  const [chosenBuild, setChosenBuild] = useState<Build | null>(null);
  const [report, setReport] = useState("");
  const [prompt, setPrompt] = useState("");
  const remembered = groupId !== null && preview?.muse_groups.includes(groupId) ? "muse" : "studio";
  // A draft's own way holds only for the group it was saved for.
  const build: Build = chosenBuild ?? (draft && draft.knowledge_topic_id === groupId ? draft.build : remembered);
  const muse = build === "muse";

  useEffect(() => {
    let live = true;
    api<Preview>(`${base}/clone-preview`).then(
      (data) => {
        if (!live) return;
        setPreview(data);
        setTopic(data.draft?.topic || data.topic);
        setScript(data.draft?.script || data.script);
        setDraft(data.draft);
        setFromDraft(Boolean(data.draft));
        setReport(data.draft?.transcript ?? "");
        setPrompt(data.draft?.muse_prompt ?? "");
        const saved = data.draft?.knowledge_topic_id;
        if (saved) setGroupId(saved);
      },
      (err) => live && setFailed(errorMessage(err)),
    );
    Promise.all([api<Knowledge>("/knowledge"), loadLastChoices()]).then(
      ([data, last]) => {
        if (!live) return;
        setTopics(data.topics);
        if (last.knowledge_topic_id && data.topics.some((item) => item.id === last.knowledge_topic_id)) {
          // A saved draft's group wins over the one chosen last.
          const chosenLast = last.knowledge_topic_id;
          setGroupId((now) => now ?? chosenLast);
        }
      },
      (err) => live && setFailed(errorMessage(err)),
    );
    return () => {
      live = false;
    };
  }, [base]);

  async function create() {
    if (groupId === null) {
      message.error("Hãy chọn nhóm chủ đề");
      return;
    }
    setSaving(true);
    try {
      const made = await api<Made>(`${base}/clone`, "POST", {
        knowledge_topic_id: groupId,
        video_mode: mode === "group" ? null : mode,
        topic,
        script,
      });
      void saveLastChoice({ knowledge_topic_id: groupId });
      // Kept so the group remembers it builds here; a failure only loses that.
      void keep({}).catch(() => undefined);
      onMade({
        video_id: made.video_id,
        title: topic.trim(),
        by: null,
        group: topics?.find((item) => item.id === groupId)?.name ?? null,
        at: new Date().toISOString(),
      });
      const key = `clone-${made.video_id}`;
      notification.success({
        key,
        title: "Đã tạo video",
        description: `${made.scenes} cảnh. Gắn ảnh hoặc clip cho từng cảnh ở trang video rồi render.`,
        actions: (
          <Flex gap={12} align="center">
            <Button size="small" onClick={() => notification.destroy(key)}>
              Ở lại trang
            </Button>
            <Link prefetch={false} href={made.url} onClick={() => notification.destroy(key)} data-testid="clone-open">
              Mở video
            </Link>
          </Flex>
        ),
        duration: 10,
      });
      onClose();
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function listen() {
    setListening(true);
    try {
      const transcript = await transcribeVideo(video.url);
      const { segments, caption, report: whole } = transcript;
      const built = await api<{ topic: string; script: string }>(`${base}/clone-transcript`, "POST", {
        segments,
        caption,
      });
      setTopic(built.topic);
      setScript(built.script);
      setSpoken(true);
      setFromDraft(false);
      if (whole) setReport(whole);
      // Saved at once: a transcript takes a while, and closing the dialog must not lose it.
      await keep({ topic: built.topic, script: built.script, transcript: whole || undefined });
      message.success("Đã lấy lời đọc và lưu nháp: xem lại chỗ nghe sai trước khi tạo video");
    } catch (err) {
      message.error(err instanceof Error ? err.message : errorMessage(err));
    } finally {
      setListening(false);
    }
  }

  /** Save what the boxes hold, with `changed` in place of what the state does not hold yet. */
  async function keep(changed: { topic?: string; script?: string; transcript?: string }) {
    const saved = await api<{ draft: Draft }>(`${base}/draft`, "PUT", {
      topic,
      script,
      transcript: report || undefined,
      build,
      knowledge_topic_id: groupId,
      muse_prompt: prompt,
      ...changed,
    });
    setDraft(saved.draft);
    onSaved(saved.draft.build === "muse");
  }

  async function saveDraft() {
    if (muse && groupId === null) {
      message.error("Hãy chọn nhóm chủ đề");
      return;
    }
    setKeeping(true);
    try {
      await keep({});
      if (muse) {
        message.success("Đã lưu, video đang chờ Muse");
        onClose();
      } else {
        message.success("Đã lưu nháp");
      }
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setKeeping(false);
    }
  }

  async function scanComments() {
    setQueueing(true);
    try {
      const scan = await api<{ id: number; status: "queued" | "running" }>(`${base}/scan-comments`, "POST");
      setPreview((old) => (old ? { ...old, comments_scan: { id: scan.id, status: scan.status } } : old));
      message.success("Đã xếp lượt quét bình luận; trang này sẽ chạy nó khi tiện ích sẵn sàng");
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setQueueing(false);
    }
  }

  const loading = !failed && (!preview || !topics);
  const info: Preview = preview ?? { ...EMPTY };
  return (
    <Modal
      open
      title="Clone video"
      onCancel={onClose}
      width={640}
      okText="Tạo video"
      cancelText="Hủy"
      onOk={create}
      footer={(_, { OkBtn, CancelBtn }) => (
        <>
          <CancelBtn />
          <Button
            type={muse ? "primary" : "default"}
            loading={keeping}
            disabled={loading || listening || Boolean(failed)}
            onClick={saveDraft}
          >
            {muse ? "Lưu" : "Lưu nháp"}
          </Button>
          {!muse && <OkBtn />}
        </>
      )}
      okButtonProps={{
        loading: saving,
        disabled: loading || listening || Boolean(failed) || !topic.trim() || !script.trim(),
      }}
      destroyOnHidden
    >
      {failed ? (
        <EmptyState description={failed} />
      ) : loading ? (
        <Skeleton active paragraph={{ rows: 6 }} title={false} />
      ) : (
        <Flex vertical gap={12} data-testid="clone-modal">
          <Typography.Text type="secondary">
            {muse
              ? "Bấm Whisper lấy lời đọc, nhờ Claude viết prompt, Muse dựng và tải MP4 lên. App chỉ tạo video khi có MP4."
              : "Kịch bản dựng từ caption của video đối thủ, hoặc từ lời đọc khi bấm Whisper. Không dùng AI và không tốn phí. Ảnh, clip và giọng đọc làm ở trang video."}
          </Typography.Text>
          {draft && (
            <Flex gap={8} align="center" wrap data-testid="clone-draft">
              <Typography.Text type="secondary">
                Nháp {draft.by ? `của ${draft.by} ` : ""}lưu {formatDayTime(draft.at)}
                {fromDraft ? ", đang hiện bên dưới" : ""}.
              </Typography.Text>
              {fromDraft && (
                <Button
                  size="small"
                  onClick={() => {
                    setTopic(info.topic);
                    setScript(info.script);
                    setFromDraft(false);
                  }}
                >
                  Dùng bản theo caption
                </Button>
              )}
            </Flex>
          )}
          {video.done && (
            <Typography.Text type="warning" data-testid="clone-done">
              {doneText(video.done).join(". ")}. Vẫn tạo thêm được nếu bạn muốn.
            </Typography.Text>
          )}
          <Flex vertical gap={4}>
            <Typography.Text strong>Nhóm chủ đề</Typography.Text>
            <Select
              aria-label="Nhóm chủ đề"
              placeholder="Chọn nhóm chủ đề"
              value={groupId ?? undefined}
              onChange={(value: number) => setGroupId(value)}
              options={groupOptions(topics ?? [])}
              showSearch
              optionFilterProp="label"
              status={groupId === null ? "warning" : undefined}
            />
          </Flex>
          <Flex vertical gap={4}>
            <Typography.Text strong>Cách dựng</Typography.Text>
            <Segmented<Build> value={build} onChange={setChosenBuild} options={BUILDS} style={{ alignSelf: "start" }} />
          </Flex>
          {muse && (
            <>
              {whisper && (
                <Button loading={listening} onClick={listen} style={{ alignSelf: "start" }}>
                  Whisper
                </Button>
              )}
              {listening && <Hint>Máy bạn đang tải âm thanh và chép lời, có thể mất vài phút. Giữ hộp này mở.</Hint>}
              {report ? (
                <WhisperResult text={report} videoId={video.fb_video_id} disabled={listening} onChange={setReport} />
              ) : (
                <Hint>Chưa có Bản Whisper: bấm Whisper để Claude có lời đọc mà viết prompt.</Hint>
              )}
              <Flex vertical gap={4}>
                <Typography.Text strong>Prompt Muse</Typography.Text>
                <Input.TextArea
                  aria-label="Prompt Muse"
                  placeholder="Dán prompt vào đây, hoặc nhờ Claude viết và lưu qua Reel Studio"
                  value={prompt}
                  maxLength={20_000}
                  autoSize={{ minRows: 4, maxRows: 12 }}
                  onChange={(event) => setPrompt(event.target.value)}
                />
              </Flex>
            </>
          )}
          {!muse && (
            <>
              <Flex vertical gap={4}>
                <Typography.Text strong>Kiểu video</Typography.Text>
                <Segmented<Mode> value={mode} onChange={setMode} options={MODES} style={{ alignSelf: "start" }} />
              </Flex>
              <Flex vertical gap={4}>
                <Typography.Text strong>Tiêu đề</Typography.Text>
                <Input
                  aria-label="Tiêu đề"
                  value={topic}
                  maxLength={300}
                  disabled={listening}
                  onChange={(event) => setTopic(event.target.value)}
                />
              </Flex>
              <Flex vertical gap={4}>
                <Flex justify="space-between" align="center" gap={8}>
                  <Typography.Text strong>Kịch bản</Typography.Text>
                  {whisper && (
                    <Button size="small" loading={listening} onClick={listen}>
                      Whisper
                    </Button>
                  )}
                </Flex>
                {listening && <Hint>Máy bạn đang tải âm thanh và chép lời, có thể mất vài phút. Giữ hộp này mở.</Hint>}
                <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                  Mỗi đoạn (cách nhau một dòng trống) là một cảnh; dòng “Đọc:” là lời đọc của cảnh.
                </Typography.Text>
                <Input.TextArea
                  aria-label="Kịch bản"
                  value={script}
                  maxLength={5000}
                  disabled={listening}
                  autoSize={{ minRows: 6, maxRows: 14 }}
                  onChange={(event) => setScript(event.target.value)}
                />
              </Flex>
              {report && (
                <WhisperResult text={report} videoId={video.fb_video_id} disabled={listening} onChange={setReport} />
              )}
              {info.thin && !spoken && !fromDraft && (
                <Hint>
                  Caption ngắn: video chỉ có khung hook. Bạn thêm ý ở trang video, hoặc nhờ Claude viết tiếp qua MCP.
                </Hint>
              )}
            </>
          )}
          <Flex gap={8} align="center" wrap>
            <Typography.Text type="secondary" data-testid="clone-comments">
              Bình luận mẫu: {info.comment_count > 0 ? `có ${info.comment_count}` : "chưa có"}
            </Typography.Text>
            {info.comments_scan ? (
              <Typography.Text type="secondary">
                ({info.comments_scan.status === "running" ? "đang quét" : "đang chờ quét"})
              </Typography.Text>
            ) : (
              info.comment_count === 0 &&
              info.can_scan_comments && (
                <Button size="small" loading={queueing} onClick={scanComments}>
                  Quét bình luận video này
                </Button>
              )
            )}
          </Flex>
        </Flex>
      )}
    </Modal>
  );
}

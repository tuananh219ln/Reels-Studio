"use client";

import WarningBox from "@/components/WarningBox";
import { SwapOutlined } from "@ant-design/icons";
import { Button, Card, Flex, Typography } from "antd";
import { useRef, useState } from "react";
import { formatDateTime, formatDecimal, type UploadText, type VideoDetail } from "@/lib/api";
import ImportMp4Modal from "./ImportMp4Modal";
import UploadEdit from "./UploadEdit";
import UploadStage from "./UploadStage";
import { useTextPreviews } from "./useTextPreviews";

/** The page of a finished MP4 ("MP4 tải lên") in place of the scene list: the player, what ffprobe read, who sent the
 * file and the sender's note, "Thay MP4" until it is posted, and beside them the words and music to add. */
export default function UploadedMp4({
  video,
  onReplaced,
  onExport,
}: {
  video: VideoDetail;
  onReplaced: (video: VideoDetail) => void;
  onExport: () => Promise<void>;
}) {
  const [replacing, setReplacing] = useState(false);
  const saved = video.upload?.texts ?? [];
  // Null until something is changed: the saved words are then shown, a teammate's change included.
  const [draft, setDraft] = useState<UploadText[] | null>(null);
  const texts = draft ?? saved;
  const unsaved = draft !== null && JSON.stringify(draft.filter((one) => one.text.trim())) !== JSON.stringify(saved);
  const previews = useTextPreviews(
    video,
    texts.map((one) => one.text),
  );
  const player = useRef<HTMLVideoElement>(null);
  const info = video.media_info;
  const upload = video.upload;
  const posted = video.publications.some((post) => post.status === "published");
  const facts = info
    ? [
        `${info.width}×${info.height}`,
        `${formatDecimal(info.duration_s)}s`,
        info.has_audio ? "có tiếng" : "không có tiếng",
      ].join(" · ")
    : null;
  const sender = upload
    ? `Tải lên bởi ${upload.via === "assistant" ? `${video.assistant_app || "Trợ lý AI"} (MCP)` : (upload.uploaded_by ?? "thành viên")} · ${formatDateTime(upload.uploaded_at)}`
    : null;
  return (
    <Flex vertical gap={16} data-testid="uploaded-mp4">
      <WarningBox messages={video.warnings ?? []} testId="mp4-warnings" />
      <Flex wrap gap={16} align="flex-start">
        <Card style={{ flex: "0 1 410px", minWidth: 0 }}>
          <Flex vertical gap={12} align="flex-start">
            <UploadStage
              video={video}
              texts={texts}
              previews={previews}
              pending={unsaved || video.mp4_outdated}
              player={player}
              frozen={video.locked}
              onMove={(index, [x, y]) => setDraft(texts.map((one, at) => (at === index ? { ...one, x, y } : one)))}
            />
            {facts && (
              <Typography.Text data-testid="uploaded-facts" type="secondary">
                {facts}
              </Typography.Text>
            )}
            {sender && <Typography.Text type="secondary">{sender}</Typography.Text>}
            {upload?.note && (
              <Typography.Paragraph type="secondary" style={{ margin: 0 }} data-testid="uploaded-note">
                Ghi chú: {upload.note}
              </Typography.Paragraph>
            )}
            {!posted && (
              <Button icon={<SwapOutlined />} disabled={video.locked} onClick={() => setReplacing(true)}>
                Thay MP4
              </Button>
            )}
          </Flex>
        </Card>
        <UploadEdit
          video={video}
          texts={texts}
          unsaved={unsaved}
          previews={previews}
          onChange={setDraft}
          onFocusText={(start) => {
            if (player.current) player.current.currentTime = start + 0.05;
          }}
          onExport={onExport}
        />
      </Flex>
      <ImportMp4Modal
        open={replacing}
        onClose={() => setReplacing(false)}
        replaceVideoId={video.id}
        onDone={(next) => {
          setReplacing(false);
          onReplaced(next);
        }}
      />
    </Flex>
  );
}

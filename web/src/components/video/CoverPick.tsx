"use client";

import { DownloadOutlined, UploadOutlined } from "@ant-design/icons";
import { App, Button, Flex, Typography } from "antd";
import { useRef, useState } from "react";
import { errorMessage, upload, type VideoDetail } from "@/lib/api";
import { useEditor } from "./AutoSaveField";
import VideoThumbnail from "@/components/VideoThumbnail";

const MAX_COVER_BYTES = 10 * 1024 * 1024;

/**
 * The cover of a Săn Sale video in "Đăng bài": the image the render designed, sent to Facebook and YouTube (TikTok and
 * Instagram take the hook's frame from the MP4). "Đổi ảnh khác" replaces it with the member's own picture, cut to 9:16.
 */
export default function CoverPick({ video }: { video: VideoDetail }) {
  const { message } = App.useApp();
  const editor = useEditor();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);

  async function chosen(file: File | undefined) {
    if (input.current) input.current.value = "";
    if (!file) return;
    if (file.size > MAX_COVER_BYTES) {
      message.error("Ảnh bìa quá 10 MB, hãy chọn ảnh nhỏ hơn");
      return;
    }
    setBusy(true);
    try {
      editor.onSaved(await upload<VideoDetail>(`/sansale-cover/${video.id}`, file));
      message.success("Đã đổi ảnh bìa");
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (!video.thumbnail_url) return null;
  return (
    <Flex gap={12} align="center" style={{ marginBottom: 12 }} data-testid="cover-pick">
      <VideoThumbnail name={video.title} url={video.thumbnail_url} width={72} />
      <Flex vertical gap={4} align="flex-start">
        <Typography.Text strong>Ảnh bìa</Typography.Text>
        <Typography.Text type="secondary">
          Facebook và YouTube dùng ảnh này. TikTok và Instagram lấy khung hook trong video; muốn có ảnh bìa này trên
          TikTok, bấm Tải ảnh bìa rồi chọn ảnh khi đăng trong app TikTok.
        </Typography.Text>
        <input
          ref={input}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          hidden
          aria-label="Chọn ảnh bìa khác"
          onChange={(event) => void chosen(event.target.files?.[0])}
        />
        <Flex gap={8} wrap>
          <Button size="small" icon={<UploadOutlined />} loading={busy} onClick={() => input.current?.click()}>
            Đổi ảnh khác
          </Button>
          <Button size="small" icon={<DownloadOutlined />} href={video.thumbnail_url} download={`bia-${video.id}.jpg`}>
            Tải ảnh bìa
          </Button>
        </Flex>
      </Flex>
    </Flex>
  );
}

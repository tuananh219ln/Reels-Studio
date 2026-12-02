"use client";

import { App, Button, Popconfirm } from "antd";
import { useState } from "react";
import { useMe } from "@/components/MeContext";
import { api, errorMessage, type TikTokCheck, type TikTokPost, type VideoDetail } from "@/lib/api";
import { useEditor } from "./AutoSaveField";

const TITLES: Record<TikTokCheck["state"], string> = {
  inbox: "Nháp đã tới Hộp thư TikTok",
  posted: "Video đã đăng trên TikTok",
  failed: "TikTok không nhận video",
  processing: "TikTok đang xử lý",
  unknown: "Không rõ trạng thái trên TikTok",
};

/**
 * "Kiểm tra TikTok" and "Gửi lại" on a post the app sent through TikTok's API, for the member who sent it. TikTok
 * cannot say whether the member sees the draft, so a draft may be sent again whatever the check answers.
 */
export default function TikTokPostTools({
  video,
  post,
  className,
}: {
  video: VideoDetail;
  post: TikTokPost;
  className?: string;
}) {
  const { message, modal } = App.useApp();
  const { me } = useMe();
  const editor = useEditor();
  const [checking, setChecking] = useState(false);
  const [sending, setSending] = useState(false);
  if (post.mode === null || post.status !== "published" || post.created_by_id !== me.id) return null;

  async function check() {
    setChecking(true);
    try {
      const found = await api<TikTokCheck>(`/tiktok/posts/${post.id}/check`, "POST");
      editor.onSaved(found.video);
      modal[found.state === "failed" ? "error" : "info"]({ title: TITLES[found.state], content: found.message });
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setChecking(false);
    }
  }

  async function resend() {
    setSending(true);
    try {
      editor.onSaved(
        await api<VideoDetail>(`/tiktok/videos/${video.id}/publish`, "POST", {
          account_id: post.account_id,
          mode: "draft",
          privacy_level: null,
        }),
      );
      message.success("Đang gửi lại nháp lên TikTok");
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setSending(false);
    }
  }

  return (
    <span className={className} style={{ display: "flex", gap: 12 }}>
      <Button
        type="link"
        size="small"
        loading={checking}
        disabled={video.locked}
        onClick={() => void check()}
        style={{ padding: 0 }}
      >
        Kiểm tra TikTok
      </Button>
      {post.mode === "draft" && post.account_id !== null && (
        <Popconfirm
          title="Gửi lại nháp lên TikTok?"
          description="Chỉ gửi lại khi Hộp thư TikTok không có video này, kẻo đăng trùng. TikTok chỉ giữ khoảng 5 nháp đang chờ."
          okText="Gửi lại"
          cancelText="Huỷ"
          onConfirm={() => void resend()}
        >
          <Button
            type="link"
            size="small"
            loading={sending}
            disabled={!video.mp4 || video.mp4_outdated || video.locked}
            style={{ padding: 0 }}
          >
            Gửi lại
          </Button>
        </Popconfirm>
      )}
    </span>
  );
}

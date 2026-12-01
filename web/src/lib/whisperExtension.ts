"use client";

import { useEffect, useState } from "react";

/*
 * "Whisper" in "Clone video" (docs/decisions/2026-12-01-clone-whisper.md): the team's Chrome extension has the Whisper
 * installed on this computer write down what a competitor's video says. Without a version of the extension that says it
 * can, nothing here shows.
 */

const FROM_PAGE = "reels-page";
const FROM_EXTENSION = "reels-extension";
// The program gives up on Whisper after 15 minutes (api/scripts/whisper_host.py); a download comes before that.
const TIMEOUT_MS = 20 * 60 * 1000;

const ERRORS: Record<string, string> = {
  not_installed: "Máy này chưa cài Whisper cho tiện ích: xem Hướng dẫn của trang Phân tích đối thủ",
  busy: "Whisper đang chép một video khác, đợi xong rồi thử lại",
  download: "Không tải được âm thanh từ Facebook: video có thể không công khai, hoặc cần cập nhật yt-dlp",
  too_long: "Video dài quá 10 phút, hãy chọn video ngắn hơn",
  bad_link: "Video này không có link Facebook để chép lời",
  transcribe: "Whisper không chép được lời video này",
  host: "Không chạy được Whisper trên máy này, hãy cài lại theo Hướng dẫn",
};

let supported = false;

/** Whether the extension on this page can ask for a transcript (a version from 1.9.0 says so). */
export function useWhisper(): boolean {
  const [can, setCan] = useState(supported);
  useEffect(() => {
    const listen = (event: MessageEvent) => {
      const data = event.data;
      if (event.source === window && data?.source === FROM_EXTENSION && data.type === "ready") {
        supported = Array.isArray(data.features) && data.features.includes("whisper");
        setCan(supported);
      }
    };
    window.addEventListener("message", listen);
    window.postMessage({ source: FROM_PAGE, type: "hello" }, window.location.origin);
    return () => window.removeEventListener("message", listen);
  }, []);
  return can;
}

/** What the video at `url` says, a line each; the error's message is for the member. */
export function transcribeVideo(url: string): Promise<string[]> {
  const id = `whisper-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  return new Promise((resolve, reject) => {
    const timer = window.setTimeout(() => {
      window.removeEventListener("message", listen);
      reject(new Error("Tiện ích Chrome không trả lời, hãy tải lại trang rồi thử lại"));
    }, TIMEOUT_MS);
    function listen(event: MessageEvent) {
      const data = event.data;
      if (event.source !== window || data?.source !== FROM_EXTENSION || data.type !== "answer" || data.id !== id) {
        return;
      }
      window.clearTimeout(timer);
      window.removeEventListener("message", listen);
      if (Array.isArray(data.segments)) {
        resolve(data.segments.filter((line: unknown) => typeof line === "string"));
      } else {
        reject(new Error(ERRORS[data.error] ?? ERRORS.host));
      }
    }
    window.addEventListener("message", listen);
    window.postMessage({ source: FROM_PAGE, type: "whisper", id, url }, window.location.origin);
  });
}

"use client";

import { App, Collapse, Flex, Segmented, Typography } from "antd";
import { useState } from "react";
import { COLORS } from "@/app/theme";
import { api, errorMessage, type VideoDetail, type VideoOptions } from "@/lib/api";
import { useEditor } from "./AutoSaveField";
import LayoutCard from "./LayoutCard";
import { asTitle, CaseField, LookControls, SizeField, TEXT_FONTS, titleLook } from "./VideoSettings";

/** "Thiết lập chữ" of a finished MP4: its texts are drawn as a title scene's, so these are the video's title look,
 * size, case and font, and its safe edges. Each change saves at once and the preview follows. */
export default function UploadTextSettings({ video }: { video: VideoDetail }) {
  const { message } = App.useApp();
  const editor = useEditor();
  const [busy, setBusy] = useState(false);
  const values = video.options;
  const look = titleLook({ ...values, voice_enabled: video.voice_enabled });
  const disabled = editor.locked || busy;

  function save(options: Partial<VideoOptions>) {
    setBusy(true);
    const saving = api<VideoDetail>(`/videos/${video.id}`, "PATCH", { options })
      .then(editor.onSaved)
      .catch((err) => void message.error(errorMessage(err)))
      .finally(() => setBusy(false));
    editor.track(saving);
  }

  return (
    <Collapse
      size="small"
      defaultActiveKey={["look"]}
      style={{ background: COLORS.surface }}
      data-testid="upload-text-settings"
      items={[
        {
          key: "look",
          label: <Typography.Text strong>Thiết lập chữ</Typography.Text>,
          children: (
            <Flex vertical gap={14}>
              <LookControls
                look={look}
                onChange={(changes) => save(asTitle({ ...look, ...changes }))}
                disabled={disabled}
                compact
              />
              <SizeField
                label="Cỡ chữ"
                value={values.title_text_size}
                disabled={disabled}
                onChange={(title_text_size) => save({ title_text_size })}
              />
              <CaseField
                label="Dạng chữ"
                hint="Áp dụng cho mọi chữ trên video này."
                value={values.title_text_case}
                disabled={disabled}
                onChange={(title_text_case) => save({ title_text_case })}
              />
              <Flex vertical gap={4}>
                <Typography.Text strong>Phông chữ</Typography.Text>
                <Segmented
                  aria-label="Phông chữ"
                  options={TEXT_FONTS}
                  value={values.text_font ?? "be_vietnam"}
                  disabled={disabled}
                  style={{ alignSelf: "flex-start" }}
                  onChange={(text_font) => save({ text_font: text_font as VideoOptions["text_font"] })}
                />
              </Flex>
              <LayoutCard video={video} disabled={disabled} onSave={save} />
            </Flex>
          ),
        },
      ]}
    />
  );
}

"use client";

import { DeleteOutlined, EditOutlined, SearchOutlined, SnippetsOutlined, UploadOutlined } from "@ant-design/icons";
import { App, Button, Flex, Input, Typography, Upload } from "antd";
import { useState } from "react";
import type { SansalePhoto } from "@/lib/api";

/** What "Tìm Google" adds to the model name, by what the feature's big words say (accents and case ignored). */
const DETAILS: [RegExp, string][] = [
  [/WI-?FI/, "I/O wifi"],
  [/RAM|DIMM/, "dimm slots"],
  [/VRM|\bTAN\b/, "vrm heatsink"],
  [/M\.2|SSD/, "m.2 heatsink"],
  [/NHAN|LUONG|CORE/, "die shot"],
  [/XUNG|GHZ|BOOST/, "boost clock"],
  [/PCIE/, "pcie slot"],
  [/QUAT|\bFAN\b/, "fan"],
  [/SOCKET|LGA|AM4|AM5/, "socket"],
];

const plain = (text: string) =>
  text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toUpperCase();

/** The suggested search: the model name and, for a feature, the detail its big words point at. */
export function suggestedQuery(model: string, label?: string): string {
  const name = model.replaceAll("*", "").trim().toLowerCase();
  if (label === undefined) return `${name} png`;
  const found = DETAILS.find(([words]) => words.test(plain(label)));
  return `${name} ${found ? found[1] : label.toLowerCase()}`.trim();
}

export const searchUrl = (query: string) =>
  `https://www.google.com/search?tbm=isch&tbs=isz:l&q=${encodeURIComponent(query)}`;

/** A picture file or a link from what was pasted or dropped; null when it holds neither. */
export function pictureIn(data: DataTransfer | null): File | string | null {
  if (!data) return null;
  const file = Array.from(data.files).find((one) => one.type.startsWith("image/"));
  if (file) return file;
  const text = (data.getData("text/uri-list") || data.getData("text/plain")).trim().split("\n")[0]?.trim();
  return text && /^https?:\/\//i.test(text) ? text : null;
}

/** "Ảnh: [Dán] [Tìm Google] từ khoá… ✎" of the open scene. */
export default function SansalePhotoRow({
  photo,
  empty,
  query,
  suggestion,
  busy,
  onPicture,
  onRemove,
  onQuery,
}: {
  /** The scene's own picture, when it has one. */
  photo?: SansalePhoto;
  /** What the scene shows without one. */
  empty: string;
  query?: string | null;
  suggestion: string;
  busy: boolean;
  onPicture: (source: File | string) => void;
  onRemove: () => void;
  onQuery: (query: string | null) => void;
}) {
  const { message } = App.useApp();
  const [editing, setEditing] = useState(false);
  const words = query || suggestion;

  async function paste() {
    try {
      for (const item of await navigator.clipboard.read()) {
        const type = item.types.find((one) => one.startsWith("image/"));
        if (type) return onPicture(new File([await item.getType(type)], "anh-dan", { type }));
        if (item.types.includes("text/plain")) {
          const text = (await (await item.getType("text/plain")).text()).trim();
          if (/^https?:\/\//i.test(text)) return onPicture(text);
        }
      }
      message.info("Bộ nhớ tạm chưa có ảnh hay link ảnh");
    } catch {
      message.info("Nhấn Ctrl+V để dán");
    }
  }

  return (
    <Flex vertical gap={4} data-testid="sansale-photo" id="sansale-photo" tabIndex={-1}>
      <Flex wrap gap={8} align="center">
        <Typography.Text style={{ fontSize: 13 }}>Ảnh:</Typography.Text>
        <Button icon={<SnippetsOutlined />} loading={busy} onClick={() => void paste()}>
          Dán
        </Button>
        <Button icon={<SearchOutlined />} href={searchUrl(words)} target="_blank" rel="noreferrer">
          Tìm Google
        </Button>
        <Upload
          accept="image/png,image/jpeg,image/webp"
          showUploadList={false}
          beforeUpload={(file) => {
            onPicture(file);
            return false;
          }}
        >
          <Button icon={<UploadOutlined />}>Chọn từ máy</Button>
        </Upload>
        {photo && (
          <Button danger icon={<DeleteOutlined />} onClick={onRemove}>
            Xoá ảnh
          </Button>
        )}
        {editing ? (
          <Input
            aria-label="Từ khoá tìm ảnh"
            autoFocus
            maxLength={120}
            defaultValue={words}
            style={{ flex: "1 1 220px" }}
            onBlur={(event) => {
              const typed = event.target.value.trim();
              onQuery(typed && typed !== suggestion ? typed : null);
              setEditing(false);
            }}
            onPressEnter={(event) => event.currentTarget.blur()}
          />
        ) : (
          <Typography.Text type="secondary" style={{ fontSize: 13 }}>
            từ khoá <strong data-testid="sansale-photo-query">{words}</strong>
            <Button
              type="text"
              size="small"
              icon={<EditOutlined />}
              aria-label="Sửa từ khoá"
              onClick={() => setEditing(true)}
            />
          </Typography.Text>
        )}
      </Flex>
      <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="sansale-photo-state">
        {photo
          ? `${photo.width}×${photo.height}${photo.transparent ? " · nền trong suốt" : ""}`
          : `${empty} Có thể nhấn Ctrl+V hoặc kéo thả ảnh vào đây.`}
      </Typography.Text>
      {photo?.warnings.map((warning) => (
        <Typography.Text key={warning} type="warning" style={{ fontSize: 12 }}>
          {warning}
        </Typography.Text>
      ))}
    </Flex>
  );
}

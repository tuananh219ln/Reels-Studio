"use client";

import { DownOutlined, ExclamationCircleFilled, UpOutlined } from "@ant-design/icons";
import { Flex, Tag, Typography } from "antd";
import { useState } from "react";
import { COLORS } from "@/app/theme";

/** From this many warnings the box starts folded to its one summary line; fewer are short enough to show open. */
export const FOLD_FROM = 3;

/** "Có từ cấm: “x”" and "Bình luận ghim có từ cấm: “x”": the prefix and the word, to list one prefix's words together. */
const BANNED = /^(.*?)có từ cấm: “(.+)”$/i;

export type WarningLine = { text: string; words: string[] };

/** The warnings as lines: banned-word warnings with the same prefix become one line with their words listed once. */
export function warningLines(messages: string[]): WarningLine[] {
  const lines: WarningLine[] = [];
  const byPrefix = new Map<string, WarningLine>();
  for (const message of [...new Set(messages)]) {
    const match = BANNED.exec(message);
    if (!match) {
      lines.push({ text: message, words: [] });
      continue;
    }
    const prefix = match[1].trim();
    let line = byPrefix.get(prefix);
    if (!line) {
      line = { text: prefix ? `${prefix} có từ cấm:` : "Từ cấm:", words: [] }; // "Lời đọc có…", "Bình luận ghim có…"
      byPrefix.set(prefix, line);
      lines.push(line);
    }
    if (!line.words.includes(match[2])) line.words.push(match[2]);
  }
  return lines;
}

/**
 * A screen's yellow warnings in one box instead of a yellow box each: "N cảnh báo" and, under it, one line each with
 * a field's banned words listed together. Three or more start folded to a one-line summary; the header folds and
 * opens it. Blocking reasons are not for this box: they stay red and open.
 */
export default function WarningBox({ messages, testId = "warning-box" }: { messages: string[]; testId?: string }) {
  const lines = warningLines(messages);
  const [open, setOpen] = useState(lines.length < FOLD_FROM);
  if (lines.length === 0) return null;
  // One warning is shown as it is, with no header to open.
  if (lines.length === 1) {
    return (
      <Box testId={testId}>
        <Flex gap={8} align="flex-start" style={{ padding: "6px 10px" }}>
          <ExclamationCircleFilled style={{ color: COLORS.warning, marginTop: 4, flex: "none" }} />
          <Line line={lines[0]} />
        </Flex>
      </Box>
    );
  }
  return (
    <Box testId={testId}>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        data-testid={`${testId}-toggle`}
        style={{
          display: "flex",
          alignItems: "center",
          gap: 8,
          width: "100%",
          padding: "6px 10px",
          background: "none",
          border: "none",
          cursor: "pointer",
          textAlign: "left",
          font: "inherit",
        }}
      >
        <ExclamationCircleFilled style={{ color: COLORS.warning, flex: "none" }} />
        <Typography.Text strong style={{ flex: "none" }}>
          {lines.length} cảnh báo
        </Typography.Text>
        <Typography.Text type="secondary" ellipsis style={{ flex: 1, minWidth: 0, fontSize: 13 }}>
          {open ? "" : lines[0].text.replace(/:$/, "")}
        </Typography.Text>
        <Typography.Text type="secondary" style={{ flex: "none", fontSize: 12 }}>
          {open ? <UpOutlined aria-label="Thu gọn" /> : <DownOutlined aria-label="Xem" />}
        </Typography.Text>
      </button>
      {open &&
        lines.map((line) => (
          <div
            key={line.text}
            data-testid="warning-line"
            style={{ borderTop: `1px solid ${COLORS.warningBorder}`, padding: "6px 10px 6px 32px" }}
          >
            <Line line={line} />
          </div>
        ))}
    </Box>
  );
}

function Box({ testId, children }: { testId: string; children: React.ReactNode }) {
  return (
    <div
      data-testid={testId}
      style={{
        border: `1px solid ${COLORS.warningBorder}`,
        background: COLORS.warningBg,
        borderRadius: 8,
        overflow: "hidden",
        width: "100%",
      }}
    >
      {children}
    </div>
  );
}

function Line({ line }: { line: WarningLine }) {
  if (line.words.length === 0) return <Typography.Text>{line.text}</Typography.Text>;
  return (
    <Flex wrap gap={4} align="center" data-testid="warning-banned-words">
      <Typography.Text>{line.text}</Typography.Text>
      {line.words.map((word) => (
        <Tag key={word} style={{ marginInlineEnd: 0, background: "#FFF1B8", borderColor: COLORS.warningBorder }}>
          {word}
        </Tag>
      ))}
    </Flex>
  );
}

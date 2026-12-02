"use client";

import { DownOutlined, ExclamationCircleFilled, UpOutlined } from "@ant-design/icons";
import { Flex, Tag, Typography } from "antd";
import { useState } from "react";
import { COLORS } from "@/app/theme";
import type { SceneIssue } from "@/lib/api";

/** What each field's group is called in the box, in the order the card shows the fields. */
const FIELD_LABELS: Record<string, string> = {
  text: "Chữ trên màn hình",
  voice: "Lời đọc",
  seconds: "Số giây",
  keywords: "Từ khóa tìm ảnh",
  image: "Ảnh",
  video: "Clip",
};
const OTHER = "Khác";

/** From this many warnings the box starts folded to its one summary line; fewer are short enough to show open. */
export const FOLD_FROM = 3;

export type WarningGroup = {
  field: string;
  label: string;
  /** Every warning but the banned words, as the api wrote them. */
  messages: string[];
  /** The field's banned words, each once, listed together on one line. */
  words: string[];
  issues: SceneIssue[];
};

/** A scene's warnings gathered by the field each is about, in the card's field order; a banned word found twice in a
 * field is listed once. */
export function groupWarnings(issues: SceneIssue[]): WarningGroup[] {
  const groups = new Map<string, WarningGroup>();
  for (const issue of issues) {
    const field = issue.field in FIELD_LABELS ? issue.field : "other";
    const group = groups.get(field) ?? {
      field,
      label: FIELD_LABELS[field] ?? OTHER,
      messages: [],
      words: [],
      issues: [],
    };
    groups.set(field, group);
    group.issues.push(issue);
    if (issue.word) {
      if (!group.words.includes(issue.word)) group.words.push(issue.word);
    } else {
      group.messages.push(issue.message);
    }
  }
  const order = [...Object.keys(FIELD_LABELS), "other"];
  return [...groups.values()].sort((a, b) => order.indexOf(a.field) - order.indexOf(b.field));
}

/**
 * A scene's yellow warnings in one box: a group per field with one fix button, the banned words on one line. Three
 * or more start folded to "N cảnh báo" and the fields they are about; red reasons are not here (they stay open).
 */
export default function SceneWarnings({
  issues,
  fix,
}: {
  issues: SceneIssue[];
  /** The group's button: the first of its warnings the card can fix in one step. */
  fix?: (issue: SceneIssue) => React.ReactNode;
}) {
  const [open, setOpen] = useState(issues.length < FOLD_FROM);
  const groups = groupWarnings(issues);
  const summary = groups.map((group) => group.label.toLowerCase()).join(", ");
  return (
    <div
      data-testid="scene-warnings"
      style={{
        border: `1px solid ${COLORS.warningBorder}`,
        background: COLORS.warningBg,
        borderRadius: 8,
        overflow: "hidden",
      }}
    >
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        data-testid="scene-warnings-toggle"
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
          {issues.length} cảnh báo
        </Typography.Text>
        <Typography.Text
          type="secondary"
          ellipsis
          style={{ flex: 1, minWidth: 0, fontSize: 13 }}
          data-testid="scene-warnings-summary"
        >
          {open ? "" : `ở ${summary}`}
        </Typography.Text>
        <Typography.Text type="secondary" style={{ flex: "none", fontSize: 12 }}>
          {open ? <UpOutlined aria-label="Thu gọn" /> : <DownOutlined aria-label="Xem" />}
        </Typography.Text>
      </button>
      {open &&
        groups.map((group) => {
          const button = fix ? group.issues.map(fix).find(Boolean) : null;
          return (
            <Flex
              key={group.field}
              gap={10}
              align="flex-start"
              data-testid="scene-warning"
              style={{ borderTop: `1px solid ${COLORS.warningBorder}`, padding: "6px 10px 6px 32px" }}
            >
              <Flex vertical gap={2} style={{ flex: 1, minWidth: 0 }}>
                <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                  {group.label}
                </Typography.Text>
                {group.messages.map((message) => (
                  <Typography.Text key={message}>{message}</Typography.Text>
                ))}
                {group.words.length > 0 && (
                  <Flex wrap gap={4} align="center" data-testid="scene-banned-words">
                    <Typography.Text>Từ cấm:</Typography.Text>
                    {group.words.map((word) => (
                      <Tag
                        key={word}
                        style={{ marginInlineEnd: 0, background: "#FFF1B8", borderColor: COLORS.warningBorder }}
                      >
                        {word}
                      </Tag>
                    ))}
                  </Flex>
                )}
              </Flex>
              {button && <div style={{ flex: "none" }}>{button}</div>}
            </Flex>
          );
        })}
    </div>
  );
}

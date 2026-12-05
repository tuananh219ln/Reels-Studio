"use client";

import { COLORS } from "@/app/theme";
import { Button, Flex, Popover, Tooltip, Typography } from "antd";
import StatusText, { type StatusTone } from "@/components/StatusText";
import type { QcResult } from "@/lib/api";

type QcStatus = QcResult["status"];

const TONE: Record<QcStatus, StatusTone> = { pass: "success", warn: "warning", fail: "danger" };
// Light fills and borders a step apart, so red, yellow and green read at a glance; the text stays dark on all three.
const TILE: Record<QcStatus, { background: string; border: string }> = {
  fail: { background: COLORS.dangerBg, border: COLORS.dangerBorder },
  warn: { background: COLORS.warningBg, border: COLORS.warningBorder },
  pass: { background: COLORS.successBg, border: COLORS.successBorder },
};
const HINT: Record<QcStatus, string> = {
  fail: "Nên sửa rồi render lại trước khi đăng.",
  warn: "Đăng được, nhưng nên xem lại.",
  pass: "Đạt.",
};
const RANK = { fail: 0, warn: 1, pass: 2 } as const;

/** The QC in the page's header: red or yellow while checks still want a look, green when the MP4 passes; pressing it
 * opens a small list of the checks (worst first), each with its measure and, when it is not green, what to do. The
 * list is only for reading: there is no block of tiles in the side panel. */
export function QcChip({ qc }: { qc: QcResult }) {
  const open = qc.checks.filter((check) => check.status !== "pass").length;
  const checks = [...qc.checks].sort((a, b) => RANK[a.status] - RANK[b.status]);
  return (
    <Popover
      trigger="click"
      placement="bottomLeft"
      title="Kiểm tra MP4"
      content={
        <Flex
          vertical
          gap={6}
          style={{ width: 280 }}
          data-testid="qc-card"
          role="group"
          aria-label="Kiểm tra chất lượng"
        >
          {checks.map((check) => (
            <Flex
              key={check.id + check.label}
              vertical
              data-testid="qc-check"
              data-status={check.status}
              aria-label={`${check.label}: ${check.detail}`}
            >
              <StatusText tone={TONE[check.status]} style={{ fontWeight: 600 }}>
                {check.label}
              </StatusText>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                {check.detail}
                {check.status !== "pass" && ` ${HINT[check.status]}`}
              </Typography.Text>
            </Flex>
          ))}
        </Flex>
      }
    >
      <Button
        size="small"
        type="text"
        data-testid="qc-chip"
        style={{
          background: TILE[qc.status].background,
          border: `1px solid ${TILE[qc.status].border}`,
          borderRadius: 999,
          height: 28,
          fontSize: 13,
        }}
      >
        <StatusText tone={TONE[qc.status]}>
          {open === 0 ? "QC: đạt" : `QC: ${checks[0].label}${open > 1 ? ` và ${open - 1} mục khác` : ""}`}
        </StatusText>
      </Button>
    </Popover>
  );
}

/** The same checks as one thin line in the side panel, for reading: a dot and a name each, the measure in the tooltip,
 * and on the right how many still want a look. */
export function QcStrip({ qc }: { qc: QcResult }) {
  const open = qc.checks.filter((check) => check.status !== "pass").length;
  const checks = [...qc.checks].sort((a, b) => RANK[a.status] - RANK[b.status]);
  return (
    <Flex wrap align="center" gap="2px 12px" data-testid="qc-strip" style={{ fontSize: 12 }}>
      {checks.map((check) => (
        <Tooltip
          key={check.id + check.label}
          title={`${check.detail}${check.status !== "pass" ? ` ${HINT[check.status]}` : ""}`}
        >
          <span data-status={check.status}>
            <StatusText tone={TONE[check.status]}>{check.label}</StatusText>
          </span>
        </Tooltip>
      ))}
      {open > 0 && (
        <Typography.Text type="warning" style={{ marginLeft: "auto", fontSize: 12 }}>
          {open} mục cần sửa
        </Typography.Text>
      )}
    </Flex>
  );
}

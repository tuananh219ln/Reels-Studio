"use client";

import {
  formatDateTime,
  type Department,
  type DepartmentConnection,
  type DepartmentMember,
  type DepartmentPage,
} from "@/lib/api";
import { CrownFilled, MoreOutlined, PlusOutlined, RobotOutlined } from "@ant-design/icons";
import { Avatar, Badge, Button, Dropdown, Flex, Tooltip, Typography } from "antd";
import StatusText, { type StatusTone } from "@/components/StatusText";
import { COLORS } from "@/app/theme";
import Link from "next/link";
import { useState, type CSSProperties, type DragEvent, type ReactNode } from "react";

/** The department seen from above (docs/decisions/2026-12-02-muse-org-chart.md): the director on top with their own
 * assistant, a branch to a chair for each member, two Page boxes under each chair, and empty chairs. */

// The branches and the frame come from the app's palette (src/app/theme.ts), like every other screen.
const LINE = COLORS.primaryBorder;
const ACCENT = COLORS.primary;
const AVATAR_FILL = `linear-gradient(135deg, ${COLORS.brandHover}, ${COLORS.brand})`;
const SEAT_WIDTH = 216;
const TOKEN: Record<DepartmentPage["token"], { status: "success" | "error" | "default"; text: string }> = {
  ok: { status: "success", text: "Token ổn" },
  error: { status: "error", text: "Token lỗi" },
  unchecked: { status: "default", text: "Chưa kiểm tra token" },
};

/** What a dragged Page box carries: the Page and who holds it (null: the director). Read by "Gán Page" slots. */
export const PAGE_DRAG = "application/x-muse-page";
export type DraggedPage = { pageId: number; holderId: number | null };

export function dragPage(event: DragEvent, page: DraggedPage) {
  event.dataTransfer.setData(PAGE_DRAG, JSON.stringify(page));
  event.dataTransfer.effectAllowed = "move";
}

function readDrag(event: DragEvent): DraggedPage | null {
  try {
    const parsed = JSON.parse(event.dataTransfer.getData(PAGE_DRAG)) as DraggedPage;
    return typeof parsed.pageId === "number" ? parsed : null;
  } catch {
    return null;
  }
}

const box: CSSProperties = { background: COLORS.surface, border: `1px solid ${COLORS.border}`, borderRadius: 16 };

type Status = { tone: "ok" | "none" | "expired"; text: string };

/** The connection to Muse a seat shows: the one used last, as the API lists them. */
export function museConnection(connections: DepartmentConnection[]): DepartmentConnection | undefined {
  const muse = connections.filter((row) => row.app === "Muse");
  return [...muse].sort((a, b) => (b.last_used_at ?? "").localeCompare(a.last_used_at ?? ""))[0];
}

export function connectionStatus(connection: DepartmentConnection | undefined, now = Date.now()): Status {
  if (!connection) return { tone: "none", text: "Chưa kết nối Muse" };
  if (new Date(connection.expires_at).getTime() <= now) {
    return { tone: "expired", text: `Hết hạn ngày ${formatDateTime(connection.expires_at).split(" ")[0]}` };
  }
  return {
    tone: "ok",
    text: connection.last_used_at
      ? `Đã kết nối · dùng lần cuối ${formatDateTime(connection.last_used_at)}`
      : "Đã kết nối",
  };
}

const STATUS_TONE: Record<Status["tone"], StatusTone> = { ok: "success", none: "warning", expired: "danger" };

/** The connection as a dot and a word (StatusText), with when it was last used on a second, quieter line. */
function ConnectionStatus({ status }: { status: Status }) {
  const [main, detail] = status.text.split(" · ");
  return (
    <div>
      <StatusText tone={STATUS_TONE[status.tone]}>{main}</StatusText>
      {detail && <div style={{ fontSize: 12, color: COLORS.textSecondary, paddingLeft: 13 }}>{detail}</div>}
    </div>
  );
}

/** Whose name and picture the "Sửa tên và ảnh" box edits: a member, or the director. */
export type Person = {
  id: number;
  name: string;
  initial: string;
  avatar_url: string | null;
  assistant_avatar_url?: string | null;
};
/** Which picture the box edits: the person's own, or that of their Muse assistant. */
export type ProfileKind = "person" | "assistant";

export type OrgChartProps = {
  department: Department;
  onEditProfile: (person: Person, kind?: ProfileKind) => void;
  onAddMember: () => void;
  onGive: (member: DepartmentMember) => void;
  onRecall: (member: DepartmentMember, page: { id: number; name: string }) => void;
  /** A Page dropped on a free slot of `member` (from the director's Pages or another member's seat). */
  onDropPage: (member: DepartmentMember, dragged: DraggedPage) => void;
  onAssign: (member: DepartmentMember) => void;
  onRename: (member: DepartmentMember, connection: DepartmentConnection) => void;
  onRemove: (member: DepartmentMember) => void;
};

export default function OrgChart({
  department,
  onEditProfile,
  onAddMember,
  onGive,
  onRecall,
  onDropPage,
  onAssign,
  onRename,
  onRemove,
}: OrgChartProps) {
  const seats: (DepartmentMember | null)[] = [
    ...department.members,
    ...Array.from({ length: Math.max(0, department.seats - department.members.length) }, () => null),
  ];
  return (
    <div
      data-testid="muse-chart"
      style={{ ...box, background: COLORS.muted, padding: "24px 16px 28px", overflowX: "auto" }}
      aria-label={`Sơ đồ phòng ${department.name}`}
    >
      <div style={{ minWidth: seats.length * (SEAT_WIDTH + 24), display: "flex", flexDirection: "column" }}>
        {department.director && <DirectorRow department={department} onEdit={onEditProfile} />}
        <Vertical height={28} />
        <Flex justify="center" gap={24} align="flex-start">
          {seats.map((member, index) => (
            <div key={member?.id ?? `empty-${index}`} style={{ width: SEAT_WIDTH, position: "relative" }}>
              <Branch first={index === 0} last={index === seats.length - 1} single={seats.length === 1} />
              {member ? (
                <Seat
                  member={member}
                  limit={department.page_limit}
                  onGive={() => onGive(member)}
                  onRecall={(page) => onRecall(member, page)}
                  others={department.members.filter(
                    (other) => other.id !== member.id && other.pages.length < department.page_limit,
                  )}
                  onDropPage={(dragged) => onDropPage(member, dragged)}
                  onMove={(page, to) => onDropPage(to, { pageId: page.id, holderId: member.id })}
                  onAssign={() => onAssign(member)}
                  onEdit={() => onEditProfile(member)}
                  onRename={(connection) => onRename(member, connection)}
                  onRemove={() => onRemove(member)}
                />
              ) : (
                <button
                  type="button"
                  onClick={onAddMember}
                  style={{
                    width: "100%",
                    minHeight: 132,
                    marginTop: 28,
                    border: `2px dashed ${COLORS.border}`,
                    borderRadius: 16,
                    background: "transparent",
                    cursor: "pointer",
                    color: COLORS.textSecondary,
                    font: "inherit",
                  }}
                >
                  <PlusOutlined /> Ghế trống
                  <div style={{ fontSize: 12 }}>Thêm nhân viên</div>
                </button>
              )}
            </div>
          ))}
        </Flex>
      </div>
    </div>
  );
}

function Vertical({ height }: { height: number }) {
  return <div aria-hidden style={{ width: 2, height, background: LINE, alignSelf: "center" }} />;
}

/** The line from the bar above down to one chair: half a bar either side, a stub in the middle. */
function Branch({ first, last, single }: { first: boolean; last: boolean; single: boolean }) {
  return (
    <div aria-hidden style={{ position: "absolute", top: 0, left: 0, right: 0, height: 28 }}>
      {!single && (
        <div
          style={{
            position: "absolute",
            top: 0,
            height: 2,
            background: LINE,
            left: first ? "50%" : -12,
            right: last ? "50%" : -12,
          }}
        />
      )}
      <div style={{ position: "absolute", top: 0, left: "calc(50% - 1px)", width: 2, height: 28, background: LINE }} />
    </div>
  );
}

function DirectorRow({
  department,
  onEdit,
}: {
  department: Department;
  onEdit: (person: Person, kind?: ProfileKind) => void;
}) {
  const director = department.director!;
  const assistants = director.connections ?? [];
  const latest = museConnection(assistants);
  return (
    <Flex justify="center" align="center" wrap={false}>
      <div
        data-testid="muse-director"
        style={{
          background: COLORS.primaryBg,
          border: `1px solid ${COLORS.primaryBorder}`,
          color: COLORS.text,
          borderRadius: 20,
          padding: "16px 20px",
          width: 260,
          textAlign: "center",
          position: "relative",
        }}
      >
        <Dropdown
          trigger={["click"]}
          menu={{ items: [{ key: "edit", label: "Sửa tên và ảnh", onClick: () => onEdit(director) }] }}
        >
          <Button
            type="text"
            aria-label="Thêm tuỳ chọn cho giám đốc"
            icon={<MoreOutlined />}
            style={{ position: "absolute", top: 4, right: 4, width: 44, height: 44 }}
          />
        </Dropdown>
        <div style={{ position: "relative", display: "inline-block" }}>
          <Avatar
            size={52}
            src={director.avatar_url ?? undefined}
            style={{ background: AVATAR_FILL, color: COLORS.brandInk }}
          >
            {director.initial}
          </Avatar>
          <CrownFilled
            aria-hidden
            style={{
              position: "absolute",
              top: -14,
              left: "50%",
              transform: "translateX(-50%)",
              color: COLORS.warning,
              fontSize: 20,
            }}
          />
        </div>
        <div style={{ fontSize: 11, letterSpacing: 1, color: ACCENT, marginTop: 6 }}>GIÁM ĐỐC</div>
        <div style={{ fontWeight: 600 }}>{director.name}</div>
        <div style={{ fontSize: 12, color: COLORS.textSecondary }}>{director.email}</div>
        <Flex gap={6} justify="center" wrap style={{ marginTop: 8 }}>
          <Chip>{director.pages ?? 0} Page đang giữ</Chip>
          <Chip>{department.members.length} nhân viên</Chip>
        </Flex>
      </div>
      <div aria-hidden style={{ width: 40, height: 2, background: LINE }} />
      <div data-testid="muse-assistant" style={{ ...box, padding: "12px 14px", width: 220, position: "relative" }}>
        <Dropdown
          trigger={["click"]}
          menu={{ items: [{ key: "edit", label: "Đổi ảnh trợ lý", onClick: () => onEdit(director, "assistant") }] }}
        >
          <Button
            type="text"
            aria-label="Đổi ảnh trợ lý"
            icon={<MoreOutlined />}
            style={{ position: "absolute", top: 2, right: 2, width: 44, height: 44 }}
          />
        </Dropdown>
        <Avatar
          size={40}
          src={director.assistant_avatar_url ?? undefined}
          icon={<RobotOutlined />}
          style={{ background: AVATAR_FILL, color: COLORS.brandInk }}
        />
        <div style={{ fontSize: 11, letterSpacing: 1, color: COLORS.textSecondary }}>TRỢ LÝ RIÊNG</div>
        <Typography.Text strong ellipsis style={{ display: "block" }}>
          {latest ? latest.label || latest.app : "Muse của bạn"}
          {assistants.length > 1 && <span style={{ fontWeight: 400 }}> +{assistants.length - 1}</span>}
        </Typography.Text>
        <ConnectionStatus status={connectionStatus(latest)} />
        {!latest && (
          <div style={{ marginTop: 4 }}>
            <Link href="/settings/mcp">Cách kết nối</Link>
          </div>
        )}
      </div>
    </Flex>
  );
}

function Chip({ children }: { children: ReactNode }) {
  return (
    <span
      style={{
        background: COLORS.surface,
        border: `1px solid ${COLORS.border}`,
        borderRadius: 999,
        padding: "2px 10px",
        fontSize: 12,
      }}
    >
      {children}
    </span>
  );
}

function Seat({
  member,
  limit,
  onGive,
  onRecall,
  others,
  onDropPage,
  onMove,
  onAssign,
  onEdit,
  onRename,
  onRemove,
}: {
  member: DepartmentMember;
  limit: number;
  onGive: () => void;
  onRecall: (page: { id: number; name: string }) => void;
  /** The other members with room for one more Page: where a Page box can be moved to. */
  others: DepartmentMember[];
  onDropPage: (dragged: DraggedPage) => void;
  onMove: (page: { id: number; name: string }, to: DepartmentMember) => void;
  onAssign: () => void;
  onEdit: () => void;
  onRename: (connection: DepartmentConnection) => void;
  onRemove: () => void;
}) {
  const connection = museConnection(member.connections);
  const status = connectionStatus(connection);
  const { pending, doing, done } = member.tasks;
  const menu = [
    { key: "edit", label: "Sửa tên và ảnh", onClick: onEdit },
    ...(connection ? [{ key: "rename", label: "Đổi tên kết nối", onClick: () => onRename(connection) }] : []),
    { key: "remove", label: "Bớt khỏi phòng", danger: true, onClick: onRemove },
  ];
  return (
    <div data-testid={`muse-seat-${member.id}`} style={{ marginTop: 28 }}>
      <div style={{ ...box, borderTop: `3px solid ${ACCENT}`, padding: 14, position: "relative" }}>
        <Dropdown menu={{ items: menu }} trigger={["click"]}>
          <Button
            type="text"
            aria-label={`Thêm tuỳ chọn cho ${member.name}`}
            icon={<MoreOutlined />}
            style={{ position: "absolute", top: 4, right: 4, width: 44, height: 44 }}
          />
        </Dropdown>
        <Avatar src={member.avatar_url ?? undefined} style={{ background: ACCENT, color: COLORS.brandInk }}>
          {member.initial}
        </Avatar>
        <div style={{ fontSize: 11, letterSpacing: 1, color: ACCENT }}>NHÂN VIÊN</div>
        <Typography.Text strong ellipsis style={{ display: "block" }}>
          {connection?.label || member.name}
        </Typography.Text>
        <Typography.Text type="secondary" ellipsis style={{ display: "block", fontSize: 12 }}>
          {member.email}
        </Typography.Text>
        <div style={{ margin: "8px 0 4px" }}>
          <ConnectionStatus status={status} />
          {status.tone === "none" && (
            <>
              {" "}
              <Link href="/settings/mcp" style={{ fontSize: 12 }}>
                Cách kết nối
              </Link>
            </>
          )}
        </div>
        <div style={{ fontSize: 13 }}>
          {member.videos.made} làm · {member.videos.scheduled} hẹn · {member.videos.published} đăng
        </div>
        {pending + doing + done > 0 && (
          <div style={{ fontSize: 12, color: COLORS.textSecondary }}>
            Việc: {pending} chờ · {doing} đang làm · {done} xong
          </div>
        )}
        <Button block style={{ marginTop: 8, minHeight: 44 }} onClick={onAssign}>
          Giao việc
        </Button>
      </div>
      <Vertical height={14} />
      <Flex vertical gap={8}>
        {Array.from({ length: limit }, (_, slot) => member.pages[slot]).map((page, slot) =>
          page ? (
            <PageBox
              key={page.id}
              page={page}
              holderId={member.id}
              others={others}
              onRecall={() => onRecall(page)}
              onMove={(to) => onMove(page, to)}
            />
          ) : (
            <DropSlot key={`slot-${slot}`} label={`Gán Page ${slot + 1}`} onGive={onGive} onDropPage={onDropPage} />
          ),
        )}
      </Flex>
    </div>
  );
}

/** A free "Gán Page" slot: a click opens the picker; a Page box dropped on it asks to give or move that Page here. */
function DropSlot({
  label,
  onGive,
  onDropPage,
}: {
  label: string;
  onGive: () => void;
  onDropPage: (dragged: DraggedPage) => void;
}) {
  const [over, setOver] = useState(false);
  return (
    <div
      data-testid="muse-drop-slot"
      onDragOver={(event) => {
        if (!event.dataTransfer.types.includes(PAGE_DRAG)) return;
        event.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(event) => {
        event.preventDefault();
        setOver(false);
        const dragged = readDrag(event);
        if (dragged) onDropPage(dragged);
      }}
    >
      <Button
        block
        type="dashed"
        icon={<PlusOutlined />}
        style={{
          minHeight: 44,
          borderColor: over ? ACCENT : undefined,
          background: over ? COLORS.primaryBg : undefined,
        }}
        onClick={onGive}
      >
        {over ? "Thả Page vào đây" : label}
      </Button>
    </div>
  );
}

function PageBox({
  page,
  holderId,
  others,
  onRecall,
  onMove,
}: {
  page: DepartmentPage;
  holderId: number;
  others: DepartmentMember[];
  onRecall: () => void;
  onMove: (to: DepartmentMember) => void;
}) {
  const items = [
    { key: "recall", label: "Thu hồi", onClick: onRecall },
    ...others.map((other) => ({
      key: `move-${other.id}`,
      label: `Chuyển cho ${other.name}`,
      onClick: () => onMove(other),
    })),
  ];
  return (
    <Flex
      align="center"
      gap={8}
      draggable
      data-testid={`muse-page-box-${page.id}`}
      onDragStart={(event) => dragPage(event, { pageId: page.id, holderId })}
      style={{ ...box, borderRadius: 12, padding: "6px 4px 6px 10px", minHeight: 44, cursor: "grab" }}
    >
      <Avatar size={28} src={page.picture_url ?? undefined}>
        {page.name.slice(0, 1)}
      </Avatar>
      <Typography.Text ellipsis style={{ flex: 1 }}>
        {page.name}
      </Typography.Text>
      <Tooltip title={page.token_error ?? TOKEN[page.token].text}>
        <Badge status={TOKEN[page.token].status} aria-label={TOKEN[page.token].text} />
      </Tooltip>
      <Dropdown menu={{ items }} trigger={["click"]}>
        <Button type="text" aria-label={`Tuỳ chọn Page ${page.name}`} icon={<MoreOutlined />} />
      </Dropdown>
    </Flex>
  );
}

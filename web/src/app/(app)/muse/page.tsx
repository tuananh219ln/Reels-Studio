"use client";

import EmptyState from "@/components/EmptyState";
import FormDrawer from "@/components/FormDrawer";
import GuideButton from "@/components/GuideButton";
import OrgChart, { dragPage, type DraggedPage, type Person, type ProfileKind } from "@/components/muse/OrgChart";
import PageHeader from "@/components/PageHeader";
import UserAvatar from "@/components/UserAvatar";
import {
  ApiError,
  api,
  formatDateTime,
  upload,
  type Department,
  type DepartmentConnection,
  type DepartmentPage,
  type DepartmentMember,
  type DepartmentPageRow,
  type Departments,
  type Fanpage,
  type PageHandover,
  type MuseTask,
  type MuseTaskKind,
  type MuseTaskStatus,
} from "@/lib/api";
import { usePolling } from "@/lib/polling";
import { EditOutlined, MoreOutlined, PlusOutlined } from "@ant-design/icons";
import {
  App,
  Avatar,
  Badge,
  Button,
  Card,
  Col,
  Dropdown,
  Flex,
  Form,
  Grid,
  Input,
  InputNumber,
  Modal,
  Progress,
  Row,
  Segmented,
  Select,
  Space,
  Statistic,
  Table,
  Tag,
  Tooltip,
  Typography,
} from "antd";
import { useCallback, useEffect, useState, type ClipboardEvent } from "react";

const REFRESH_MS = 60_000;

const TOKEN: Record<"ok" | "error" | "unchecked", { status: "success" | "error" | "default"; text: string }> = {
  ok: { status: "success", text: "Token ổn" },
  error: { status: "error", text: "Token lỗi" },
  unchecked: { status: "default", text: "Chưa kiểm tra token" },
};

type NewMember = { email: string; name: string; password: string };

const KIND_OPTIONS: { value: MuseTaskKind; label: string }[] = [
  { value: "make_videos", label: "Làm video" },
  { value: "fill_footage", label: "Bổ sung tư liệu" },
  { value: "fix_video", label: "Sửa video" },
  { value: "custom", label: "Việc khác" },
];
const STATUS: Record<MuseTaskStatus, { color: string; text: string }> = {
  pending: { color: "gold", text: "Chờ làm" },
  doing: { color: "blue", text: "Đang làm" },
  done: { color: "green", text: "Xong" },
  cancelled: { color: "default", text: "Đã huỷ" },
};

/** "Muse": the director's department, one card per member with their Pages and what they made
 * (docs/decisions/2026-12-02-departments.md). A member sees only their own card. */
export default function MusePage() {
  const { message, modal } = App.useApp();
  const [data, setData] = useState<Departments | null>(null);
  const [adding, setAdding] = useState<Department | null>(null);
  const [giving, setGiving] = useState<{ department: Department; member: DepartmentMember } | null>(null);
  const [naming, setNaming] = useState(false);
  const [tasks, setTasks] = useState<MuseTask[]>([]);
  const [maps, setMaps] = useState<Record<number, DepartmentPageRow[]>>({});
  const [view, setView] = useState<"chart" | "muse" | "pages">("chart");
  const [seating, setSeating] = useState<Department | null>(null);
  const wide = Grid.useBreakpoint().md ?? true;
  const [assigning, setAssigning] = useState<DepartmentMember | null>(null);
  const [profile, setProfile] = useState<{ department: Department; person: Person; kind: ProfileKind } | null>(null);

  const load = useCallback(async () => {
    try {
      const [departments, list] = await Promise.all([api<Departments>("/departments"), api<MuseTask[]>("/muse-tasks")]);
      const rows = await Promise.all(
        departments.departments.map((department) =>
          api<DepartmentPageRow[]>(`/departments/${department.id}/pages`).then(
            (found) => [department.id, found] as const,
          ),
        ),
      );
      setData(departments);
      setTasks(list);
      setMaps(Object.fromEntries(rows));
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    }
  }, [message]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- the first load of the page
    void load();
  }, [load]);
  usePolling(load, REFRESH_MS);

  async function act(run: () => Promise<unknown>, done: string) {
    try {
      await run();
      message.success(done);
      await load();
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    }
  }

  /** "Thu hồi": reads what the move does, asks, then takes the Page back to the director. */
  async function recall(department: Department, member: DepartmentMember, page: { id: number; name: string }) {
    const base = `/departments/${department.id}/members/${member.id}/pages/${page.id}`;
    try {
      const preview = await api<PageHandover>(`${base}/handover?recall=true`);
      confirmHandover(modal, preview, "Thu hồi Page", () => act(() => api(base, "DELETE"), "Đã thu hồi Page"));
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    }
  }

  /** Reads what the move does, asks, and only then gives the Page (a drawer, the chart and the free Pages all use it). */
  async function give(department: Department, member: DepartmentMember, pageId: number, after?: () => void) {
    const base = `/departments/${department.id}/members/${member.id}/pages`;
    try {
      const preview = await api<PageHandover>(`${base}/${pageId}/handover`);
      confirmHandover(modal, preview, "Gán Page", () =>
        act(() => api(base, "POST", { fanpage_id: pageId }), "Đã gán Page").then(after),
      );
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    }
  }

  /** Moves a Page straight from one member to another, after the same confirmation as a give. */
  async function move(department: Department, from: DepartmentMember, pageId: number, to: DepartmentMember) {
    const base = `/departments/${department.id}/members/${from.id}/pages/${pageId}`;
    try {
      const preview = await api<PageHandover>(`${base}/handover?to=${to.id}`);
      confirmHandover(modal, preview, "Chuyển Page", () =>
        act(() => api(`${base}/move`, "POST", { to_user_id: to.id }), "Đã chuyển Page"),
      );
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    }
  }

  /** A Page box dropped on a member's free slot: given if the director held it, moved if another member did. */
  function dropPage(department: Department, to: DepartmentMember, dragged: DraggedPage) {
    if (dragged.holderId === null) return void give(department, to, dragged.pageId);
    const from = department.members.find((member) => member.id === dragged.holderId);
    if (from && from.id !== to.id) void move(department, from, dragged.pageId, to);
  }

  function rename(department: Department, member: DepartmentMember, connection: DepartmentConnection) {
    let label = connection.label;
    modal.confirm({
      title: "Đổi tên kết nối",
      content: <Input defaultValue={label} maxLength={60} onChange={(e) => (label = e.target.value)} />,
      okText: "Lưu",
      cancelText: "Không",
      onOk: () =>
        act(
          () =>
            api(`/departments/${department.id}/members/${member.id}/connections/${connection.id}`, "PATCH", { label }),
          "Đã đổi tên kết nối",
        ),
    });
  }

  function remove(department: Department, member: DepartmentMember) {
    modal.confirm({
      title: `Bớt ${member.name} khỏi phòng?`,
      content: "Page và video của họ vẫn giữ nguyên.",
      okText: "Bớt khỏi phòng",
      okButtonProps: { danger: true },
      cancelText: "Không",
      onOk: () => act(() => api(`/departments/${department.id}/members/${member.id}`, "DELETE"), "Đã bớt khỏi phòng"),
    });
  }

  const director = data?.is_director ?? false;
  const mode = view === "chart" && !(director && wide) ? "muse" : view;

  return (
    <>
      <PageHeader
        title="Muse"
        description="Các thành viên trong phòng của bạn: mỗi người tối đa 2 Page, kèm số video họ đã làm và đăng."
        actions={
          <>
            <GuideButton screen="muse" />
            {director && data && data.departments.length === 0 && (
              <Button type="primary" icon={<PlusOutlined />} onClick={() => setNaming(true)}>
                Tạo phòng
              </Button>
            )}
            {director && data && data.departments.length > 0 && (
              <Dropdown
                trigger={["click"]}
                menu={{ items: [{ key: "new", label: "Tạo phòng", onClick: () => setNaming(true) }] }}
              >
                <Button aria-label="Thêm tuỳ chọn" icon={<MoreOutlined />} />
              </Dropdown>
            )}
          </>
        }
      />
      {data && data.departments.length > 0 && (
        <Segmented
          style={{ marginBottom: 16 }}
          value={mode}
          onChange={setView}
          options={[
            ...(director && wide ? [{ value: "chart" as const, label: "Sơ đồ" }] : []),
            { value: "muse" as const, label: "Danh sách" },
            { value: "pages" as const, label: "Theo Page" },
          ]}
        />
      )}
      {data && data.departments.length === 0 && (
        <EmptyState
          description={
            data.is_director ? "Chưa có phòng nào. Bấm “Tạo phòng” để bắt đầu." : "Bạn chưa thuộc phòng nào."
          }
        />
      )}
      {data?.departments.map((department) => (
        <section key={department.id} style={{ marginBottom: 28 }}>
          <Flex align="center" justify="space-between" wrap gap={8} style={{ marginBottom: 12 }}>
            <div>
              {director && (
                <Typography.Text type="secondary" style={{ fontSize: 12, letterSpacing: 1 }}>
                  SƠ ĐỒ PHÒNG
                </Typography.Text>
              )}
              <Typography.Title
                level={3}
                style={{ margin: 0 }}
                editable={
                  director
                    ? {
                        icon: <EditOutlined aria-label="Đổi tên phòng" />,
                        tooltip: "Đổi tên phòng",
                        onChange: (name) =>
                          name.trim() && name !== department.name
                            ? void act(
                                () => api(`/departments/${department.id}`, "PATCH", { name }),
                                "Đã đổi tên phòng",
                              )
                            : undefined,
                      }
                    : false
                }
              >
                {department.name}
              </Typography.Title>
              {!director && department.director && (
                <Typography.Text type="secondary">Giám đốc: {department.director.name}</Typography.Text>
              )}
            </div>
            {director && (
              <Space wrap>
                <Button onClick={() => setSeating(department)}>
                  Số ghế: {department.members.length}/{department.seats}
                </Button>
                <Button type="primary" icon={<PlusOutlined />} onClick={() => setAdding(department)}>
                  Thêm nhân viên
                </Button>
              </Space>
            )}
          </Flex>
          {director && department.totals && mode !== "pages" && <Totals department={department} />}
          {mode === "pages" ? (
            <PageMap rows={maps[department.id] ?? []} />
          ) : mode === "chart" ? (
            <>
              <OrgChart
                department={department}
                onEditProfile={(person, kind = "person") => setProfile({ department, person, kind })}
                onAddMember={() => setAdding(department)}
                onGive={(member) => setGiving({ department, member })}
                onRecall={(member, page) => void recall(department, member, page)}
                onDropPage={(member, dragged) => dropPage(department, member, dragged)}
                onAssign={setAssigning}
                onRename={(member, connection) => rename(department, member, connection)}
                onRemove={(member) => remove(department, member)}
              />
              <FreePages department={department} onGive={(member, page) => void give(department, member, page.id)} />
            </>
          ) : (
            <Row gutter={[16, 16]}>
              {department.members.map((member) => (
                <Col key={member.id} xs={24} md={12} xl={8}>
                  <MemberCard
                    member={member}
                    limit={department.page_limit}
                    director={data.is_director}
                    onGive={() => setGiving({ department, member })}
                    onRecall={(page) => void recall(department, member, page)}
                    onAssign={() => setAssigning(member)}
                    onEdit={() => setProfile({ department, person: member, kind: "person" })}
                    onRename={(connectionId, label) =>
                      act(
                        () =>
                          api(
                            `/departments/${department.id}/members/${member.id}/connections/${connectionId}`,
                            "PATCH",
                            {
                              label,
                            },
                          ),
                        "Đã đổi tên kết nối",
                      )
                    }
                    onRemove={() => remove(department, member)}
                  />
                </Col>
              ))}
            </Row>
          )}
        </section>
      ))}
      {tasks.length > 0 && (
        <section style={{ marginBottom: 28 }}>
          <Typography.Title level={4}>Việc đã giao</Typography.Title>
          <TaskTable
            tasks={tasks}
            director={data?.is_director ?? false}
            onUpdate={(task, status, result) =>
              act(() => api(`/muse-tasks/${task.id}`, "PATCH", { status, result }), "Đã cập nhật việc")
            }
          />
        </section>
      )}
      <AssignDrawer
        member={assigning}
        onClose={() => setAssigning(null)}
        onDone={async () => {
          setAssigning(null);
          await load();
        }}
      />
      <ProfileModal
        target={profile}
        onClose={() => setProfile(null)}
        onDone={async () => {
          setProfile(null);
          await load();
        }}
      />
      <SeatsModal
        department={seating}
        onClose={() => setSeating(null)}
        onDone={async () => {
          setSeating(null);
          await load();
        }}
      />
      <NameDrawer
        open={naming}
        onClose={() => setNaming(false)}
        onSave={(name) => act(() => api("/departments", "POST", { name }), "Đã tạo phòng").then(() => setNaming(false))}
      />
      <AddMemberDrawer
        department={adding}
        onClose={() => setAdding(null)}
        onDone={async () => {
          setAdding(null);
          await load();
        }}
      />
      <GivePageDrawer
        target={giving}
        onGive={give}
        onClose={() => setGiving(null)}
        onDone={async () => {
          setGiving(null);
          await load();
        }}
      />
    </>
  );
}

function MemberCard({
  member,
  limit,
  director,
  onGive,
  onRecall,
  onAssign,
  onEdit,
  onRename,
  onRemove,
}: {
  member: DepartmentMember;
  limit: number;
  director: boolean;
  onGive: () => void;
  onRecall: (page: { id: number; name: string }) => void;
  onAssign: () => void;
  onEdit: () => void;
  onRename: (connectionId: number, label: string) => void;
  onRemove: () => void;
}) {
  const full = member.pages.length >= limit;
  const counts: [string, number][] = [
    ["làm", member.videos.made],
    ["render", member.videos.rendered],
    ["hẹn", member.videos.scheduled],
    ["đăng", member.videos.published],
  ];
  return (
    <Card
      data-testid={`muse-card-${member.id}`}
      title={
        <Flex align="center" gap={10}>
          <UserAvatar initial={member.initial} src={member.avatar_url} />
          <div>
            <div>{member.name}</div>
            <Typography.Text type="secondary" style={{ fontSize: 12, fontWeight: 400 }}>
              {member.email}
            </Typography.Text>
          </div>
        </Flex>
      }
      extra={
        director && (
          <Dropdown
            trigger={["click"]}
            menu={{
              items: [
                { key: "edit", label: "Sửa tên và ảnh", onClick: onEdit },
                { key: "remove", label: "Bớt khỏi phòng", danger: true, onClick: onRemove },
              ],
            }}
          >
            <Button type="text" aria-label={`Thêm tuỳ chọn cho ${member.name}`} icon={<MoreOutlined />} />
          </Dropdown>
        )
      }
    >
      <Space direction="vertical" size={8} style={{ width: "100%" }}>
        {member.pages.map((page) => (
          <Flex key={page.id} justify="space-between" align="center" gap={8}>
            <Typography.Text ellipsis>{page.name}</Typography.Text>
            <Flex align="center" gap={8}>
              <Tooltip title={page.token_error ?? TOKEN[page.token].text}>
                <Badge status={TOKEN[page.token].status} text={TOKEN[page.token].text} />
              </Tooltip>
              {director && (
                <Button size="small" type="link" onClick={() => onRecall(page)}>
                  Thu hồi
                </Button>
              )}
            </Flex>
          </Flex>
        ))}
        {director && (
          <Tooltip title={full ? `Đã đủ ${limit} Page` : undefined}>
            <Button size="small" icon={<PlusOutlined />} disabled={full} onClick={onGive}>
              Gán Page ({member.pages.length}/{limit})
            </Button>
          </Tooltip>
        )}
        {member.connections.length === 0 ? (
          <Typography.Text type="secondary">Chưa kết nối Muse</Typography.Text>
        ) : (
          member.connections.map((connection) => (
            <Flex key={connection.id} justify="space-between" align="center" gap={8} wrap>
              <Typography.Text
                editable={
                  director
                    ? {
                        text: connection.label,
                        tooltip: "Đặt tên kết nối",
                        onChange: (value) => onRename(connection.id, value),
                      }
                    : false
                }
              >
                {connection.label || connection.app}
              </Typography.Text>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                {connection.last_used_at ? `Dùng ${formatDateTime(connection.last_used_at)}` : "Chưa dùng"} · hết hạn{" "}
                {formatDateTime(connection.expires_at)}
              </Typography.Text>
            </Flex>
          ))
        )}
        <Typography.Text type="secondary">
          {member.muse_use.percent === null
            ? "Chưa có video trong 30 ngày"
            : `Muse làm ${member.muse_use.muse}/${member.muse_use.videos} video (${member.muse_use.percent}%) trong 30 ngày`}
        </Typography.Text>
        <Flex gap={6} wrap align="center">
          <Tag color="gold">Chờ: {member.tasks.pending}</Tag>
          <Tag color="blue">Đang làm: {member.tasks.doing}</Tag>
          <Tag color="green">Xong: {member.tasks.done}</Tag>
          {director && (
            <Button size="small" type="primary" ghost icon={<PlusOutlined />} onClick={onAssign}>
              Giao việc
            </Button>
          )}
        </Flex>
        <Typography.Text>{counts.map(([label, value]) => `${value} ${label}`).join(" · ")}</Typography.Text>
      </Space>
    </Card>
  );
}

function NameDrawer({
  open,
  onClose,
  onSave,
}: {
  open: boolean;
  onClose: () => void;
  onSave: (name: string) => Promise<unknown>;
}) {
  const [form] = Form.useForm<{ name: string }>();
  return (
    <FormDrawer title="Tạo phòng" open={open} onClose={onClose} onOk={() => form.submit()} okText="Tạo" destroyOnHidden>
      <Form form={form} layout="vertical" requiredMark={false} onFinish={(values) => onSave(values.name)}>
        <Form.Item
          label="Tên phòng"
          name="name"
          rules={[{ required: true, whitespace: true, message: "Nhập tên phòng" }]}
        >
          <Input maxLength={60} placeholder="Phòng Muse" />
        </Form.Item>
      </Form>
    </FormDrawer>
  );
}

function AddMemberDrawer({
  department,
  onClose,
  onDone,
}: {
  department: Department | null;
  onClose: () => void;
  onDone: () => Promise<void>;
}) {
  const { message } = App.useApp();
  const [form] = Form.useForm<NewMember>();
  const [busy, setBusy] = useState(false);

  async function submit(values: NewMember) {
    if (!department) return;
    setBusy(true);
    try {
      await api(`/departments/${department.id}/members`, "POST", values);
      message.success("Đã thêm nhân viên");
      await onDone();
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <FormDrawer
      title={`Thêm nhân viên vào ${department?.name ?? ""}`}
      open={department !== null}
      onClose={onClose}
      onOk={() => form.submit()}
      okText="Thêm"
      confirmLoading={busy}
      destroyOnHidden
    >
      <Form form={form} layout="vertical" requiredMark={false} onFinish={submit}>
        <Form.Item label="Email" name="email" rules={[{ required: true, message: "Nhập email" }]}>
          <Input type="email" placeholder="muse@doi.vn" />
        </Form.Item>
        <Form.Item
          label="Tên"
          name="name"
          rules={[{ required: true, whitespace: true, message: "Tên phải từ 1 đến 60 ký tự" }]}
        >
          <Input maxLength={60} />
        </Form.Item>
        <Form.Item
          label="Mật khẩu tạm"
          name="password"
          rules={[
            { required: true, message: "Nhập mật khẩu tạm" },
            { min: 8, message: "Mật khẩu phải có ít nhất 8 ký tự" },
          ]}
          extra="Gửi mật khẩu này cho nhân viên; họ phải đổi ở lần đăng nhập đầu."
        >
          <Input.Password autoComplete="new-password" />
        </Form.Item>
      </Form>
    </FormDrawer>
  );
}

const pageOption = (page: Fanpage) => ({ value: page.id, label: page.name });

/** The confirmation before a Page changes hands: what goes with it, what stays, and the videos whose products no longer
 * fit its new owner (docs/decisions/2026-12-02-director-moves-pages.md). */
/** "Sửa tên và ảnh" of a member or of the director (docs/decisions/2026-12-02-member-avatar.md): the name, and a picture
 * chosen from the computer (cut to a square on the server) or taken off. */
function ProfileModal({
  target,
  onClose,
  onDone,
}: {
  target: { department: Department; person: Person; kind: ProfileKind } | null;
  onClose: () => void;
  onDone: () => Promise<void>;
}) {
  const { message } = App.useApp();
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [removing, setRemoving] = useState(false);
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const person = target?.person;
  const id = person?.id;
  const assistant = target?.kind === "assistant";
  const current = (assistant ? person?.assistant_avatar_url : person?.avatar_url) ?? null;

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- the box opens on a person: start from their own name
    setName(person?.name ?? "");
    setFile(null);
    setLink(null);
    setRemoving(false);
  }, [id, person?.name]);

  useEffect(() => {
    if (!file) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- no file chosen: no preview
      setPreview(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  async function save() {
    if (!target || !person) return;
    const base = `/departments/${target.department.id}/members/${person.id}`;
    const picture = `${base}/${assistant ? "assistant-avatar" : "avatar"}`;
    setBusy(true);
    try {
      if (!assistant && name.trim() && name.trim() !== person.name) await api(base, "PATCH", { name });
      if (file) await upload(picture, file);
      else if (link) await api(`${picture}/link`, "POST", { url: link });
      else if (removing) await api(picture, "DELETE");
      message.success(assistant ? "Đã lưu ảnh trợ lý" : "Đã lưu hồ sơ");
      await onDone();
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  /** What was pasted: a picture in the clipboard becomes the file, a web link is kept for the server to fetch. */
  function take(image: File | null, text: string) {
    if (image) {
      setFile(image);
      setLink(null);
    } else if (/^https?:\/\/\S+$/i.test(text.trim())) {
      setFile(null);
      setLink(text.trim());
    } else {
      message.warning("Trong clipboard chưa có ảnh hoặc link ảnh");
      return;
    }
    setRemoving(false);
  }

  /** The "Dán" button: reads the clipboard (a copied picture, else copied text). Ctrl+V does the same without asking. */
  async function paste() {
    try {
      for (const item of await navigator.clipboard.read()) {
        const type = item.types.find((kind) => kind.startsWith("image/"));
        if (type) {
          const blob = await item.getType(type);
          return take(new File([blob], `dan.${type.split("/")[1]}`, { type }), "");
        }
      }
      take(null, await navigator.clipboard.readText());
    } catch {
      message.info("Trình duyệt không cho đọc clipboard, hãy bấm Ctrl+V trong hộp này");
    }
  }

  function onPaste(event: ClipboardEvent<HTMLDivElement>) {
    if (event.target instanceof HTMLInputElement) return; // pasting a name is not a picture
    const image = Array.from(event.clipboardData.files).find((item) => item.type.startsWith("image/")) ?? null;
    event.preventDefault();
    take(image, event.clipboardData.getData("text"));
  }

  const shown = removing && !file && !link ? null : (preview ?? link ?? current);
  return (
    <Modal
      open={target !== null}
      title={assistant ? "Đổi ảnh trợ lý" : "Sửa tên và ảnh"}
      okText="Lưu"
      cancelText="Không"
      confirmLoading={busy}
      okButtonProps={{ disabled: !assistant && !name.trim() }}
      onOk={() => void save()}
      onCancel={onClose}
      destroyOnHidden
    >
      <Flex vertical gap={16} data-testid="profile-modal" onPaste={onPaste}>
        <Flex align="center" gap={16}>
          <UserAvatar initial={person?.initial ?? ""} src={shown} size={72} />
          <Flex vertical gap={8}>
            <Flex gap={8} wrap>
              <Button onClick={() => document.getElementById("profile-file")?.click()}>Chọn ảnh từ máy</Button>
              <Button data-testid="profile-paste" onClick={() => void paste()}>
                Dán ảnh hoặc link
              </Button>
            </Flex>
            {link && (
              <Typography.Text type="secondary" ellipsis style={{ fontSize: 12, maxWidth: 260 }}>
                Lấy ảnh từ: {link}
              </Typography.Text>
            )}
            {(current || file || link) && !removing && (
              <Button
                type="link"
                danger
                style={{ padding: 0 }}
                onClick={() => {
                  setFile(null);
                  setLink(null);
                  setRemoving(true);
                }}
              >
                Bỏ ảnh
              </Button>
            )}
            <input
              id="profile-file"
              data-testid="profile-file"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              hidden
              onChange={(event) => {
                setFile(event.target.files?.[0] ?? null);
                setLink(null);
                setRemoving(false);
                event.target.value = "";
              }}
            />
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              JPG, PNG hoặc WebP, tối đa 5 MB, cắt vuông ở giữa. Copy ảnh hoặc link rồi bấm Dán (hoặc Ctrl+V).
            </Typography.Text>
          </Flex>
        </Flex>
        {!assistant && (
          <div>
            <Typography.Text strong>Tên</Typography.Text>
            <Input value={name} maxLength={60} onChange={(event) => setName(event.target.value)} />
          </div>
        )}
      </Flex>
    </Modal>
  );
}

function confirmHandover(
  modal: ReturnType<typeof App.useApp>["modal"],
  preview: PageHandover,
  okText: string,
  onOk: () => void | Promise<unknown>,
) {
  modal.confirm({
    title: `${okText}: “${preview.page}”`,
    width: 560,
    okText,
    cancelText: "Không",
    content: (
      <Space direction="vertical" size={8}>
        <Typography.Text>
          {preview.from ?? "Chưa có chủ"} → <b>{preview.to}</b>
        </Typography.Text>
        <Typography.Text>
          <b>Đi theo Page:</b> token Facebook, nhóm chủ đề, giờ đăng, bộ bình luận, liên kết Instagram, logo.{" "}
          {preview.scheduled} bài đã hẹn và {preview.queued} video trong hàng chờ giữ nguyên lịch.
        </Typography.Text>
        <Typography.Text>
          <b>Ở lại với {preview.from ?? "người cũ"}:</b> các video, bài và số liệu đã làm
          {preview.cleared.length > 0
            ? `; ${preview.cleared.join(", ")} gắn với Page bị gỡ, ${preview.to} tự chọn lại của mình`
            : ""}
          .
        </Typography.Text>
        {preview.affected_total > 0 && (
          <div>
            <Typography.Text type="warning">
              {preview.affected_total} video/bài có sản phẩm không thuộc kho của {preview.to}: link sản phẩm đó không
              được ghi vào bình luận, video trong hàng chờ sẽ chờ tới khi đổi sản phẩm.
            </Typography.Text>
            <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
              {preview.affected.map((row) => (
                <li key={`${row.kind}-${row.id}`}>
                  {row.title} ({row.products.join(", ")})
                </li>
              ))}
            </ul>
          </div>
        )}
      </Space>
    ),
    onOk,
  });
}

function GivePageDrawer({
  target,
  onClose,
  onDone,
  onGive,
}: {
  target: { department: Department; member: DepartmentMember } | null;
  onClose: () => void;
  onDone: () => Promise<void>;
  onGive: (department: Department, member: DepartmentMember, pageId: number, after: () => void) => Promise<void>;
}) {
  const { message } = App.useApp();
  const [free, setFree] = useState<Fanpage[]>([]);
  const [choice, setChoice] = useState<number>();
  const [busy, setBusy] = useState(false);
  const open = target !== null;

  useEffect(() => {
    if (!open) return;
    void api<Fanpage[]>("/fanpages")
      .then((rows) => setFree(rows.filter((row) => row.active && (row.owner === null || row.mine))))
      .catch((err) => message.error(err instanceof ApiError ? err.message : String(err)));
  }, [open, message]);

  async function submit() {
    if (!target || choice === undefined) return;
    setBusy(true);
    await onGive(target.department, target.member, choice, () => {
      setChoice(undefined);
      void onDone();
    });
    setBusy(false);
  }

  return (
    <FormDrawer
      title={`Gán Page cho ${target?.member.name ?? ""}`}
      open={open}
      onClose={onClose}
      onOk={submit}
      okText="Gán"
      okButtonProps={{ disabled: choice === undefined }}
      confirmLoading={busy}
      destroyOnHidden
    >
      <Typography.Paragraph type="secondary">
        Gán được Page của bạn hoặc Page chưa có chủ. Page của nhân viên khác thì bấm “Thu hồi” trước.
      </Typography.Paragraph>
      <Select
        style={{ width: "100%" }}
        placeholder="Chọn Page"
        value={choice}
        onChange={setChoice}
        options={[
          { label: "Page của bạn", options: free.filter((page) => page.mine).map(pageOption) },
          { label: "Chưa có chủ", options: free.filter((page) => !page.mine).map(pageOption) },
        ].filter((group) => group.options.length > 0)}
        notFoundContent="Không có Page nào để gán"
      />
    </FormDrawer>
  );
}

function TaskTable({
  tasks,
  director,
  onUpdate,
}: {
  tasks: MuseTask[];
  director: boolean;
  onUpdate: (task: MuseTask, status: "doing" | "done" | "cancelled", result: string) => void;
}) {
  const { modal } = App.useApp();

  function finish(task: MuseTask) {
    let note = "";
    modal.confirm({
      title: "Báo xong việc",
      content: (
        <Input.TextArea
          rows={3}
          maxLength={1000}
          placeholder="Kết quả ngắn"
          onChange={(e) => (note = e.target.value)}
        />
      ),
      okText: "Xong",
      cancelText: "Huỷ",
      onOk: () => onUpdate(task, "done", note),
    });
  }

  return (
    <Table<MuseTask>
      rowKey="id"
      size="small"
      pagination={false}
      dataSource={tasks}
      columns={[
        { title: "Người làm", dataIndex: ["assignee", "name"], width: 130 },
        {
          title: "Việc",
          render: (_, task) => (
            <div>
              <strong>{task.kind_label}</strong>
              {task.count ? ` ×${task.count}` : ""}
              {task.fanpage ? ` · ${task.fanpage.name}` : ""}
              {task.body && <div>{task.body}</div>}
              {task.result && <Typography.Text type="secondary">Kết quả: {task.result}</Typography.Text>}
            </div>
          ),
        },
        {
          title: "Trạng thái",
          width: 110,
          render: (_, task) => <Tag color={STATUS[task.status].color}>{STATUS[task.status].text}</Tag>,
        },
        {
          title: "",
          width: 190,
          render: (_, task) =>
            task.status === "pending" || task.status === "doing" ? (
              <Space>
                {task.status === "pending" && (
                  <Button size="small" onClick={() => onUpdate(task, "doing", "")}>
                    Bắt đầu
                  </Button>
                )}
                <Button size="small" type="primary" onClick={() => finish(task)}>
                  Xong
                </Button>
                {director && (
                  <Button size="small" danger onClick={() => onUpdate(task, "cancelled", "")}>
                    Huỷ
                  </Button>
                )}
              </Space>
            ) : null,
        },
      ]}
    />
  );
}

function AssignDrawer({
  member,
  onClose,
  onDone,
}: {
  member: DepartmentMember | null;
  onClose: () => void;
  onDone: () => Promise<void>;
}) {
  const { message } = App.useApp();
  const [form] = Form.useForm<{
    kind: MuseTaskKind;
    body: string;
    fanpage_id?: number;
    count?: number;
    video_id?: number;
  }>();
  const [busy, setBusy] = useState(false);
  const kind = Form.useWatch("kind", form);

  async function submit(values: {
    kind: MuseTaskKind;
    body: string;
    fanpage_id?: number;
    count?: number;
    video_id?: number;
  }) {
    if (!member) return;
    setBusy(true);
    try {
      await api("/muse-tasks", "POST", { ...values, assignee_id: member.id });
      message.success("Đã giao việc");
      await onDone();
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <FormDrawer
      title={`Giao việc cho ${member?.name ?? ""}`}
      open={member !== null}
      onClose={onClose}
      onOk={() => form.submit()}
      okText="Giao"
      confirmLoading={busy}
      destroyOnHidden
    >
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={submit}
        initialValues={{ kind: "make_videos" }}
      >
        <Form.Item label="Loại việc" name="kind">
          <Select options={KIND_OPTIONS} />
        </Form.Item>
        {kind === "make_videos" && (
          <Form.Item label="Số video" name="count">
            <InputNumber min={1} max={20} />
          </Form.Item>
        )}
        <Form.Item label="Page" name="fanpage_id">
          <Select
            allowClear
            placeholder="Không chọn"
            options={(member?.pages ?? []).map((page) => ({ value: page.id, label: page.name }))}
          />
        </Form.Item>
        {kind === "fix_video" && (
          <Form.Item
            label="Mã video"
            name="video_id"
            rules={[{ required: true, message: "Nhập mã video (số trong địa chỉ /videos/…)" }]}
          >
            <InputNumber min={1} />
          </Form.Item>
        )}
        <Form.Item label="Nội dung" name="body">
          <Input.TextArea rows={4} maxLength={1000} />
        </Form.Item>
      </Form>
    </FormDrawer>
  );
}

/** The Page map: a row per Page with whose it is, its token and how much of today's posting slots are taken. */
function PageMap({ rows }: { rows: DepartmentPageRow[] }) {
  return (
    <Table<DepartmentPageRow>
      rowKey="id"
      size="small"
      pagination={false}
      dataSource={rows}
      locale={{ emptyText: "Chưa có Page nào được gán" }}
      scroll={{ x: 760 }}
      columns={[
        { title: "Page", dataIndex: "name", render: (name: string, row) => (row.active ? name : `${name} (đã dừng)`) },
        { title: "Chủ", render: (_, row) => row.owner?.name ?? "—", width: 120 },
        { title: "Nhóm", render: (_, row) => row.group ?? "—", width: 140 },
        {
          title: "Token",
          width: 120,
          render: (_, row) => (
            <Tooltip title={row.token_error ?? TOKEN[row.token].text}>
              <Badge status={TOKEN[row.token].status} text={TOKEN[row.token].text} />
            </Tooltip>
          ),
        },
        { title: "Follow", dataIndex: "followers", width: 90, render: (value: number | null) => value ?? "—" },
        { title: "Hàng đợi", dataIndex: "queue", width: 90 },
        {
          title: "Hôm nay",
          width: 200,
          render: (_, row) =>
            row.use_percent === null ? (
              "Chưa đặt giờ đăng"
            ) : (
              <Tooltip
                title={`Đã đăng ${row.posted_today}, đã hẹn ${row.scheduled_today}, tổng ${row.slots} khung giờ`}
              >
                <Progress percent={row.use_percent} size="small" />
              </Tooltip>
            ),
        },
      ]}
    />
  );
}

const TILE_TITLES = ["Nhân viên", "Đã kết nối Muse", "Page đã giao", "Video cả phòng 7 ngày"];

/** The four numbers over the whole department (api `totals`). */
function Totals({ department }: { department: Department }) {
  const totals = department.totals!;
  const values = [
    `${totals.members}/${department.seats}`,
    `${totals.connected}/${totals.members}`,
    `${totals.pages_given}/${totals.pages_all}`,
    String(totals.published_7d),
  ];
  return (
    <Row gutter={[12, 12]} style={{ marginBottom: 16 }} data-testid="muse-totals">
      {TILE_TITLES.map((title, index) => (
        <Col key={title} xs={12} md={6}>
          <Card size="small">
            <Statistic title={title} value={values[index]} />
          </Card>
        </Col>
      ))}
    </Row>
  );
}

/** The director's own Pages nobody has been given yet, each with "Giao cho…" over the members who have room. */
function FreePages({
  department,
  onGive,
}: {
  department: Department;
  onGive: (member: DepartmentMember, page: DepartmentPage) => void;
}) {
  const pages = department.director_pages ?? [];
  if (pages.length === 0) return null;
  const takers = department.members.filter((member) => member.pages.length < department.page_limit);
  return (
    <section style={{ marginTop: 20 }} data-testid="muse-free-pages">
      <Typography.Title level={5}>Page của giám đốc chưa giao</Typography.Title>
      <Row gutter={[12, 12]}>
        {pages.map((page) => (
          <Col key={page.id} xs={24} md={12} xl={8}>
            <Card
              size="small"
              hoverable
              draggable
              data-testid={`muse-free-page-${page.id}`}
              onDragStart={(event) => dragPage(event, { pageId: page.id, holderId: null })}
              style={{ cursor: "grab" }}
            >
              <Flex align="center" gap={10}>
                <Avatar src={page.picture_url ?? undefined}>{page.name.slice(0, 1)}</Avatar>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <Typography.Text strong ellipsis style={{ display: "block" }}>
                    {page.name}
                  </Typography.Text>
                  <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                    {page.followers === null
                      ? "Chưa có số theo dõi"
                      : `${page.followers.toLocaleString("vi-VN")} theo dõi`}
                  </Typography.Text>
                </div>
                <Dropdown
                  trigger={["click"]}
                  disabled={takers.length === 0}
                  menu={{
                    items: takers.map((member) => ({
                      key: member.id,
                      label: member.name,
                      onClick: () => onGive(member, page),
                    })),
                  }}
                >
                  <Tooltip title={takers.length === 0 ? "Không nhân viên nào còn chỗ" : undefined}>
                    <Button disabled={takers.length === 0}>Giao cho…</Button>
                  </Tooltip>
                </Dropdown>
              </Flex>
            </Card>
          </Col>
        ))}
      </Row>
    </section>
  );
}

/** "Số ghế": how many chairs the chart draws, at least the people sitting. */
function SeatsModal({
  department,
  onClose,
  onDone,
}: {
  department: Department | null;
  onClose: () => void;
  onDone: () => Promise<void>;
}) {
  const { message } = App.useApp();
  const [seats, setSeats] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const min = Math.max(department?.members.length ?? 1, 1);

  async function save() {
    if (!department) return;
    setBusy(true);
    try {
      await api(`/departments/${department.id}/seats`, "PUT", { seats: seats ?? department.seats });
      message.success("Đã đổi số ghế");
      await onDone();
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      title="Số ghế của phòng"
      open={department !== null}
      onCancel={onClose}
      onOk={save}
      okText="Lưu"
      cancelText="Không"
      confirmLoading={busy}
      destroyOnHidden
      afterClose={() => setSeats(null)}
    >
      <InputNumber min={min} max={20} value={seats ?? department?.seats} onChange={setSeats} />
      <Typography.Paragraph type="secondary" style={{ marginTop: 8 }}>
        Từ {min} (số người đang trong phòng) đến 20 ghế. Ghế trống hiện trên sơ đồ.
      </Typography.Paragraph>
    </Modal>
  );
}

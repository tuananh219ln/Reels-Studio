"use client";

import EmptyState from "@/components/EmptyState";
import FormDrawer from "@/components/FormDrawer";
import GuideButton from "@/components/GuideButton";
import PageHeader from "@/components/PageHeader";
import UserAvatar from "@/components/UserAvatar";
import {
  ApiError,
  api,
  formatDateTime,
  type Department,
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
import { PlusOutlined } from "@ant-design/icons";
import {
  App,
  Badge,
  Button,
  Card,
  Col,
  Flex,
  Form,
  Input,
  InputNumber,
  Progress,
  Row,
  Segmented,
  Select,
  Space,
  Table,
  Tag,
  Tooltip,
  Typography,
} from "antd";
import { useCallback, useEffect, useState } from "react";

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
  const [view, setView] = useState<"muse" | "pages">("muse");
  const [assigning, setAssigning] = useState<DepartmentMember | null>(null);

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

  return (
    <>
      <PageHeader
        title="Muse"
        description="Các thành viên trong phòng của bạn: mỗi người tối đa 2 Page, kèm số video họ đã làm và đăng."
        actions={
          <>
            <GuideButton screen="muse" />
            {data?.is_director && (
              <Button type="primary" icon={<PlusOutlined />} onClick={() => setNaming(true)}>
                Tạo phòng
              </Button>
            )}
          </>
        }
      />
      {data && data.departments.length > 0 && (
        <Segmented
          style={{ marginBottom: 16 }}
          value={view}
          onChange={setView}
          options={[
            { value: "muse", label: "Theo muse" },
            { value: "pages", label: "Theo Page" },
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
            <Typography.Title level={4} style={{ margin: 0 }}>
              {department.name}
            </Typography.Title>
            {data.is_director && (
              <Button icon={<PlusOutlined />} onClick={() => setAdding(department)}>
                Thêm nhân viên
              </Button>
            )}
          </Flex>
          {view === "pages" ? (
            <PageMap rows={maps[department.id] ?? []} />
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
                    onRemove={() =>
                      act(
                        () => api(`/departments/${department.id}/members/${member.id}`, "DELETE"),
                        "Đã bớt khỏi phòng",
                      )
                    }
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
  onRename,
  onRemove,
}: {
  member: DepartmentMember;
  limit: number;
  director: boolean;
  onGive: () => void;
  onRecall: (page: { id: number; name: string }) => void;
  onAssign: () => void;
  onRename: (connectionId: number, label: string) => void;
  onRemove: () => void;
}) {
  const full = member.pages.length >= limit;
  const counts: [string, number][] = [
    ["Đã làm", member.videos.made],
    ["Đã render", member.videos.rendered],
    ["Đã hẹn", member.videos.scheduled],
    ["Đã đăng", member.videos.published],
  ];
  return (
    <Card
      data-testid={`muse-card-${member.id}`}
      title={
        <Flex align="center" gap={10}>
          <UserAvatar initial={member.initial} />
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
          <Button size="small" type="text" danger onClick={onRemove}>
            Bớt khỏi phòng
          </Button>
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
        <Flex gap={6} wrap>
          {counts.map(([label, value]) => (
            <Tag key={label}>
              {label}: {value}
            </Tag>
          ))}
        </Flex>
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
}: {
  target: { department: Department; member: DepartmentMember } | null;
  onClose: () => void;
  onDone: () => Promise<void>;
}) {
  const { message, modal } = App.useApp();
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

  /** Reads what the move does, asks, and only then gives the Page. */
  async function submit() {
    if (!target || choice === undefined) return;
    const base = `/departments/${target.department.id}/members/${target.member.id}/pages`;
    setBusy(true);
    try {
      const preview = await api<PageHandover>(`${base}/${choice}/handover`);
      confirmHandover(modal, preview, "Gán Page", async () => {
        try {
          await api(base, "POST", { fanpage_id: choice });
          message.success("Đã gán Page");
          setChoice(undefined);
          await onDone();
        } catch (err) {
          message.error(err instanceof ApiError ? err.message : String(err));
        }
      });
    } catch (err) {
      message.error(err instanceof ApiError ? err.message : String(err));
    } finally {
      setBusy(false);
    }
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

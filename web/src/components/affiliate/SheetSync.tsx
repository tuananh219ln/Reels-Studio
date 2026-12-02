"use client";

import FormDrawer from "@/components/FormDrawer";
import { api, errorMessage, formatDateTime, type SheetSyncStatus } from "@/lib/api";
import { SyncOutlined } from "@ant-design/icons";
import { Alert, App, Button, Card, Flex, Form, Input, Popconfirm, Select, Spin, Typography } from "antd";
import { useCallback, useEffect, useRef, useState } from "react";

type Fields = { link: string; tab: string; knowledge_topic_id: number };

/** "Đồng bộ sheet": the member connects their own Google Sheet, sees what the last reading did and decides on the links
 * it would change (docs/decisions/2026-11-30-sheet-sync.md). The worker reads the sheet; this only follows it. */
export default function SheetSync({
  open,
  onClose,
  onChanged,
}: {
  open: boolean;
  onClose: () => void;
  /** The products changed: a reading ended, or a link was taken. */
  onChanged: () => void;
}) {
  const { message } = App.useApp();
  const [form] = Form.useForm<Fields>();
  const [status, setStatus] = useState<SheetSyncStatus>();
  const [busy, setBusy] = useState(false);
  const reading = status?.connection?.busy ?? false;
  const wasReading = useRef(false);

  const show = useCallback(
    (next: SheetSyncStatus) => {
      setStatus(next);
      // The form follows the connection, but never over what the member is typing.
      if (!form.isFieldsTouched()) {
        form.setFieldsValue({
          link: next.connection?.link ?? "",
          tab: next.connection?.tab ?? next.default_tab,
          knowledge_topic_id: next.connection?.knowledge_topic_id,
        });
      }
    },
    [form],
  );

  const load = useCallback(async () => {
    try {
      show(await api<SheetSyncStatus>("/sheet-sync"));
    } catch (err) {
      message.error(errorMessage(err));
    }
  }, [message, show]);

  useEffect(() => {
    if (open) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- loads on opening; state is set only after the answer
      void load();
    }
  }, [open, load]);

  useEffect(() => {
    // The worker reads within seconds; the drawer follows it, and the list reloads once it is done.
    if (wasReading.current && !reading) {
      onChanged();
    }
    wasReading.current = reading;
    if (!open || !reading) {
      return;
    }
    const timer = setInterval(() => void load(), 3000);
    return () => clearInterval(timer);
  }, [open, reading, load, onChanged]);

  async function run(call: () => Promise<SheetSyncStatus>, changed = false) {
    setBusy(true);
    try {
      const next = await call();
      form.resetFields();
      show(next);
      if (changed) onChanged();
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const connection = status?.connection;
  const result = connection?.result;
  const waiting = status?.waiting ?? [];
  const decide = (ids: number[], accept: boolean) =>
    run(() => api<SheetSyncStatus>("/sheet-sync/links", "POST", { product_ids: ids, accept }), accept);

  return (
    <FormDrawer title="Đồng bộ sheet" open={open} onClose={onClose} footer={null} width={640} forceRender>
      <Flex vertical gap={16} data-testid="sheet-sync">
        {status === undefined && <Spin />}
        {status && !status.configured && (
          <Alert
            type="warning"
            showIcon
            title={status.problem ?? "Máy chủ chưa có khoá Google"}
            description="Chủ máy chủ đặt biến GOOGLE_SERVICE_ACCOUNT_JSON cho api và worker (docs/deployment.md)."
          />
        )}
        {status?.email && (
          <Alert
            type="info"
            showIcon
            title="Chia sẻ sheet của bạn cho email này, quyền Người xem"
            description={<Typography.Text copyable>{status.email}</Typography.Text>}
          />
        )}
        <Form
          form={form}
          name="sheet-sync"
          layout="vertical"
          requiredMark={false}
          onFinish={(fields) => run(() => api<SheetSyncStatus>("/sheet-sync", "PUT", fields))}
        >
          <Form.Item
            label="Link Google Trang tính"
            name="link"
            rules={[{ required: true, whitespace: true, message: "Dán link sheet" }]}
          >
            <Input placeholder="https://docs.google.com/spreadsheets/d/…" />
          </Form.Item>
          <Form.Item label="Tên tab" name="tab" rules={[{ required: true, whitespace: true, message: "Nhập tên tab" }]}>
            <Input />
          </Form.Item>
          <Form.Item
            label="Nhóm nhận sản phẩm mới"
            name="knowledge_topic_id"
            rules={[{ required: true, message: "Chọn nhóm" }]}
            extra="Chỉ nhóm do bạn tạo. Sản phẩm vào kho của bạn, ở trạng thái nháp."
          >
            <Select
              aria-label="Nhóm nhận sản phẩm mới"
              options={status?.topics.map((topic) => ({ value: topic.id, label: topic.name }))}
            />
          </Form.Item>
          <Flex gap={8} wrap>
            <Button type="primary" htmlType="submit" loading={busy} disabled={!status?.configured}>
              Lưu và đồng bộ
            </Button>
            {connection && (
              <>
                <Button
                  icon={<SyncOutlined spin={reading} />}
                  disabled={reading || busy || !status?.configured}
                  onClick={() => run(() => api<SheetSyncStatus>("/sheet-sync/sync", "POST"))}
                >
                  Đồng bộ ngay
                </Button>
                <Popconfirm
                  title="Ngắt kết nối sheet?"
                  description="Sản phẩm đã nhập vẫn giữ nguyên."
                  okText="Ngắt"
                  cancelText="Huỷ"
                  onConfirm={() => run(() => api<SheetSyncStatus>("/sheet-sync", "DELETE"), true)}
                >
                  <Button danger type="text">
                    Ngắt kết nối
                  </Button>
                </Popconfirm>
              </>
            )}
          </Flex>
        </Form>
        {connection && (
          <Card size="small" title={reading ? "Đang đọc sheet…" : "Lần đọc gần nhất"} data-testid="sheet-sync-result">
            <Flex vertical gap={6}>
              <Typography.Text type="secondary">
                App tự đọc lại mỗi {status?.every_minutes} phút.
                {connection.synced_at && ` Đọc được lúc ${formatDateTime(connection.synced_at)}.`}
              </Typography.Text>
              {connection.error && <Typography.Text type="danger">{connection.error}</Typography.Text>}
              {result && (
                <>
                  <Typography.Text>
                    Thêm {result.added} · cập nhật {result.updated} · không đổi {result.unchanged}
                  </Typography.Text>
                  {result.no_link > 0 && (
                    <Typography.Text type="secondary">
                      Bỏ qua {result.no_link} dòng chưa có link affiliate
                    </Typography.Text>
                  )}
                  {result.replaced > 0 && (
                    <Typography.Text type="secondary">
                      {result.replaced} dòng trùng mã: lấy dòng dưới cùng
                    </Typography.Text>
                  )}
                  {result.unapproved > 0 && (
                    <Typography.Text type="warning">
                      {result.unapproved} sản phẩm không còn đạt tiêu chí nên về nháp
                    </Typography.Text>
                  )}
                  {result.errors.map((error) => (
                    <Typography.Text key={`${error.row}-${error.message}`} type="warning">
                      Dòng {error.row}: {error.message}
                    </Typography.Text>
                  ))}
                  {result.error_count > result.errors.length && (
                    <Typography.Text type="warning">
                      … và {result.error_count - result.errors.length} dòng lỗi khác
                    </Typography.Text>
                  )}
                </>
              )}
            </Flex>
          </Card>
        )}
        {waiting.length > 0 && (
          <Card
            size="small"
            data-testid="sheet-sync-waiting"
            title={`${waiting.length} link chờ bạn xác nhận`}
            extra={
              <Popconfirm
                title={`Đổi cả ${waiting.length} link?`}
                description="Bình luận đã đăng sẽ được sửa theo link mới."
                okText="Đổi"
                cancelText="Huỷ"
                onConfirm={() =>
                  decide(
                    waiting.map((one) => one.product_id),
                    true,
                  )
                }
              >
                <Button size="small" disabled={busy}>
                  Đổi tất cả
                </Button>
              </Popconfirm>
            }
          >
            <Flex vertical gap={12}>
              {waiting.map((one) => (
                <Flex vertical gap={4} key={one.product_id}>
                  <Typography.Text strong>
                    {one.sub_id2} · {one.name}
                  </Typography.Text>
                  <Typography.Text type="secondary" style={{ fontSize: 12, wordBreak: "break-all" }}>
                    Đang dùng: {one.current_url ?? "—"}
                  </Typography.Text>
                  <Typography.Text style={{ fontSize: 12, wordBreak: "break-all" }}>
                    Trong sheet: {one.new_url}
                  </Typography.Text>
                  {one.new_name && (
                    <Typography.Text type="warning" style={{ fontSize: 12 }}>
                      Link của món khác: “{one.new_name}”. Đổi thì tên và giá cũng đổi theo.
                    </Typography.Text>
                  )}
                  <Flex gap={8}>
                    <Button size="small" type="primary" disabled={busy} onClick={() => decide([one.product_id], true)}>
                      Đổi link
                    </Button>
                    <Button size="small" disabled={busy} onClick={() => decide([one.product_id], false)}>
                      Giữ link cũ
                    </Button>
                  </Flex>
                </Flex>
              ))}
            </Flex>
          </Card>
        )}
      </Flex>
    </FormDrawer>
  );
}

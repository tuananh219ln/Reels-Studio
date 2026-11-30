"use client";

import { DeleteOutlined } from "@ant-design/icons";
import { Button, Input, Modal, Typography } from "antd";
import { useState } from "react";

/** From this many, the number is typed to confirm (as deleting videos in bulk, decision 2026-11-28). */
const TYPE_FROM = 20;

/** "Xoá" everything the filters match: more rows than a member can see, so the dialog names the number. */
export default function ProductDeleteAll({ count, onDelete }: { count: number; onDelete: () => Promise<void> }) {
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const needsTyping = count >= TYPE_FROM;
  const confirmed = !needsTyping || typed.trim() === String(count);

  async function remove() {
    setBusy(true);
    await onDelete();
    setBusy(false);
    setOpen(false);
  }

  return (
    <>
      <Button
        danger
        icon={<DeleteOutlined />}
        onClick={() => {
          setTyped("");
          setOpen(true);
        }}
      >
        Xoá đã chọn
      </Button>
      <Modal
        title={`Xoá tất cả ${count} sản phẩm khớp bộ lọc?`}
        open={open}
        onCancel={() => setOpen(false)}
        okText="Xoá"
        cancelText="Huỷ"
        okButtonProps={{ danger: true, disabled: !confirmed }}
        confirmLoading={busy}
        onOk={remove}
      >
        <Typography.Paragraph>
          Kể cả những món ở các trang khác. Sản phẩm bị xoá cũng được gỡ khỏi video đang gắn, không khôi phục được. Chỉ
          món bạn thêm bị xoá; món của đồng đội được giữ lại.
        </Typography.Paragraph>
        {needsTyping && (
          <>
            <Typography.Paragraph style={{ marginBottom: 4 }}>
              Gõ số <strong>{count}</strong> để xác nhận:
            </Typography.Paragraph>
            <Input
              value={typed}
              onChange={(event) => setTyped(event.target.value)}
              inputMode="numeric"
              aria-label="Gõ số sản phẩm để xác nhận"
              onPressEnter={() => confirmed && void remove()}
            />
          </>
        )}
      </Modal>
    </>
  );
}

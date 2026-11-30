"use client";

import { api, errorMessage, upload, type AffiliateProduct } from "@/lib/api";
import { DeleteOutlined, UploadOutlined } from "@ant-design/icons";
import { App, Button, Flex, Input, Typography, Upload } from "antd";
import { useState } from "react";
import ProductThumb from "./ProductThumb";

/** "Ảnh sản phẩm" in "Sửa": a pasted link (the app keeps its own copy) or an uploaded file. Each is saved at once,
 * apart from the form's "Lưu", and never changes the approval. */
export default function ProductImageField({
  product,
  onChanged,
}: {
  product: AffiliateProduct;
  onChanged: () => void | Promise<void>;
}) {
  const { message } = App.useApp();
  const [current, setCurrent] = useState(product);
  const [link, setLink] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(change: () => Promise<AffiliateProduct>, done: string) {
    setBusy(true);
    try {
      setCurrent(await change());
      setLink("");
      message.success(done);
      await onChanged();
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const path = `/affiliate-products/${product.id}/image`;
  const fetchLink = () => {
    if (link.trim()) {
      void save(
        () => api<AffiliateProduct>(path, "PUT", { url: link.trim() }),
        "Đã nhận link, app tải ảnh về trong giây lát",
      );
    }
  };
  return (
    <Flex vertical gap={8} style={{ marginBottom: 24 }} data-testid="product-image">
      <Typography.Text>Ảnh sản phẩm</Typography.Text>
      <Flex gap={12} align="center">
        <ProductThumb product={current} size={96} />
        <Flex vertical gap={4} align="flex-start">
          <Upload
            accept="image/jpeg,image/png,image/webp"
            showUploadList={false}
            beforeUpload={(file) => {
              void save(() => upload<AffiliateProduct>(path, file), "Đã lưu ảnh");
              return false;
            }}
          >
            <Button size="small" icon={<UploadOutlined />} loading={busy}>
              Tải ảnh lên
            </Button>
          </Upload>
          {current.image_thumb && (
            <Button
              size="small"
              type="text"
              danger
              icon={<DeleteOutlined />}
              disabled={busy}
              onClick={() => void save(() => api<AffiliateProduct>(path, "PUT", { url: null }), "Đã xoá ảnh")}
            >
              Xoá ảnh
            </Button>
          )}
        </Flex>
      </Flex>
      <Flex gap={8}>
        <Input
          aria-label="Link ảnh sản phẩm"
          placeholder="Dán link ảnh"
          value={link}
          onChange={(event) => setLink(event.target.value)}
          // Enter must not send the form around it.
          onPressEnter={(event) => {
            event.preventDefault();
            fetchLink();
          }}
        />
        <Button disabled={!link.trim() || busy} onClick={fetchLink}>
          Lấy ảnh
        </Button>
      </Flex>
      {current.image_pending && (
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          App đang chờ tải ảnh từ link về.
        </Typography.Text>
      )}
      {current.image_error && (
        <Typography.Text type="warning" style={{ fontSize: 12 }}>
          Chưa lưu được ảnh từ link: {current.image_error}
        </Typography.Text>
      )}
    </Flex>
  );
}

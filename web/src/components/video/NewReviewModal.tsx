"use client";

import { App, Flex, Input, InputNumber, Modal, Segmented, Select, Typography } from "antd";
import { useEffect, useState } from "react";
import { api, errorMessage, type AffiliateProduct, type Knowledge, type VideoDetail } from "@/lib/api";

const money = (value: number) => `${value.toLocaleString("vi-VN")}đ`;

/** A product name with "|" or over 40 characters is not shown as it is in the video: the member words it (api
 * sansale_buildpc.needs_display_name). */
export const needsDisplayName = (name: string) => name.includes("|") || name.length > 40;

/**
 * "Tạo video Review" (docs/decisions/2026-12-06-sansale-review-create.md): a product of the team's approved Shopee
 * stock, the reference price of another shop, and the name shown in the video. The api fills the rest of the episode in
 * (the product's picture, the deal price, a first draft of the texts); `onDone` gets the new video, for its page.
 */
export default function NewReviewModal({
  open,
  onClose,
  onDone,
}: {
  open: boolean;
  onClose: () => void;
  onDone: (video: VideoDetail) => void;
}) {
  const { message } = App.useApp();
  const [stock, setStock] = useState<AffiliateProduct[]>([]);
  const [entry, setEntry] = useState<"stock" | "manual">("stock");
  const [productId, setProductId] = useState<number | null>(null);
  // "Tự điền": a product that is not in the stock (docs/decisions/2026-12-09-review-typed-product.md).
  const [typedName, setTypedName] = useState("");
  const [typedPrice, setTypedPrice] = useState<number | null>(null);
  const [typedUrl, setTypedUrl] = useState("");
  const [groups, setGroups] = useState<Knowledge["topics"]>([]);
  const [groupId, setGroupId] = useState<number | null>(null);
  const [reference, setReference] = useState<number | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [making, setMaking] = useState(false);

  useEffect(() => {
    if (!open) return;
    api<{ items: AffiliateProduct[] }>(
      "/affiliate-products/page?platform=shopee&status=approved&owner=all&page_size=100",
    )
      .then((page) => setStock(page.items))
      .catch((err) => message.error(errorMessage(err)));
    api<Knowledge>("/knowledge")
      .then((data) => {
        setGroups(data.topics);
        setGroupId((current) => current ?? (data.topics.find((topic) => topic.mine) ?? data.topics[0])?.id ?? null);
      })
      .catch((err) => message.error(errorMessage(err)));
  }, [open, message]);

  const typing = entry === "manual";
  const product = stock.find((item) => item.id === productId) ?? null;
  const name = typing ? typedName.trim() : (product?.name ?? "");
  const deal = typing ? typedPrice : (product?.price ?? null);
  const mustName = name !== "" && needsDisplayName(name);
  const badLink = typing && typedUrl.trim() !== "" && !/^https?:\/\/\S+$/.test(typedUrl.trim());
  const reason = typing
    ? !name
      ? "Chưa nhập tên sản phẩm."
      : !deal
        ? "Chưa nhập giá deal."
        : badLink
          ? "Link affiliate phải bắt đầu bằng http:// hoặc https://."
          : !groupId
            ? "Chưa chọn nhóm chủ đề."
            : null
    : !product
      ? "Chưa chọn sản phẩm trong kho."
      : null;
  const reasonAll =
    reason ??
    (!reference
      ? "Chưa nhập giá tham khảo sàn khác."
      : deal !== null && reference <= deal
        ? "Giá deal phải thấp hơn giá tham khảo."
        : mustName && !displayName.trim()
          ? "Chưa nhập tên hiển thị trong video."
          : null);

  async function make() {
    if (reasonAll || (!typing && !product)) return;
    setMaking(true);
    try {
      const video = await api<VideoDetail>("/videos", "POST", {
        topic: "",
        kind: "sansale-review",
        ...(typing
          ? {
              manual: { name: typedName.trim(), price: typedPrice, url: typedUrl.trim() },
              knowledge_topic_id: groupId,
            }
          : { product_id: product?.id }),
        reference_price: reference,
        ...(displayName.trim() ? { display_name: displayName.trim() } : {}),
      });
      onDone(video);
    } catch (err) {
      message.error(errorMessage(err));
      setMaking(false);
    }
  }

  return (
    <Modal
      open={open}
      title="Tạo video Review"
      okText="Tạo video Review"
      cancelText="Huỷ"
      onCancel={onClose}
      onOk={() => void make()}
      okButtonProps={{ disabled: reasonAll !== null, loading: making, "data-testid": "review-make" }}
      destroyOnHidden
      data-testid="new-review"
    >
      <Flex vertical gap={12}>
        <Segmented
          block
          value={entry}
          onChange={(value) => setEntry(value as "stock" | "manual")}
          options={[
            { value: "stock", label: "Chọn từ kho" },
            { value: "manual", label: "Tự điền" },
          ]}
          data-testid="review-entry"
        />
        {typing ? (
          <Flex vertical gap={12} data-testid="review-manual">
            <Flex vertical gap={4}>
              <label htmlFor="review-manual-name" style={{ fontSize: 13 }}>
                Tên sản phẩm
              </label>
              <Input
                id="review-manual-name"
                maxLength={120}
                value={typedName}
                onChange={(event) => {
                  setTypedName(event.target.value);
                  setDisplayName("");
                }}
                style={{ minHeight: 44 }}
                data-testid="review-manual-name"
              />
            </Flex>
            <Flex wrap gap={12}>
              <Flex vertical gap={4} style={{ flex: "1 1 180px" }}>
                <label htmlFor="review-manual-price" style={{ fontSize: 13 }}>
                  Giá deal
                </label>
                <InputNumber
                  id="review-manual-price"
                  min={1000}
                  step={10000}
                  precision={0}
                  controls={false}
                  value={typedPrice}
                  onChange={(value) => setTypedPrice(typeof value === "number" ? value : null)}
                  formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
                  parser={(value) => Number((value ?? "").replaceAll(".", ""))}
                  addonAfter="đ"
                  style={{ width: "100%", minHeight: 44 }}
                  data-testid="review-manual-price"
                />
              </Flex>
              <Flex vertical gap={4} style={{ flex: "1 1 180px" }}>
                <label htmlFor="review-group" style={{ fontSize: 13 }}>
                  Nhóm chủ đề
                </label>
                <Select
                  id="review-group"
                  value={groupId ?? undefined}
                  onChange={setGroupId}
                  options={groups.map((topic) => ({ value: topic.id, label: topic.name }))}
                  style={{ width: "100%", minHeight: 44 }}
                  data-testid="review-group"
                />
              </Flex>
            </Flex>
            <Flex vertical gap={4}>
              <label htmlFor="review-manual-url" style={{ fontSize: 13 }}>
                Link affiliate (không bắt buộc)
              </label>
              <Input
                id="review-manual-url"
                maxLength={500}
                value={typedUrl}
                status={badLink ? "error" : undefined}
                placeholder="https://s.shopee.vn/..."
                onChange={(event) => setTypedUrl(event.target.value)}
                style={{ minHeight: 44 }}
                data-testid="review-manual-url"
              />
            </Flex>
          </Flex>
        ) : (
          <>
            <Flex vertical gap={4}>
              <label htmlFor="review-product" style={{ fontSize: 13 }}>
                Sản phẩm đã duyệt trong kho
              </label>
              <Select
                id="review-product"
                showSearch
                optionFilterProp="label"
                placeholder="Chọn sản phẩm"
                value={productId ?? undefined}
                onChange={(id) => {
                  setProductId(id);
                  setDisplayName("");
                }}
                options={stock.map((item) => ({
                  value: item.id,
                  label: `${item.name.slice(0, 70)} · ${money(item.price)}`,
                }))}
                style={{ width: "100%", minHeight: 44 }}
                data-testid="review-product"
              />
            </Flex>
            <Flex vertical gap={4}>
              <label htmlFor="review-deal" style={{ fontSize: 13 }}>
                Giá deal (tự điền)
              </label>
              <InputNumber
                id="review-deal"
                readOnly
                controls={false}
                value={product?.price}
                placeholder="Chọn sản phẩm để có giá"
                formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
                addonAfter="đ"
                style={{ width: "100%", minHeight: 44 }}
              />
            </Flex>
          </>
        )}
        <Flex wrap gap={12}>
          <Flex vertical gap={4} style={{ flex: "1 1 180px" }}>
            <label htmlFor="review-reference" style={{ fontSize: 13 }}>
              Giá tham khảo sàn khác
            </label>
            <InputNumber
              id="review-reference"
              min={1000}
              step={10000}
              precision={0}
              controls={false}
              value={reference}
              onChange={(value) => setReference(typeof value === "number" ? value : null)}
              formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
              parser={(value) => Number((value ?? "").replaceAll(".", ""))}
              addonAfter="đ"
              style={{ width: "100%", minHeight: 44 }}
              data-testid="review-reference"
            />
          </Flex>
        </Flex>
        {name !== "" && (
          <Flex vertical gap={4}>
            <label htmlFor="review-display" style={{ fontSize: 13 }}>
              Tên hiển thị trong video{mustName ? " (bắt buộc)" : " (không bắt buộc)"}
            </label>
            <Input
              id="review-display"
              maxLength={60}
              value={displayName}
              status={mustName && !displayName.trim() ? "error" : undefined}
              placeholder={mustName ? "Ghi rõ phiên bản ứng với giá deal" : "Để trống thì dùng tên sản phẩm"}
              onChange={(event) => setDisplayName(event.target.value)}
              style={{ minHeight: 44 }}
              data-testid="review-display"
            />
            {mustName && (
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                Tên sản phẩm có dấu | hoặc dài quá 40 ký tự nên không đưa nguyên vào video. Ghi rõ phiên bản ứng với giá
                deal.
              </Typography.Text>
            )}
          </Flex>
        )}
        <Typography.Text type={reasonAll ? "danger" : "secondary"} data-testid="review-reason">
          {reasonAll ??
            (typing
              ? "Ưu điểm, nhược điểm và “hợp với” bạn viết ở trang video; ảnh sản phẩm bạn thêm ở trang video."
              : "Ưu điểm, nhược điểm và “hợp với” bạn viết ở trang video; ảnh sản phẩm tự lấy từ kho.")}
        </Typography.Text>
      </Flex>
    </Modal>
  );
}

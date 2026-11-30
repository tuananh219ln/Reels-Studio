"use client";

import ProductActions from "@/components/actions/ProductActions";
import { useMe } from "@/components/MeContext";
import type { AffiliateOptions, AffiliateProduct } from "@/lib/api";
import { CheckOutlined, DownloadOutlined, LoadingOutlined, ShoppingOutlined, UploadOutlined } from "@ant-design/icons";
import { Avatar, Button, Card, Flex, Tag, Tooltip, Typography } from "antd";
import { useState } from "react";
import QuickFill, { needsQuickFill } from "./QuickFill";

/** The four steps a product goes through, one column each on the board: drafts short on stars or sales, drafts ready to
 * approve, approved Shopee products with no affiliate link yet (what Custom Link converts), and ready to use. */
export type Lane = "fill" | "waiting" | "link" | "ready";

export function laneOf(product: AffiliateProduct): Lane {
  if (product.status !== "approved") return product.short_on_counts ? "fill" : "waiting";
  return product.platform === "shopee" && !product.url ? "link" : "ready";
}

const LANES: { value: Lane; title: string; hint: string }[] = [
  { value: "fill", title: "1 · Cần điền", hint: "Điền sao, lượt bán ngay trên thẻ rồi duyệt" },
  { value: "waiting", title: "2 · Chờ duyệt", hint: "Đạt tiêu chí, chờ một người duyệt" },
  { value: "link", title: "3 · Cần link", hint: "Đã duyệt nhưng chưa có link affiliate" },
  { value: "ready", title: "4 · Sẵn sàng", hint: "Dùng được trong video và bộ bình luận" },
];
const LANE_CARDS = 5; // cards a column shows before "Xem thêm"

export function lanesOf(products: AffiliateProduct[]): Record<Lane, AffiliateProduct[]> {
  const lanes: Record<Lane, AffiliateProduct[]> = { fill: [], waiting: [], link: [], ready: [] };
  for (const product of products) lanes[laneOf(product)].push(product);
  return lanes;
}

/** "Quy trình": every product that matches the filters, in the column of the step it is at. */
export default function ProductBoard({
  products,
  topicId,
  options,
  needsGroup,
  onEdit,
  onChanged,
  onApprove,
  onCustomLink,
}: {
  products: AffiliateProduct[];
  topicId: number | undefined;
  options: AffiliateOptions;
  needsGroup: string;
  onEdit: (product: AffiliateProduct) => void;
  onChanged: () => void | Promise<void>;
  onApprove: (ids: number[]) => void | Promise<void>;
  onCustomLink: (kind: "export" | "import") => void;
}) {
  const { me } = useMe();
  const [expanded, setExpanded] = useState<Lane[]>([]);
  const lanes = lanesOf(products);
  const mineToLink = lanes.link.filter((product) => product.created_by_id === me.id).length;

  /** The button at the head of a column: the one bulk step that column has. */
  function laneAction(lane: Lane) {
    if (lane === "waiting" && lanes.waiting.length > 0) {
      return (
        <Button
          icon={<CheckOutlined />}
          block
          onClick={() => void onApprove(lanes.waiting.slice(0, 500).map((product) => product.id))}
        >
          Duyệt tất cả ({lanes.waiting.length})
        </Button>
      );
    }
    if (lane === "link" && lanes.link.length > 0) {
      return (
        <Flex vertical gap={6}>
          <Tooltip
            title={topicId === undefined ? needsGroup : mineToLink === 0 ? "Không có món nào của bạn" : undefined}
          >
            <Button
              type="primary"
              icon={<DownloadOutlined />}
              block
              disabled={topicId === undefined || mineToLink === 0}
              onClick={() => onCustomLink("export")}
            >
              Xuất file Custom Link ({mineToLink})
            </Button>
          </Tooltip>
          <Tooltip title={topicId === undefined ? needsGroup : undefined}>
            <Button
              icon={<UploadOutlined />}
              block
              disabled={topicId === undefined}
              onClick={() => onCustomLink("import")}
            >
              Nhập kết quả Shopee
            </Button>
          </Tooltip>
        </Flex>
      );
    }
    return null;
  }

  function card(product: AffiliateProduct, lane: Lane) {
    return (
      <Card key={product.id} size="small" styles={{ body: { padding: 8 } }} data-testid="product-card">
        <Flex gap={8} align="flex-start">
          <Avatar
            shape="square"
            size={36}
            src={product.image_url ?? undefined}
            icon={<ShoppingOutlined />}
            style={{ flex: "none" }}
          />
          <Flex vertical gap={2} style={{ minWidth: 0, flex: 1 }}>
            <a
              href={product.url ?? product.page_url ?? undefined}
              target="_blank"
              rel="noreferrer"
              style={{
                fontWeight: 600,
                fontSize: 13,
                wordBreak: "break-word",
                display: "-webkit-box",
                WebkitLineClamp: 2,
                WebkitBoxOrient: "vertical",
                overflow: "hidden",
              }}
            >
              {product.name}
            </a>
            {product.lookup === "pending" ? (
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                <LoadingOutlined /> Đang lấy thông tin từ Shopee…
              </Typography.Text>
            ) : (
              <Typography.Text style={{ fontSize: 12 }}>
                <Typography.Text strong type="success">
                  {product.expected_commission.toLocaleString("vi-VN")}đ/đơn
                </Typography.Text>{" "}
                <Typography.Text type="secondary">
                  · {product.rating} / {product.sold.toLocaleString("vi-VN")}
                </Typography.Text>
              </Typography.Text>
            )}
            {product.lookup === "failed" && (
              <Typography.Text type="danger" style={{ fontSize: 12 }}>
                {product.lookup_error}
              </Typography.Text>
            )}
            {product.problems.map((problem) => (
              <Typography.Text key={problem} type="warning" style={{ fontSize: 12 }}>
                {problem}
              </Typography.Text>
            ))}
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              {product.shop_name || "—"}
              {product.created_by_id !== me.id && ` · ${product.created_by}`}
              {topicId === undefined && ` · ${product.topic}`}
            </Typography.Text>
          </Flex>
        </Flex>
        {lane === "fill" && needsQuickFill(product) && (
          <div style={{ marginTop: 6 }}>
            <QuickFill product={product} options={options} onSaved={onChanged} />
          </div>
        )}
        <div style={{ marginTop: 6 }}>
          <ProductActions product={product} onEdit={onEdit} onChanged={onChanged} compact />
        </div>
      </Card>
    );
  }

  return (
    <div
      data-testid="product-board"
      style={{
        display: "grid",
        gap: 12,
        gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))",
        alignItems: "start",
      }}
    >
      {LANES.map(({ value, title, hint }) => {
        const items = lanes[value];
        const all = expanded.includes(value);
        const shownItems = all ? items : items.slice(0, LANE_CARDS);
        const attention = value === "link" && items.length > 0;
        return (
          <Card
            key={value}
            size="small"
            data-testid={`lane-${value}`}
            style={attention ? { borderColor: "var(--ant-color-warning)" } : undefined}
            styles={{ body: { padding: 10 } }}
          >
            <Flex vertical gap={8}>
              <Flex justify="space-between" align="center">
                <Typography.Text strong>{title}</Typography.Text>
                <Tag
                  bordered={false}
                  color={items.length === 0 ? undefined : value === "ready" ? "success" : "warning"}
                  style={{ margin: 0 }}
                >
                  {items.length}
                </Tag>
              </Flex>
              {laneAction(value)}
              {items.length === 0 ? (
                <Typography.Text type="secondary" style={{ textAlign: "center", padding: "12px 0" }}>
                  {value === "ready" ? "Chưa có sản phẩm nào" : "✓ Đã sạch"}
                </Typography.Text>
              ) : (
                <>
                  <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                    {hint}
                  </Typography.Text>
                  {shownItems.map((product) => card(product, value))}
                  {items.length > LANE_CARDS && (
                    <Button
                      type="link"
                      size="small"
                      onClick={() => setExpanded(all ? expanded.filter((x) => x !== value) : [...expanded, value])}
                    >
                      {all ? "Thu gọn" : `Xem thêm ${items.length - LANE_CARDS} món`}
                    </Button>
                  )}
                </>
              )}
            </Flex>
          </Card>
        );
      })}
    </div>
  );
}

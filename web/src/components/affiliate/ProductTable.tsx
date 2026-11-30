"use client";

import ProductActions from "@/components/actions/ProductActions";
import { fillColumn } from "@/components/fillColumn";
import { useMe } from "@/components/MeContext";
import ResizableTitle from "@/components/ResizableTitle";
import StatusText from "@/components/StatusText";
import {
  api,
  errorMessage,
  formatDateTime,
  type AffiliateOptions,
  type AffiliateProduct,
  type AffiliateProductFilter,
  type AffiliateProductPage,
  type ProductSort,
  type ProductStatusTab,
} from "@/lib/api";
import { useResizableColumns, type SizedColumn } from "@/lib/useResizableColumns";
import { ArrowDownOutlined, ArrowUpOutlined, CheckOutlined, DeleteOutlined, LoadingOutlined } from "@ant-design/icons";
import {
  Alert,
  App,
  Button,
  Card,
  Checkbox,
  Flex,
  Popconfirm,
  Segmented,
  Select,
  Skeleton,
  Space,
  Table,
  Tag,
  Tooltip,
  Typography,
} from "antd";
import { useRef, useState, type ReactNode } from "react";
import CommissionCell from "./CommissionCell";
import { ContentTags, CopyVideoRequest, CreateDrafts, DraftButton } from "./ProductContent";
import ProductDeleteAll from "./ProductDeleteAll";
import ProductThumb from "./ProductThumb";
import QuickFill, { needsQuickFill } from "./QuickFill";

export const PRODUCT_PAGE_SIZES = [5, 10, 20, 50, 100] as const;
export const PRODUCT_DEFAULT_PAGE_SIZE = 20;

const WIDTHS_KEY = "affiliate.products.colWidths";
/** The checkboxes' column. With it, the default widths add up to what a 1366 px window leaves beside the open menu, so
 * the table starts without scrolling sideways. */
const SELECTION_WIDTH = 48;

const STAGES: { value: ProductStatusTab; label: string }[] = [
  { value: "all", label: "Tất cả" },
  { value: "need_info", label: "Cần điền thông tin" },
  { value: "pending", label: "Chờ duyệt" },
  { value: "approved", label: "Đã duyệt" },
];

const SORTS: { value: ProductSort; label: string }[] = [
  { value: "commission_desc", label: "Hoa hồng cao trước" },
  { value: "commission_asc", label: "Hoa hồng thấp trước" },
  { value: "sold_desc", label: "Bán nhiều trước" },
  { value: "rating_desc", label: "Sao cao trước" },
  { value: "created_desc", label: "Mới thêm trước" },
  { value: "updated_desc", label: "Mới cập nhật giá trước" },
];

/** What is ticked: rows of the page shown, or everything the filters match. It belongs to one list (`key`), so another
 * page or filter starts with nothing ticked and no hidden row is ever acted on. */
type Selection = { key: string; ids: number[]; all: boolean };

type Props = {
  data: AffiliateProductPage | null;
  loading: boolean;
  /** The filters without the open tab and "Chưa có link". */
  filter: AffiliateProductFilter;
  stage: ProductStatusTab;
  onStage: (stage: ProductStatusTab) => void;
  noLink: boolean;
  onNoLink: (noLink: boolean) => void;
  sort: ProductSort;
  onSort: (sort: ProductSort) => void;
  onPage: (page: number, pageSize: number) => void;
  showTopic: boolean;
  options: AffiliateOptions;
  empty: ReactNode;
  onEdit: (product: AffiliateProduct) => void;
  onChanged: () => Promise<void>;
  onApprove: (body: object) => Promise<void>;
};

/** "Bảng": one page of the matching products, best expected commission first, with the tabs and the bulk actions. */
export default function ProductTable(props: Props) {
  const { data, loading, filter, stage, onStage, noLink, onNoLink, sort, onSort, options, onChanged } = props;
  const { message } = App.useApp();
  const { me } = useMe();
  const top = useRef<HTMLDivElement>(null);
  const items = data?.items ?? [];
  const matching: AffiliateProductFilter = { ...filter, status: stage, no_link: noLink };
  const key = JSON.stringify([matching, sort, data?.page, data?.page_size]);
  const [selection, setSelection] = useState<Selection>({ key: "", ids: [], all: false });
  const mine = selection.key === key ? selection : { key, ids: [], all: false };
  const allMatching = mine.all;
  const selected = allMatching ? items.map((product) => product.id) : mine.ids;
  const ticked = items.filter((product) => selected.includes(product.id));
  const clear = () => setSelection({ key: "", ids: [], all: false });
  const mineReady = (product: AffiliateProduct) => product.created_by_id === me.id && product.ready_for_content;
  const total = data?.total ?? 0;
  const wholePage = items.length > 0 && ticked.length === items.length;

  async function approve() {
    await props.onApprove(allMatching ? { filter: matching } : { product_ids: selected });
    clear();
  }

  async function remove() {
    try {
      const { deleted, skipped } = await api<{ deleted: number; skipped: number }>(
        "/affiliate-products/delete",
        "POST",
        allMatching ? { filter: matching, expected: total } : { product_ids: selected },
      );
      const kept = skipped ? `; giữ lại ${skipped} món của đồng đội` : "";
      (skipped ? message.warning : message.success)(`Đã xoá ${deleted} sản phẩm${kept}`);
      clear();
    } catch (err) {
      message.error(errorMessage(err));
    }
    await onChanged();
  }

  /** A column title that orders the list; pressing it again takes the other order. */
  function ordering(label: string, first: ProductSort, second: ProductSort) {
    const active = sort === first || sort === second;
    return (
      <Button
        type="text"
        size="small"
        // The title wraps in a column dragged narrow.
        style={{ fontWeight: 600, paddingInline: 0, height: "auto", whiteSpace: "normal", textAlign: "left" }}
        icon={active ? sort === "commission_asc" ? <ArrowUpOutlined /> : <ArrowDownOutlined /> : undefined}
        iconPlacement="end"
        onClick={() => onSort(sort === first ? second : first)}
      >
        {label}
      </Button>
    );
  }

  const sized: SizedColumn<AffiliateProduct>[] = [
    {
      title: "Sản phẩm",
      key: "name",
      width: 270,
      render: (_, product) => {
        const link = product.url ?? product.page_url ?? undefined;
        return (
          <Flex gap={10} align="flex-start">
            <ProductThumb product={product} size={56} />
            <Flex vertical gap={2} style={{ minWidth: 0 }}>
              <a
                href={link}
                target="_blank"
                rel="noreferrer"
                style={{
                  wordBreak: "break-word",
                  fontWeight: 600,
                  display: "-webkit-box",
                  WebkitLineClamp: 2,
                  WebkitBoxOrient: "vertical",
                  overflow: "hidden",
                }}
              >
                {product.name}
              </a>
              {product.lookup === "pending" && (
                <Typography.Text type="secondary">
                  <LoadingOutlined /> Đang lấy thông tin từ Shopee…
                </Typography.Text>
              )}
              {product.lookup === "failed" && <Typography.Text type="danger">{product.lookup_error}</Typography.Text>}
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                {[product.shop_name, product.shop_type_label, props.showTopic && product.topic]
                  .filter(Boolean)
                  .join(" · ") || "—"}
              </Typography.Text>
              {product.note && (
                <Typography.Text type="secondary" ellipsis={{ tooltip: product.note }} style={{ fontSize: 12 }}>
                  Ghi chú: {product.note}
                </Typography.Text>
              )}
              <Space size={4} wrap>
                <Tag bordered={false} style={{ margin: 0 }}>
                  {product.platform_label}
                </Tag>
                {product.source && (
                  <Tag bordered={false} style={{ margin: 0 }}>
                    {product.source === "sheet" ? "Từ sheet" : "Tìm qua API"}
                  </Tag>
                )}
                {product.shop_review && (
                  <Tooltip title="Tên shop có chữ Mall nhưng loại shop chưa phải Shopee Mall. Kiểm tra rồi sửa ở nút Sửa, hoặc ghi đuôi (Mall) trong sheet.">
                    <Tag color="warning" style={{ margin: 0 }}>
                      Kiểm tra loại shop
                    </Tag>
                  </Tooltip>
                )}
                {product.sub_id2 && (
                  <Tag bordered={false} style={{ margin: 0 }}>
                    {product.sub_id1 ? `${product.sub_id1} · ${product.sub_id2}` : product.sub_id2}
                  </Tag>
                )}
                {product.paused && (
                  <Tooltip title={product.note}>
                    <Tag color="warning" style={{ margin: 0 }}>
                      Không làm bài
                    </Tag>
                  </Tooltip>
                )}
                {product.link_change_waiting && (
                  <Tag color="warning" style={{ margin: 0 }}>
                    Link mới chờ xác nhận
                  </Tag>
                )}
                <ContentTags product={product} />
              </Space>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                <Tooltip title="Link lưu sẵn của sản phẩm được dùng trong bình luận khi Page đăng bài chưa có tài khoản Shopee dùng được.">
                  <span>Người thêm: {product.created_by_id === me.id ? "bạn" : product.created_by}</span>
                </Tooltip>
                {product.video_count > 0 && `, ${product.video_count} video`}
              </Typography.Text>
            </Flex>
          </Flex>
        );
      },
    },
    {
      title: ordering("Sao / đã bán", "sold_desc", "rating_desc"),
      key: "trust",
      width: 110,
      render: (_, product) =>
        product.lookup === "pending" ? "—" : `${product.rating} / ${product.sold.toLocaleString("vi-VN")}`,
    },
    {
      title: ordering("Hoa hồng ước tính", "commission_desc", "commission_asc"),
      key: "commission",
      width: 160,
      render: (_, product) => <CommissionCell product={product} />,
    },
    {
      title: "Trạng thái",
      key: "status",
      width: 150,
      render: (_, product) =>
        product.lookup === "pending" ? (
          <StatusText tone="idle" style={{ whiteSpace: "normal" }}>
            Đang lấy thông tin
          </StatusText>
        ) : product.status === "approved" ? (
          <Flex vertical gap={2} align="flex-start">
            <StatusText tone="success" style={{ whiteSpace: "normal" }}>
              Đã duyệt
            </StatusText>
            {product.checked_at && (
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                {product.checked_by}, {formatDateTime(product.checked_at)}
              </Typography.Text>
            )}
            {product.problems.map((problem) => (
              <Typography.Text key={problem} type="warning">
                {problem}
              </Typography.Text>
            ))}
          </Flex>
        ) : (
          <Flex vertical gap={2} align="flex-start">
            <StatusText tone="idle" style={{ whiteSpace: "normal" }}>
              {product.stage === "need_info" ? "Cần điền thông tin" : "Chờ duyệt"}
            </StatusText>
            {product.problems.map((problem) => (
              <Typography.Text key={problem} type="warning">
                {problem}
              </Typography.Text>
            ))}
            {needsQuickFill(product) && <QuickFill product={product} options={options} onSaved={onChanged} />}
          </Flex>
        ),
    },
    {
      title: "Link",
      key: "link",
      width: 112,
      render: (_, product) =>
        product.url ? (
          <Space size={4} wrap>
            <Tag color="success" bordered={false} style={{ margin: 0 }}>
              Có link
            </Tag>
            <Typography.Text copyable={{ text: product.url, tooltips: ["Sao chép link", "Đã sao chép"] }} />
          </Space>
        ) : product.platform === "shopee" ? (
          <Tooltip title="Chưa có link lưu sẵn. Page có tài khoản Shopee riêng tự tạo link; còn lại dùng “Xuất file Custom Link” để chuyển đổi hàng loạt.">
            <Tag color="warning" bordered={false} style={{ margin: 0 }}>
              Chưa có link
            </Tag>
          </Tooltip>
        ) : (
          "—"
        ),
    },
    {
      title: "",
      key: "actions",
      width: 188,
      render: (_, product) => (
        <Flex vertical gap={6} align="flex-start">
          {mineReady(product) && (
            <>
              <DraftButton product={product} kind="photo" />
              <DraftButton product={product} kind="video" />
            </>
          )}
          <ProductActions product={product} onEdit={props.onEdit} onChanged={onChanged} compact />
        </Flex>
      ),
    },
  ];
  const { columns, totalWidth, resized, reset } = useResizableColumns(sized, WIDTHS_KEY, {
    min: { name: 200 },
    locked: ["actions"],
    extraWidth: SELECTION_WIDTH,
  });

  const approvable = data?.approvable_with_link ?? 0;
  return (
    <>
      <Flex ref={top} gap={12} align="center" wrap>
        <div aria-label="Lọc theo trạng thái" role="group">
          {/* A filter, so it looks like one, not like a second row of the page's tabs. */}
          <Segmented<ProductStatusTab>
            value={stage}
            onChange={onStage}
            options={STAGES.map(({ value, label }) => ({
              value,
              label: `${label} (${data?.counts[value] ?? 0})`,
            }))}
          />
        </div>
        <Checkbox checked={noLink} onChange={(event) => onNoLink(event.target.checked)}>
          Chưa có link ({data?.counts.no_link ?? 0})
        </Checkbox>
        <Select<ProductSort>
          aria-label="Sắp xếp"
          value={sort}
          onChange={onSort}
          options={SORTS}
          style={{ width: 220, marginLeft: "auto" }}
        />
        {approvable > 0 && (
          <Popconfirm
            title={`Duyệt ${approvable} món đã có link?`}
            description="Mọi món khớp bộ lọc đang chọn, ở tất cả các trang: đã có link và đạt tiêu chí."
            okText="Duyệt"
            cancelText="Huỷ"
            onConfirm={() => props.onApprove({ filter: { ...filter, has_link: true } })}
          >
            <Button icon={<CheckOutlined />}>Duyệt tất cả món đã có link ({approvable})</Button>
          </Popconfirm>
        )}
        {resized && (
          <Button type="text" size="small" onClick={reset}>
            Đặt lại độ rộng cột
          </Button>
        )}
      </Flex>
      {ticked.length > 0 && (
        <Flex gap={12} align="center" wrap data-testid="product-selection">
          <Typography.Text>
            {allMatching ? `Đã chọn tất cả ${total} món khớp bộ lọc` : `Đã chọn ${ticked.length} sản phẩm`}
          </Typography.Text>
          {!allMatching && (
            <>
              {(["photo", "video"] as const).map((kind) => (
                <CreateDrafts
                  key={kind}
                  kind={kind}
                  products={ticked.filter(mineReady)}
                  onDone={() => {
                    clear();
                    void onChanged();
                  }}
                />
              ))}
              <CopyVideoRequest products={ticked.filter(mineReady)} />
            </>
          )}
          <Button icon={<CheckOutlined />} onClick={() => void approve()}>
            Duyệt đã chọn
          </Button>
          {allMatching ? (
            <ProductDeleteAll count={total} onDelete={remove} />
          ) : (
            <Popconfirm
              title={`Xoá ${ticked.length} sản phẩm đã chọn?`}
              description="Sản phẩm bạn thêm được gỡ khỏi các video đang gắn rồi xoá; món của đồng đội được giữ lại."
              okText="Xoá"
              cancelText="Huỷ"
              okButtonProps={{ danger: true }}
              onConfirm={remove}
            >
              <Button danger icon={<DeleteOutlined />}>
                Xoá đã chọn
              </Button>
            </Popconfirm>
          )}
          <Button type="link" onClick={clear}>
            Bỏ chọn
          </Button>
        </Flex>
      )}
      {wholePage && !allMatching && total > items.length && (
        <Alert
          type="info"
          title={
            <>
              Đã chọn {items.length} món trên trang này.{" "}
              <Button
                type="link"
                size="small"
                style={{ padding: 0 }}
                onClick={() => setSelection({ key, ids: [], all: true })}
              >
                Chọn tất cả {total} món khớp bộ lọc
              </Button>
            </>
          }
        />
      )}
      <Card styles={{ body: { padding: 0 } }}>
        {data === null && loading ? (
          <Skeleton active paragraph={{ rows: 8 }} style={{ padding: 16 }} />
        ) : (
          <Table<AffiliateProduct>
            rowKey="id"
            className="resizable-table"
            components={{ header: { cell: ResizableTitle } }}
            tableLayout="fixed"
            rowSelection={{
              columnWidth: SELECTION_WIDTH,
              selectedRowKeys: selected,
              onChange: (keys) => setSelection({ key, ids: keys as number[], all: false }),
              getCheckboxProps: (product) => ({ "aria-label": `Chọn ${product.name}` }),
            }}
            // The spare width of a wide window goes to one gap before the actions, so every column keeps its own.
            columns={[...columns.slice(0, -1), fillColumn<AffiliateProduct>(), ...columns.slice(-1)]}
            dataSource={items}
            loading={loading}
            pagination={
              total > PRODUCT_PAGE_SIZES[0] && {
                current: data?.page,
                pageSize: data?.page_size,
                total,
                showSizeChanger: true,
                pageSizeOptions: [...PRODUCT_PAGE_SIZES],
                showTotal: (all, [from, to]) => `Hiển thị ${from}–${to} / ${all}`,
                onChange: (page, pageSize) => {
                  props.onPage(page, pageSize);
                  top.current?.scrollIntoView({ block: "start" });
                },
              }
            }
            scroll={{ x: totalWidth }}
            locale={{ emptyText: props.empty }}
          />
        )}
      </Card>
    </>
  );
}

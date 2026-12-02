"use client";

import {
  api,
  errorMessage,
  formatDateTime,
  type AffiliateProduct,
  type Article,
  type ProductContentItem,
} from "@/lib/api";
import { DownOutlined, PictureOutlined, RightOutlined, VideoCameraOutlined } from "@ant-design/icons";
import { App, Button, Dropdown, Flex, Popconfirm, Tag, Tooltip, Typography } from "antd";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

/** What was made from a product, as its row says it; nothing for "none". */
const STATE_WORDS = { draft: "nháp", scheduled: "đã hẹn", published: "đã đăng" } as const;
const STATE_COLORS = { draft: "default", scheduled: "processing", published: "success" } as const;

export function ContentTags({ product }: { product: AffiliateProduct }) {
  return (
    <>
      <ContentTag label="Video" page="/videos" state={product.video_state} items={product.videos} of={product.name} />
      <ContentTag
        label="Bài ảnh"
        page="/articles"
        state={product.photo_state}
        items={product.photo_posts}
        of={product.name}
      />
    </>
  );
}

/** "Video: nháp" opens what was made: the one there is, or a list to pick from when there are more. */
function ContentTag({
  label,
  page,
  state,
  items,
  of,
}: {
  label: string;
  page: string;
  state: AffiliateProduct["video_state"];
  items: ProductContentItem[];
  of: string;
}) {
  if (state === "none" || items.length === 0) return null;
  const name = `Mở ${label.toLowerCase()} của ${of}`;
  const tag = (
    <Tag color={STATE_COLORS[state]} style={{ margin: 0, cursor: "pointer" }}>
      {label}: {STATE_WORDS[state]} {items.length > 1 ? <DownOutlined aria-hidden /> : <RightOutlined aria-hidden />}
    </Tag>
  );
  if (items.length === 1) {
    return (
      <Link prefetch={false} href={`${page}/${items[0].id}`} aria-label={name}>
        {tag}
      </Link>
    );
  }
  return (
    <Dropdown
      trigger={["click"]}
      menu={{
        items: items.map((item) => ({
          key: item.id,
          label: (
            <Link prefetch={false} href={`${page}/${item.id}`}>
              <Flex vertical style={{ maxWidth: 360 }}>
                <Typography.Text ellipsis>{item.name}</Typography.Text>
                <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                  {STATE_WORDS[item.state]} · tạo {formatDateTime(item.created_at)}
                </Typography.Text>
              </Flex>
            </Link>
          ),
        })),
      }}
    >
      <button type="button" aria-label={name} style={{ border: 0, padding: 0, background: "none" }}>
        {tag}
      </button>
    </Dropdown>
  );
}

/** "Tạo bài ảnh": a draft post of the product, opened at once; a product that has one asks first. */
export function PhotoPostButton({ product }: { product: AffiliateProduct }) {
  const { message } = App.useApp();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const again = product.photo_state !== "none";

  async function create() {
    setBusy(true);
    try {
      const made = await api<Article & { warnings: string[] }>("/articles/from-product", "POST", {
        product_id: product.id,
        again,
      });
      made.warnings.forEach((warning) => message.warning(warning, 8));
      router.push(`/articles/${made.id}`);
    } catch (err) {
      message.error(errorMessage(err));
      setBusy(false);
    }
  }

  const button = (
    <Button
      size="small"
      icon={<PictureOutlined />}
      loading={busy}
      aria-label={`Tạo bài ảnh từ ${product.name}`}
      onClick={again ? undefined : () => void create()}
    >
      Tạo bài ảnh
    </Button>
  );
  return again ? (
    <Popconfirm
      title="Sản phẩm đã có bài ảnh, tạo thêm?"
      okText="Tạo thêm"
      cancelText="Huỷ"
      onConfirm={() => void create()}
    >
      {button}
    </Popconfirm>
  ) : (
    button
  );
}

/** The most posts one press makes: each downloads its product's photo, one after another. */
const MAX_BATCH = 20;

type Made = { name: string; articleId?: number; notes: string[] };

/** "Tạo bài ảnh (N)" over the ticked products that are mine, ready and have no photo post: one draft each, made one
 * after another, then what came of each. A product that fails is reported and the rest go on. */
export function CreatePhotoPosts({ products, onDone }: { products: AffiliateProduct[]; onDone: () => void }) {
  const { modal } = App.useApp();
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const waiting = products.filter((product) => product.photo_state === "none").slice(0, MAX_BATCH);

  async function create() {
    const results: Made[] = [];
    setProgress({ done: 0, total: waiting.length });
    for (const product of waiting) {
      try {
        const made = await api<Article & { warnings: string[] }>("/articles/from-product", "POST", {
          product_id: product.id,
        });
        results.push({ name: product.name, articleId: made.id, notes: made.warnings });
      } catch (err) {
        results.push({ name: product.name, notes: [errorMessage(err)] });
      }
      setProgress({ done: results.length, total: waiting.length });
    }
    setProgress(null);
    modal.info({
      title: `Đã tạo ${results.filter((one) => one.articleId).length}/${results.length} bài nháp`,
      width: 560,
      okText: "Đóng",
      content: (
        <Flex vertical gap={8} style={{ maxHeight: 360, overflow: "auto" }} data-testid="photo-posts-made">
          {results.map((one, index) => (
            <Flex vertical key={index}>
              <Typography.Text strong>
                {one.articleId ? (
                  <Link href={`/articles/${one.articleId}`} target="_blank">
                    {one.name}
                  </Link>
                ) : (
                  `${one.name}: chưa tạo được`
                )}
              </Typography.Text>
              {one.notes.map((note) => (
                <Typography.Text key={note} type="warning" style={{ fontSize: 12 }}>
                  {note}
                </Typography.Text>
              ))}
            </Flex>
          ))}
        </Flex>
      ),
    });
    onDone();
  }

  const why =
    waiting.length === 0
      ? "Chọn món của bạn đã duyệt, có link, chưa có bài ảnh"
      : products.filter((product) => product.photo_state === "none").length > MAX_BATCH
        ? `Mỗi lần tạo tối đa ${MAX_BATCH} bài`
        : undefined;
  return (
    <Tooltip title={why}>
      <Button
        type="primary"
        icon={<PictureOutlined />}
        disabled={waiting.length === 0}
        loading={progress !== null}
        onClick={() => void create()}
      >
        {progress ? `Đang tạo ${progress.done}/${progress.total}` : `Tạo bài ảnh (${waiting.length})`}
      </Button>
    </Tooltip>
  );
}

/** The request a member pastes into Muse or Claude (connected to Reels Studio): one finished MP4 per product. */
export function claudeVideoRequest(products: AffiliateProduct[]): string {
  const lines = products.flatMap((product, index) => {
    const code = [product.sub_id1, product.sub_id2].filter(Boolean).join("/");
    const facts = [`${product.price.toLocaleString("vi-VN")}đ`, code && `mã ${code}`].filter(Boolean).join(", ");
    return [
      `${index + 1}. [product_id ${product.id}, topic_id ${product.knowledge_topic_id}] ${product.name} (${facts})`,
      product.hook && `   Hook: ${product.hook}`,
      product.benefits.length > 0 && `   Lợi ích: ${product.benefits.join("; ")}`,
      product.image_url && `   Ảnh sản phẩm: ${product.image_url}`,
    ].filter((line): line is string => Boolean(line));
  });
  return [
    "Dùng Reel Studio. Làm video cho các sản phẩm sau của tôi, mỗi sản phẩm một video:",
    ...lines,
    "",
    "Yêu cầu: dựng sẵn mỗi video thành một file MP4 dọc 9:16, không chèn nhạc; chỉ dùng thông tin có thật (ở trên và trong “Tìm sản phẩm affiliate”), không bịa công dụng.",
    "Tải từng file lên bằng “Tải lên video MP4 đã dựng” (đúng topic_id), rồi gắn đúng sản phẩm bằng “Gắn sản phẩm vào video”. Không tạo video theo cảnh.",
    "Chưa duyệt và chưa đăng: tôi thêm chữ, nhạc rồi duyệt.",
  ].join("\n");
}

/** "Sao chép lệnh làm video" over the ticked products that are mine and ready. */
export function CopyVideoRequest({ products }: { products: AffiliateProduct[] }) {
  const { message } = App.useApp();
  async function copy() {
    try {
      await navigator.clipboard.writeText(claudeVideoRequest(products));
      message.success("Đã sao chép, dán vào Muse hoặc Claude đã kết nối Reel Studio");
    } catch {
      message.error("Trình duyệt không cho sao chép, hãy thử lại");
    }
  }
  return (
    <Tooltip title={products.length === 0 ? "Chọn món của bạn đã duyệt, có link" : undefined}>
      <Button icon={<VideoCameraOutlined />} disabled={products.length === 0} onClick={() => void copy()}>
        Sao chép lệnh làm video ({products.length})
      </Button>
    </Tooltip>
  );
}

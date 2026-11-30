"use client";

import { api, errorMessage, type AffiliateProduct } from "@/lib/api";
import { PictureOutlined, VideoCameraOutlined } from "@ant-design/icons";
import { App, Button, Flex, Popconfirm, Tag, Tooltip, Typography } from "antd";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

/** What was made from a product, as its row says it; nothing for "none". */
const STATE_WORDS = { draft: "nháp", scheduled: "đã hẹn", published: "đã đăng" } as const;
const STATE_COLORS = { draft: "default", scheduled: "processing", published: "success" } as const;

export function ContentTags({ product }: { product: AffiliateProduct }) {
  return (
    <>
      {(
        [
          ["Video", product.video_state],
          ["Bài ảnh", product.photo_state],
        ] as const
      ).map(
        ([kind, state]) =>
          state !== "none" && (
            <Tag key={kind} color={STATE_COLORS[state]} style={{ margin: 0 }}>
              {kind}: {STATE_WORDS[state]}
            </Tag>
          ),
      )}
    </>
  );
}

/** What a button drafts from a product: where it asks, where the draft opens, and the words it uses. */
const KINDS = {
  photo: {
    label: "Tạo bài ảnh",
    noun: "bài ảnh",
    path: "/articles/from-product",
    page: "/articles",
    state: "photo_state",
    icon: <PictureOutlined />,
    testId: "photo-posts-made",
  },
  video: {
    label: "Tạo video nháp",
    noun: "video",
    path: "/product-videos",
    page: "/videos",
    state: "video_state",
    icon: <VideoCameraOutlined />,
    testId: "product-videos-made",
  },
} as const;

type Kind = keyof typeof KINDS;
type Drafted = { id: number; warnings: string[] };

/** "Tạo bài ảnh" or "Tạo video nháp": a draft of the product, opened at once; a product that has one asks first. */
export function DraftButton({ product, kind }: { product: AffiliateProduct; kind: Kind }) {
  const { message } = App.useApp();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const { label, noun, path, page, state, icon } = KINDS[kind];
  const again = product[state] !== "none";

  async function create() {
    setBusy(true);
    try {
      const made = await api<Drafted>(path, "POST", { product_id: product.id, again });
      made.warnings.forEach((warning) => message.warning(warning, 8));
      router.push(`${page}/${made.id}`);
    } catch (err) {
      message.error(errorMessage(err));
      setBusy(false);
    }
  }

  const button = (
    <Button
      size="small"
      icon={icon}
      loading={busy}
      aria-label={`${label} từ ${product.name}`}
      onClick={again ? undefined : () => void create()}
    >
      {label}
    </Button>
  );
  return again ? (
    <Popconfirm
      title={`Sản phẩm đã có ${noun}, tạo thêm?`}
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

/** The most drafts one press makes: each fetches its product's photo, one after another. */
const MAX_BATCH = 20;

type Made = { name: string; draftId?: number; notes: string[] };

/** "Tạo bài ảnh (N)" or "Tạo video nháp (N)" over the ticked products that are mine, ready and have none of that kind:
 * one draft each, made one after another, then what came of each. A product that fails is reported and the rest go on. */
export function CreateDrafts({
  products,
  kind,
  onDone,
}: {
  products: AffiliateProduct[];
  kind: Kind;
  onDone: () => void;
}) {
  const { modal } = App.useApp();
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const { label, noun, path, page, state, icon, testId } = KINDS[kind];
  const without = products.filter((product) => product[state] === "none");
  const waiting = without.slice(0, MAX_BATCH);

  async function create() {
    const results: Made[] = [];
    setProgress({ done: 0, total: waiting.length });
    for (const product of waiting) {
      try {
        const made = await api<Drafted>(path, "POST", { product_id: product.id });
        results.push({ name: product.name, draftId: made.id, notes: made.warnings });
      } catch (err) {
        results.push({ name: product.name, notes: [errorMessage(err)] });
      }
      setProgress({ done: results.length, total: waiting.length });
    }
    setProgress(null);
    modal.info({
      title: `Đã tạo ${results.filter((one) => one.draftId).length}/${results.length} bản nháp`,
      width: 560,
      okText: "Đóng",
      content: (
        <Flex vertical gap={8} style={{ maxHeight: 360, overflow: "auto" }} data-testid={testId}>
          {results.map((one, index) => (
            <Flex vertical key={index}>
              <Typography.Text strong>
                {one.draftId ? (
                  <Link href={`${page}/${one.draftId}`} target="_blank">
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
      ? `Chọn món của bạn đã duyệt, có link, chưa có ${noun}`
      : without.length > MAX_BATCH
        ? `Mỗi lần tạo tối đa ${MAX_BATCH} bản nháp`
        : undefined;
  return (
    <Tooltip title={why}>
      <Button
        type="primary"
        icon={icon}
        disabled={waiting.length === 0}
        loading={progress !== null}
        onClick={() => void create()}
      >
        {progress ? `Đang tạo ${progress.done}/${progress.total}` : `${label} (${waiting.length})`}
      </Button>
    </Tooltip>
  );
}

/** The request a member pastes into Claude (connected to Reels Studio) to make one video per product. */
export function claudeVideoRequest(products: AffiliateProduct[]): string {
  const lines = products.flatMap((product, index) => {
    const code = [product.sub_id1, product.sub_id2].filter(Boolean).join("/");
    const facts = [`${product.price.toLocaleString("vi-VN")}đ`, code && `mã ${code}`].filter(Boolean).join(", ");
    return [
      `${index + 1}. [product_id ${product.id}] ${product.name} (${facts})`,
      product.hook && `   Hook: ${product.hook}`,
      product.benefits.length > 0 && `   Lợi ích: ${product.benefits.join("; ")}`,
      product.image_url && `   Ảnh sản phẩm: ${product.image_url}`,
    ].filter((line): line is string => Boolean(line));
  });
  return [
    "Dùng Reel Studio. Làm video cho các sản phẩm sau của tôi, mỗi sản phẩm một video:",
    ...lines,
    "",
    "Yêu cầu: chỉ nói thông tin có thật (ở trên và trong “Tìm sản phẩm affiliate”), không bịa công dụng.",
    "Tự viết kịch bản, không dùng AI của nhóm. Tìm ảnh hoặc clip cho từng cảnh, gắn đúng sản phẩm vào video.",
    "Chưa render và chưa đăng, chờ tôi duyệt.",
  ].join("\n");
}

/** "Sao chép lệnh cho Claude" over the ticked products that are mine and ready. */
export function CopyVideoRequest({ products }: { products: AffiliateProduct[] }) {
  const { message } = App.useApp();
  async function copy() {
    try {
      await navigator.clipboard.writeText(claudeVideoRequest(products));
      message.success("Đã sao chép, dán vào Claude đã kết nối Reel Studio");
    } catch {
      message.error("Trình duyệt không cho sao chép, hãy thử lại");
    }
  }
  return (
    <Tooltip title={products.length === 0 ? "Chọn món của bạn đã duyệt, có link" : undefined}>
      <Button icon={<VideoCameraOutlined />} disabled={products.length === 0} onClick={() => void copy()}>
        Sao chép lệnh làm video cho Claude ({products.length})
      </Button>
    </Tooltip>
  );
}

"use client";
import ProductActions from "@/components/actions/ProductActions";
import VideoActions from "@/components/actions/VideoActions";
import VideoPostsButton from "@/components/actions/VideoPostsButton";

import EmptyState from "@/components/EmptyState";
import FilterSelect from "@/components/FilterSelect";
import { useMe } from "@/components/MeContext";
import VideoThumbnail from "@/components/VideoThumbnail";
import VideoTable from "@/components/videoList/VideoTable";
import WhoseFilter, { type Whose } from "@/components/WhoseFilter";
import {
  api,
  errorMessage,
  formatDateTime,
  type AffiliateCommission,
  type AffiliateProduct,
  type AffiliateVideo,
} from "@/lib/api";
import { lacksLink, linksSummary } from "@/lib/commentLinks";
import { useUrlChoice, useUrlId, useUrlPage } from "@/lib/urlState";
import {
  AppstoreOutlined,
  CloseOutlined,
  EllipsisOutlined,
  LinkOutlined,
  ProfileOutlined,
  SearchOutlined,
  TableOutlined,
} from "@ant-design/icons";
import { App, Button, Card, Dropdown, Flex, Input, Segmented, Select, Tag, Tooltip, Typography, theme } from "antd";
import type { ColumnsType } from "antd/es/table";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import StatusText from "@/components/StatusText";
import PlacesChip from "./PlacesChip";

type Product = AffiliateVideo["products"][number];

/** What a member pastes as the reel's pinned comment: the script's sentence, then one link per product. */
function usable(product: Product): boolean {
  return product.status === "approved" && product.problems.length === 0;
}

/** Where a video stands with its products: none yet, every one fine, one to look at again, or pasted by hand. */
type Linked = "all" | "missing" | "none" | "linked" | "manual" | "review";

function linkedState(video: AffiliateVideo): Exclude<Linked, "all" | "missing"> {
  if (video.manual_comment) return "manual";
  if (video.products.length === 0) return "none";
  return video.products.every(usable) ? "linked" : "review";
}

/** "Thiếu link": a Facebook post whose comments on Facebook hold no Shopee link yet, pasted by hand or not
 * (decisions/2026-11-18-affiliate-comment-links.md). It cuts across the other tabs, which say what is attached. */
function lacksAnyLink(video: AffiliateVideo): boolean {
  return video.posts.some((post) => lacksLink(post.links));
}

function inTab(video: AffiliateVideo, tab: Linked): boolean {
  return tab === "all" || (tab === "missing" ? lacksAnyLink(video) : linkedState(video) === tab);
}

const LINKED: { value: Linked; label: string }[] = [
  { value: "all", label: "Tất cả" },
  { value: "missing", label: "Thiếu link" },
  { value: "none", label: "Chưa gắn" },
  { value: "linked", label: "Đã gắn" },
  { value: "manual", label: "Dán tay" },
  { value: "review", label: "Cần xem lại" },
];

/** Three ways to see the same videos: a low table to scan, cards with their covers, or a list beside one video. */
type View = "table" | "cards" | "detail";
const VIEW_KEY = "reels-studio.affiliate-videos-view";

function useView(): [View, (next: View) => void] {
  const [view, setView] = useState<View>(() => {
    try {
      const saved = window.localStorage.getItem(VIEW_KEY);
      return saved === "cards" || saved === "detail" ? saved : "table";
    } catch {
      return "table";
    }
  });
  function choose(next: View) {
    setView(next);
    try {
      window.localStorage.setItem(VIEW_KEY, next);
    } catch {
      // A browser that refuses storage just forgets the choice.
    }
  }
  return [view, choose];
}

/** One short line per Page where the product's commission is not the member's own: whose it is, or that the product
 * will not be in that Page's comment at all (the Page is named only when the video is on several). Nothing is
 * refused: a teammate's video may carry a member's product. */
function commissionNote(product: string, line: AffiliateCommission, named: boolean): string {
  const what = named ? `${product} (${line.fanpage_name})` : product;
  if (line.kind === "no_link") {
    return `${what} → không có trong bình luận (chưa có link)`;
  }
  return `${what} → hoa hồng về ${line.user_name} (${line.kind === "saved_link" ? "link lưu sẵn" : "tài khoản Shopee của Page"})`;
}

/** The whole reason, on hover. */
function commissionWhy(line: AffiliateCommission): string {
  const page = `Page ${line.fanpage_name}`;
  if (line.kind === "no_link") {
    return `${page} chưa có tài khoản Shopee dùng được (có App ID) và sản phẩm chưa có link affiliate lưu sẵn, nên sản phẩm bị bỏ khỏi bình luận của Page này.`;
  }
  if (line.kind === "saved_link") {
    return `${page} chưa có tài khoản Shopee dùng được, nên bình luận dùng link lưu sẵn của người thêm sản phẩm (${line.user_name}); hoa hồng về tài khoản đó.`;
  }
  return `${page} có tài khoản Shopee riêng của chủ Page (${line.user_name}); link trong bình luận do tài khoản đó tạo nên hoa hồng về đó.`;
}

/** How the video's comments on Facebook stand: a failed comment first, then whether each Page's holds a link (from
 * what the app wrote and what the worker read on Facebook, a link pasted by hand included); TikTok's cart is set in
 * TikTok's app. */
function commentStatus(video: AffiliateVideo): {
  label: string;
  tone: "success" | "warning" | "idle" | "danger";
  tip?: string;
} {
  const facebook = video.posts.filter((post) => post.platform === "facebook");
  const failed = video.manual_comment ? undefined : facebook.find((post) => post.comment === "failed");
  if (failed) {
    return { label: "Lỗi bình luận", tone: "danger", tip: failed.comment_error ?? undefined };
  }
  const summary = linksSummary(facebook.map((post) => post.links));
  if (video.manual_comment) {
    return {
      label: `Dán tay · ${summary.label.charAt(0).toLowerCase()}${summary.label.slice(1)}`,
      tone: summary.tone,
      tip: "Link dán tay trên Facebook: app không viết hay sửa bình luận, chỉ đọc lại xem đã có link chưa",
    };
  }
  return {
    ...summary,
    tip:
      summary.tone === "success"
        ? undefined
        : "Bấm “Thêm link” để gắn sản phẩm; app viết hoặc sửa bình luận. Link dán tay trên Facebook được app đọc lại sau ít phút.",
  };
}

/** Lower case and one Unicode form, so a typed "Đ" or a composed vowel still finds the title. */
function folded(text: string): string {
  return text.normalize("NFC").toLocaleLowerCase("vi");
}

function pinnedText(video: AffiliateVideo): string {
  const links = video.products
    .filter((product) => usable(product) && product.url)
    .map((product) => `${product.name}: ${product.url}`);
  return [video.pinned_comment, ...links].filter(Boolean).join("\n");
}

/** The posted videos (Facebook reels, TikTok posts made by hand), each with the products attached to it. */
export default function PostedVideos() {
  // The table's page is in the address too, back to 1 when a filter changes.
  const tablePage = useUrlPage();
  const { message } = App.useApp();
  const { token } = theme.useToken();
  const { me } = useMe();
  const [videos, setVideos] = useState<AffiliateVideo[]>([]);
  // "Của tôi" or "Cả đội"; null until chosen (the default follows whether the member has a posted video).
  const [whosePick, setWhose] = useUrlChoice<Whose | null>("whose", null, ["mine", "all"]);
  const [approved, setApproved] = useState<AffiliateProduct[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState<number | null>(null);
  // The search and filters are in the address (the Affiliate page clears them when its tab changes).
  const [query, setQuery] = useUrlChoice<string>("q", "");
  const [platform, setPlatform] = useUrlChoice<AffiliateVideo["platform"] | null>("platform", null);
  const [fanpageId, setFanpageId] = useUrlId("fanpage");
  const [linked, setLinked] = useUrlChoice<Linked>("linked", "all", ["missing", "none", "linked", "manual", "review"]);
  // "Lọc theo sản phẩm": only the videos a product is attached to, so each product shows where its link goes.
  const [productId, setProductId] = useUrlId("product");
  const [view, chooseView] = useView();
  const [openId, setOpenId] = useState<number | null>(null);

  const reload = useCallback(async () => {
    try {
      const [loadedVideos, loadedProducts] = await Promise.all([
        api<AffiliateVideo[]>("/affiliate-products/videos"),
        api<AffiliateProduct[]>("/affiliate-products?status=approved"),
      ]);
      setVideos(loadedVideos);
      setApproved(loadedProducts);
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [message]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- loads on mount; state is set only after the request answers
    void reload();
  }, [reload]);

  async function save(video: AffiliateVideo, send: () => Promise<AffiliateVideo>) {
    // Each save sends the whole selection, so a second change must wait for the first answer.
    setSaving(video.id);
    try {
      const saved = await send();
      setVideos((rows) => rows.map((row) => (row.id === saved.id ? saved : row)));
    } catch (err) {
      message.error(errorMessage(err));
      await reload();
    } finally {
      setSaving(null);
    }
  }

  function attach(video: AffiliateVideo, productIds: number[]) {
    return save(video, () =>
      api<AffiliateVideo>(`/affiliate-products/videos/${video.id}`, "PUT", { product_ids: productIds }),
    );
  }

  function setManual(video: AffiliateVideo, manual: boolean) {
    return save(video, () => api<AffiliateVideo>(`/affiliate-products/videos/${video.id}/manual`, "PUT", { manual }));
  }

  /** "Facebook, time, Xem Reel", then where it is live (one Page or account by name; several as a logo and "+n"). */
  function where(video: AffiliateVideo) {
    return (
      <>
        <Typography.Text type="secondary" style={{ fontSize: 13 }}>
          {video.platform === "tiktok" ? "TikTok" : "Facebook"}, {formatDateTime(video.published_at)}
          {video.reel_url && (
            <>
              {", "}
              <a href={video.reel_url} target="_blank" rel="noreferrer">
                {video.platform === "tiktok" ? "Xem bài TikTok" : "Xem Reel"}
              </a>
            </>
          )}
        </Typography.Text>
        <PlacesChip
          places={video.posts.map((post) => ({
            platform: post.platform,
            name: post.name ?? "không rõ",
            owner: post.owner_id === me.id ? null : (post.owner_name ?? "chưa có chủ"),
            links: post.links,
          }))}
        />
      </>
    );
  }

  function title(video: AffiliateVideo) {
    return (
      <Link
        prefetch={false}
        href={`/videos/${video.id}`}
        style={{
          fontWeight: 500,
          display: "-webkit-box",
          WebkitLineClamp: 2,
          WebkitBoxOrient: "vertical",
          overflow: "hidden",
        }}
      >
        {video.title}
      </Link>
    );
  }

  /** The attached products as tags (× takes one off), "+ Gắn sản phẩm", then what to look at: a product that lost
   * its approval, and whose commission each link earns. The script's ideas show while nothing is attached. */
  function products(video: AffiliateVideo) {
    const attached = new Set(video.products.map((product) => product.id));
    const wanted = video.platform === "tiktok" ? "tiktok_shop" : "shopee";
    const option = (product: AffiliateProduct) => ({
      value: product.id,
      label:
        `${product.name} (~${product.expected_commission.toLocaleString("vi-VN")}đ)` +
        (product.created_by_id === me.id ? "" : `, người thêm: ${product.created_by}`),
    });
    // Facebook: only my own stock, as I post to my own Pages and a Page takes its owner's products (decision
    // 2026-11-30). TikTok Shop products go in no comment, so the team's are offered.
    const free = approved.filter(
      (product) =>
        !attached.has(product.id) &&
        product.problems.length === 0 &&
        product.platform === wanted &&
        (wanted === "tiktok_shop" || product.created_by_id === me.id),
    );
    // The video's own group first: its products were picked for this kind of video.
    const own = free.filter((product) => product.knowledge_topic_id === video.knowledge_topic_id);
    const rest = free.filter((product) => product.knowledge_topic_id !== video.knowledge_topic_id);
    const choices =
      own.length > 0 && rest.length > 0
        ? [
            { label: "Nhóm của video", options: own.map(option) },
            { label: "Nhóm khác", options: rest.map(option) },
          ]
        : free.map(option);
    const ids = video.products.map((product) => product.id);
    return (
      <Flex vertical gap={6}>
        <Flex wrap gap={6} align="center">
          {video.products.map((product) => (
            <Tag
              key={product.id}
              color={usable(product) ? undefined : "warning"}
              closable={saving !== video.id}
              closeIcon={<CloseOutlined aria-label={`Bỏ ${product.name} khỏi video`} />}
              onClose={(event) => {
                event.preventDefault();
                void attach(
                  video,
                  ids.filter((id) => id !== product.id),
                );
              }}
              style={{ marginInlineEnd: 0, paddingBlock: 2 }}
            >
              {product.name}
            </Tag>
          ))}
          <Select<number>
            aria-label={`Sản phẩm của video ${video.title}`}
            placeholder="+ Gắn sản phẩm"
            size="small"
            showSearch
            optionFilterProp="label"
            disabled={saving === video.id}
            value={null}
            options={choices}
            notFoundContent={
              wanted === "tiktok_shop"
                ? "Không còn sản phẩm đã duyệt nào"
                : "Không còn sản phẩm đã duyệt nào trong kho của bạn"
            }
            onChange={(id) => void attach(video, [...ids, id])}
            popupMatchSelectWidth={320}
            style={{ width: 160 }}
          />
        </Flex>
        <Flex wrap gap={4}>
          {video.products.map((product) => (
            <ProductActions key={product.id} productId={product.id} name={product.name} onChanged={reload} />
          ))}
        </Flex>
        {video.products
          .filter((product) => !usable(product))
          .map((product) => (
            <Typography.Text key={product.id} type="warning" style={{ fontSize: 12 }}>
              {product.status === "approved" ? "Không còn đạt tiêu chí" : "Đã bỏ duyệt"}: {product.name}
            </Typography.Text>
          ))}
        {video.products.flatMap((product) =>
          product.commission
            .filter((line) => line.kind === "no_link" || line.user_id !== me.id)
            .map((line) => (
              <Tooltip key={`${product.id}-${line.fanpage_id}`} title={commissionWhy(line)}>
                <Typography.Text
                  type={line.kind === "no_link" ? "danger" : "warning"}
                  style={{ fontSize: 12 }}
                  data-testid="commission-note"
                >
                  {commissionNote(product.name, line, product.commission.length > 1)}
                </Typography.Text>
              </Tooltip>
            )),
        )}
        {video.products.length === 0 && video.suggestions.length > 0 && (
          // One line, the whole list on hover: the row stays low enough to scan many videos.
          <Typography.Text
            type="secondary"
            style={{ fontSize: 12 }}
            ellipsis={{ tooltip: video.suggestions.join("; ") }}
          >
            Gợi ý: {video.suggestions.join("; ")}
          </Typography.Text>
        )}
      </Flex>
    );
  }

  async function copyComment(video: AffiliateVideo) {
    try {
      await navigator.clipboard.writeText(pinnedText(video));
      message.success("Đã sao chép bình luận và link");
    } catch {
      message.error("Trình duyệt không cho sao chép, hãy mở “Thêm link” rồi copy tay");
    }
  }

  /** Whether the comments hold a link, one button to finish it ("Thêm link" opens the products and comments beside
   * the list; "Xem bình luận" once every Page has one), and the rarer actions under ⋯. */
  function comment(video: AffiliateVideo) {
    const status = commentStatus(video);
    const onFacebook = video.posts.some((post) => post.platform === "facebook");
    const done = status.tone === "success";
    return (
      <Flex vertical gap={6} align="flex-start">
        <Tooltip title={status.tip}>
          <StatusText tone={status.tone} data-testid="comment-status">
            {status.label}
          </StatusText>
        </Tooltip>
        {onFacebook && (
          <Flex gap={4}>
            <VideoPostsButton
              videoId={video.id}
              onChanged={reload}
              label={done ? "Xem bình luận" : "Thêm link"}
              icon={done ? undefined : <LinkOutlined />}
            />
            <Dropdown
              trigger={["click"]}
              menu={{
                items: [
                  ...(video.products.some(usable) ? [{ key: "copy", label: "Sao chép bình luận và link" }] : []),
                  {
                    key: "manual",
                    label: video.manual_comment ? "Bỏ dán tay" : "Đã dán link tay",
                    disabled: saving === video.id,
                  },
                ],
                onClick: ({ key }) => {
                  if (key === "copy") {
                    void copyComment(video);
                  } else {
                    void setManual(video, !video.manual_comment);
                  }
                },
              }}
            >
              <Button size="small" icon={<EllipsisOutlined />} aria-label={`Thêm thao tác bình luận: ${video.title}`} />
            </Dropdown>
          </Flex>
        )}
      </Flex>
    );
  }

  // The filters narrow the videos first, so each tab counts what it would show.
  const words = folded(query.trim());
  const mineCount = videos.filter((video) => video.mine).length;
  const whose = whosePick ?? (mineCount > 0 ? "mine" : "all");
  const matching = videos.filter(
    (video) =>
      (whose === "all" || video.mine) &&
      (platform === null || video.platform === platform) &&
      (fanpageId === null || video.posts.some((post) => post.fanpage_id === fanpageId)) &&
      (!words || folded(video.title).includes(words)) &&
      (productId === null || video.products.some((product) => product.id === productId)),
  );
  // The products attached to at least one video, with how many, most used first.
  const uses = new Map<number, { name: string; count: number }>();
  for (const video of videos) {
    for (const product of video.products) {
      const seen = uses.get(product.id);
      uses.set(product.id, { name: product.name, count: (seen?.count ?? 0) + 1 });
    }
  }
  const productOptions = [...uses.entries()]
    .sort((a, b) => b[1].count - a[1].count || a[1].name.localeCompare(b[1].name, "vi"))
    .map(([id, { name, count }]) => ({ value: id, label: `${name} (${count} video)` }));
  // The Pages the videos are on, mine first.
  const pages = new Map<number, { label: string; mine: boolean }>();
  for (const video of videos) {
    for (const post of video.posts) {
      if (post.fanpage_id !== null && !pages.has(post.fanpage_id)) {
        const mine = post.owner_id === me.id;
        pages.set(post.fanpage_id, {
          label: mine ? (post.name ?? "") : `${post.name} (${post.owner_name ?? "chưa có chủ"})`,
          mine,
        });
      }
    }
  }
  const pageOptions = [...pages.entries()]
    .sort((a, b) => Number(b[1].mine) - Number(a[1].mine) || a[1].label.localeCompare(b[1].label, "vi"))
    .map(([id, { label }]) => ({ value: id, label }));
  const counts = Object.fromEntries(
    LINKED.map(({ value }) => [value, matching.filter((video) => inTab(video, value)).length]),
  ) as Record<Linked, number>;
  const shown = matching.filter((video) => inTab(video, linked));
  const filtered = Boolean(words) || platform !== null || fanpageId !== null || linked !== "all" || productId !== null;
  const emptyText = filtered
    ? "Không có video nào khớp"
    : whose === "mine" && videos.length > 0
      ? "Bạn chưa có video nào đã đăng. Chọn “Cả đội” để xem của mọi người."
      : "Chưa có video nào đã đăng";

  const columns: ColumnsType<AffiliateVideo> = [
    {
      title: "Video",
      key: "video",
      width: 400,
      render: (_, video) => (
        <Flex gap={12} align="flex-start" style={{ maxWidth: 400 }}>
          <VideoThumbnail name={video.title} url={video.thumbnail_url} width={40} />
          <Flex vertical gap={4} style={{ minWidth: 0 }}>
            {title(video)}
            {where(video)}
          </Flex>
        </Flex>
      ),
    },
    { title: "Sản phẩm", key: "products", width: 400, render: (_, video) => products(video) },
    { title: "Bình luận", key: "comment", width: 170, render: (_, video) => comment(video) },
  ];

  const open = shown.find((video) => video.id === openId) ?? shown[0];

  return (
    <>
      <Flex wrap gap={12} align="center" style={{ marginBottom: 4 }}>
        <Input
          aria-label="Tìm theo tiêu đề video"
          prefix={<SearchOutlined />}
          placeholder="Tìm theo tiêu đề video…"
          allowClear
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          style={{ flex: "1 1 200px", maxWidth: 320 }}
        />
        <WhoseFilter value={whose} onChange={setWhose} mine={mineCount} all={videos.length} />
        <FilterSelect
          aria-label="Lọc theo Page"
          placeholder="Mọi Page"
          value={fanpageId}
          onChange={(value) => setFanpageId(value ?? null)}
          options={pageOptions}
          style={{ width: 200 }}
        />
        <FilterSelect
          aria-label="Lọc theo nền tảng"
          placeholder="Mọi nền tảng"
          value={platform}
          onChange={(value) => setPlatform(value ?? null)}
          options={[
            { value: "facebook", label: "Facebook" },
            { value: "tiktok", label: "TikTok" },
          ]}
          style={{ width: 150 }}
        />
        <FilterSelect
          aria-label="Lọc theo sản phẩm"
          placeholder="Mọi sản phẩm"
          value={productId}
          onChange={(value) => setProductId(value ?? null)}
          options={productOptions}
          notFoundContent="Chưa video nào gắn sản phẩm"
          style={{ width: 220, maxWidth: "100%" }}
        />
        <Segmented<View>
          aria-label="Kiểu hiển thị"
          value={view}
          onChange={chooseView}
          style={{ marginLeft: "auto" }}
          // Named, not icons alone: three views (the owner's choice, 2026-11-09) need words to tell apart.
          options={[
            { value: "table", icon: <TableOutlined />, label: "Bảng", title: "Dạng bảng" },
            { value: "cards", icon: <AppstoreOutlined />, label: "Thẻ", title: "Dạng thẻ" },
            { value: "detail", icon: <ProfileOutlined />, label: "Chi tiết", title: "Danh sách và chi tiết" },
          ]}
        />
      </Flex>
      {/* A filter, so it looks like one, not like a second row of the page's tabs. */}
      <div aria-label="Lọc theo sản phẩm đã gắn" role="group">
        <Segmented<Linked>
          value={linked}
          onChange={setLinked}
          options={LINKED.map(({ value, label }) => ({
            value,
            // "Thiếu link" in the warning colour while some video lacks one: the tab a member works through.
            label:
              value === "missing" && counts.missing > 0 ? (
                <span style={{ color: token.colorWarningText }}>
                  <LinkOutlined /> {label} ({counts[value]})
                </span>
              ) : (
                `${label} (${counts[value]})`
              ),
          }))}
        />
      </div>

      {view === "table" && (
        <Card styles={{ body: { padding: 0 } }}>
          <VideoTable<AffiliateVideo>
            rowKey="id"
            columns={columns}
            rows={shown}
            loading={loading}
            page={tablePage}
            empty={emptyText}
            actions={(video) => (
              <VideoActions video={{ id: video.id, title: video.title, topic: video.title }} onChanged={reload} />
            )}
            actionsWidth={56}
          />
        </Card>
      )}

      {view === "cards" &&
        (shown.length === 0 ? (
          <EmptyState description={loading ? "Đang tải…" : emptyText} />
        ) : (
          <div
            style={{
              display: "grid",
              gap: 12,
              gridTemplateColumns: "repeat(auto-fill, minmax(min(100%, 340px), 1fr))",
            }}
          >
            {shown.map((video) => (
              <Card key={video.id} size="small" data-testid="video-card">
                <Flex gap={12} align="flex-start">
                  <VideoThumbnail name={video.title} url={video.thumbnail_url} width={72} />
                  <Flex vertical gap={6} style={{ minWidth: 0, flex: 1 }}>
                    {title(video)}
                    {where(video)}
                    {products(video)}
                    {comment(video)}
                  </Flex>
                </Flex>
              </Card>
            ))}
          </div>
        ))}

      {view === "detail" &&
        (shown.length === 0 || !open ? (
          <EmptyState description={loading ? "Đang tải…" : emptyText} />
        ) : (
          <div
            style={{
              display: "grid",
              gap: 16,
              gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 320px), 1fr))",
              alignItems: "start",
            }}
          >
            <Card size="small" styles={{ body: { padding: 4 } }}>
              {shown.map((video) => {
                const status = commentStatus(video);
                return (
                  <button
                    key={video.id}
                    type="button"
                    onClick={() => setOpenId(video.id)}
                    aria-current={video.id === open.id}
                    style={{
                      display: "flex",
                      gap: 10,
                      width: "100%",
                      padding: 8,
                      border: 0,
                      borderRadius: 8,
                      textAlign: "left",
                      cursor: "pointer",
                      background: video.id === open.id ? "var(--ant-color-primary-bg)" : "transparent",
                    }}
                  >
                    <VideoThumbnail name={video.title} url={video.thumbnail_url} width={32} />
                    <Flex vertical gap={2} style={{ minWidth: 0 }}>
                      <Typography.Text strong ellipsis>
                        {video.title}
                      </Typography.Text>
                      <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                        {formatDateTime(video.published_at)}, {video.products.length} sản phẩm
                      </Typography.Text>
                      <StatusText tone={status.tone}>{status.label}</StatusText>
                    </Flex>
                  </button>
                );
              })}
            </Card>
            <Card size="small" data-testid="video-detail">
              <Flex gap={16} align="flex-start">
                <VideoThumbnail name={open.title} url={open.thumbnail_url} width={96} />
                <Flex vertical gap={8} style={{ minWidth: 0, flex: 1 }}>
                  {title(open)}
                  {where(open)}
                  <Typography.Text type="secondary">Sản phẩm</Typography.Text>
                  {products(open)}
                  {open.suggestions.length > 0 && open.products.length > 0 && (
                    <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                      Gợi ý từ kịch bản: {open.suggestions.join("; ")}
                    </Typography.Text>
                  )}
                  <Typography.Text type="secondary">Bình luận</Typography.Text>
                  {comment(open)}
                </Flex>
              </Flex>
            </Card>
          </div>
        ))}
    </>
  );
}

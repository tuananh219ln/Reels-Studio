"use client";

import EmptyState from "@/components/EmptyState";
import FilterSelect from "@/components/FilterSelect";
import { useMe } from "@/components/MeContext";
import {
  api,
  errorMessage,
  type AffiliateOptions,
  type AffiliateProduct,
  type AffiliateProductFilter,
  type AffiliateProductPage,
  type ProductSort,
  type ProductStatusTab,
} from "@/lib/api";
import { useStoredChoice } from "@/lib/storedChoice";
import { useUrlChoice, useUrlId, useUrlPage } from "@/lib/urlState";
import {
  AppstoreOutlined,
  BarsOutlined,
  DownOutlined,
  DownloadOutlined,
  FacebookFilled,
  PlusOutlined,
  SearchOutlined,
  SwapOutlined,
  SyncOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import { App, Button, Dropdown, Flex, Input, Progress, Segmented, Select, Space, Tooltip, Typography } from "antd";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import AddProductDrawer, { type AddMode } from "./AddProductDrawer";
import CustomLinkExport from "./CustomLinkExport";
import CustomLinkImport from "./CustomLinkImport";
import ProductBoard, { lanesOf } from "./ProductBoard";
import ProductModal from "./ProductModal";
import ProductTable, { PRODUCT_DEFAULT_PAGE_SIZE, PRODUCT_PAGE_SIZES } from "./ProductTable";
import SheetSync from "./SheetSync";

type Filters = { topicId?: number; platform?: string; q: string };

/** What the address may say for the table's tab and order; anything else reads as the first. */
const STAGES: ProductStatusTab[] = ["need_info", "pending", "approved"];
const SORTS: ProductSort[] = ["commission_asc", "sold_desc", "rating_desc", "created_desc", "updated_desc"];

const VIEW_KEY = "affiliate-products-view";
const viewListeners = new Set<() => void>();
let chosenView: "board" | "table" | null = null; // kept when the browser refuses storage
function readView(): "board" | "table" {
  if (chosenView) return chosenView;
  try {
    return window.localStorage.getItem(VIEW_KEY) === "board" ? "board" : "table";
  } catch {
    return "table";
  }
}
function writeView(next: "board" | "table") {
  chosenView = next;
  try {
    window.localStorage.setItem(VIEW_KEY, next);
  } catch {
    // Not remembered across visits; the choice still holds for this one.
  }
  viewListeners.forEach((listener) => listener());
}
function subscribeView(listener: () => void) {
  viewListeners.add(listener);
  return () => void viewListeners.delete(listener);
}

/** The query string of the filters that are set. */
function queryOf(values: Record<string, string | number | boolean | undefined>): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(values)) {
    if (value !== undefined && value !== "" && value !== false) params.set(name, String(value));
  }
  return params.toString();
}

/** What a view reads from the api, again whenever its address changes; `null` reads nothing. An answer that arrives
 * after a later one was asked for is dropped. */
function useRead<T>(path: string | null) {
  const { message } = App.useApp();
  const [read, setRead] = useState<{ data: T | null; loading: boolean }>({ data: null, loading: true });
  const asked = useRef(0);
  const reload = useCallback(
    async (quiet = false) => {
      if (path === null) return;
      const turn = ++asked.current;
      if (!quiet) setRead((before) => ({ ...before, loading: true }));
      try {
        const data = await api<T>(path);
        if (turn === asked.current) setRead({ data, loading: false });
      } catch (err) {
        if (turn !== asked.current) return;
        message.error(errorMessage(err));
        setRead((before) => ({ ...before, loading: false }));
      }
    },
    [message, path],
  );
  useEffect(() => {
    // A moment's wait, so typing in the search does not read once a letter.
    const timer = setTimeout(reload, 250);
    return () => clearTimeout(timer);
  }, [reload]);
  return { ...read, reload };
}

/** The product list, filtered by topic group (mine first, each with the Pages that post it), best
 * expected commission first: a table read a page at a time, or the board of its steps. */
export default function Products() {
  const { message } = App.useApp();
  const { me } = useMe();
  // The search, filters, tab, order and page are in the address (the Affiliate page clears them when its tab changes);
  // changing any of them goes back to page 1.
  const [q, setSearch] = useUrlChoice<string>("q", "");
  const [topicParam, setTopicParam] = useUrlId("group");
  const [platformParam, setPlatformParam] = useUrlChoice<string | null>("platform", null);
  // "Kho của": a member's id or "all"; null until chosen.
  const [ownerParam, setOwnerParam] = useUrlChoice<string | null>("owner", null);
  // "Hạng mục": the Sub_id1 a Google Sheet gives its products.
  const [category, setCategory] = useUrlChoice<string | null>("category", null);
  // "Việc cần làm": my products ready for content that have no video, or no photo post, yet.
  const [todo, setTodo] = useUrlChoice<"video" | "photo" | null>("todo", null, ["video", "photo"]);
  const [stage, setStage] = useUrlChoice<ProductStatusTab>("stage", "all", STAGES);
  // "Chưa có link" narrows the table to what Custom Link still has to convert.
  const [noLinkParam, setNoLinkParam] = useUrlChoice<string | null>("no_link", null, ["1"]);
  const [sort, setSort] = useUrlChoice<ProductSort>("sort", "commission_desc", SORTS);
  const { current: page, onChange: setPage } = useUrlPage();
  const [storedSize, storeSize] = useStoredChoice("affiliate-products-page-size", String(PRODUCT_DEFAULT_PAGE_SIZE));
  const pageSize = PRODUCT_PAGE_SIZES.find((size) => String(size) === storedSize) ?? PRODUCT_DEFAULT_PAGE_SIZE;
  const topicId = topicParam ?? undefined;
  const platform = platformParam ?? undefined;
  const filters: Filters = { q, topicId, platform };
  const setFilters = (next: Filters) => {
    setSearch(next.q);
    setTopicParam(next.topicId ?? null);
    setPlatformParam(next.platform ?? null);
  };
  const [options, setOptions] = useState<AffiliateOptions>({
    platforms: [],
    shop_types: { shopee: [], tiktok_shop: [] },
    topics: [],
    pages: [],
    shopee_lookup: false,
  });
  const [target, setTarget] = useState<AffiliateProduct | "new" | null>(null);
  const [adding, setAdding] = useState<AddMode | null>(null);
  const [syncing, setSyncing] = useState(false);
  // "Nhập / Xuất" opens these two.
  const [customLink, setCustomLink] = useState<"export" | "import" | null>(null);
  const [convertedFile, setConvertedFile] = useState<File | null>(null);
  // The table is the default; the member's choice of the board is remembered in this browser.
  const view = useSyncExternalStore(subscribeView, readView, () => "table" as const);

  const query = queryOf({ topic_id: topicId, platform, q: q.trim() });
  const askedOwner = ownerParam === "all" ? "all" : Number(ownerParam) || undefined;
  const filter: AffiliateProductFilter = {
    topic_id: topicId,
    platform,
    q: q.trim() || undefined,
    owner: askedOwner,
    category: category ?? undefined,
    todo: todo ?? undefined,
  };
  const noLink = noLinkParam === "1";
  const table = useRead<AffiliateProductPage>(
    view === "table"
      ? `/affiliate-products/page?${queryOf({ ...filter, status: stage, no_link: noLink, sort, page, page_size: pageSize })}`
      : null,
  );
  // The board shows every step at once, so it reads the whole list and narrows it here.
  const list = useRead<AffiliateProduct[]>(view === "board" ? `/affiliate-products?${query}` : null);
  const { reload: reloadActive } = view === "table" ? table : list;
  const reload = useCallback(() => reloadActive(true), [reloadActive]);

  const shownItems = (view === "table" ? table.data?.items : list.data) ?? [];
  const pending = shownItems.some((product) => product.lookup === "pending");
  useEffect(() => {
    // The worker reads a pasted link within seconds; the list follows it without a reload.
    if (!pending) {
      return;
    }
    const timer = setInterval(() => void reload(), 3000);
    return () => clearInterval(timer);
  }, [pending, reload]);

  const loadOptions = useCallback(() => {
    // Without the lists the selects stay empty and the api still refuses unknown values.
    api<AffiliateOptions>("/affiliate-products/options").then(setOptions, () => undefined);
  }, [setOptions]);

  useEffect(loadOptions, [loadOptions]);

  const changed = useCallback(async () => {
    await reload();
    loadOptions();
  }, [reload, loadOptions]);

  // "Kho của": a Page takes only its owner's products (decision 2026-11-30), so the list is read one member's stock at
  // a time. It starts on mine once I have a product here, else on everyone's; the counts follow it. The table's api
  // says which was applied; the board works it out the same way.
  const all = list.data ?? [];
  const boardOwner = askedOwner ?? (all.some((product) => product.created_by_id === me.id) ? me.id : "all");
  const owner = view === "table" ? (table.data?.owner ?? askedOwner ?? "all") : boardOwner;
  const owners =
    view === "table"
      ? (table.data?.owners ?? [])
      : [...new Map(all.map((product) => [product.created_by_id, product.created_by]))].map(([id, name]) => ({
          id,
          name,
        }));
  const ownerOptions = [
    { value: String(me.id), label: "Kho của tôi" },
    ...owners
      .filter((one) => one.id !== me.id)
      .sort((a, b) => a.name.localeCompare(b.name, "vi"))
      .map((one) => ({ value: String(one.id), label: `Kho của ${one.name}` })),
    { value: "all", label: "Mọi kho" },
  ];
  const categories =
    view === "table"
      ? (table.data?.categories ?? [])
      : [...new Set(all.flatMap((product) => (product.sub_id1 ? [product.sub_id1] : [])))].sort();
  const boardRows = all
    .filter((product) => boardOwner === "all" || product.created_by_id === boardOwner)
    .filter((product) => category === null || product.sub_id1 === category)
    .filter(
      (product) =>
        todo === null ||
        (product.created_by_id === me.id &&
          product.ready_for_content &&
          (todo === "video" ? product.video_state : product.photo_state) === "none"),
    );
  const lanes = lanesOf(boardRows);
  const progress =
    view === "table"
      ? {
          all: table.data?.counts.all ?? 0,
          ready: table.data?.ready_for_comments ?? 0,
          waiting: table.data?.waiting_link ?? 0,
          drafts: (table.data?.counts.need_info ?? 0) + (table.data?.counts.pending ?? 0),
        }
      : {
          all: boardRows.length,
          ready: lanes.ready.length,
          waiting: lanes.link.length,
          drafts: lanes.fill.length + lanes.waiting.length,
        };
  /** What keeps the rest of the list out of comments. */
  const left = [
    progress.waiting > 0 && `còn ${progress.waiting} món chưa có link`,
    progress.drafts > 0 && `còn ${progress.drafts} món chưa duyệt`,
  ]
    .filter(Boolean)
    .join(", ");
  const listed = view === "table" ? (table.data?.listed ?? 0) : all.length;
  // "Xuất danh sách (CSV)" follows the group, platform and search, and the tab as far as the api knows it (draft or approved).
  const exportQuery = [
    query,
    stage === "approved" ? "status=approved" : stage === "all" ? "" : "status=draft",
    owner === "all" ? "" : `owner_id=${owner}`,
  ]
    .filter(Boolean)
    .join("&");
  const open = options.topics.find((topic) => topic.id === topicId);
  const pagesOf = (id: number) => options.pages.filter((one) => one.knowledge_topic_id === id);

  /** "Duyệt": the ticked products (`product_ids`), or everything a `filter` matches. */
  async function approve(body: object) {
    try {
      const { approved, skipped } = await api<{ approved: number; skipped: number }>(
        "/affiliate-products/approve",
        "POST",
        body,
      );
      const note = skipped ? `; ${skipped} sản phẩm chưa đạt tiêu chí nên chưa được duyệt` : "";
      (skipped ? message.warning : message.success)(`Đã duyệt ${approved} sản phẩm${note}`);
    } catch (err) {
      message.error(errorMessage(err));
    }
    await reload();
  }

  const myTopics = options.topics.filter((topic) => topic.mine);
  const otherTopics = options.topics.filter((topic) => !topic.mine);
  const topicOption = (topic: AffiliateOptions["topics"][number]) => ({
    value: topic.id,
    label: topic.name,
    count: topic.product_count,
    pages: pagesOf(topic.id).map((page) => page.name),
  });
  const topicOptions = [
    ...(myTopics.length > 0 ? [{ label: "Nhóm của tôi", options: myTopics.map(topicOption) }] : []),
    ...(otherTopics.length > 0
      ? [{ label: myTopics.length > 0 ? "Nhóm khác" : "Các nhóm", options: otherTopics.map(topicOption) }]
      : []),
  ];
  // Only the member who made a group adds products to it (decision 2026-11-25); with no group open, any group of mine.
  const canAdd = open ? open.can_add : options.topics.some((topic) => topic.can_add);
  const cannotAdd = open
    ? `Chỉ người tạo nhóm “${open.name}” mới thêm được sản phẩm`
    : "Bạn chưa có nhóm nào để thêm sản phẩm";
  const needsGroup = "Chọn một nhóm chủ đề ở trên trước";
  const importExport = [
    {
      key: "file",
      icon: <UploadOutlined />,
      label: "Nhập file (Lấy link hàng loạt)",
      disabled: !canAdd,
      title: canAdd ? undefined : cannotAdd,
      onClick: () => setAdding("file"),
    },
    // Shopee's Custom Link page takes only its own Excel template; the CSV below is a list to read, not to upload.
    {
      key: "custom-link-export",
      icon: <DownloadOutlined />,
      label: "Xuất file Custom Link (Excel)",
      disabled: topicId === undefined,
      title: topicId === undefined ? needsGroup : undefined,
      onClick: () => setCustomLink("export"),
    },
    {
      key: "custom-link-import",
      icon: <UploadOutlined />,
      label: "Nhập kết quả Shopee",
      disabled: topicId === undefined,
      title: topicId === undefined ? needsGroup : undefined,
      onClick: () => setCustomLink("import"),
    },
    { type: "divider" as const },
    {
      key: "csv",
      icon: <DownloadOutlined />,
      label: <a href={`/api/affiliate-products/export.csv?${exportQuery}`}>Xuất danh sách (CSV)</a>,
    },
  ];

  const empty = (
    <EmptyState
      description={
        listed === 0
          ? open
            ? `Nhóm “${open.name}” chưa có sản phẩm nào`
            : "Chưa có sản phẩm nào"
          : "Không có sản phẩm nào khớp"
      }
      action={
        listed === 0 &&
        canAdd && (
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setAdding("links")}>
            Nhập sản phẩm đầu tiên
          </Button>
        )
      }
    />
  );

  return (
    <Flex vertical gap={12}>
      <Flex wrap gap={8} align="center">
        <FilterSelect<number>
          aria-label="Lọc theo nhóm"
          data-testid="product-group"
          placeholder="Tất cả nhóm"
          value={topicId}
          onChange={(value) => {
            setFilters({ ...filters, topicId: value ?? undefined });
          }}
          options={topicOptions}
          optionRender={(option) => (
            <Flex justify="space-between" gap={8}>
              <span>
                {option.label}
                {(option.data.pages as string[] | undefined)?.length ? (
                  <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                    {" "}
                    <FacebookFilled /> {(option.data.pages as string[]).join(", ")}
                  </Typography.Text>
                ) : null}
              </span>
              <Typography.Text type="secondary">{option.data.count as number}</Typography.Text>
            </Flex>
          )}
          style={{ width: 340, maxWidth: "100%", fontWeight: 600 }}
        />
        {open && (
          <Typography.Text type="secondary" style={{ fontSize: 13 }}>
            {pagesOf(open.id).length > 0
              ? `Dùng cho video của ${pagesOf(open.id).length} Page`
              : "Chưa Page nào đăng nhóm này"}
          </Typography.Text>
        )}
        <Space wrap style={{ marginLeft: "auto" }}>
          <Segmented<"board" | "table">
            aria-label="Cách xem sản phẩm"
            value={view}
            onChange={writeView}
            options={[
              { value: "board", label: "Quy trình", icon: <AppstoreOutlined /> },
              { value: "table", label: "Bảng", icon: <BarsOutlined /> },
            ]}
          />
          <Button icon={<SyncOutlined />} onClick={() => setSyncing(true)}>
            Đồng bộ sheet
          </Button>
          <Dropdown menu={{ items: importExport }} trigger={["click"]}>
            <Button icon={<SwapOutlined />}>
              Nhập / Xuất <DownOutlined />
            </Button>
          </Dropdown>
          <Tooltip title={canAdd ? undefined : cannotAdd}>
            <Button type="primary" icon={<PlusOutlined />} disabled={!canAdd} onClick={() => setAdding("links")}>
              Thêm sản phẩm
            </Button>
          </Tooltip>
        </Space>
      </Flex>
      <Flex wrap gap={12} align="center">
        <Select
          aria-label="Kho của"
          value={String(owner)}
          onChange={setOwnerParam}
          options={ownerOptions}
          style={{ width: 220 }}
        />
        {(categories.length > 0 || category !== null) && (
          <FilterSelect
            aria-label="Lọc theo hạng mục"
            placeholder="Mọi hạng mục"
            value={category ?? undefined}
            onChange={(value) => setCategory(value ?? null)}
            options={categories.map((one) => ({ value: one, label: one }))}
            style={{ width: 180 }}
          />
        )}
        <Input
          aria-label="Tìm theo sản phẩm hoặc shop"
          prefix={<SearchOutlined />}
          placeholder="Tìm theo sản phẩm hoặc shop…"
          allowClear
          value={q}
          onChange={(event) => setFilters({ ...filters, q: event.target.value })}
          style={{ flex: "1 1 200px", maxWidth: 320 }}
        />
        <FilterSelect<"video" | "photo">
          aria-label="Việc cần làm"
          placeholder="Việc cần làm"
          value={todo ?? undefined}
          onChange={(value) => setTodo(value ?? null)}
          options={[
            { value: "video", label: "Nên làm video" },
            { value: "photo", label: "Nên làm bài ảnh" },
          ]}
          style={{ width: 180 }}
        />
        <FilterSelect
          aria-label="Lọc theo nền tảng"
          placeholder="Mọi nền tảng"
          value={platform}
          onChange={(value) => setFilters({ ...filters, platform: value })}
          options={options.platforms}
          style={{ width: 160 }}
        />
      </Flex>
      <div data-testid="product-progress">
        <Flex justify="space-between" gap={8} wrap>
          <Typography.Text strong>
            {progress.ready} / {progress.all} sẵn sàng dùng trong bình luận
          </Typography.Text>
          <Typography.Text type={left ? "warning" : "secondary"}>
            {left || (progress.all > 0 && "tất cả đã sẵn sàng")}
          </Typography.Text>
        </Flex>
        <Progress
          percent={progress.all === 0 ? 0 : Math.round(((progress.ready + progress.waiting) / progress.all) * 100)}
          success={{ percent: progress.all === 0 ? 0 : Math.round((progress.ready / progress.all) * 100) }}
          showInfo={false}
          size="small"
          strokeColor="var(--ant-color-warning)"
        />
      </div>
      {view === "board" ? (
        list.data === null ? null : boardRows.length === 0 ? (
          empty
        ) : (
          <ProductBoard
            products={boardRows}
            topicId={topicId}
            options={options}
            needsGroup={needsGroup}
            onEdit={setTarget}
            onChanged={reload}
            onApprove={(ids) => approve({ product_ids: ids })}
            onCustomLink={setCustomLink}
          />
        )
      ) : (
        <ProductTable
          data={table.data}
          loading={table.loading}
          filter={{ ...filter, owner: table.data?.owner ?? askedOwner }}
          stage={stage}
          onStage={setStage}
          noLink={noLink}
          onNoLink={(next) => setNoLinkParam(next ? "1" : null)}
          sort={sort}
          onSort={setSort}
          onPage={(next, size) => {
            if (size !== pageSize) storeSize(String(size) as typeof storedSize);
            setPage(size === pageSize ? next : 1);
          }}
          showTopic={topicId === undefined}
          options={options}
          empty={empty}
          onEdit={setTarget}
          onChanged={reload}
          onApprove={approve}
        />
      )}
      <CustomLinkExport
        open={customLink === "export"}
        onClose={() => setCustomLink(null)}
        topicId={topicId}
        topicName={open?.name}
        pages={topicId === undefined ? [] : pagesOf(topicId).map((page) => ({ id: page.id, name: page.name }))}
        onConverted={(file) => {
          setConvertedFile(file);
          setCustomLink("import");
        }}
      />
      <CustomLinkImport
        open={customLink === "import"}
        initialFile={convertedFile}
        onClose={() => {
          setCustomLink(null);
          setConvertedFile(null);
        }}
        topicId={topicId}
        onDone={reload}
      />
      <AddProductDrawer
        mode={adding}
        options={options}
        startTopicId={topicId}
        onClose={() => setAdding(null)}
        onManual={() => {
          setAdding(null);
          setTarget("new");
        }}
        onDone={changed}
      />
      <SheetSync open={syncing} onClose={() => setSyncing(false)} onChanged={changed} />
      <ProductModal
        target={target}
        options={options}
        onClose={() => setTarget(null)}
        onImageChanged={reload}
        onDone={async () => {
          message.success("Đã lưu");
          setTarget(null);
          await changed();
        }}
      />
    </Flex>
  );
}

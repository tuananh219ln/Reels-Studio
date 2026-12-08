"use client";

import { DeleteOutlined, EditOutlined, MoreOutlined, PlusOutlined } from "@ant-design/icons";
import {
  App,
  Button,
  Dropdown,
  Flex,
  Form,
  Input,
  InputNumber,
  Modal,
  Popover,
  Segmented,
  Select,
  Tag,
  Typography,
} from "antd";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { COLORS } from "@/app/theme";
import EmptyState from "@/components/EmptyState";
import GuideButton from "@/components/GuideButton";
import PageHeader from "@/components/PageHeader";
import SansaleLookPicker from "@/components/video/SansaleLookPicker";
import { SANSALE_LOOKS, SANSALE_THEMES } from "@/components/video/sansaleTemplates";
import {
  api,
  errorMessage,
  type AffiliateProduct,
  type BuildpcCandidate,
  type BuildpcConfig,
  type BuildpcConfigSummary,
  type BuildpcSlot,
  type Compat,
  type CompatStatus,
  type Knowledge,
  type VideoDetail,
} from "@/lib/api";

const money = (value: number) => `${value.toLocaleString("vi-VN")}đ`;

/** A budget in words people say: 30_000_000 → "30 triệu", 1_500_000 → "1,5 triệu", 2_000_000_000 → "2 tỷ". */
function shortMoney(value: number): string {
  const unit = value >= 1_000_000_000 ? [1_000_000_000, "tỷ"] : [1_000_000, "triệu"];
  const amount = value / (unit[0] as number);
  return `${amount.toLocaleString("vi-VN", { maximumFractionDigits: 1 })} ${unit[1]}`;
}

/** Words that tell a stock product is of a part, in its name (the product list carries no category). */
const PART_WORDS: Record<string, string[]> = {
  MAINBOARD: ["mainboard", "main ", "bo mạch"],
  CPU: ["cpu", "vi xử lý"],
  RAM: ["ram"],
  SSD: ["ssd", "ổ cứng"],
  CASE: ["case", "vỏ máy", "vỏ case"],
  GPU: ["vga", "gpu", "card đồ họa", "card màn hình"],
  PSU: ["nguồn", "psu"],
  COOLER: ["tản", "cooler"],
};

function isOfPart(product: AffiliateProduct, part: string): boolean {
  const text = product.name.toLowerCase();
  return (PART_WORDS[part] ?? []).some((word) => text.includes(word));
}

/** The badge of a product in the list, and of each rule under it. */
const MARKS: Record<CompatStatus, { mark: string; color: string }> = {
  ok: { mark: "✓", color: "#15803D" },
  warn: { mark: "⚠", color: "#B45309" },
  unknown: { mark: "?", color: "#6B7280" },
};

function CompatRules({ compat, testid }: { compat: Compat; testid: string }) {
  return (
    <ul style={{ listStyle: "none", padding: 0, margin: 0 }} data-testid={testid}>
      {compat.rules.map((rule) => (
        <li key={rule.code} style={{ color: MARKS[rule.status].color, fontSize: 13 }}>
          {MARKS[rule.status].mark} {rule.message}
        </li>
      ))}
    </ul>
  );
}

const BADGES: Record<CompatStatus, string> = { ok: "Hợp", warn: "Cảnh báo", unknown: "Chưa đủ thông số" };

/** The badge of a chosen part in "Cả bộ 8 món": pressed, it lists what each rule says. */
function CompatBadge({ slot }: { slot: BuildpcSlot }) {
  if (!slot.compat) return null;
  const { status } = slot.compat;
  return (
    <Popover trigger="click" content={<CompatRules compat={slot.compat} testid="buildpc-rules" />}>
      <Button size="small" style={{ color: MARKS[status].color }} data-testid={`buildpc-badge-${slot.position}`}>
        {MARKS[status].mark} {BADGES[status]}
      </Button>
    </Popover>
  );
}

/** A product name with "|" or over 40 characters is not shown as it is in the video: the member words it. */
const needsDisplayName = (name: string) => name.includes("|") || name.length > 40;

/** The part's product as the episode takes it: the stock's, or the one typed in; null when it has none. */
const productOf = (slot: BuildpcSlot): { name: string; price: number } | null => slot.product ?? slot.manual;

/** Why "Tạo tập" is locked, or null when the episode can be made. A warning does not lock it: it asks first. */
function lockReason(slot: BuildpcSlot, displayName: string, typing: boolean): string | null {
  const product = productOf(slot);
  if (!product) return typing ? "Chưa nhập tên sản phẩm và giá deal." : "Chưa chọn sản phẩm đã duyệt trong kho.";
  if (slot.product?.variants_ambiguous && !slot.variant) return "Chưa ghi phân loại đã chọn.";
  if (needsDisplayName(product.name) && !displayName.trim()) return "Chưa nhập tên hiển thị trong video.";
  if (!slot.reference_price) return "Chưa nhập giá tham khảo sàn khác.";
  if (product.price >= slot.reference_price) return "Giá deal phải thấp hơn giá tham khảo.";
  return null;
}

type ConfigValues = { name: string; knowledge_topic_id: number; platform?: string; purpose?: string; budget: number };

function Tile({
  title,
  value,
  note,
  children,
}: {
  title: string;
  value: string;
  note?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="panel-card" style={{ minWidth: 0 }}>
      <Typography.Text type="secondary" style={{ fontSize: 13, display: "block" }}>
        {title}
      </Typography.Text>
      <Typography.Text strong style={{ fontSize: 22, display: "block" }}>
        {value}
      </Typography.Text>
      {note && (
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          {note}
        </Typography.Text>
      )}
      {children}
    </div>
  );
}

/** "Cấu hình Build PC": one PC of eight parts, a product of the group's Shopee stock for each, one episode a day (api
 * buildpc_config). The next part has its own frame, where the product and the reference price are chosen and the
 * episode is made: a "Săn Sale" video (docs/decisions/2026-12-05-sansale-buildpc-page.md). */
export default function BuildpcPage() {
  const { message, modal } = App.useApp();
  const router = useRouter();
  const [configs, setConfigs] = useState<BuildpcConfigSummary[]>([]);
  const [chosen, setChosen] = useState<number | null>(null);
  const [config, setConfig] = useState<BuildpcConfig | null>(null);
  const [topics, setTopics] = useState<Knowledge["topics"]>([]);
  const [editing, setEditing] = useState<BuildpcConfig | "new" | null>(null);
  const [stock, setStock] = useState<AffiliateProduct[]>([]);
  const [showAll, setShowAll] = useState(false);
  const [look, setLook] = useState<number | null>(null);
  // Without a pick the episode keeps the look of the one before (one look for the whole PC); true asks for another.
  const [differ, setDiffer] = useState(false);
  const [displayName, setDisplayName] = useState("");
  // The form's switch between a stock product and a typed one; null follows what the part holds.
  const [entry, setEntry] = useState<"stock" | "manual" | null>(null);
  const [typed, setTyped] = useState<{ name: string; price: number | null; url: string }>({
    name: "",
    price: null,
    url: "",
  });
  const [picking, setPicking] = useState(false);
  const [making, setMaking] = useState(false);
  const [candidates, setCandidates] = useState<BuildpcCandidate[]>([]);
  // The latest save of a part, so "Tạo tập" pressed straight after typing asks about what was just saved.
  const savingSlot = useRef<Promise<BuildpcConfig | null>>(Promise.resolve(null));

  const loadList = useCallback(async () => {
    try {
      const list = await api<BuildpcConfigSummary[]>("/buildpc-configs");
      setConfigs(list);
      setChosen((current) => current ?? list[0]?.id ?? null);
    } catch (err) {
      message.error(errorMessage(err));
    }
  }, [message]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- loading the page's list is the effect
    void loadList();
    api<Knowledge>("/knowledge")
      .then((knowledge) => setTopics(knowledge.topics))
      .catch((err) => message.error(errorMessage(err)));
  }, [loadList, message]);

  useEffect(() => {
    if (chosen === null) return;
    api<BuildpcConfig>(`/buildpc-configs/${chosen}`)
      .then(setConfig)
      .catch((err) => message.error(errorMessage(err)));
  }, [chosen, message]);

  const topic = config?.knowledge_topic_id;
  useEffect(() => {
    if (!topic) return;
    api<{ items: AffiliateProduct[] }>(
      `/affiliate-products/page?topic_id=${topic}&platform=shopee&status=approved&owner=all&page_size=100`,
    )
      .then((page) => setStock(page.items))
      .catch((err) => message.error(errorMessage(err)));
  }, [topic, message]);

  const nextPosition = config?.slots.find((slot) => !slot.video_id)?.position;
  const nextManual = config?.slots.find((slot) => !slot.video_id)?.manual ?? null;
  useEffect(() => {
    // The form starts from what the part holds when the next part changes; a save of the same part must not wipe the
    // field the member is still typing in, so the saved values are not a dependency.
    // eslint-disable-next-line react-hooks/set-state-in-effect -- following the next part is the effect
    setEntry(null);
    setTyped({ name: nextManual?.name ?? "", price: nextManual?.price ?? null, url: nextManual?.url ?? "" });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- see above: only a different next part starts the form again
  }, [nextPosition]);
  useEffect(() => {
    if (!config || !nextPosition) return;
    api<BuildpcCandidate[]>(`/buildpc-configs/${config.id}/slots/${nextPosition}/candidates`)
      .then(setCandidates)
      .catch((err) => message.error(errorMessage(err)));
  }, [config, nextPosition, message]);

  type SlotFields = {
    product_id?: number | null;
    manual?: { name: string; price: number; url: string } | null;
    reference_price?: number | null;
    variant?: string | null;
  };

  function saveSlot(slot: BuildpcSlot, fields: SlotFields) {
    if (!config) return;
    const url = `/buildpc-configs/${config.id}/slots/${slot.position}`;
    savingSlot.current = savingSlot.current.then(async () => {
      try {
        const next = await api<BuildpcConfig>(url, "PUT", fields);
        setConfig(next);
        if (fields.product_id !== undefined || fields.manual !== undefined) setDisplayName(""); // another product: its own name for the video
        // The variant is the name the video shows, until the member words their own.
        if (fields.variant !== undefined) {
          setDisplayName((shown) => (!shown.trim() || shown === slot.variant ? (fields.variant ?? "") : shown));
        }
        await loadList();
        return next;
      } catch (err) {
        message.error(errorMessage(err));
        return null;
      }
    });
  }

  /** The typed product is saved once it has a name and a price, and only when it differs from what the part holds. */
  function saveTyped(slot: BuildpcSlot) {
    const name = typed.name.trim();
    const url = typed.url.trim();
    if (!name || !typed.price) return;
    if (url && !/^https?:\/\/\S+$/.test(url)) return; // the field says what is wrong; nothing is saved until it is right
    if (slot.manual?.name === name && slot.manual.price === typed.price && (slot.manual.url ?? "") === url) return;
    saveSlot(slot, { manual: { name, price: typed.price, url } });
  }

  /** Asks first when the part has a warning; the episode is made either way the member chooses. */
  async function askEpisode(slot: BuildpcSlot) {
    const saved = await savingSlot.current;
    const current = saved?.id === config?.id ? saved?.slots.find((one) => one.id === slot.id) : undefined;
    const warnings = (current ?? slot).compat?.rules.filter((rule) => rule.status === "warn") ?? [];
    if (warnings.length === 0) return makeEpisode(slot);
    modal.confirm({
      title: `Tập ${slot.position} còn cảnh báo`,
      content: (
        <ul style={{ paddingLeft: 18, margin: 0 }} data-testid="buildpc-warnings">
          {warnings.map((rule) => (
            <li key={rule.code}>{rule.message}</li>
          ))}
        </ul>
      ),
      okText: "Vẫn tạo",
      cancelText: "Chọn món khác",
      onOk: () => makeEpisode(slot),
    });
  }

  async function remove() {
    if (!config) return;
    try {
      await api(`/buildpc-configs/${config.id}`, "DELETE");
      message.success("Đã xoá cấu hình");
      setConfig(null);
      setChosen(null);
      const list = await api<BuildpcConfigSummary[]>("/buildpc-configs");
      setConfigs(list);
      setChosen(list[0]?.id ?? null);
    } catch (err) {
      message.error(errorMessage(err));
    }
  }

  function confirmRemove() {
    modal.confirm({
      title: "Xoá cấu hình này?",
      content: "Các video đã tạo vẫn giữ nguyên.",
      okText: "Xoá",
      cancelText: "Huỷ",
      okButtonProps: { danger: true },
      onOk: remove,
    });
  }

  async function saved(next: BuildpcConfig) {
    setEditing(null);
    setConfig(next);
    setChosen(next.id);
    await loadList();
  }

  /** "Tạo tập n": the api fills the episode in from the part; then straight to the new video's page. */
  async function makeEpisode(slot: BuildpcSlot) {
    if (!config) return;
    setMaking(true);
    try {
      const video = await api<VideoDetail>("/videos", "POST", {
        topic: "",
        knowledge_topic_id: config.knowledge_topic_id,
        kind: "sansale-buildpc",
        slot_id: slot.id,
        ...(look !== null ? { look } : differ ? { different_look: true } : {}),
        ...(displayName.trim() ? { display_name: displayName.trim() } : {}),
      });
      router.push(`/videos/${video.id}`);
    } catch (err) {
      message.error(errorMessage(err));
      setMaking(false);
    }
  }

  const slots = config?.slots ?? [];
  const next = slots.find((slot) => !slot.video_id) ?? null;
  const done = slots.filter((slot) => slot.video_id).length;
  const planned = slots.reduce((sum, slot) => sum + slot.planned, 0);
  // Money and saving count only the parts whose episode was made (a video): a product chosen in "Món tiếp theo" is saved
  // to its part at once but is not bought yet. The same rule as "Tiến độ x / 8".
  const made = slots.filter((slot) => slot.video_id);
  const spent = made.reduce((sum, slot) => sum + (productOf(slot)?.price ?? 0), 0);
  const saving = made.reduce((sum, slot) => {
    const product = productOf(slot);
    return sum + (product && slot.reference_price ? slot.reference_price - product.price : 0);
  }, 0);
  // "Chọn từ kho" or "Tự điền": the part's own choice, until the member switches (the switch is only the form's).
  const typing = (entry ?? (next?.manual ? "manual" : "stock")) === "manual";
  const reason = next ? lockReason(next, displayName, typing) : null;
  const chosenProduct = next ? productOf(next) : null;
  const usedElsewhere = new Set(slots.filter((slot) => slot !== next && slot.product).map((slot) => slot.product!.id));
  // Best first (api): what fits, then what cannot be told, then what is warned.
  const rank = new Map(candidates.map((one, index) => [one.product_id, { ...one, index }]));
  const ofPart = next ? stock.filter((product) => rank.get(product.id)?.of_part || isOfPart(product, next.part)) : [];
  const offered = (showAll || ofPart.length === 0 ? stock : ofPart)
    .filter((product) => !usedElsewhere.has(product.id))
    .sort((a, b) => (rank.get(a.id)?.index ?? stock.length) - (rank.get(b.id)?.index ?? stock.length));
  const picked = look !== null ? SANSALE_LOOKS[look - 1] : null;

  return (
    <>
      <PageHeader
        title="Cấu hình Build PC"
        description="Mỗi ngày một món, mỗi món một tập video. Chọn sản phẩm cho món tiếp theo rồi bấm Tạo tập."
        actions={
          <>
            <GuideButton screen="buildpc" />
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setEditing("new")} data-testid="new-config">
              Tạo cấu hình
            </Button>
          </>
        }
      />
      {configs.length === 0 ? (
        <EmptyState description="Chưa có cấu hình nào. Bấm “Tạo cấu hình” để lên kế hoạch cho một bộ PC." />
      ) : (
        <>
          <Flex wrap gap={12} align="flex-end" style={{ marginBottom: 16 }}>
            <Flex vertical gap={4} style={{ flex: "1 1 300px", maxWidth: 560 }}>
              <label htmlFor="buildpc-config" style={{ fontSize: 13 }}>
                Cấu hình
              </label>
              <Select
                id="buildpc-config"
                style={{ width: "100%", minHeight: 44 }}
                value={chosen ?? undefined}
                onChange={setChosen}
                options={configs.map((one) => ({
                  value: one.id,
                  label: `${[one.platform || one.name, one.purpose, shortMoney(one.budget)].filter(Boolean).join(" · ")} — ${one.made}/${one.total} món`,
                }))}
                data-testid="config-select"
              />
            </Flex>
            {config?.can_edit && (
              <>
                <Button icon={<EditOutlined />} onClick={() => setEditing(config)} style={{ minHeight: 44 }}>
                  Sửa
                </Button>
                <Dropdown
                  trigger={["click"]}
                  menu={{
                    items: [
                      {
                        key: "delete",
                        icon: <DeleteOutlined />,
                        label: "Xoá cấu hình",
                        danger: true,
                        onClick: confirmRemove,
                      },
                    ],
                  }}
                >
                  <Button icon={<MoreOutlined />} aria-label="Thêm thao tác" style={{ minWidth: 44, minHeight: 44 }} />
                </Dropdown>
              </>
            )}
          </Flex>
          {config && (
            <>
              <div
                style={{
                  display: "grid",
                  gap: 12,
                  gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                  marginBottom: 16,
                }}
                data-testid="buildpc-stats"
              >
                <Tile title="Ngân sách" value={money(config.budget)} note={`Dự kiến 8 món ${money(planned)}`} />
                <Tile title="Đã chi" value={money(spent)} note={`Còn lại ${money(config.budget - spent)}`} />
                <Tile
                  title="Tiết kiệm so với giá tham khảo"
                  value={money(saving)}
                  note="Cộng dồn từ các món đã tạo tập"
                />
                <Tile title="Tiến độ" value={`${done} / 8 món`}>
                  <Flex gap={4} style={{ marginTop: 8 }} aria-hidden>
                    {slots.map((slot) => (
                      <span
                        key={slot.id}
                        style={{
                          flex: 1,
                          height: 8,
                          borderRadius: 4,
                          background: slot.video_id ? COLORS.brand : "#D9DCE0",
                        }}
                      />
                    ))}
                  </Flex>
                </Tile>
              </div>

              {next ? (
                <div
                  className="panel-card"
                  style={{ border: `2px solid ${COLORS.brand}`, marginBottom: 16 }}
                  data-testid="buildpc-next"
                >
                  <Flex wrap justify="space-between" gap={8} style={{ marginBottom: 12 }}>
                    <Typography.Text strong style={{ fontSize: 16 }}>
                      Món tiếp theo · Tập {next.position} · {next.label}
                    </Typography.Text>
                    <Typography.Text type="secondary">Ngân sách dự kiến {money(next.planned)}</Typography.Text>
                  </Flex>
                  <Flex vertical gap={12}>
                    <Segmented
                      aria-label="Cách có sản phẩm"
                      value={typing ? "manual" : "stock"}
                      disabled={!config.can_edit}
                      onChange={(value) => {
                        setEntry(value as "stock" | "manual");
                        // Back to the stock: the typed product goes, so the part is not made from it by mistake.
                        if (value === "stock" && next.manual) saveSlot(next, { manual: null });
                      }}
                      options={[
                        { value: "stock", label: "Chọn từ kho" },
                        { value: "manual", label: "Tự điền" },
                      ]}
                      data-testid="buildpc-entry"
                    />
                    {typing && (
                      <Flex wrap gap={12} data-testid="buildpc-manual">
                        <Flex vertical gap={4} style={{ flex: "2 1 280px" }}>
                          <label htmlFor="buildpc-manual-name" style={{ fontSize: 13 }}>
                            Tên sản phẩm
                          </label>
                          <Input
                            id="buildpc-manual-name"
                            maxLength={120}
                            disabled={!config.can_edit}
                            value={typed.name}
                            placeholder="Ví dụ: Mainboard ASUS TUF GAMING B760M-PLUS WIFI D4"
                            onChange={(event) => setTyped({ ...typed, name: event.target.value })}
                            onBlur={() => saveTyped(next)}
                            style={{ minHeight: 44 }}
                            data-testid="buildpc-manual-name"
                          />
                        </Flex>
                        <Flex vertical gap={4} style={{ flex: "1 1 200px" }}>
                          <label htmlFor="buildpc-manual-price" style={{ fontSize: 13 }}>
                            Giá deal
                          </label>
                          <InputNumber
                            id="buildpc-manual-price"
                            min={1000}
                            step={10000}
                            precision={0}
                            controls={false}
                            disabled={!config.can_edit}
                            value={typed.price}
                            formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
                            parser={(value) => Number((value ?? "").replaceAll(".", ""))}
                            onChange={(value) =>
                              setTyped({ ...typed, price: typeof value === "number" ? value : null })
                            }
                            onBlur={() => saveTyped(next)}
                            style={{ width: "100%", minHeight: 44 }}
                            addonAfter="đ"
                            data-testid="buildpc-manual-price"
                          />
                        </Flex>
                        <Flex vertical gap={4} style={{ flex: "1 1 100%" }}>
                          <label htmlFor="buildpc-manual-url" style={{ fontSize: 13 }}>
                            Link affiliate (không bắt buộc)
                          </label>
                          <Input
                            id="buildpc-manual-url"
                            maxLength={500}
                            disabled={!config.can_edit}
                            value={typed.url}
                            status={
                              typed.url.trim() && !/^https?:\/\/\S+$/.test(typed.url.trim()) ? "error" : undefined
                            }
                            placeholder="https://s.shopee.vn/… (bình luận ghim sẽ ghi “Săn tại đây: link”)"
                            onChange={(event) => setTyped({ ...typed, url: event.target.value })}
                            onBlur={() => saveTyped(next)}
                            style={{ minHeight: 44 }}
                            data-testid="buildpc-manual-url"
                          />
                        </Flex>
                        <Typography.Text type="secondary" style={{ fontSize: 12, flex: "1 1 100%" }}>
                          Ảnh sản phẩm dán ở trang video sau khi tạo tập.
                        </Typography.Text>
                      </Flex>
                    )}
                    {!typing && (
                      <Flex vertical gap={4}>
                        <label htmlFor="buildpc-next-product" style={{ fontSize: 13 }}>
                          Sản phẩm đã duyệt trong kho
                        </label>
                        <Select
                          id="buildpc-next-product"
                          allowClear
                          showSearch
                          disabled={!config.can_edit}
                          optionFilterProp="label"
                          placeholder={`Chọn ${next.label} đã duyệt`}
                          style={{ width: "100%", minHeight: 44 }}
                          value={next.product?.id}
                          onChange={(id) => saveSlot(next, { product_id: id ?? null })}
                          options={[
                            ...(next.product && !offered.some((one) => one.id === next.product?.id)
                              ? [{ value: next.product.id, label: next.product.name }]
                              : []),
                            ...offered.map((product) => {
                              const status = rank.get(product.id)?.status;
                              const mark = status ? `${MARKS[status].mark} ` : "";
                              return {
                                value: product.id,
                                label: `${mark}${product.name.slice(0, 70)} · ${money(product.price)}`,
                              };
                            }),
                          ]}
                          data-testid={`slot-product-${next.position}`}
                        />
                        {ofPart.length === 0 && stock.length > 0 && (
                          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                            Kho chưa có sản phẩm ghi đúng loại {next.label}, đang hiện cả kho.
                          </Typography.Text>
                        )}
                        {ofPart.length > 0 && (
                          <Button
                            type="link"
                            size="small"
                            style={{ alignSelf: "flex-start", padding: 0 }}
                            onClick={() => setShowAll(!showAll)}
                          >
                            {showAll ? `Chỉ hiện ${next.label}` : "Hiện cả kho"}
                          </Button>
                        )}
                        {next.compat && <CompatRules compat={next.compat} testid="buildpc-compat" />}
                      </Flex>
                    )}
                    {next.product?.variants_ambiguous && (
                      <Flex vertical gap={4}>
                        <label htmlFor="buildpc-next-variant" style={{ fontSize: 13 }}>
                          Phân loại (bắt buộc)
                        </label>
                        <Input
                          id="buildpc-next-variant"
                          maxLength={60}
                          disabled={!config.can_edit}
                          defaultValue={next.variant ?? ""}
                          key={`${next.id}-${next.product.id}`}
                          status={next.variant ? undefined : "error"}
                          placeholder="Ví dụ: i5 14400F, 750W"
                          onBlur={(event) => {
                            const value = event.target.value.trim() || null;
                            if (value !== next.variant) saveSlot(next, { variant: value });
                          }}
                          style={{ minHeight: 44 }}
                          data-testid="buildpc-next-variant"
                        />
                      </Flex>
                    )}
                    {chosenProduct && (
                      <Flex vertical gap={4}>
                        <label htmlFor="buildpc-next-display" style={{ fontSize: 13 }}>
                          Tên hiển thị trong video
                          {needsDisplayName(chosenProduct.name) ? " (bắt buộc)" : " (không bắt buộc)"}
                        </label>
                        <Input
                          id="buildpc-next-display"
                          maxLength={60}
                          value={displayName}
                          disabled={!config.can_edit}
                          status={needsDisplayName(chosenProduct.name) && !displayName.trim() ? "error" : undefined}
                          placeholder={
                            needsDisplayName(chosenProduct.name)
                              ? "Ghi rõ phiên bản ứng với giá deal"
                              : "Để trống thì dùng tên sản phẩm"
                          }
                          onChange={(event) => setDisplayName(event.target.value)}
                          style={{ minHeight: 44 }}
                          data-testid="buildpc-next-display"
                        />
                        {needsDisplayName(chosenProduct.name) && (
                          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                            Tên sản phẩm có dấu | hoặc dài quá 40 ký tự nên không đưa nguyên vào video. Ghi rõ phiên bản
                            ứng với giá deal.
                          </Typography.Text>
                        )}
                      </Flex>
                    )}
                    <Flex wrap gap={12}>
                      {!typing && (
                        <Flex vertical gap={4} style={{ flex: "1 1 200px" }}>
                          <label htmlFor="buildpc-next-deal" style={{ fontSize: 13 }}>
                            Giá deal (lấy từ kho)
                          </label>
                          <InputNumber
                            id="buildpc-next-deal"
                            readOnly
                            controls={false}
                            value={next.product?.price}
                            placeholder="Chọn sản phẩm để có giá"
                            formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
                            style={{ width: "100%", minHeight: 44 }}
                            addonAfter="đ"
                          />
                        </Flex>
                      )}
                      <Flex vertical gap={4} style={{ flex: "1 1 200px" }}>
                        <label htmlFor="buildpc-next-reference" style={{ fontSize: 13 }}>
                          Giá tham khảo sàn khác
                        </label>
                        <InputNumber
                          id="buildpc-next-reference"
                          min={1000}
                          step={10000}
                          precision={0}
                          controls={false}
                          disabled={!config.can_edit}
                          defaultValue={next.reference_price ?? undefined}
                          key={`${next.id}-${next.reference_price}`}
                          formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
                          parser={(value) => Number((value ?? "").replaceAll(".", ""))}
                          onBlur={(event) => {
                            const value = Number(event.target.value.replace(/\D/g, ""));
                            const price = value > 0 ? value : null;
                            if (price !== next.reference_price) saveSlot(next, { reference_price: price });
                          }}
                          style={{ width: "100%", minHeight: 44 }}
                          addonAfter="đ"
                          data-testid="buildpc-next-reference"
                        />
                      </Flex>
                    </Flex>
                    <Flex wrap gap={8} align="center" data-testid="buildpc-look">
                      <Typography.Text type="secondary">Mẫu video:</Typography.Text>
                      <Typography.Text>
                        {picked
                          ? `Mẫu ${String(picked.number).padStart(2, "0")} · ${SANSALE_THEMES[picked.theme].name}`
                          : differ
                            ? "Khác tập trước"
                            : done > 0
                              ? "Giống tập trước"
                              : "Mẫu 01 (tập đầu của bộ)"}
                      </Typography.Text>
                      <Button type="link" onClick={() => setPicking(true)} style={{ minHeight: 44 }}>
                        Chọn mẫu khác
                      </Button>
                      {!picked && done > 0 && (
                        <Button type="link" onClick={() => setDiffer(!differ)} style={{ minHeight: 44 }}>
                          {differ ? "Giống tập trước" : "Khác tập trước"}
                        </Button>
                      )}
                      {picked && (
                        <Button type="link" onClick={() => setLook(null)} style={{ minHeight: 44 }}>
                          Bỏ chọn mẫu
                        </Button>
                      )}
                    </Flex>
                    <Flex wrap gap={12} align="center">
                      <Button
                        type="primary"
                        size="large"
                        disabled={reason !== null || !config.can_edit}
                        loading={making}
                        aria-describedby="buildpc-next-reason"
                        data-testid={`slot-episode-${next.position}`}
                        onClick={() => void askEpisode(next)}
                        style={{ minHeight: 44 }}
                      >
                        Tạo tập {next.position}
                      </Button>
                      <Typography.Text
                        type={reason ? "danger" : "secondary"}
                        id="buildpc-next-reason"
                        data-testid="buildpc-next-reason"
                      >
                        {!config.can_edit
                          ? "Chỉ người tạo cấu hình mới tạo được tập."
                          : (reason ?? "Hook, thông số và phụ đề được điền tạm từ tên và giá, bạn sửa ở trang video.")}
                      </Typography.Text>
                    </Flex>
                  </Flex>
                </div>
              ) : (
                <div className="panel-card" style={{ marginBottom: 16 }} data-testid="buildpc-next">
                  <Typography.Text strong>Đã đủ 8 món, cấu hình này xong.</Typography.Text>
                </div>
              )}

              <Typography.Title level={5} style={{ margin: "0 0 8px" }}>
                Cả bộ 8 món
              </Typography.Title>
              <Flex vertical gap={8} data-testid="buildpc-list">
                {slots.map((slot) => {
                  const isNext = slot === next;
                  const muted = !slot.video_id && !isNext;
                  return (
                    <Flex
                      key={slot.id}
                      wrap
                      align="center"
                      gap="4px 12px"
                      className="panel-card"
                      style={{ background: isNext ? COLORS.primaryBg : undefined, opacity: muted ? 0.75 : 1 }}
                      data-testid={`buildpc-row-${slot.position}`}
                    >
                      <span
                        style={{
                          width: 32,
                          height: 32,
                          borderRadius: 8,
                          display: "inline-flex",
                          alignItems: "center",
                          justifyContent: "center",
                          fontWeight: 700,
                          background: slot.video_id ? "#DCFCE7" : isNext ? COLORS.brand : "#EEF0F2",
                          color: isNext && !slot.video_id ? COLORS.brandInk : COLORS.text,
                        }}
                      >
                        {slot.position}
                      </span>
                      <Typography.Text strong style={{ minWidth: 84 }}>
                        {slot.label}
                      </Typography.Text>
                      {slot.video_id ? (
                        <>
                          <Typography.Text style={{ flex: "1 1 220px", minWidth: 0 }}>
                            {slot.short_name ?? productOf(slot)?.name.slice(0, 70) ?? "Sản phẩm đã bị xoá"}
                          </Typography.Text>
                          <Typography.Text type="secondary">
                            {productOf(slot) ? money(productOf(slot)!.price) : "–"}
                            {slot.reference_price ? ` · tham khảo ${money(slot.reference_price)}` : ""}
                          </Typography.Text>
                          <Flex gap={4} wrap data-testid={`buildpc-tags-${slot.position}`}>
                            {slot.video_tags.map((tag) => (
                              <Tag key={tag.id} color={tag.warn ? "orange" : tag.id === "posted" ? "green" : undefined}>
                                {tag.text}
                              </Tag>
                            ))}
                          </Flex>
                          <CompatBadge slot={slot} />
                          <Link href={`/videos/${slot.video_id}`}>Mở video</Link>
                        </>
                      ) : isNext ? (
                        <>
                          <Typography.Text style={{ flex: "1 1 220px" }}>
                            Đang làm: chọn sản phẩm ở khung phía trên
                          </Typography.Text>
                          <Typography.Text type="secondary">Dự kiến {money(slot.planned)}</Typography.Text>
                        </>
                      ) : (
                        <>
                          <Typography.Text type="secondary" style={{ flex: "1 1 220px" }}>
                            Chưa tới
                          </Typography.Text>
                          <Typography.Text type="secondary">Dự kiến {money(slot.planned)}</Typography.Text>
                        </>
                      )}
                    </Flex>
                  );
                })}
              </Flex>
            </>
          )}
        </>
      )}
      <ConfigModal
        target={editing}
        topics={topics}
        onClose={() => setEditing(null)}
        onSaved={saved}
        onError={(text) => message.error(text)}
      />
      <SansaleLookPicker
        open={picking}
        current={picked?.id}
        onClose={() => setPicking(false)}
        onPick={(number) => {
          setLook(number);
          setPicking(false);
        }}
      />
    </>
  );
}

function ConfigModal({
  target,
  topics,
  onClose,
  onSaved,
  onError,
}: {
  target: BuildpcConfig | "new" | null;
  topics: Knowledge["topics"];
  onClose: () => void;
  onSaved: (config: BuildpcConfig) => void;
  onError: (text: string) => void;
}) {
  const [form] = Form.useForm<ConfigValues>();
  const [busy, setBusy] = useState(false);
  const existing = target && target !== "new" ? target : null;
  // The group of PC products is the default for a new one.
  const pc = topics.find((topic) => /\bpc\b/i.test(topic.name));

  async function submit(values: ConfigValues) {
    setBusy(true);
    try {
      const body = { ...values, platform: values.platform ?? "", purpose: values.purpose ?? "" };
      onSaved(
        existing
          ? await api<BuildpcConfig>(`/buildpc-configs/${existing.id}`, "PATCH", body)
          : await api<BuildpcConfig>("/buildpc-configs", "POST", body),
      );
    } catch (err) {
      onError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      title={existing ? "Sửa cấu hình" : "Tạo cấu hình"}
      open={target !== null}
      onCancel={busy ? undefined : onClose}
      onOk={() => form.submit()}
      okText={existing ? "Lưu" : "Tạo"}
      cancelText="Huỷ"
      confirmLoading={busy}
      destroyOnHidden
      afterClose={() => form.resetFields()}
    >
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={submit}
        initialValues={
          existing ? { ...existing } : { knowledge_topic_id: pc?.id, budget: 30_000_000, platform: "", purpose: "" }
        }
      >
        <Form.Item name="name" label="Tên cấu hình" rules={[{ required: true, message: "Nhập tên" }]}>
          <Input maxLength={80} placeholder="Cấu hình 1" />
        </Form.Item>
        <Form.Item name="knowledge_topic_id" label="Nhóm chủ đề" rules={[{ required: true, message: "Chọn nhóm" }]}>
          <Select
            showSearch
            optionFilterProp="label"
            disabled={!!existing}
            options={topics.map((topic) => ({ value: topic.id, label: topic.name }))}
          />
        </Form.Item>
        <Form.Item name="platform" label="Nền tảng" extra="Ví dụ: AMD AM5, DDR5, ATX">
          <Input maxLength={80} />
        </Form.Item>
        <Form.Item name="purpose" label="Nhu cầu chính" extra="Ví dụ: game và edit video">
          <Input maxLength={80} />
        </Form.Item>
        <Form.Item name="budget" label="Ngân sách cả bộ (đồng)" rules={[{ required: true, message: "Nhập ngân sách" }]}>
          <InputNumber min={1_000_000} max={1_000_000_000} step={1_000_000} precision={0} style={{ width: "100%" }} />
        </Form.Item>
      </Form>
    </Modal>
  );
}

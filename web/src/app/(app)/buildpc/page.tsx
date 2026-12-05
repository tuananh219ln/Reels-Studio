"use client";

import { DeleteOutlined, EditOutlined, PlusOutlined } from "@ant-design/icons";
import {
  App,
  Avatar,
  Button,
  Flex,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Select,
  Table,
  Typography,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import EmptyState from "@/components/EmptyState";
import GuideButton from "@/components/GuideButton";
import PageHeader from "@/components/PageHeader";
import NewEpisodeModal, { type SlotTarget } from "@/components/video/NewEpisodeModal";
import {
  api,
  errorMessage,
  type AffiliateProduct,
  type BuildpcConfig,
  type BuildpcConfigSummary,
  type BuildpcSlot,
  type Knowledge,
} from "@/lib/api";

const money = (value: number) => `${value.toLocaleString("vi-VN")}đ`;

type ConfigValues = { name: string; knowledge_topic_id: number; platform?: string; purpose?: string; budget: number };

/** "Cấu hình Build PC": one PC of eight parts, a product of the group's Shopee stock for each, one episode a day (api
 * buildpc_config). The parts come in the order of the series handbook; each part makes its own episode. */
export default function BuildpcPage() {
  const { message } = App.useApp();
  const router = useRouter();
  const [configs, setConfigs] = useState<BuildpcConfigSummary[]>([]);
  const [chosen, setChosen] = useState<number | null>(null);
  const [config, setConfig] = useState<BuildpcConfig | null>(null);
  const [topics, setTopics] = useState<Knowledge["topics"]>([]);
  const [editing, setEditing] = useState<BuildpcConfig | "new" | null>(null);
  const [episode, setEpisode] = useState<SlotTarget | null>(null);
  const [stock, setStock] = useState<AffiliateProduct[]>([]);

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

  async function saveSlot(slot: BuildpcSlot, fields: { product_id?: number | null; reference_price?: number | null }) {
    if (!config) return;
    try {
      setConfig(await api<BuildpcConfig>(`/buildpc-configs/${config.id}/slots/${slot.position}`, "PUT", fields));
      await loadList();
    } catch (err) {
      message.error(errorMessage(err));
    }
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

  async function saved(next: BuildpcConfig) {
    setEditing(null);
    setConfig(next);
    setChosen(next.id);
    await loadList();
  }

  const planned = config ? config.slots.reduce((sum, slot) => sum + slot.planned, 0) : 0;
  const columns: ColumnsType<BuildpcSlot> = [
    { title: "Tập", dataIndex: "position", width: 60 },
    {
      title: "Linh kiện",
      dataIndex: "label",
      width: 120,
      render: (label: string) => <Typography.Text strong>{label}</Typography.Text>,
    },
    { title: "Dự kiến", dataIndex: "planned", width: 130, render: (value: number) => money(value) },
    {
      title: "Sản phẩm trong kho",
      key: "product",
      width: 380,
      render: (_, slot) =>
        config?.can_edit && !slot.video_id ? (
          <Select
            allowClear
            showSearch
            optionFilterProp="label"
            placeholder="Chọn sản phẩm đã duyệt"
            style={{ width: 360 }}
            value={slot.product?.id}
            onChange={(id) => saveSlot(slot, { product_id: id ?? null })}
            options={[
              ...(slot.product && !stock.some((one) => one.id === slot.product?.id)
                ? [{ value: slot.product.id, label: slot.product.name }]
                : []),
              ...stock.map((product) => ({
                value: product.id,
                label: `${product.name.slice(0, 70)} · ${money(product.price)}`,
              })),
            ]}
            data-testid={`slot-product-${slot.position}`}
          />
        ) : slot.product ? (
          <Flex gap={8} align="center">
            <Avatar shape="square" src={slot.product.image ?? undefined} />
            <span>{slot.product.name.slice(0, 70)}</span>
          </Flex>
        ) : (
          <Typography.Text type="secondary">Chưa chọn</Typography.Text>
        ),
    },
    {
      title: "Giá deal",
      key: "price",
      width: 120,
      render: (_, slot) => (slot.product ? money(slot.product.price) : "–"),
    },
    {
      title: "Giá tham khảo",
      key: "reference",
      width: 170,
      render: (_, slot) =>
        config?.can_edit && !slot.video_id ? (
          <InputNumber
            min={1000}
            step={10000}
            precision={0}
            style={{ width: 150 }}
            defaultValue={slot.reference_price ?? undefined}
            key={`${slot.id}-${slot.reference_price}`}
            onBlur={(event) => {
              const value = Number(event.target.value.replace(/\D/g, ""));
              const next = value > 0 ? value : null;
              if (next !== slot.reference_price) void saveSlot(slot, { reference_price: next });
            }}
          />
        ) : slot.reference_price ? (
          money(slot.reference_price)
        ) : (
          "–"
        ),
    },
    {
      title: "Tập",
      key: "episode",
      width: 150,
      render: (_, slot) =>
        slot.video_id ? (
          <Link href={`/videos/${slot.video_id}`}>Mở video</Link>
        ) : (
          <Button
            type="primary"
            disabled={!slot.product}
            data-testid={`slot-episode-${slot.position}`}
            onClick={() =>
              config &&
              slot.product &&
              setEpisode({
                slotId: slot.id,
                position: slot.position,
                label: slot.label,
                knowledgeTopicId: config.knowledge_topic_id,
                product: slot.product,
                referencePrice: slot.reference_price,
              })
            }
          >
            Tạo tập {slot.position}
          </Button>
        ),
    },
  ];

  return (
    <>
      <PageHeader
        title="Cấu hình Build PC"
        description="Một cấu hình là một bộ PC tám món, mỗi ngày một món theo thứ tự. Mỗi món là một sản phẩm trong kho Shopee của nhóm."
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
          <Flex wrap gap={12} align="center" style={{ marginBottom: 16 }}>
            <Select
              style={{ minWidth: 260 }}
              value={chosen ?? undefined}
              onChange={setChosen}
              options={configs.map((one) => ({
                value: one.id,
                label: `${one.name} · ${one.chosen}/${one.total} món · ${one.made}/${one.total} tập`,
              }))}
              data-testid="config-select"
            />
            {config?.can_edit && (
              <>
                <Button icon={<EditOutlined />} onClick={() => setEditing(config)}>
                  Sửa
                </Button>
                <Popconfirm
                  title="Xoá cấu hình này?"
                  description="Các video đã tạo vẫn giữ nguyên."
                  okText="Xoá"
                  cancelText="Huỷ"
                  onConfirm={remove}
                >
                  <Button danger icon={<DeleteOutlined />}>
                    Xoá
                  </Button>
                </Popconfirm>
              </>
            )}
          </Flex>
          {config && (
            <>
              <Typography.Paragraph type="secondary">
                {[config.platform, config.purpose].filter(Boolean).join(" · ")}
                {config.platform || config.purpose ? " · " : ""}
                Ngân sách {money(config.budget)}, dự kiến cho tám món {money(planned)} (phần còn lại là dự phòng).
              </Typography.Paragraph>
              <Table<BuildpcSlot>
                rowKey="id"
                size="middle"
                pagination={false}
                columns={columns}
                dataSource={config.slots}
                scroll={{ x: "max-content" }}
              />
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
      <NewEpisodeModal
        open={episode !== null}
        slot={episode}
        onClose={() => setEpisode(null)}
        onDone={(video) => router.push(`/videos/${video.id}`)}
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

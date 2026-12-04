"use client";

import { MinusCircleOutlined, PlusOutlined } from "@ant-design/icons";
import { Alert, App, Button, Divider, Flex, Form, Input, InputNumber, Modal, Select, Switch, Typography } from "antd";
import { useCallback, useEffect, useState } from "react";
import { api, errorMessage, type AffiliateProduct, type Knowledge, type VideoDetail } from "@/lib/api";

type Values = {
  knowledge_topic_id?: number;
  episode: number;
  part: string;
  brand: string;
  name: string;
  variant?: string;
  references: (number | null)[];
  price: number;
  saving_text: string;
  tags?: string[];
  note?: string;
  features: { title: string; sub: string }[];
  fit_for?: string[];
  warning?: string;
  reason?: string;
  technical?: string;
  drawback?: string;
  ai_script?: boolean;
  series: boolean;
  total?: number;
  done?: number;
  next?: string[];
};

const MAX_REFERENCES = 3;
const MAX_FEATURES = 5;
const MAX_NAME = 40; // the longest product name an episode takes (api buildpc.check_episode)
const MAX_BRAND = 24;

/** A part of a Cấu hình the episode is made for (api buildpc_config): its number, part, series place, group and
 * product come from the configuration, so the form takes only what the stock does not hold. */
export type SlotTarget = {
  slotId: number;
  position: number;
  label: string;
  knowledgeTopicId: number;
  product: { id: number; name: string; price: number };
  referencePrice: number | null;
};

/** "Tạo tập Build PC": a "Săn Sale Build PC" video is made from an episode's data (api buildpc.check_episode), not from a
 * script. The scenes and their narration are filled in and can be edited on the video page, where "Dựng cảnh" makes the
 * scenes. Which rectangles a feature zooms to and lights is not asked here: a feature shows the whole photo. */
export default function NewEpisodeModal({
  open,
  onClose,
  onDone,
  slot,
}: {
  open: boolean;
  onClose: () => void;
  onDone: (video: VideoDetail) => void;
  slot?: SlotTarget | null;
}) {
  const { message } = App.useApp();
  const [form] = Form.useForm<Values>();
  const [topics, setTopics] = useState<Knowledge["topics"]>([]);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const series = Form.useWatch("series", form);
  const [stock, setStock] = useState<AffiliateProduct[]>([]);
  const [productId, setProductId] = useState<number | null>(null);

  const group = Form.useWatch("knowledge_topic_id", form);

  // The approved Shopee products of a group, found by name.
  const findStock = useCallback(
    (topic: number, q: string) =>
      api<{ items: AffiliateProduct[] }>(
        `/affiliate-products/page?topic_id=${topic}&platform=shopee&status=approved&owner=all&page_size=20&q=${encodeURIComponent(q)}`,
      ).then((page) => page.items),
    [],
  );

  function searchStock(q: string) {
    if (!group) return;
    findStock(group, q)
      .then(setStock)
      .catch((err) => message.error(errorMessage(err)));
  }

  // Taking a product fills what the stock knows: its name, a brand guessed from the first word, and its price as the
  // deal price. The reference prices and the features are not in the stock, so they stay for the member.
  function pickProduct(id: number | undefined) {
    const product = stock.find((one) => one.id === id);
    setProductId(product?.id ?? null);
    if (!product) return;
    const brand = form.getFieldValue("brand") || product.name.split(/\s+/)[0]?.slice(0, MAX_BRAND);
    form.setFieldsValue({ name: product.name.slice(0, MAX_NAME).trim(), brand, price: product.price });
  }

  useEffect(() => {
    if (!open) return;
    api<Knowledge>("/knowledge")
      .then((knowledge) => {
        setTopics(knowledge.topics);
        // The group of PC products is the default: the one episode a "Săn Sale Build PC" video is made for.
        const pc = knowledge.topics.find((topic) => /pc/i.test(topic.name));
        if (pc && !form.getFieldValue("knowledge_topic_id")) form.setFieldValue("knowledge_topic_id", pc.id);
      })
      .catch((err) => message.error(errorMessage(err)));
  }, [open, message, form]);

  // The stock is the chosen group's: it is listed when the group is set or changed.
  useEffect(() => {
    if (!open || !group || slot) return;
    findStock(group, "")
      .then(setStock)
      .catch((err) => message.error(errorMessage(err)));
  }, [open, group, slot, findStock, message]);

  async function submit(values: Values) {
    setBusy(true);
    setFailure(null);
    const episode = {
      episode: values.episode,
      part: values.part,
      product: { brand: values.brand, name: values.name, variant: values.variant ?? "" },
      reference_prices: values.references.filter((price): price is number => typeof price === "number"),
      deal: {
        price: values.price,
        saving_text: values.saving_text,
        tags: values.tags ?? [],
        note: values.note ?? "",
      },
      features: values.features,
      fit_for: values.fit_for ?? [],
      warning: values.warning ?? "",
      ...(values.reason?.trim() ? { reason: values.reason.trim() } : {}),
      ...(values.technical?.trim() ? { technical: values.technical.trim() } : {}),
      ...(values.drawback?.trim() ? { drawback: values.drawback.trim() } : {}),
      ...(values.series ? { series: { total: values.total, done: values.done ?? 0, next: values.next ?? [] } } : {}),
    };
    try {
      const video = await api<VideoDetail>("/videos", "POST", {
        topic: "",
        knowledge_topic_id: values.knowledge_topic_id,
        video_mode: "buildpc",
        episode,
        ai_script: values.ai_script ?? false,
        ...(slot ? { slot_id: slot.slotId } : productId ? { product_id: productId } : {}),
      });
      message.success("Đã tạo video, bấm “Dựng cảnh” để dựng các cảnh");
      onDone(video);
    } catch (err) {
      setFailure(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      title="Tạo tập Build PC"
      open={open}
      onCancel={busy ? undefined : onClose}
      onOk={() => form.submit()}
      okText="Tạo video"
      cancelText="Huỷ"
      confirmLoading={busy}
      width={640}
      destroyOnHidden
      afterClose={() => {
        form.resetFields();
        setFailure(null);
        setProductId(null);
      }}
    >
      <Form
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={submit}
        initialValues={
          slot
            ? {
                knowledge_topic_id: slot.knowledgeTopicId,
                episode: slot.position,
                part: slot.label,
                name: slot.product.name.slice(0, MAX_NAME).trim(),
                brand: slot.product.name.split(/\s+/)[0]?.slice(0, MAX_BRAND),
                price: slot.product.price,
                references: [slot.referencePrice],
                features: [{}],
                series: false,
                ai_script: true,
              }
            : { episode: 1, references: [null], features: [{}], series: false, total: 8, done: 0, ai_script: true }
        }
      >
        <Typography.Paragraph type="secondary">
          {slot
            ? `Tập ${slot.position}/8 của cấu hình: số tập, linh kiện, sản phẩm và vị trí trong series đã có sẵn, bạn nhập giá và tính năng.`
            : "Nhập dữ liệu của tập: các cảnh được điền sẵn, Claude viết lời đọc theo sổ tay series, bạn sửa ở trang video."}
        </Typography.Paragraph>
        {failure && (
          <Alert type="error" showIcon message={failure} style={{ marginBottom: 12 }} data-testid="episode-error" />
        )}
        <Form.Item name="knowledge_topic_id" label="Nhóm chủ đề" rules={[{ required: true, message: "Hãy chọn nhóm" }]}>
          <Select
            showSearch
            optionFilterProp="label"
            placeholder="Chọn nhóm"
            disabled={!!slot}
            onChange={() => setProductId(null)} // a product of the old group is let go
            options={topics.map((topic) => ({ value: topic.id, label: topic.name }))}
          />
        </Form.Item>
        {!slot && (
          <Form.Item
            label="Sản phẩm trong kho (Shopee)"
            extra="Chọn thì tên, giá deal và ảnh được điền sẵn, link nằm ở bình luận."
          >
            <Select
              allowClear
              showSearch
              filterOption={false}
              placeholder="Tìm sản phẩm đã duyệt trong kho"
              value={productId ?? undefined}
              onSearch={searchStock}
              onChange={pickProduct}
              options={(group ? stock : []).map((product) => ({
                value: product.id,
                label: `${product.name.slice(0, 70)} · ${product.price.toLocaleString("vi-VN")}đ`,
              }))}
              data-testid="episode-product"
            />
          </Form.Item>
        )}
        <Flex gap={12}>
          <Form.Item name="episode" label="Tập số" rules={[{ required: true, message: "Nhập số tập" }]}>
            <InputNumber min={1} max={999} precision={0} disabled={!!slot} />
          </Form.Item>
          <Form.Item
            name="part"
            label="Linh kiện của tập"
            style={{ flex: 1 }}
            rules={[{ required: true, message: "Nhập tên linh kiện" }]}
          >
            <Input maxLength={24} placeholder="Mainboard" disabled={!!slot} />
          </Form.Item>
        </Flex>
        <Flex gap={12}>
          <Form.Item name="brand" label="Hãng" rules={[{ required: true, message: "Nhập hãng" }]}>
            <Input maxLength={24} placeholder="ASUS" />
          </Form.Item>
          <Form.Item
            name="name"
            label="Tên sản phẩm"
            style={{ flex: 1 }}
            rules={[{ required: true, message: "Nhập tên sản phẩm" }]}
          >
            <Input maxLength={40} placeholder="TUF GAMING B760M-PLUS" />
          </Form.Item>
          <Form.Item name="variant" label="Phiên bản">
            <Input maxLength={24} placeholder="WIFI D4" />
          </Form.Item>
        </Flex>

        <Divider titlePlacement="start">Giá</Divider>
        <Form.List name="references">
          {(fields, { add, remove }) => (
            <>
              {fields.map((field, index) => (
                <Flex key={field.key} gap={8} align="start">
                  <Form.Item
                    name={field.name}
                    label={index === 0 ? "Giá tham khảo ở sàn khác (đồng)" : undefined}
                    style={{ flex: 1 }}
                    rules={[{ required: true, message: "Nhập giá hoặc xoá dòng" }]}
                  >
                    <InputNumber style={{ width: "100%" }} min={1000} step={10000} precision={0} />
                  </Form.Item>
                  {fields.length > 1 && (
                    <Button type="text" icon={<MinusCircleOutlined />} onClick={() => remove(field.name)} />
                  )}
                </Flex>
              ))}
              {fields.length < MAX_REFERENCES && (
                <Button type="dashed" icon={<PlusOutlined />} onClick={() => add(null)} style={{ marginBottom: 16 }}>
                  Thêm giá tham khảo
                </Button>
              )}
            </>
          )}
        </Form.List>
        <Flex gap={12}>
          <Form.Item name="price" label="Giá deal (đồng)" rules={[{ required: true, message: "Nhập giá deal" }]}>
            <InputNumber min={1000} step={10000} precision={0} />
          </Form.Item>
          <Form.Item
            name="saving_text"
            label="Dòng tiết kiệm"
            style={{ flex: 1 }}
            rules={[{ required: true, message: "Nhập dòng tiết kiệm" }]}
          >
            <Input maxLength={40} placeholder="700.000 – 1.000.000đ" />
          </Form.Item>
        </Flex>
        <Form.Item name="tags" label="Thẻ của deal (tối đa 4)">
          <Select mode="tags" maxCount={4} tokenSeparators={[","]} placeholder="HÀNG MỚI, CHÍNH HÃNG" />
        </Form.Item>
        <Form.Item name="note" label="Chú thích nhỏ">
          <Input maxLength={60} placeholder="Giá có thể thay đổi" />
        </Form.Item>

        <Divider titlePlacement="start">Tính năng nổi bật</Divider>
        <Form.List name="features">
          {(fields, { add, remove }) => (
            <>
              {fields.map((field) => (
                <Flex key={field.key} gap={8} align="start">
                  <Form.Item
                    name={[field.name, "title"]}
                    style={{ flex: 1 }}
                    rules={[{ required: true, message: "Nhập tên tính năng" }]}
                  >
                    <Input maxLength={28} placeholder="WI-FI 6" />
                  </Form.Item>
                  <Form.Item
                    name={[field.name, "sub"]}
                    style={{ flex: 1 }}
                    rules={[{ required: true, message: "Nhập mô tả" }]}
                  >
                    <Input maxLength={40} placeholder="Kết nối không dây" />
                  </Form.Item>
                  {fields.length > 1 && (
                    <Button type="text" icon={<MinusCircleOutlined />} onClick={() => remove(field.name)} />
                  )}
                </Flex>
              ))}
              {fields.length < MAX_FEATURES && (
                <Button type="dashed" icon={<PlusOutlined />} onClick={() => add({})} style={{ marginBottom: 16 }}>
                  Thêm tính năng
                </Button>
              )}
            </>
          )}
        </Form.List>

        <Divider titlePlacement="start">Hợp với ai</Divider>
        <Form.Item name="fit_for" label="Hợp với (tối đa 3, để trống thì bỏ cảnh này)">
          <Select mode="tags" maxCount={3} tokenSeparators={[","]} placeholder="BUILD PC MỚI, NÂNG CẤP MAIN" />
        </Form.Item>
        <Form.Item name="warning" label="Cảnh báo (không bắt buộc)">
          <Input maxLength={60} placeholder="Kiểm tra CPU và RAM tương thích" />
        </Form.Item>

        <Divider titlePlacement="start">Lời đọc</Divider>
        <Form.Item
          name="ai_script"
          label="Để Claude viết lời đọc"
          valuePropName="checked"
          extra="Bật: Claude viết lời đọc, caption và hashtag theo sổ tay series (tốn 1 lượt AI). Tắt: dùng lời đọc mẫu điền sẵn."
        >
          <Switch />
        </Form.Item>
        <Form.Item name="reason" label="Lý do chọn món này (không bắt buộc)">
          <Input.TextArea rows={2} maxLength={300} placeholder="Hợp với bo mạch đã mua, đủ cho game + edit" />
        </Form.Item>
        <Form.Item name="technical" label="Một điểm kỹ thuật muốn giải thích (không bắt buộc)">
          <Input.TextArea rows={2} maxLength={300} placeholder="Ví dụ: tản VRM đầy đặn giúp giữ xung ổn định" />
        </Form.Item>
        <Form.Item name="drawback" label="Nhược điểm thật (không bắt buộc)">
          <Input.TextArea rows={2} maxLength={300} placeholder="Ví dụ: chỉ có 2 khe M.2" />
        </Form.Item>

        {!slot && (
          <>
            <Divider titlePlacement="start">Series</Divider>
            <Form.Item
              name="series"
              label="Tập này thuộc một series"
              valuePropName="checked"
              extra="Tắt: tập đứng một mình, không có cảnh danh sách linh kiện và cảnh tiến độ."
            >
              <Switch />
            </Form.Item>
            {series && (
              <Flex gap={12}>
                <Form.Item name="total" label="Tổng số linh kiện" rules={[{ required: true, message: "Nhập tổng" }]}>
                  <InputNumber min={1} max={20} precision={0} />
                </Form.Item>
                <Form.Item name="done" label="Đã săn trước tập này">
                  <InputNumber min={0} max={19} precision={0} />
                </Form.Item>
                <Form.Item name="next" label="Gợi ý tập sau" style={{ flex: 1 }}>
                  <Select mode="tags" maxCount={4} tokenSeparators={[","]} placeholder="CPU?, RAM?, SSD?" />
                </Form.Item>
              </Flex>
            )}
          </>
        )}
      </Form>
    </Modal>
  );
}

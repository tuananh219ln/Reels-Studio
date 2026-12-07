"use client";

import { api, errorMessage, type AffiliateProduct, type ProductSpecs } from "@/lib/api";
import { App, Button, Collapse, Flex, Input, InputNumber, Select, Switch, Tag, Typography } from "antd";
import { useState } from "react";

type Field = Exclude<keyof ProductSpecs, "source" | "source_url">;

const PARTS = [
  { value: "cpu", label: "CPU" },
  { value: "main", label: "Mainboard" },
  { value: "ram", label: "RAM" },
  { value: "ssd", label: "SSD" },
  { value: "vga", label: "VGA" },
  { value: "psu", label: "Nguồn" },
  { value: "case", label: "Case" },
  { value: "cooler", label: "Tản nhiệt" },
  { value: "other", label: "Khác" },
];
const options = (values: string[]) => values.map((value) => ({ value, label: value }));
const SOCKETS = options(["LGA1700", "LGA1851", "AM4", "AM5"]);
const SIZES = options(["ATX", "mATX", "ITX"]);
const SOURCES = { name: "Tự đọc từ tên", manual: "Nhập tay", mcp: "Claude" };

/** The fields each part has. */
const FIELDS: Record<string, Field[]> = {
  cpu: ["socket", "tdp_w"],
  main: ["socket", "ram_type", "ram_slots", "board_size"],
  ram: ["ram_type", "ram_sticks"],
  ssd: [],
  vga: ["gpu_length_mm", "recommended_psu_w", "tdp_w"],
  psu: ["psu_watt"],
  case: ["case_boards", "case_gpu_max_mm", "case_cooler_max_mm", "case_radiator_max_mm"],
  cooler: ["socket", "cooler_height_mm", "radiator_mm"],
  other: [],
};

const LABELS: Record<Field, string> = {
  part: "Loại linh kiện",
  socket: "Socket",
  ram_type: "Loại RAM",
  ram_slots: "Số khe RAM",
  ram_sticks: "Số thanh RAM",
  board_size: "Cỡ main",
  case_boards: "Cỡ main case nhận",
  gpu_length_mm: "Chiều dài VGA (mm)",
  case_gpu_max_mm: "VGA dài tối đa (mm)",
  cooler_height_mm: "Chiều cao tản khí (mm)",
  case_cooler_max_mm: "Tản cao tối đa (mm)",
  radiator_mm: "Radiator của AIO (mm)",
  case_radiator_max_mm: "Radiator tối đa (mm)",
  psu_watt: "Công suất nguồn (W)",
  recommended_psu_w: "Nguồn hãng khuyến nghị (W)",
  tdp_w: "TDP (W)",
  variants_ambiguous: "Link có nhiều phân loại",
};

/** "Thông số linh kiện" in "Sửa": what the Build PC compatibility warnings read. Each field is saved at once, apart
 * from the form's "Lưu", and never changes the approval. */
export default function ProductSpecsField({
  product,
  onChanged,
}: {
  product: AffiliateProduct;
  onChanged: () => void | Promise<void>;
}) {
  const { message } = App.useApp();
  const [specs, setSpecs] = useState(product.specs);
  const [sourceUrl, setSourceUrl] = useState("");
  const path = `/affiliate-products/${product.id}/specs`;
  const part = specs.part;

  async function save(change: () => Promise<AffiliateProduct>) {
    try {
      setSpecs((await change()).specs);
      await onChanged();
    } catch (err) {
      message.error(errorMessage(err));
    }
  }

  function write(field: Field, value: unknown) {
    const empty = value === undefined || value === null || (Array.isArray(value) && value.length === 0);
    void save(() =>
      api<AffiliateProduct>(path, "PATCH", {
        fields: { [field]: empty ? null : value },
        source_url: sourceUrl.trim() || null,
      }),
    );
  }

  function control(field: Field) {
    const value = specs[field];
    const common = { "aria-label": LABELS[field], style: { width: "100%" } };
    if (field === "part") {
      return <Select {...common} allowClear options={PARTS} value={part} onChange={(next) => write(field, next)} />;
    }
    if (field === "variants_ambiguous") {
      return <Switch aria-label={LABELS[field]} checked={!!value} onChange={(next) => write(field, next)} />;
    }
    if (field === "case_boards" || (field === "socket" && part === "cooler")) {
      return (
        <Select
          {...common}
          mode="multiple"
          options={field === "socket" ? SOCKETS : SIZES}
          value={(value as string[] | undefined) ?? []}
          onChange={(next) => write(field, next)}
        />
      );
    }
    const choices = { socket: SOCKETS, ram_type: options(["DDR4", "DDR5"]), board_size: SIZES } as const;
    if (field in choices) {
      return (
        <Select
          {...common}
          allowClear
          options={choices[field as keyof typeof choices]}
          value={value as string | undefined}
          onChange={(next) => write(field, next)}
        />
      );
    }
    return (
      <InputNumber
        {...common}
        key={`${field}-${value}`}
        precision={0}
        controls={false}
        defaultValue={value as number | undefined}
        onBlur={(event) => {
          const typed = event.target.value.trim() ? Number(event.target.value) : null;
          if (typed !== (value ?? null)) write(field, typed);
        }}
      />
    );
  }

  const fields: Field[] = part ? ["part", ...FIELDS[part], "variants_ambiguous"] : ["part"];
  const body = (
    <Flex vertical gap={12}>
      {fields.map((field) => {
        const source = specs.source?.[field];
        const url = specs.source_url?.[field];
        return (
          <Flex vertical gap={4} key={field} data-testid={`spec-${field}`}>
            <Flex gap={8} align="center" wrap>
              <Typography.Text style={{ fontSize: 13 }}>{LABELS[field]}</Typography.Text>
              {source && <Tag style={{ marginInlineEnd: 0 }}>{SOURCES[source]}</Tag>}
              {url && (
                <a href={url} target="_blank" rel="noreferrer" style={{ fontSize: 13 }}>
                  Trang hãng
                </a>
              )}
            </Flex>
            {control(field)}
          </Flex>
        );
      })}
      {part && (
        <Input
          aria-label="Link trang hãng"
          placeholder="Link trang hãng (gắn vào trường bạn sửa tiếp theo)"
          value={sourceUrl}
          onChange={(event) => setSourceUrl(event.target.value)}
        />
      )}
      <Button
        style={{ alignSelf: "flex-start" }}
        onClick={() => void save(() => api<AffiliateProduct>(`${path}/read`, "POST"))}
      >
        Đọc lại từ tên
      </Button>
    </Flex>
  );

  return (
    <Collapse
      style={{ marginBottom: 24 }}
      data-testid="product-specs"
      items={[{ key: "specs", label: "Thông số linh kiện PC", children: body }]}
    />
  );
}

"use client";

import type { AffiliateProduct } from "@/lib/api";
import { formatAgo } from "@/lib/competitorFormat";
import { InfoCircleOutlined, WarningOutlined } from "@ant-design/icons";
import { Flex, Tooltip, Typography } from "antd";
import { useState } from "react";

/** Figures not confirmed for longer than this are worth a look. */
const STALE_AFTER = 7 * 24 * 60 * 60 * 1000;
const money = (value: number) => `${value.toLocaleString("vi-VN")}đ`;
const SMALL = { fontSize: 12 };

/** A product's estimate: the money of one order, Shopee's part and the shop's Xtra, the price it is counted on and how
 * old those figures are. */
export default function CommissionCell({ product }: { product: AffiliateProduct }) {
  const [now] = useState(() => Date.now());
  const shopee = product.platform === "shopee";
  const updated = product.commission_updated_at;
  const stale = updated !== null && now - new Date(updated).getTime() > STALE_AFTER;
  // The rate without the Xtra, which the shop's Xtra never exceeds.
  const baseRate = Number(
    (product.commission_rate - Math.min(product.xtra_rate ?? 0, product.commission_rate)).toFixed(2),
  );

  return (
    <Flex vertical gap={2}>
      <Tooltip title="Ước tính cho 1 sản phẩm theo giá niêm yết. Hoa hồng thực tế tính trên số tiền khách trả sau giảm giá, voucher.">
        <Typography.Text strong>
          {money(product.expected_commission)}/đơn <InfoCircleOutlined style={{ opacity: 0.45 }} />
        </Typography.Text>
      </Tooltip>
      {shopee ? (
        <>
          <Typography.Text type="secondary" style={SMALL}>
            Cơ bản {baseRate}% · {money(product.commission_base)}
          </Typography.Text>
          {product.commission_capped && (
            <Typography.Text type="warning" style={SMALL}>
              Phần Shopee chạm trần 40.000đ
            </Typography.Text>
          )}
          <Typography.Text type="secondary" style={SMALL}>
            {product.xtra_rate === null
              ? "Chưa tách Xtra"
              : `Xtra ${product.xtra_rate}% · ${money(product.commission_xtra)}`}
          </Typography.Text>
        </>
      ) : (
        <Typography.Text type="secondary" style={SMALL}>
          Hoa hồng {product.commission_rate}%
        </Typography.Text>
      )}
      <Typography.Text type="secondary" style={SMALL}>
        {[product.price > 0 && `trên giá ${money(product.price)}`, updated && `cập nhật ${formatAgo(updated, now)}`]
          .filter(Boolean)
          .join(" · ")}
      </Typography.Text>
      {stale && (
        <Typography.Text type="secondary" style={SMALL}>
          <WarningOutlined /> Nên kiểm tra lại giá và tỉ lệ
        </Typography.Text>
      )}
    </Flex>
  );
}

"use client";

import type { AffiliateProduct } from "@/lib/api";
import { ShoppingOutlined } from "@ant-design/icons";
import { Avatar, Image } from "antd";
import { useState } from "react";

/** A product's picture, opening large on a press; the bag icon when there is none, or when its link does not show. */
export default function ProductThumb({ product, size }: { product: AffiliateProduct; size: number }) {
  // The address that would not load: another one (the app's own copy, once fetched) is tried again.
  const [broken, setBroken] = useState<string | null>(null);
  const src = product.image_thumb;
  if (!src || broken === src) {
    return <Avatar shape="square" size={size} icon={<ShoppingOutlined />} style={{ flex: "none" }} />;
  }
  return (
    <span style={{ flex: "none", lineHeight: 0 }}>
      <Image
        src={src}
        alt={`Ảnh ${product.name}`}
        width={size}
        height={size}
        loading="lazy"
        preview={{ src: product.image_large ?? src }}
        style={{ objectFit: "contain", borderRadius: 6 }}
        onError={() => setBroken(src)}
      />
    </span>
  );
}

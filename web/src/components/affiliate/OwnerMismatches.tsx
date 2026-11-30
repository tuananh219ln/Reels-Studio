"use client";

import { Alert, Collapse, Flex, Typography } from "antd";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type OwnerMismatch } from "@/lib/api";

/** The posts and queued videos whose products are not their Page owner's (decision 2026-11-30), for a member to swap
 * them: the app changes none by itself. Nothing is shown when there is none. */
export default function OwnerMismatches() {
  const [rows, setRows] = useState<OwnerMismatch[]>([]);

  useEffect(() => {
    let live = true;
    // A notice only: without it the screen works as before, and posting is still refused by the api.
    api<OwnerMismatch[]>("/affiliate-products/owner-mismatches").then(
      (found) => live && setRows(found),
      () => undefined,
    );
    return () => {
      live = false;
    };
  }, []);

  if (rows.length === 0) return null;
  const waiting = rows.filter((row) => row.state === "waiting").length;
  return (
    <div data-testid="owner-mismatches" style={{ marginBottom: 16 }}>
      <Alert
        type="warning"
        showIcon
        title={
          `${rows.length} bài đang gắn sản phẩm không thuộc kho của chủ Page` +
          (waiting ? `, ${waiting} bài chờ đăng` : "")
        }
        description={
          <Collapse
            ghost
            size="small"
            items={[
              {
                key: "list",
                label: "Xem danh sách để đổi sản phẩm",
                children: (
                  <Flex vertical gap={8} style={{ maxHeight: 360, overflow: "auto" }}>
                    {rows.map((row) => (
                      <Flex vertical key={`${row.kind}-${row.id}-${row.fanpage_name}`}>
                        <Typography.Text>
                          <Link href={`/${row.kind === "video" ? "videos" : "articles"}/${row.id}`}>{row.title}</Link>
                          {` · ${row.fanpage_name} (chủ: ${row.owner_name ?? "chưa có"}) · `}
                          {row.state === "waiting" ? "Chờ đăng" : "Đã đăng"}
                        </Typography.Text>
                        {row.products.map((product) => (
                          <Typography.Text key={product.name} type="secondary" style={{ fontSize: 12 }}>
                            “{product.name}” của {product.created_by}:{" "}
                            {product.in_comment
                              ? "link đang ở trong bình luận, app giữ nguyên"
                              : "app không đưa link vào bình luận"}
                          </Typography.Text>
                        ))}
                      </Flex>
                    ))}
                  </Flex>
                ),
              },
            ]}
          />
        }
      />
    </div>
  );
}

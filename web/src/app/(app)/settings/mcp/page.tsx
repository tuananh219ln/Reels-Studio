"use client";

import EmptyState from "@/components/EmptyState";
import { Alert, App, Button, Card, Flex, Popconfirm, Spin, Tag, Typography } from "antd";
import { useCallback, useEffect, useState } from "react";
import { SettingsHeader } from "@/components/settings/SettingsBlocks";
import { api, errorMessage, formatDateTime } from "@/lib/api";

type Connection = {
  id: number;
  app: string;
  label: string;
  scopes: string;
  expires_at: string;
  last_used_at: string | null;
};
type Consent = {
  ticket: string;
  email: string;
  scopes: string[];
  app: string;
  redirect_host: string;
  loopback: boolean;
};

export default function ChatGptPage() {
  const { message } = App.useApp();
  const [connections, setConnections] = useState<Connection[]>([]);
  const [consent, setConsent] = useState<Consent | null>(null);
  const [serverUrl, setServerUrl] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [revoking, setRevoking] = useState<number | null>(null);

  const load = useCallback(() => {
    const ticket = new URLSearchParams(window.location.hash.slice(1)).get("ticket");
    return Promise.all([
      api<{ server_url: string }>("/mcp/config"),
      api<Connection[]>("/mcp/connections"),
      ticket ? api<Omit<Consent, "ticket">>(`/mcp/authorizations/${encodeURIComponent(ticket)}`) : null,
    ])
      .then(([config, rows, details]) => {
        setServerUrl(config.server_url);
        setConnections(rows);
        setConsent(details && ticket ? { ...details, ticket } : null);
        setError(null);
      })
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    void load();
    window.addEventListener("hashchange", load);
    return () => window.removeEventListener("hashchange", load);
  }, [load]);

  async function rename(row: Connection, label: string) {
    try {
      const saved = await api<{ label: string }>(`/mcp/connections/${row.id}`, "PATCH", { label });
      setConnections((rows) => rows.map((other) => (other.id === row.id ? { ...other, label: saved.label } : other)));
    } catch (err) {
      message.error(errorMessage(err));
    }
  }

  async function revoke(row: Connection) {
    setRevoking(row.id);
    try {
      await api(`/mcp/connections/${row.id}`, "DELETE");
      setConnections((rows) => rows.filter((other) => other.id !== row.id));
      message.success(`Đã thu hồi kết nối ${row.app}`);
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setRevoking(null);
    }
  }

  return (
    <>
      <SettingsHeader
        title="Kết nối MCP"
        description="Cấp quyền và quản lý các kết nối ChatGPT, Claude, Claude Code, Gemini CLI, Antigravity và Muse của bạn."
      />
      <Flex vertical gap={16} style={{ maxWidth: 820 }}>
        {loading && <Spin />}
        {error && <Alert type="warning" showIcon title={error} action={<Button onClick={load}>Thử lại</Button>} />}
        {!loading && !error && consent && (
          <Card
            title={
              <Typography.Title level={4} style={{ margin: 0 }}>
                Cho phép {consent.app} kết nối?
              </Typography.Title>
            }
          >
            <Typography.Paragraph>
              Bạn đang dùng tài khoản <strong>{consent.email}</strong>. Quyền sẽ được gửi về{" "}
              <Typography.Text code>{consent.redirect_host}</Typography.Text>.
            </Typography.Paragraph>
            {consent.loopback && (
              <Alert
                type="warning"
                showIcon
                title="Kết nối với một chương trình trên máy tính"
                description="Chỉ cho phép nếu bạn vừa tự kết nối Reels Studio trong Claude Code hoặc Gemini CLI trên máy này. Một chương trình khác trên máy cũng có thể nhận địa chỉ này."
                style={{ marginBottom: 16 }}
              />
            )}
            <Typography.Paragraph>
              {consent.app} được đọc video, kịch bản, nhóm chủ đề, sản phẩm affiliate và trạng thái công việc của cả
              nhóm.
            </Typography.Paragraph>
            {consent.scopes.includes("reels:write") && (
              <Alert
                type="warning"
                showIcon
                title="Quyền sửa và tạo công việc"
                description={`${consent.app} còn được sửa chữ, lời đọc, caption; tạo video, gắn ảnh hoặc clip từ link, gắn sản phẩm và yêu cầu render. Tạo kịch bản bằng AI của nhóm và giọng đọc có thể dùng phí dịch vụ AI của nhóm.`}
                style={{ marginBottom: 16 }}
              />
            )}
            {consent.scopes.includes("reels:publish") && (
              <Alert
                type="warning"
                showIcon
                title="Quyền đăng bài lên Page"
                description={`${consent.app} còn được đăng ngay hoặc hẹn giờ một Bài viết lên Fanpage của bạn, và bỏ hẹn bài đã hẹn. Bài đăng là bài thật trên Facebook, không đăng trên Page của người khác.`}
                style={{ marginBottom: 16 }}
              />
            )}
            <Typography.Paragraph>
              Kết nối không được xóa video hoặc thay đổi tài khoản và API key
              {consent.scopes.includes("reels:publish") ? "" : ", và không được đăng bài"}. Quyền hết hạn sau tối đa 30
              ngày và mất hiệu lực khi phiên đăng nhập này bị thu hồi.
            </Typography.Paragraph>
            {/* A native form follows the OAuth redirect without exposing credentials to client-side code. */}
            <form method="post" action="/api/mcp/oauth/consent">
              <input type="hidden" name="ticket" value={consent.ticket} />
              <Typography.Paragraph>
                <label>
                  Tên kết nối (tuỳ chọn, ví dụ “Muse 1”):{" "}
                  <input type="text" name="label" maxLength={60} autoComplete="off" />
                </label>
              </Typography.Paragraph>
              <Flex wrap gap={8}>
                <Button type="primary" htmlType="submit" name="decision" value="allow">
                  Cho phép kết nối
                </Button>
                <Button htmlType="submit" name="decision" value="deny">
                  Từ chối
                </Button>
              </Flex>
            </form>
          </Card>
        )}
        {serverUrl && (
          <Card title="Thêm Reels Studio vào ChatGPT, Claude hoặc Muse">
            <Typography.Paragraph copyable={{ text: serverUrl }} code style={{ overflowWrap: "anywhere" }}>
              {serverUrl}
            </Typography.Paragraph>
            <Typography.Paragraph>
              <strong>ChatGPT:</strong> mở mục ứng dụng/plugin, chọn thêm máy chủ MCP riêng, dán địa chỉ trên và chọn
              xác thực OAuth.
            </Typography.Paragraph>
            <Typography.Paragraph>
              <strong>Claude (web, Desktop):</strong> mở Cài đặt › Connectors, chọn thêm connector tùy chỉnh và dán địa
              chỉ trên.
            </Typography.Paragraph>
            <Typography.Paragraph>
              <strong>Claude Code:</strong> chạy lệnh dưới đây, rồi gõ <Typography.Text code>/mcp</Typography.Text> để
              đăng nhập.
            </Typography.Paragraph>
            <Typography.Paragraph
              copyable={{ text: `claude mcp add --transport http reels-studio ${serverUrl}` }}
              code
              style={{ overflowWrap: "anywhere" }}
            >
              {`claude mcp add --transport http reels-studio ${serverUrl}`}
            </Typography.Paragraph>
            <Typography.Paragraph>
              <strong>Gemini CLI:</strong> chạy lệnh dưới đây, rồi gõ{" "}
              <Typography.Text code>/mcp auth reels-studio</Typography.Text> để đăng nhập.
            </Typography.Paragraph>
            <Typography.Paragraph
              copyable={{ text: `gemini mcp add --scope user --transport http reels-studio ${serverUrl}` }}
              code
              style={{ overflowWrap: "anywhere" }}
            >
              {`gemini mcp add --scope user --transport http reels-studio ${serverUrl}`}
            </Typography.Paragraph>
            <Typography.Paragraph>
              <strong>Antigravity (agy):</strong> thêm khối dưới đây vào{" "}
              <Typography.Text code>~/.gemini/config/mcp_config.json</Typography.Text>, mở{" "}
              <Typography.Text code>agy</Typography.Text>, gõ <Typography.Text code>/mcp</Typography.Text> rồi chọn
              reels-studio để đăng nhập.
            </Typography.Paragraph>
            <Typography.Paragraph
              copyable={{ text: `{"mcpServers":{"reels-studio":{"serverUrl":"${serverUrl}"}}}` }}
              code
              style={{ overflowWrap: "anywhere" }}
            >
              {`{"mcpServers":{"reels-studio":{"serverUrl":"${serverUrl}"}}}`}
            </Typography.Paragraph>
            <Typography.Paragraph>
              <strong>Muse:</strong> trong luồng kết nối công cụ MCP của Muse, dán địa chỉ trên rồi bấm Kết nối.
            </Typography.Paragraph>
            <Typography.Paragraph type="secondary" style={{ marginBottom: 0 }}>
              Sau đó đăng nhập và cấp quyền bằng tài khoản Reels Studio của bạn. Claude dùng gói Claude của chính bạn,
              nên tự viết kịch bản trong Claude không tốn phí AI của nhóm; tạo kịch bản bằng AI của nhóm, giọng đọc và
              render vẫn dùng dịch vụ được cấu hình trong Reels Studio.
            </Typography.Paragraph>
          </Card>
        )}
        {!loading && !error && (
          <Card title="Các kết nối của bạn">
            {!connections.length ? (
              <EmptyState description="Bạn chưa có kết nối nào." />
            ) : (
              <Flex vertical gap={16}>
                {connections.map((row) => (
                  <Flex key={row.id} wrap gap={12} align="center" justify="space-between">
                    <div>
                      <Typography.Text
                        strong
                        editable={{
                          text: row.label,
                          tooltip: "Đặt tên kết nối",
                          onChange: (value) => void rename(row, value),
                        }}
                      >
                        {row.label || `${row.app}, kết nối #${row.id}`}
                      </Typography.Text>{" "}
                      <Typography.Text type="secondary">{row.label ? row.app : ""}</Typography.Text>{" "}
                      <Tag>
                        {row.scopes.includes("reels:publish")
                          ? "Đọc, sửa và đăng bài"
                          : row.scopes.includes("reels:write")
                            ? "Đọc và sửa"
                            : "Chỉ đọc"}
                      </Tag>
                      <Typography.Text type="secondary" style={{ display: "block" }}>
                        Hết hạn {formatDateTime(row.expires_at)}
                        {row.last_used_at ? `, dùng lần cuối ${formatDateTime(row.last_used_at)}` : ", chưa dùng"}
                      </Typography.Text>
                    </div>
                    <Popconfirm
                      title="Thu hồi kết nối này?"
                      description={`${row.app} sẽ không đọc hay sửa được Reels Studio nữa, cho tới khi kết nối lại.`}
                      okText="Thu hồi"
                      okButtonProps={{ danger: true }}
                      cancelText="Huỷ"
                      onConfirm={() => revoke(row)}
                    >
                      <Button danger loading={revoking === row.id}>
                        Thu hồi kết nối
                      </Button>
                    </Popconfirm>
                  </Flex>
                ))}
              </Flex>
            )}
          </Card>
        )}
      </Flex>
    </>
  );
}

"use client";

import { ArrowLeftOutlined, MoreOutlined } from "@ant-design/icons";
import { App, Button, Checkbox, Dropdown, Flex, Input, InputNumber, Tooltip, Typography } from "antd";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import VideoNameEditor from "@/components/VideoNameEditor";
import VideoStatusTags from "@/components/VideoStatusTags";
import DeleteVideoContent, { deleteBlock } from "@/components/video/DeleteVideoContent";
import SansaleLookPicker from "@/components/video/SansaleLookPicker";
import { EditorContext } from "@/components/video/AutoSaveField";
import { PostRows, PublishButton, type Platform } from "@/components/video/PublishCard";
import MusicCard from "@/components/video/MusicCard";
import SansaleScenes from "@/components/video/SansaleScenes";
import { SANSALE_LOOKS, SANSALE_THEMES } from "@/components/video/sansaleTemplates";
import { VoicePicker } from "@/components/video/VideoSettings";
import { api, errorMessage, type SansaleEpisode, type SansaleVoiceLine, type VideoDetail } from "@/lib/api";

/** How long after the last key the typed change is sent. */
const SAVE_DELAY_MS = 600;

type Patch = Partial<Record<keyof SansaleEpisode, unknown>>;
type Saving = "idle" | "saving" | "saved" | "error";

function BuyLinkField({ value, onSave }: { value: string; onSave: (link: string) => void }) {
  const [text, setText] = useState(value);
  const bad = text.trim() !== "" && !/^https?:\/\/\S+$/.test(text.trim());
  return (
    <Field id="sansale-buy-link" label="Link affiliate" note="bình luận ghim: “Săn tại đây: …”" bad={bad}>
      <Input
        id="sansale-buy-link"
        value={text}
        maxLength={500}
        status={bad ? "error" : undefined}
        placeholder="https://s.shopee.vn/…"
        onChange={(event) => setText(event.target.value)}
        onBlur={() => {
          if (!bad && text.trim() !== value) onSave(text.trim());
        }}
        style={TOUCH}
      />
      {bad && (
        <Typography.Text type="danger" style={{ fontSize: 12 }}>
          Link phải bắt đầu bằng http:// hoặc https://
        </Typography.Text>
      )}
    </Field>
  );
}

function Field({
  id,
  label,
  note,
  bad,
  children,
}: {
  id: string;
  label: string;
  note?: string;
  bad?: boolean;
  children: ReactNode;
}) {
  return (
    <Flex vertical gap={4} style={{ flex: "1 1 200px", minWidth: 0 }}>
      <label htmlFor={id} style={{ fontSize: 13, color: bad ? "#B42318" : undefined }}>
        {label}
        {bad ? " · cần kiểm tra" : ""}
        {note && (
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            {" "}
            · {note}
          </Typography.Text>
        )}
      </label>
      {children}
    </Flex>
  );
}

const TOUCH = { minHeight: 44 } as const;

/**
 * A "Săn Sale" video's page (docs/decisions/2026-12-05-sansale-video-kind.md): no scenes, one episode of the template. The
 * header has one main button for the step the video is at, the warning box lists what is wrong with a link to the input
 * to fix, and every change is saved as a draft 600 ms after the last key (api PATCH /sansale/{id}, which also sends
 * back the fresh list of problems).
 */
export default function SansaleReview({
  video,
  onChange,
}: {
  video: VideoDetail;
  onChange: (video: VideoDetail) => void;
}) {
  const { modal, message } = App.useApp();
  const router = useRouter();
  const state = video.sansale!;
  const [episode, setEpisode] = useState<SansaleEpisode>(state.episode);
  const [postTitle, setPostTitle] = useState(state.post_title);
  const [saving, setSaving] = useState<Saving>("idle");
  const [picking, setPicking] = useState(false);
  const pending = useRef<{ episode: Patch; post_title?: string }>({ episode: {} });
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const chain = useRef<Promise<unknown>>(Promise.resolve());
  const id = video.id;
  const onChangeRef = useRef(onChange);
  useEffect(() => {
    onChangeRef.current = onChange;
  });

  const send = useCallback(() => {
    timer.current = null;
    const body = pending.current;
    pending.current = { episode: {} };
    const hasEpisode = Object.keys(body.episode).length > 0;
    if (!hasEpisode && body.post_title === undefined) return;
    // One request at a time, in the order typed.
    chain.current = chain.current.then(async () => {
      try {
        const next = await api<VideoDetail>(`/sansale/${id}`, "PATCH", {
          ...(hasEpisode ? { episode: body.episode } : {}),
          ...(body.post_title !== undefined ? { post_title: body.post_title } : {}),
        });
        onChangeRef.current(next);
        if (timer.current === null && Object.keys(pending.current.episode).length === 0) setSaving("saved");
      } catch (err) {
        setSaving("error");
        message.error(errorMessage(err));
      }
    });
  }, [id, message]);

  function queue(episodePatch: Patch, title?: string) {
    const merged: Patch = { ...pending.current.episode };
    for (const [key, value] of Object.entries(episodePatch)) {
      const old = merged[key as keyof SansaleEpisode];
      merged[key as keyof SansaleEpisode] =
        value && typeof value === "object" && !Array.isArray(value) && old && typeof old === "object"
          ? { ...(old as object), ...value }
          : value;
    }
    pending.current = { episode: merged, post_title: title ?? pending.current.post_title };
    setSaving("saving");
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(send, SAVE_DELAY_MS);
  }

  // Leaving the page sends what was typed in the last moments.
  useEffect(
    () => () => {
      if (timer.current) {
        clearTimeout(timer.current);
        send();
      }
    },
    [send],
  );

  function edit(patch: Partial<SansaleEpisode>) {
    setEpisode((current) => ({ ...current, ...patch }));
    queue(patch as Patch);
  }

  // The voice (docs/decisions/2026-12-07-sansale-voice-music.md): on/off and the lines typed are part of the episode; the voice and its
  // speed are the video's options, saved at once like the Thiết lập tab's.
  const voice = state.voice;
  const reading = voice?.on ?? false;
  const voiceBusy = Boolean(video.active_job) && video.active_job?.kind === "voice";
  const audio = useRef<HTMLAudioElement | null>(null);
  async function saveOptions(options: { voice_id?: string; voice_speed?: number }) {
    try {
      if (timer.current) {
        clearTimeout(timer.current);
        send();
      }
      await chain.current;
      onChange(await api<VideoDetail>(`/videos/${id}`, "PATCH", { options }));
    } catch (err) {
      message.error(errorMessage(err));
    }
  }
  async function makeVoice() {
    try {
      if (timer.current) {
        clearTimeout(timer.current);
        send();
      }
      await chain.current;
      onChange(await api<VideoDetail>(`/sansale/${id}/voice`, "POST"));
    } catch (err) {
      message.error(errorMessage(err));
    }
  }
  function listen(line: SansaleVoiceLine) {
    audio.current?.pause();
    audio.current = new Audio(`/api/sansale/${id}/voice/${line.key}.mp3?v=${line.made?.seconds}`);
    void audio.current.play();
  }

  const problems = state.problems;
  const warned = new Set(problems.map((problem) => problem.field));
  const theme = SANSALE_THEMES[episode.theme];
  const look = SANSALE_LOOKS.find(
    (item) =>
      item.theme === episode.theme &&
      Object.entries(item.variants).every(
        ([key, value]) => episode.variants[key as keyof typeof item.variants] === value,
      ),
  );
  const buildPc = video.kind === "sansale-buildpc";
  const busy = Boolean(video.active_job) && video.active_job?.kind === "sansale_render";
  const rendered = Boolean(video.mp4);
  // What was typed in the last moments is saved first: the render and the post take what is on the page.
  async function flush() {
    if (timer.current) {
      clearTimeout(timer.current);
      send();
    }
    await chain.current;
  }
  const editor = {
    locked: Boolean(video.active_job),
    readOnly: false,
    reportFailed: () => {},
    track: () => {},
    flush,
    onSaved: onChange,
  };
  // "Đăng bài" only for an MP4 that says what the page says (the api checks the same: 409 mp4_outdated).
  const postable = rendered && !state.outdated && !busy;
  // What is still wrong besides the render (price over 24 h old, no title, no affiliate link...): posting asks first.
  const found = state.issues ?? problems;
  const toCheck = found.filter((problem) => problem.id !== "outdated");
  const [postRequest, setPostRequest] = useState<{ platform: Platform; at: number } | null>(null);
  function openPost() {
    setPostRequest({ platform: video.platform, at: Date.now() });
  }
  function askToPost() {
    if (toCheck.length === 0) {
      openPost();
      return;
    }
    modal.confirm({
      title: "Video còn mục cần xem lại, vẫn đăng?",
      content: (
        <ul style={{ margin: 0, paddingLeft: 18 }}>
          {toCheck.map((problem) => (
            <li key={`${problem.id}-${problem.message}`}>{problem.message}</li>
          ))}
        </ul>
      ),
      okText: "Vẫn đăng",
      cancelText: "Quay lại sửa",
      onOk: openPost,
    });
  }
  async function renderNow() {
    try {
      await flush();
      onChange(await api<VideoDetail>(`/videos/${id}/render`, "POST"));
    } catch (err) {
      message.error(errorMessage(err));
    }
  }
  const kindLine = buildPc ? `Build PC · Tập ${episode.tap ?? "?"} / 8` : "Review đơn";

  function remove() {
    modal.confirm({
      title: "Xóa video này?",
      content: <DeleteVideoContent video={video} />,
      okText: "Xóa",
      cancelText: "Huỷ",
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          await api(`/videos/${id}`, "DELETE");
          message.success("Đã xóa video");
          router.push(buildPc ? "/buildpc" : "/videos");
        } catch (err) {
          message.error(errorMessage(err));
        }
      },
    });
  }

  const savedText =
    saving === "saving" ? "Đang lưu…" : saving === "saved" ? "Đã lưu" : saving === "error" ? "Chưa lưu được" : "";

  /** "Chung": what belongs to no one scene. */
  const common = (
    <>
      <Flex vertical gap={8} className="panel-card" data-testid="sansale-product">
        <Flex justify="space-between" gap={8}>
          <Typography.Text strong>Chung</Typography.Text>
          <Typography.Text
            type="secondary"
            style={{ fontSize: 13 }}
            aria-live="polite"
            data-testid="sansale-save-status"
          >
            {savedText}
          </Typography.Text>
        </Flex>
        <Field
          id="sansale-brand"
          label="Tên hiển thị"
          note="từ trong *…* được tô màu"
          bad={warned.has("sansale-brand")}
        >
          <Input
            id="sansale-brand"
            value={episode.brand}
            onChange={(event) => edit({ brand: event.target.value })}
            style={TOUCH}
          />
        </Field>
        <Flex wrap gap={8}>
          <Field id="sansale-price" label="Giá deal" bad={warned.has("sansale-price")}>
            <InputNumber
              id="sansale-price"
              value={episode.dealPrice}
              min={1000}
              step={10000}
              controls={false}
              status={warned.has("sansale-price") ? "error" : undefined}
              formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
              parser={(value) => Number((value ?? "").replaceAll(".", ""))}
              onChange={(value) => typeof value === "number" && edit({ dealPrice: value })}
              style={{ width: "100%", ...TOUCH }}
              addonAfter="đ"
            />
          </Field>
          <Field id="sansale-old-price" label="Giá tham khảo" bad={warned.has("sansale-price")}>
            <InputNumber
              id="sansale-old-price"
              value={episode.oldPrice}
              min={1000}
              step={10000}
              controls={false}
              status={warned.has("sansale-price") ? "error" : undefined}
              formatter={(value) => `${value ?? ""}`.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}
              parser={(value) => Number((value ?? "").replaceAll(".", ""))}
              onChange={(value) => typeof value === "number" && edit({ oldPrice: value })}
              style={{ width: "100%", ...TOUCH }}
              addonAfter="đ"
            />
          </Field>
        </Flex>
        {episode.series === "review" && (
          <Field
            id="sansale-shop"
            label="Shop"
            note="tên shop của sản phẩm; chỉ nói trong video khi tích ô bên cạnh (shop tài trợ, đã booking)"
          >
            <Flex wrap gap={12} align="center">
              <Input
                id="sansale-shop"
                value={episode.shop ?? ""}
                maxLength={60}
                onChange={(event) => edit({ shop: event.target.value })}
                style={{ ...TOUCH, flex: "1 1 240px" }}
              />
              <Checkbox
                checked={Boolean(episode.say_shop)}
                disabled={!(episode.shop ?? "").trim()}
                onChange={(event) => edit({ say_shop: event.target.checked })}
                data-testid="sansale-say-shop"
              >
                {(episode.shop ?? "").trim() || "Shop"}
              </Checkbox>
            </Flex>
          </Field>
        )}
        {problems.some((problem) => problem.id === "price_old") && (
          <Typography.Text type="warning" style={{ fontSize: 12 }}>
            Giá đã quá 24 giờ, hãy kiểm tra lại trên sàn.
          </Typography.Text>
        )}
        {reading && voice && (
          <Flex gap={8} wrap align="end">
            <Flex vertical gap={4} style={{ flex: "1 1 240px", minWidth: 0 }}>
              <span style={{ fontSize: 13 }}>Giọng</span>
              <VoicePicker
                values={{ voice_id: voice.voice_id }}
                unset="Giọng của series"
                disabled={voiceBusy || busy}
                onChange={(values) => void saveOptions({ voice_id: values.voice_id || voice.default_voice })}
              />
            </Flex>
            <Flex vertical gap={4}>
              <label htmlFor="sansale-voice-speed" style={{ fontSize: 13 }}>
                Tốc độ
              </label>
              <InputNumber
                id="sansale-voice-speed"
                value={voice.speed}
                min={0.7}
                max={1.5}
                step={0.05}
                disabled={voiceBusy || busy}
                onChange={(value) => typeof value === "number" && void saveOptions({ voice_speed: value })}
                style={TOUCH}
              />
            </Flex>
          </Flex>
        )}
        <Flex align="center" justify="space-between" gap={8} data-testid="sansale-template">
          <div style={{ minWidth: 0 }}>
            <Typography.Text type="secondary" style={{ fontSize: 12, display: "block" }}>
              Mẫu đang dùng
            </Typography.Text>
            <Typography.Text strong>
              {look ? `Mẫu ${String(look.number).padStart(2, "0")}` : "Tuỳ chỉnh"} · {theme?.name} · {theme?.font}
            </Typography.Text>
          </div>
          <Button onClick={() => setPicking(true)} style={TOUCH}>
            Đổi mẫu
          </Button>
        </Flex>
        <Field id="sansale-post-title" label="Tiêu đề khi đăng" bad={warned.has("sansale-post-title")}>
          <Input
            id="sansale-post-title"
            value={postTitle}
            onChange={(event) => {
              setPostTitle(event.target.value);
              queue({}, event.target.value);
            }}
            style={TOUCH}
          />
        </Field>
        <div id="sansale-affiliate" tabIndex={-1} style={{ fontSize: 13 }}>
          <Typography.Text type={warned.has("sansale-affiliate") ? "danger" : "secondary"}>
            Affiliate:{" "}
            {video.affiliate_product_ids.length > 0
              ? `${video.affiliate_product_ids.length} sản phẩm`
              : "chưa gắn sản phẩm"}
          </Typography.Text>
        </div>
      </Flex>
      <EditorContext.Provider value={editor}>
        <div className="panel-card" data-testid="sansale-music">
          <MusicCard video={video} />
        </div>
      </EditorContext.Provider>
    </>
  );
  const posts = (
    <Flex vertical gap={8} className="panel-card" data-testid="sansale-post">
      <Typography.Text strong>Khi đăng</Typography.Text>
      {episode.series !== "review" && (
        <BuyLinkField
          key={episode.buy_link ?? ""}
          value={episode.buy_link ?? ""}
          onSave={(buy_link) => edit({ buy_link })}
        />
      )}
      <div id="sansale-affiliate" tabIndex={-1} style={{ fontSize: 13 }}>
        <Typography.Text type={warned.has("sansale-affiliate") ? "danger" : "secondary"}>
          Affiliate:{" "}
          {video.affiliate_product_ids.length > 0
            ? `${video.affiliate_product_ids.length} sản phẩm`
            : "chưa gắn sản phẩm"}
        </Typography.Text>
      </div>
      <EditorContext.Provider value={editor}>
        <PostRows video={video} />
      </EditorContext.Provider>
    </Flex>
  );

  return (
    <div data-testid="sansale-page">
      <Flex
        wrap
        gap={12}
        align="center"
        justify="space-between"
        className="panel-card"
        style={{ marginBottom: 12 }}
        data-testid="sansale-header"
      >
        <Flex wrap align="center" gap="8px 12px" style={{ minWidth: 0, flex: "1 1 320px" }}>
          <Link
            prefetch={false}
            href={buildPc ? "/buildpc" : "/videos"}
            className="back-button"
            aria-label={buildPc ? "Quay lại Cấu hình Build PC" : "Danh sách video"}
          >
            <ArrowLeftOutlined />
          </Link>
          <div style={{ minWidth: 0, flex: "1 1 240px" }}>
            <Typography.Text type="secondary" style={{ fontSize: 12, display: "block" }}>
              Tên nội bộ · {kindLine}
            </Typography.Text>
            <VideoNameEditor
              videoId={id}
              name={video.name}
              title={video.title || video.topic}
              maxWidth={640}
              large
              alwaysShowButton
              onSaved={onChange}
            />
          </div>
          {/* The one place the video's status is said. */}
          <span className="status-pill">
            <VideoStatusTags video={video} />
          </span>
        </Flex>
        <Flex wrap gap={8} align="flex-start">
          {/* One main button, for the step the video is at: Render until there is an MP4, Render lại once the data
              changed after it. */}
          <Flex vertical gap={4} align="flex-end" id="sansale-render-area" tabIndex={-1}>
            <Button
              type="primary"
              disabled={busy || (rendered && !state.outdated)}
              loading={busy}
              onClick={renderNow}
              style={TOUCH}
              aria-describedby="sansale-render-note"
              data-testid="sansale-primary"
            >
              {video.active_job?.status === "queued"
                ? "Chờ render…"
                : busy
                  ? "Đang render…"
                  : rendered
                    ? state.outdated
                      ? "Render lại"
                      : "Đã render"
                    : "Render"}
            </Button>
            <Typography.Text
              type="secondary"
              style={{ fontSize: 12, maxWidth: 260, textAlign: "right" }}
              id="sansale-render-note"
              data-testid="sansale-render-note"
            >
              {busy
                ? "Máy render đang làm, thường mất vài phút."
                : video.failed_job && !rendered
                  ? `Lần render trước lỗi: ${video.failed_job.error ?? "không rõ"}`
                  : rendered && state.outdated
                    ? "Dữ liệu đã đổi sau lần render trước."
                    : rendered
                      ? "MP4 đã khớp với dữ liệu."
                      : "Tạo MP4 từ dữ liệu của tập."}
            </Typography.Text>
          </Flex>
          {rendered && (
            <EditorContext.Provider value={editor}>
              <Tooltip title={postable ? undefined : "Hãy render lại cho khớp dữ liệu rồi đăng"}>
                <span data-testid="sansale-publish">
                  <Button disabled={!postable} onClick={askToPost} style={TOUCH}>
                    Đăng bài
                  </Button>
                </span>
              </Tooltip>
              <PublishButton video={video} request={postRequest} trigger={false} multi />
            </EditorContext.Provider>
          )}
          <Dropdown
            trigger={["click"]}
            menu={{
              items: [
                {
                  key: "download",
                  label: video.mp4 ? (
                    <a href={`/api/videos/${id}/video.mp4?download=1`}>Tải MP4</a>
                  ) : (
                    "Tải MP4 (chưa có)"
                  ),
                  disabled: !video.mp4,
                },
                { type: "divider" as const },
                {
                  key: "delete",
                  label: "Xóa video",
                  danger: true,
                  title: deleteBlock(video) ?? undefined,
                  disabled: Boolean(deleteBlock(video)),
                  onClick: remove,
                },
              ],
            }}
          >
            <Button icon={<MoreOutlined />} aria-label="Thêm thao tác" style={{ minWidth: 44, ...TOUCH }} />
          </Dropdown>
        </Flex>
      </Flex>

      <SansaleScenes
        video={video}
        episode={episode}
        edit={edit}
        flush={flush}
        makeVoice={makeVoice}
        listen={listen}
        theme={theme}
        common={common}
        after={posts}
        busy={busy}
      />

      <SansaleLookPicker
        open={picking}
        current={look?.id}
        onClose={() => setPicking(false)}
        onPick={(number) => {
          const item = SANSALE_LOOKS[number - 1];
          setPicking(false);
          // A review ends on its "cta" outro whatever the look: the looks' own outros (teaser, poll) need a next part.
          // The Tính năng style is the member's own choice, not part of a look.
          const variants = buildPc
            ? { ...item.variants, features: episode.variants.features }
            : { ...item.variants, outro: "cta" };
          edit({ theme: item.theme, variants, fx: { ...episode.fx, transition: item.transition } });
        }}
      />
    </div>
  );
}

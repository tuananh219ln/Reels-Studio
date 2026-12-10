"use client";

import { ArrowLeftOutlined, MoreOutlined } from "@ant-design/icons";
import { PlayCircleOutlined } from "@ant-design/icons";
import {
  App,
  Button,
  Checkbox,
  Dropdown,
  Flex,
  Input,
  InputNumber,
  Segmented,
  Select,
  Switch,
  Tag,
  Tooltip,
  Typography,
} from "antd";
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
import SansaleReviewFeatures, { SansaleReviewProductPhoto } from "@/components/video/SansaleReviewFeatures";
import SansaleScenes from "@/components/video/SansaleScenes";
import { SANSALE_LOOKS, SANSALE_THEMES } from "@/components/video/sansaleTemplates";
import { VoicePicker } from "@/components/video/VideoSettings";
import {
  api,
  errorMessage,
  formatDateTime,
  type SansaleEpisode,
  type SansaleVoiceLine,
  type VideoDetail,
} from "@/lib/api";

/** How long after the last key the typed change is sent. */
const SAVE_DELAY_MS = 600;

type Patch = Partial<Record<keyof SansaleEpisode, unknown>>;
type Saving = "idle" | "saving" | "saved" | "error";

const money = (value: number) => `${value.toLocaleString("vi-VN")}đ`;
// "15 giây", or "28,4 giây" with the scenes after the price; the api's `seconds`, 15 for an answer that has none.
const lengthText = (seconds = 15) => `${seconds.toLocaleString("vi-VN", { maximumFractionDigits: 1 })} giây`;

/** Brings an input into view and focuses it: what a warning's link does. "render" is the render button's own area. */
function focusField(field: string) {
  const target = document.getElementById(field === "render" ? "sansale-render-area" : field);
  if (!target) return;
  target.scrollIntoView({ block: "center", behavior: "smooth" });
  target.focus({ preventScroll: true });
}

/** A labelled input. A warned one has its label in red with "· cần kiểm tra". */
/** The product's own affiliate link, typed by the member: the pinned comment says "Săn tại đây: <link>" with it. It is
 * saved when the field is left, and only when it is empty or a web address (the api refuses the rest). */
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

const CON_LEVELS = ["nhẹ", "vừa", "đáng cân nhắc"];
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
  function editList(key: "hook" | "specs" | "captions", index: number, value: string) {
    const list = [...episode[key]];
    list[index] = value;
    edit({ [key]: list });
  }
  function editReview(patch: Partial<NonNullable<SansaleEpisode["review"]>>) {
    setEpisode((current) => ({ ...current, review: { ...current.review!, ...patch } }));
    queue({ review: patch });
  }
  function editReviewList(key: "pros" | "cons", index: number, value: string) {
    const list = [...episode.review![key]];
    list[index] = value;
    editReview({ [key]: list });
  }
  function editCta(index: number, value: string) {
    const list = [...(episode.cta ?? [])];
    list[index] = value;
    edit({ cta: list });
  }

  // The voice (docs/decisions/2026-12-07-sansale-voice-music.md): on/off and the lines typed are part of the episode; the voice and its
  // speed are the video's options, saved at once like the Thiết lập tab's.
  const voice = state.voice;
  const reading = voice?.on ?? false;
  const voiceBusy = Boolean(video.active_job) && video.active_job?.kind === "voice";
  const audio = useRef<HTMLAudioElement | null>(null);
  function editVoice(patch: { on?: boolean; lines?: Record<string, string> }) {
    const next = { on: episode.voice?.on ?? false, lines: episode.voice?.lines ?? {}, ...patch };
    edit({ voice: next });
  }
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
  const captionIndex: Record<string, number> = { hook: 0, product: 1, price: 2, outro: 3 };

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
  const found = buildPc ? (state.issues ?? problems) : problems;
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

      {!buildPc && problems.length > 0 && (
        <div className="panel-card" style={{ marginBottom: 12 }} role="alert" data-testid="sansale-problems">
          <Typography.Text strong>Cần xem lại ({problems.length})</Typography.Text>
          <ul style={{ margin: "6px 0 0", paddingLeft: 0, listStyle: "none" }}>
            {problems.map((problem) => (
              <li key={`${problem.id}-${problem.field}`}>
                <Button
                  type="link"
                  onClick={() => focusField(problem.field)}
                  style={{ height: "auto", minHeight: 44, padding: "0 4px", whiteSpace: "normal", textAlign: "left" }}
                  data-testid="sansale-problem"
                  data-field={problem.field}
                >
                  {problem.message}
                </Button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {buildPc ? (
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
      ) : (
        <Flex wrap gap={16} align="flex-start">
          <Flex vertical gap={12} style={{ flex: "0 0 340px", maxWidth: "100%" }}>
            <div
              data-testid="sansale-preview"
              style={{
                position: "relative",
                aspectRatio: "9 / 16",
                width: "100%",
                maxWidth: 340,
                background: theme?.bg ?? "#050505",
                border: `2px solid ${theme?.primary ?? "#888"}`,
                borderRadius: 12,
                overflow: "hidden",
              }}
            >
              {video.mp4 && state.rendered ? (
                <video controls preload="metadata" src={video.mp4.url} style={{ width: "100%", height: "100%" }}>
                  <track kind="captions" />
                </video>
              ) : (
                <Flex
                  vertical
                  justify="center"
                  align="center"
                  gap={6}
                  style={{ position: "absolute", inset: 0, padding: 16, textAlign: "center", fontWeight: 800 }}
                >
                  {episode.hook.map((line, index) => (
                    <span
                      key={index}
                      style={{
                        color: [theme?.primary, theme?.secondary, theme?.highlight][index],
                        fontSize: index === 2 ? 40 : 28,
                        lineHeight: 1.1,
                      }}
                    >
                      {line}
                    </span>
                  ))}
                  <span style={{ color: theme?.secondary, fontSize: 14, marginTop: 24 }}>
                    {episode.brand.replaceAll("*", "")}
                  </span>
                  <span style={{ color: theme?.highlight, fontSize: 22 }}>{money(episode.dealPrice)}</span>
                </Flex>
              )}
              {!(video.mp4 && state.rendered) && (
                <span
                  style={{
                    position: "absolute",
                    top: 8,
                    left: 8,
                    background: "rgba(0,0,0,.7)",
                    color: "#fff",
                    fontSize: 12,
                    padding: "2px 8px",
                    borderRadius: 999,
                  }}
                  data-testid="sansale-not-rendered"
                >
                  Chưa render
                </span>
              )}
            </div>
            <Typography.Text type="secondary" style={{ fontSize: 13 }}>
              {lengthText(state.seconds)} · 1080×1920
              {video.mp4 ? ` · render ${formatDateTime(video.mp4.rendered_at)}` : " · ảnh tĩnh của mẫu, chưa có MP4"}
            </Typography.Text>
            <Flex align="center" justify="space-between" gap={8} className="panel-card" data-testid="sansale-template">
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
            <Typography.Text
              type="secondary"
              style={{ fontSize: 13, minHeight: 20 }}
              aria-live="polite"
              data-testid="sansale-save-status"
            >
              {savedText}
            </Typography.Text>
          </Flex>

          <Flex vertical gap={12} style={{ flex: "1 1 420px", minWidth: 0 }}>
            <Flex vertical gap={8} className="panel-card" data-testid="sansale-hook">
              <Typography.Text strong>Hook mở đầu</Typography.Text>
              <Flex wrap gap={8}>
                {episode.hook.map((line, index) => (
                  <Field
                    key={index}
                    id={`sansale-hook-${index + 1}`}
                    label={`Dòng ${index + 1}`}
                    note={index === 2 ? "dòng nhấn" : undefined}
                    bad={warned.has(`sansale-hook-${index + 1}`)}
                  >
                    <Input
                      id={`sansale-hook-${index + 1}`}
                      value={line}
                      onChange={(event) => editList("hook", index, event.target.value)}
                      style={TOUCH}
                    />
                  </Field>
                ))}
                <Field id="sansale-hook-mode" label="Dòng nhấn nói về">
                  <Segmented
                    id="sansale-hook-mode"
                    aria-label="Dòng nhấn nói về"
                    value={episode.hook_mode ?? (episode.hook[2]?.includes("%") ? "percent" : "money")}
                    onChange={(mode) => edit({ hook_mode: mode as "money" | "percent" })}
                    options={[
                      { value: "percent", label: "Phần trăm giảm" },
                      { value: "money", label: "Số tiền giảm" },
                    ]}
                  />
                </Field>
              </Flex>
            </Flex>

            <Flex vertical gap={8} className="panel-card" id="sansale-product-block" data-testid="sansale-product">
              <Typography.Text strong>Sản phẩm và giá</Typography.Text>
              <Flex wrap gap={8}>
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
                <Field id="sansale-stamp" label="Chữ trên tem">
                  <Input
                    id="sansale-stamp"
                    value={episode.stamp}
                    onChange={(event) => edit({ stamp: event.target.value })}
                    style={TOUCH}
                  />
                </Field>
              </Flex>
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
              <Flex wrap gap={8}>
                {episode.specs.map((spec, index) => (
                  <Field
                    key={index}
                    id={`sansale-spec-${index + 1}`}
                    label={`Thông số ${index + 1}`}
                    bad={warned.has(`sansale-spec-${index + 1}`)}
                  >
                    <Input
                      id={`sansale-spec-${index + 1}`}
                      value={spec}
                      onChange={(event) => editList("specs", index, event.target.value)}
                      style={TOUCH}
                    />
                  </Field>
                ))}
              </Flex>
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
              <SansaleReviewProductPhoto video={video} episode={episode} edit={edit} flush={flush} />
            </Flex>

            <SansaleReviewFeatures video={video} episode={episode} edit={edit} flush={flush} />

            {video.kind === "sansale-review" && episode.review && (
              <Flex vertical gap={8} className="panel-card" data-testid="sansale-review-block">
                <Typography.Text strong>Đánh giá nhanh</Typography.Text>
                <Flex wrap gap={8}>
                  {episode.review.pros.map((pro, index) => (
                    <Field
                      key={index}
                      id={`sansale-pro-${index + 1}`}
                      label={`Ưu điểm ${index + 1}`}
                      bad={warned.has(`sansale-pro-${index + 1}`)}
                    >
                      <Input
                        id={`sansale-pro-${index + 1}`}
                        value={pro}
                        onChange={(event) => editReviewList("pros", index, event.target.value)}
                        style={TOUCH}
                      />
                    </Field>
                  ))}
                </Flex>
                <Flex wrap gap={8}>
                  {episode.review.cons.map((con, index) => (
                    <Field
                      key={index}
                      id={`sansale-con-${index + 1}`}
                      label={`Nhược điểm ${index + 1}`}
                      bad={warned.has(`sansale-con-${index + 1}`)}
                    >
                      <Input
                        id={`sansale-con-${index + 1}`}
                        value={con}
                        onChange={(event) => editReviewList("cons", index, event.target.value)}
                        style={TOUCH}
                      />
                      <Select
                        aria-label={`Mức độ nhược điểm ${index + 1}`}
                        allowClear
                        placeholder="Mức độ"
                        value={episode.review!.conLevels?.[index] || undefined}
                        options={CON_LEVELS.map((level) => ({ value: level, label: level }))}
                        onChange={(level?: string) => {
                          const levels = episode.review!.cons.map((_, at) => episode.review!.conLevels?.[at] ?? "");
                          levels[index] = level ?? "";
                          editReview({ conLevels: levels });
                        }}
                        style={{ width: "100%", minHeight: 44 }}
                      />
                    </Field>
                  ))}
                  {episode.review.cons.length < 2 && (
                    <Button
                      data-testid="sansale-add-con"
                      style={TOUCH}
                      onClick={() =>
                        editReview({
                          cons: [...episode.review!.cons, ""],
                          conLevels: [
                            ...episode.review!.cons.map((_, at) => episode.review!.conLevels?.[at] ?? ""),
                            "",
                          ],
                        })
                      }
                    >
                      Thêm nhược điểm
                    </Button>
                  )}
                </Flex>
                <Flex wrap gap={8}>
                  <Field id="sansale-fit" label="Dành cho" note="2–3 nhãn">
                    <Select
                      id="sansale-fit"
                      mode="tags"
                      maxCount={3}
                      open={false}
                      tokenSeparators={[","]}
                      value={episode.review.fit}
                      onChange={(value: string[]) => editReview({ fit: value })}
                      style={{ width: "100%", minHeight: 44 }}
                    />
                  </Field>
                  <Field id="sansale-not-fit" label="Không hợp với" note="tối đa 2 nhãn">
                    <Select
                      id="sansale-not-fit"
                      mode="tags"
                      maxCount={2}
                      open={false}
                      tokenSeparators={[","]}
                      value={episode.review.notFit ?? []}
                      onChange={(value: string[]) => editReview({ notFit: value })}
                      style={{ width: "100%", minHeight: 44 }}
                    />
                  </Field>
                  <Field id="sansale-score" label="Điểm /10">
                    <InputNumber
                      id="sansale-score"
                      value={episode.review.score}
                      min={0}
                      max={10}
                      step={0.5}
                      onChange={(value) => editReview({ score: typeof value === "number" ? value : null })}
                      style={{ width: "100%", ...TOUCH }}
                    />
                  </Field>
                </Flex>
                <Flex wrap gap={8}>
                  {(episode.cta ?? []).map((line, index) => (
                    <Field key={index} id={`sansale-cta-${index + 1}`} label={`Phần kết ${index + 1}`}>
                      <Input
                        id={`sansale-cta-${index + 1}`}
                        value={line}
                        onChange={(event) => editCta(index, event.target.value)}
                        style={TOUCH}
                      />
                    </Field>
                  ))}
                </Flex>
              </Flex>
            )}

            <Flex vertical gap={8} className="panel-card" data-testid="sansale-narration">
              <Flex justify="space-between" align="center" gap={8} wrap>
                <Typography.Text strong>Lời đọc và phụ đề</Typography.Text>
                <Flex align="center" gap={8}>
                  <label htmlFor="sansale-voice" style={{ fontSize: 13 }}>
                    Có giọng đọc
                  </label>
                  <Switch
                    id="sansale-voice"
                    checked={reading}
                    disabled={voiceBusy || busy}
                    onChange={(on) => editVoice({ on })}
                  />
                </Flex>
              </Flex>
              <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="sansale-length">
                {reading
                  ? voice?.complete
                    ? `Video dài ${lengthText(state.seconds)} (độ dài thật của giọng + 0,4 giây mỗi cảnh).`
                    : `Video dài khoảng ${lengthText(state.seconds)}: còn câu chưa tạo giọng, độ dài thật có sau khi tạo.`
                  : `Chưa có giọng đọc: các câu dưới đây là phụ đề, video dài ${lengthText(state.seconds)}.`}
              </Typography.Text>
              {reading && voice && (
                <Flex vertical gap={8}>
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
                  <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="sansale-voice-cost">
                    {voice.cost.note}
                    {voice.cost.lines > 0 ? ` · ${voice.cost.lines} câu cần tạo` : ""}
                  </Typography.Text>
                  <Button
                    onClick={() => void makeVoice()}
                    disabled={voice.cost.lines === 0 || voiceBusy || busy}
                    loading={voiceBusy}
                    style={TOUCH}
                    data-testid="sansale-make-voice"
                  >
                    Tạo giọng đọc
                  </Button>
                </Flex>
              )}
              {(reading && voice ? voice.lines : []).map((line) => {
                const index = captionIndex[line.key];
                return (
                  <Flex
                    key={line.key}
                    vertical
                    gap={4}
                    style={{ borderTop: "1px solid #f0f0f0", paddingTop: 8 }}
                    data-testid={`sansale-line-${line.key}`}
                  >
                    <Flex align="center" gap={8} wrap>
                      <Typography.Text strong style={{ fontSize: 13 }}>
                        {line.label}
                      </Typography.Text>
                      {line.made ? (
                        <>
                          <Tag color="green">{lengthText(line.made.seconds)}</Tag>
                          {line.made.fallback && <Tag color="orange">giọng phụ</Tag>}
                          <Button
                            size="small"
                            icon={<PlayCircleOutlined />}
                            aria-label={`Nghe ${line.label}`}
                            onClick={() => listen(line)}
                          >
                            Nghe
                          </Button>
                        </>
                      ) : (
                        <Tag>chưa tạo</Tag>
                      )}
                    </Flex>
                    <Flex gap={8} wrap align="start">
                      <div style={{ flex: "1 1 260px", minWidth: 0 }}>
                        <Field id={`sansale-caption-${line.key}`} label="Phụ đề (viết chuẩn)">
                          <Input.TextArea
                            id={`sansale-caption-${line.key}`}
                            value={index === undefined ? line.caption : episode.captions[index]}
                            readOnly={index === undefined}
                            autoSize={{ minRows: 1 }}
                            onPressEnter={(event) => event.preventDefault()}
                            onChange={(event) => index !== undefined && editList("captions", index, event.target.value)}
                            style={{ minHeight: 44 }}
                          />
                        </Field>
                      </div>
                      <div style={{ flex: "1 1 260px", minWidth: 0 }}>
                        <Field
                          id={`sansale-voice-${line.key}`}
                          label="Lời đọc"
                          note="số và tên tiếng Anh viết như đọc; để trống thì đọc đúng phụ đề"
                        >
                          <Input.TextArea
                            id={`sansale-voice-${line.key}`}
                            value={episode.voice?.lines?.[line.key] ?? ""}
                            placeholder={line.caption || line.text}
                            autoSize={{ minRows: 1 }}
                            onPressEnter={(event) => event.preventDefault()}
                            onChange={(event) =>
                              editVoice({ lines: { ...(episode.voice?.lines ?? {}), [line.key]: event.target.value } })
                            }
                            style={{ minHeight: 44 }}
                          />
                        </Field>
                      </div>
                    </Flex>
                  </Flex>
                );
              })}
              {!reading &&
                episode.captions.map((caption, index) => (
                  <Field key={index} id={`sansale-caption-${index + 1}`} label={`Phụ đề ${index + 1}`}>
                    <Input
                      id={`sansale-caption-${index + 1}`}
                      value={caption}
                      onChange={(event) => editList("captions", index, event.target.value)}
                      style={TOUCH}
                    />
                  </Field>
                ))}
            </Flex>

            <EditorContext.Provider value={editor}>
              <div className="panel-card" data-testid="sansale-music">
                <MusicCard video={video} />
              </div>
            </EditorContext.Provider>

            <Flex vertical gap={8} className="panel-card" data-testid="sansale-post">
              <Typography.Text strong>Khi đăng</Typography.Text>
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
          </Flex>
        </Flex>
      )}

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

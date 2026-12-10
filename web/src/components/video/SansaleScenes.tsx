"use client";

import {
  ArrowDownOutlined,
  ArrowUpOutlined,
  DeleteOutlined,
  PlayCircleOutlined,
  PlusOutlined,
} from "@ant-design/icons";
import {
  App,
  Button,
  Checkbox,
  Drawer,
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
import { useEffect, useRef, useState, type DragEvent, type ReactNode } from "react";
import SansalePhotoRow, { pictureIn, suggestedQuery } from "@/components/video/SansalePhotoRow";
import SansalePoint from "@/components/video/SansalePoint";
import { footageFor } from "@/lib/footageChecklist";
import type { SANSALE_THEMES } from "@/components/video/sansaleTemplates";
import SansaleClipCutter from "@/components/video/SansaleClipCutter";
import {
  downloadClipLink,
  errorMessage,
  postForm,
  upload,
  type SansaleEpisode,
  type SansaleFeature,
  type SansaleIntro,
  type SansalePhoto,
  type SansaleVoiceLine,
  type VideoDetail,
} from "@/lib/api";

const MAX_FEATURES = 3;
const MAX_REVIEW_FEATURES = 5;
/** A TikTok video's link: on a review's feature scene it is a clip to cut, not a picture. */
const TIKTOK_LINK = /^https?:\/\/([a-z0-9-]+\.)*tiktok\.com\//i;
const CON_LEVELS = ["nhẹ", "vừa", "đáng cân nhắc"];
const FIXED = { hook: 0, product: 1, price: 2, outro: 3 } as const;
const NAMES: Record<string, string> = {
  hook: "Hook",
  product: "Sản phẩm",
  price: "Giá",
  fit: "Dành cho",
  verdict: "Đánh giá",
  outro: "Kết",
  intro1: "Intro 1",
  intro2: "Intro 2",
  intro3: "Intro 3",
  intro: "Intro",
};
const SHORT: Record<string, string> = {
  hook: "Hook",
  product: "SP",
  price: "Giá",
  fit: "Hợp",
  verdict: "ĐG",
  outro: "Kết",
};
const INTRO_KEYS = { long: ["intro1", "intro2", "intro3"], short: ["intro"] };
const INTRO_HEADER = "SERIES MỚI · KÊNH PC";

/** The intro's scenes the video shows: none after episode 1, in a review, or when it is off. */
function introKeys(episode: SansaleEpisode): string[] {
  const intro = episode.intro;
  return intro?.on && episode.tap === 1 && episode.series !== "review" ? INTRO_KEYS[intro.variant] : [];
}
const TOUCH = { minHeight: 44 } as const;

const seconds = (value: number) => `${value.toLocaleString("vi-VN", { maximumFractionDigits: 1 })} s`;
/** The id a feature keeps from the moment it is added (the api takes the same shape). */
const newFeatureId = () => `f_${Math.random().toString(36).slice(2, 8).padEnd(6, "0")}`;
const featureKey = (feature: SansaleFeature, index: number) => (feature.id ? `f:${feature.id}` : `f${index + 1}`);

type Scene = { key: string; name: string; short: string; number: number | null; feature?: number };

/** The scenes in the video's order; "Hợp với ai" turned off keeps its row but has no number. */
function scenesOf(episode: SansaleEpisode): Scene[] {
  const features = episode.features ?? [];
  const list: Omit<Scene, "number">[] = [
    ...introKeys(episode).map((key) => ({ key, name: NAMES[key], short: NAMES[key].replace("Intro ", "In") })),
    { key: "hook", name: NAMES.hook, short: SHORT.hook },
    { key: "product", name: NAMES.product, short: SHORT.product },
    { key: "price", name: NAMES.price, short: SHORT.price },
    ...features.map((feature, index) => ({
      key: featureKey(feature, index),
      name: `Tính năng ${index + 1}`,
      short: `TN${index + 1}`,
      feature: index,
    })),
    // A review's "Hợp với ai" is the "Hợp với" box of its quick review, so it has no scene of its own.
    ...(episode.series === "review" ? [] : [{ key: "fit", name: NAMES.fit, short: SHORT.fit }]),
    ...(episode.series === "review" && episode.review
      ? [{ key: "verdict", name: NAMES.verdict, short: SHORT.verdict }]
      : []),
    { key: "outro", name: NAMES.outro, short: SHORT.outro },
  ];
  const filmed = list.filter((scene) => scene.key !== "fit" || (episode.fit?.tags.length ?? 0) > 0);
  return list.map((scene) => ({
    ...scene,
    number: filmed.includes(scene) ? filmed.indexOf(scene) + 1 : null,
  }));
}

function Labelled({ id, label, children }: { id: string; label: string; children: ReactNode }) {
  return (
    <Flex vertical gap={4} style={{ flex: "1 1 220px", minWidth: 0 }}>
      <label htmlFor={id} style={{ fontSize: 13 }}>
        {label}
      </label>
      {children}
    </Flex>
  );
}

/**
 * The Build PC episode edited scene by scene (docs/decisions/2026-12-07-sansale-scene-page.md): one scene open at a
 * time, the left column showing that scene, its pictures pasted or searched where they are used, and what needs a look
 * marked on its scene. Each thing has one place to edit it.
 */
export default function SansaleScenes({
  video,
  episode,
  edit,
  flush,
  makeVoice,
  listen,
  theme,
  common,
  after,
  busy,
}: {
  video: VideoDetail;
  episode: SansaleEpisode;
  edit: (patch: Partial<SansaleEpisode>) => void;
  /** Sends what was typed in the last moments and waits for it. */
  flush: () => Promise<void>;
  makeVoice: () => Promise<void>;
  listen: (line: SansaleVoiceLine) => void;
  theme: (typeof SANSALE_THEMES)[string] | undefined;
  /** The "Chung" card. */
  common: ReactNode;
  /** What follows the scenes (the posts). */
  after: ReactNode;
  busy: boolean;
}) {
  const { message, modal } = App.useApp();
  const state = video.sansale!;
  const voice = state.voice;
  const reading = voice?.on ?? false;
  const voiceBusy = Boolean(video.active_job) && video.active_job?.kind === "voice";
  // The api fills in what an intro turned on for the first time does not say; what was typed here wins.
  const intro: SansaleIntro | undefined = episode.intro && {
    ...{ variant: "long" as const, header: INTRO_HEADER, captions: {} },
    ...state.episode.intro,
    ...episode.intro,
  };
  const list = scenesOf({ ...episode, intro });
  const issues = state.issues ?? [];
  const issuesOf = (key: string) => issues.filter((issue) => issue.scene === key);
  const [chosen, setChosen] = useState(() => list.find((scene) => issuesOf(scene.key).length > 0)?.key ?? "hook");
  // A scene that went away (the intro turned off or made shorter) leaves the hook open.
  const open = list.find((scene) => scene.key === chosen) ?? list.find((scene) => scene.key === "hook")!;
  const firstEpisode = episode.series !== "review" && episode.tap === 1;
  // The accent line of a Build PC hook and the figures in its words follow the two prices (sansale_price.py).
  const hookMode = episode.hook_mode ?? (episode.hook[2]?.includes("%") ? "percent" : "money");
  const isIntro = (key: string) => key.startsWith("intro");
  const [uploading, setUploading] = useState(false);
  const [added, setAdded] = useState<Record<string, SansalePhoto>>({});
  const [watching, setWatching] = useState(false);
  /** The video behind a pasted TikTok link, waiting for the member to choose its 2–4 seconds. */
  const [linked, setLinked] = useState<{ scene: Scene; file: File } | null>(null);
  const player = useRef<HTMLVideoElement>(null);
  const features = episode.features ?? [];
  const isReview = episode.series === "review";
  const maxFeatures = isReview ? MAX_REVIEW_FEATURES : MAX_FEATURES;
  const footage = isReview ? footageFor(`${episode.brand} ${episode.shortName}`) : null;
  const photos = { ...(state.photos ?? {}), ...added };
  const photoOf = (media?: number | null) => (media ? photos[String(media)] : undefined);
  const stock = episode.photo ? `/api/affiliate-products/${episode.photo}/image/large` : undefined;
  const timeOf = (key: string) => state.scenes?.find((scene) => scene.key === key);
  const lineOf = (key: string): SansaleVoiceLine | undefined => voice?.lines.find((line) => line.key === key);
  const typed = (key: string) =>
    episode.voice?.lines?.[key] ?? (key.startsWith("intro") ? state.episode.voice?.lines?.[key] : undefined) ?? "";
  const rendered = Boolean(video.mp4 && state.rendered);

  function captionOf(scene: Scene): string {
    if (scene.feature !== undefined) return features[scene.feature].caption;
    if (scene.key === "fit") return episode.fit?.caption ?? "";
    if (scene.key === "verdict") return "";
    if (isIntro(scene.key)) return intro?.captions[scene.key] ?? "";
    return episode.captions[FIXED[scene.key as keyof typeof FIXED]];
  }
  /** The one line the folded row shows. */
  function summary(scene: Scene): string {
    if (scene.feature !== undefined) {
      return [features[scene.feature].label, captionOf(scene)].filter(Boolean).join(" · ");
    }
    if (scene.key === "fit") {
      if (!episode.fit?.tags.length) return "Đang tắt";
      return [episode.fit.tags.join(" · "), episode.fit.caption].filter(Boolean).join(" · ");
    }
    if (scene.key === "verdict") {
      const review = episode.review;
      return [review?.score != null ? `${review.score}/10` : "", ...(review?.pros ?? [])].filter(Boolean).join(" · ");
    }
    return (scene.key === "hook" && typed("hook")) || captionOf(scene);
  }
  /** The picture a scene shows, or null for a scene that has no place for one. */
  function pictureOf(scene: Scene): { url?: string } | null {
    if (scene.key === "product") return { url: photoOf(episode.photo_media)?.url ?? stock };
    if (scene.feature !== undefined) return { url: photoOf(features[scene.feature].photo_media)?.url };
    return null;
  }

  function go(key: string) {
    setChosen(key);
    const at = timeOf(key)?.from;
    if (player.current && at !== undefined) player.current.currentTime = at;
  }
  /** What a line of "Cần xem lại" does: opens its scene and focuses the field. */
  function show(issue: (typeof issues)[number]) {
    if (list.some((scene) => scene.key === issue.scene)) go(issue.scene);
    setTimeout(() => {
      const field = issue.field === "render" ? "sansale-render-area" : issue.field;
      const target = document.getElementById(field);
      target?.scrollIntoView({ block: "center", behavior: "smooth" });
      target?.focus({ preventScroll: true });
    }, 0);
  }

  function editFeature(index: number, patch: Partial<SansaleFeature>) {
    edit({ features: features.map((item, at) => (at === index ? { ...item, ...patch } : item)) });
  }
  /** A feature's spoken text, voice and picture go with its id. */
  function move(index: number, other: number) {
    const next = [...features];
    [next[index], next[other]] = [next[other], next[index]];
    edit({ features: next });
  }
  function addFeature() {
    const feature = { id: newFeatureId(), label: "", sub: "", caption: "", focus: null, icon: "none" };
    edit(
      isReview ? { feature_mode: "own_photo", features: [...features, feature] } : { features: [...features, feature] },
    );
    setChosen(`f:${feature.id}`);
  }
  function editCaption(scene: Scene, caption: string) {
    if (scene.feature !== undefined) return editFeature(scene.feature, { caption });
    if (scene.key === "fit") return edit({ fit: { ...episode.fit!, caption } });
    if (isIntro(scene.key)) {
      return editIntro({ captions: { ...intro!.captions, [scene.key]: caption } });
    }
    const captions = [...episode.captions];
    captions[FIXED[scene.key as keyof typeof FIXED]] = caption;
    edit({ captions });
  }
  /** Only what was changed is sent for an episode 1 that has no intro yet: the api chooses the rest. */
  function editIntro(patch: Partial<SansaleIntro>) {
    edit({ intro: { ...episode.intro, ...patch } as SansaleIntro });
  }
  function editSpoken(key: string, text: string) {
    edit({ voice: { on: episode.voice?.on ?? false, lines: { ...(episode.voice?.lines ?? {}), [key]: text } } });
  }
  function editReview(patch: Partial<NonNullable<SansaleEpisode["review"]>>) {
    edit({ review: { ...episode.review!, ...patch } });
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
  const bad = (field: string) => issues.some((issue) => issue.field === field);
  /** A short clip of the member's own, cut to 2–4 seconds, becomes the feature's picture. */
  async function putClip(scene: Scene, file: File, start: number, seconds: number) {
    setUploading(true);
    try {
      await flush();
      const photo = await upload<SansalePhoto>(`/sansale/${video.id}/clips`, file, {
        start: String(start),
        seconds: String(seconds),
      });
      setAdded((current) => ({ ...current, [String(photo.media_id)]: photo }));
      edit({
        feature_mode: "own_photo",
        features: features.map((item, at) =>
          at === scene.feature ? { ...item, photo_media: photo.media_id, point: null } : item,
        ),
      });
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setUploading(false);
    }
  }
  /** Fetched by the server at once, then put on the scene. */
  async function store(scene: Scene, source: File | string) {
    setUploading(true);
    try {
      await flush();
      const path = `/sansale/${video.id}/photos`;
      const photo =
        typeof source === "string"
          ? await postForm<SansalePhoto>(path, { url: source })
          : await upload<SansalePhoto>(path, source);
      setAdded((current) => ({ ...current, [String(photo.media_id)]: photo }));
      // A point belongs to the picture it was put on.
      if (scene.feature === undefined) edit({ photo_media: photo.media_id, point: null });
      else {
        edit({
          feature_mode: "own_photo",
          features: features.map((item, at) =>
            at === scene.feature ? { ...item, photo_media: photo.media_id, point: null } : item,
          ),
        });
      }
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setUploading(false);
    }
  }
  /** The server fetches the TikTok video; the cutter then opens on it as it does for a file from the computer. */
  async function pickLink(scene: Scene, url: string) {
    setUploading(true);
    try {
      setLinked({ scene, file: await downloadClipLink(video.id, url.trim()) });
    } catch (err) {
      message.error(errorMessage(err));
    } finally {
      setUploading(false);
    }
  }
  function putPicture(scene: Scene, source: File | string) {
    if (typeof source === "string" && isReview && scene.feature !== undefined && TIKTOK_LINK.test(source.trim())) {
      void pickLink(scene, source);
      return;
    }
    if (scene.feature !== undefined && episode.feature_mode === "legacy") {
      modal.confirm({
        title: "Chuyển sang mỗi tính năng một ảnh?",
        content: "Các tính năng không có ảnh sẽ thành cảnh chỉ chữ.",
        okText: "Chuyển",
        cancelText: "Huỷ",
        onOk: () => store(scene, source),
      });
      return;
    }
    void store(scene, source);
  }
  function removePicture(scene: Scene) {
    if (scene.feature === undefined) edit({ photo_media: null, point: null });
    else editFeature(scene.feature, { photo_media: null, point: null });
  }

  const takesPicture = pictureOf(open) !== null;
  // Ctrl+V anywhere on the page goes to the open scene; typing a link into a box stays typing.
  const pasteRef = useRef<(event: ClipboardEvent) => void>(() => {});
  useEffect(() => {
    pasteRef.current = (event) => {
      if (!takesPicture) return;
      const source = pictureIn(event.clipboardData);
      const target = event.target as HTMLElement;
      if (!source || (typeof source === "string" && target.closest("input, textarea"))) return;
      event.preventDefault();
      putPicture(open, source);
    };
  });
  useEffect(() => {
    const paste = (event: ClipboardEvent) => pasteRef.current(event);
    window.addEventListener("paste", paste);
    return () => window.removeEventListener("paste", paste);
  }, []);
  // ↑ ↓ change the scene when no field has the keyboard.
  const keyRef = useRef<(event: KeyboardEvent) => void>(() => {});
  useEffect(() => {
    keyRef.current = (event) => {
      if (event.key !== "ArrowUp" && event.key !== "ArrowDown") return;
      if ((event.target as HTMLElement).closest("input, textarea, [role=combobox], [role=slider], video")) return;
      const at = list.findIndex((scene) => scene.key === open.key) + (event.key === "ArrowUp" ? -1 : 1);
      if (!list[at]) return;
      event.preventDefault();
      go(list[at].key);
    };
  });
  useEffect(() => {
    const key = (event: KeyboardEvent) => keyRef.current(event);
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  const dropping = {
    onDragOver: (event: DragEvent) => takesPicture && event.preventDefault(),
    onDrop: (event: DragEvent) => {
      const source = takesPicture && pictureIn(event.dataTransfer);
      if (!source) return;
      event.preventDefault();
      putPicture(open, source);
    },
  };

  const time = timeOf(open.key);
  const sceneLabel = [
    open.number ? `Cảnh ${open.number} · ${open.name}` : open.name,
    time && open.number ? `${seconds(time.from)} – ${seconds(time.from + time.seconds)}` : "",
  ]
    .filter(Boolean)
    .join(" · ");
  const shown = pictureOf(open)?.url;

  const preview = (
    <div
      {...dropping}
      className="sansale-frame"
      data-testid="sansale-preview"
      style={{ background: theme?.bg ?? "#050505", borderColor: theme?.primary ?? "#888" }}
    >
      {rendered ? (
        <video ref={player} controls preload="metadata" src={video.mp4?.url}>
          <track kind="captions" />
        </video>
      ) : (
        <Flex vertical justify="center" align="center" gap={10} className="sansale-still">
          {shown && (
            // eslint-disable-next-line @next/next/no-img-element -- behind the login, served by the api
            <img src={shown} alt="" />
          )}
          {isIntro(open.key) && (
            <>
              <small style={{ color: theme?.primary }}>{intro?.header}</small>
              <span style={{ color: "#fff" }}>SĂN SALE BUILD PC</span>
            </>
          )}
          {open.key === "hook" &&
            episode.hook.map((line, index) => (
              <span key={index} style={{ color: [theme?.primary, theme?.secondary, theme?.highlight][index] }}>
                {line}
              </span>
            ))}
          {open.feature !== undefined && (
            <>
              <span style={{ color: "#fff" }}>{features[open.feature].label}</span>
              <small style={{ color: theme?.highlight }}>{features[open.feature].sub}</small>
            </>
          )}
          {open.key === "product" && (
            <small style={{ color: theme?.secondary }}>{episode.brand.replaceAll("*", "")}</small>
          )}
          {open.key === "price" && (
            <span style={{ color: theme?.highlight }}>{episode.dealPrice.toLocaleString("vi-VN")}đ</span>
          )}
          {open.key === "fit" && episode.fit?.tags.map((tag) => <small key={tag}>{tag}</small>)}
          {open.key === "verdict" && (
            <>
              <span style={{ color: theme?.highlight }}>
                {episode.review?.score != null ? `${episode.review.score}/10` : ""}
              </span>
              {episode.review?.pros.map((pro) => (
                <small key={pro}>{pro}</small>
              ))}
            </>
          )}
          <p>{captionOf(open)}</p>
        </Flex>
      )}
      <span className="sansale-badge" data-testid="sansale-scene-label">
        {sceneLabel}
      </span>
      {!rendered && (
        <span className="sansale-badge sansale-badge-low" data-testid="sansale-not-rendered">
          Chưa render
        </span>
      )}
    </div>
  );

  function card(scene: Scene) {
    const key = scene.key;
    const line = lineOf(key);
    const off = key === "fit" && !episode.fit?.tags.length;
    const feature = scene.feature === undefined ? undefined : features[scene.feature];
    const index = scene.feature ?? 0;
    return (
      <div {...dropping} className="sansale-open" key={key} data-testid={`sansale-line-${key}`}>
        <Flex justify="space-between" align="center" gap={8} wrap>
          <Flex align="center" gap={8} wrap>
            <Typography.Text strong>
              {scene.number ? `${scene.number} · ` : ""}
              {scene.name}
            </Typography.Text>
            {reading &&
              line &&
              (line.made ? (
                <>
                  <Tag color="green">{seconds(line.made.seconds)}</Tag>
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
                <Tag>chưa tạo giọng</Tag>
              ))}
          </Flex>
          {feature && (
            <Flex gap={4}>
              <Button
                icon={<ArrowUpOutlined />}
                aria-label={`Đưa tính năng ${index + 1} lên`}
                disabled={index === 0}
                onClick={() => move(index, index - 1)}
              />
              <Button
                icon={<ArrowDownOutlined />}
                aria-label={`Đưa tính năng ${index + 1} xuống`}
                disabled={index === features.length - 1}
                onClick={() => move(index, index + 1)}
              />
              <Button
                danger
                icon={<DeleteOutlined />}
                aria-label={`Xoá tính năng ${index + 1}`}
                onClick={() => edit({ features: features.filter((_, at) => at !== index) })}
              />
            </Flex>
          )}
          {key === "fit" && (
            <Switch
              aria-label="Bật cảnh Dành cho"
              checked={!off}
              onChange={(on) =>
                edit({
                  fit: {
                    note: episode.fit?.note ?? "",
                    caption: episode.fit?.caption ?? "",
                    tags: on ? ["BUILD PC MỚI"] : [],
                  },
                })
              }
            />
          )}
        </Flex>

        {key === "hook" && (
          <Flex wrap gap={8}>
            {episode.hook.map((value, at) => (
              <Labelled
                key={at}
                id={`sansale-hook-${at + 1}`}
                label={at === 2 ? "Dòng 3 (dòng nhấn)" : `Dòng ${at + 1}`}
              >
                <Input
                  id={`sansale-hook-${at + 1}`}
                  value={value}
                  onChange={(event) =>
                    edit({ hook: episode.hook.map((old, n) => (n === at ? event.target.value : old)) })
                  }
                  style={TOUCH}
                />
              </Labelled>
            ))}
            <Labelled id="sansale-hook-mode" label="Dòng nhấn nói về">
              <Segmented
                id="sansale-hook-mode"
                aria-label="Dòng nhấn nói về"
                value={hookMode}
                onChange={(mode) => edit({ hook_mode: mode as "money" | "percent" })}
                options={[
                  { value: "percent", label: "Phần trăm giảm" },
                  { value: "money", label: "Số tiền giảm" },
                ]}
              />
            </Labelled>
          </Flex>
        )}
        {key === "product" && (
          <Flex wrap gap={8}>
            {episode.specs.map((value, at) => (
              <Labelled key={at} id={`sansale-spec-${at + 1}`} label={`Thông số ${at + 1}`}>
                <Input
                  id={`sansale-spec-${at + 1}`}
                  value={value}
                  onChange={(event) =>
                    edit({ specs: episode.specs.map((old, n) => (n === at ? event.target.value : old)) })
                  }
                  style={TOUCH}
                />
              </Labelled>
            ))}
          </Flex>
        )}
        {key === "price" && (
          <Labelled id="sansale-stamp" label="Chữ trên tem">
            <Input
              id="sansale-stamp"
              value={episode.stamp}
              onChange={(event) => edit({ stamp: event.target.value })}
              style={TOUCH}
            />
          </Labelled>
        )}
        {feature && (
          <Flex wrap gap={8}>
            <Labelled id={`sansale-feature-${index + 1}-label`} label="Chữ lớn">
              <Input
                id={`sansale-feature-${index + 1}-label`}
                value={feature.label}
                maxLength={16}
                showCount
                onChange={(event) => editFeature(index, { label: event.target.value })}
                style={TOUCH}
              />
            </Labelled>
            <Labelled id={`sansale-feature-${index + 1}-sub`} label="Dòng phụ (tối đa 4 từ)">
              <Input
                id={`sansale-feature-${index + 1}-sub`}
                value={feature.sub}
                maxLength={40}
                onChange={(event) => editFeature(index, { sub: event.target.value })}
                style={TOUCH}
              />
            </Labelled>
          </Flex>
        )}
        {key === "fit" && !off && (
          <Flex wrap gap={8}>
            <Labelled id="sansale-fit-tags" label="Chip (1–3, mỗi chip 16 ký tự; gõ rồi Enter)">
              <Select
                id="sansale-fit-tags"
                mode="tags"
                open={false}
                suffixIcon={null}
                maxCount={3}
                value={episode.fit!.tags}
                onChange={(tags: string[]) => edit({ fit: { ...episode.fit!, tags: tags.map((t) => t.slice(0, 16)) } })}
                style={TOUCH}
              />
            </Labelled>
            <Labelled id="sansale-fit-note" label="Dòng lưu ý">
              <Input
                id="sansale-fit-note"
                value={episode.fit!.note}
                maxLength={40}
                onChange={(event) => edit({ fit: { ...episode.fit!, note: event.target.value } })}
                style={TOUCH}
              />
            </Labelled>
          </Flex>
        )}

        {key === "verdict" && episode.review && (
          <Flex vertical gap={8} data-testid="sansale-review-block">
            <Flex wrap gap={8}>
              {episode.review.pros.map((pro, at) => (
                <Labelled key={at} id={`sansale-pro-${at + 1}`} label={`Ưu điểm ${at + 1}`}>
                  <Input
                    id={`sansale-pro-${at + 1}`}
                    value={pro}
                    status={bad(`sansale-pro-${at + 1}`) ? "error" : undefined}
                    onChange={(event) => editReviewList("pros", at, event.target.value)}
                    style={TOUCH}
                  />
                </Labelled>
              ))}
            </Flex>
            <Flex wrap gap={8}>
              {episode.review.cons.map((con, at) => (
                <Labelled key={at} id={`sansale-con-${at + 1}`} label={`Nhược điểm ${at + 1}`}>
                  <Input
                    id={`sansale-con-${at + 1}`}
                    value={con}
                    status={bad(`sansale-con-${at + 1}`) ? "error" : undefined}
                    onChange={(event) => editReviewList("cons", at, event.target.value)}
                    style={TOUCH}
                  />
                  <Select
                    aria-label={`Mức độ nhược điểm ${at + 1}`}
                    allowClear
                    placeholder="Mức độ"
                    value={episode.review!.conLevels?.[at] || undefined}
                    options={CON_LEVELS.map((level) => ({ value: level, label: level }))}
                    onChange={(level?: string) => {
                      const levels = episode.review!.cons.map((_, n) => episode.review!.conLevels?.[n] ?? "");
                      levels[at] = level ?? "";
                      editReview({ conLevels: levels });
                    }}
                    style={{ width: "100%", minHeight: 44 }}
                  />
                </Labelled>
              ))}
              {episode.review.cons.length < 2 && (
                <Button
                  data-testid="sansale-add-con"
                  style={TOUCH}
                  onClick={() =>
                    editReview({
                      cons: [...episode.review!.cons, ""],
                      conLevels: [...episode.review!.cons.map((_, n) => episode.review!.conLevels?.[n] ?? ""), ""],
                    })
                  }
                >
                  Thêm nhược điểm
                </Button>
              )}
            </Flex>
            <Flex wrap gap={8}>
              <Labelled id="sansale-fit" label="Dành cho (2–3 nhãn)">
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
              </Labelled>
              <Labelled id="sansale-not-fit" label="Không hợp với (tối đa 2 nhãn)">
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
              </Labelled>
              <Labelled id="sansale-score" label="Điểm /10">
                <InputNumber
                  id="sansale-score"
                  value={episode.review.score}
                  min={0}
                  max={10}
                  step={0.5}
                  onChange={(value) => editReview({ score: typeof value === "number" ? value : null })}
                  style={{ width: "100%", ...TOUCH }}
                />
              </Labelled>
            </Flex>
          </Flex>
        )}
        {key === "outro" && isReview && (
          <Flex wrap gap={8}>
            {(episode.cta ?? []).map((line, at) => (
              <Labelled key={at} id={`sansale-cta-${at + 1}`} label={`Phần kết ${at + 1}`}>
                <Input
                  id={`sansale-cta-${at + 1}`}
                  value={line}
                  onChange={(event) => editCta(at, event.target.value)}
                  style={TOUCH}
                />
              </Labelled>
            ))}
          </Flex>
        )}

        {!off && (
          <Flex wrap gap={8} align="start">
            {key !== "verdict" && (
              <Labelled id={`sansale-caption-${key}`} label="Phụ đề">
                <Input.TextArea
                  id={`sansale-caption-${key}`}
                  value={captionOf(scene)}
                  maxLength={160}
                  autoSize={{ minRows: 1 }}
                  onPressEnter={(event) => event.preventDefault()}
                  onChange={(event) => editCaption(scene, event.target.value)}
                  style={TOUCH}
                />
              </Labelled>
            )}
            <Labelled id={`sansale-voice-${key}`} label="Lời đọc (để trống thì đọc đúng phụ đề)">
              <Input.TextArea
                id={`sansale-voice-${key}`}
                value={typed(key)}
                placeholder={captionOf(scene)}
                autoSize={{ minRows: 1 }}
                onPressEnter={(event) => event.preventDefault()}
                onChange={(event) => editSpoken(key, event.target.value)}
                style={TOUCH}
              />
            </Labelled>
          </Flex>
        )}

        {key === "product" && (
          <SansalePhotoRow
            photo={photoOf(episode.photo_media)}
            empty={stock ? "Chưa có ảnh riêng: dùng ảnh của kho." : "Chưa có ảnh: video dùng hình vẽ."}
            query={episode.photo_query}
            suggestion={suggestedQuery(episode.brand || episode.shortName || "")}
            transparent
            busy={uploading}
            onPicture={(source) => putPicture(scene, source)}
            onRemove={() => removePicture(scene)}
            onQuery={(photo_query) => edit({ photo_query })}
          />
        )}
        {key === "product" &&
          pictureOf(scene)?.url &&
          (["tilt", "blueprint"].includes(episode.variants.product) ? (
            <SansalePoint url={pictureOf(scene)!.url!} point={episode.point} onChange={(point) => edit({ point })} />
          ) : (
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              Kiểu cảnh Sản phẩm của mẫu này không có đường chỉ.
            </Typography.Text>
          ))}
        {feature && (
          <SansalePhotoRow
            photo={photoOf(feature.photo_media)}
            empty={
              episode.feature_mode === "legacy" ? "Tập cũ: cảnh đang dùng ảnh sản phẩm." : "Chưa có ảnh: cảnh chỉ chữ."
            }
            query={feature.photo_query}
            suggestion={suggestedQuery(episode.brand || episode.shortName || "", feature.label)}
            busy={uploading}
            onPicture={(source) => putPicture(scene, source)}
            onClip={isReview ? (file, start, seconds) => void putClip(scene, file, start, seconds) : undefined}
            onRemove={() => removePicture(scene)}
            onQuery={(photo_query) => editFeature(index, { photo_query })}
          />
        )}
        {feature && isReview && (
          <Flex wrap gap={8} align="center">
            <Labelled id={`sansale-feature-${index + 1}-source`} label="Nguồn ảnh (tự chụp, shop, hãng)">
              <Input
                id={`sansale-feature-${index + 1}-source`}
                value={feature.source ?? ""}
                maxLength={60}
                status={bad(`sansale-feature-${index + 1}-source`) ? "error" : undefined}
                onChange={(event) => editFeature(index, { source: event.target.value })}
                style={TOUCH}
              />
            </Labelled>
            <Checkbox
              checked={!!feature.star}
              disabled={!feature.star && features.filter((item) => item.star).length >= 2}
              onChange={(event) => editFeature(index, { star: event.target.checked })}
            >
              Tính năng ăn tiền (tối đa 2): cảnh dài hơn, chữ lớn hơn
            </Checkbox>
          </Flex>
        )}
        {feature && photoOf(feature.photo_media) && (
          <SansalePoint
            url={photoOf(feature.photo_media)!.url}
            point={feature.point}
            onChange={(point) => editFeature(index, { point })}
          />
        )}
      </div>
    );
  }

  function row(scene: Scene) {
    const picture = pictureOf(scene);
    const line = lineOf(scene.key);
    const time = timeOf(scene.key);
    return (
      <button
        type="button"
        key={scene.key}
        className="sansale-row"
        onClick={() => go(scene.key)}
        data-testid={`sansale-line-${scene.key}`}
      >
        <strong>
          {scene.number ? `${scene.number} · ` : ""}
          {scene.name}
        </strong>
        <span className="sansale-row-text">{summary(scene)}</span>
        {issuesOf(scene.key).length > 0 && <span className="sansale-dot" aria-label="Cần xem lại" />}
        <span className="sansale-row-time">
          {scene.number === null ? "" : reading && line && !line.made ? "chưa tạo" : time ? seconds(time.seconds) : ""}
        </span>
        <span className="sansale-thumb-cell">
          {picture &&
            (picture.url ? (
              // eslint-disable-next-line @next/next/no-img-element -- behind the login, served by the api
              <img className="sansale-thumb" src={picture.url} alt="" />
            ) : (
              <span className="sansale-thumb sansale-thumb-empty" />
            ))}
        </span>
      </button>
    );
  }

  const missing = voice?.cost.lines ?? 0;
  return (
    <div className="sansale-studio">
      <div className="sansale-left">
        <Button className="sansale-watch" onClick={() => setWatching(true)} style={TOUCH}>
          Xem cảnh
        </Button>
        <div className="sansale-inline-preview">{preview}</div>
        <Flex gap={6} className="sansale-strip" data-testid="sansale-strip">
          {list
            .filter((scene) => scene.number !== null)
            .map((scene) => {
              const url = pictureOf(scene)?.url;
              const found = issuesOf(scene.key);
              return (
                <Tooltip key={scene.key} title={[scene.name, ...found.map((issue) => issue.message)].join(" · ")}>
                  <button
                    type="button"
                    aria-label={`Mở ${scene.name}`}
                    aria-current={scene.key === open.key}
                    onClick={() => go(scene.key)}
                    style={{ backgroundImage: url ? `url("${url}")` : undefined }}
                  >
                    {found.length > 0 && <span className="sansale-dot" />}
                    <span>{scene.short}</span>
                  </button>
                </Tooltip>
              );
            })}
        </Flex>
        {issues.length > 0 && (
          <div className="panel-card" role="alert" data-testid="sansale-problems">
            <Typography.Text strong>Cần xem lại ({issues.length})</Typography.Text>
            <ul style={{ margin: "6px 0 0", paddingLeft: 0, listStyle: "none" }}>
              {issues.map((issue) => (
                <li key={`${issue.id}-${issue.scene}-${issue.field}`}>
                  <Button
                    type="link"
                    onClick={() => show(issue)}
                    style={{ height: "auto", minHeight: 36, padding: "0 4px", whiteSpace: "normal", textAlign: "left" }}
                    data-testid="sansale-problem"
                    data-field={issue.field}
                  >
                    {issue.message}
                  </Button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <Flex vertical gap={12} style={{ minWidth: 0 }}>
        {common}
        <Flex vertical gap={6} className="panel-card" data-testid="sansale-narration">
          <Flex justify="space-between" align="center" gap={8} wrap>
            <Typography.Text strong>Các cảnh</Typography.Text>
            <Flex align="center" gap={8} wrap>
              <label htmlFor="sansale-voice" style={{ fontSize: 13 }}>
                Có giọng đọc
              </label>
              <Switch
                id="sansale-voice"
                checked={reading}
                disabled={voiceBusy || busy}
                onChange={(on) => edit({ voice: { on, lines: episode.voice?.lines ?? {} } })}
              />
              {reading && (
                <Button
                  id="sansale-make-voice"
                  onClick={() => void makeVoice()}
                  disabled={missing === 0 || voiceBusy || busy}
                  loading={voiceBusy}
                  data-testid="sansale-make-voice"
                >
                  {missing ? `Tạo giọng (${missing} câu)` : "Giọng đã đủ"}
                </Button>
              )}
            </Flex>
          </Flex>
          <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="sansale-length">
            {reading
              ? voice?.complete
                ? `Video dài ${seconds(state.seconds ?? 15)}.`
                : `Video dài khoảng ${seconds(state.seconds ?? 15)}: còn câu chưa tạo giọng.`
              : `Chưa có giọng đọc: video dài ${seconds(state.seconds ?? 15)}.`}
          </Typography.Text>
          {reading && voice && (
            <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="sansale-voice-cost">
              {voice.cost.note}
              {missing > 0 ? ` · ${missing} câu cần tạo` : ""}
            </Typography.Text>
          )}
          {firstEpisode && (
            <Flex vertical gap={8} className="panel-card" data-testid="sansale-intro">
              <Flex justify="space-between" align="center" gap={8} wrap>
                <Typography.Text strong>Intro</Typography.Text>
                <Switch aria-label="Bật cảnh Intro" checked={intro?.on ?? false} onChange={(on) => editIntro({ on })} />
              </Flex>
              {intro?.on && (
                <Flex wrap gap={8} align="end">
                  <Segmented
                    aria-label="Kiểu intro"
                    value={intro.variant}
                    onChange={(variant) => editIntro({ variant: variant as SansaleIntro["variant"] })}
                    options={[
                      { value: "long", label: "Dài (khoảng 10 giây)" },
                      { value: "short", label: "Ngắn (3–5 giây)" },
                    ]}
                  />
                  <Labelled id="sansale-intro-header" label="Dòng chữ trên cùng">
                    <Input
                      id="sansale-intro-header"
                      value={intro.header}
                      maxLength={28}
                      showCount
                      onChange={(event) => editIntro({ header: event.target.value })}
                      style={TOUCH}
                    />
                  </Labelled>
                </Flex>
              )}
            </Flex>
          )}
          {footage && (
            <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="sansale-footage-hint">
              Nên quay cho {footage.name}: {footage.items.join(" · ")}.
            </Typography.Text>
          )}
          {list.map((scene) => (
            <div key={scene.key}>
              {scene.key === open.key ? card(scene) : row(scene)}
              {scene.key === (features.length ? featureKey(features.at(-1)!, features.length - 1) : "price") &&
                features.length < maxFeatures && (
                  <Button
                    type="link"
                    id="sansale-features"
                    icon={<PlusOutlined />}
                    onClick={addFeature}
                    data-testid="sansale-add-feature"
                  >
                    Thêm tính năng
                  </Button>
                )}
            </div>
          ))}
        </Flex>
        {after}
      </Flex>

      <SansaleClipCutter
        file={linked?.file ?? null}
        onCancel={() => setLinked(null)}
        onCut={(file, start, seconds) => {
          const scene = linked!.scene;
          setLinked(null);
          void putClip(scene, file, start, seconds);
        }}
      />

      <Drawer
        title={sceneLabel}
        placement="bottom"
        height="85vh"
        open={watching}
        onClose={() => setWatching(false)}
        destroyOnHidden
      >
        {watching && preview}
      </Drawer>
    </div>
  );
}

"use client";

import {
  ArrowDownOutlined,
  ArrowUpOutlined,
  CaretRightOutlined,
  CloseOutlined,
  DeleteOutlined,
  DownOutlined,
  DragOutlined,
  EyeInvisibleOutlined,
  EyeOutlined,
  HolderOutlined,
  GoogleOutlined,
  HighlightOutlined,
  FolderOpenOutlined,
  HistoryOutlined,
  InboxOutlined,
  PictureOutlined,
  RightOutlined,
  RobotOutlined,
  ScissorOutlined,
  SearchOutlined,
  SnippetsOutlined,
  TikTokOutlined,
  UndoOutlined,
} from "@ant-design/icons";
import {
  App,
  Alert,
  Button,
  Card,
  Collapse,
  Dropdown,
  Flex,
  Input,
  Modal,
  Popconfirm,
  Segmented,
  Space,
  Spin,
  Tag,
  Tooltip,
  Typography,
} from "antd";
import { cloneElement, useEffect, useRef, useState } from "react";
import {
  api,
  errorMessage,
  upload,
  type SceneData,
  type SceneIssue,
  type StockSource,
  type VideoDetail,
} from "@/lib/api";
import { setGoogleTarget, useSentImage } from "@/lib/googleExtension";
import { unlockSpeech } from "@/lib/speech";
import {
  fileFromDataUrl,
  googleImagesUrl,
  linkFromTransfer,
  looksLikeClipLink,
  looksLikeLink,
  tiktokSearchUrl,
  unwrapLink,
} from "@/lib/mediaLinks";
import AutoSaveField, { useEditor } from "./AutoSaveField";
import GroupMediaPicker from "./GroupMediaPicker";
import MediaLibraryPicker from "./MediaLibraryPicker";
import { CardFold } from "./CardPanel";
import SceneWarnings from "./SceneWarnings";
import ClipBlurModal from "./ClipBlurModal";
import ImageEditModal from "./ImageEditModal";
import ImageProviderMenu from "./ImageProviderMenu";
import MediaEditor from "./MediaEditor";
import PhotoFrameField from "./PhotoFrameField";
import TitleMotionField from "./TitleMotionField";
import HalfPhotoPanel, { InsetOverlapWarning } from "./HalfPhotoPanel";
import { isHalf } from "./preview/layers";
import { photoLayer } from "./videoModes";
import { silentVideo } from "./silentVideo";
import SceneViewer from "./SceneViewer";
import StockPicker, { DEFAULT_SOURCE } from "./StockPicker";
import TextPositionModal from "./TextPositionModal";
import SceneVoiceUpload from "./SceneVoiceUpload";
import VoiceText from "./VoiceText";
import { VoicePicker } from "./VideoSettings";
import { COLORS } from "@/app/theme";
import StatusText from "@/components/StatusText";

const MAX_IMAGE_BYTES = 15 * 1024 * 1024;
const IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_VIDEO_BYTES = 50 * 1024 * 1024;
const VIDEO_TYPES = ["video/mp4", "video/quicktime", "video/webm"];
// The script's lengths (docs/content.md): at most 10 words on a scene, 12 on the title.
const MAX_SCENE_WORDS = 10;
const MAX_TITLE_WORDS = 12;
const TEXT_HELP =
  "Bọc một từ trong dấu sao (*từ*) để tô đỏ từ đó. Xuống dòng để ngắt dòng trên video. " +
  "Để trống nếu cảnh không hiện chữ.";

function parseSeconds(text: string): number {
  const seconds = Number(text.trim().replace(",", "."));
  if (!text.trim() || !Number.isFinite(seconds)) {
    throw new Error("Nhập số giây, ví dụ 4 hoặc 3,5");
  }
  return seconds;
}

/** At a speed other than 1×, what the start field counts from; a clip at 1× needs no explaining. */
function clipSpeedHelp(speed: number): string | undefined {
  const shown = speed.toLocaleString("vi-VN");
  return speed === 1 ? undefined : `Clip chạy ${shown}×: mỗi giây của cảnh lấy ${shown} giây clip tính từ đây.`;
}

function parseKeywords(text: string): string[] {
  return text
    .split(",")
    .map((keyword) => keyword.trim())
    .filter(Boolean);
}

type ScenePatch = Partial<Pick<SceneData, "text" | "seconds" | "keywords" | "image_prompt" | "voice_text">> & {
  voice_id?: string;
  video_start?: number;
  video_loop?: boolean;
  text_position?: [number, number] | null;
};

const patchScene = (scene: SceneData, body: ScenePatch) => api<VideoDetail>(`/scenes/${scene.id}`, "PATCH", body);

/*
 * The scene's fields, each saving itself, shared by the scene card on the video page and the studio's "Chỉnh cảnh N"
 * panel, so a field works the same wherever it is edited.
 */

/** "Chữ trên màn hình". */
/** A PC Shopee title as its tiers: a small line, the main line, a sub line and an orange label (api/worker tiers.py). */
export function titleTiers(text: string) {
  const lines = text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
  const label = lines.find((line) => /^\[\[.+\]\]$/.test(line))?.slice(2, -2) ?? "";
  const rest = lines.filter((line) => !/^\[\[.+\]\]$/.test(line));
  if (rest.length >= 3) return { small: rest[0], main: rest[1], sub: rest.slice(2).join(" "), label };
  if (rest.length === 2) return { small: "", main: rest[0], sub: rest[1], label };
  return { ...splitOneLine(rest[0] ?? ""), label };
}

/** A title on one line, cut at ":", "|", "," and ";" like the render does (worker tiers._split_one_line). */
function splitOneLine(text: string) {
  const parts = text.split(/\s*[:|,;]\s*/).filter((part) => part.trim());
  if (parts.length >= 3) return { small: parts[0], main: parts[1], sub: parts.slice(2).join(", ") };
  if (parts.length === 2) {
    const [first, second] = parts;
    return first.length <= 14 && second.length > first.length
      ? { small: first, main: second, sub: "" }
      : { small: "", main: first, sub: second };
  }
  return { small: "", main: parts[0] ?? "", sub: "" };
}

/** The tiers back as the title's text: a small line needs a sub line too (two lines are read as main and sub). */
export function titleText(tiers: { small: string; main: string; sub: string; label: string }) {
  const lines = [tiers.small, tiers.main, tiers.sub].map((line) => line.trim()).filter(Boolean);
  if (tiers.label.trim()) lines.push(`[[${tiers.label.trim()}]]`);
  return lines.join("\n");
}

/** "Chữ trên màn hình": the one text, or (a PC Shopee title in three tiers) Dòng nhỏ / Dòng chính / Dòng phụ / Nhãn. */
export function SceneTextField({ scene, tiers = false }: { scene: SceneData; tiers?: boolean }) {
  if (tiers && scene.is_title) {
    const parts = titleTiers(scene.text);
    const fields: { key: keyof typeof parts; label: string; placeholder: string }[] = [
      { key: "small", label: "Dòng nhỏ", placeholder: "BLACK FRIDAY (bỏ trống được; cần có dòng phụ)" },
      { key: "main", label: "Dòng chính", placeholder: "5 MÓN PC ĐÁNG SĂN" },
      { key: "sub", label: "Dòng phụ", placeholder: "GIẢM THẬT 100% (bỏ trống được)" },
      { key: "label", label: "Nhãn", placeholder: "-50% (bỏ trống được)" },
    ];
    return (
      <Flex vertical gap={4} data-testid="title-tiers">
        {fields.map(({ key, label, placeholder }) => (
          <AutoSaveField
            key={`${key}-${parts[key]}`}
            label={label}
            value={parts[key]}
            placeholder={placeholder}
            save={(text) => patchScene(scene, { text: titleText({ ...parts, [key]: text }) })}
          />
        ))}
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          Mỗi dòng tối đa 14 ký tự; dài hơn thì chữ tự thu nhỏ.
        </Typography.Text>
      </Flex>
    );
  }
  return (
    <AutoSaveField
      label="Chữ trên màn hình"
      value={scene.text}
      multiline
      save={(text) => patchScene(scene, { text })}
      help={TEXT_HELP}
      words={{ max: scene.is_title ? MAX_TITLE_WORDS : MAX_SCENE_WORDS }}
    />
  );
}

/** "Lời đọc", with its narration player, and the scene's own voice, when the video has narration. */
export function SceneVoiceField({ scene, voiceEnabled }: { scene: SceneData; voiceEnabled: boolean }) {
  if (!voiceEnabled) {
    return null;
  }
  return (
    <Flex vertical gap={4}>
      <VoiceText scene={scene} save={(voice_text) => patchScene(scene, { voice_text })} />
      <SceneVoiceUpload scene={scene} />
      {!scene.voice_custom && <SceneVoicePicker scene={scene} />}
    </Flex>
  );
}

/** "Giọng đọc của cảnh": empty reads with the video's voice; another voice remakes only this scene's narration. */
function SceneVoicePicker({ scene }: { scene: SceneData }) {
  const editor = useEditor();
  const { message } = App.useApp();
  async function choose(voice_id: string) {
    try {
      editor.onSaved(await patchScene(scene, { voice_id }));
    } catch (err) {
      message.error(errorMessage(err));
    }
  }
  return (
    <Flex vertical gap={2} data-testid="scene-voice">
      <Typography.Text style={{ fontSize: 12 }}>Giọng đọc của cảnh</Typography.Text>
      <VoicePicker
        values={{ voice_id: scene.voice_id ?? "" }}
        unset="Theo video"
        // The voice service's problems (a key that cannot read) are the video's: shown once at its top.
        hideProblems
        disabled={editor.locked || editor.readOnly}
        onChange={(changes) => void choose(changes.voice_id ?? "")}
      />
    </Flex>
  );
}

/** "Từ khóa tìm ảnh". */
export function SceneKeywordsField({ scene }: { scene: SceneData }) {
  return (
    <AutoSaveField
      label="Từ khóa tìm ảnh"
      value={scene.keywords.join(", ")}
      placeholder="cụ thể nhất trước, cách nhau bằng dấu phẩy"
      save={(text) => patchScene(scene, { keywords: parseKeywords(text) })}
    />
  );
}

/** "Prompt ảnh AI". */
export function ScenePromptField({ scene }: { scene: SceneData }) {
  return (
    <AutoSaveField
      label="Prompt ảnh AI"
      help={
        "Tả thứ có trong ảnh (món, cách bày, góc chụp), nên viết tiếng Anh. Phong cách chung (ánh sáng, khung " +
        "dọc, không chữ) được thêm tự động, sửa ở Cài đặt › AI và nguồn tư liệu." +
        (scene.is_title ? " Để trống thì dùng dòng chữ đầu của cảnh tiêu đề." : "")
      }
      value={scene.image_prompt}
      multiline
      save={(text) => patchScene(scene, { image_prompt: text })}
    />
  );
}

/** What blocks the scene's render, one red line each, then what only warns, gathered in one box (SceneWarnings);
 * `fix` gives a reason its button, when it has one. */
export function SceneIssues({ scene, fix }: { scene: SceneData; fix?: (issue: SceneIssue) => React.ReactNode }) {
  // An api older than the page sends only the strings: they show the same way, without a field.
  const issues: SceneIssue[] = scene.issues ?? [
    ...scene.blocking.map((message) => ({ message, field: "", level: "blocking" as const })),
    ...scene.warnings.map((message) => ({ message, field: "", level: "warning" as const })),
  ];
  const warnings = issues.filter((issue) => issue.level === "warning");
  return (
    <>
      {issues
        .filter((issue) => issue.level === "blocking")
        .map((issue) => (
          <Alert
            key={issue.message}
            type="error"
            showIcon
            title={issue.message}
            action={fix?.(issue)}
            style={{ padding: "4px 10px" }}
            data-testid="scene-blocking"
          />
        ))}
      {/* Mounted with its first warning, so it starts open or folded by how many there are then. */}
      {warnings.length > 0 && <SceneWarnings issues={warnings} fix={fix} />}
    </>
  );
}

export default function SceneCard({
  scene,
  label,
  badge,
  voiceTag,
  voiceEnabled,
  expanded,
  onToggle,
  onMove,
  onDelete,
  onPreview,
  generating = false,
  editing = false,
  backdrop = false,
  backdropScene = null,
  reorder,
}: {
  scene: SceneData;
  label: string;
  /** The scene's place, drawn on its thumbnail. */
  badge?: string;
  /** Says the scene reads an uploaded MP3, shown when others read the voice service. */
  voiceTag?: boolean;
  voiceEnabled: boolean;
  /** "Video xuyên suốt": the title scene's picture is the backdrop of every scene; a content scene's own photo
   * shows only as its "Ảnh món". */
  backdrop?: boolean;
  /** The title scene, whose picture runs under a content scene of a "Video xuyên suốt". */
  backdropScene?: SceneData | null;
  /** An image job is making this scene's photo ("Tạo ảnh AI" on this card). */
  generating?: boolean;
  /** An image_edit job ("Sửa ảnh" on this card) is changing this scene's photo. */
  editing?: boolean;
  expanded: boolean;
  onToggle: () => void;
  /** "Xem từ cảnh này": the browser preview, starting at this scene. */
  onPreview?: () => void;
  onMove?: (step: -1 | 1) => void;
  onDelete?: () => void;
  /** Dragging a content scene by its handle onto another to put it there; absent in view mode and while locked. */
  reorder?: SceneReorder;
}) {
  const editor = useEditor();
  const { message } = App.useApp();
  const frozen = editor.locked || editor.readOnly;
  const patch = (body: ScenePatch) => patchScene(scene, body);
  // Over a backdrop, a content scene's photo (and how to find it) matters only for a photo layer showing it: an
  // older video's "Ảnh món", or a half-frame photo without a photo of its own.
  const ownPicture =
    !backdrop ||
    scene.is_title ||
    Boolean(photoLayer(scene.layers)) ||
    scene.layers.some((layer) => isHalf(layer) && layer.own_image === false);

  // Seconds, a clip's start and the photo keywords: short fields on one row.
  const numbers = (
    <Flex wrap gap="0 12px">
      <AutoSaveField
        label="Số giây"
        value={String(scene.seconds)}
        inputMode="decimal"
        width={90}
        save={async (text) => patch({ seconds: parseSeconds(text) })}
      />
      {scene.video && ownPicture && (
        <AutoSaveField
          label="Bắt đầu từ giây"
          value={String(scene.video.start)}
          help={clipSpeedHelp(scene.video.speed)}
          inputMode="decimal"
          width={110}
          save={async (text) => patch({ video_start: parseSeconds(text) })}
        />
      )}
      {/* The scene's "Tìm ảnh" and "Tạo ảnh AI" read these, and turning the inset on shows them. */}
      {(ownPicture || backdrop) && (
        <div style={{ flex: "1 1 200px", minWidth: 0 }}>
          <SceneKeywordsField scene={scene} />
        </div>
      )}
    </Flex>
  );
  /** Puts the cursor in one of this card's fields, by its label. */
  function focusField(label: string) {
    document
      .querySelector<HTMLElement>(`[data-scene-id="${scene.id}"] [aria-label="${label}"]`)
      ?.focus({ preventScroll: false });
  }

  /** The button beside a reason, when the card can fix it in one step: "Lặp clip", or the field to change. */
  function fixFor(issue: SceneIssue): React.ReactNode {
    if (frozen) return null;
    const button = (label: string, onClick: () => void) => (
      <Button size="small" onClick={onClick}>
        {label}
      </Button>
    );
    switch (issue.field) {
      case "video":
        return scene.video && !scene.video.loop && !scene.video.sound
          ? button("Lặp clip", () => void loop(true))
          : null;
      case "keywords":
        return button("Nhập từ khóa", () => focusField("Từ khóa tìm ảnh"));
      case "text":
        return button("Sửa chữ", () => focusField("Chữ trên màn hình"));
      case "voice":
        return voiceEnabled ? button("Sửa lời đọc", () => focusField("Lời đọc")) : null;
      case "seconds":
        return button("Sửa số giây", () => focusField("Số giây"));
      case "image":
        // "Cảnh chưa có ảnh": the file picker of the card; the photo's credit has nothing to press.
        return issue.level === "blocking" && ownPicture
          ? button("Tải ảnh lên", () =>
              document.querySelector<HTMLInputElement>(`[data-scene-id="${scene.id}"] input[type="file"]`)?.click(),
            )
          : null;
      default:
        return null;
    }
  }

  /** "Lặp clip" on or off; the saved video comes back through the editor like any field. */
  async function loop(on: boolean) {
    try {
      editor.onSaved(await patch({ video_loop: on }));
    } catch (err) {
      message.error(errorMessage(err));
    }
  }

  // The text and the narration side by side, then the numbers, what blocks or warns, and the AI prompt folded.
  const fields = (
    <Flex vertical gap={2}>
      <div className="scene-texts">
        <SceneTextField scene={scene} />
        <SceneVoiceField scene={scene} voiceEnabled={voiceEnabled} />
      </div>
      {backdrop && !scene.is_title && <InsetOverlapWarning scene={scene} />}
      {numbers}
      <Flex vertical gap={6}>
        <SceneIssues scene={scene} fix={fixFor} />
      </Flex>
      {!scene.is_title && <CardFold scene={scene} />}
      {(ownPicture || backdrop) && <AdvancedPrompt scene={scene} />}
    </Flex>
  );

  return (
    <Card
      className="scene-card"
      data-open={expanded}
      data-scene-id={scene.id}
      data-testid={scene.is_title ? "title-scene" : "scene"}
      data-drop-target={reorder?.over ? "true" : undefined}
      // The whole card takes the drop; only the handle starts a drag, so text in the fields stays selectable.
      onDragOver={
        reorder && !scene.is_title
          ? (event) => {
              event.preventDefault();
              event.dataTransfer.dropEffect = "move";
              reorder.onOver();
            }
          : undefined
      }
      onDrop={
        reorder && !scene.is_title
          ? (event) => {
              event.preventDefault();
              // The dragged scene is named in the drag itself, so the drop never depends on a re-render.
              reorder.onDrop(Number(event.dataTransfer.getData("text/plain")));
            }
          : undefined
      }
      style={{
        opacity: reorder?.dragging ? 0.5 : undefined,
        // The place it would land: a brand line on the card's top edge.
        boxShadow: reorder?.over ? `0 -3px 0 ${COLORS.primary}` : undefined,
      }}
      title={
        <Flex align="center" gap={4} style={{ minWidth: 0 }}>
          {/* The title scene cannot be dragged: the handle's room stays empty, so its row lines up with the rest. */}
          {scene.is_title && !editor.readOnly && !editor.locked && (
            <span aria-hidden style={{ padding: "4px 2px", flex: "none", visibility: "hidden" }}>
              <HolderOutlined />
            </span>
          )}
          {reorder && !scene.is_title && (
            <Tooltip title="Kéo để đổi thứ tự">
              <span
                draggable
                role="img"
                aria-label={`Kéo để đổi thứ tự ${label}`}
                data-testid="scene-drag-handle"
                className="scene-drag-handle"
                onDragStart={(event) => {
                  event.dataTransfer.effectAllowed = "move";
                  event.dataTransfer.setData("text/plain", String(scene.id));
                  reorder.onStart();
                }}
                onDragEnd={reorder.onEnd}
                style={{ cursor: "grab", color: COLORS.textSecondary, padding: "4px 2px", flex: "none" }}
              >
                <HolderOutlined />
              </span>
            </Tooltip>
          )}
          <div style={{ flex: 1, minWidth: 0 }}>
            <SceneHeader
              scene={scene}
              label={label}
              badge={badge}
              voiceTag={voiceTag}
              expanded={expanded}
              onToggle={onToggle}
            />
          </div>
        </Flex>
      }
      size="small"
      // A closed card keeps its fields mounted, so text not yet saved is never lost by closing it.
      styles={{
        header: { minHeight: 44, padding: "0 10px" },
        body: expanded ? { padding: 12 } : { display: "none" },
      }}
      extra={
        <Space size={4}>
          {!scene.is_title && (
            // Moving and deleting are rare: shown on hover, keyboard focus or while the card is open.
            <Space size={4} className="scene-row-actions">
              <Tooltip title="Lên trên">
                <Button
                  aria-label="Lên trên"
                  size="small"
                  type="text"
                  icon={<ArrowUpOutlined />}
                  disabled={frozen || !onMove}
                  onClick={() => onMove?.(-1)}
                />
              </Tooltip>
              <Tooltip title="Xuống dưới">
                <Button
                  aria-label="Xuống dưới"
                  size="small"
                  type="text"
                  icon={<ArrowDownOutlined />}
                  disabled={frozen || !onMove}
                  onClick={() => onMove?.(1)}
                />
              </Tooltip>
              {onDelete && (
                <Popconfirm
                  title="Xóa cảnh này?"
                  okText="Xóa"
                  cancelText="Huỷ"
                  okButtonProps={{ danger: true }}
                  onConfirm={onDelete}
                  disabled={frozen}
                >
                  <Button
                    aria-label="Xóa cảnh"
                    size="small"
                    type="text"
                    danger
                    icon={<DeleteOutlined />}
                    disabled={frozen}
                  />
                </Popconfirm>
              )}
            </Space>
          )}
          <SceneStatus scene={scene} />
          {onPreview && (
            <Tooltip title="Xem từ cảnh này">
              <Button
                aria-label="Xem từ cảnh này"
                size="small"
                icon={<CaretRightOutlined />}
                onClick={async () => {
                  // Inside the tap, before any wait: an iPhone then lets the preview's browser voice speak.
                  unlockSpeech();
                  // The preview shows the saved scene: the field being typed in is saved first.
                  await editor.flush();
                  onPreview();
                }}
              />
            </Tooltip>
          )}
        </Space>
      }
    >
      {backdrop && !scene.is_title ? (
        // A "Video xuyên suốt" scene, laid out as a slide video's: the preview with "Chỉnh vị trí chữ & ảnh chèn" under
        // it, the scene's own picture tools beside it (when its inset shows the scene's photo), then the fields and
        // the "Ảnh chèn" block.
        <div data-testid="scene-two-column">
          <HalfPhotoPanel scene={scene} backdrop={backdropScene} fields={fields}>
            {ownPicture && (
              <ScenePicture
                compact
                column
                scene={scene}
                voiceEnabled={voiceEnabled}
                generating={generating}
                editing={editing}
              />
            )}
          </HalfPhotoPanel>
        </div>
      ) : (
        <div className="scene-body">
          <Flex vertical gap={8} style={{ minWidth: 0 }}>
            {backdrop && scene.is_title && (
              <Typography.Text type="secondary" style={{ fontSize: 12 }} data-testid="backdrop-note">
                Ảnh hoặc video của cảnh này là nền chung, chạy suốt cả video.
              </Typography.Text>
            )}
            {ownPicture && (
              <ScenePicture scene={scene} voiceEnabled={voiceEnabled} generating={generating} editing={editing} />
            )}
          </Flex>
          {fields}
        </div>
      )}
    </Card>
  );
}

/** What the page gives a content scene's card to be dragged into another place. */
type SceneReorder = {
  /** This card is the one being dragged. */
  dragging: boolean;
  /** A dragged card is over this one: it would land here. */
  over: boolean;
  onStart: () => void;
  onOver: () => void;
  /** `movedId`: the scene dropped here. */
  onDrop: (movedId: number) => void;
  onEnd: () => void;
};

/** "Nâng cao: Prompt ảnh AI", folded: rarely changed, and long. Kept mounted while folded, like every field. */
function AdvancedPrompt({ scene }: { scene: SceneData }) {
  return (
    <Collapse
      ghost
      size="small"
      items={[
        {
          key: "prompt",
          forceRender: true,
          label: (
            <Typography.Text type="secondary" style={{ fontSize: 13 }}>
              Nâng cao: Prompt ảnh AI
            </Typography.Text>
          ),
          styles: { header: { padding: "2px 0" }, body: { padding: "4px 0 0" } },
          children: <ScenePromptField scene={scene} />,
        },
      ]}
    />
  );
}

/** The card's title row, 44 px; a click anywhere on it opens or closes the card. Closed, it sums the scene up. */
function SceneHeader({
  scene,
  label,
  badge,
  voiceTag,
  expanded,
  onToggle,
}: {
  scene: SceneData;
  label: string;
  /** The scene's place, drawn on its thumbnail: "T" for the title scene, else its number. */
  badge?: string;
  /** Says the scene reads an uploaded MP3, shown when others read the voice service. */
  voiceTag?: boolean;
  expanded: boolean;
  onToggle: () => void;
}) {
  const summary = scene.text.replaceAll("*", "").replace(/\s+/g, " ").trim();
  // A scene with nothing written on screen is told apart by what it reads.
  const spoken = scene.spoken_text.replace(/\s+/g, " ").trim();
  return (
    <Flex
      role="button"
      tabIndex={0}
      aria-expanded={expanded}
      aria-label={`${expanded ? "Thu gọn" : "Mở"} ${label}`}
      data-testid="scene-toggle"
      align="center"
      gap={10}
      style={{ cursor: "pointer", minWidth: 0, minHeight: 44 }}
      onClick={onToggle}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onToggle();
        }
      }}
    >
      <RightOutlined
        className="scene-card-arrow"
        style={{
          fontSize: 11,
          color: COLORS.textSecondary,
          transform: `rotate(${expanded ? 90 : 0}deg)`,
        }}
      />
      <span className="scene-thumb">
        {scene.preview_url && (
          // eslint-disable-next-line @next/next/no-img-element -- the api draws the preview; next/image adds nothing
          <img src={scene.preview_url} alt="" loading="lazy" />
        )}
        {badge && (
          <span className="scene-thumb__badge" aria-hidden="true">
            {badge}
          </span>
        )}
      </span>
      <Typography.Text strong style={{ flex: "none" }}>
        {label}
      </Typography.Text>
      <Typography.Text type="secondary" style={{ flex: "none", fontWeight: "normal", fontSize: 13 }}>
        {scene.seconds.toLocaleString("vi-VN", { maximumFractionDigits: 1 })}s
      </Typography.Text>
      {/* Closed, the scene's text sums it up; open, the text is in its field below. */}
      {expanded ? (
        <span style={{ flex: 1 }} />
      ) : (
        <Typography.Text
          type="secondary"
          ellipsis
          style={{ flex: 1, minWidth: 0, fontWeight: "normal", fontSize: 13 }}
          data-testid="scene-summary"
        >
          {summary || (spoken ? `Lời đọc: ${spoken}` : "(không có chữ)")}
        </Typography.Text>
      )}
      {voiceTag && (
        <Tag color="purple" style={{ flex: "none", marginInlineEnd: 0, fontWeight: "normal" }} data-testid="scene-mp3">
          MP3 tải lên
        </Tag>
      )}
    </Flex>
  );
}

/** How the scene stands, at the row's right end: in the same place on every row, whatever buttons the row has. */
function SceneStatus({ scene }: { scene: SceneData }) {
  const { blocking, warnings } = scene;
  const tone = blocking.length > 0 ? "danger" : warnings.length > 0 ? "warning" : "success";
  // Said only when something is wrong: a scene with no problem has no tag.
  if (tone === "success") return null;
  return (
    <span className={`pill pill--${tone}`} data-testid="scene-status">
      <StatusText tone={tone}>
        {blocking.length > 0 ? `${blocking.length} lỗi` : `${warnings.length} cảnh báo`}
      </StatusText>
    </span>
  );
}

type Busy = "upload" | "video" | "remove" | "find" | "link" | "ai" | "keep" | "restore";

const PEXELS: StockSource = { id: DEFAULT_SOURCE, label: "Pexels", available: true };

/**
 * The sources "Tìm ảnh" offers, in the video's topic group's order, usable ones only: asked once for every scene
 * of the page and again after half a minute.
 */
let offeredSources: { at: number; videoId: number; list: Promise<StockSource[]> } | null = null;

function stockSources(videoId: number): Promise<StockSource[]> {
  if (offeredSources === null || offeredSources.videoId !== videoId || Date.now() - offeredSources.at > 30_000) {
    offeredSources = {
      at: Date.now(),
      videoId,
      list: api<StockSource[]>(`/stock/sources?video_id=${videoId}`).then(
        (all) => {
          const offered = all.filter((item) => item.available);
          return offered.length > 0 ? offered : [PEXELS];
        },
        () => [PEXELS],
      ),
    };
  }
  return offeredSources.list;
}

/**
 * The scene's photo or clip and every way to change it. `compact` (the studio, where the phone already shows the
 * picture and trims the clip on the timeline) leaves out the large picture and its overlay, keeping "Chỉnh khung"
 * for a photo and "Xoá video" for a clip.
 */
export function ScenePicture({
  scene,
  voiceEnabled,
  generating,
  editing = false,
  compact = false,
  column = false,
}: {
  scene: SceneData;
  voiceEnabled: boolean;
  generating: boolean;
  editing?: boolean;
  compact?: boolean;
  /** With `compact` (a "Video xuyên suốt" scene beside its own preview): the tools as the 222 px column of a slide
   * video's scene, first, instead of the studio's rows. */
  column?: boolean;
}) {
  const { message, modal } = App.useApp();
  const editor = useEditor();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState<Busy | null>(null);
  const [error, setError] = useState<{ kind: Busy; message: string } | null>(null);
  const [picking, setPicking] = useState(false);
  // "Đã dùng trong nhóm" is open.
  const [reusing, setReusing] = useState(false);
  const [fromLibrary, setFromLibrary] = useState(false);
  const [placing, setPlacing] = useState(false);
  const [framing, setFraming] = useState(false);
  // "Sửa ảnh" is open.
  const [retouching, setRetouching] = useState(false);
  // "Làm mờ vùng" (a clip) is open.
  const [blurring, setBlurring] = useState(false);
  const [viewing, setViewing] = useState(false);
  // "Ảnh" or "Clip" in the frame; until the member picks, a scene with a clip shows the clip.
  const [tab, setTab] = useState<"photo" | "clip" | null>(null);
  const [dragging, setDragging] = useState(false);
  const [pasting, setPasting] = useState(false);
  const [pastedLink, setPastedLink] = useState("");
  // Where "Tìm ảnh" searches: the first usable source of the topic group's order until the member picks another
  // source from the arrow menu.
  const [findSource, setFindSource] = useState<StockSource>(PEXELS);
  const [sources, setSources] = useState<StockSource[] | null>(null);
  const picked = useRef(false);

  useEffect(() => {
    let open = true;
    void stockSources(scene.video_id).then((offered) => {
      if (!open) {
        return;
      }
      setSources(offered);
      if (!picked.current) {
        setFindSource(offered[0]);
      }
    });
    return () => {
      open = false;
    };
  }, [scene.video_id]);

  // Busy and errors are this scene's own: working on one scene never blocks the others.
  async function run(kind: Busy, action: () => Promise<VideoDetail>) {
    setBusy(kind);
    setError(null);
    try {
      editor.onSaved(await action());
    } catch (err) {
      setError({ kind, message: errorMessage(err) });
    } finally {
      setBusy(null);
    }
  }

  /** A dropped or chosen file: a photo or a clip, each checked like the api does, asking first when it swaps kinds. */
  function chosen(file: File | undefined) {
    if (input.current) {
      input.current.value = "";
    }
    if (!file) {
      return;
    }
    const photo = IMAGE_TYPES.includes(file.type);
    const clip = VIDEO_TYPES.includes(file.type);
    if (!photo && !clip) {
      message.error("Chỉ nhận ảnh JPG, PNG, WebP hoặc video MP4, MOV, WebM");
      return;
    }
    if (photo && file.size > MAX_IMAGE_BYTES) {
      message.error("Ảnh quá 15 MB, hãy chọn ảnh nhỏ hơn");
      return;
    }
    if (clip && file.size > MAX_VIDEO_BYTES) {
      message.error("Video quá 50 MB, hãy chọn video ngắn hơn hoặc nén nhỏ lại");
      return;
    }
    const send = () =>
      photo
        ? run("upload", () => upload<VideoDetail>(`/scenes/${scene.id}/image`, file))
        : run("video", () => upload<VideoDetail>(`/scenes/${scene.id}/video`, file));
    const swaps = photo ? scene.video !== null : scene.has_image;
    if (!swaps) {
      void send();
      return;
    }
    modal.confirm({
      title: photo ? "Ảnh sẽ thay video của cảnh này?" : "Video sẽ thay ảnh của cảnh này?",
      okText: "Đổi",
      cancelText: "Huỷ",
      onOk: () => void send(),
    });
  }

  /**
   * A link pasted or dragged from another tab: a data: photo is uploaded, any other link (a photo, a video file, a
   * TikTok video) the api fetches.
   */
  async function fromLink(text: string) {
    const link = unwrapLink(text.trim());
    if (/^data:image\//i.test(link)) {
      chosen(await fileFromDataUrl(link));
      return;
    }
    const send = () =>
      run("link", async () => {
        // A photo from a stock site (Shutterstock, Getty…) is kept, with a note that it is a licensed preview.
        const video = await api<VideoDetail & { notice?: string }>(`/scenes/${scene.id}/media-from-url`, "POST", {
          url: link,
        });
        if (video.notice) {
          void message.warning(video.notice, 10);
        }
        return video;
      });
    const clip = looksLikeClipLink(link);
    if (clip ? !scene.has_image : scene.video === null) {
      void send();
      return;
    }
    modal.confirm({
      title: clip ? "Video sẽ thay ảnh của cảnh này?" : "Ảnh sẽ thay video của cảnh này?",
      okText: "Đổi",
      cancelText: "Huỷ",
      onOk: () => void send(),
    });
  }

  /** What was pasted: a copied photo, or a photo's link. False when it was neither. */
  function fromPaste(data: DataTransfer): boolean {
    const file = Array.from(data.files).find((item) => item.type.startsWith("image/"));
    if (file) {
      chosen(file);
      return true;
    }
    const text = data.getData("text/plain").trim();
    if (looksLikeLink(text)) {
      void fromLink(text);
      return true;
    }
    return false;
  }

  /** "Tìm trên Google" / "Tìm trên TikTok": the keyword being typed is saved first, then the site opens in a tab. */
  async function search(url: (keyword: string) => string, keyword: string) {
    await editor.flush();
    if (url === googleImagesUrl) {
      // With the Chrome extension, "Gửi ảnh vào Reels Studio" on an image's menu now sends to this scene.
      setGoogleTarget(scene.id, `${scene.is_title ? "Cảnh tiêu đề" : "Cảnh"} “${keyword}”`);
    }
    window.open(url(keyword), "_blank", "noopener");
  }

  /** "Dán ảnh/link": the clipboard read directly when the browser allows it, otherwise a box to paste into. */
  async function pasteFromClipboard() {
    try {
      for (const item of await navigator.clipboard.read()) {
        const type = item.types.find((name) => IMAGE_TYPES.includes(name));
        if (type) {
          const blob = await item.getType(type);
          chosen(new File([blob], `anh-dan.${type.split("/")[1].replace("jpeg", "jpg")}`, { type }));
          return;
        }
        if (item.types.includes("text/plain")) {
          const text = (await (await item.getType("text/plain")).text()).trim();
          if (looksLikeLink(text)) {
            void fromLink(text);
            return;
          }
        }
      }
    } catch {
      // No clipboard permission, or a browser without clipboard.read: the box below takes the paste.
    }
    setPastedLink("");
    setPasting(true);
  }

  // "Gửi ảnh vào Reels Studio" from Google Ảnh (the Chrome extension) arrives like a pasted link.
  useSentImage(scene.id, (url) => void fromLink(url));

  /** "Tạo ảnh AI" for this scene; `provider` when picked from the arrow, the team's default otherwise. */
  function generate(provider?: "cloudflare" | "gemini") {
    return run("ai", async () => {
      // The job reads the saved prompt: the one being typed is saved first.
      await editor.flush();
      return api<VideoDetail>(`/scenes/${scene.id}/image-ai${provider ? `?provider=${provider}` : ""}`, "POST");
    });
  }

  const hasPicture = scene.has_image || scene.video !== null;
  const shown = tab === "clip" && !scene.video ? "photo" : (tab ?? (scene.video ? "clip" : "photo"));
  const reason = scene.text_problem && hasPicture ? scene.text_problem : null;
  const off = editor.locked || editor.readOnly || busy !== null;
  const which = scene.is_title ? "cảnh tiêu đề" : "cảnh";
  const canPlace = !!scene.preview_url && !reason && !!scene.textbox_url && !!scene.frame_url;
  const uploading = busy === "upload" || busy === "video" || busy === "link";
  // Google is searched in either language; TikTok's Vietnamese videos are found by the Vietnamese keywords.
  const googleKeywords = [...new Set([...scene.keywords, ...scene.keywords_en])];
  const tiktokKeywords = scene.keywords.length ? scene.keywords : scene.keywords_en;
  const replaceQuestion = scene.video
    ? "Ảnh AI sẽ thay video của cảnh này?"
    : scene.image_ai
      ? "Tạo ảnh AI mới thay ảnh hiện tại?"
      : "Ảnh AI sẽ thay ảnh hiện tại của cảnh này?";

  // The ways to put a picture in, built once: in the studio under its picture as before, on the card in a column of
  // their own beside the frame, always shown, in three groups (Lấy ảnh, Tìm ảnh, Tạo mới).
  const dropzone = (
    <Flex
      align="center"
      gap={8}
      role="button"
      title="Kéo thả, dán hoặc bấm để tải ảnh/video lên"
      tabIndex={off ? -1 : 0}
      aria-disabled={off}
      data-testid="scene-dropzone"
      onClick={() => !off && input.current?.click()}
      onKeyDown={(event) => {
        if (!off && (event.key === "Enter" || event.key === " ")) {
          event.preventDefault();
          input.current?.click();
        }
      }}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(!off);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        if (off) {
          return;
        }
        const file = event.dataTransfer.files[0];
        if (file) {
          chosen(file);
          return;
        }
        // A photo dragged from another tab (Google Ảnh, a shop) arrives as its address, not as a file.
        const link = linkFromTransfer(event.dataTransfer);
        if (link) {
          void fromLink(link);
        } else {
          message.error("Không nhận ra ảnh vừa thả: hãy kéo chính tấm ảnh, hoặc sao chép ảnh rồi dán");
        }
      }}
      style={{
        // Room for "Tải lên" in full; in the studio the small buttons wrap below on a narrow column.
        flex: compact ? "1 0 96px" : undefined,
        minWidth: 0,
        height: 36,
        padding: compact ? "0 14px" : "0 10px",
        boxSizing: "border-box",
        borderRadius: 8,
        border: `1px dashed ${dragging ? COLORS.primary : COLORS.border}`,
        background: dragging ? COLORS.primaryBg : compact ? COLORS.muted : "#fff",
        cursor: off ? "not-allowed" : "pointer",
        opacity: off && !uploading ? 0.6 : 1,
      }}
    >
      {uploading ? <Spin size="small" /> : <InboxOutlined style={{ fontSize: 14, color: COLORS.primary }} />}
      <Typography.Text ellipsis style={{ fontSize: 13 }}>
        {uploading ? "Đang tải lên…" : "Tải lên"}
      </Typography.Text>
    </Flex>
  );
  const paste = (
    <Tooltip title="Dán ảnh, link ảnh, link video hoặc link TikTok đã sao chép">
      <Button
        aria-label="Dán ảnh/link"
        icon={<SnippetsOutlined />}
        disabled={off}
        onClick={() => void pasteFromClipboard()}
      >
        {compact ? null : "Dán link"}
      </Button>
    </Tooltip>
  );
  const google = (
    <SiteSearch
      label="Tìm trên Google"
      text={compact ? undefined : "Google"}
      icon={<GoogleOutlined />}
      tip="Tìm trên Google: mở Google Ảnh (ảnh dọc) với từ khóa bạn chọn; sao chép ảnh ưng ý rồi quay lại dán vào đây (có tiện ích Chrome của nhóm thì chuột phải vào ảnh, chọn “Gửi ảnh vào Reels Studio”)"
      keywords={googleKeywords}
      disabled={off}
      onSearch={(keyword) => void search(googleImagesUrl, keyword)}
    />
  );
  const tiktok = (
    <SiteSearch
      label="Tìm trên TikTok"
      text={compact ? undefined : "TikTok"}
      icon={<TikTokOutlined />}
      tip="Tìm trên TikTok: mở video TikTok với từ khóa bạn chọn; sao chép link video ưng ý rồi quay lại dán vào đây"
      keywords={tiktokKeywords}
      disabled={off}
      onSearch={(keyword) => void search(tiktokSearchUrl, keyword)}
    />
  );
  // The three places a picture is picked from, under one button so the column stays short.
  const library = (
    <Dropdown
      trigger={["click"]}
      disabled={off}
      menu={{
        items: [
          { key: "stock", icon: <PictureOutlined />, label: "Kho ảnh/video miễn phí" },
          { key: "group", icon: <HistoryOutlined />, label: "Đã dùng trong nhóm" },
          { key: "library", icon: <FolderOpenOutlined />, label: "Kho tư liệu" },
        ],
        onClick: ({ key }) => {
          if (key === "stock") {
            const openPicker = async () => {
              // The grid starts from the keywords on screen, so their save goes first.
              await editor.flush();
              setPicking(true);
            };
            if (scene.video !== null) {
              modal.confirm({
                title: "Ảnh hoặc video chọn được sẽ thay video của cảnh này?",
                okText: "Chọn",
                cancelText: "Huỷ",
                onOk: () => void openPicker(),
              });
            } else {
              void openPicker();
            }
          } else if (key === "group") {
            // The list is ranked by the keywords on screen, so their save goes first.
            void editor.flush().then(() => setReusing(true));
          } else {
            setFromLibrary(true);
          }
        },
      }}
    >
      <Button className="scene-action" icon={<PictureOutlined />} disabled={off} block>
        Chọn từ kho <DownOutlined style={{ fontSize: 10, marginInlineStart: "auto" }} />
      </Button>
    </Dropdown>
  );
  const find = (
    <Space.Compact block>
      <Switching
        show={scene.video !== null}
        title="Ảnh tìm được sẽ thay video của cảnh này?"
        disabled={off}
        onConfirm={() =>
          run("find", async () => {
            // The api searches the saved keywords: the one being typed is saved first.
            await editor.flush();
            return api<VideoDetail>(`/scenes/${scene.id}/find-image?source=${findSource.id}`, "POST");
          })
        }
      >
        {/* The api walks on from the photo in use, so a scene that has one gets a different one. On the card the
          button shows the source alone, under "Tìm ảnh"; its name keeps the whole action. */}
        <Button
          className="scene-action"
          aria-label={`Tìm ảnh (${findSource.label})`}
          icon={<SearchOutlined />}
          loading={busy === "find"}
          disabled={off}
          style={{ flex: 1 }}
        >
          {compact ? `Tìm ảnh (${findSource.label})` : findSource.label}
        </Button>
      </Switching>
      <Dropdown
        trigger={["click"]}
        disabled={off}
        menu={{
          selectable: true,
          selectedKeys: [findSource.id],
          items: (sources ?? [findSource]).map((item) => ({ key: item.id, label: item.label })),
          onClick: ({ key }) => {
            picked.current = true;
            setFindSource(sources?.find((item) => item.id === key) ?? findSource);
          },
        }}
      >
        <Button aria-label="Đổi nguồn ảnh" icon={<DownOutlined />} disabled={off} />
      </Dropdown>
    </Space.Compact>
  );
  // A job, like the bar's "Tạo ảnh AI cho cảnh thiếu", but for this scene only and replacing what it has.
  const ai = (
    <Space.Compact block>
      <Switching show={hasPicture} title={replaceQuestion} disabled={off} onConfirm={() => void generate()}>
        <Button
          className="scene-action"
          icon={<RobotOutlined />}
          loading={generating || busy === "ai"}
          disabled={off}
          style={{ flex: 1 }}
        >
          {generating ? "Đang tạo ảnh AI…" : scene.image_ai ? "Tạo lại ảnh AI" : "Tạo ảnh AI"}
        </Button>
      </Switching>
      <ImageProviderMenu
        disabled={off}
        onPick={(provider) => {
          if (!hasPicture) {
            void generate(provider);
            return;
          }
          modal.confirm({
            title: replaceQuestion,
            okText: "Đổi",
            cancelText: "Huỷ",
            onOk: () => void generate(provider),
          });
        }}
      />
    </Space.Compact>
  );
  const tools = editor.readOnly ? null : compact && !column ? (
    <>
      {/* Upload, paste and Google on one row: the studio's picture column is narrow, and these are the quick ones. */}
      <Flex gap={6} wrap>
        {dropzone}
        {paste}
        {google}
        {tiktok}
      </Flex>
      {library}
      {find}
      {ai}
    </>
  ) : (
    <div className="scene-media__tools" data-testid="scene-media-tools">
      <span className="group-label">Lấy ảnh</span>
      {dropzone}
      {paste}
      <div className="full">{library}</div>
      <span className="group-label">Tìm ảnh</span>
      <div className="full">{find}</div>
      {google}
      {tiktok}
      <span className="group-label">Tạo mới</span>
      <div className="full ai">{ai}</div>
    </div>
  );

  return (
    <Flex
      vertical
      gap={8}
      onPaste={(event) => {
        // A paste into a text field stays text; elsewhere in this scene's picture column it may be a photo.
        const target = event.target as HTMLElement;
        if (off || target.closest("input, textarea, [contenteditable=true]")) {
          return;
        }
        if (fromPaste(event.clipboardData)) {
          event.preventDefault();
        }
      }}
    >
      {compact && column && tools}
      {compact && !editor.readOnly && hasPicture && (
        <Flex gap={6} wrap>
          {!scene.video && (
            <Button size="small" icon={<ScissorOutlined />} disabled={off} onClick={() => setFraming(true)}>
              Chỉnh khung
            </Button>
          )}
          {!scene.video && (
            <Button size="small" icon={<HighlightOutlined />} disabled={off} onClick={() => setRetouching(true)}>
              Sửa ảnh
            </Button>
          )}
          {scene.video && (
            <Button size="small" icon={<EyeInvisibleOutlined />} disabled={off} onClick={() => setBlurring(true)}>
              Làm mờ vùng
            </Button>
          )}
          {scene.video && (
            <Popconfirm
              title="Xoá video của cảnh này?"
              okText="Xoá"
              cancelText="Huỷ"
              okButtonProps={{ danger: true }}
              disabled={off}
              onConfirm={() => run("remove", () => api<VideoDetail>(`/scenes/${scene.id}/video`, "DELETE"))}
            >
              <Button
                size="small"
                danger
                aria-label="Xoá video"
                icon={<DeleteOutlined />}
                loading={busy === "remove"}
                disabled={off}
              >
                Xoá video
              </Button>
            </Popconfirm>
          )}
        </Flex>
      )}
      {!compact && (
        // The 182 × 324 frame and, beside it, the column of tools, always shown while editing.
        <div className="scene-media">
          <Flex vertical gap={6} style={{ flex: "none", width: 182 }}>
            {scene.video && (
              // A scene with a clip shows either the drawn preview or the clip itself, in the same frame.
              <Segmented
                size="small"
                block
                aria-label={`Khung của ${which}`}
                value={shown}
                onChange={(value) => setTab(value as "photo" | "clip")}
                options={[
                  { value: "photo", label: "Ảnh" },
                  { value: "clip", label: "Clip" },
                ]}
              />
            )}
            <div className="scene-media__image">
              {scene.video && (
                // The clip as uploaded, without sound (the render never uses its sound either); it plays while hovered.
                <video
                  ref={silentVideo}
                  src={scene.video.url}
                  muted
                  loop
                  playsInline
                  preload="metadata"
                  aria-label={`Video của ${which}`}
                  data-testid="scene-video"
                  onMouseEnter={(event) => void event.currentTarget.play().catch(() => undefined)}
                  onMouseLeave={(event) => event.currentTarget.pause()}
                  style={{ display: shown === "clip" ? "block" : "none", background: "#000" }}
                />
              )}
              {/* The drawn preview stays in the page while the clip shows, hidden, so it is still current. */}
              {scene.preview_url && !reason ? (
                // A plain <img>: the preview is drawn by the api with the renderer's own code.
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={scene.preview_url}
                  alt={`Xem trước ${which}`}
                  style={{ display: shown === "clip" ? "none" : "block" }}
                  data-testid="scene-preview"
                />
              ) : (
                <Flex
                  align="flex-end"
                  justify="center"
                  data-testid="scene-no-preview"
                  style={{
                    display: shown === "clip" ? "none" : undefined,
                    width: "100%",
                    height: "100%",
                    padding: 10,
                    textAlign: "center",
                    boxSizing: "border-box",
                    borderRadius: 10,
                    background: hasPicture ? "#FFF7E6" : "#FFF1F0",
                    border: `1px solid ${hasPicture ? "#FFD591" : "#FFA39E"}`,
                  }}
                >
                  <Typography.Text type="danger" style={{ fontSize: 12 }}>
                    {reason ?? scene.image_error ?? "Chưa có ảnh"}
                  </Typography.Text>
                </Flex>
              )}
              {/* Inside the picture, down its right edge, shown while it is pointed at (or tapped, or a button in it
                has the keyboard): Xem, Cắt, Sửa, Di chuyển. In view mode only "Xem". */}
              {hasPicture && (
                <div className="scene-media__quick" data-testid="scene-media-actions">
                  <Tooltip title="Xem" placement="left">
                    <Button aria-label="Xem" icon={<EyeOutlined />} onClick={() => setViewing(true)} />
                  </Tooltip>
                  {!editor.readOnly && (
                    <>
                      <Tooltip title={scene.video ? "Cắt video" : "Chỉnh khung"} placement="left">
                        <Button
                          aria-label={scene.video ? "Cắt video" : "Chỉnh khung"}
                          icon={<ScissorOutlined />}
                          disabled={off}
                          onClick={async () => {
                            // The trim starts from the saved seconds and start: the one being typed is saved first.
                            await editor.flush();
                            setFraming(true);
                          }}
                        />
                      </Tooltip>
                      {scene.video ? (
                        <Tooltip title="Làm mờ vùng" placement="left">
                          <Button
                            aria-label="Làm mờ vùng"
                            icon={<EyeInvisibleOutlined />}
                            disabled={off}
                            onClick={() => setBlurring(true)}
                          />
                        </Tooltip>
                      ) : (
                        <Tooltip title="Sửa ảnh" placement="left">
                          <Button
                            aria-label="Sửa ảnh"
                            icon={<HighlightOutlined />}
                            disabled={off}
                            onClick={() => setRetouching(true)}
                          />
                        </Tooltip>
                      )}
                      {canPlace && (
                        <Tooltip title={scene.text_position ? "Vị trí chữ (riêng)" : "Vị trí chữ"} placement="left">
                          <Button
                            aria-label={scene.text_position ? "Vị trí chữ (riêng)" : "Vị trí chữ"}
                            icon={<DragOutlined />}
                            disabled={off}
                            onClick={async () => {
                              // The box is drawn from the saved text: the text being typed is saved first.
                              await editor.flush();
                              setPlacing(true);
                            }}
                          />
                        </Tooltip>
                      )}
                      {scene.video && (
                        <Popconfirm
                          title="Xoá video của cảnh này?"
                          okText="Xoá"
                          cancelText="Huỷ"
                          okButtonProps={{ danger: true }}
                          disabled={off}
                          onConfirm={() => run("remove", () => api<VideoDetail>(`/scenes/${scene.id}/video`, "DELETE"))}
                        >
                          <Button
                            danger
                            aria-label="Xoá video"
                            icon={<CloseOutlined />}
                            loading={busy === "remove"}
                            disabled={off}
                          />
                        </Popconfirm>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          </Flex>
          {tools}
        </div>
      )}
      {scene.motion && (
        // A "Cảnh động" an assistant wrote through the MCP connection; changed there, replaced like any clip here.
        <StatusText tone={scene.motion.pending ? "active" : "done"}>
          {scene.motion.pending ? "Đang dựng cảnh động" : `Cảnh động, ${scene.motion.seconds} giây`}
        </StatusText>
      )}
      {scene.video?.loop && (
        <Flex wrap align="center" gap={4} data-testid="clip-looped">
          <StatusText tone="done">Clip lặp lại</StatusText>
          {!editor.readOnly && (
            <Button
              size="small"
              type="link"
              disabled={off}
              onClick={() => run("keep", () => api<VideoDetail>(`/scenes/${scene.id}`, "PATCH", { video_loop: false }))}
            >
              Bỏ lặp
            </Button>
          )}
        </Flex>
      )}
      {(scene.video?.blur.length ?? 0) > 0 && (
        <StatusText tone="done" data-testid="clip-blurred">
          Làm mờ {scene.video!.blur.length} vùng trên video
        </StatusText>
      )}
      {editing && (
        <StatusText tone="active" data-testid="image-editing">
          Đang sửa ảnh…
        </StatusText>
      )}
      {scene.image_edited && !editing && (
        // "Sửa ảnh" changed this photo; the one from before the first edit is kept on the server.
        <Flex wrap align="center" gap={4} data-testid="image-edited">
          <StatusText tone="done">Ảnh đã sửa</StatusText>
          {!editor.readOnly && (
            <Popconfirm
              title="Bỏ các lần sửa và dùng lại ảnh gốc?"
              okText="Khôi phục"
              cancelText="Huỷ"
              disabled={off}
              onConfirm={() => run("restore", () => api<VideoDetail>(`/scenes/${scene.id}/image-original`, "POST"))}
            >
              <Button size="small" type="link" icon={<UndoOutlined />} loading={busy === "restore"} disabled={off}>
                Khôi phục ảnh gốc
              </Button>
            </Popconfirm>
          )}
        </Flex>
      )}
      {!editor.readOnly && <PhotoFrameField scene={scene} disabled={off} />}
      <TitleMotionField scene={scene} disabled={off} />
      {scene.image_credit && (
        // A stock photo whose licence asks for credit (Wikimedia CC BY/BY-SA): the post must carry the line.
        <Flex wrap align="center" gap={4} data-testid="image-credit">
          <StatusText tone="warning">Cần ghi nguồn khi đăng</StatusText>
          <Typography.Text type="secondary" copyable={{ text: scene.image_credit.line }} style={{ fontSize: 12 }}>
            {scene.image_credit.line}
          </Typography.Text>
          {scene.image_credit.page && (
            <Typography.Link href={scene.image_credit.page} target="_blank" rel="noreferrer" style={{ fontSize: 12 }}>
              Trang ảnh
            </Typography.Link>
          )}
        </Flex>
      )}
      <input
        ref={input}
        type="file"
        accept={[...IMAGE_TYPES, ...VIDEO_TYPES].join(",")}
        hidden
        aria-label={`Tải ảnh/video lên cho ${which}`}
        onChange={(event) => chosen(event.target.files?.[0])}
      />
      {compact && !column && tools}
      {error && (
        <Typography.Text type="danger" data-testid="image-error">
          {error.message}
        </Typography.Text>
      )}
      {error?.kind === "find" && scene.keywords.length === 0 && scene.keywords_en.length === 0 && (
        <Typography.Text type="secondary" data-testid="keywords-hint">
          Nhập từ khóa ở ô “Từ khóa tìm ảnh” của cảnh này rồi bấm lại.
        </Typography.Text>
      )}
      {pasting && (
        <Modal
          open
          centered
          title={`Dán ảnh hoặc video cho ${which}`}
          okText="Lấy về"
          cancelText="Huỷ"
          okButtonProps={{ disabled: !looksLikeLink(pastedLink.trim()) }}
          onCancel={() => setPasting(false)}
          onOk={() => {
            setPasting(false);
            void fromLink(pastedLink);
          }}
        >
          <Typography.Paragraph type="secondary">
            Nhấn Cmd/Ctrl+V để dán ảnh đã sao chép (chuột phải vào ảnh, chọn “Sao chép hình ảnh”), hoặc dán link ảnh,
            link video (MP4, MOV, WebM) hay link video TikTok. Video dài hơn 60 giây chỉ lấy 60 giây đầu.
          </Typography.Paragraph>
          <Input
            autoFocus
            aria-label="Link ảnh hoặc video"
            placeholder="https://… (link ảnh, link video hoặc link TikTok)"
            value={pastedLink}
            onChange={(event) => setPastedLink(event.target.value)}
            onPaste={(event) => {
              const file = Array.from(event.clipboardData.files).find((item) => item.type.startsWith("image/"));
              if (file) {
                event.preventDefault();
                setPasting(false);
                chosen(file);
              }
            }}
          />
        </Modal>
      )}
      {viewing && <SceneViewer scene={scene} onClose={() => setViewing(false)} />}
      {placing && <TextPositionModal scene={scene} onClose={() => setPlacing(false)} onSaved={editor.onSaved} />}
      {framing && <MediaEditor scene={scene} voiceEnabled={voiceEnabled} onClose={() => setFraming(false)} />}
      {retouching && <ImageEditModal scene={scene} onClose={() => setRetouching(false)} />}
      {blurring && <ClipBlurModal scene={scene} onClose={() => setBlurring(false)} />}
      {picking && (
        <StockPicker
          sceneId={scene.id}
          videoId={scene.video_id}
          keywords={scene.keywords}
          keywordsEn={scene.keywords_en}
          onClose={() => setPicking(false)}
        />
      )}
      {reusing && <GroupMediaPicker sceneId={scene.id} hasPicture={hasPicture} onClose={() => setReusing(false)} />}
      {fromLibrary && (
        <MediaLibraryPicker
          sceneId={scene.id}
          videoId={scene.video_id}
          hasPicture={hasPicture}
          onClose={() => setFromLibrary(false)}
        />
      )}
    </Flex>
  );
}

/**
 * "Tìm trên Google" / "Tìm trên TikTok": with one keyword the site opens on it; with several the member picks which,
 * since the first one is not always the one that finds the right picture.
 */
function SiteSearch({
  label,
  text,
  icon,
  tip,
  keywords,
  disabled,
  onSearch,
}: {
  /** The button's name, kept in full when it shows `text` instead. */
  label: string;
  /** A short word beside the icon (the scene card's tool column); the studio shows the icon alone. */
  text?: string;
  icon: React.ReactNode;
  tip: string;
  keywords: string[];
  disabled: boolean;
  onSearch: (keyword: string) => void;
}) {
  const button = (
    <Button
      aria-label={label}
      icon={icon}
      disabled={disabled}
      onClick={keywords.length > 1 ? undefined : () => onSearch(keywords[0] ?? "")}
    >
      {text}
    </Button>
  );
  if (keywords.length <= 1) {
    return <Tooltip title={tip}>{button}</Tooltip>;
  }
  return (
    <Tooltip title={tip}>
      <Dropdown
        trigger={["click"]}
        disabled={disabled}
        menu={{
          items: [
            { key: "head", type: "group", label: `${label} với từ khóa:` },
            ...keywords.map((keyword) => ({ key: keyword, label: keyword })),
          ],
          onClick: ({ key }) => onSearch(key),
        }}
      >
        {button}
      </Dropdown>
    </Tooltip>
  );
}

/** A photo and a clip replace each other, so switching from one to the other asks first; otherwise a plain click. */
function Switching({
  show,
  title,
  disabled,
  onConfirm,
  children,
}: {
  show: boolean;
  title: string;
  disabled: boolean;
  onConfirm: () => void;
  children: React.ReactElement<{ onClick?: () => void }>;
}) {
  if (!show) {
    return cloneElement(children, { onClick: disabled ? undefined : onConfirm });
  }
  return (
    <Popconfirm title={title} okText="Đổi" cancelText="Huỷ" disabled={disabled} onConfirm={onConfirm}>
      {children}
    </Popconfirm>
  );
}

export const CONNECTION_MESSAGE = "Không kết nối được máy chủ, thử lại sau";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

export type Me = {
  id: number;
  email: string;
  name: string;
  initial: string;
  /** The member's picture (api `avatars.url`); null shows the initial. */
  avatar_url: string | null;
  must_change_password: boolean;
  /** The director makes and runs departments; `department_id` is the one the member works in (/muse). */
  is_director: boolean;
  department_id: number | null;
  /** "Có gì mới": when the newest change they were shown was merged (components/WhatsNew). */
  changelog_seen_at: string | null;
};

/** A department as /muse shows it (api routes_departments `_overview`): a member's card is their Pages and counts. */
export type DepartmentPage = {
  id: number;
  name: string;
  picture_url: string | null;
  active: boolean;
  token: "ok" | "error" | "unchecked";
  token_error: string | null;
  checked_at: string | null;
  followers: number | null;
};
export type DepartmentConnection = {
  id: number;
  app: string;
  label: string;
  expires_at: string;
  last_used_at: string | null;
};
export type DepartmentMember = {
  id: number;
  name: string;
  email: string;
  initial: string;
  avatar_url: string | null;
  is_active: boolean;
  pages: DepartmentPage[];
  tasks: { pending: number; doing: number; done: number };
  /** Of the videos they made in the last 30 days, how many Muse made; `percent` is null with none. */
  muse_use: { videos: number; muse: number; percent: number | null };
  connections: DepartmentConnection[];
  videos: { made: number; rendered: number; scheduled: number; published: number };
};
/** One row of a department's Page map (api departments `page_map`). */
export type DepartmentPageRow = {
  id: number;
  name: string;
  picture_url: string | null;
  active: boolean;
  owner: { id: number; name: string } | null;
  group: string | null;
  token: "ok" | "error" | "unchecked";
  token_error: string | null;
  followers: number | null;
  queue: number;
  slots: number;
  posted_today: number;
  scheduled_today: number;
  use_percent: number | null;
};
export type MuseTaskKind = "make_videos" | "fill_footage" | "fix_video" | "custom";
export type MuseTaskStatus = "pending" | "doing" | "done" | "cancelled";
/** A job the director gave a member of a department (api muse_tasks `payload`). */
export type MuseTask = {
  id: number;
  assignee: { id: number; name: string };
  kind: MuseTaskKind;
  kind_label: string;
  body: string;
  count: number | null;
  fanpage: { id: number; name: string } | null;
  video_id: number | null;
  status: MuseTaskStatus;
  result: string;
  created_at: string;
  started_at: string | null;
  done_at: string | null;
};
/** The director's box on the chart; the Pages, assistant connections and totals only come to the director. */
export type DepartmentDirector = {
  id: number;
  name: string;
  email: string;
  initial: string;
  avatar_url: string | null;
  /** The picture of their own Muse assistant (the "Trợ lý riêng" box). */
  assistant_avatar_url?: string | null;
  pages?: number;
  connections?: DepartmentConnection[];
};
export type DepartmentTotals = {
  members: number;
  connected: number;
  pages_given: number;
  pages_all: number;
  published_7d: number;
};
export type Department = {
  id: number;
  name: string;
  page_limit: number;
  seats: number;
  members: DepartmentMember[];
  director: DepartmentDirector | null;
  /** The director's own Pages not given to anyone, and the numbers over the department: director only. */
  director_pages?: DepartmentPage[];
  totals?: DepartmentTotals;
};
export type Departments = { is_director: boolean; departments: Department[] };
/** What the director reads before a Page changes hands (GET .../pages/{id}/handover). */
export type PageHandover = {
  page: string;
  from: string | null;
  to: string;
  /** Open Facebook posts of the Page, and videos waiting in its queue: both stay as they are. */
  scheduled: number;
  queued: number;
  /** The old owner's own accounts on the Page, cleared by the move. */
  cleared: string[];
  /** Videos and articles on or waiting for the Page whose Shopee products are not the new owner's stock. */
  affected_total: number;
  affected: { kind: "video" | "article"; id: number; title: string; products: string[] }[];
};

export type UserRow = {
  id: number;
  email: string;
  name: string;
  initial: string;
  avatar_url: string | null;
  is_active: boolean;
  last_login_at: string | null;
  active_sessions: number;
  is_me: boolean;
  /** What was last done to the member on this page, by whom and when (api routes_users `_action`). */
  last_action: { action: "disable" | "enable" | "temp_password"; by: string | null; at: string } | null;
};

export type VideoStatus =
  | "draft"
  | "queued"
  | "writing"
  | "imaging"
  | "editing"
  | "finding"
  | "voicing"
  | "rendering"
  | "publishing"
  | "unpublishing"
  | "checking"
  | "done"
  | "failed";

/** Where a video is made for: a Facebook reel (Shopee links), or TikTok (posted by hand, TikTok Shop's cart). */
export type VideoPlatform = "facebook" | "tiktok";

export type ReviewStatus = "pending_review" | "approved" | "rejected";

/** One thing the review lists: `blocker` stops an approval, `warn` asks the member to acknowledge it. */
export type ReviewItem = {
  code: string;
  level: "warn" | "blocker";
  message: string;
  scene_id?: number;
  /** The beat of the script it belongs to (a row on "Kịch bản theo nhịp"). */
  beat?: string;
};

/** "Chiến lược nội dung" (api strategy.py): what the video is about; written by Muse, edited on the page. */
export type VideoStrategy = { content_type: string; audience: string; pain_point: string; promise: string };

/** One beat of the script: its seconds, its text, the scenes that show it. */
export type VideoBeat = {
  id: string;
  type: string;
  start: number;
  end: number;
  text: string;
  scene_ids: number[];
  alt_hooks?: string[];
  items?: string[];
  affiliate_product_id?: number | null;
};

export type StrategyCatalog = {
  content_types: { code: string; name: string; beats: string[] }[];
  beat_types: { code: string; name: string }[];
};

export type VideoReview = {
  /** False while the review gate is switched off: the page shows no review card. */
  enabled: boolean;
  status: ReviewStatus;
  approved_at: string | null;
  /** web | muse_chat | auto | telegram | legacy */
  approved_via: string | null;
  approved_by: string | null;
  /** The approval holds for the MP4 it was given for: false once a render or a script change has outdated it. */
  can_post: boolean;
  qc: { passed: boolean; items: ReviewItem[] };
};

export type VideoRow = {
  id: number;
  topic: string;
  title: string;
  /** Its own name in the app ("… (bản 2)" after "Nhân bản y hệt"), shown before the title; never on the video. */
  name: string | null;
  /** A "Nhân bản xáo cảnh" copy whose title scene still says its source's: the app asks for a new title. */
  title_review: boolean;
  platform: VideoPlatform;
  /** The video a TikTok version was made from; the list shows the version on that video's card. */
  variant_of_id: number | null;
  /** A TikTok post of it was recorded ("Đã đăng tay"). */
  tiktok_posted: boolean;
  /** Every platform the video is out on (Facebook from its live posts), in the app's order. */
  posted_on: ("facebook" | "tiktok" | "youtube" | "instagram")[];
  /** The link of each platform's newest post, for the icon to open it; a platform without a link is left out. */
  posted_links?: Partial<Record<"facebook" | "tiktok" | "youtube" | "instagram", string>>;
  /** What an icon must not hide: "draft" while the video is on TikTok only as drafts in its owner's inbox. */
  posted_states?: Partial<Record<"facebook" | "tiktok" | "youtube" | "instagram", "draft">>;
  /** A TikTok version was made from it; a Facebook clone ("Nhân bản", a version for another Page) was made from it. */
  has_tiktok_version: boolean;
  cloned: boolean;
  created_by: string;
  created_by_id: number;
  created_at: string;
  status: VideoStatus;
  /** For a person; a video with its MP4 is named by its posting ("Chờ đăng", "Đã hẹn giờ", "Đã đăng"). */
  status_label: string;
  /** Where a video with its MP4 stands on posting (api videos.post_stage); null until it has one. */
  post_stage: "ready" | "scheduled" | "posted" | null;
  mp4_outdated: boolean;
  rerender_failed: boolean;
  /** "Giữ media": the worker never deletes this video's media files (api media_cleanup.py). */
  keep_media: boolean;
  /** When the worker deleted its photos, clips and narration (the MP4s and thumbnail stay); null if it has not. */
  media_cleaned_at: string | null;
  /** The review gate (api review.py): nothing is scheduled or posted until a member approves the MP4. */
  review_status: ReviewStatus;
  /** "Chờ duyệt", "Đã duyệt", "Đã bỏ"; "" while the video has no MP4 to review. */
  review_label: string;
  thumbnail_url: string | null;
  knowledge_topic: string | null;
  /** The 30-day plan day of the idea it was made from. */
  plan_day: number | null;
  suggested_post_at: string | null;
  queue: { id: number; fanpage: string; error: string | null } | null;
  /** Its Facebook posts in one line; null when none is out or set for later. */
  post: VideoRowPost | null;
  /** How its script came (api videos.made_via): the team's AI, "Tự viết", "Từ video mẫu", "Nhân bản" or a member's
   * own Claude through MCP. */
  made_via: VideoMadeVia;
  /** The assistant that wrote it through MCP (ChatGPT, Claude, Claude Code, Muse); "" when unknown or not via MCP. */
  assistant_app: string;
  mode: VideoRowMode;
  /** The products attached to it; 0 on a video's own page, where they are listed instead. */
  product_count?: number;
  /** "Loại nội dung" a member gave it (Hướng dẫn, Mẹo nhanh...); "" for none. */
  content_type: string;
};

export type VideoMadeVia = "ai" | "manual" | "sample" | "clone" | "assistant";

/** A video's posts on the list: views are every live post's latest reading added up; the 48-hour numbers are of
 * its post with the most views. */
export type VideoRowPost = {
  state: "posted" | "scheduled";
  /** The post with the most views, or the next one set for later. */
  fanpage: string;
  /** Every Page it is out on or set for. */
  fanpages: string[];
  pages: number;
  at: string;
  /** Every live post's newest reading added up; null until one is read. */
  views: number | null;
  /** The 48-hour views of the post with the most views; `shares` and `share_rate` are of that reading. */
  views_48h: number | null;
  shares: number | null;
  share_rate: number | null;
  /** Whether share/view reaches the team's goal (analytics.SHARE_GOAL). */
  share_met: boolean | null;
  /** Null while its Page has fewer than 5 posts measured at 48 hours. */
  times_median: number | null;
  /** 10× its Page's median or more at 48 hours: worked out when shown, never stored. */
  is_winner: boolean;
};

/** A photo or clip in the team's "Kho tư liệu" (api routes_media.py). */
export type MediaItem = {
  id: number;
  kind: "photo" | "clip";
  name: string;
  folder: string;
  source_url: string | null;
  seconds: number | null;
  /** The stored file's size, and a photo's pixels (a clip's are not read); null when the file is gone. */
  size_bytes: number | null;
  width: number | null;
  height: number | null;
  /** What it shows, lowercase without accents and joined with "-" ("xoay-co"); the api cleans what is typed. */
  tags: string[];
  file_url: string;
  thumb_url: string;
  created_by: string;
  /** Only they delete it. */
  created_by_id: number;
  created_at: string;
};

/** A folder of the library with its count of items, and the topic group whose "Tư liệu" shows it (a linked folder
 * with nothing in it yet has a count of 0). */
export type MediaFolder = { folder: string; count: number; topic_id: number | null; topic: string | null };

/** A tag of the library with how many items carry it. */
export type MediaTag = { tag: string; count: number };

/** `total`: every item of the library, whatever the filters leave in `items`. */
export type MediaList = { items: MediaItem[]; folders: MediaFolder[]; tags: MediaTag[]; total: number };

/** What pasting links into the library did: the items added, and each link that failed with why. */
export type MediaLinksResult = { added: MediaItem[]; failed: { url: string; error: string }[] };

/** The automatic QC of a rendered MP4 (api qc.py). */
export type QcResult = {
  status: "pass" | "warn" | "fail";
  checks: { id: string; label: string; status: "pass" | "warn" | "fail"; detail: string }[];
};

/** One block of a "Tự viết" script, as the api reads it (api script_text.ScriptScene). */
export type ScriptScene = { text: string; voice: string; keywords: string[] };

/** What a video made from the create dialog's two boxes would be; `error` is what would refuse it. */
export type ScriptPreview = {
  title: ScriptScene;
  scenes: ScriptScene[];
  scene_count: number;
  max_scenes: number;
  /** The group adds its "Cảnh kết" after these. */
  closing_scene: boolean;
  seconds: number;
  error: string | null;
  warnings: string[];
};

/** An imported .txt: in the format already (`topic` and `script` are the two boxes), or a raw transcript (`text`). */
export type ScriptImport = { name: string; formatted: boolean; text: string; topic: string; script: string };

/** "Chia cảnh từ lời đọc": the job and, once done, what fills the two boxes. */
export type ScriptSplit = {
  id: number;
  status: "queued" | "running" | "done" | "failed" | "cancelled";
  error: string | null;
  result: { topic: string; script: string; warnings: string[] } | null;
};

export type JobInfo = {
  id: number;
  kind:
    | "script"
    | "clone"
    | "learn"
    | "render"
    | "sansale_render"
    | "publish"
    | "unpublish"
    | "check"
    | "image"
    | "photos"
    | "voice"
    | "revise"
    | "motion"
    | "tiktok_publish"
    | "youtube_publish"
    | "ig_publish"
    | "image_edit"
    | "image_marks";
  /** The one scene an image job makes a photo for; null for every other job. */
  scene_id: number | null;
  /** A render or motion job waiting for a render machine ("ready") or being rendered on one ("taken"). */
  node_stage?: "ready" | "taken" | null;
  status: "queued" | "running" | "done" | "failed" | "cancelled";
  error: string | null;
  error_detail: string | null;
  created_by: string | null;
  started_at: string | null;
  finished_at: string | null;
};

/** A text, sticker or photo layer over a scene (reels_render.layers): its own seconds, place, look and entrance.
 * A photo layer ("Ảnh món") shows its scene's own photo framed by `style` (a photo shape), on a "Video xuyên suốt". */
export type SceneLayer = {
  id: number;
  kind: "text" | "sticker" | "photo";
  text: string;
  sticker: string;
  /** Seconds into its scene. */
  start: number;
  seconds: number;
  /** Its centre in the 1080×1920 frame; the picture is kept inside the frame. */
  x: number;
  y: number;
  size: string;
  style: string;
  animation: string;
  /** The exact picture the render lays on. */
  image_url: string;
  /** A half-frame photo's: whether its photo is its own (false: it shows its scene's photo). */
  own_image?: boolean;
  /** A half-frame (inset) photo's height in percent of the frame, 30–45; a card's ("Thẻ") width in percent, 50–100. */
  height: number;
  /** An inset photo's full-width layout as saved (api reels_render.inset); a null layout: the square above. */
  inset_layout?: "auto" | "manual" | null;
  inset_width_pct?: number | null;
  inset_gap_px?: number | null;
  inset_fit?: "auto_crop" | "no_crop" | null;
  inset_crop_pct?: number | null;
  inset_top_px?: number | null;
  /** An inset photo's: what the render does with those values; null when it draws the square. */
  inset?: {
    width_pct: number;
    gap_px: number;
    fit: "auto_crop" | "no_crop";
    /** Where the scene's text box ends in the frame, which the photo goes under; 0 without text. */
    text_bottom: number;
    /** The whole photo's size and address; null while the scene has no photo for it. */
    photo: [number, number] | null;
    photo_url: string | null;
    /** [left, top, width, height] in the 1080×1920 frame. */
    box: [number, number, number, number] | null;
    case: "whole" | "cropped" | "shrunk" | null;
  } | null;
  /** A card shown part by part ("Hiện dần", api videos.reveal_steps): from each `start` (seconds into the scene) the
   * card shows down to `until` of its height. Empty when it shows whole; absent on other layers. */
  reveal?: { start: number; until: number; text: string }[];
};

/** A sound effect heard from a second of its scene (reels_render.sounds), made by FFmpeg. */
export type SceneSound = {
  id: number;
  sound: string;
  /** Seconds into its scene. */
  start: number;
  volume: string;
  /** The sound as the render makes it. */
  url: string;
};

/** A "Mẫu dựng": the app's own ("app") or one a member saved, with what it does in Vietnamese lines. */
export type EditTemplate = {
  id: "app" | number;
  name: string;
  /** Who saved it (null for the app's own): only they delete it. */
  created_by_id: number | null;
  builtin: boolean;
  summary: string[];
  /** The topic groups that hold it. */
  topics: { id: number; name: string }[];
  /** How many members put it on their new videos. */
  members_using: number;
};

export type EditTemplates = {
  templates: EditTemplate[];
  /** The signed-in member's own template for their new videos; null for none. */
  default: "app" | number | null;
};

/** A member's comment at a second of the video ("Góp ý"), sent to the AI with "Nhờ AI sửa". */
export type VideoNote = {
  id: number;
  /** Seconds from the video's start. */
  at: number;
  /** The scene playing at that second now. */
  scene_id: number | null;
  text: string;
  /** open: not sent yet; sent: waiting for the AI; done: answered. */
  status: "open" | "sent" | "done";
  reply: string;
  created_by: string;
  /** Only they delete it. */
  created_by_id: number;
  created_at: string;
};

export type VoiceRoleName = "all" | "op" | "comment" | "cta";

/** One role of a group's "Giọng đọc theo vai" (api voice_format.py). */
export interface VoiceRole {
  role: VoiceRoleName;
  /** "provider": a voice service reads it; "custom": an uploaded MP3 per scene, with no voice. */
  source: "provider" | "custom";
  voice?: string;
  /** Voices read in turn ("multi" only): comments in rotation, an opening voice by vibe. */
  voices?: string[];
  volume?: number;
  note?: string;
}

export interface VoiceFormat {
  mode: "single" | "multi";
  roles: VoiceRole[];
  rules?: { max_gemini_scenes?: number; excited_tag?: string };
}

export type SceneData = {
  id: number;
  video_id: number;
  is_title: boolean;
  text: string;
  seconds: number;
  /** "Tự khớp lời đọc": once the narration is made, the seconds follow it; typing them turns it off. */
  seconds_auto: boolean;
  keywords: string[];
  /** The same search terms in English, for the Western stock libraries (Pixabay, Pexels). */
  keywords_en: string[];
  image_prompt: string;
  voice_text: string;
  /** What the narration reads (videos.spoken): the voice text, else the cleaned on-screen text; "" when silent. */
  spoken_text: string;
  /** Length of the narration made for the current voice text; null until a render has made it. */
  voice_seconds: number | null;
  voice_url: string | null;
  /** The narration is an MP3 a member uploaded ("Giọng tải lên"), never remade by the voice service. */
  voice_custom: boolean;
  /** The uploaded file's name; null without one. */
  voice_name: string | null;
  /** The scene's seconds, lengthened to fit its narration when that is longer. */
  fitted_seconds: number;
  has_image: boolean;
  /** The photo was made by AI (an image job), so the card offers "Tạo lại ảnh AI". */
  image_ai: boolean;
  /** Picked by "Tự tìm ảnh" after the script and not yet changed or kept by a member. */
  image_auto: boolean;
  image_credit: PhotoCredit | null;
  /** Changed by "Sửa ảnh" since it came in: the card offers "Khôi phục ảnh gốc". */
  image_edited: boolean;
  /** "Tìm chữ/logo tự động": boxes found on the photo shown ([] when none); null until looked for. */
  image_marks: [number, number, number, number][] | null;
  image_error: string | null;
  image_url: string | null;
  /** A clip shown instead of the photo; the scene has one or the other. */
  video: {
    url: string;
    seconds: number;
    start: number;
    speed: number;
    /** "Lặp clip": shorter than the scene, it starts again from `start` instead of holding its last frame. */
    loop?: boolean;
    /** "Làm mờ vùng": boxes blurred for the whole scene, fractions of the 1080x1920 frame. */
    blur: [number, number, number, number][];
    /** "Tiếng gốc": the clip's own sound is heard in the render. */
    sound: boolean;
    /** How many spoken words of the clip are known ("Edit từ footage"); captions follow them. */
    words: number;
  } | null;
  preview_url: string | null;
  /** Where a member dragged this scene's text box (its centre in the 1080×1920 frame); null: not moved. */
  text_position: [number, number] | null;
  /** Where the box goes after all: its own place, the video's place for content scenes, or null (the template's). */
  placed_at: [number, number] | null;
  /** The frame without text and the exact box image, which the box is dragged with. A framed photo's frame takes
   * `&anchor=bottom` for a box in the lower half, where the photo sits above the text. */
  frame_url: string | null;
  /** "Khung ảnh" (reels_render.framing): how the photo fills the 9:16 frame; null for the title, a clip or a backdrop
   * video's scene, and from an api older than the page. */
  image_frame?: ImageFrame | null;
  textbox_url: string | null;
  text_problem: string | null;
  text_area: TextArea;
  /** The studio's effects (reels_render.effects): the transition into this scene, null for the video's one. */
  transition: string | null;
  /** Its colour preset, null for the picture as shot. The title scene has neither. */
  color: string | null;
  /** Text and sticker layers over the scene, in the order they are laid on (the last on top). */
  layers: SceneLayer[];
  sounds: SceneSound[];
  /** The music's level during the scene ("off", "low", "high"); null: the video's. */
  music_level: string | null;
  /** The scene's own "Ẩn chữ sau X giây" (1 to 6 in half seconds); null: the video's. */
  text_hold_sec: number | null;
  /** PC Shopee: "top" or "bottom" puts the scene's compact text or "Cộng dồn" captions high or low; null: each one's
   * usual place (the text high, the captions low). */
  text_zone: "top" | "bottom" | null;
  /** "Cộng dồn": the steps the player lays over the scene (api `/scenes/<id>/cumulative`) and the preview without the
   * sample phrase drawn into it; null when the scene shows no such captions. */
  cumulative_url: string | null;
  live_preview_url: string | null;
  /** The scene's own narration voice (api video_options.scene_voice); null: the video's. */
  voice_id: string | null;
  /** A "Cảnh động" an assistant wrote (HTML + GSAP, rendered by HyperFrames into this scene's clip); null: none. */
  motion: { html: string; seconds: number; pending: boolean } | null;
  /** The title scene's "Tiêu đề động": its layout, number of dishes, what the scene shows now and whether it is made. */
  title_motion: {
    layout: "grid" | "ring" | "strip" | "warn";
    /** What was asked for when it was built: "auto" (the app chooses) or a layout; offered again on a rebuild. */
    requested?: "auto" | "grid" | "ring" | "strip" | "warn";
    count: number;
    mode: "motion" | "classic";
    ready: boolean;
    pending: boolean;
    has_classic: boolean;
    labels: string[];
    /** One per slot: its own photo (null while it follows its scene's photo) and the scene it is told to take from. */
    slots?: { photo_url: string | null; from_scene: number | null }[];
  } | null;
  blocking: string[];
  warnings: string[];
  /** The same reasons, each with the field it is about ("video", "keywords", "text"…), so a fix can sit beside it;
   * missing from an api older than the page. */
  issues?: SceneIssue[];
};

export type SceneIssue = {
  message: string;
  field: string;
  level: "blocking" | "warning";
  /** A banned word's own text: the scene card lists a field's banned words on one line. */
  word?: string;
};

/** What "Khung ảnh" may be set to; null is "Tự động", by the photo's shape. */
export type ImageFit = "cover" | "whole" | "square";

export type ImageFrame = {
  /** What was chosen; null: "Tự động". */
  fit: ImageFit | null;
  /** What the render does: fill the frame, keep the photo's shape, or cut it square, both over its blurred copy. */
  kind: ImageFit;
  /** The photo's size (its padding taken off); null when it cannot be read. */
  shape: [number, number] | null;
  /** Where the square is cut along the photo's longer side, 0–1; null: the middle. */
  offset: number | null;
  /** Where the text box's centre goes when nobody placed it; null: the template's place. */
  text_at: [number, number] | null;
};

/** What ffprobe read from a finished MP4 ("MP4 tải lên", api upload_mp4.inspect). */
export type MediaInfo = {
  width: number;
  height: number;
  duration_s: number;
  fps: number;
  video_codec: string;
  audio_codec: string | null;
  has_audio: boolean;
};

/** Who sent a finished MP4 and when ("MP4 tải lên"); null on every other video. */
export type VideoUpload = {
  size_bytes: number;
  sha256: string;
  uploaded_at: string;
  uploaded_by: string | null;
  /** "assistant" when Muse (or another assistant) sent it through MCP. */
  via: string;
  app: string;
  note: string | null;
  /** The words laid over the file at "Xuất video", drawn in the video's title look. */
  texts: UploadText[];
  /** The file as it was sent, played under the previewed texts. */
  source_url: string;
};

/** One text's box as it will be drawn: its picture, size on the 1080×1920 frame and the edges it keeps to. */
export type UploadTextPreview = { image: string; width: number; height: number; area: TextArea };

export type UploadText = {
  text: string;
  position: "top" | "middle" | "bottom";
  start: number;
  /** Null: until the video ends. */
  end: number | null;
  /** Where its box was dragged (its centre on the 1080×1920 frame); absent: `position` decides. */
  x?: number;
  y?: number;
};

export type VideoKind = "chia-canh" | "sansale-buildpc" | "sansale-review";

/** The template's episode (remotion/sansale/src/episodes.ts), as the api keeps it (api sansale.check_episode). */
export type SansaleFocus = { x: number; y: number; w: number; h: number };
/** A picture added to a Săn Sale episode (api sansale_photos). */
export type SansalePhoto = {
  media_id: number;
  url: string;
  width: number;
  height: number;
  transparent: boolean;
  /** "video": a short clip cut by the server (a feature scene only), `seconds` long; else a picture. */
  kind?: "image" | "video";
  seconds?: number | null;
  source_url: string | null;
  warnings: string[];
};

/** Where a scene's pointer line ends: fractions of its picture. */
export type SansalePoint = { x: number; y: number };
export type SansaleFeature = {
  point?: SansalePoint | null;
  /** Stays with the feature when it is moved, with its voice and picture. */
  id?: string;
  /** Its own picture (a key of `SansaleState.photos`); without one the scene of an "own_photo" episode is words only. */
  photo_media?: number | null;
  photo_query?: string | null;
  /** Where the picture came from (tự chụp, shop, hãng); the reviewer checks it. */
  source?: string;
  /** "Tính năng ăn tiền": a longer scene with bigger words, at most two a video. */
  star?: boolean;
  label: string;
  sub: string;
  caption: string;
  /** A box on the product's picture, in fractions of its width and height; null: the picture only drifts. */
  focus: SansaleFocus | null;
  icon: string;
};
export type SansaleFit = { tags: string[]; note: string; caption: string };

export type SansaleIntro = {
  on: boolean;
  variant: "long" | "short";
  header: string;
  captions: Record<string, string>;
};

export type SansaleEpisode = {
  /** The shop the video says it was hunted at (a Review): from the product, editable; only words use it. */
  shop?: string;
  /** "Nhà tài trợ" ticked: the closing words name the shop (a booking with it). */
  say_shop?: boolean;
  point?: SansalePoint | null;
  tap?: number;
  theme: string;
  /** `features`: how the Tính năng scenes move (zoom, callout, split); absent means zoom. */
  variants: { hook: string; product: string; price: string; outro: string; features?: string };
  fx?: { transition: string; rays?: boolean; sparks?: boolean; flare?: boolean; chroma?: boolean };
  slot?: string;
  /** A stock product (AffiliateProduct) id: its picture replaces the drawing in the video. */
  photo?: number | null;
  /** The Tính năng scenes (up to 3) and the "Hợp với ai" scene of a Build PC episode. */
  features?: SansaleFeature[];
  feature_mode?: "own_photo" | "legacy";
  /** The episode's own main picture, instead of the stock product's. */
  photo_media?: number | null;
  photo_query?: string | null;
  fit?: SansaleFit;
  /** The intro before the hook, episode 1 of a Build PC set only; absent on videos made before it. */
  intro?: SansaleIntro;
  shortName?: string;
  hook: string[];
  /** What the hook's accent line says: the money saved or the percent. Absent: read from the line. */
  hook_mode?: "money" | "percent";
  brand: string;
  stamp: string;
  specs: string[];
  oldPrice: number;
  dealPrice: number;
  /** The member's own affiliate link of the product: the pinned comment says "Săn tại đây: <link>" with it. */
  buy_link?: string;
  captions: string[];
  /** A review ("Review đơn") has the template's own shape: `series`, `review.fit` and a top-level `cta`. */
  series?: "buildpc" | "review";
  review?: {
    pros: string[];
    cons: string[];
    fit: string[];
    score: number | null;
    /** How much each con matters, one per con ("" for none): nhẹ, vừa, đáng cân nhắc. */
    conLevels?: string[];
    /** Who it does not suit, at most two labels. */
    notFit?: string[];
  };
  cta?: string[];
  priced_at?: string;
  /** "Có giọng đọc" and, per scene, what is said when it differs from the caption (numbers and English names as they are spoken). */
  voice?: { on: boolean; lines: Record<string, string> };
};

/** One scene's line: its caption, what is typed to be said (`typed`, "" for the caption itself) and what was made for it. */
export type SansaleVoiceLine = {
  key: string;
  label: string;
  caption: string;
  text: string;
  typed: string;
  made: { seconds: number; voice: string; fallback: boolean } | null;
};

/** The voice of a "Săn Sale" video (api sansale_voice.page_state). */
export type SansaleVoice = {
  on: boolean;
  voice_id: string;
  default_voice: string;
  speed: number;
  lines: SansaleVoiceLine[];
  /** The real length when every line is made. */
  seconds: number;
  complete: boolean;
  cost: { lines: number; characters: number; service: string; note: string };
};

/** One thing wrong with a "Săn Sale" episode: `field` is the id of the input to fix. */
export type SansaleProblem = { id: string; field: string; message: string };

export type SansaleState = {
  episode: SansaleEpisode;
  /** How long the video will be (the scenes after the price counted); absent in older answers. */
  seconds?: number;
  post_title: string;
  /** The data changed after the last render (or there is no render yet). */
  outdated: boolean;
  rendered: boolean;
  voice?: SansaleVoice;
  /** The pictures added to the video, by media id. */
  photos?: Record<string, SansalePhoto>;
  problems: SansaleProblem[];
  /** The scenes in order, with when each plays (seconds); `key` is the voice line's. */
  scenes?: { key: string; from: number; seconds: number }[];
  /** `problems` each on its scene ("general": the Chung card, "header": the top bar), with the voices and pictures. */
  issues?: (SansaleProblem & { scene: string })[];
};

export type VideoDetail = VideoRow & {
  /** The day its media is deleted, only in the 3 days before (and only while the cleanup is on); else null. */
  media_due_at: string | null;
  /** Null for a video made without them (everything before Muse wrote them). */
  strategy: VideoStrategy | null;
  beats: VideoBeat[] | null;
  media_info: MediaInfo | null;
  upload: VideoUpload | null;
  /** Soft findings of a just-sent MP4 and banned words in its texts; only on the answer of an upload. */
  warnings?: string[];
  /** Null while the video has no MP4. */
  review: VideoReview | null;
  /** The video's channel ("Kênh") and whether its logo is laid on the MP4 (api brands.payload_of). */
  brand: { id: number; name: string; logo_badge_url: string | null } | null;
  logo_enabled: boolean;
  /** Where text, captions and the logo go, as the render lays them (api videos.layout_payload). */
  layout: VideoLayout;
  has_script: boolean;
  /** "Săn Sale Build PC": whether its scenes are being made, how many are left, why the chain stopped; null for any other video. */
  buildpc: {
    episode: number;
    part: string;
    building: boolean;
    left: number;
    error: string | null;
    /** The scenes that show the product's photo: the other scenes are graphics and need none. */
    photo_scene_ids: number[];
  } | null;
  /** "chia-canh" is a video made of scenes; the "sansale-*" kinds are made from one episode of the Remotion template. */
  kind: VideoKind;
  /** A "Săn Sale" video's episode and what is wrong with it (api videos.sansale_state); null for a video of scenes. */
  sansale: SansaleState | null;
  /** "Tự viết": a member wrote the script; no AI wrote it or reviewed its safety. */
  hand_written: boolean;
  /** Where a "Tự viết" script came from (the imported file's name, a source video's link); "" when unsaid. */
  source_note?: string;
  title_options: string[];
  caption: string;
  hashtags: string[];
  /** What a post sends: the caption, then the hashtags it does not already hold. */
  post_text: string;
  /** The caption for TikTok: the caption text without its Facebook hashtags, then the group's TikTok set. */
  tiktok_caption: string;
  affiliates: string[];
  /** The products attached to the video: Shopee links in the reel's comment, or TikTok Shop's cart. */
  affiliate_product_ids: number[];
  /** The Facebook video this TikTok version was made from, and the versions made from this one. */
  variant_of: VideoLink | null;
  variants: VideoLink[];
  /** TikTok posts, made by hand or sent through TikTok's API, newest first. */
  tiktok_posts: TikTokPost[];
  /** YouTube Shorts and Instagram Reels, posted by hand from the same MP4 and recorded with their link. */
  manual_posts: ManualPost[];
  /** YouTube claims noted by hand (the app cannot read Content ID): `active` while one is not cleared. */
  youtube_claim: { active: YouTubeClaim | null; history: YouTubeClaim[] };
  /** Shopee's product suggestions for the video (the worker searches with a member's own account). */
  suggest: { state: "idle" | "pending" | "failed"; error: string | null; at: string | null };
  /** "Dòng khảo sát": the pinned comment's last line, under the title and the scenes (lib/pinned.ts); "" for none. */
  pinned_survey: string;
  /** The whole pinned comment as it reads now: what "Copy ghim" copies and the Page writes under a reel. */
  pinned_comment_text: string;
  /** "Bình luận thêm": more comments of the Page under each reel after the first, in order. */
  extra_comments: string[];
  self_review: string[];
  music_suggestions: string[];
  locked: boolean;
  /** "Không dùng tiêu đề": the member chose no title text, so approving does not ask for one. */
  no_title: boolean;
  /** Whether the video's group asks for a title when approving ("QC & duyệt"). */
  title_required: boolean;
  active_job: JobInfo | null;
  failed_job: JobInfo | null;
  mp4: {
    url: string;
    download_url: string;
    seconds: number;
    render_seconds: number;
    rendered_at: string;
    /** Automatic QC of this MP4; null for one rendered before QC existed. */
    qc: QcResult | null;
  } | null;
  music: { url: string; name: string | null } | null;
  music_volume: number;
  /** Where in the song the music starts, in seconds. */
  music_start: number;
  notes: VideoNote[];
  /** Made with "AI gợi ý hiệu ứng". */
  ai_effects: boolean;
  voice_enabled: boolean;
  /** "Kiểu video": each scene over its own photo or clip, or the title scene's under every scene. */
  mode: VideoRowMode;
  /** The video's own settings from its "Thiết lập" tab. */
  options: VideoOptions;
  /** The Pages in use, connected on /fanpages; `owner` is the member whose Page it is. */
  /** The team's Pages in use; `owner_id` puts the viewer's own first in a picker (lib/myPages). */
  fanpages: {
    id: number;
    name: string;
    owner: string | null;
    owner_id: number | null;
    /** The topic group the Page posts. */
    knowledge_topic_id: number | null;
    /** The TikTok account picked for the Page on /fanpages; null until one is picked. */
    tiktok_account_id: number | null;
    /** The YouTube channel picked for the Page on /fanpages: "Tải lên YouTube" opens with it. */
    youtube_channel_id: number | null;
    /** The Instagram account linked to the Page, where "Đăng bài" › Instagram posts; null when none. */
    instagram_username: string | null;
    error: string | null;
  }[];
  /** The newest post still on its way or on Facebook; `pending` until the publish job has finished. */
  publication: Post | null;
  /** Every post of the video, newest first, cancelled and deleted ones included. */
  publications: Post[];
  /** The Pages that already hold the current MP4. */
  posted_fanpage_ids: number[];
  knowledge_topic: string | null;
  knowledge_topic_id: number | null;
  /** Who made the group: its maker may send a teammate's video back to a group of the video's maker. */
  knowledge_topic_owner_id: number | null;
  /** The provider and model that wrote the script, e.g. "DeepSeek · deepseek-chat". */
  script_by: string | null;
  /** When the script was written: its last job's end, or the video's making; null without a script. */
  script_at: string | null;
  clone_of: { title: string; request: string } | null;
  /** "Clone" from "Phân tích đối thủ": the competitor's video it was built from (its Facebook link and the channel's
   * name as saved) and that video's sample comments, text and likes only; null for any other video. */
  competitor_source: {
    url: string | null;
    name: string | null;
    has_comments: boolean;
    comments: { text: string; like_count: number | null }[];
    /** Whisper's result for the source video, when one was kept. */
    transcript?: string;
  } | null;
  /** A "Nhân bản xáo cảnh" copy: its source, whether a new title is still asked for, and the videos with the same
   * title among its source and the source's other copies. Null for any other video. */
  shuffle: {
    source: { id: number; name: string } | null;
    review: boolean;
    same_title: { id: number; name: string }[];
  } | null;
  /** "Từ video mẫu": the sample video the script is learned from; null for other videos. */
  reference: VideoSample | null;
  /** The 30-day plan idea the video was made from. */
  plan_idea:
    | (PlanIdeaFields & {
        id: number;
        knowledge_topic_id: number;
        /** When the plan means the video to go out (its day, at the group's posting time); null once past. */
        suggested_post_at: string | null;
      })
    | null;
  title_scene: SceneData | null;
  scenes: SceneData[];
  video_blocking: string[];
  video_warnings: { field: string; message: string }[];
  can_render: boolean;
};

/** "Từ video mẫu": the way a video is learned from its sample (api reference.MODES). */
export type SampleMode = "quick" | "twostep" | "review" | "reuse" | "footage";

/** A still of a sample video, with what the AI wrote it shows. */
export type SampleFrame = { second: number; note: string; url: string };

export type VideoSample = {
  /** null once the sample was deleted; the video keeps its script and clips. */
  id: number | null;
  /** Who added the sample: only they delete it. */
  created_by_id: number | null;
  mode: SampleMode;
  mode_label: string;
  source_name: string | null;
  source_url: string | null;
  seconds: number | null;
  transcript: string;
  analysis: string;
  frames: SampleFrame[];
  /** Way "review": the analysis is written and waits for a member before "Viết kịch bản". */
  awaiting_review: boolean;
};

/** A sample video learned before, for "Dùng mẫu đã học". */
export type SampleSummary = {
  id: number;
  source_name: string;
  source_url: string | null;
  seconds: number | null;
  analyzed: boolean;
  analysis: string;
  cover_url: string | null;
  video_count: number;
  created_by: string;
  /** Only they delete it. */
  created_by_id: number;
  created_at: string;
};

export type VideoLink = { id: number; title: string; platform: VideoPlatform };

/** "Đã dùng trong nhóm": photos and clips of the other videos in a scene's topic group, best match first. */
export type GroupMedia = {
  items: {
    scene_id: number;
    video_id: number;
    video_title: string;
    text: string;
    keywords: string[];
    kind: "photo" | "clip";
    url: string;
  }[];
  /** How many pictures the group's other videos hold, matching or not. */
  total: number;
};

/** A TikTok post: made by hand in TikTok's app and recorded with its link, or sent through TikTok's API (`mode`), whose
 * link the member who sent it adds once it is on TikTok. */
export type ManualPost = {
  id: number;
  platform: "youtube" | "instagram";
  platform_label: string;
  url: string | null;
  at: string;
  created_by: string;
  created_by_id: number;
  /** `pending` being sent (YouTube upload, Instagram post), `private` uploaded and waiting to be made public in YouTube
   * Studio, `scheduled` an Instagram post waiting for its time; one recorded by hand is `published`. */
  status: "pending" | "private" | "scheduled" | "published" | "deleted";
  /** The YouTube channel it went to, when known. */
  channel: string | null;
  /** "app_api" sent by the app, "manual_link" recorded by hand. */
  source: string;
  /** An Instagram post through the API: the Page whose linked account it went to. */
  fanpage: string | null;
  /** An Instagram post set for later: its time. */
  scheduled_at: string | null;
  /** A private upload: when its member planned to make it public (a reminder only). */
  planned_at: string | null;
  /** A private upload's page in YouTube Studio, where it is made public or scheduled. */
  studio_url: string | null;
  /** When it was found gone from the platform (status "deleted"), and when the worker last looked at it. */
  closed_at: string | null;
  checked_at: string | null;
};

/** A Content ID claim found in YouTube Studio and noted on the video, or its clearing (`cleared`). */
export type YouTubeClaim = {
  id: number;
  cleared: boolean;
  note: string;
  at: string;
  by: string | null;
  channel: string;
};

/** A member's YouTube channel connected through Google; the tokens never leave the server. */
export type YouTubeConnection = {
  id: number;
  channel_id: number;
  title: string;
  owner_id: number;
  last_error: string | null;
  /** Google revoked it or it ended: "Kết nối lại". */
  needs_reconnect: boolean;
  connected_at: string | null;
};

export type TikTokPost = {
  id: number;
  url: string | null;
  account: string | null;
  account_id: number | null;
  at: string;
  created_by: string;
  created_by_id: number;
  status: "pending" | "published" | "cancelled";
  /** "draft" (sent to the TikTok inbox) or "direct" for a post sent through TikTok's API; null for one posted by hand. */
  mode: "draft" | "direct" | null;
  privacy_level: string | null;
};

/** What "Kiểm tra TikTok" learnt of a post: TikTok's state in words, and the video after it (a failed post closed). */
export type TikTokCheck = {
  state: "inbox" | "posted" | "failed" | "processing" | "unknown";
  message: string;
  video: VideoDetail;
};

/** A member's TikTok account connected through TikTok's Login Kit; the tokens never leave the server. */
export type TikTokConnection = {
  id: number;
  username: string;
  display_name: string;
  avatar_url: string | null;
  access_expires_at: string;
  refresh_expires_at: string;
  last_error: string | null;
  /** TikTok revoked it or its refresh token ended: "Kết nối lại". */
  needs_reconnect: boolean;
  connected_at: string | null;
};

/** A {min, max} range of a group's "QC & duyệt". */
export type QcRange = { min: number; max: number };

/** A group's "QC & duyệt" (api qc_config.py): the yellow ranges of its checks and whether approving asks for a title. */
export type QcConfig = {
  title_required: boolean;
  total_seconds: QcRange;
  scene_count: QcRange;
  channel_seconds: QcRange;
};

/** A group's "Mô tả YouTube" (api youtube_meta.py). `{channel}` in `cta` is the receiving channel's name. */
export type YouTubeMeta = { hashtags: string[]; keywords: string[]; cta: string; disclaimer: string };

export type KnowledgeTopic = {
  id: number;
  name: string;
  /** Who made the group: only they delete it; null when unknown (nobody deletes it). */
  created_by_id: number | null;
  /** The maker's name; null: "Nhận nhóm" is offered. */
  owner: string | null;
  /** "Cho cả đội sửa": off, only the maker edits the group and its plan (everyone still uses it). */
  team_edit: boolean;
  script_prompt: string;
  clone_prompt: string;
  /** "Prompt sửa theo góp ý"; "" uses the default. */
  revise_prompt: string;
  banned_words: string[];
  /** "Gợi ý tìm ảnh": what the group's photos show, added to the script prompts for the search keywords. */
  photo_hint: string;
  /** "Từ video mẫu": empty means the default prompt. */
  learn_prompt: string;
  analyze_prompt: string;
  /** "Prompt viết bài" ("Bài viết"); "" uses the default. */
  article_prompt: string;
  /** The group's own narration voice, which its new videos start with; "" leaves it to each maker's defaults. */
  voice_id: string;
  /** The voice read instead when the one above cannot (every key of its service wrong or spent); "" for none. */
  voice_backup_id: string;
  /** "Giọng đọc theo vai": each role's voice and source and the group's rules, read by whoever builds; {} for none. */
  voice_format: VoiceFormat | Record<string, never>;
  /** "Kiểu video" of the group's new videos, unless one is picked for the video. */
  video_mode: GroupVideoMode;
  /** The mode a video made now takes by it ("Xen kẽ theo ngày" resolved for today in Vietnam). */
  video_mode_today: VideoMode;
  /** "Chữ & phụ đề" of the group's new videos, over their maker's defaults; null: each maker's own. */
  text_look: Partial<VideoOptions> | null;
  /** "AI chọn kiểu chữ cho từng video": the script call also picks each video's look, over the group's. */
  text_ai: boolean;
  /** "Chuyển động & âm thanh" of the group's new videos, over their maker's defaults; null: each maker's own. */
  video_look: GroupVideoLook | null;
  /** The track it chose, with its player; null without one, or once deleted from the library. */
  video_look_track: VideoDefaults["music_track"] | null;
  /** "Không dùng cảnh có người": the group's scenes show no faces or bodies (hands at work are fine). */
  no_people: boolean;
  /** "Cảnh kết Theo dõi & Chia sẻ": the group's new videos end on the shared follow-and-share scene. */
  outro_cta: boolean;
  /** "Mô tả YouTube": what its YouTube uploads carry instead of the Facebook caption; every field present. */
  youtube_meta: YouTubeMeta;
  /** False while nothing is set: uploads carry the caption and the video's own hashtags. */
  youtube_meta_set: boolean;
  /** "QC & duyệt": every field present, the app's defaults where nothing is set. */
  qc_config: QcConfig;
  /** False while the group checks with the app's defaults. */
  qc_config_set: boolean;
  /** The AI's last suggested looks ("AI gợi ý"), kept for a member to pick one; null before the first. */
  text_suggestions: TextSuggestions | null;
  /** The "AI gợi ý" job while queued or running, or the last one if it failed; null otherwise. */
  text_job: { id: number; status: "queued" | "running" | "failed"; error: string | null } | null;
  /** The group's own "Mẫu dựng" (saved templates' ids). */
  templates: number[];
  /** The template the group's new videos take ("app" or one of `templates`), over their maker's own; null for none. */
  edit_template_default: "app" | number | null;
  /** "Thứ tự nguồn ảnh": every stock source, in the order the group's videos ask them; the app's when not custom. */
  stock_order: string[];
  /** False while the group takes the app's order (a new group, or one reset to it). */
  stock_order_custom: boolean;
  /** "Tư liệu": the folder of the team's "Kho tư liệu" the group shows (with its subfolders); null: none linked. */
  media_folder: string | null;
  video_count: number;
  /** The active Pages that post the group; with two or more, the group's screen can be read for one of them. */
  page_list: { id: number; name: string }[];
  /** What the group has towards "Sẵn sàng tạo video": active Pages that post it, documents, approved products, a plan. */
  readiness: { pages: number; docs: number; products: number; plan_started: boolean };
  /** A group of a Page the signed-in member owns and uses ("của tôi"): listed first where a group is picked. */
  mine: boolean;
  /** Its latest logged change ("… sửa … lúc …" under its name); null until the first one. */
  last_edit: EditLogEntry | null;
};

/** One create, edit, delete or restore of a thing (GET /api/edit-logs, "Lịch sử"), newest first. */
export type EditLogEntry = {
  id: number;
  entity_type: string;
  entity_id: number;
  action: "create" | "update" | "delete" | "restore";
  /** The thing's name when it happened, kept after it is deleted. */
  label: string;
  /** Whole values before and after, by field. */
  changes: Record<string, { old: unknown; new: unknown }>;
  source: "web" | "mcp" | "auto";
  restored_from_id: number | null;
  user: { id: number; name: string } | null;
  created_at: string;
};

export type Fanpage = {
  id: number;
  page_id: string;
  name: string;
  /** Facebook's link to the Page's profile picture from its last check; null until one (the card shows its initial). */
  picture: string | null;
  token_tail: string;
  active: boolean;
  updated_at: string;
  updated_by: string | null;
  /** The member whose Page it is; `mine` when that is the signed-in member. */
  owner: { id: number; name: string } | null;
  mine: boolean;
  /** Views that fell by half or more against the week before, per platform. */
  alerts: { platform: "facebook" | "instagram"; current: number; previous: number; change: number }[];
  /** The Shopee account whose links its comments carry, shown only to its owner. */
  shopee_account: { id: number; name: string; usable: boolean } | null;
  /** The TikTok account its videos open with on their Đăng TikTok card, shown only to its owner. */
  tiktok_account: { id: number; name: string; connected: boolean } | null;
  /** What the worker sends to TikTok when a video of the Page goes live on Facebook: a draft, or a public post. */
  tiktok_auto_mode: "draft" | "direct";
  /** Whether a video of the Page that goes live on Facebook at its slot is also posted to its linked Instagram. */
  instagram_auto: boolean;
  /** Whether a video of the Page that goes live on Facebook at its slot is also uploaded, private, to its YouTube channel. */
  youtube_auto: boolean;
  /** The YouTube channel its videos open with on "Tải lên YouTube", shown only to its owner. */
  youtube_channel: { id: number; name: string; connected: boolean } | null;
  /** The Instagram account linked to the Page (read at its check), where "Đăng bài" › Instagram posts. */
  instagram: { id: string; username: string | null } | null;
  /** Why the last check could not read the linked Instagram account; null when it read. */
  instagram_error: string | null;
  /** Its "Bộ bình luận": on or off, how many sets, how many the worker may choose now, how many go under a reel. */
  aff_sets: { enabled: boolean; sets: number; usable: number; per_post: number };
  /** The Page's brand ("Kênh") and its logo, laid on the videos made for it; null until a logo is added. */
  brand: {
    id: number;
    name: string;
    logo_badge_url: string | null;
    logo_default_on: boolean;
    title_style: "classic" | "motion" | null;
    owner_id: number;
  } | null;
  /** The worker's last check of the token (api fanpages.check). */
  check: {
    checked_at: string | null;
    error: string | null;
    pending: boolean;
    followers: number | null;
    followers_this_week: number | null;
  };
  /** Posts still waiting for their time on Facebook. */
  scheduled_posts: number;
  /** Every post ever made to the Page; a Page with any cannot be deleted, only stopped. */
  posts: number;
  /** Page Insights summed over the last 7 days, and what went wrong at the last reading. */
  insights: {
    last_7_days: { views: number | null; reach: number | null; engagements: number | null };
    error: string | null;
  };
};

/** A number of a period with the same of the period before it; `change` is a fraction (0.25 is +25 %), null when
 * there is nothing to compare with. */
export type DashboardFigure = { value: number | null; previous: number | null; change: number | null };

export type DashboardVideo = { id: number; title: string; thumbnail_url: string | null };

/** The Page's linked Instagram account over the last `days` days in Vietnam time (api GET
 * /fanpages/{id}/instagram-dashboard). A day with no stored number is null, never 0. */
export type InstagramDashboard = {
  page: { id: number; name: string; owner: { id: number; name: string } | null };
  account: { id: string | null; username: string | null };
  days: number;
  start: string;
  end: string;
  series: {
    day: string;
    views: number | null;
    reach: number | null;
    interactions: number | null;
    follows: number | null;
  }[];
  totals: Record<"views" | "reach" | "interactions" | "follows", DashboardFigure>;
  /** The account's followers at the last check. */
  followers: number | null;
  /** The followers' share (percent) by gender, age range and city, the biggest first; null before the first read. */
  audience: Record<"gender" | "age" | "city", { key: string; share: number }[]> | null;
  /** Why there is none (Instagram gives it only from 100 followers); null when there is one. */
  audience_error: string | null;
  /** Why the last check could not read the numbers (a token without instagram_manage_insights); null when it did. */
  insights_error: string | null;
};

/** An Instagram Reel the app posted, with its latest reading (api GET /fanpages/{id}/instagram-content). */
export type InstagramContent = {
  days: number;
  posts: {
    id: number;
    live_at: string;
    url: string | null;
    video: DashboardVideo;
    numbers: {
      views: number | null;
      reach: number | null;
      likes: number | null;
      comments: number | null;
      shares: number | null;
      saves: number | null;
      interactions: number | null;
      avg_watch_seconds: number | null;
      measured_at: string;
    } | null;
    pending: boolean;
    error: string | null;
  }[];
};

/** The same videos on Facebook and Instagram side by side (api GET /fanpages/{id}/compare). */
export type PageCompare = {
  days: number;
  videos: {
    video: DashboardVideo;
    facebook: {
      live_at: string;
      url: string | null;
      views: number | null;
      reach: number | null;
      interactions: number | null;
    } | null;
    instagram: {
      live_at: string;
      url: string | null;
      views: number | null;
      reach: number | null;
      interactions: number | null;
    } | null;
  }[];
};

/** The hours the Page's posts were watched most, by platform (api GET /fanpages/{id}/best-times). */
export type BestTimes = {
  /** IANA zone the hours are read in: the Page's schedule zone. */
  timezone: string;
  /** The times the Page posts at now, in `timezone`. */
  post_times: string[];
  min_posts: number;
  facebook: BestHours;
  instagram: BestHours | null;
};
export type BestHours = {
  posts: number;
  enough: boolean;
  hours: { hour: number; average_views: number; posts: number }[];
};

/** One Page's dashboard over the last `days` days in Vietnam time (api GET /fanpages/{id}/dashboard). */
export type PageDashboard = {
  page: {
    id: number;
    page_id: string;
    name: string;
    active: boolean;
    owner: { id: number; name: string } | null;
    token_tail: string;
    check: Fanpage["check"];
    insights_error: string | null;
    /** The linked Instagram account: the dashboard's "Facebook | Instagram" switch shows only when there is one. */
    instagram: { id: string; username: string | null } | null;
  };
  days: number;
  start: string;
  end: string;
  /** Each day of the period, oldest first; `posts` counts the app's posts that went live that day. */
  series: {
    day: string;
    views: number | null;
    reach: number | null;
    engagements: number | null;
    followers: number | null;
    posts: number;
  }[];
  totals: Record<"views" | "reach" | "engagements" | "followers_gain" | "posts", DashboardFigure>;
  followers: number | null;
  /** Summed from the latest reading of the period's posts: close to, not exactly, what the Page earned then. */
  post_numbers: Record<"reactions" | "comments" | "shares" | "avg_watch_seconds", DashboardFigure>;
  latest_post: {
    id: number;
    remote_id: string | null;
    live_at: string;
    video: DashboardVideo;
    numbers: {
      views: number | null;
      reach: number | null;
      reactions: number | null;
      comments: number | null;
      shares: number | null;
      avg_watch_seconds: number | null;
      measured_at: string;
    } | null;
  } | null;
  /** The next week: posts waiting for their time, and posting times no post takes yet. */
  upcoming: {
    posts: {
      id: number;
      status: string;
      scheduled_at: string;
      /** The queue gave it a slot that is no longer one of the Page's slots (its times or zone changed since). */
      off_slot: boolean;
      video: DashboardVideo;
      /** What the Page's Instagram does with it: its own post's state, "auto" (follows Facebook), or null. */
      instagram: "pending" | "scheduled" | "published" | "auto" | null;
    }[];
    free_slots: string[];
    post_times: string[];
    /** IANA zone the Page's posting times are written in; the calendar groups days by it. */
    timezone: string;
  };
};

/** One post the app made to a Page, on the dashboard's "Nội dung" tab (api page_dashboard.content). */
export type PageContentPost = {
  id: number;
  /** "deleted": taken off Facebook after going live. */
  status: "published" | "deleted";
  live_at: string;
  closed_at: string | null;
  /** The reel on Facebook; null once it is taken down. */
  url: string | null;
  video: DashboardVideo;
  /** The latest reading; null until the worker has read the post. */
  numbers: {
    views: number | null;
    reach: number | null;
    reactions: number | null;
    comments: number | null;
    shares: number | null;
    avg_watch_seconds: number | null;
    /** All plays together, in seconds (Facebook's own total). */
    view_time_seconds: number | null;
    /** Follows the reel brought the Page. */
    followers: number | null;
    measured_at: string;
  } | null;
  views_48h: number | null;
  /** The 48-hour views as a multiple of the Page's median; null until the Page has enough measured posts. */
  times_median: number | null;
  is_winner: boolean;
  /** "Cập nhật view" takes only a reel that is on Facebook. */
  can_refresh: boolean;
  /** A reading was asked for and the worker has not run it yet. */
  pending: boolean;
  error: string | null;
};

export type PageContent = {
  days: number;
  start: string;
  end: string;
  median: { views: number | null; samples: number; min_samples: number };
  posts: PageContentPost[];
};

/** How a video is built (api videos.MODES): "single" is "Video xuyên suốt", one backdrop under every scene. */
export type VideoMode = "slides" | "single";

/** A video's own mode: a built one, or "upload", a finished MP4 sent in whole (api upload_mp4): no scenes, never rendered. */
export type VideoRowMode = VideoMode | "upload" | "buildpc";

/** A topic group's "Kiểu video" (api videos.GROUP_VIDEO_MODES): a mode, or "alternate" (odd Vietnam days "single",
 * even days "slides"). A finished MP4 ("upload") is chosen per video, never by a group. */
export type GroupVideoMode = VideoMode | "alternate";

/** Where a scene's text may be dragged, in the 1080×1920 frame: its edges, the clear margin of its picture that may
 * leave them, and where it goes when nobody placed it (`home`, null: the top). */
export type TextArea = {
  left: number;
  top: number;
  right: number;
  bottom: number;
  inset: number;
  home: [number, number] | null;
};

/** The video's layout profile: the text's edges, the captions' floor, how high the logo may go and its ring (its
 * top-left corner and diameter; `own`: moved or resized on this video). */
export type VideoLayout = {
  profile: VideoOptions["layout_profile"];
  text_top_min: number;
  text_left: number;
  text_right: number;
  subtitle_bottom: number;
  logo_top_min: number;
  logo: { x: number; y: number; size: number; own: boolean };
};

/** A video's settings, each a named preset or a level (api video_options.DEFAULTS). */
export type VideoOptions = {
  voice_id: string;
  /** Reading speed, a tempo factor from 0.7 to 1.5 in steps of 0.05 (api tts.MIN_SPEED, MAX_SPEED). */
  voice_speed: number;
  voice_volume: number;
  ducking: boolean;
  /** "Nền tối mờ sau chữ": a black band, 45% at its darkest, behind the content scenes' text (api video_options). */
  text_shade: boolean;
  /** The video's transition between scenes, a key of the scene transitions (preview/effects.ts). */
  transition: "fade" | "cut" | "slide" | "zoom" | "flash" | "black" | "blur" | "smooth_slide";
  motion: "zoom_in" | "zoom_out" | "pan" | "static" | "kenburns_diagonal" | "pan_vertical" | "handheld" | "punch_in";
  zoom: "light" | "medium" | "strong" | "extreme";
  /** "box": a team box style's copied colours; yellow, white, dark and red are kept for older videos. */
  text_style: "yellow" | "white" | "dark" | "red" | "box" | "none";
  /** "auto", a named colour (older videos) or "#RRGGBB". */
  text_color: string;
  title_style: "same" | "yellow";
  /** The box's colour, or the outline's without a box: "auto" or "#RRGGBB". */
  box_color: string;
  /** The *marked* words' colour: "auto" or "#RRGGBB". */
  accent_color: string;
  box_opacity: "auto" | "solid" | "soft" | "clear" | "faint" | "none";
  /** The title scene's own look, like the five above; "same" follows the scenes (or title_style "yellow"). */
  title_text_style: "same" | VideoOptions["text_style"];
  title_text_color: string;
  title_box_color: string;
  title_accent_color: string;
  title_box_opacity: VideoOptions["box_opacity"];
  captions: "off" | "phrase" | "word" | "cumulative"; // "cumulative" ("Cộng dồn"): PC Shopee only
  /** The text box's size ("Cỡ chữ"): the content scenes' and the title's; "large" is the original template. */
  text_size: "large" | "medium" | "small";
  title_text_size: "large" | "medium" | "small";
  /** "Dạng chữ": "upper" draws every letter as a capital (the original template), "keep" as typed. The scenes'
   * case is also their text layers'; the title has its own. */
  text_case: "upper" | "keep";
  title_text_case: "upper" | "keep";
  /** The text boxes' font: "be_vietnam" (Be Vietnam Pro Black, the original) or "bungee" (api video_options). */
  text_font: "be_vietnam" | "bungee";
  /** The content scenes' text box centre [x, y]; null: where the template puts it. A scene's own wins. */
  text_position: [number, number] | null;
  /** The title scene's text box centre [x, y]; null: the middle of the frame. Only y counts (the title stays centred
   * across); a place dragged on the title wins. Set through the api and the assistant, not on the page yet. */
  title_text_position: [number, number] | null;
  /** "Nghỉ sau lời đọc": the pause after each scene's narration when its seconds follow it. */
  voice_pause: 0.4 | 0.7 | 1;
  /** "Thời gian hiện chữ" (PC Shopee only): seconds the scenes' text stays before it fades out; null: all scene. */
  text_hold_sec: number | null;
  /** The look of PC Shopee's drawn text (api reels_render.pc_text.PC_STYLES). */
  pc_style: "neon_game" | "brand_navy" | "neon_outline_price" | "gold_metal" | "grunge_rainbow" | "esports_blue";
  /** PC Shopee's compact text: the title in three tiers, a content scene's text in two ("box": the text boxes). */
  title_layout: "box" | "three_tier";
  scene_text_layout: "box" | "two_tier";
  /** Where text, captions and the logo may go: "balanced" for TikTok and Facebook posts, "universal" when the video
   * also goes to Shorts, Instagram or an ad (api reels_render.layout). */
  layout_profile: "balanced" | "universal";
  /** The title preset's whole-frame effects (glitch, vignette) on the title scene, where the preset has some. */
  title_effects: boolean;
  pc_title_style: "neon_game" | "brand_navy" | "neon_outline_price" | "gold_metal" | "grunge_rainbow" | "esports_blue";
  /** A "Video xuyên suốt"'s full-width inset photos: "Cỡ ảnh", percent of the frame's width (30–100), and "Lề
   * trên/dưới", px (0–300), for those that set none of their own. */
  inset_width_pct: number;
  inset_gap_px: number;
  /** "Hiệu ứng" (api reels_render.grade): the colour look, "Tự cân sáng", "Làm đều sáng giữa các cảnh", film grain and a
   * vignette. All off in a new video. */
  color_look: ColorLook;
  auto_brightness: boolean;
  normalize_scenes: boolean;
  grain: GrainLevel;
  vignette: boolean;
};

export type ColorLook = "none" | "product_true" | "lookbook_warm" | "editorial_clean" | "vintage_film";
export type GrainLevel = "off" | "light" | "medium" | "strong";

/** One of the team's "Hiệu ứng" styles (Cài đặt, shared); a video copies its values. */
export type EffectPreset = {
  id: string;
  name: string;
  color_look: ColorLook;
  auto_brightness: boolean;
  normalize_scenes: boolean;
  grain: GrainLevel;
  vignette: boolean;
};

/** One of the team's text box styles (Cài đặt, shared); a video copies its colours. */
export type TextBoxStyle = {
  id: string;
  name: string;
  box_color: string;
  box_opacity: "solid" | "soft" | "clear" | "faint" | "none";
  text_color: string;
  accent_color: string;
};

/** What a new video starts with (Cài đặt › Thiết lập mặc định). */
export type VideoDefaults = VideoOptions & {
  voice_enabled: boolean;
  music_volume: number;
  /** The library track a new video starts with, copied into it; null for no music. */
  music_track_id: number | null;
  /** Read-only, never sent back: the default track's name and player link, null when none or deleted since. */
  music_track?: { id: number; name: string; url: string; claimed_on_youtube?: boolean } | null;
};

/** The signed-in member's own defaults (/settings/my-video-defaults): the app's built-in ones until they save their
 * own. */
export type MyVideoDefaults = VideoDefaults & {
  /** They saved their own; false: the built-in ones are shown and used. */
  own: boolean;
  /** Whose they are, said on the page. */
  owner: string;
};

/** A narration voice; a VieNeu one has an id starting with "vieneu:", a Gemini one "gemini:", a Google one "google:" (api tts.py). */
export type Voice = {
  id: string;
  name: string;
  description: string;
  preview_url: string | null;
  service: "elevenlabs" | "vieneu" | "gemini" | "google";
};

/** GET /settings/voices: `problems` names a service whose voices could not be listed while the other's came. */
export type VoiceList = { default_id: string; voices: Voice[]; problems?: string[] };

/** The service that reads a voice id ("" is the server's default, an ElevenLabs voice). */
export const voiceService = (voiceId: string) =>
  voiceId.startsWith("vieneu:")
    ? "VieNeu"
    : voiceId.startsWith("gemini:")
      ? "Gemini"
      : voiceId.startsWith("google:")
        ? "Google"
        : "ElevenLabs";

/** One LLM provider on /settings/ai. Its API key never comes back: only where it comes from and its last characters. */
export type LlmProvider = {
  id: string;
  name: string;
  kind: "anthropic" | "openai";
  needs_key: boolean;
  key_source: "saved" | "env" | null;
  key_tail: string | null;
  key_unreadable: boolean;
  base_url: string;
  default_base_url: string;
  model: string;
  model_suggestions: string[];
  effective_base_url: string;
  effective_model: string;
  problem: string | null;
  active: boolean;
  updated_at: string | null;
  updated_by: string | null;
};

export type LlmSettings = { active: string; providers: LlmProvider[] };

/** The provider and model a script job would use now. */
export type ActiveLlm = { provider: string; name: string; model: string; problem: string | null };

/** A Page a pasted token manages. */
export type FanpageChoice = { page_id: string; name: string; can_post: boolean };

/** What a topic group may set of how its new videos move and sound (api video_options.GROUP_VIDEO_FIELDS). */
export type GroupVideoLook = {
  /** The second the group's track starts from. */
  music_start?: number;
} & Partial<
  Pick<
    VideoDefaults,
    | "voice_enabled"
    // The library track new videos start with; null: no music; left out: each maker's own.
    | "music_track_id"
    | "transition"
    | "motion"
    | "zoom"
    | "voice_speed"
    | "voice_volume"
    | "voice_pause"
    | "ducking"
    | "music_volume"
  >
>;

export type Knowledge = {
  topics: KnowledgeTopic[];
  default_script_prompt: string;
  default_clone_prompt: string;
  default_learn_prompt: string;
  default_analyze_prompt: string;
  default_revise_prompt: string;
  default_article_prompt: string;
  /** Where a group's own "Chữ & phụ đề" starts from: the member's own defaults. */
  default_text_look: Partial<VideoOptions>;
  /** Where a group's own "Chuyển động & âm thanh" starts from: the member's own defaults. */
  default_video_look: GroupVideoLook;
};

export type TextSuggestions = {
  job_id: number;
  created_at: string;
  options: { name: string; reason: string; look: Partial<VideoOptions> }[];
};

/** What a 30-day plan idea says; `topic` becomes the video's Chủ đề. A null day is the Backlog. */
export type PlanIdeaFields = { day: number | null; topic: string; pain_group: string; pain: string; hook: string };

export type PlanItemStatus = "idea" | "started" | "scripted" | "done" | "scheduled" | "posted";

export type PlanItem = PlanIdeaFields & {
  id: number;
  /** Who added it: only they delete it; null for an idea made before makers were kept. */
  created_by_id: number | null;
  knowledge_topic_id: number;
  position: number;
  status: PlanItemStatus;
  status_label: string;
  video_id: number | null;
  /** When its post went out or is set to. */
  post_at: string | null;
  /** When the plan means it to go out; null in the Backlog, without a start date, or once past. */
  suggested_post_at: string | null;
  /** Its video's Facebook posts that went live, with their 48-hour numbers (only on GET /plans/{id}). */
  posts?: PlanPost[];
};

/** A post's 48-hour numbers on a plan card; all null until the 48-hour reading exists. */
export type PlanPost = {
  publication_id: number;
  fanpage_name: string;
  views: number | null;
  shares: number | null;
  /** The newest reading's views, shown beside the 48-hour numbers; null until a first reading. */
  latest_views: number | null;
  share_rate: number | null;
  /** Views over the Page's 60-day median, rounded to 0.1; null while the Page has fewer than 5 measured posts. */
  times_median: number | null;
  median_views: number | null;
  samples: number;
  measured_at: string | null;
};

/** An imported file or the AI's draft, shown before it replaces the plan. */
export type PlanPreview = { ideas: PlanIdeaFields[]; errors: string[]; warnings: string[]; can_backlog?: boolean };

/** How a previewed file is loaded (POST /plans/{id}/apply); "overwrite" is "Lưu kế hoạch" as before. */
export type PlanImportMode = "overwrite" | "append" | "next_empty" | "replace_days";

/** What loading a file changed, by plan day. */
export type PlanImportReport = {
  mode: PlanImportMode;
  filled: number[];
  appended: number[];
  replaced: number[];
  /** Days a whole-plan overwrite left without ideas. */
  emptied: number[];
  /** Ideas skipped because the plan already has their topic; `where`: "ngày N" or "Backlog". */
  duplicates: { topic: string; day: number | null; where: string }[];
  /** Ideas skipped because their day already holds the most ideas a day. */
  full: { topic: string; day: number }[];
  /** Days of the file that found no empty day ("next_empty" told to load what fits). */
  not_loaded: number[];
  /** [day in the file, plan day] for "next_empty". */
  placed: [number, number][];
  /** Every plan day that changed. */
  days: number[];
};

export type Plan = {
  topic_id: number;
  name: string;
  start_date: string | null;
  /** Which plan day today is: below 1 before the start, above 30 after the end; null without a start date. */
  today_day: number | null;
  per_day: number;
  /** "HH:MM": the n-th idea of a day is suggested to go out at the n-th time. */
  post_times: string[];
  /** IANA zone `post_times` are written in. */
  schedule_timezone: string;
  prompt: string;
  default_prompt: string;
  /** The 30 days, then the Backlog (day null). */
  items: PlanItem[];
  /** Ideas of the 30 days that already have a video. */
  made: number;
  /** "Tạo bằng AI" still queued or running, or the last one when it failed. */
  job: { id: number; status: JobInfo["status"]; error: string | null; error_detail: string | null } | null;
  draft: (PlanPreview & { job_id: number; created_at: string }) | null;
  /** The share/view goal the cards compare against. */
  share_goal: number;
  /** How many videos the group's trial counts towards; null: no "Tiến độ verdict" banner. */
  video_target: number | null;
  /** Videos made with this topic group. */
  video_count: number;
};

/** A topic group whose plan has a today, for "Tạo video" and the progress banner. */
export type PlanToday = {
  topic_id: number;
  name: string;
  day: number;
  ideas: PlanItem[];
  /** The last day, from today on, whose ideas all have a video; null when today's do not. */
  prepared_through: number | null;
  topics: string[];
};

export type MusicTrack = {
  id: number;
  name: string;
  topics: string[];
  mood: string;
  license_note: string;
  /** "Đã bị claim trên YouTube": no video may take it any more (the api refuses it); when, and what was claimed. */
  claimed_on_youtube: boolean;
  claimed_at: string | null;
  claimed_note: string;
  url: string;
  created_by: string;
  /** Only they delete it. */
  created_by_id: number;
  created_at: string;
};

/** The api's fixed lists that tag every track. */
export type MusicOptions = { topics: string[]; moods: string[] };

/** One "Chọn từ Pixabay" result: `preview` is only a thumbnail to show; `url` is the full photo the server stores. */
/** `credit`: the line a photo whose licence asks for credit must carry once posted (Wikimedia CC BY...). */
export type PixabayHit = { url: string; preview: string; credit?: string | null };

/** A stock source, in the video's topic group's order; `missing_key`: offered greyed out until a key is pasted. */
export type StockSource = { id: string; label: string; available: boolean; missing_key?: boolean; clips?: boolean };

/** What a stock photo's licence asks to be credited (a Wikimedia CC BY/BY-SA photo). */
export type PhotoCredit = { license: string; author: string; page: string; source: string; line: string };

/** A stock video clip in the picker's "Video" mode; `preview` is a still shown straight from the source. */
export type ClipHit = { id: string; preview: string; url: string; seconds: number };

export type ArticleKind = "kien_thuc" | "meo" | "cau_hoi" | "canh_bao" | "tra_loi_binh_luan" | "checklist" | "san_pham";

export type ArticleIssue = { message: string; field: string };

/** A photo or text post for a Page ("Bài viết"; api articles.payload). A draft until posting is built. */
export type Article = {
  id: number;
  created_by_id: number;
  knowledge_topic_id: number | null;
  group_name: string | null;
  kind: ArticleKind;
  kind_label: string;
  topic: string;
  caption: string;
  hashtags: string[];
  /** What the comment the worker writes under the post opens with, before the products' links. */
  pinned_comment: string;
  /** Product ideas to search Shopee for ("Tìm sản phẩm"), one per line on the page. */
  affiliates: string[];
  suggest: { state: "idle" | "pending" | "failed"; error: string | null; at: string | null };
  /** The caption's first line, what a text card shows. */
  hook: string;
  /** Its photos in order (1–10, or none for a text-only post); the Page's logo is laid on each when posted. */
  images: ArticleImage[];
  has_image: boolean;
  /** The first photo's tag, so the list's thumbnail never shows an old one. */
  image_version: string | null;
  /** The plan script it was made from ("Ngày 5 · Khung 2"), its Page and the time planned for it. */
  plan_slot:
    | ({
        id: number;
        day: number | null;
        slot: number | null;
        fanpage_id: number;
        fanpage_name: string;
        post_at: string | null;
        image_urls: string[];
        type_labels: Record<string, string>;
        comments_updated_at: string | null;
        /** A "Tạo bình luận ghim" job is queued or running for the script, or the last one failed. */
        comments_pending: boolean;
        comments_error: string | null;
      } & SlotComments)
    | null;
  /** "Đăng kèm bình luận": the script's pinned comments are written under the post. */
  post_comments_enabled: boolean;
  /** "Từ khóa tìm ảnh": what "Tìm ảnh" searches. */
  image_query: string;
  /** "Nâng cao: Prompt ảnh AI"; empty: the search words, then the topic. */
  image_prompt: string;
  /** The shape an AI photo is made in. */
  image_aspect: ArticleAspect;
  source_comment: { id: number; author: string; message: string } | null;
  status: "draft" | "publishing" | "pending" | "retrying" | "failed" | "scheduled" | "published" | "unpublishing";
  status_label: string;
  /** Why the last "Đăng" failed, while its post still waits ("Thử lại" in Nhật ký job or "Đăng" again). */
  publish_error: string | null;
  /** "Chờ thử lại": a post that failed for a passing reason is tried again by itself at `at` (try `attempt` of `of`). */
  retry: { at: string; attempt: number; of: number } | null;
  /** Its posts on Facebook, newest first, cancelled and taken-down ones included. */
  posts: ArticlePost[];
  /** At most `max_products` approved products; their links go in the comment, never in the caption. */
  products: { id: number; name: string; usable: boolean }[];
  /** What "Đăng" sends: the caption, the line pointing at the comment when products are attached, the hashtags. */
  post_text: string;
  job: ArticleJob | null;
  /** The last "Tạo ảnh AI" of the article. */
  image_job: ArticleJob | null;
  /** The AI is writing it or making a photo: no edits until it is done. */
  busy: boolean;
  /** `blocking` will stop posting (no caption, a link); `warnings` never do. */
  checks: { blocking: ArticleIssue[]; warnings: ArticleIssue[] };
  created_by: string;
  created_at: string;
  updated_at: string;
};

export type ArticleJob = {
  id: number;
  status: "queued" | "running" | "done" | "failed" | "cancelled";
  error: string | null;
};

export type ArticleAspect = "1:1" | "4:5" | "1.91:1";

/** The nine places a logo can sit on a photo. */
export type LogoPosition =
  | "top_left"
  | "top_center"
  | "top_right"
  | "middle_left"
  | "center"
  | "middle_right"
  | "bottom_left"
  | "bottom_center"
  | "bottom_right";

/** One photo of an article (api article_images.payload). */
export type ArticleImage = {
  id: number;
  position: number;
  source: "upload" | "link" | "stock" | "library" | "ai" | "text_card" | "composite";
  source_label: string;
  /** Where it came from, for a copyright claim: a link, a stock photo's address, "ai:<model>". */
  source_ref: string | null;
  /** The line a stock licence asks for (Wikimedia CC BY...). */
  credit: string | null;
  logo_enabled: boolean;
  /** Its own logo place; null: the Page's. */
  logo_position: LogoPosition | null;
  /** The photo as chosen. */
  url: string;
  /** The photo with a Page's logo, as it will be posted: add `&fanpage_id=`. */
  preview_url: string;
  /** A composite ("Ảnh ghép") only: what it was made from, to open it again. */
  composite: CompositeOptions | null;
};

export type CompositeOptions = {
  lines: string[];
  tag: string | null;
  preset: "cam" | "xanh_la";
  mode: "auto" | "cover" | "blur";
  focus_x: number;
  focus_y: number;
  /** The dish photo the composite was made from (only on a saved composite). */
  source_url?: string;
};

/** What the api says about a composite it drew: the kind used, the font size and the warnings' codes. */
export type CompositeResult = {
  image_id: number;
  mode_used: "cover" | "blur";
  font_size: number;
  warnings: { code: string; message: string }[];
};

/** The composite drawn but not saved (api `.../images/composite/preview`), as an object URL to show, with what the
 * api reports in headers. The caller revokes the URL. */
export async function compositePreview(
  articleId: number,
  body: Record<string, unknown>,
  signal?: AbortSignal,
): Promise<{ url: string; mode: "cover" | "blur"; fontSize: number; warnings: string[] }> {
  let response: Response;
  try {
    response = await fetch(`/api/articles/${articleId}/images/composite/preview`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new ApiError(0, "connection", CONNECTION_MESSAGE);
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    if (data && typeof data.code === "string" && typeof data.message === "string") {
      throw new ApiError(response.status, data.code, data.message);
    }
    throw new ApiError(response.status, "connection", CONNECTION_MESSAGE);
  }
  const header = (name: string) => response.headers.get(name) ?? "";
  return {
    url: URL.createObjectURL(await response.blob()),
    mode: header("X-Composite-Mode") === "blur" ? "blur" : "cover",
    fontSize: Number(header("X-Composite-Font-Size")) || 0,
    warnings: header("X-Composite-Warnings").split(",").filter(Boolean),
  };
}

/** One script of a Page's 30-day article plan (api article_plans.slot_payload). */
export type PlanSlot = {
  id: number;
  day: number | null;
  slot: number | null;
  hook: string;
  body: string;
  cta: string;
  hashtags: string[];
  image_brief: string;
  image_urls: string[];
  kind: ArticleKind | null;
  kind_label: string | null;
  knowledge_topic_id: number | null;
  group_name: string | null;
  keywords: string[];
  source: "ai" | "import" | "manual";
  skipped: boolean;
  status: "unused" | "used" | "scheduled" | "posted" | "skipped";
  status_label: string;
  article_id: number | null;
  /** Its day at its slot's posting time; null in the Backlog. */
  post_at: string | null;
  created_by_id: number;
} & SlotComments;

/** A Page's plan tab (GET /api/article-plans/{fanpage_id}). */
export type ArticlePlanView = {
  fanpage: { id: number; name: string; owner_id: number | null };
  can_edit: boolean;
  defaults: { per_day: number; post_times: string[] };
  kinds: { value: ArticleKind; label: string }[];
  plan: {
    id: number;
    start_date: string | null;
    end_date: string | null;
    today_day: number | null;
    per_day: number;
    post_times: string[];
    topic_group_ids: number[];
    kind_mix: Partial<Record<ArticleKind, number>>;
    tone: string;
    /** Who the Page's comments are written for ("35–55 tuổi"). */
    audience: string;
    total: number;
    used: number;
    scheduled: number;
    posted: number;
    empty_days: number;
    backlog: number;
    /** "Bình luận: 72/87 kịch bản đủ 5/5". */
    comments: { full: number; total: number };
    /** "Tạo bình luận ghim" jobs still queued or running. */
    comments_pending: number;
  } | null;
  slots: PlanSlot[];
  backlog: PlanSlot[];
  /** The earliest unused script from today on: "Tạo bài viết" offers it first. */
  next_slot_id: number | null;
};

/** One of a script's pinned comments; `type` is a label of its set (api slot_comments.TYPES_*) or null. */
export type PinnedComment = { type: string | null; text: string };

/** What a plan script carries of "Bình luận ghim". */
export type SlotComments = {
  pinned_comments: PinnedComment[];
  pin_index: number;
  comments_count: number;
  comments_source: "import" | "ai" | "manual" | null;
  comments_edited: boolean;
  /** The label set for the script's kind, in the order the comments are written. */
  type_set: string[];
};

/** One of a script's comments as written under a post. */
export type PostCommentItem = {
  id: number;
  order: number;
  type: string | null;
  type_label: string | null;
  text: string;
  is_pinned: boolean;
  status: "pending" | "posted" | "pinned" | "need_manual_pin" | "failed" | "skipped";
  status_label: string;
  error: string | null;
  attempts: number;
  posted_at: string | null;
};

export type PostPinnedComments = {
  items: PostCommentItem[];
  written: number;
  total: number;
  failed: number;
  need_manual_pin: boolean;
  url: string | null;
};

/** One row of a plan file as previewed (api article_plans.Row). */
export type PlanImportRow = {
  row: number;
  day: number | null;
  slot: number | null;
  hook: string;
  body: string;
  cta: string;
  hashtags: string[];
  image_brief: string;
  image_urls: string[];
  kind: ArticleKind | null;
  knowledge_topic_id: number | null;
  /** The kind and topic group as the file names them. */
  format: string;
  topic_group: string;
  pinned_comments: PinnedComment[];
  pin_index: number;
  /** What saving does: add it, or skip it because its slot already has an article. */
  action: "add" | "skip_posted" | "skip_used" | "skip";
  errors: string[];
  warnings: string[];
  /** "day:slot", "backlog" or "skip". */
  target: string;
  note: string;
  check: "ok" | "warning" | "error";
};

export type PlanImportPreview = {
  rows: PlanImportRow[];
  counts: { ok: number; warning: number; error: number; backlog: number };
  file_name: string;
};

export type ArticleNumbers = {
  reach: number | null;
  shares: number | null;
  comments: number | null;
  reactions: number | null;
  measured_at: string;
};

/** One post of an article on a Page (api article_posts.post_payload). */
export type ArticlePost = {
  id: number;
  fanpage_id: number | null;
  fanpage: string | null;
  status: "pending" | "scheduled" | "published" | "cancelled" | "deleted";
  status_label: string;
  scheduled_at: string | null;
  published_at: string | null;
  live_at: string;
  url: string | null;
  can_take_down: boolean;
  can_check: boolean;
  can_measure: boolean;
  comment: Post["comment"];
  /** The plan script's pinned comments as written under this post; null when none were made. */
  pinned_comments: PostPinnedComments | null;
  /** Reach is the main number: a feed post has no views. The share/reach rate is null under 50 people reached. */
  numbers: {
    latest: ArticleNumbers | null;
    at_48h: ArticleNumbers | null;
    error: string | null;
    pending: boolean;
    analysis: {
      median_reach: number | null;
      samples: number;
      times_median: number | null;
      share_rate: number | null;
      /** At least 10× its Page's median: drawn bold, never stored. */
      standout: boolean;
    };
  };
  created_by: string;
  /** The author or the Page owner may take it down. */
  created_by_id: number;
  fanpage_owner_id: number | null;
};

export type ArticleOptions = {
  kinds: { value: ArticleKind; label: string }[];
  card_presets: { value: string; label: string; background: string; color: string }[];
  max_hashtags: number;
  max_products: number;
  product_line: string;
  min_rated_reach: number;
  share_goal: number;
  min_samples: number;
  /** Only from GET /articles/options: the Pages in use. */
  fanpages?: { id: number; name: string; owner: string | null; error: string | null }[];
};

export type ArticleList = ArticleOptions & { articles: Article[] };

/** A visitor's comment under one of the app's reels ("Bình luận"; api routes_comments.py). */
export type PageCommentRow = {
  id: number;
  /** open: waits for an answer; sending: a reply or hide waits for the worker; answered, hidden, dismissed. */
  state: "open" | "sending" | "answered" | "hidden" | "dismissed";
  author: string;
  message: string;
  created_at: string;
  reply_text: string | null;
  error: string | null;
  handled_by: string | null;
  url: string;
  /** The reel, or the article ("Bài viết", `article_id`), the comment is under; `reel_url` is the post on Facebook. */
  post: {
    id: number;
    video_id: number | null;
    article_id: number | null;
    title: string;
    fanpage: string | null;
    fanpage_id: number | null;
    reel_url: string | null;
  };
};

export type PageComments = {
  comments: PageCommentRow[];
  /** Pages whose comments could not be read, with why. */
  read_errors: { fanpage: string; error: string }[];
  read_at: string | null;
};

export type ProductPlatform = "shopee" | "tiktok_shop";

/** A video or a photo post a product is attached to, as its row opens it. */
export type ProductContentItem = {
  id: number;
  name: string;
  state: "draft" | "scheduled" | "published";
  created_at: string;
};

/** A PC part's "Thông số linh kiện" (api product_specs); {} for anything else. */
export type ProductSpecs = {
  part?: string;
  socket?: string | string[];
  ram_type?: string;
  ram_slots?: number;
  ram_sticks?: number;
  board_size?: string;
  case_boards?: string[];
  gpu_length_mm?: number;
  case_gpu_max_mm?: number;
  cooler_height_mm?: number;
  case_cooler_max_mm?: number;
  radiator_mm?: number;
  case_radiator_max_mm?: number;
  psu_watt?: number;
  recommended_psu_w?: number;
  tdp_w?: number;
  variants_ambiguous?: boolean;
  source?: Record<string, "name" | "manual" | "mcp">;
  source_url?: Record<string, string>;
};

export type AffiliateProduct = {
  specs: ProductSpecs;
  id: number;
  /** Only they delete it. */
  created_by_id: number;
  /** Who added it: its saved link (`url`) is theirs, used in the comment of a Page without its own Shopee account. */
  created_by: string;
  has_saved_link: boolean;
  /** How many videos it is attached to. */
  video_count: number;
  knowledge_topic_id: number;
  topic: string;
  platform: ProductPlatform;
  platform_label: string;
  name: string;
  /** The link a member pasted; products found through Shopee's API have none (each Page gets its own). */
  url: string | null;
  page_url: string | null;
  /** Where the picture comes from (the sheet, Shopee's API, a pasted link). */
  image_url: string | null;
  /** The app's own copy, small and large; until there is one, `image_url`. */
  image_thumb: string | null;
  image_large: string | null;
  /** The worker still means to fetch the link. */
  image_pending: boolean;
  image_error: string | null;
  from_shopee_api: boolean;
  commission_end_at: string | null;
  shop_name: string;
  shop_type: string;
  shop_type_label: string;
  /** The shop's name says "Mall" and its type does not. */
  shop_review: boolean;
  /** Where the figures come from: the member's Google Sheet, Shopee's API, or neither. */
  source: "sheet" | "api" | null;
  rating: number;
  sold: number;
  price: number;
  commission_rate: number;
  /** The shop's "Xtra" part of commission_rate; null: nobody said, so the estimate counts none. */
  xtra_rate: number | null;
  expected_commission: number;
  /** Shopee's cap holds the estimate down. */
  commission_capped: boolean;
  /** The estimate's two parts (VND): Shopee's own and the shop's Xtra. */
  commission_base: number;
  commission_xtra: number;
  /** When the price or a rate was last written, or confirmed by Shopee. */
  commission_updated_at: string | null;
  /** From the member's Google Sheet: the category and the product's code. */
  sub_id1: string | null;
  sub_id2: string | null;
  note: string;
  hook: string;
  benefits: string[];
  /** The sheet's note says "TREO" or "BỎ": make no content for it. */
  paused: boolean;
  /** The sheet gives another link, waiting for the owner in "Đồng bộ sheet". */
  link_change_waiting: boolean;
  /** The furthest state of the videos and of the photo posts made from it. */
  video_state: ContentState;
  photo_state: ContentState;
  /** Newest first. */
  videos: ProductContentItem[];
  photo_posts: ProductContentItem[];
  /** Approved, with a link, not held by the sheet: new content may be made from it. */
  ready_for_content: boolean;
  status: "draft" | "approved";
  /** The table's tab it is under. */
  stage: Exclude<ProductStatusTab, "all">;
  checked_at: string | null;
  checked_by: string | null;
  /** Why it cannot be approved; empty when it can. */
  problems: string[];
  /** Its stars or sales are under the approval rule ("Sửa nhanh" on the row). */
  short_on_counts: boolean;
  /** A pasted link or an imported row the worker is reading from Shopee ("pending"), or could not read ("failed"). */
  lookup: "pending" | "failed" | null;
  lookup_error: string | null;
};

/** The table's tabs: drafts short on stars, sales or a price; drafts ready to approve; approved. */
export type ProductStatusTab = "all" | "need_info" | "pending" | "approved";

export type ProductSort =
  "commission_desc" | "commission_asc" | "sold_desc" | "rating_desc" | "created_desc" | "updated_desc";

/** The table's filters, as the api takes them for a page and for an action on everything that matches. */
export type AffiliateProductFilter = {
  topic_id?: number;
  q?: string;
  platform?: string;
  /** "Kho của"; left out for mine once I have a product there, else everyone's. */
  owner?: number | "all";
  category?: string;
  todo?: "video" | "photo";
  status?: ProductStatusTab;
  no_link?: boolean;
  has_link?: boolean;
};

/** One page of the table; the counts are of everything the filters match, whatever tab is open. */
export type AffiliateProductPage = {
  items: AffiliateProduct[];
  page: number;
  page_size: number;
  total: number;
  counts: Record<ProductStatusTab | "no_link", number>;
  ready_for_comments: number;
  waiting_link: number;
  approvable_with_link: number;
  owner: number | "all";
  owners: { id: number; name: string; count: number }[];
  categories: string[];
  /** How many the group, platform and search hold, whoever added them. */
  listed: number;
};

export type AffiliateOptions = {
  platforms: { value: ProductPlatform; label: string }[];
  shop_types: Record<ProductPlatform, { value: string; label: string }[]>;
  /** `mine`: a group of a Page the member owns and uses, listed first. */
  /** `can_add`: only the member who made a group adds products to it (decision 2026-11-25). */
  topics: { id: number; name: string; mine: boolean; product_count: number; can_add: boolean }[];
  /** The Pages in use and the group each posts, to import "for a Page". */
  pages: AffiliatePage[];
  /** Some member has a Shopee account with App ID, so a pasted link is filled in by itself. */
  shopee_lookup: boolean;
};

export type AffiliatePage = {
  id: number;
  name: string;
  mine: boolean;
  owner_name: string | null;
  knowledge_topic_id: number | null;
};

/** A Page's "Bộ bình luận" settings (api aff_sets.DEFAULTS); delays are seconds, [least, most]. */
export type AffSettings = {
  enabled: boolean;
  sets_per_post: number;
  products_per_comment: number;
  strategy: string;
  no_repeat_days: number;
  first_delay: [number, number];
  delay: [number, number];
  line_format: string;
};

/** A comment set: an opening line, up to 10 products in order, a closing line. */
export type AffSet = {
  id: number;
  fanpage_id: number;
  name: string;
  intro_text: string;
  outro_text: string;
  tags: string[];
  enabled: boolean;
  priority: number;
  last_used_at: string | null;
  use_count: number;
  products: { id: number; name: string; usable: boolean }[];
  valid_count: number;
  warnings: string[];
  preview: string;
};

/** A product of the Page's group as the sets see it: its short name, group and tags. */
export type AffSetProduct = {
  id: number;
  name: string;
  short_name: string | null;
  category: string | null;
  tags: string[];
  status: string;
  usable: boolean;
  link: string | null;
  set_count: number;
};

export type AffSetsTab = {
  page: { id: number; name: string; topic: string | null };
  settings: AffSettings;
  strategies: { value: string; label: string }[];
  splits: { value: string; label: string }[];
  sets: AffSet[];
  products: AffSetProduct[];
};

export type AffGenerated = {
  created: number;
  sets: { name: string; intro_text: string; outro_text: string; tags: string[]; products: string[] }[];
};

/** A video's set comments on each Page it is or may be posted on (GET /api/aff-sets/videos/{id}). */
export type AffVideoPlan = {
  off: boolean;
  manual_comment: boolean;
  set_ids: number[] | null;
  pages: {
    fanpage_id: number;
    name: string;
    enabled: boolean;
    sets_per_post: number;
    first_delay: [number, number];
    delay: [number, number];
    sets: { id: number; name: string; enabled: boolean }[];
    planned: { set_id: number; set_name: string; products: number; text: string }[];
    /** Its live posts on the Page: set comments up of how many, when the next comment comes if the post waits (the
     * Page's pause or a retry after an error), and the last error. */
    posts: { post_id: number; count: number; total: number; next_at: string | null; error: string | null }[];
  }[];
};

/** What "Nhập" would do with each row of the file, before anything is written: "new" (nobody has it), "mine" (my own
 * product in this group, updated) or "copy" (a teammate has it; I get my own row beside theirs, with my link). */
export type AffiliateImportPreview = {
  rows: { row: number; name: string; state: "new" | "mine" | "copy"; by: string | null; topic: string | null }[];
  errors: { row: number; message: string }[];
};

/** What "Nhập file" did with Shopee Affiliate's file. */
export type AffiliateImport = {
  added: number;
  updated: number;
  /** Of `added`, the products a teammate also has (each keeps their own link). */
  shared: number;
  errors: { row: number; message: string }[];
  /** The worker will read stars, sales and the shop's type from Shopee. */
  lookup: boolean;
};

export type ContentState = "none" | "draft" | "scheduled" | "published";

/** "Đồng bộ sheet": the server's Google account, my connected sheet and the links waiting for me. */
export type SheetSyncStatus = {
  configured: boolean;
  email: string | null;
  problem: string | null;
  every_minutes: number;
  default_tab: string;
  connection: {
    link: string;
    tab: string;
    knowledge_topic_id: number;
    topic: string;
    busy: boolean;
    synced_at: string | null;
    error: string | null;
    result: {
      added: number;
      updated: number;
      unchanged: number;
      unapproved: number;
      no_link: number;
      replaced: number;
      errors: { row: number; message: string }[];
      error_count: number;
    } | null;
  } | null;
  topics: { id: number; name: string }[];
  waiting: {
    product_id: number;
    name: string;
    sub_id2: string | null;
    current_url: string | null;
    new_url: string;
    new_name: string | null;
  }[];
};

/** A post or queued video whose products are not its Page owner's (decision 2026-11-30). */
export type OwnerMismatch = {
  kind: "video" | "article";
  id: number;
  title: string;
  fanpage_name: string;
  owner_name: string | null;
  state: "waiting" | "published";
  products: { name: string; created_by: string; in_comment: boolean }[];
};

/** A posted reel and the products whose links go in its pinned comment. */
export type AffiliateVideo = {
  id: number;
  title: string;
  platform: VideoPlatform;
  reel_url: string | null;
  published_at: string;
  suggestions: string[];
  pinned_comment: string;
  /** The member posted it, or it is live on a Page or TikTok account of theirs. */
  mine: boolean;
  thumbnail_url: string | null;
  knowledge_topic_id: number | null;
  /** "Đã dán link tay": the app writes and edits none of its comments; its products are only a record. */
  manual_comment: boolean;
  /** Its live posts, newest first: where each went and whose it is. */
  posts: AffiliateVideoPost[];
  products: (Pick<
    AffiliateProduct,
    "id" | "name" | "url" | "status" | "problems" | "created_by_id" | "created_by" | "has_saved_link"
  > & { commission: AffiliateCommission[] })[];
};

export type AffiliateVideoPost = {
  platform: VideoPlatform;
  fanpage_id: number | null;
  /** The Page's name, or the TikTok account's. */
  name: string | null;
  fanpage_name: string | null;
  owner_id: number | null;
  owner_name: string | null;
  /** The Page has a Shopee account its comments make links with (App ID and Secret, its owner's). */
  has_shopee_account: boolean;
  /** The app's comment under this post; "off" for TikTok and for a video pasted by hand. */
  comment: "off" | "waiting" | "pending" | "done" | "failed";
  comment_error: string | null;
  links: CommentLinks;
};

/** Whose commission a product's link in one Page's comment earns: the Page's own account, the product's saved link
 * (the member who added it), or no link at all (the product is left out of that comment). */
export type AffiliateCommission = {
  fanpage_id: number;
  fanpage_name: string;
  kind: "page_account" | "saved_link" | "no_link";
  user_id: number | null;
  user_name: string | null;
};

/** Shopee's suggestions for a video, grouped by its product ideas. */
export type AffiliateSuggestions = {
  state: "idle" | "pending" | "failed";
  error: string | null;
  at: string | null;
  /** `pasted`: the links a member pasted on the video ("Dán link aff"), kept when a new search replaces the rest. */
  keywords: { keyword: string; products: AffiliateProduct[]; pasted: boolean }[];
  attached_ids: number[];
};

/** A member's own affiliate account; nobody else sees it, and the Secret never comes back. */
export type AffiliateAccount = {
  id: number;
  platform: "shopee" | "tiktok";
  platform_label: string;
  name: string;
  app_id: string | null;
  secret_tail: string | null;
  profile_url: string | null;
  active: boolean;
  report_read_at: string | null;
  report_error: string | null;
  /** A TikTok account's connection through TikTok's API; null until "Kết nối TikTok", and for Shopee. */
  tiktok_connection: TikTokConnection | null;
};

/** The member's own Shopee orders, by video and Page. */
export type AffiliateRevenue = {
  days: number;
  orders: number;
  commission: number;
  lines: {
    video_id: number | null;
    title: string | null;
    fanpage: string | null;
    fanpage_id: number | null;
    orders: number;
    commission: number;
  }[];
  accounts: AffiliateAccount[];
};

export type PostStatus = "pending" | "scheduled" | "published" | "cancelled" | "deleted";

/** One post of a video to a Fanpage. */
export type Post = {
  id: number;
  status: PostStatus;
  fanpage: string | null;
  scheduled_at: string | null;
  /** When it went live, or goes live. */
  at: string;
  url: string | null;
  created_by: string;
  /** The author or the Page owner may take it down. */
  created_by_id: number;
  fanpage_owner_id: number | null;
  /** When and by whom it was cancelled or deleted; `closed_by` is null when a check found it so on Facebook. */
  closed_at: string | null;
  closed_by: string | null;
  /** When the worker or a member last read the post on Facebook; null before the first reading. */
  checked_at: string | null;
  metrics: PostMetrics;
  /** The affiliate comment the worker writes under the reel (api post_comments.payload). */
  comment: {
    state: "off" | "waiting" | "pending" | "done" | "failed";
    auto: boolean;
    error: string | null;
    text: string | null;
    /** How many of the video's "Bình luận thêm" are written under the post. */
    extra_count?: number;
    at: string | null;
    /** Whether the Page's comments under the reel hold a Shopee link (api post_comments.link_state). */
    links?: CommentLinks;
  };
};

/** Whether a post's comments on Facebook hold a Shopee link: yes; updating (the app is about to write or edit its
 * comment); missing (the Page commented without one); none (no comment yet); unknown (never read, not the app's);
 * off (not on Facebook). A link pasted by hand is seen when the worker reads the reel's comments. */
export type CommentLinks = "yes" | "updating" | "missing" | "none" | "unknown" | "off";

/** A post's numbers on Facebook as of `measured_at`; a number is null when Facebook does not give it. */
export type PostNumbers = {
  views: number | null;
  shares: number | null;
  comments: number | null;
  reactions: number | null;
  /** Plays without replays, and the replays. */
  plays: number | null;
  replays: number | null;
  /** People who saw the reel, as Facebook estimates them. */
  reach: number | null;
  /** Follows of the Page the reel brought. */
  followers: number | null;
  /** Average watch per play, replays included (so it can pass the reel's length). */
  avg_watch_seconds: number | null;
  view_time_seconds: number | null;
  /** `avg_watch_seconds` over the posted MP4's length; null when the length is not known. */
  watch_ratio: number | null;
  /** Share of plays still watching at evenly spaced points of the reel, from 1 at the start. */
  retention: number[] | null;
  measured_at: string;
};

/** Where a scene starts and ends in the posted MP4, in seconds. */
export type SceneMark = { label: string; start: number; end: number };

/** `latest` is rewritten by every reading; `at_48h` is the first reading 48 hours after the post went live, kept as it
 * is. `pending`: "Cập nhật view" was pressed and the worker has not read it yet. */
export type PostMetrics = {
  latest: PostNumbers | null;
  at_48h: PostNumbers | null;
  error: string | null;
  pending: boolean;
  analysis: PostAnalysis;
  /** The posted MP4's length and scenes; null and empty for a post made before the app kept them. */
  length_seconds: number | null;
  scenes: SceneMark[];
};

/** The post's 48-hour views against its Page's median of the last 60 days; `times_median` and the flag stay empty
 * until the post has its 48-hour numbers and the Page has enough measured posts. */
export type PostAnalysis = {
  median_views: number | null;
  samples: number;
  times_median: number | null;
  is_winner: boolean;
  share_rate: number | null;
};

/** A document of a topic group ("Tài liệu" on Kho kiến thức): `body` only when one is opened. */
export type TopicDoc = {
  id: number;
  knowledge_topic_id: number;
  section: string;
  section_label: string;
  name: string;
  title: string;
  pinned: boolean;
  size: number;
  updated_by: string | null;
  updated_at: string;
  body?: string;
};

/** "Cửa đo 48h" of a Page (api page_dashboard.gate). */
export type PageGate = {
  measured: number;
  first: number;
  last: number;
  median_views: number | null;
  samples: number;
  median_share_rate: number | null;
  top_views: number | null;
  state: "measuring" | "pass" | "hold" | "change";
  state_label: string;
  rules: { pass: string; change: string; winner: string };
  winners: { post_id: number; video: { id: number; title: string }; views_48h: number; times_median: number }[];
};

/** One week of the KPI strip, Monday to Sunday in Vietnam time (`start` is the Monday). */
export type WeekKpis = {
  start: string;
  measured: number;
  median_views: number | null;
  share_goal_met: number;
  share_goal_rate: number | null;
};

export type PostKpis = {
  this_week: WeekKpis;
  last_week: WeekKpis;
  rules: { median_days: number; min_samples: number; share_goal: number };
  /** Some Page has enough measured posts for its median to mean something. */
  enough_data: boolean;
};

/** A post in the "Bài đăng" list; `busy`: its video has a job queued or running. */
/** Where a post not on Facebook yet stands (api routes_posts._attempt): its publish job is still to run, or failed
 * with `error`, and "Thử lại" sends `job_id` again. Null once the post is on Facebook, cancelled or deleted. */
export type PostAttempt =
  { state: "working"; job_id: null; error: null } | { state: "failed"; job_id: number; error: string | null };

export type PostRow = Post & {
  /** Whose it is: who posted it, and who owns its Page ("Của tôi" keeps either). */
  created_by_id: number;
  fanpage_owner_id: number | null;
  video_id: number;
  /** The video's topic group. */
  knowledge_topic_id: number | null;
  title: string;
  thumbnail_url: string | null;
  busy: boolean;
  attempt: PostAttempt | null;
};

/** A reel live within 3 days on "Bình luận" of "Bài đăng" (GET /posts/comments). */
export type TrackedPost = {
  post_id: number;
  video_id: number;
  title: string;
  fanpage_id: number | null;
  fanpage: string | null;
  live_at: string;
  url: string;
  /** Content scenes of the video, to compare with the detailed comments saved. */
  scenes: number;
  saved: number;
  /** Of the saved "Bình luận thêm", how many are on Facebook as they read now. */
  written: number;
  /** Comments still to write or edit, the first comment included. */
  left: number;
  first: "off" | "waiting" | "pending" | "done" | "failed";
  state: "done" | "queued" | "daily" | "stopped" | "not_asked" | "failed" | "no_extras" | "manual";
  /** The reel's age: all its comments at once, one a day, or no new one. */
  stage: "new" | "daily" | "stopped";
  error: string | null;
  resting_until: string | null;
  /** Place in the worker's queue, from 1; null when not queued. */
  position: number | null;
  /** Rough time its last comment should be up. */
  eta: string | null;
};

export type CommentTrackerData = {
  day_cap: number;
  pages: { id: number; name: string; today: number; resting_until: string | null }[];
  posts: TrackedPost[];
};

export type JobRow = {
  id: number;
  /** null for a plan job, which belongs to a topic group, and an article's job. */
  video_id: number | null;
  knowledge_topic_id: number | null;
  article_id: number | null;
  video_title: string;
  /** "plan": "Tạo bằng AI" of a 30-day plan, which belongs to a topic group; "article_caption": "AI viết" of an
   * article ("Bài viết"). */
  kind: JobInfo["kind"] | "plan" | "text_look" | "article_caption" | "script_split";
  kind_label: string;
  status: JobInfo["status"];
  can_cancel: boolean;
  created_by: string;
  created_by_id: number;
  created_at: string;
  started_at: string | null;
  duration_seconds: number | null;
  claude_calls: number;
  image_calls: number;
  /** "DeepSeek · deepseek-chat" for a script or clone job; null for other jobs and older ones. */
  llm: string | null;
  error: string | null;
  /** The platform's own words behind `error` (a raw reply), for diagnosis; null when there are none. */
  error_detail: string | null;
  /** The job this one retries, if it is a retry. */
  retry_of_id: number | null;
  /** Seconds it waited in the queue before a worker took it; null while it still waits. */
  waited_seconds: number | null;
  thumbnail_url: string | null;
};

type Method = "GET" | "POST" | "PATCH" | "PUT" | "DELETE";

/** Calls the API through the same-origin /api rewrite and turns every failure into an ApiError. */
export async function api<T>(path: string, method: Method = "GET", body?: unknown): Promise<T> {
  return send<T>(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

/** One file per request: the Cloudflare proxy buffers the whole body, so files never go in batches. */
export async function upload<T>(path: string, file: File, fields: Record<string, string | string[]> = {}): Promise<T> {
  const form = new FormData();
  form.append("file", file);
  for (const [name, value] of Object.entries(fields)) {
    for (const item of Array.isArray(value) ? value : [value]) {
      form.append(name, item);
    }
  }
  // No Content-Type header: the browser sets the multipart boundary itself.
  return send<T>(path, { method: "POST", body: form });
}

/** "Clip từ link": the video behind a TikTok link (or a link to a video file) of a Săn Sale video, fetched by the api and
 * returned as a file, for the page to cut. Failures are ApiErrors like `api`'s. */
export async function downloadClipLink(videoId: number, url: string): Promise<File> {
  let response: Response;
  try {
    response = await fetch(`/api/sansale/${videoId}/clip-link`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, "connection", CONNECTION_MESSAGE);
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    if (data && typeof data.code === "string" && typeof data.message === "string") {
      throw new ApiError(response.status, data.code, data.message);
    }
    throw new ApiError(response.status, "connection", CONNECTION_MESSAGE);
  }
  const blob = await response.blob();
  return new File([blob], "clip-link.mp4", { type: blob.type || "video/mp4" });
}

/** A multipart form, with or without a file (the file goes only when given). */
export async function postForm<T>(path: string, fields: Record<string, string>, file?: File | null): Promise<T> {
  const form = new FormData();
  for (const [name, value] of Object.entries(fields)) {
    form.append(name, value);
  }
  if (file) {
    form.append("file", file);
  }
  return send<T>(path, { method: "POST", body: form });
}

/** One multipart request with the upload's progress (0-100), for a big file. Failures are ApiErrors like `api`'s. */
export function uploadWithProgress<T>(
  path: string,
  method: "POST" | "PUT",
  form: FormData,
  onProgress: (percent: number) => void,
): Promise<T> {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open(method, `/api${path}`);
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
    };
    request.onerror = () => reject(new ApiError(0, "connection", CONNECTION_MESSAGE));
    request.onload = () => {
      let data: { code?: string; message?: string } | null = null;
      try {
        data = JSON.parse(request.responseText);
      } catch {
        data = null;
      }
      if (request.status >= 200 && request.status < 300) {
        resolve(data as T);
      } else if (data && typeof data.code === "string" && typeof data.message === "string") {
        reject(new ApiError(request.status, data.code, data.message));
      } else {
        reject(new ApiError(request.status, "connection", CONNECTION_MESSAGE));
      }
    };
    request.send(form);
  });
}

async function send<T>(path: string, init: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { ...init, cache: "no-store" });
  } catch {
    throw new ApiError(0, "connection", CONNECTION_MESSAGE);
  }
  const data = await response.json().catch(() => null);
  if (response.ok) {
    return data as T;
  }
  if (data && typeof data.code === "string" && typeof data.message === "string") {
    // A full page load on purpose: this helper runs outside components (no router), and leaving the app
    // must drop every client state of the expired session.
    if (data.code === "not_authenticated") {
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/login");
    } else if (data.code === "password_change_required") {
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/change-password");
    }
    throw new ApiError(response.status, data.code, data.message);
  }
  // The Next.js proxy answers without our JSON body when the API process is not running.
  throw new ApiError(response.status, "connection", CONNECTION_MESSAGE);
}

const dateParts = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Ho_Chi_Minh",
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

/** dd/mm/yyyy hh:mm in Vietnam time; the API stores and sends UTC. */
export function formatDateTime(iso: string): string {
  const part = Object.fromEntries(dateParts.formatToParts(new Date(iso)).map((p) => [p.type, p.value]));
  return `${part.day}/${part.month}/${part.year} ${part.hour}:${part.minute}`;
}

/** "dd/mm, hh:mm" in Vietnam time: a time this year, short. */
export function formatDayTime(iso: string): string {
  const part = Object.fromEntries(dateParts.formatToParts(new Date(iso)).map((p) => [p.type, p.value]));
  return `${part.day}/${part.month}, ${part.hour}:${part.minute}`;
}

/** hh:mm in Vietnam time. */
export function formatTime(iso: string): string {
  const part = Object.fromEntries(dateParts.formatToParts(new Date(iso)).map((p) => [p.type, p.value]));
  return `${part.hour}:${part.minute}`;
}

/** An ISO time as a `datetime-local` input's value, in Vietnam time whatever the browser's time zone. */
export function vietnamInputValue(iso: string): string {
  const part = Object.fromEntries(dateParts.formatToParts(new Date(iso)).map((p) => [p.type, p.value]));
  return `${part.year}-${part.month}-${part.day}T${part.hour}:${part.minute}`;
}

/** A `datetime-local` value read as Vietnam time (no daylight saving there), as an ISO time. */
export function fromVietnamInput(value: string): string {
  return new Date(`${value}:00+07:00`).toISOString();
}

/** A number the Vietnamese way, with a decimal comma and `digits` decimals: "3,5" (giây), "1,25" (×). */
export function formatDecimal(value: number, digits = 1): string {
  return value.toLocaleString("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function formatLastLogin(iso: string | null): string {
  return iso ? formatDateTime(iso) : "Chưa đăng nhập";
}

export function errorMessage(err: unknown): string {
  return err instanceof ApiError ? err.message : String(err);
}

/** A video waiting in a Page's posting queue ("Hàng chờ"); the worker schedules the first one at the Page's next
 * free posting time. `error` says why it could not be scheduled the last time it was tried. */
export type QueueItem = {
  id: number;
  fanpage_id: number;
  fanpage: string;
  video: { id: number; title: string; thumbnail_url: string | null };
  auto_comment: boolean;
  added_by: string;
  added_at: string;
  tried_at: string | null;
  error: string | null;
};

export type QueuePage = {
  id: number;
  name: string;
  owner: { id: number; name: string } | null;
  mine: boolean;
  topic: { id: number; name: string } | null;
  /** "HH:MM" in Vietnam: the Page's own times, else its topic group's. */
  post_times: string[];
  /** IANA zone `post_times` are written in (api schedule_tz.ZONES). */
  schedule_timezone: string;
  own_times: boolean;
  healthy: boolean;
  check_error: string | null;
  /** Posting times in the next `fill_ahead_hours` that no post of the Page takes yet. */
  free_slots: string[];
  items: QueueItem[];
};

export type QueueOverview = {
  pages: QueuePage[];
  topics: { id: number; name: string }[];
  fill_ahead_hours: number;
};

/** What a logo upload, "Dùng ảnh Fanpage" or removal answers (api brands.py). */
export type BrandLogoResult = {
  logo_url: string | null;
  logo_badge_url: string | null;
  logo_version: string | null;
  /** Videos with an MP4 and the logo on, not posted yet: they need a new render. */
  videos_outdated: number;
};

/** How a brand's logo sits on an article's photos (api photo_logo.py). */
export type PhotoLogo = {
  position: LogoPosition;
  /** Width, % of the photo's width. */
  size: number;
  /** Distance from the edges, % of the photo's width. */
  margin: number;
  /** 0.1–1. */
  opacity: number;
  /** Below this brightness (0–1) under the logo the white logo is used; null: never. */
  alt_threshold: number | null;
  /** "circle" and "rounded" make a badge with a ring; "none" lays the logo as uploaded. */
  shape: "circle" | "rounded" | "none";
  border: boolean;
  /** "#RRGGBB". */
  border_color: string;
  shadow: boolean;
};

/** A brand as GET /api/brands/{id} gives it, with its photo-logo settings. */
export type BrandDetail = {
  id: number;
  name: string;
  logo_url: string | null;
  logo_badge_url: string | null;
  logo_alt_url: string | null;
  photo_logo: PhotoLogo;
  mine: boolean;
  owner_name: string;
};

/** A channel in the list the video's Logo card picks from (GET /api/brands). */
export type BrandRow = {
  id: number;
  name: string;
  logo_badge_url: string | null;
  logo_default_on: boolean;
  mine: boolean;
};

/** "Bài đăng"'s board (api posts_board.py): a platform a video may be on, and where it stands there. */
export type BoardPlatform = "facebook" | "tiktok" | "youtube";
export type PostState = "published" | "scheduled" | "publishing" | "pending_link" | "failed" | "removed" | "cancelled";
/** Where a post came from: sent by the app, recorded with its link, or found on the Page (later). */
export type PostSource = "app_api" | "manual_link" | "meta_suite" | "oauth";

export type BoardCell = {
  state: Exclude<PostState, "cancelled">;
  views: number | null;
  views_48h: number | null;
  post_count: number;
  /** "2 Page", "2 kênh", or the one post's channel. */
  channel_label: string | null;
  source: PostSource;
  published_at: string | null;
  scheduled_at: string | null;
  pending_since: string | null;
  /** Waiting for its link for more than a day. */
  pending_stale: boolean;
  error: string | null;
  retry_job_id: number | null;
  closed_at: string | null;
  metrics_updated_at: string | null;
  /** "Cập nhật view" asked for a reading that has not run yet. */
  refreshing: boolean;
  /** Why a TikTok cell's views are not read by themselves ("Kết nối TikTok để tự cập nhật view"). */
  hint: string | null;
};

export type BoardItem = {
  video: {
    /** null for "Video ngoài": a post followed without a video, a row of its own. */
    id: number | null;
    /** "Video ngoài" only: its post, and the link to it. */
    external?: boolean;
    post_id?: number;
    url?: string | null;
    name: string;
    topic: string;
    thumbnail_url: string | null;
    created_by: string;
    created_by_id: number | null;
    rendered_at: string | null;
    has_mp4: boolean;
    /** Days since its render when it is still unposted after more than 3; null otherwise. */
    unposted_days: number | null;
  };
  cells: Record<BoardPlatform, BoardCell | null>;
  total_views: number | null;
  views_48h: number | null;
  latest_at: string | null;
};

export type BoardTab =
  "unposted" | "pending_link" | "scheduled" | "published" | "failed" | "closed" | "unmatched" | "all";

/** A reel imported from a Page (Meta Business Suite) with no video yet, on "Chưa khớp". */
export type UnmatchedPost = {
  id: number;
  platform: BoardPlatform;
  url: string | null;
  caption: string;
  thumbnail_url: string | null;
  channel: string | null;
  published_at: string | null;
  views: number | null;
  match_status: "suggested" | "unmatched";
  suggested: LinkVideo | null;
};
export type BoardSort = "latest" | "views" | "views_48h" | "oldest_render";

export type Board = {
  items: BoardItem[];
  counts: Record<BoardTab, number>;
  total: number;
  next_cursor: string | null;
  sort: BoardSort;
};

/** One post of a video, in its opened row on the board. */
export type VideoPost = {
  id: number;
  platform: BoardPlatform;
  state: PostState;
  source: PostSource;
  channel: string | null;
  url: string | null;
  published_at: string | null;
  published_at_source: "api" | "user" | null;
  scheduled_at: string | null;
  pending_since: string | null;
  views: number | null;
  views_24h: number | null;
  views_48h: number | null;
  views_7d: number | null;
  /** How the post was recorded (`source` says where its numbers come from: "oauth" for TikTok's API). */
  recorded_by: Exclude<PostSource, "oauth">;
  hint: string | null;
  /** "Nhập view": a TikTok post out on the platform. */
  can_enter_views: boolean;
  /** Marks taken between two readings ("ước tính"). */
  marks_estimated: string[];
  /** Marks the post is past with no value ("n/a"). */
  marks_missed: string[];
  /** Its views over time, the last 30 readings, oldest first. */
  sparkline: number[];
  refreshing: boolean;
  metrics_updated_at: string | null;
  error: string | null;
  retry_job_id: number | null;
  created_by: string;
  created_by_id: number;
  /** A Facebook post's "Bài đăng" row, for its own actions (check, cancel, take down, comment). */
  fb: PostRow | null;
};

export type VideoPosts = {
  posts: VideoPost[];
  /** Platforms with no post on its way, waiting or out. */
  missing: BoardPlatform[];
  captions: Record<BoardPlatform, string>;
  mp4_download_url: string | null;
};

export type ChannelRef = { kind: "fanpage" | "tiktok" | "youtube"; id: number; name: string };
export type LinkVideo = { id: number; name: string; thumbnail_url: string | null; score?: number };

/** A pasted link as the api reads it, before anything is saved. */
export type LinkPreview = {
  input: string;
  url: string | null;
  platform: BoardPlatform | null;
  external_id: string | null;
  channel: ChannelRef | null;
  /** The member's own Pages, for a Facebook link. */
  channel_options: ChannelRef[];
  title: string | null;
  thumbnail_url: string | null;
  published_at: string;
  published_at_source: "api" | "user";
  video: LinkVideo | null;
  score: number | null;
  suggestions: LinkVideo[];
  existing_video: LinkVideo | null;
  result: "matched" | "choose" | "unknown_channel" | "invalid" | "unreachable" | "duplicate";
  message: string;
};

export type Channels = {
  facebook: {
    id: number;
    name: string;
    owner_id: number | null;
    /** "Đồng bộ bài ngoài app": reels posted outside the app are imported hourly. */
    sync_external_posts: boolean;
    last_synced_at: string | null;
    sync_error: string | null;
    sync_pending: boolean;
  }[];
  tiktok: {
    id: number;
    name: string;
    handle: string | null;
    url: string | null;
    owner_id: number;
    owner: string | null;
    connected: boolean;
    /** Connected with video.list: its videos' views are read. */
    reads_views: boolean;
    /** The connection failed: "Token hết hạn", connect again. */
    expired: boolean;
    post_count: number;
  }[];
  youtube: {
    id: number;
    name: string;
    handle: string;
    url: string;
    created_by_id: number;
    created_by: string;
    post_count: number;
    /** Connected through Google ("Kết nối YouTube"): its owner uploads private videos to it. */
    connection: YouTubeConnection | null;
    connected_by: string | null;
  }[];
};

/** "Thống kê": the Pages side by side, one row each (api GET /stats). Pages are compared, never added up. */
export type StatsPageRef = { id: number; name: string; owner: { id: number; name: string } | null };
export type StatsSeries = { day: string; views: number | null; engagements: number | null }[];
export type StatsFacebookRow = {
  page: StatsPageRef;
  totals: Record<"views" | "reach" | "engagements" | "followers_gain" | "posts", DashboardFigure>;
  post_numbers: Record<"reactions" | "comments" | "shares" | "avg_watch_seconds", DashboardFigure>;
  series: StatsSeries;
  share_per_view: number | null;
  view_time_seconds: number | null;
  gate: {
    state: "measuring" | "pass" | "hold" | "change";
    label: string;
    median_views: number | null;
    measured: number;
    first: number;
    last: number;
    top_views: number | null;
  };
  winners: { post_id: number; video: DashboardVideo; views_48h: number; times_median: number }[];
  /** Posted in the period and not yet read at 48 hours. */
  measuring: { post_id: number; video: DashboardVideo; live_at: string }[];
  best_times: BestHours;
  /** IANA zone `best_times` hours are read in. */
  best_times_zone: string;
  /** Median views at 48 hours by video length over the period; `median_views_48h` null under 5 posts. */
  duration_buckets: { bucket: string; videos: number; median_views_48h: number | null; best: boolean }[];
};
export type StatsInstagramRow = {
  page: StatsPageRef;
  account: { id: string | null; username: string | null };
  totals: Record<"views" | "reach" | "interactions" | "follows", DashboardFigure>;
  audience: Record<string, { key: string; share: number }[]> | null;
  series: StatsSeries;
  post_numbers: Record<"comments" | "shares" | "saves" | "likes", number | null>;
  best_times: BestHours | null;
  best_times_zone: string;
};
export type Stats<Row> = { days: number; platform: "facebook" | "instagram"; start: string; end: string; rows: Row[] };

/** One changed field of a "Lịch sử sửa" entry (api routes_video_story.py). */
export type VideoEditChange = {
  key: string;
  /** "Video", "Tiêu đề", "Cảnh 3" or "Cảnh đã xóa". */
  place: string;
  field: string;
  old: string;
  new: string;
  /** "Hoàn tác" puts it back (a text box's place and the video's options are followed only). */
  restorable: boolean;
};

export type VideoEditEntry = {
  id: number;
  action: "update" | "restore";
  at: string;
  by: string | null;
  /** "web" or "mcp" (an assistant). */
  source: string;
  restored_from_id: number | null;
  /** A later "Hoàn tác" put this edit's old values back. */
  undone: boolean;
  changes: VideoEditChange[];
};

/** "Video này được làm như thế nào" and "Lịch sử sửa" (api routes_video_story.py). */
export type VideoStory = {
  made: {
    by: string | null;
    at: string;
    via: string;
    /** Written by a member's own assistant over MCP: no cost to the team's AI. */
    free: boolean;
    group: string | null;
    mode: string;
    platform: string;
  };
  voices: { scene_id: number; label: string; source: string; voice: string }[];
  voice_sources: Record<string, number>;
  mixed_voices: boolean;
  music: { name: string | null; volume: number } | null;
  times: {
    created_at: string;
    rendered_at: string | null;
    minutes_to_render: number | null;
    render_seconds: number | null;
    last_edit_at: string | null;
    last_edit_by: string | null;
  };
  timeline: { at: string; kind: "created" | "job" | "review" | "edit"; text: string; by: string | null }[];
  history: VideoEditEntry[];
  /** The whole card as plain text, for "Sao chép hồ sơ video". */
  text: string;
};

/** Whether a part fits the others and its budget (api buildpc_compat): the rules warn, they never block. */
export type CompatStatus = "ok" | "warn" | "unknown";
export type Compat = {
  status: CompatStatus;
  rules: { code: string; status: CompatStatus; message: string; with_position: number | null }[];
};
/** A product offered for a part, in the order to show them (api …/candidates). */
export type BuildpcCandidate = Compat & { product_id: number; of_part: boolean; price: number };

/** One part of a Cấu hình of the Build PC series (api buildpc_config.payload). */
export type BuildpcSlot = {
  id: number;
  /** 1..8, the episode number. */
  position: number;
  part: string;
  label: string;
  /** Its share of the budget, VND. */
  planned: number;
  product: { id: number; name: string; price: number; image: string | null; variants_ambiguous: boolean } | null;
  /** A product typed in instead of one of the stock: its name and its deal price. Never with `product`. */
  manual: { name: string; price: number; url: string } | null;
  /** Which one it is, where the product's link sells several. */
  variant: string | null;
  /** Against the other chosen parts; null without a product. */
  compat: Compat | null;
  reference_price: number | null;
  video_id: number | null;
  /** What the list says of the episode made from this part: "Chưa render" or "Đã render"; null without a video. */
  video_state: string | null;
  /** The real state of the episode, in order: its file, then what needs a look (warn) and whether it is posted. */
  video_tags: { id: string; text: string; warn: boolean }[];
  /** The name the episode shows, shorter than the stock's product name; null without a video. */
  short_name: string | null;
};

export type BuildpcConfig = {
  id: number;
  name: string;
  platform: string;
  purpose: string;
  budget: number;
  knowledge_topic_id: number;
  created_by_id: number | null;
  can_edit: boolean;
  slots: BuildpcSlot[];
};

export type BuildpcConfigSummary = Pick<
  BuildpcConfig,
  "id" | "name" | "platform" | "purpose" | "budget" | "knowledge_topic_id" | "can_edit"
> & { chosen: number; made: number; total: number };

# UX Guidelines

## Interface Language

**UI language:** Vietnamese only. There is no i18n for the UI.

**Content language:** a separate per-video setting. It is `vi` in the MVP, and `en` comes later.
Do not confuse it with the UI language: the script, TTS voice, and knowledge rules follow the
content language.

**Tone:** short, plain Vietnamese for an internal team. Use action-verb buttons such as "Viết kịch
bản", "Render", "Tải MP4", "Thử lại", "Nhân bản".

**Errors:** every refusal and failed job shows a plain Vietnamese reason where it happened (at the
field, the scene, or the job banner); technical detail sits in a collapsed "Chi tiết lỗi".

## Narration keys

In "Giọng đọc" of Cài đặt › AI và nguồn tư liệu, the ElevenLabs, Gemini and VieNeu cards each keep the team's main key
("API key"; Gemini's is the one under "Ảnh AI") with "Key dự phòng" under it: the backup keys in the order they are
tried, each its name (renamed in place), "…" and its last four characters, "Lên" / "Xuống" / "Xoá" buttons, and a
name field (optional, "Key dự phòng N" when empty) with "Thêm key". A key a narration could not use (wrong, not
allowed, out of quota) shows its reason in red right under its row, with the Vietnam time and "Lời đọc đã tự chuyển
sang key kế tiếp"; the main key's shows above "Key dự phòng". The line goes once the key reads again. A key is never
shown again.

## ChatGPT and Claude connection

Cài đặt › Kết nối MCP (`/settings/mcp`, a tab of "Của tôi"; `/chatgpt` sends there) shows the copyable server URL, how to add it in
ChatGPT, Claude, Claude Code, Gemini CLI and Antigravity (with the copyable `claude mcp add` and `gemini mcp add` commands), and the current
member's connections, each named by its app, with scope, expiration in Vietnam time, and “Thu hồi kết nối”. An OAuth request
opens the same page with a consent card titled “Cho phép <app> kết nối?”, naming the member and the
callback's host (with a warning for Claude Code's loopback callback), explaining read/write access,
possible script/narration costs and expiry. “Cho phép kết nối” and “Từ chối” submit to the API
and return to the app. No credentials are displayed. Missing configuration or expired consent
shows the API's Vietnamese message; the page uses the existing Ant Design theme and PageHeader.

## App Look

One theme for every screen, in [web/src/app/theme.ts](../web/src/app/theme.ts): Ant Design in the
orange of the app's icon ([web/src/app/icon.svg](../web/src/app/icon.svg)), used as the icon uses
it, and kept for two jobs only so it still points at something: the main action and where you
are. Primary buttons are filled with that orange (`#F5551F`) with white on it; the selected menu
item is a light grey fill with the deeper orange of the same hue (`#C2410C`) as its text, the
colour used wherever the brand is text or a thin mark on white (links, tabs, switches, checkboxes,
the outline round a video being edited), since the icon's orange is too light for small text on
white. Anything informational (a running job, a note, an info banner) is a quiet slate blue
(`#3B6A9A`), never antd's default blue and never the brand. Components take colours from `COLORS`
there (or antd's tokens), never a hex value of their own.

The interface reads as a tool, not a template. A status is a small dot and a word
([StatusText](../web/src/components/StatusText.tsx)): grey for nothing yet, blue while a job
runs, dark grey when done, green once out or working, amber while waiting or needing a look, red
when failed. Tags are kept for what really is a tag (a track's topics, "Mặc định", a platform).
Details are joined with commas or set on lines of their own, never strung together with "·" (only text
the api writes keeps its own, such as the AI model "DeepSeek · deepseek-chat");
there are no all-caps labels and no decorative shadows (cards are told apart by their border);
alerts are for errors and warnings that block something, plain grey text for the rest; a screen's several yellow
warnings are one `WarningBox` (banned words of a field on one line, folded from three warnings; 2026-11-29), never a
yellow box each. An empty
thumbnail is a grey tile with an icon.

Every list's toolbar reads the same way: its search box first, then "Của tôi / Cả đội", then its filters, then its sort.
On a phone the Video list's filters sit behind one "Bộ lọc (N)" button (a drawer from the bottom); search and sort stay. A filter
is a [FilterSelect](../web/src/components/FilterSelect.tsx): typing searches its options (accents do not
matter), × clears it, and while empty it shows what "all" means ("Mọi Fanpage", "Cả đội").
"Xóa" is shown only to the maker; "Ngừng dùng" of a Page only to its owner. A post may be taken down
by its author or its Page owner (the API enforces the same rule); a teammate sees none, or, where a row keeps its buttons in fixed places, a greyed one saying why
("Chỉ người đăng bài này mới hủy hoặc xóa được"). A topic group's "Xoá nhóm" reads "(chỉ người tạo nhóm)" for others.

Every list of the team's work starts on the member's own: Video (its creator filter), Bài viết, Bài đăng (list and
calendar) and Jobs have "Của tôi / Cả đội" ([WhoseFilter](../web/src/components/WhoseFilter.tsx), with
counts where the whole list is loaded), and Quản lý kênh has "Trang của tôi / Tất cả". "Của tôi" is what the
member made; for a post or a comment, what is under a post they made or on a Page they own; for a job, what they
started. The loaded lists start on "Của tôi" once the member has a row there and on "Cả đội" before, so a newcomer
never opens an empty list; Jobs, read from the api a page at a time, starts on "Của tôi". "Cả đội"
always shows everyone's work. Shared libraries (Kho tư liệu, Thư viện nhạc, Kho kiến thức) are not filtered. The logo in the menu and on the sign-in page is that icon beside "Reels Studio". The app is installable (manifest and icons, no offline mode; the account menu's "Cài app lên điện thoại" explains how, [decision](decisions/2026-11-20-installable-pwa.md)). Beside the account (the menu's foot, under it on the rail, the phone header) a bell "Có gì mới" (a dot while something is new) opens the changes merged into the app, newest first: the headline in bold with "Mới" in the brand text colour when new, the detail in grey, then "Tính năng mới", "Sửa lỗi" or "Cải thiện", the time in Vietnam time and "bởi <name>"; "Đã xem" closes it and "Xem tất cả" goes to the page "Có gì mới" (menu, Tài nguyên: the same list in a card, with its "Hướng dẫn"). The changes are grouped under "Cập nhật <time>", one group per deploy. A change ends with "Thử ngay: <screen>" for the screens it changed (at most two) and "Xem hướng dẫn" when its PR wrote an in-app guide. The window opens by itself once per page load when something is new, never on that page. On "Tất cả hướng dẫn" a guide a change wrote in the last 7 days shows "Mới" beside its name, and a guide a change wrote opens with "Cập nhật cùng <change>, <time>" (the change links to "Có gì mới") ([decision](decisions/2026-11-26-whats-new-guides.md)). When a newer version goes live while a tab is open, a slate-blue bar across the top says "Đã có bản mới của Reels Studio. Tải lại trang để dùng bản mới." with "Tải lại" ([decision](decisions/2026-11-26-whats-new.md)). Every page behind
the login starts with the same header ([PageHeader](../web/src/components/PageHeader.tsx)): the
title with the page's main action on its right ("Tạo video", "Tải nhạc lên", "Thêm Fanpage"…), a
line saying what the page is for when it needs one, then its search and filters on one row;
lists and tables sit in white cards. The interface
font is Be Vietnam Pro (served by the app through `next/font`), radius 8 (12 on cards), controls
36 px high.

Forms open in a drawer from the right ([FormDrawer](../web/src/components/FormDrawer.tsx)), with
"Huỷ" and the main button at its bottom, so the page stays in view beside it, a long form scrolls
inside, and on a phone it takes the whole width: adding or editing a product, an affiliate
account, a Fanpage or its token, a member or a temporary password, a track, a text box style, a
plan idea, "Tạo video", "Nhân bản" / "Tạo bản TikTok", "Đăng", "Đổi mật khẩu" and "Sửa tên".
Dialogs that need the whole screen or are not forms stay centred dialogs: the photo and clip
editors, "Chọn từ kho ảnh/video", the text position, "Chọn nhạc từ thư viện", a plan's preview,
"Dán ảnh", the numbers of a Page or a post, and every yes/no confirmation.

## Shared entity actions

The same entity has the same applicable actions across its lists, cards and detail page. Secondary
actions may sit behind a compact menu or drawer, but permission and confirmation do not depend on
where the member opened them. Existing backend checks remain authoritative; a refused action says
why and does not report success.

- **Videos:** lists (including the group's Video tab), plan ideas, posting suggestions, Page content,
  queue items and affiliate follow-up expose a shared action drawer. It reads the current video
  on opening, then offers publishing and queue management when there is an MP4, download, cloning,
  TikTok variants, move and deletion as applicable. Only the maker moves/deletes, and a running job
  disables those actions. The list names the Page whose queue holds the video and its queue warning.
  The group list quietly refreshes every 5 seconds while busy, otherwise every minute while visible;
  all its views keep kind labels and MP4 warnings. TikTok suggestions also appear in the main table.
- **Approval:** the ready plan video's own page, list and plan cards (including Today) say "Duyệt".
  Opening it reads fresh data before showing the time and Page in a confirmation. An absent/past
  suggested time, missing/stale MP4, active job, unavailable own Page or duplicate MP4 refuses it
  with a reason, as does a video with script or MP4 warnings (open it and approve there) or one that was dropped.
  Approval first approves the MP4 (the review gate below), then sends the existing publish request with automatic
  comments, then reloads the surface. An ordinary video without a planned time uses "Đăng bài".
- **Review gate** ([decision](decisions/2026-11-26-review-gate.md)): a rendered video nobody approved reads "Chờ duyệt"
  (orange) in place of "Chờ đăng" on every list and card, "Đã bỏ" (grey) once dropped; the lists and a group's "Video" tab
  have a "Chờ duyệt" status filter, and "Video" in the menu carries an orange count of them. On the video page,
  "Đăng bài" opens with a review card above the MP4: its state ("Đã duyệt" with who, when and through which channel),
  the `blocker` and `warn` items, "✓ Duyệt" (disabled while a blocker stands or a job runs; with warnings it opens
  "Còn N mục chưa đạt" with "Vẫn duyệt" / "Huỷ"), "Bỏ video" (asks first) and "Khôi phục" on a dropped one. While it is
  not approved, "Đăng lên N nền tảng", "Tùy chọn đăng khác", the posting drawer's button and "Thêm vào hàng chờ" are
  disabled with "Cần duyệt video trước khi đăng". A new render sends the video back to "Chờ duyệt".
- **Strategy and beats** ([decision](decisions/2026-11-26-strategy-beats.md)): a video Muse wrote with beats has, in its
  left column, the "Chiến lược nội dung" card (the content type as a tag, "Đối tượng", "Nỗi đau" and "Lời hứa" saved when
  left) and the "Kịch bản theo nhịp" card, one row per beat: a coloured tag by type, its seconds (a button that opens the
  MP4 there), its text to edit in place, "Đổi hook" on a hook, "Gắn sản phẩm affiliate" on a call to act, and the QC
  items of its scenes. The scene cards, "Thêm cảnh", the scene-count banner and the title / kind row are not shown. The
  "Đăng bài" tab has a "Tiêu đề & caption" card under the review card. Other videos keep the scene editor.
- **Articles:** the list offers the detail page's publishing drawer and the maker's delete confirmation,
  side by side in one row ("Làm reel từ bài này" is on the detail page only). The table is `size="middle"` with
  48 px thumbnails so a 1440×900 screen shows 7 rows or more; "Số 48h" reads "—" (draft), "Chưa đo" (posted, under
  48 h) or the heart, comment and eye counts (reactions, comments, reach). Publishing loads Page options when
  opened; no request per list row.
- **Pages:** the dashboard reuses the card's token replacement and stop confirmation, and exposes
  the same account/owner and Page-logo controls through "Tài khoản và chủ Page". Token errors can be fixed in place.
- **Posts:** the posts table exposes affiliate-comment actions; a Page's content library can open
  the same metrics, insights, comments, check/take-down and failed-post retry controls. Affiliate
  follow-up opens each reel's comment and post actions. The author or Page owner can take a post down.
- **Media:** standalone and group libraries share the same manager, including search, kind/tag
  filters, multi-selection, batch moves/tag edits and the maker's item deletion. A group locks the
  root folder and keeps its own filters so they do not overwrite the Knowledge page's address.
  Uploads in the group still go into its linked folder. Folder-wide unlinking stays on the group.
- **Music:** every library picker shows source/license information (a warning when absent), and
  offers the same track editor without leaving the picker. Each form instance has unique field ids,
  and background refreshes keep unsaved edits. A late list response never replaces a newer reading.
- **Products:** product lists, suggestions and attached-product follow-up share edit, approval,
  failed-lookup recovery and maker-only deletion controls. Compact contexts fetch details on demand;
  editing returns approval to draft as before. The form's ids are unique per instance.
- **Jobs:** the log offers retry for a failed job and cancellation only when `can_cancel` says so
  (queued, or running but still waiting for a render machine). Retry confirms possible provider cost;
  the existing backend endpoints enqueue or cancel and the list refreshes in place.

## UI Rules

The rules every screen follows, checked in review. App Look above sets the look; these set the
behaviour. They adapt Vercel's [Web Interface
Guidelines](https://github.com/vercel-labs/web-interface-guidelines) to an internal Ant Design app
in Vietnamese. A screen's own section under Screens may make a named exception; nothing else does.

**Not a template.** The app looks made for this team, not generated. No decorative gradients, glows,
glass blur or illustrations (a phone mock's shade over the video or a colour picker's wheel is
not decoration); no emoji in labels, titles or messages (an icon from
`@ant-design/icons` where a mark is needed); no row of identical feature cards where a table or a
list says it better; no filler copy ("Chào mừng bạn!", "Khám phá ngay", "Mạnh mẽ và dễ dàng").
Density beats air: a screen shows the work, and a table is the default for anything with more than
two attributes per row.

**Copy.**

- Buttons say what happens, verb first, and name the thing when it is not obvious: "Lưu sản
  phẩm", "Tải MP4", never "OK", "Tiếp tục" or "Xác nhận" alone.
- Sentence case everywhere ("Tạo video mới", not "Tạo Video Mới"); no all-caps.
- An error says what went wrong and what to do next: "Token Fanpage đã hết hạn. Dán token mới trong
  Quản lý kênh.", not "Có lỗi xảy ra".
- Counts in numerals ("3 video"), the ellipsis is one character (`…`, never `...`), and a running
  state ends with it: "Đang tải…", "Đang render…".
- A text box's placeholder is a search hint, a short instruction or an example and ends with `…`
  ("Tìm theo tiêu đề…", "Ví dụ: 5 món ăn sáng ở Huế…"); a literal value (an email, a link, an
  account name) or a full sentence keeps its own ending. A select's empty choice ("Mọi trạng thái")
  is not a placeholder of this kind. A placeholder is never the only label.
- Talk to the member as "bạn" when a sentence needs a subject; the app never says "tôi".

**Numbers, dates and times.** Every date and time goes through the helpers in
[web/src/lib/api.ts](../web/src/lib/api.ts) (`formatDateTime` and its siblings), which use
`Intl` in `Asia/Ho_Chi_Minh`; no hand-built date strings. Money and large numbers use
`Intl.NumberFormat("vi-VN")`, and a decimal shown to the member has a comma, through
`formatDecimal` ("3,5 giây", "1,25×"), never `toFixed`. A column or row of numbers people compare is
`font-variant-numeric: tabular-nums`. A brand name, a code or an id never breaks across lines.

**States.** Every list, card and panel has all four:

- **Loading:** a skeleton or a spinner in the place the content will be, never a blank area or a
  page that jumps when the data lands. A button that starts a request shows `loading` on itself
  and stays enabled until the request starts.
- **Empty:** [EmptyState](../web/src/components/EmptyState.tsx) (antd's small drawing) with one line
  saying why it is empty and, when there is one, the action that fills it, named apart from the
  page's own button ("Làm video đầu tiên", "Viết bài đầu tiên", "Tải bài nhạc đầu tiên", "Nhập sản
  phẩm đầu tiên"); the name never contains the page button's, which a search by name would also match. A filtered list that is empty says the filter is
  why.
- **Error:** the plain Vietnamese reason where it happened, technical detail in a collapsed "Chi
  tiết lỗi" (see Interface Language), and "Thử lại" when retrying can help. A page that cannot be read at
  all says so in its place with "Thử lại" ("Không tải được video"), never an endless spinner. A list's
  background refresh that fails says nothing: only the load on opening (or a member's own action) shows an
  error, so an api that is down is said once, not on every refresh.
- **Refresh:** a list or page that follows the worker re-reads often (every few seconds) only while
  something on it is being made, written or posted, or while someone edits it; otherwise about once a
  minute (a video's page every 10 seconds), enough for teammates' new items and fresh numbers.
- **Long content:** titles, names and links truncate with an ellipsis (and a tooltip with the full
  text) or wrap; they never push a layout wider than the screen. Plan for one word and for 300
  characters.

**Forms.**

- Every control has a visible label (antd `Form.Item label`), or an `aria-label` where the layout
  truly has no room, like a search box with a search icon.
- Inputs use the right type: `type="url"` for links, `inputMode="numeric"` for numbers typed as
  text, `autoComplete` set on login fields and `"off"` on fields a password manager should leave
  alone (tokens, API keys). Paste is never blocked.
- Validation runs on submit and on blur, the message under the field; on submit the first field
  with an error gets the focus.
- A form that holds more than a minute of typing (a script, a prompt, a long caption) asks before
  it is closed with changes ("Bỏ các thay đổi chưa lưu?", "Bỏ thay đổi" or "Tiếp tục sửa"),
  whether by "Huỷ", the drawer's ×, a click outside or leaving the page (a link in the app, or
  closing or reloading the tab, where the browser asks). A drawer does it with FormDrawer's `guard`
  (its form, asked once a field was typed in); a box on a page with
  [useLeaveGuard](../web/src/lib/unsaved.ts). Today: "Tạo video", "Tạo bài viết", adding and
  editing a plan idea, and in Kho kiến thức the prompts, "Gợi ý tìm ảnh", "Từ cấm" and the plan
  prompt. A field that saves itself when left (a scene's texts, an article's caption) needs none.

**Destructive actions.** Deleting, taking down or revoking something asks first (a `Popconfirm`
for one row, a centred dialog that names the thing for anything larger), and the confirm button is
`danger` and says the act ("Xóa video", "Thu hồi"). An editor with its own undo ("Hoàn tác" in "Xem
trước") removes a layer, a sound or a scene at once instead, as the undo puts it back. Who may do it
is in App Look.

**Keyboard and focus.**

- Actions are `<Button>` and navigation is a `<Link>` (so Ctrl/Cmd+click opens a new tab); no
  clickable `<div>` or `<span>`. A row that opens something on click also has a real link or
  button in it. A card that opens something is one link: its title is a `<Link className="stretched-link">`
  inside a `.stretch-host` card (globals.css), so click, Ctrl/Cmd/middle click and right-click "Mở trong tab
  mới" work anywhere on it; chips and buttons inside it are their own links. A table row cannot be a link: it uses
  `rowLink` (lib/rowLink.ts, Ctrl/Cmd/Shift and middle click open a new tab) and its title cell is a real `<Link>`.
- Every interactive element shows a visible focus ring when reached by keyboard
  (`:focus-visible`). `outline: none` is allowed only with a replacement ring on the same element.
- An icon-only button has an `aria-label` and a `Tooltip` with the same words.
- A drag, a resize or a slider (the timeline playhead, the text position) also works from the
  keyboard (arrows, Home, End) and has a role and a label.
- `autoFocus` only on the single main field of a drawer or dialog, and not on a phone.

**Motion.** Movement is short (under 300 ms), animates `transform` and `opacity` only, never
`transition: all`, and stops or shrinks to a fade under `prefers-reduced-motion`. Ant Design's own
motion already does; the app's own movement is written in `globals.css` inside
`@media (prefers-reduced-motion: no-preference)` (the scene card's arrow). This covers the app's
own UI; the video's motion follows Video Template.

**Images.** An `<img>` has `width` and `height` (or a box with a fixed aspect ratio) so the page
does not jump while it loads, `alt` naming what it shows, or `alt=""` when the text beside it
already says it, and `loading="lazy"` below the first screen (the thumbnails of the video, article,
group video and media lists, the stock and group pickers). Long lists of thumbnails are
paginated or virtualised past about 50 items.

**Phone width.** Every screen works at 375 px wide with no sideways scroll of the page: toolbars
wrap, tables scroll inside their card, drawers take the full width (App Look) and touch targets
are at least 36 px.

**Choosing columns.** A table with "Cột" (a Page's "Nội dung" tab, Thống kê) opens one box ([ColumnPicker](../web/src/components/ColumnPicker.tsx)):
a search field, the columns grouped (Chi tiết về nội dung, Hiệu quả, Lượt tương tác), a handle to drag a column to
another place, and "Hủy" / "Áp dụng": nothing changes until "Áp dụng". The choice and the order are kept in this browser
(`page-content-columns`, `stats-columns-facebook`, `stats-columns-instagram`). A row of the "Nội dung" table has one "⋯"
menu: the video's actions, then "Mở reel trên Facebook", "Cập nhật view" and "Thao tác bài đăng…" (the drawer with the
analysis, comment and reel-link actions).

**One list of videos.** Every list of videos or posts (Video, a group's "Video" tab, "Nội dung" of a Page, Bài đăng, Affiliate's
videos) is built from the same parts in [components/videoList](../web/src/components/videoList/): the table
(`VideoTable`: the same paging, 5 rows a page until the member picks 10, 15, 20, 50 or 100 in "/ trang", kept on that browser for every such list, sideways scroll and empty state, size "middle" on a page and "small" in a card, and the row's
"⋮" menu in a **last column pinned to the right**, with no heading); the cells after the title (`useVideoColumns`: **Trạng
thái**: the status and where it is out, the kind tags, the Winner flag with "Tạo 3 biến thể", TikTok versions; **Số liệu**: "N
view", then "48h: x×, y% share", a dash before the first reading; **Tạo**: who and when; and, off until ticked in "Cột",
which keeps and orders them per list: ID, Nền tảng, Nhóm chủ đề, Loại nội dung, Sản phẩm, Page, Lịch đăng, View 48h and
Share/view, a dash when the video has none); the one grey line under the title (`videoDetails`); the card (`VideoCard`); and the search
box and "Thẻ | Bảng" switch. A screen adds only what is its own (Bài đăng's platform cells, Affiliate's products and comments,
"Nội dung"'s Facebook numbers). A table that shows posts, not videos, keeps its own number columns but not its own layout.

**Columns stay side by side.** Every column of a table that fills the page width has a `width`, and a cell's long text is
cut with "…" at a width in pixels (a line capped only in % counts at its full length when the browser sizes the columns,
and stretches its column far past the text). The spare width of a wide screen goes to one empty column before the "⋮" or
"Thao tác" column ([fillColumn](../web/src/components/fillColumn.ts), added by `VideoTable` itself; Thư viện nhạc and
Phân tích đối thủ add it too), never spread between the columns; on a narrow screen it is 0 wide.

**State in the URL.** A list page's search, filters, sort and tab are in the query string
(`?q=…&status=…`), so a link to a filtered list or a reload shows the same thing: Video, Bài viết,
Bài đăng (with "Danh sách | Lịch"), Jobs, Thành viên, Kho tư liệu, Thư viện nhạc, Quản lý kênh and
Affiliate (its tab too; changing tab clears the last tab's filters). A default is left out of the
address, and "Của tôi / Cả đội" is written only once picked, so the list still starts on the
member's own work. They are read with [useUrlChoice](../web/src/lib/urlState.ts), which replaces
the address in place (no new history entry, no request); a page using it renders inside a
`Suspense` boundary. A long table's page is there too (`?page=2`, `useUrlPage`), and any other
change to the address starts it on page 1 again. Kho kiến thức keeps the group shown and its tab
(`?group=…&tab=…`) with that tab's list filters (the Video tab's search, status and page, the
Backlog's search and pain group); choosing another group opens it on its Video tab without the last group's filters, and a
group opened earlier and hidden keeps its own (`useUrlChoiceIf`). A Page's dashboard keeps its
period, tab and the "Nội dung" table's sort and page. Thống kê keeps its period and platform, Tất cả hướng dẫn the guide shown (`?guide=`). Not in the address: a list inside a drawer,
dialog or picker (the plan day drawer's filters, the stock picker). Video's topic-group filter is
also remembered in the browser, and the address wins when both are there.

## Screens

Built:

- **Login** and **user management**. A row's actions: an active member has "Vô hiệu hoá", "Đặt mật khẩu tạm" (greyed
  out, its tooltip saying to disable first) and "Đăng xuất khỏi mọi thiết bị"; a disabled one "Kích hoạt lại" and
  "Đặt mật khẩu tạm"; the member's own row none. "Vô hiệu hoá" opens a centred dialog where the member's name is
  typed to confirm (the button waits for it), with an optional "Chuyển quyền sở hữu cho" (an active member who takes
  their Pages, topic groups, plan ideas and templates). "Thao tác gần nhất" says what was last done, by whom and
  when, in Vietnam time.
- **Tạo video** (on the video list): a grey strip on top holds what applies to the whole video, one row each, bold
  labels in a column (one above the other under 576 px): "Kiểu video" (not for "Từ video mẫu"), "Cách viết" ("AI
  viết kịch bản", "Từ video mẫu" or "Tự viết") and the topic group across the row (the member's own groups, those of
  the Pages they own and use, first under "Nhóm của tôi"; unless an idea or a group's "Tạo video" chose one, it
  starts on the group the member last made a video in, else on one of their own); below it the topic. Wherever a Page
  is picked to post or queue a video or an article, only the member's own Pages are offered (a teammate's Page is
  not: only a Page's owner posts to it); with none, the picker gives way to a line on how to get one ("Bạn chưa có
  Fanpage nào. Chỉ chủ Page mới đăng lên Page đó…", with "Mở Quản lý kênh"). "Đăng bài" starts on the member's own
  Page of the video's group, else on the Page of theirs they last posted to. The last group and Page are kept on the server by account, so they follow the member to
  any device and never come from a teammate. The footer has a
  line naming the provider and model that will write the script ("Viết bằng: <nhà cung cấp>, <model>.
  Đổi trong Cài đặt"), in red with a link when that provider is not set up, on the left and "Huỷ" and the main
  button on the right. When the group's 30-day plan has ideas not made yet, the dialog widens: they
  are a list on the left (day or "Backlog" and pain group under each), in groups with their count: "Hôm nay, ngày N",
  "Ngày tới" (the next 3 days with ideas, "Xem thêm" for the rest), "Ngày đã qua chưa làm" and
  "Backlog", so videos can be made ahead and their posts scheduled, and the topic and its
  details sit in a bordered panel on the right (stacked on a phone). Picking an idea marks it
  with an orange border and "Đã chọn", fills the topic and shows its day, pain group, pain and hook; picking it
  again or "Bỏ chọn" drops it. A typed topic that is nowhere in the plan gets a yellow note that does not block.
  "Tạo video" on an idea in Kho kiến thức (`/videos?plan_item=<id>`) and "Làm tiếp" open the dialog
  with that idea picked. "Cách viết" chooses "AI viết kịch bản" (the default) or "Tự viết".
  "Tự viết" makes the video with no AI call: every group can be picked (no "(chưa có prompt)"), the
  topic box is the title scene's block (its text, and "Đọc:" and "Tìm:" lines if any; it grows to 8
  rows), and "Kịch bản (không bắt buộc)" takes a pasted script. Its placeholder shows the format
  with two numbered scenes. On the label's row, at the right: the switch "Dùng AI chia cảnh" (off by
  default, its tooltip saying it is for a file with no "Đọc:" line and costs the model's price) and
  the button "Import .txt"; a file may also be dropped on the area. A formatted file fills both
  boxes; a raw one is pasted whole into the script box, or, with the switch on, a blue line "AI đang
  chia cảnh từ file…" with "Thôi, dán nguyên văn" waits for the job, the script box greyed out, and
  the AI's warnings then stay under the box in a yellow note "Cần soát lại sau khi AI chia cảnh"; a
  failure says why and pastes the file. Under the box, once there is a script: "Xem trước: N cảnh,
  khoảng S giây" and the warnings folded ("N cảnh báo (vẫn tạo được video)"); more than 12 scenes is
  a red "Kịch bản có N cảnh, tối đa 12" and "Tạo video" is greyed out, as while a split waits.
  Importing never creates a video. A yellow note says that no title options, caption, hashtags or
  safety self-review will come and that the member checks the content against the channel's safety
  rules. The provider line is hidden and the button reads "Tạo video". The video page opens with the
  scenes ready to edit; its context line ends ", nguồn: <file>" when one was imported. The title card
  says "Kịch bản tự viết, không qua AI", and "Nội dung đăng" shows a yellow warning in place of the
  AI's self-review.
  "Từ video mẫu" learns the script from a sample video: every group can be picked (the group's
  sample prompts have defaults) and the plan's ideas are not listed. "Cách làm" picks one of five
  ways, with what it does written under the choice: "Nhanh" (the default), "Hai bước tự động",
  "Duyệt phân tích trước", "Dùng mẫu đã học" and "Edit từ footage" (the member's own footage, cut
  by what is said and keeping its sound; no AI writes; it needs an ElevenLabs key with Speech to
  Text, and its source field reads "Footage", its topic field "Tiêu đề video", the title scene's
  text). The ways other than "Dùng mẫu đã học" take the sample under "Video mẫu":
  "Dán link" (TikTok, YouTube Shorts or a video file's link) or "Tải video lên" (a drop zone for one
  MP4, MOV or WebM, 100 MB and 3 minutes at most); "Dùng mẫu đã học" instead lists the samples
  learned before (link or file name, length, how many videos) and shows the chosen one's analysis.
  The topic field reads "Chủ đề hoặc yêu cầu cho video mới". The main button reads "Viết kịch bản",
  or "Phân tích video mẫu" for "Duyệt phân tích trước". "Tạo thêm video từ mẫu này" on a video page
  opens the dialog (`/videos?reference=<id>`) on "Dùng mẫu đã học" with that sample chosen.
- **Video list** (`/videos`): "Tạo video"; then, on one row, the search by title or topic and the filters:
  status (Cần làm: a draft older than 2 days, a failed job, an MP4 behind the edits, or a finished video not out
  on Facebook or TikTok; Nháp, Đang xử lý, Chờ đăng, Đã hẹn giờ, Đã đăng, Lỗi, MP4 cần render lại: the same
  choices as a group's "Video" tab, lib/videoStatus.ts), platform, Fanpage (any Page the video
  is out on or set for), topic group ("Sức khỏe (12)", its number of videos; remembered in the browser) and
  creator ("Của tôi" first, then the team; it starts on "Của tôi" once the member has made a video), each showing "Mọi trạng thái", "Mọi nền tảng", "Mọi Fanpage", "Mọi
  nhóm chủ đề" or "Cả đội" while empty; sort "Mới nhất" or "Nhiều view nhất". With a group chosen, a grey line
  under the filters counts its videos made this week (from Monday, Vietnam time): new, out, still drafts. Every card, row
  and video page (and a topic group's "Video" tab in Kho kiến thức) shows the video's kind as small tags: its
  "Loại nội dung" (blue, typed on the video page, see below), "Bản TikTok" for a TikTok version (a Facebook video,
  the default, has no platform tag), how its script came (AI viết, Tự viết, Từ video mẫu, Nhân bản, or the assistant that wrote it
  through MCP: "Muse (MCP)", "ChatGPT (MCP)", "Claude (MCP)", "Trợ lý AI (MCP)" when unknown),
  "Xuyên suốt" for a backdrop video and "Sản phẩm" (with a count above one) when products are attached; and
  "Đã đăng" as the icons of the platforms the video is out on (Facebook, TikTok, YouTube, Instagram, each in its
  colour, the name on hover), or "Chưa đăng" in grey when it is out nowhere: grey icons for the others read as
  posted or as buttons (screen review 2026-11-12). A TikTok version sits on its source's card (or row) as a small "TikTok" link
  with its status ("Nháp", "Đã đăng") that opens it, not on a card of its own; it gets its own card when a platform
  is chosen or its source is filtered out. A Facebook video at 3× its Page's median or more at 48 hours with no
  TikTok version shows "+ Tạo bản TikTok" there instead, opening its "Tạo bản TikTok" drawer. Two views, "Thẻ | Bảng" (remembered in the browser, one choice for every list of videos, "Thẻ" here until chosen); a click opens the video:
  - a grid of cards on their side (1 to 4 a row by width), equal in height. The 92 px thumbnail is
    left as it is (or a grey tile with an icon) but for one dark badge in its corner, as on a profile
    grid: the views ("12,4K", the latest readings of every live post added up) or the scheduled day.
    Beside it, top to bottom: the title (2 lines, in full on hover); the post's Page ("và N trang khác"
    for more, a long name cut and in full on hover) and "Đăng 03/11 07:00" or "Hẹn đăng 05/11 20:00"
    (the year only when it is not this one), or "Chưa đăng"; at 48 hours "N× trung vị" (orange and
    bold from 10×) and "N% share" (green once it reaches the goal); a warning on its own line (a job's
    "Render lại lỗi", "MP4 chưa cập nhật theo bản sửa"); then the status as a dot and a word, the api's
    `status_label` everywhere (Nháp / Chờ / Đang viết / Đang render… / Lỗi while there is no MP4 or a job runs; with
    an MP4, by its posting: "Chờ đăng" (dark grey), "Đã hẹn giờ" (amber), "Đã đăng" (green); "Xong" said nothing
    about posting, 2026-11-12) and on
    the right the creator and the day it was made; under them, small, the topic group and its plan day.
    The kind tags sit under the title with the "Đã đăng" icons on their right;
  - the table ("Bảng"), one row per video (2026-11-14): **Video** (small thumbnail, the title on up to two lines, and
    under it the Page and time of its post, "hẹn" while scheduled, or "Chưa đăng"), **Trạng thái** (the status, "Đã đăng" or
    "Đã hẹn giờ" and the platform icons on one line, the kind tags, TikTok versions and "Tạo bản TikTok" under it),
    **Số liệu** (the views, sortable, with the 48h multiple or "chưa đủ dữ liệu" and the share rate under it; "—" before
    the first reading) and **Tạo** (creator, day; the group and plan day under them), then the "⋮" button at the right end. "Cột" chooses and orders them (and more columns, off until ticked: ID, Nền tảng, Nhóm chủ đề, Loại nội dung, Sản phẩm, Page, Lịch đăng, View 48h, Share/view). Above the videos, one
  banner per topic group of the member's own (the groups their Pages in use post) whose plan has a today:
  "Kế hoạch <nhóm>, ngày N: hôm nay còn X/Y video" with "Làm tiếp" (the next idea not made), or green once
  all of today's ideas have a video. "Tạo video" lets any group be picked but suggests the plan's ideas only
  for the member's own groups.
- **Video editor** (`/videos/[id]`), updating itself while a job runs and while teammates edit.
  A **header fixed at the top** (2026-11-14), a white bar with a line under it (2026-11-28,
  [decision](decisions/2026-11-28-video-page-restyle.md); the article's page has the same one), holds, on its first
  row, a round back button (←, "Danh sách video" in its tooltip), the title on up to two lines (cut
  with "…", whole in a tooltip; its pencil stays beside the first), the status in a rounded chip, "Đang chỉnh sửa" and who else is here, then the actions: "Chỉnh sửa" or
  "Xong", "⋯", the photo helpers while a scene has no picture, "Xem trước" and "Render"/"Render lại" (the main
  button). Its second row is the progress line, a **QC chip** once the MP4 has QC ("QC: đạt" in green, "QC: N mục chưa
  đạt" in red or yellow; pressing it opens its popover), and, at its end, the render's state and summary (below).
  Under the header, scrolling away with the page: one **context card** with the topic, group and maker, "Loại nội
  dung" with the kind tags and where it is posted (for a video made from a plan idea, one line with the idea and
  "Chi tiết", which opens the rest) and, in the same card under a line, the folded "Video này được làm như thế
  nào", whose closed row sums up who wrote the script, where the narration comes from and the music; then the clone
  and TikTok-version notes.
  The progress line's steps are rounded chips.
  The status line ends "tạo bởi <member> lúc dd/mm/yyyy hh:mm". Under it, the **progress line** (2026-11-10):
  where the video stands, one step after another, each with a green tick (done), an orange mark (needs a look), a grey
  clock (not yet) or a spinner (a job on it), and its time: **Kịch bản** (when written), **Ảnh** ("5/7 cảnh" with a
  photo or clip), **Render** (when rendered; "MP4 cũ hơn bản sửa, render lại" in orange once the scenes changed
  since), **Đăng** (how many places it is out, the latest, the next scheduled; before that the 30-day plan's
  suggested time), **Affiliate** ("N sản phẩm", or "Chưa gắn sản phẩm" in orange) and, once a Facebook post is out,
  **48 giờ** (when its 48-hour numbers are read, then their views). A time within a day reads "12 phút trước" or
  "sau 3 giờ", otherwise dd/mm/yyyy hh:mm, all in Vietnam time, the full time on hover. Render, Đăng and 48 giờ open
  the "Đăng bài" tab; Affiliate opens the "Bình luận & Sản phẩm" tab, scrolled to "Sản phẩm Shopee".
  Under the progress line, "Loại nội dung": filled by the AI that writes the script (one of the team's types when
  one fits, 2026-11-10), empty for a script written by hand; a small field typed freely or picked from the types the
  team's videos already use (`GET /api/video-content-types`), saved on Enter, on picking or on leaving it, up to 40
  characters, then the kind tags and the "Đã đăng" icons.
  A video made "Từ video mẫu" has a "Video mẫu" card above the scenes: the sample's link (opens in a
  new tab) or file name, its length and the way chosen; the AI's analysis, the stills (a strip of
  small 9:16 pictures with their second, what the AI saw in each on hover) and the sample's words
  folded under "Lời thoại video mẫu". Before the script these show open; once it is written they fold
  under "Xem phân tích, khung hình và lời thoại". In "Duyệt phân tích trước" the analysis waits in a
  text box with "Viết kịch bản" (saves the edit, then writes; the header's "Viết kịch bản" is hidden
  meanwhile) and "Lưu phân tích". The card's header has "Tạo thêm video từ mẫu này" once the sample is
  analysed and a bin that deletes the sample after a confirmation (the videos made from it keep their
  scripts and clips; the card then says the sample was deleted).
  The header folds to its first row with the ⌃ button at its end ("Thu gọn đầu trang", ⌄ "Mở rộng đầu trang"): the
progress line, QC and the render's state hide, and a small pill beside the title still says what needs a look (the job
running or waiting, "<job> lỗi", "Còn N lỗi cần sửa"), unfolding the header on a click; nothing when all is well. The
fold is kept per member in this browser (2026-11-15, fold and split).
  The scenes fill the left column (60%). The right column (40%) is the side panel with three tabs, "Đăng bài",
"Bình luận & Sản phẩm" and "Thiết lập" (2026-11-14, video editor spec and engage tab), the panel has no scroll of its own and grows with the page, its tab row held just under the page header (2026-11-15). The tab row is a white card, its top level with the first block of the scenes' column.
A line between the two columns is dragged to share the width another way (a grip that stays in view, orange while
hovered or dragged; ← → keys move it, a double click or Enter goes back to 60/40), the scenes never under 420 px and the
panel never under 440 px, the share kept per member in this browser. The panel lays its tabs out by its own width: from
720 px the groups of "Thiết lập" and the blocks of "Bình luận & Sản phẩm" sit in two columns, and on "Đăng bài" the MP4
stops at 260 px with a post's buttons back beside its name (2026-11-15, fold and split). "Đăng bài" starts
with one status card (2026-11-14, publish panel spec; radius 12, a 1 px border, no shadow): a header (12 × 16 px
padding, a line under it) with where the video stands, a dot and a word, "Sẵn sàng đăng" green, a spinner and "Đang
đăng…" orange, "Đã đăng" green, "Đã đăng một phần" orange, "Đăng thất bại" red, "Đã hẹn giờ" green, each but the first
followed by "· dd/mm, hh:mm" in grey; without an MP4 "Sẵn sàng đăng?" and how to get one. Under it, the MP4 (2 parts of
the card's width to its facts' 3, with a 16 px gap, filling its column at 9:16, radius 12, its first frame, a white
44 px ▶ in its middle that opens it in a "Xem MP4" window with the
browser's controls and the listening volume, its length in a corner) beside "Video đã render xong" and "MP4 · N giây ·
1080×1920 · N MB · Tải MP4 · Render lại" ("Render lại" asks first; while it renders the platforms give way to a line
saying posting waits for the new MP4); in a card narrower than 400 px the MP4 (at most 200 px wide, centred) goes above. Then the platforms
as rows 6 px apart (34 px, radius 10, a 20 px square badge, the name and a ring at the end, nothing else; the row's hint
is its tooltip and its control's description; the whole row toggles its checkbox, kept in the DOM under the ring; a
picked row has a 2 px orange border on #fff2eb and a filled orange ring with a white ✓; Tab shows a 2 px orange
outline): all four are posted by the app, one after the other (one job per video at a time): Facebook to the
member's Page (a "Fanpage" select when they have several, also shown when only Instagram is picked) with the comment
written when the reel is live; Instagram to the Instagram account linked to that same Page (a line "Instagram:
@<username>", or "Page này chưa liên kết tài khoản Instagram Business" in amber, which blocks the button); TikTok
("Nháp vào hộp thư") as a draft to the inbox of the member's connected account (a select when several); YouTube Shorts
("Tải lên riêng tư") uploaded private to the member's connected channel, the Page's channel first (a select when
several), titled with the video's title. With "Hẹn giờ" Facebook and Instagram go at that time (Instagram's row then
says "Hẹn đăng lúc …" with "Hủy hẹn"); TikTok and YouTube still go at once, the time kept as YouTube's reminder. A
TikTok draft counts as done ("✓") once it is through (2026-11-19, Instagram through the Page); a YouTube private upload
does not any more: its row is amber (#fff8ed) "Riêng tư, chưa công khai" with "YouTube Studio ↗" and the line
"Trước khi công khai: kiểm tra Content ID trong YouTube Studio (mục Hạn chế / Bản quyền).", it is left out of "Đã đăng
lên X/Y", and a card with only that says "Chờ công khai trên YouTube" (2026-11-26,
[decision](decisions/2026-11-26-youtube-claimed-music.md)). A YouTube claim noted by hand turns the row red "✕ Bị chặn
(claim)" and lets YouTube be picked again; under the rows "Claim YouTube: <note>", who noted it and when, and "Đã xử
lý claim" (asks first), or, once the video has a YouTube post, "YouTube Studio báo claim Content ID? Ghi claim YouTube"
(a dialog with the note). The
posting drawer, with every platform's own options (a Page's queue, TikTok posted directly, a YouTube title, "Đã đăng
tay"), has no button on the card: it is
"Tùy chọn đăng khác" just under the card on "Đăng bài" (2026-11-15, MCP clip flow), which opens it there. The member's last pick is kept in the browser. "Đăng ngay" / "Hẹn giờ",
then a 40 px button "Đăng lên N nền tảng" ("Hẹn đăng lên N nền tảng", "Chọn nền tảng để đăng" and off with none) and
a grey note: the newest MP4 goes with the saved caption and hashtags, Facebook comments when the post is up (when
Facebook is picked and there is a pinned comment), several platforms go one by one with the page left open. Once
tried, the card says "Đã đăng lên X/Y nền tảng", "MP4 · N giây · Tải MP4", one row per platform (green #f1faf4: "✓
hh:mm", "Xem bài ↗", or "✓ Đã gửi nháp" for a TikTok draft; red #fef3f3: "✕ <why>" and "Thử lại"; a spinner and
"Đang đăng…" on its way; "Hẹn đăng lúc …" when scheduled, both on a line of their own under the platform's name with
the buttons starting under them; the sender of a TikTok post sent through the API gets "Kiểm tra TikTok" (a dialog
with what TikTok answers) and, on a draft, "Gửi lại" (asks first) on its green row, also under the post in "Đăng bài" ›
TikTok; a TikTok post whose job failed is a red row; a Facebook row keeps "Kiểm tra", "Sửa link reel" and
"Hủy đăng"/"Xóa"), "Bình luận ghim:" with "đang chờ…", "✓ đã đăng, nhớ ghim trên Facebook" (an app cannot pin it) or
"✕ không đăng được · Thử lại" and "+ Đăng thêm". Every Facebook post, cancelled and deleted ones
included, is under "Lịch sử bài Facebook (N)", folded. A red QC check asks before posting ("MP4 chưa đạt kiểm tra
chất lượng", "Vẫn đăng"); the checks themselves are in the header's **QC chip** popover. Under the card, each a block of its
own: "Nội dung đăng" (Caption, with "Copy caption + hashtag" in its title, which copies both wherever the hashtags
are typed; a hand-written video's "not reviewed by the AI" warning), then "Hashtag". The "Bình luận & Sản phẩm" tab
holds, in the same kind of blocks 12 px apart: "Bình luận" ("Copy ghim" in its title, which copies the
comment as it reads now; a one-line field "Dòng khảo sát", the comment's last line, empty for none; then "Xem
trước": the whole comment, the title, the scenes numbered from 1 and the survey line, in a grey box that follows
the line as it is typed, with a grey line "Tự cập nhật theo tiêu đề và các cảnh."; no template and no variable
buttons; a member's own change to the scenes that changes the comment shows the toast "Bình luận ghim đã được cập
nhật theo cảnh"; then "Bình luận thêm",
then the comment's posting state with "Bình luận ngay") and "Sản phẩm Shopee" (the AI's product ideas, the Shopee
suggestions and the approved products, whose links go after the pinned comment). While no product is attached, the
tab's name carries an orange dot. Every tab stays mounted while hidden, so what is typed survives a tab change. "Gợi ý nhạc" and "Rà soát an toàn của AI" are not shown. When "Đăng lên N nền
tảng" has gone through every platform a note shows fixed 16 px from the window's top right, 380 px wide (narrower on a
phone), radius 12, a soft shadow: a 4 px left edge, green when something went out and red when nothing did, "✓ Đã
đăng lên <platforms>" and, per failure, "<platform> lỗi: <why> · Thử lại" in orange, then "Xem chi tiết →" (to the
status card) and ✕ "Đóng"; it is a `status` when all went out, an `alert` otherwise, goes by itself after 8 seconds
when all went out and stays while something failed. Under "Bình luận ghim", "Bình luận thêm": a grey
line saying the Page writes them under the reel after the pinned one, in order, and that Facebook does not let an app
tag @ people, then each saved one as its own field "Bình luận 2", "Bình luận 3"… with a red bin "Bỏ bình luận N", and
"Thêm bình luận", which opens a box with "Lưu bình luận" and "Huỷ", "Tối đa 5 bình luận thêm" at five; a post's
comment line adds ", thêm N bình luận". Under them, "Bình luận aff tự động": a switch "Không đăng cho video
này" on the right, then per Page the video is or may be posted on a grey box with the Page's name, its state ("Tự
động: 2 bộ", "Chọn tay: 1 bộ", orange "Page đang tắt" / "Tắt cho video này") and a link "Bộ bình luận của Page"; a
multiple select of the Page's sets (empty: "Tự động (app chọn theo chủ đề và xoay vòng)", at most 3); and each
planned comment folded as "Aff 1 · <set> · N link · 5–10 phút sau bình luận món ăn cuối", opening on its full text;
then a line per live post ("Bài #N: đã đăng 1/2 bình luận aff, bình luận tiếp lúc 14:05"), its last error in orange,
and "Đăng aff ngay" on the right while not all are up. A Page's card on "Quản lý kênh" has a grey line linking to its
sets: "Bộ bình luận aff: 4/6 bộ dùng được, 2 bộ mỗi reel", "… đang tắt (6 bộ)" or "Chưa có bộ bình luận aff".
Affiliate's tab "Bộ bình luận" (after "Sản phẩm"): "Chọn Page" (the member's own Page first), the Page's state
(a green or orange "Đang bật" / "Đang tắt" and tags "10 bộ", "2 bộ mỗi bài", "10 link mỗi bình luận"), "Tạo tự động từ kho",
"Thêm bộ" and "Thiết lập" on the right, an info box on the timing and Facebook hiding many-link comments; then the sets
as cards (name and a Bật/Tắt switch; "x/10 sản phẩm" or orange "9/10 sản phẩm hợp lệ" with a "Ưu tiên N" tag, tags,
"Dùng N lần · gần nhất …", warnings; a footer with "Sửa" and "Xem trước" on the left, Nhân bản and Xoá icons on the
right; a switched-off set is dimmed) and a folded table of the group's products with "Tên ngắn", "Nhóm" and "Tags" edited in place. From 1100 px wide the panel is beside the scenes, stuck under the header
(its height measured, since it wraps) and scrolling on its own, while the scenes scroll with the page. Narrower than
1100 px the panel is a drawer from the right, opened by "Đăng bài / Thiết lập" in the header (the progress line's
steps open the status card or the products block on its tab, the QC chip its popover).
  "Thêm vào hàng chờ" (a Facebook video) opens a drawer with a reminder to watch the MP4 first, the Page
  ("Page của tôi cho nhóm “…”" by default, the Page last chosen when the member has no Page of that group, or any
  Page in use) and "Tự bình luận"; once queued, the button
  becomes "Trong hàng chờ của “Page”" (linking to Quản lý kênh), with the reason when it could not be
  scheduled and "Bỏ khỏi hàng chờ"; it comes back once the worker has scheduled the post.
  "Render" and "Tạo ảnh AI cho cảnh thiếu" sit in the fixed header (there is no bar at the bottom), whose second row
  counts the red reasons still blocking the render ("Còn N lỗi cần sửa") and scrolls to the first
  one when clicked, opening the scene that holds it. While a job runs, it says which one with
  a spinner and its running time ("Đang render video… 0:42 / khoảng 1:15", the estimate being the
  last render's time), or that it is queued, with "Hủy"; a render seen to finish says "Đã render
  xong MP4". With nothing running, it says how the MP4 stands ("Sẵn sàng render." before the first
  one, "Bản sửa chưa có trong MP4" in orange after an edit, else "MP4 đã theo bản mới nhất."), and
  beside that a summary (left out on a phone): content scenes, the length the scenes add up to, narration on or off, and
  the current MP4's length. Once there is an MP4 the button reads "Render lại". The editor has:
  - **View and edit mode**, for the whole page. A video already rendered or posted opens in view
    mode ("Xem"), so a stray click cannot change it: every scene field reads as plain text, and
    the title choice, scene move/delete/add, every photo and clip action, "Vị trí chữ", music
    and the "Thiết lập" tab are disabled. Still available: opening and closing scenes, playing
    previews and the MP4, "Tải MP4", "Nhân bản", "Chuyển sang nhóm khác", "Xóa", "Render", the "Đăng bài" tab and the
    post texts under "Nội dung đăng" (they are not part of the video). "Chỉnh sửa" beside
    "Nhân bản" unlocks the page, shown by "Đang chỉnh sửa" in grey by the title and a light
    orange outline round the scenes; fields still save one by one when left, so there is no "Huỷ".
    "Xong" saves the field being typed in and locks the page again, unless a save was refused
    (then a message points to the field). A video never rendered opens in edit mode. The mode is
    chosen when the page opens and is not stored;
  - **who else is here.** Under the title, "Đang ở đây:" and the avatars of the other members
    with the video open (not yourself; one per member, however many tabs). An avatar has a blue
    ring when that member is in "Chỉnh sửa", and its tooltip says "<name>, đang chỉnh sửa" or
    "đang xem". It updates within about 10 s, and a closed tab leaves at once. Pressing "Chỉnh
    sửa" while someone else is editing shows a warning naming them ("Bình đang chỉnh sửa video
    này…"), but still unlocks the page: nothing is locked, the last field saved wins;
  - **above the scenes, one toolbar row** (2026-11-14): "Tiêu đề" with a button showing the title in use and "N gợi
    ý", which opens the five options as radios with "Kịch bản viết bởi …" under them; then "Kiểu video" with its
    switch, the explanation in a tooltip. The row is a white card, each label above its control. Under it the scenes
    are one white card whose head holds "Cảnh tiêu đề + N cảnh", their total seconds, "N cảnh báo" in an amber pill, "Xáo lại
    cảnh", one button "Mở tất cả" that reads "Thu gọn tất cả" once every scene is open, and "Thêm cảnh";
  - **scene cards, one open at a time** (2026-11-14). Every card's title row is 44 px: the arrow, a small 9:16
    thumbnail of the preview with the scene's number on it ("T" for the title), "Cảnh N" (or "Cảnh tiêu đề"), its
    seconds, while closed its text on one line (without the `*` marks), a purple "MP3 tải lên" tag when the scene
    reads an uploaded file while others are read by the voice service, a status pill (red "N lỗi", amber "N cảnh
    báo" or green "Sẵn sàng") and "Xem từ cảnh này" (▷). The pill sits just before ▷, so every row's statuses make
    one column. A closed scene with nothing written on screen shows "Lời đọc: …" instead, or "(không có chữ)" when it
    reads nothing either. While the page can be edited, the title scene keeps the handle's room empty so its row lines
    up with the others. "Lên
    trên", "Xuống dưới" and "Xóa cảnh" show only on hover, keyboard focus or while the card is open (always on a
    touch screen). While the page can be edited, a content scene's row starts with a handle (⋮⋮, "Kéo để đổi thứ tự"):
    dragged onto another content scene's card, it takes that place and the ones between shift by one (a brand line
    on the card's top edge shows where it lands); the arrows stay for the keyboard. A click or Enter on the row opens the card and closes the one that was open, or closes it; only
    "Mở tất cả" opens several. On a scene's row ↑ and ↓ open the scene above or below; Ctrl+Enter (⌘+Enter) in an open
    card saves the field being typed in and opens the next scene. When the page opens, the first scene with a red
    reason is open, else on a draft the first scene, else none. "Thêm cảnh" opens the new scene. A closed card keeps
    its fields, so closing never loses text;
  - inside an open card, two columns (stacked when the card is narrower than 700 px, the picture first): the frame
    and its tools column on the left (416 px; the frame alone in view mode), the fields on the right: "Chữ trên màn
    hình" (a "?" beside it explains `*từ*` and line breaks) and "Lời đọc", one under the other, the narration once made as one line under it (the player, then "Lời đọc 3,7s → cảnh
    4,3s", amber when the narration lengthened the scene), then "Tải giọng lên" (a small button: an MP3 up to 20 MB
    read instead of the voice service; once uploaded a purple tag "Giọng tải lên: <file>", "Thay file giọng" and "Bỏ
    file" with a confirm, and the voice text's hint says it only times the captions), then "Giọng đọc của cảnh"
    (hidden while an uploaded file reads the scene) (the voice list of "Tùy chọn của
    video" with its Nghe thử, empty showing "Theo video" and cleared with ×; a voice picked here remakes only this
    scene's narration; 2026-11-15) while the video has narration; "Số giây", "Bắt đầu từ giây" (clip only) and "Từ khóa tìm
    ảnh" on one row; the blocking reasons, one red line each, then the warnings in one yellow box (2026-11-28):
    "N cảnh báo", then a group per field ("Chữ trên màn hình", "Lời đọc", "Số giây", "Từ khóa tìm ảnh", "Ảnh",
    "Clip", "Khác") with that field's one fix button and its banned words on one line "Từ cấm:" as gold tags (each
    word once); three or more start folded to "N cảnh báo ở <the fields>", and the header folds or opens it; then "Nâng cao: Prompt ảnh AI", folded (every scene, the
    title included; its "?" says to describe what is in the photo, in English, since the shared style is added). On
    the label's row of the text and the voice text a counter shows the words as typed (the `*` not counted), in yellow
    outside the script's lengths ([content.md](content.md): at most 10 words on a scene, 12 on the title; voice text
    8–15 words, 8–12 on the title); it never stops a save. The open card aims at 330 px;
  - **"Xem trước"** in the header, and "Xem từ cảnh này" (a play icon) on every scene card,
    play the video in the browser before any render, in a drawer from the right that leaves a strip
    of the page in sight and is laid out like a video editor: a tools column on the left ("Cảnh":
    the scene list; "Chữ & sticker": "Thêm chữ" and the stickers, each added to the scene shown from the
    playhead's second for 2 s, never to the title scene; "Âm thanh": every sound effect with "Nghe" and "Thêm"
    (added to the scene shown at the playhead), and "Bài nhạc bắt đầu từ giây" when the video has music; "Tự dựng":
    each "Mẫu dựng" (the app's "Gợi ý của app" first, then the members') with what it does and "Áp cho cả video"
    (undone with Ctrl+Z), and "Lưu video này thành mẫu"; "Góp ý":
    the notes in the order of the video (second, who, Chưa gửi / Chờ AI sửa / Đã sửa, the AI's answer, "Xoá") and
    "Nhờ AI sửa (N góp ý)", asked first since it costs one AI call; "Khung":
    the app frame and the safe zone; "Giọng
    đọc"), its panel beside it, the
    phone in the middle on grey, "Chỉnh cảnh N" on the right and the timeline along the bottom (up to
    1280 px wide "Chỉnh cảnh N" sits under the tools' panel; under 900 px they stack: phone, timeline,
    tools, panel, "Chỉnh cảnh N"). "Chỉnh cảnh N" holds everything about the scene shown, in folding
    sections: "Nội dung" (the scene card's own "Chữ trên màn hình" and "Lời đọc" fields), "Thời lượng và
    vị trí chữ" (below), "Ảnh của cảnh" / "Video của cảnh" (the card's upload, paste, Google, TikTok, "Chọn
    từ kho ▾" (Kho ảnh/video miễn phí, Đã dùng trong nhóm, Kho tư liệu), "Tìm ảnh" and "Tạo ảnh AI", with "Chỉnh khung" for a photo and
    "Xoá video" for a clip; the phone shows the picture) and, folded, "Tìm ảnh: từ khoá và prompt AI". These
    are the same fields as on the scene card and save the same way, so the card and the studio always agree.
    "Chữ & sticker (N)" lists the scene's layers; the one picked (on the phone or in the list) opens for its words,
    "Kiểu chữ", size, "Hiệu ứng vào", start and length, and "Xoá lớp". On the phone each layer shows for its own
    seconds as the render lays it on; while paused it is picked with a click (outlined) and dragged to a new place;
    Delete removes the picked layer instead of the scene, Esc lets it go. Every layer change can be undone.
    "Âm thanh (N)" sets "Nhạc ở cảnh này" (Theo video, Tắt nhạc, Nhạc nhỏ, Nhạc to; shown when the video has music)
    and lists the scene's sound effects, each with "Nghe", its second, its level and "Xoá"; also undone with Ctrl+Z.
    The keys and how to edit on the phone sit behind "Phím tắt" (?) in the timeline's header. Under the timeline
    "Góp ý tại 00:04,2: gõ rồi Enter" keeps a comment at the playhead's second (even in "Xem"); each shows as a dot
    on the ruler (yellow until answered, then green) that goes to its second. It plays each
    scene for its seconds (lengthened to fit its narration), the frame
    without text moving like the video's motion setting with the exact text box on top where the
    render puts it, clips from their start time, the video's transition (crossfade, cut or slide),
    the music from where that scene falls in the video (lowered while narration plays when ducking
    is on). Narration: the ElevenLabs MP3 when one was made for the current text (by a render or
    by "Tạo giọng ElevenLabs"), else the browser's own Vietnamese voice (free, at the video's speed). The
    "Giọng đọc" section picks the video's ElevenLabs voice with "Nghe thử" (the same choice as "Thiết lập";
    a new voice makes each scene's narration again), says how many scenes lack the MP3, and offers
    "Tạo giọng ElevenLabs cho N cảnh", which asks first (it costs credit once) and queues a job reading only
    those scenes. "Giọng tạm của trình duyệt", folded, lists the browser's Vietnamese voices, the most
    natural first (Edge's HoaiMy/NamMinh, then Google's), remembered in the browser, and suggests Edge
    when only robotic ones exist; a browser without a Vietnamese voice says so right under the button, not
    folded, and those scenes stay silent. The tap that opens the preview ("Xem trước", "Xem từ cảnh này") or
    plays it speaks a silent sentence first, since iOS Safari lets the browser's voice speak only when its first
    sentence starts inside a tap; the preview cancels the browser's voice only while it is speaking, as Safari
    can drop the next sentence otherwise. "Thời lượng và vị trí chữ" edits the scene being shown, saved at once as on its card (read-only
    until "Chỉnh sửa" and while a job runs): its seconds with "Tự khớp lời đọc" (typing them turns it off), the
    narration's length; for a clip, a two-handle "Đoạn clip" slider (the left end is "Bắt đầu từ giây", the
    span the scene's seconds at the clip's speed); and, while the preview is paused, the text box dragged
    on the phone itself, kept inside the safe zone as the render places it, for "Cảnh này" or "Mọi cảnh",
    with "Về vị trí chung". While paused and editable, the phone itself is edited: a double-click on the text box
    types its on-screen text in place (opened with it all chosen; leaving the field or Ctrl+Enter saves, Esc
    cancels); the box snaps to the frame's middle with a guide line; with a TikTok/Reels/Shorts frame on, a box
    under the app's right-hand buttons or caption is outlined in red with "Hộp chữ bị … che"; on a touch screen the
    box moves after a short hold, and a quick swipe across the phone changes scene. On the timeline a segment's
    right edge drags its seconds (1–10, by tenths; a double-click goes back to "Tự khớp lời đọc") and a content
    scene's segment drags to a new place. Under the scenes' track the timeline has a track each for what plays with
    them, named in a column at its left: "Chữ" (each scene's on-screen text across the scene), "Lớp" (each text
    or sticker layer for its seconds; a click goes to its first second), "Âm" (each sound effect while it is heard;
    a click goes to its second), "Giọng" (the
    narration from 0.2 s into its scene for the MP3's length; dashed, as "Giọng tạm", while only the browser's voice
    reads it), "Phụ đề" (only when the video's captions are on; never on the title scene) and "Nhạc" (the music's
    name across the video, only when it has music). A click on a block plays its scene (on "Nhạc", goes to that
    second). The "Cảnh" and "Chữ" tracks have a padlock: a locked "Cảnh" track keeps the seconds' edges, the
    reorder drag, the trim bar, [ ], "Tách cảnh", "Thêm cảnh" and "Xoá cảnh" out of reach; a locked "Chữ" track
    keeps the text box from moving or being typed over; a locked "Lớp" track takes no new layer and keeps the
    layers as they are. Locks are each member's own, per video, remembered in the
    browser, and "Chỉnh cảnh N" says when one is on. A scene with a clip gets a trim bar under the phone: the
    window moves the start, its ends set the start and the seconds, and the phone shows the frame being chosen. A
    toolbar beside the phone has "Hoàn tác" / "Làm lại" (also Ctrl+Z, Ctrl+Shift+Z or Ctrl+Y) for these changes, a
    new photo or clip, the video's "Chuyển cảnh", "Tách cảnh tại đầu phát" (S; the scene ends at the playhead, at
    least 1 s from either end, and the rest becomes a new silent scene without text showing the same photo or the
    clip from where the first part stops; it can be undone), "Thêm cảnh sau cảnh này" and "Xoá cảnh" (Delete; asked
    first; neither of the last two can be undone). Keys: Space plays or pauses, ← → change scene, [ ] take or add
    0.1 s. The video plays inside a phone with the chosen app's own
    screen drawn over it, "Khung ứng
    dụng": Reels (the default), TikTok, Shorts or "Không". Each is laid out like the app (top bar,
    right-hand buttons with counts, avatar, channel and follow button, the video's caption and
    hashtags on one line, the music's name, the navigation bar; Shorts' red progress line), with
    generic icons and the video's Page as the channel, so the member sees what each app covers.
    The choice is remembered in the browser. The switch "Hiện vùng an toàn" (remembered in the browser) shades what the apps cover in
    translucent red (top 190 px, bottom from 1480 px, the button column x ≥ 900, y 850–1600) and adds the video's safe zone as a
    yellow dashed box. While the video's logo is on, the channel's badge is laid over each scene by css where the renderer
    puts it (the content scenes; the title scene has none). The timeline has a ruler in whole seconds ("00:07"), one segment per scene as long
    as the scene with its picture repeated along it and "Cảnh N, Xs" on it (the current one
    outlined), and a playhead that follows the preview. A click on a segment plays that scene; a
    press or drag on the ruler or the playhead goes to that second and pauses there (← → on the
    focused playhead move 0.5 s, 1 s with Shift; Home and End go to the ends), and "Tiếp tục" plays
    on from there: the clip, the motion, the music and an ElevenLabs narration from that point, the
    browser's voice only from a scene's start (it cannot start mid-sentence). Its header holds the
    buttons (back to the start, previous scene, "Tạm dừng" / "Tiếp tục" ("Xem lại" at the end),
    next scene, the listening volume), the time ("00:01,5 / 00:08,0") and a zoom (1× fits the whole
    video, up to 8×; the track then scrolls and follows the playhead while playing). The scene list
    under "Cảnh" (name, text, seconds) also jumps. A note says it is close to the MP4 but not the MP4 (captions and the audio mix come
    only with a render). It is available in view mode too;
  - choose 1 of 5 titles (the toolbar's "Tiêu đề", which names the provider and model that wrote the script,
    "Kịch bản viết bởi …"); edit the title scene and every content scene (text with `*word*` in
    red, voice text, seconds, image prompt), add, delete, reorder; each field saves when left and
    shows "Đã lưu";
  - per scene a 182 × 324 frame (rounded 10 px) with its preview, or the reason there is none, in red; a scene with a
    clip has "Ảnh | Clip" above the frame, on "Clip" until another is picked, the clip playing muted while pointed at.
    Inside the frame, down its right edge and centred on its height, four 40 px white icon buttons, each named in a
    tooltip, shown while the frame is pointed at (or tapped, or one of them has the keyboard): "Xem" (the only one in
    view mode: a centred dialog with the scene large in its 9:16 frame, the photo as the render crops it or the clip
    looping the part the scene plays, muted, at its speed, and the exact text box where the render puts it, with a
    "Chữ trên màn hình" switch to hide it; a framed photo as "Khung ảnh" lays it), "Chỉnh khung" for a photo or "Cắt video" for a clip, "Sửa ảnh" for a photo
    or "Làm mờ vùng" for a clip, "Vị trí chữ", and for a clip "Xoá video" (✕, confirmed). Beside the frame, while
    editing, the picture's tools are a column of their own, always shown (222 px, #fcfbfa, two columns, 36 px
    buttons), in three groups with small grey capitals: "LẤY ẢNH" ("Tải lên", a dashed area, and "Dán link"; "Chọn
    từ kho" ▾), "TÌM ẢNH" (the source, e.g. "Pexels", with its arrow; "Google" and "TikTok") and "TẠO MỚI" ("Tạo
    ảnh AI" with its arrow, in orange). The buttons keep their full names ("Dán ảnh/link", "Tìm ảnh (Pexels)", "Tìm
    trên Google", "Tìm trên TikTok"). The studio's "Chỉnh cảnh N" shows the same tools under its picture, the short
    ones as icons. The dashed area takes a photo
    (JPG, PNG, WebP, 15 MB) or a clip (MP4, MOV, WebM, 50 MB) dropped on it or chosen, and a photo
    dragged straight from another tab (its address is read from the drop); a photo in place of a
    clip, or a clip in place of a photo, asks first ("Đổi" / "Huỷ"). "Dán ảnh/link" reads a copied
    photo or a link from the clipboard, or opens a box to paste into ("Dán ảnh hoặc video cho …",
    "Lấy về") when the browser does not allow it; Cmd/ Ctrl+V anywhere in the picture column outside
    a text field does the same. A link may be a photo's, a video file's or a TikTok video's; a video
    longer than 60 s keeps its first 60 s. "Tìm trên Google" opens Google Ảnh in a new tab, tall
    photos only, and "Tìm trên TikTok" TikTok's video search, to copy a photo or a video's link and
    paste it back; with more than one keyword each button first lists them ("… với từ khóa:", Google
    the Vietnamese then the English ones, TikTok the Vietnamese ones) and opens on the one picked. With the team's
    Chrome extension ("Reels Studio – Google Ảnh", `extension/`), "Tìm trên Google" also makes that scene the target
    of "Gửi ảnh vào Reels Studio: <cảnh>" on any image's right-click menu, which puts the photo on it like a pasted
    link; and the header shows "Lấy ảnh Google cho cảnh thiếu ảnh" beside "Tạo ảnh AI cho cảnh thiếu", which
    searches Google Ảnh for every scene without a photo or clip (its first two keywords) and puts the first usable
    result on each, then says how many it filled; a CAPTCHA stops it with a dialog
    saying to solve it in the Google tab and press again. Without the extension neither shows. Then
    one "Chọn từ kho ▾" button holding the three libraries, so the column stays short: "Kho ảnh/video miễn phí"
    (the stock picker), "Đã dùng trong nhóm" (a dialog of the photos and clips the group's other
    videos use, best match for the scene's keywords first, a search box that ignores accents, and
    "Dùng" on each, which copies it into the scene, asking first when the scene has a picture), "Tìm ảnh" with its source arrow,
    then "Tạo ảnh AI" ("Tạo lại ảnh AI" when the photo is already an AI one): an image job for this
    scene only, from its saved prompt, that replaces the scene's photo or clip, asking first when
    there is one; while it runs the button reads "Đang tạo ảnh AI…" and the job bar says "Tạo ảnh AI
    (1 cảnh)". Its arrow, like the one beside "Tạo ảnh AI cho cảnh thiếu", offers "Tạo bằng
    Cloudflare" / "Tạo bằng Gemini" for this press (one without a key is greyed out); the button
    itself uses the team's default;
  - **"Sửa ảnh"** (a photo, over the picture beside "Chỉnh khung", and in the studio's scene panel): a dialog with the
    photo on the left and two tabs. "Xóa vùng": the member drags (mouse or finger) to draw up to 10 red boxes over a
    logo, a watermark or a stray object, each with its own × and "Bỏ hết khung", then picks "Xóa nhanh (miễn phí,
    chạy trên máy chủ)" (LaMa, the default) or "Cloudflare" with an optional "what to paint there"; "Xóa vùng đã
    khoanh" is enabled once a box is drawn. "Sửa theo mô tả": a text box for what to change, with a warning that
    each edit costs Gemini; the button reads "Sửa ảnh". In "Xóa vùng", "Tìm chữ/logo tự động" runs a free job that
    finds writing on the photo and adds a box around each (the dialog follows the job and says what it found; a logo
    without letters is not found, and the member checks the boxes before erasing). Either queues an image_edit job: the card shows "Đang sửa
    ảnh…" and the job bar "Sửa ảnh (1 cảnh)". An edited photo shows "Ảnh đã sửa" under it, with "Khôi phục ảnh
    gốc" (asks first), which brings back the photo from before the first edit;
  - **"Làm mờ vùng"** (a clip, over the picture and in the studio's scene panel): a dialog with the scene's frame as
    the video shows it, where the member draws up to 10 boxes over a logo or channel name burned into the clip;
    "Lưu vùng mờ" saves them at once (no job) and the next render blurs them for the whole scene; the card says
    "Làm mờ N vùng trên video" and its previews show the blur. "Bỏ làm mờ" takes them away;
  - a photo pasted from a stock site's link (Shutterstock, Getty, iStock, Adobe Stock, 123RF, Dreamstime…) is kept,
    with a warning that its preview carries a watermark and needs a licence;
  - **listening volume** ("Âm lượng nghe"): a speaker button that mutes ("Tắt tiếng" / "Bật tiếng")
    and a slider from 0 to 100 % with the number beside it (arrows move it by 1, Page Up and Page Down by 10, Home
    and End to the ends), beside the preview's play buttons, under the MP4 in "Đăng bài",
    and in "Cắt video" once "Nghe tiếng gốc" is on. It is how loud this browser plays, never part of
    the video: it multiplies the video's own mix (music, narration, ducking keep their proportions),
    changes nothing rendered or posted, and is remembered per browser, the same level for every
    player. The MP4's own mute button moves it too. The browser's free voice takes a new level from
    its next scene. The plain audio players (narration of a scene, music, the music library) keep
    the browser's own volume control.
  - "Chỉnh khung" and "Cắt video" open in the middle of the screen, the picture on the left and its
    controls in labelled groups beside it (under it on a phone), so "Áp dụng" needs no scrolling; the
    other picture dialogs (Vị trí chữ, the paste box, Chọn từ kho) are centred too.
  - **"Khung ảnh"** (a content scene's photo on a slide video): under the picture, a small select "Tự động (what it
    does for this photo) / Lấp đầy khung / Cắt vuông, nền mờ / Giữ nguyên ảnh, nền mờ", saved at once; when the
    photo is cut square and is not square itself, a "Dịch khung vuông" slider (Trái–Phải or Trên–Dưới) moves the
    square, saved when it is let go. "Vị trí chữ" shows the photo above or below the box as the box crosses the
    frame's middle, and "Vị trí gốc" is where the framing puts the text. A framed photo that still looks soft at
    the frame's width warns "Ảnh mờ, nên thay ảnh khác" (a warning, never blocking).
  - **"Chỉnh khung"** (photo): a dialog that crops the photo to 9:16 with a "Phóng to" slider
    (1–4×), "Xoay 90°", "Lật ngang" and "Đặt lại"; dragging moves the photo under the frame. "Áp dụng" cuts
    it in the browser to a JPEG of at most 1080×1920 and stores it in place of the photo, keeping
    where it came from (Pixabay, an AI model…); a crop narrower than 1080 px warns that the photo
    will look soft. Cropping again starts from the cropped photo: picking the photo again is the
    way back. **"Cắt video"** (clip): a muted 9:16 player and a two-handle slider over the clip;
    dragging a handle shows its frame, "Xem thử" plays the chosen part only at the chosen speed,
    and the scene's length is the part divided by the speed, less the crossfades (0.2 s on each
    side with a neighbour). "Tốc độ clip" goes from 0,5× to 2× in steps of 0,25 (1× by default);
    changing it keeps the scene's seconds and moves the end of the part. A part longer than the
    clip left after the start warns that the last frame will hold, and can still be applied. A part
    shorter than 1 s or longer than 10 s cannot be applied. "Áp dụng" saves the start, the speed and
    the seconds together. Under "Tiếng gốc", "Nghe khi xem thử" plays the clip's sound in the dialog, and
    "Giữ tiếng gốc khi xuất video" keeps it in the MP4 (saved with "Áp dụng"; refused for a clip without
    sound), with a note: the MP4 has the clip's sound, and captions follow the clip's words when it has
    them, or the MP4 does not use it. The studio's preview plays a kept sound too, at the listener's level;
    with narration on, a note says the scene may last longer to fit it;
  - per scene with text and a picture, "Vị trí chữ" ("Vị trí chữ (riêng)" once the scene has a place
    of its own) opens a dialog: the frame without text at a quarter size, the platforms' covered
    areas darkened and the video's safe zone dashed (see "Vùng an toàn" below), and the exact box image dragged
    with the mouse or the arrow keys (10 px a press); the box stops at the zone's edges, and a box
    wider than the zone stays centred across. Buttons: "Vị trí gốc" (back to the template's place),
    "Lưu cho cảnh này", "Lưu cho mọi cảnh" (the video's place for every content scene without one of
    its own), "Bỏ vị trí riêng của cảnh này" and "Đưa vị trí chung về gốc". The title scene's dialog
    moves only up and down and has "Lưu"; it is also the thumbnail. Captions stay on their floor, and go just over
    a box still on screen where they would land;
  - the header's QC chip ("QC: đạt" or "QC: N mục chưa đạt") opens a popover with the automatic QC, each check's label
    and measure in green, yellow or red and what to do ("Nên sửa rồi render lại trước khi đăng." / "Đăng được, nhưng
    nên xem lại."). It is advice: with a red check "Đăng bài" still works, after a confirmation ("MP4 chưa đạt kiểm
    tra chất lượng", "Vẫn đăng");
  - a "Cảnh động" shows its status under the picture: "Đang dựng cảnh động" while its job runs, then
    "Cảnh động, N giây". It is changed through the assistant; another photo or clip replaces it as usual;
  - a photo picked by "Tự tìm ảnh" is not marked on the card any more (2026-11-14, video editor spec: no "Tự chọn,
    kiểm tra lại", no "Giữ ảnh này"); the api still records the pick;
  - per scene (title included) a "Từ khóa tìm ảnh" field and two Pixabay buttons: "Chọn từ
    Pixabay" opens a dialog with the scene's first keyword already searched (editable, Enter
    searches again), the scene's keywords as chips under the box (the source's language first; a tap
    searches it), the filters "Hướng ảnh" (Dọc, the default | Vuông | Tất cả) and "Ẩn ảnh đã dùng
    trong video này" (on by default; any change searches again; photos too small for the frame are
    always left out), and every result as a grid of 9:16 tiles, each photo cropped as the render
    will crop it, that fits the screen (two columns on a phone); clicking one stores it for the scene, closes the dialog and puts the keyword that found
    it first in the scene's keywords. "Tìm ảnh" (with its source, e.g. "Tìm ảnh (Pexels)") takes
    the next result for the saved keywords from the source named on the button (Pexels, or the first
    source offered when Pexels is not, until another is picked from the arrow menu beside it). The
    picker opens on Pexels the same way. The picker's source tab stays as chosen while the page
    polls. Each scene shows its own spinner and the api's
    message word for word; without keywords it also points to the keyword field. The dialog (now
    "Chọn từ kho ảnh/video") has an "Ảnh | Video" switch when a source offers clips: "Video" lists
    vertical stock clips from Pexels and Pixabay (English keyword first) as 9:16 stills with their
    length, playing muted when pointed at; clicking one stores it as the scene's clip, like
    an uploaded clip, in place of its photo or clip. Sources turned off on AI và nguồn tư liệu are left out;
  - blocking reasons in red at the scene, warnings in yellow; a scene with neither a photo nor photo
    keywords (a script can leave them out) warns "Cảnh chưa có từ khóa tìm ảnh"; "Render" is disabled until nothing
    blocks;
  - once a render has made a scene's narration, its player, length, and the lengthened scene;
  - the "Thiết lập" tab, every change saved at once. "Logo" comes first, two rows on a light brand tint: "Logo", the
    "Gắn logo vào video" switch (greyed until the channel has a logo), then "Vị trí & cỡ" while the logo is on (else
    "Trừ cảnh tiêu đề" in grey, or "Chọn kênh để gắn logo" until a channel is chosen) and "Đang gắn"/"Chưa gắn" at the
    right. "Vị trí & cỡ" opens a dialog: the first content scene with its text at a quarter size, the safe zone dashed,
    the badge dragged (mouse, touch or arrow keys, 10 px a press) inside it, a "Cỡ" slider (80–240 px), "Đặt lại vị
    trí" (back to the usual place and size) and "Lưu"; one place for the whole video. Under the Logo card, "Vùng an
    toàn" picks "TikTok, Facebook" (the default) or "Mọi nền tảng", with a line saying what it changes; then "Kênh" (the
    video's channel among the member's own, locked once the video is posted) with "Quản lý kênh →" on the same row.
    The other groups are panels that open and close, several
    at once, remembered per member in the browser ("Âm thanh" open the first time); a closed one shows its values in
    grey beside its name ("Có giọng đọc, 100%", "Wind hill, 25%", "Mờ dần, Zoom vào, Mạnh", "Không hộp, Cỡ nhỏ, Phụ
    đề tắt"). At the panel's foot, kept in view: "Đổi giọng hoặc tốc độ thì lần render sau tạo lại lời đọc (tốn ký
    tự)." and the link to Cài đặt › Thiết lập mặc định. "Âm thanh" puts one control per row, its label on the left
    (92 px) and any explanation behind an ⓘ: "Đọc lời" (the switch beside the voice and "Nghe thử"), "Tốc độ" (the
    slider with its value beside it), "Âm lượng giọng", "Nghỉ sau lời" (0,4 / 0,7 / 1 giây); Cài đặt › Thiết lập mặc
    định keeps the stacked card. While scenes read uploaded MP3s, a note on top of "Âm thanh" says so (blue; amber
    "Trộn 2 nguồn giọng" when the service reads the others), that voice and speed do not change those files, and
    offers the maker "Bỏ tất cả file, dùng giọng dịch vụ" (confirmed); with every scene on a file the voice and
    "Tốc độ" rows are hidden. The closed row then reads "MP3 tải lên N cảnh" or "Trộn giọng: MP3 a, dịch vụ b
    cảnh". Changing the voice or speed once narration was made shows under the rows how many scenes the next render
    reads again (and, for the speed, about how long the video becomes), with "Hoàn tác". In "Chữ & phụ đề" the style cards are 56 px, on one row that scrolls sideways.
    The groups: "Âm thanh" (narration on/off, the
    voice picked from the ElevenLabs account's voices, and VieNeu's, Gemini's and Google's once their key is set (Gemini's
    is the key that makes AI photos), grouped "ElevenLabs", "VieNeu", "Gemini" and "Google" when two or more have voices,
    with "Nghe thử" playing ElevenLabs' free sample (VieNeu, Gemini and Google voices have none), the
    "Tốc độ đọc" slider (0,70× to 1,30×, marked Chậm/Vừa/Nhanh), voice level, "Nhỏ nhạc khi có giọng đọc"); the music card (from the library
    ("Chọn từ thư viện", filtered by topic, mood, and name) or an uploaded MP3, optionally saved to
    the library with its topics and mood, with a volume slider); "Hình ảnh" (Chuyển cảnh: Mờ dần,
    Cắt thẳng, Trượt, Phóng qua, Nháy sáng, Chớp đen, Nhoè lia, Lướt mượt; Chuyển động ảnh: Zoom vào, Zoom
    ra, Lia ngang, Đứng yên, Ken Burns chéo, Lia dọc, Cầm tay, Đẩy nhanh; Độ zoom: Nhẹ, Vừa, Mạnh, Cực mạnh,
    disabled while the motion is Đứng yên, with "Ảnh độ phân giải thấp có thể bị vỡ." under Cực mạnh; each
    choice says what it looks like in a tooltip, and the eight choices wrap onto more lines at phone width); "Chữ & phụ đề" (a "Chỉnh chữ cho" switch at the top, Các cảnh or Tiêu đề: Tiêu đề shows
    "Tiêu đề giống các cảnh", ticked by default (and unticked, with the yellow box, for a video made
    with the older "Hộp vàng"); unticking starts the title's own look from the scenes' and shows the
    same cards and colour rows for the title only; ticking it again drops the title's look; the
    captions are shown under Các cảnh only, with a note that the title is the thumbnail. For each, the
    Kiểu hộp chữ chosen from small 9:16 previews, every card the same width with its preview on top
    and a one-line name under it (a long name is cut with "…" and shown whole in a tooltip): Không
    hộp, then, when the box in use matches no team style (an AI suggestion, an app style such as the yellow box, or
    colours changed since), a chosen "Đang dùng" card drawn in its colours with "Màu riêng, chưa có trong kiểu chung
    của đội." (or "Kiểu có sẵn của app, …") and "Lưu thành kiểu của đội" under the cards, opening "Thêm kiểu hộp chữ"
    on those colours, then the team's own box styles, then a "Thêm kiểu" card with a dashed "+" preview, opening "Thêm kiểu hộp chữ" (Tên kiểu, Màu nền
    hộp, Độ trong của hộp: Đặc, Hơi trong, Trong, Rất trong, Không nền; Màu chữ; Màu chữ đánh dấu, with a live sample and the
    readability warnings); a new style is picked at once; under the cards the picked style's name with
    "Sửa kiểu" and "Xoá kiểu" (confirmed: "Video đã dùng kiểu này vẫn giữ màu của nó."); the styles are
    shared by the whole team and a video keeps a copy of the colours, so editing or deleting a style
    never changes a video; then three colour rows, Màu chữ, Màu chữ đánh dấu and Màu nền hộp (Màu viền chữ for
    Không hộp), each with Theo kiểu, eight swatches (Trắng, Đen, Vàng, Đỏ, Cam, Xanh lá, Xanh dương,
    Hồng) and "Tuỳ chỉnh" opening a colour picker; a faint pair is allowed with a warning under the
    rows ("Chữ khó đọc trên nền hộp này. …"); Độ trong của hộp (Theo kiểu, Đặc, Hơi trong, Trong, Rất trong, Không nền) while
    the style has a box, Không nền turning the box colour row into Màu viền chữ; these rows change only the video (or the defaults), not the team style, whose card
    is then no longer marked; picking Không hộp puts the box colour and opacity back to Theo kiểu;
    Phụ đề theo giọng đọc: Tắt, Từng cụm, Từng từ, greyed out while narration is off); and a line linking
    to the member's defaults ("Video mới lấy mặc định của người tạo…"). There is no button to take the
    defaults back (removed 2026-11-08). A new video starts with its maker's defaults (their own, or the
    app's built-in ones while they have none); a clone with its source's. MP4 player, "Tải MP4", and the render time are on "Đăng bài";
  - post content (caption, hashtags, affiliates, pinned comment, music suggestions) with copy
    buttons, and Claude's self-review list. On a Facebook video, "Sản phẩm gợi ý từ Shopee" lists
    Shopee's products for each product idea (photo, price, stars, sales, shop type, commission and
    money per order) with "Chọn", "Tìm sản phẩm" / "Tìm lại", and links to Shopee Affiliate's own
    search when there is nothing yet. Under them, "Dán link aff Shopee" takes the links copied from
    Shopee Affiliate's "Lấy link" (one per line) and lists them as "Link đã dán": read by the worker
    when the team has an App ID ("Đang lấy thông tin từ Shopee…"), otherwise "Chưa có thông tin sản
    phẩm" with "Sửa thông tin", the product form, until it meets the rules and offers "Chọn". The
    products picker shows only the video's platform's products;
  - "Tạo bản TikTok" (on a Facebook video) opens "Nhân bản" with a TikTok request filled in; the
    new video is tagged "TikTok" (on the list it sits on its source's card, see above) and both pages link
    to each other: "Bản TikTok: …" on the Facebook video, "Bản Facebook gốc: …" on the TikTok version (the two
    usually share a title, so the label says where the link goes). The TikTok version is optional: any video's own MP4
    goes to TikTok from "Đăng bài" too. "Đăng bài" › TikTok (any video) has
    copy buttons, the cart's products, a checklist, "Đăng lên TikTok" (one of the member's own connected
    TikTok accounts, "Nháp" by default or "Đăng thẳng" with a privacy level and the note that until TikTok
    approves the app only "Chỉ mình tôi" on a private account works; disabled without an MP4 or while a job
    runs) and "Đã đăng tay" (one of the member's TikTok accounts and the post's link), with the posts below:
    one sent through the API is tagged "Nháp TikTok" or "Đăng thẳng" (and "Đang gửi" until TikTok has it), and
    once it is on TikTok its sender gets a box to paste its link. On a Facebook video the cart line instead says its
    products are Shopee's, the cart is set in TikTok's app, and "Tạo bản TikTok" gives TikTok its own script;
  - "Đăng bài" in the MP4 card, on every video, opens one drawer whose tabs are the platforms the MP4 may go to, each
    with how many posts it has ("YouTube Shorts (1)"), opening on the video's own platform (on Facebook when a
    suggestion's "Đăng" opened it): Facebook (below, with "Thêm vào hàng chờ" under its form; the drawer's own "Đăng"
    button belongs to this tab only), TikTok (above), YouTube Shorts and Instagram Reels ("Tải MP4", "Copy caption +
    hashtag", then the post's link and "Ghi bài đã đăng", with the posts below and a delete for the member who
    recorded each). YouTube Shorts starts with "Tải lên YouTube (riêng tư)": a select of the member's connected
    channels (the Page's first), "Tiêu đề YouTube" (100 characters, counted), "Dự định công khai lúc" (a
    `datetime-local` in Vietnam time, the Facebook time ahead or the next 07:00/11:00/18:00) and the primary button
    "Tải lên YouTube"; with no channel connected, one warning line says to press "Kết nối YouTube" on Cài đặt › Tài khoản và kênh. An
    upload's line says "Đang tải lên YouTube…", then "Đã tải lên riêng tư · nhớ công khai lúc dd/mm/yyyy hh:mm" with
    "Mở YouTube Studio ↗", then its "Xem bài" once YouTube shows it public. Quản lý kênh's YouTube list has "Kết nối
    YouTube" beside its heading, each channel's state ("Đã kết nối (tên)", "Cần kết nối lại", "Chưa kết nối") and
    "Ngắt kết nối" for the member who connected it; a Page's owner picks its YouTube channel under its TikTok account. Under the MP4, "Bài đăng của video" lists the posts on every
    platform: TikTok's and the hand-recorded ones as a line with "Xem bài", Facebook's with their actions. On
    `/videos` a card says "+ TikTok, YouTube" beside its platform when its own MP4 is out elsewhere, and a Facebook
    video already on TikTok is not offered a TikTok version;
  - Facebook in "Đăng bài": the Fanpage, each shown as "<Page>, <its owner>" (a sole Page is chosen by itself), "Đăng ngay" or "Hẹn giờ" (at least 15 minutes
    ahead, within 29 days, typed in Vietnam time whatever the browser's time zone; after a post it is back on "Đăng ngay").
    A video of the 30-day plan opens on "Hẹn giờ" at the time the plan suggests (its day, at the group's posting
    time for its place in the day), said under the field. Its "Đăng" is disabled while the MP4 is out of date or the Page holds this
    very MP4, and it warns when the Page keeps an older post of the video. The pinned comment stays manual;
  - the "Bài đăng của video" card lists every post, newest first: its status, Fanpage, who posted it,
    the scheduled time or "Xem Reel", who cancelled or deleted it and when ("trên Facebook" when a check
    found it so), with "Kiểm tra" for a post on Facebook (reads it again after a change in Meta Business
    Suite), "Hủy đăng" for a post not yet public and "Xóa" for a public one, each with a confirmation,
    and a public post's numbers as on "Bài đăng" (without "Cập nhật view");
  - "Nhân bản", "Hủy" for a queued job, "Thử lại" for a failed one, "Xóa".
- **Kho kiến thức** (`/knowledge`): two columns (stacked on a phone). On the left, a narrow card "Nhóm
  chủ đề" that stays in view while the page scrolls when the columns sit side by side (stacked on a phone it
  scrolls away with the page, so it never covers the group): one line per topic group with its video count and
  "Chưa có prompt" when it has none, "Của tôi" before the count on the groups of the member's own Pages (the chosen line highlighted with an orange left edge, the first
  group chosen on arrival), and under them a small field with a "+" button ("Thêm nhóm"; the new group
  is opened). On the right, the chosen group: its name as a heading with a pencil ("Đổi tên", renamed in
  place with "Lưu tên" / "Huỷ", Esc cancels), a line "N video, K prompt đã sửa" (and that it cannot
  make videos without a script prompt), and "⋯" holding "Xoá nhóm" (disabled while the group has
  videos, then a confirmation). Beside "⋯", the group's maker has the switch "Cho cả đội sửa" (on by default);
  a group with no known maker shows "Nhận nhóm" instead. With the switch off, another member reads ", chỉ <người
  tạo> sửa được nhóm này" in the line under the name, has no "Đổi tên", and finds Prompt, Từ cấm/ảnh/giọng and
  Mẫu dựng read-only ("Lịch sử" still opens, without "Khôi phục"); the Video tab and "Tạo video" stay as they are,
  and a change tried on the plan tab is refused with the same reason. Groups opened once stay loaded, so unsaved text in one survives opening
  another. A new group starts empty, and "Tạo video" cannot pick a group without a script prompt. The
  group is chosen in "Tạo video"; a clone keeps its source's group. Tabs, the group opening on "Video":
  - "Video (N)": the group's videos newest first, as "Thẻ | Bảng" (remembered in the browser, one choice for every
    list of videos, "Bảng" here until chosen), the same table and the same card as the Video list (see "One list of
    videos" above; the card leaves out the group, which is this one); a video without numbers shows "—", never 0. A search over title and
    topic that ignores accents and a status filter (every choice of the video list's but "Cần làm", each with its
    count in the group, listed even when empty), both kept when switching, and "Tạo video", which
    opens "Tạo video" on `/videos` with this group chosen (hidden while the group has no script prompt). The
    video's maker has a red bin on each row and card ("Xóa video <title>"), confirmed as on the video page;
    others see none;
  - "Tư liệu": the team's one Kho tư liệu on the folder the group links (subfolders included), not a library of its
    own. Linked: "Thư mục <folder>, N tư liệu", "Tải ảnh vào thư mục này" (the upload card of `/media` with the
    folder fixed), "Mở trong Kho tư liệu" (a link to `/media?folder=…`), "Đổi thư mục", "Bỏ liên kết" (asked first;
    the items stay in the library) and the cards with "Chuyển thư mục". Not linked: an empty state with "Liên kết
    thư mục", a dialog with the folder tree (a parent links everything below it; a folder another group links is shown with its group and cannot
    be picked; typing a new name creates it). Linking is an edit of the group, so it follows "Cho cả đội sửa";
  - "Prompt": the six prompts listed on the left (Viết kịch bản, Nhân bản, Học từ video mẫu, Phân tích
    video mẫu, Sửa theo góp ý, Viết bài), each tagged "Đã sửa", "Mặc định" or "Trống", and the chosen
    one edited on the right with "Lưu", and "Lịch sử" on the card's title (see "Edit history" below; there is
    no "Khôi phục mặc định": the app's default is a version in the history); text typed in one and not saved
    survives choosing another;
  - "Cài đặt nhóm" (the old "Từ cấm, ảnh & giọng" and "Mẫu dựng" tabs together; an old `?tab=templates` link opens
    it), each card with "Lịch sử" on its title, in two headed parts with a grey line under each heading:
    - "Viết kịch bản & tìm ảnh" (what the AI reads when it writes the group's scripts and finds photos): the banned
      words with "Lưu từ cấm" beside "Gợi ý tìm ảnh" with "Lưu gợi ý" and "Thứ tự nguồn ảnh";
    - "Video mới của nhóm" (what every new video of the group starts with, over its maker's Thiết lập mặc định): on
      the left "Kiểu video của nhóm" (three radios: "Slide ảnh", "Video xuyên suốt", "Xen kẽ theo ngày (ngày lẻ:
      xuyên suốt, ngày chẵn: slide)", "Slide ảnh" for a new group; on "Xen kẽ" a grey line "Hôm nay (giờ Việt Nam):
      …") with "Lưu kiểu video", the switches "Không dùng cảnh có người" and "Cảnh kết Theo dõi & Chia sẻ" (each saved
      when turned, with a grey line on what it does; the outro's says it replaces the script's closing call to action
      (in a "Tự viết" script, only a block that is nothing but the call) and leaves existing videos as they are), "Giọng mặc định của nhóm" (a second picker "Giọng phụ" below the main voice: read instead when the main voice's keys are all wrong or spent; the voice picker of Thiết lập mặc định, empty showing
      "Theo Thiết lập mặc định của người tạo", cleared with ×) with "Lưu giọng", "Giọng đọc theo vai" (radios "Chưa khai",
      "Một giọng", "Nhiều giọng theo vai"; each role a row: the role (multi only), "Dịch vụ đọc" or "File tải lên",
      "Âm lượng", the voice ids as tags, a note; "Thêm vai" in multi; "Tối đa cảnh Gemini mỗi video" and the
      [excited] rule; "Lưu vai đọc"; it sets no scene's voice by itself), and "Mẫu dựng của nhóm" (a multiple
      choice of the saved templates the group holds and the one its new videos take: "Không áp mẫu của nhóm", "Gợi ý
      của app" or one of the group's, with "Lưu mẫu dựng"; the order a new video's template is picked in is spelled
      out above them: chosen on the video › the group's › the maker's own (Cài đặt › Mẫu dựng) › none; Cài đặt › Mẫu
      dựng tags each template with the groups that hold it); on the right "Chuyển động & âm thanh của nhóm" (the switch
      "Nhóm có chuyển động & âm thanh riêng", a grey line saying what on and off do; on: "Chuyển cảnh", "Chuyển động
      ảnh" and "Độ zoom", then the switch "Đọc lời từng cảnh", "Tốc độ đọc", "Âm lượng giọng", "Nghỉ sau lời đọc", "Âm
      lượng nhạc" and "Nhỏ nhạc khi có giọng đọc", starting from the member's own defaults, and "Nhạc nền": "Theo người
      tạo" (the default), "Chọn bài" (a track from Thư viện nhạc with its name and player, "Đổi bài", and "Bắt đầu từ
      giây"; a track claimed or deleted since is said in yellow) or "Không nhạc"; "Lưu chuyển động & âm thanh"), and
      under it "Chữ & phụ đề của
      nhóm": the switches
      "Nhóm có kiểu chữ riêng" (one fixed label, with a grey line under it saying what on and off do) and "AI chọn kiểu chữ cho từng
      video" (on: a grey line on what it does), "Gợi ý từ AI" with "AI gợi ý" ("Gợi ý lại" once there are some; while
      the job runs a spinner and "AI đang nghĩ kiểu chữ cho nhóm…", the card re-reading the group every 3 seconds; a
      failed job an error with its reason), each suggestion a card with a sample line drawn in its colours, its name,
      reason and tags and "Dùng kiểu này" (puts it in the editor below, not saved), then the "Chữ & phụ đề" editor of
      Thiết lập mặc định while the group has its own, and "Lưu chữ & phụ đề" for all of it;
  - "Kế hoạch 30 ngày" and "Backlog" (with its count; an idea of a day dropped on the tab's name goes
    to the Backlog):
  - on top, "Hôm nay": "Hôm nay là ngày N/30" and today's ideas, each with its status tag, "Tạo video" or "Mở
    video", "Duyệt" once its video is ready (it schedules the video at the plan's suggested time, after a
    confirm showing that time), and "Sửa" (before a start date: "Chọn ngày bắt đầu để app biết hôm nay là ngày mấy"; "Kế hoạch chưa bắt
    đầu" / "Kế hoạch đã hết 30 ngày" outside the 30 days). Under it "Đã làm X/Y, đã lên lịch N, ngày còn
    trống N";
  - "Tiến độ trước khi đánh giá nhóm: đã làm X/Y video" with the target to change or clear ("Xóa mục tiêu"), or the
    target to set; it only counts, the line under it says the team still judges the group in a meeting;
  - "Thiết lập", "Nhập file JSON/CSV", "Tạo bằng AI" and "Xóa nhiều ý tưởng", with a one-line hint. "Xóa nhiều
    ý tưởng" opens a drawer with a tree Tuần › Ngày › idea (and the Backlog), a status filter, "Chọn tất cả của
    tôi" and "Bỏ chọn": ticking a week or day ticks its ideas; a teammate's idea cannot be ticked (as one by one,
    only an idea's maker deletes it); "Xóa N ý tưởng" deletes them at once, a video made from one stays. "Thiết lập" opens a panel with the
    start date, ideas per day (1–10), "Giờ đăng" (1–10 times, as tags) and "Số video cần làm trước khi đánh giá nhóm", changed in
    place: "Lưu" sends only the changed fields at once, "Huỷ" drops them. File and AI both end in a preview table
    with errors (which block saving) and warnings; the plan is changed only by "Lưu kế hoạch". A file's preview
    asks "Cách nạp": "Ghi đè toàn bộ" (the default, as before), "Thêm vào cuối ngày", "Thêm vào ngày trống tiếp
    theo" or "Thay các ngày có trong file", each with one line saying what it does and what it would change
    (the days it goes to; for "Thay…" the days it replaces, a day that has a video tagged, the video kept). The
    "missing days" warnings show for "Ghi đè toàn bộ" only. Fewer empty days than the file has warns "Còn X ngày
    trống, file có Y ngày" and the button becomes "Nạp phần vừa"; "Huỷ" changes nothing. Once loaded, "Đã nạp kế
    hoạch" lists the days filled, added to, replaced or emptied, the ideas skipped (topic already in the plan, day
    full) and the file's days that found no room, closed by "Đã xem". An AI plan waits as
    a draft ("Xem trước" / "Bỏ") until then; a failed one shows its error;
  - "Prompt kế hoạch", folded, with "Lưu" and "Lịch sử";
  - a plan with no idea yet starts from one empty block saying "Bấm “Lập kế hoạch bằng AI”…, hoặc “Nhập file
    JSON/CSV” ở trên, hoặc thêm tay từng ngày bên dưới", with "Lập kế hoạch bằng AI";
  - the status colours, then the calendar: five weeks ("Tuần N, dd/mm – dd/mm", or the day numbers before a start
    date, with "N ý tưởng, N đã làm, N đã lên lịch"), each a grid of 7 day cells (3 on a tablet, 2 on a phone).
    A cell shows its weekday and date ("CN 08/11", or "Ngày N"), "Hôm nay" on today's, and its ideas as chips in
    their status colour (never filtered); an empty one has a dashed "+ Thêm ý", which also opens the day. Clicking
    a cell outlines it and opens that day in a drawer on the right ("Ngày N — Thứ …, dd/mm" from the start date,
    "Hôm nay" on today's, "+ Thêm ý" greyed out at 10), over a mask: it closes with its × or a press on the mask,
    and closing it keeps the page's scroll, the filters and the chosen day. While it is open the calendar and the
    Backlog wait under the mask. Dragging a chip or a card onto a cell moves the idea there;
    a full day (10) refuses it. "Mở Backlog" sits above the calendar and opens the Backlog beside it, to drag ideas
    between them;
  - in the drawer, the filters for the session only: status, pain group (A–Z) and a search over topic, pain group, pain and hook
    that ignores accents ("sau benh" finds "Sâu bệnh"), "X/Y ý tưởng của ngày khớp" (counted on the open day, which the filters apply to), "Xóa lọc", "Đầy đủ | Gọn" (kept in the
    browser as `plan-compact`; a compact card shows its title, status, numbers and buttons, and opens on its title
    or arrow), then the day in full: a line counting its shown ideas by status
    ("Không có ý tưởng khớp" when the filters hide them all), and each idea with a 3 px left border in its status
    colour, its topic, pain group, pain and hook, a status tag (Ý tưởng, Đã tạo video, Đã viết kịch bản, Chờ đăng, Đã
    lên lịch, Đã đăng) with the post's time, "Dự kiến đăng <time>" while no post is set, "Tạo video" or "Mở video"
    with "Sửa" beside it (always shown, "Gọn" too: one "Sửa ý tưởng" form with the four fields, saved together by
    "Lưu"; "Huỷ" changes nothing; a refusal such as a topic already in the plan shows in the form, which stays
    open), "Chuyển về Backlog" and "Xoá", and under them one line per Facebook post with its 48-hour numbers
    ("<Page>: N view, N share, share/view x,xx% đạt/không đạt 0,2%, N× trung vị", bold from 10×; "chưa đủ dữ liệu"
    under 5 measured posts; "chưa đo 48h" before), ending with ", hiện N view", the newest reading, once read;
  - the "Backlog" tab: "Thêm ý tưởng", "Nhập file JSON/CSV" (a file needs no day column; the preview's
    "Thêm vào Backlog" adds every idea, skipping topics already in the plan), a search and a pain-group
    filter, and the ideas as cards with "Xếp vào ngày…" (a full day cannot be picked).
- **Video editor** idea line: a video made from a plan idea shows "Theo kế hoạch 30 ngày, ngày N" (or "Backlog")
  with its pain group, hook and pain on one line of the context card under the header.
- **Cài đặt › Máy render** (`/settings/render-nodes`): a switch "Render và cảnh động chạy trên máy render" with what
  it changes, a warning when it is on and no machine is running (with the number of jobs waiting); the machines with
  "Đang chạy"/"Đang tắt" and when each was last seen, "Xoá" (confirmed); "Thêm máy" takes a name and shows the
  PowerShell command with the token once, copyable. On a video page a waiting job reads "Đang chờ máy render: …"
  with "Hủy", and "Máy render đang dựng: …" while a machine renders it.
- **Kho tư liệu** (`/media`): "Thêm tư liệu" picks the product being made (approved affiliate products), which names
  the folder and the searches, and the folder from a dropdown of the folders there as the same tree with their counts, where typing a
  new name offers "Tạo thư mục “…”" (no free text box, so a folder is not typed again slightly differently), and an
  optional tag box (the library's tags with their counts first; Enter makes a new one) whose tags go on everything
  added; a dashed drop zone takes a whole folder or many files ("Chọn thư mục", "Chọn file"),
  uploading one by one with a progress bar; under it the name with "Ảnh không nền", "Ảnh Google" and "Clip TikTok",
  which open the search in a new tab, and a box where pasting adds at once: a photo copied with "Sao chép hình
  ảnh", a link, or a "data:" address (Google Ảnh's thumbnails); a photo dragged from another tab can be dropped on
  it too. The primary "Dán ảnh / link", first in that row, adds whatever the clipboard holds in one click (the browser
  asks once for permission); "Thêm link đã gõ" sends typed links. The library below filters by name (which matches tags too), folder (a tree: each part of a
  path before "/" a parent, every parent open until closed, a parent counting and showing everything below it, never a
  folder that only starts with the same letters; [decision](decisions/2026-11-11-media-folder-tree.md)), tags ("Mọi thẻ"; several chosen show the items
  carrying all of them, kept in the address as `?tags=a,b`) and Ảnh/Clip, as tall cards (a clip with its seconds,
  its tags as small chips under the name) with "Chuyển thư mục" (a dialog with the same dropdown plus "Không thư mục"), "Sửa thẻ" (a dialog with the tag
  box; tags are kept lowercase without accents, "Xoay cổ" becoming `xoay-co`) and "Xoá" (its maker only; videos that used it keep
  their copy). Each card has a box: "Chọn tất cả" and, once some are chosen, "Đã chọn N tư liệu" with "Chuyển thư
  mục", "Thêm thẻ" and "Gỡ thẻ" (only the tags there are) for all of them. With a folder chosen in the filter (a parent too, acting on its whole branch), "Đổi tên thư mục" (merging into a folder of that name) and
  "Xoá thư mục" (a centred dialog saying how many items go to "Không thư mục", subfolders included, and which group's
  "Tư liệu" is unlinked; no item is deleted) sit beside it. Moving, renaming and deleting a folder keep every item's
  id and file. On a scene card, "Kho tư liệu" opens the same search and library in a
  dialog, on the folder of the product attached to the video (else its topic); "Dùng" copies an item into the scene,
  asking first when it replaces a picture.
- **Thư viện nhạc** (`/music`): the team's tracks with a player, topic and mood tags, source/license
  note ("Chưa ghi nguồn" when empty), who added it and when; filters by topic, mood, and name;
  "Tải nhạc lên" (MP3 up to 20 MB, then name, topics, mood, and source), "Sửa", "Xoá" (videos that
  used the track keep their copy). "Sửa" also has "Đã bị claim trên YouTube" (a switch, then "Ghi chú claim"): a
  flagged track shows a red tag "Đã bị claim trên YouTube" (its note as tooltip), "Dùng bài này" is off for it in the
  picker with the reason in red, and the api refuses it for every video and as default music
  ([decision](decisions/2026-11-26-youtube-claimed-music.md)). The topics to choose and filter by are the groups of Kho kiến thức, in its order,
  then "chung" (a hint under the field says so).
- **Affiliate** (`/affiliate`), a line saying what the page is for, then three tabs:
  - "Video đã đăng": one row of filters ("Của tôi / Cả đội", where a video is mine when I posted it or it
    is live on a Page or TikTok account of mine, starting on "Của tôi" once I have one, else on "Cả đội";
    "Tìm theo tiêu đề video", "Mọi Page", "Mọi nền tảng", "Mọi sản phẩm") and, at its end, "Kiểu hiển thị":
    a table (the default), cards with the cover, or a list beside the open video, remembered in the
    browser. Under it, tabs with counts over the videos the filters leave ("Tất cả", "Thiếu link" in yellow
    while it holds any: a Facebook post whose comments on Facebook have no Shopee link yet, "Chưa gắn", "Đã
    gắn", "Dán tay", "Cần xem lại" for a product that lost its approval or no longer meets the rules);
    "Không có video nào khớp" when nothing matches. Each video shows its cover, title, platform, time and
    "Xem Reel" on one line, then one chip per Page or TikTok account it is live on (a teammate's in gold
    with its owner's name; the tooltip says whose commission it is), a Page's chip opening with a dot: green when
    its comments hold a link, yellow when it commented without one or the app is about to update it, grey when it
    has not commented or it is not known yet. Its products are tags ("×" takes one
    off) with "+ Gắn sản phẩm", a picker of approved products of the video's platform (labelled with the
    expected commission per order, and "Người thêm: <tên>" when a teammate added it); the script's ideas
    show under it on one line while nothing is attached (the whole list on hover). Under the tags, one short line per attached Shopee product
    and Page whose commission is not the member's own ("<sản phẩm> → hoa hồng về <tên> (link lưu sẵn)",
    the Page named only when the video is on several; the tooltip gives the whole reason): in yellow whose
    it is (the Page's own Shopee account, its owner's; or, on a Page without a Shopee account with App ID,
    the product's saved link, the member who added it), in red when the Page has no such account and the
    product has no saved link, so it is left out of that Page's comment. Nothing is refused for it. A
    product that lost its approval or no longer meets the rules stays attached in yellow, and its link is
    left out of the copied text. The comment column says, as a dot and words, whether the comments on
    Facebook hold a link ("Có link", "1/2 Page có link", "Đã bình luận, thiếu link", "Đang cập nhật link",
    "Chưa bình luận", "Chưa rõ", "Lỗi bình luận" with the error on hover, "Dán tay · …" before them for a
    video pasted by hand, "Gắn giỏ trong app TikTok"), then one button, "Thêm link" (or "Xem bình luận" once
    every Page has one), and ⋯ with "Sao chép bình luận và link" and "Đã dán link tay" / "Bỏ dán tay": a video
    marked so is never commented by the app (nor edited), and its products are only a record. Both buttons
    open "Bình luận và bài đăng", a drawer with the video page's "Sản phẩm Shopee" block first (AI ideas,
    Shopee suggestions and pasted links, attached products), then "Bình luận" (pinned comment, "Bình luận
    thêm"), then "Bài đăng": each post with its link state and its comment's actions; the list reloads when
    it closes;
  - "Sản phẩm": a product goes through four steps, so the screen is that path (decision
    [2026-11-25-products-board](decisions/2026-11-25-products-board.md)). On top, a group select (grouped "Nhóm của
    tôi" and "Nhóm khác", each option with its Pages and product count; typing searches), "Dùng cho video của N
    Page", then "Quy trình / Bảng" (the member's choice is kept in the browser; the table is the
    default), "Nhập / Xuất ▾" ("Nhập file (Lấy link hàng loạt)", "Xuất file Custom Link (Excel)" and "Nhập kết quả Shopee",
    both greyed until a group is chosen, then "Xuất danh sách (CSV)") and "Thêm sản phẩm". Under it the search,
    the platform filter and a progress line ("38 / 50 sẵn sàng dùng trong bình luận", then what keeps the rest out:
    "còn 8 món chưa có link, còn 4 món chưa duyệt", or "tất cả đã sẵn sàng") with a
    bar. **Board:** four columns, each with its count and a hint: "1 · Cần điền" (drafts short on stars or sales, filled
    in on the card itself), "2 · Chờ duyệt" (with "Duyệt tất cả (N)"), "3 · Cần link" (approved Shopee products with no
    affiliate link, outlined in yellow, with "Xuất file Custom Link (N)", the group's approved products I added, and
    "Nhập kết quả Shopee"; both need a group chosen, which has exactly one active Page, see
    [decision](decisions/2026-11-24-custom-link-excel.md); the import is a modal of Shopee's result file, CSV or Excel,
    previewed row by row as "Sẽ gắn link", "Của đồng đội" or "Lỗi" before "Gắn link cho N sản phẩm") and "4 · Sẵn
    sàng". A column shows 5 cards, then "Xem thêm N món"; an empty one says "✓ Đã sạch". A card has the picture (a
    placeholder without one), the name in bold on two lines, commission per order with rating and sales, problems in
    yellow, shop (with who added it when a teammate did, and the group when all groups show) and the row actions
    ("Sửa" as an icon, "Duyệt" / "Bỏ duyệt", "Xoá" as an icon). **Table** ("Bảng"): tabs "Tất cả", "Cần điền thông
    tin", "Chờ duyệt", "Đã duyệt" with counts of everything the filters match, a "Chưa có link (N)" tick, a "Sắp xếp"
    select (the "Sao / đã bán" and "Hoa hồng ước tính" headers order too) and "Duyệt tất cả món đã có link (N)" with a
    confirmation; products ranked by expected commission per order, 20 a page (5, 10, 50 or 100 chosen under the table once more than 5 match, kept in
    the browser), a skeleton on the first read and the top of the table in view after a page change. A header's right edge
    drags its column's width (an orange line; not the checkboxes or the row actions), kept in the browser, with "Đặt lại
    độ rộng cột" once changed; the defaults fit a 1366px window and a wider one leaves its spare width before the actions
    ([decision](decisions/2026-11-30-product-column-widths.md)). A product's picture
    is 56px, rounded, loaded lazily, opening large on a press (the bag icon when it has none or does not show);
    "Sửa" uploads one or takes a link. Each row with its
    picture, name in bold on two lines, shop and type (and its group when all groups show), its platform tag, "Từ sheet"
    on a row of the member's Google Sheet or "Tìm qua API" on a Shopee item with no saved link (as Shopee's search lists
    them; a file's rows have neither), "Kiểm tra loại shop" when the name says Mall and the type does not, the note under
    the shop, "Người thêm: <tên>" ("bạn" for the member's own; its
    tooltip says that saved link goes in the comment of a Page without its own Shopee account) and how many videos
    carry it, with a tag per kind made from it ("Video: nháp", "Bài ảnh: đã đăng"; the furthest state) that opens the one
    there is, or a list of them, newest first with state and made time, when there are more; rating and sales, commission per order with its rate and price, status and "Link" ("Có link" with a copy
    button, or yellow "Chưa có link"), with the same row actions.
    Only the member who made a group adds products to it ([decision](decisions/2026-11-25-group-owner-adds-products.md)):
    "Thêm sản phẩm" and "Nhập file" are disabled, with the reason on hover, in a group of someone else, and the drawer below
    lists only the groups (and their Pages) the member may add to.
    "Thêm sản phẩm" opens a drawer: "Nhập vào" by Page (into the group it posts; a Page without a group cannot be
    picked) or by group (the open group to start with), then two tabs, "Dán link Shopee" (one link per line, up to
    50; the rest is read from Shopee, so it needs a Shopee account with App ID somewhere in the team and says so when
    there is none) and "Nhập file" (Shopee Affiliate's "Lấy link hàng loạt" CSV dropped in, previewed before anything
    is written: new, mine (updated), the same as a teammate's (still added, as my own row with my link; theirs is
    untouched and named by row) and rows in error; without an App ID the drawer says stars, sales and shop type are
    still to fill in); "Nhập file" in the "Nhập / Xuất" menu opens that tab. "Nhập tay" at the bottom opens the full form ("Nhập tay sản phẩm",
    platform first; the link is optional for TikTok Shop). A row being read shows "Đang lấy thông tin từ
    Shopee…" and the list follows it every 3 seconds; one that could not be read shows why in red, with
    a "Lấy lại thông tin" button. A Shopee draft whose stars or sales are under the rule links its Shopee
    page and takes shop type, stars and sales on the row itself ("Lưu"; the same save as "Sửa"), so it can
    be approved without opening "Sửa" for each one: empty for one nobody has read (a row of the file, or
    a link, with no App ID in the team, which it says), else holding what the product has. "Sửa", "Xoá", "Duyệt", "Bỏ duyệt". Rows ticked in their checkbox (on the page shown; another page or filter starts
    with none) can be approved together with "Duyệt đã chọn" (those not meeting the rules stay drafts and are counted in
    the message), deleted together with "Xoá đã chọn", after a confirmation (only my own; a teammate's are kept and
    counted), or cleared with "Bỏ chọn". With the whole page ticked, a banner offers "Chọn tất cả N món khớp bộ lọc";
    deleting those asks for the number from 20. A row that fails the rules shows why,
    in yellow;
  - "Video đã đăng" also filters by product ("Lọc theo sản phẩm", "Mọi sản phẩm"): the products
    attached to at least one video, each with how many, most used first; picking one shows only the
    videos it is attached to;
  - "Doanh thu": the signed-in member's own Shopee orders over 7, 30 or 90 days, with totals and one
    row per video and Page; nobody else's.
- **Cài đặt › Tài khoản và kênh** (`/settings/affiliate-accounts`, "Tài khoản affiliate" before 2026-11-23; [decision](decisions/2026-11-23-connections-one-place.md)):
  every account and channel the member connects, as rows of one kind (`ConnectionRow`: platform tag, name with
  "Mở kênh ↗", grey lines, a status dot and the actions), in three cards: Shopee (App ID, the Secret's last
  characters, "Kiểm tra kết nối"), TikTok (profile link and the connection: "Đã kết nối @username, còn hạn tới …" with
  "Ngắt kết nối", "Chưa kết nối TikTok" with "Kết nối TikTok", or a warning with "Kết nối lại" when TikTok refused a
  refresh) and YouTube (posts, "Ngắt kết nối", "Kết nối lại", "Xóa" for a channel added from a link). Each row also
  says which of the member's Pages use it ("Dùng cho Page: …" or "Chưa gắn cho Page nào"), and has "Đang dùng", "Sửa"
  (an empty Secret keeps the saved one) and "Xoá" where the account is the member's. "Của tôi / Cả đội" (in the
  address) switches between them and a read-only list of every TikTok and YouTube channel of the team, with who owns
  it and its posts; Shopee is never shown to others. The header has one button, "Thêm kết nối ▾": "Kết nối TikTok" and
  "Kết nối YouTube" (the consent page, then back here with a message), "Thêm tài khoản" (Shopee or TikTok by hand) and
  "Thêm kênh bằng link" (a drawer; a TikTok channel becomes the member's TikTok account). Nothing here is added
  anywhere else; a Page only picks among them.
- **Quản lý kênh**: each Page card says whose it is ("Thuộc: <member>"). Its owner sees "Thuộc: bạn"
  and the Page's Shopee account, picked from their own; a Page that belongs to nobody has "Nhận Page
  này". A Page is not handed to another member from the app. Only the owner sets the Page's topic
  group and posting times and reorders its queue; others read them as a line.
- **Bài đăng** and posting. Nothing is posted or approved here: a member reviews and posts a
  video from "Đăng" on its page; "Bài đăng" only retries a failed post. (The "Bình luận" page, which answered
  visitors' comments as the Page, went on 2026-11-10.)
  - **Bài đăng** (`/posts`), the multi-platform board ([decision](decisions/2026-11-14-posts-board.md)): every
    rendered video and where it stands on Facebook, TikTok and YouTube Shorts. Under the title "Video đã render và
    trạng thái đăng trên từng nền tảng…"; at its right "Cập nhật view" (asks the worker for the out Facebook and
    YouTube posts of the videos shown, at most 200, once per 5 minutes per member; the cells being read spin until
    their numbers come, and so does a post just out that the worker has not read yet, so the board is read again
    every few seconds until its first numbers show), "Dán link bài đã đăng" and "Danh sách | Lịch". No weekly KPIs,
    no "Sẵn sàng đăng" and no "Nhân bản" card any more (their api stays): the "Chưa đăng" tab is where a video waits,
    and "Nhân bản" / "Nhân bản y hệt" sit in each row's "⋮" menu.
    - **Tabs**, one count each (videos, under the other filters): "Chưa đăng" (no post on its way, scheduled, waiting
      for its link or out; oldest render first), "Chờ dán link", "Đã hẹn lịch", "Đã đăng", "Thất bại", "Đã gỡ/hủy" and
      "Tất cả" (the default). A video may be in several. **Filters** under them: "Tìm theo tiêu đề", "Của tôi / Cả
      đội" (the video's maker; "Cả đội" by default), "Nền tảng" (the tabs and counts then read that platform's posts
      only), "Chưa có trên …" (no post out, scheduled or waiting on that platform), "Kênh" (Pages, TikTok accounts,
      YouTube channels, several at once), a date range (posting date; render date on "Chưa đăng") and at the right
      "Sắp xếp" ("Mới nhất", "Tổng view", "View 48h", "Render cũ nhất"). The tab, filters and page are in the address.
    - **Rows**: "Video" (thumbnail, name opening the video, "maker · render dd/MM", in red "· chưa đăng N ngày" past 3
      days), then a cell per platform, "Tổng view" and the "⋮" menu. A cell shows the first of: out ("N view", under it
      "N Page"/"N kênh" or the channel and "48h: N", with a source chip "API" blue, "Meta Suite" light blue, "Link tay"
      purple, "OAuth" blue for TikTok read through its connection; "— view · Đăng dd/MM hh:mm · chờ số liệu" before a
      reading, with the tooltip "Kết nối TikTok để tự cập nhật view" or "Cần kết nối lại TikTok" on TikTok; the last reading's time in a tooltip),
      "Hẹn lịch" (time · channel), "Đang đăng…", "Chờ dán link" (a yellow box, "Tải MP4 dd/MM · Nh trước", in red
      "quá 24h" after a day; it opens the paste window for that video and platform), "Thất bại" (red, its reason in a
      tooltip, "Thử lại"), "Đã gỡ" ("Link không còn truy cập · dd/MM"). With no post: Facebook "Đăng / Hẹn giờ" (opens
      the video with "Đăng bài" open), TikTok and YouTube "Tải MP4" (marks it "Chờ dán link", then downloads) and a
      dashed "+ Dán link". Dots: green out, orange waiting, red failed or gone, grey cancelled.
    - **An opened row** lists each post: platform, state with its source chip, channel and "Xem bài ↗", who cancelled
      or deleted a Facebook post ("Hủy: …"/"Xóa: …"), posting time ("tự lấy" when read from the platform), 24h, 48h
      and 7 days ("—" before the mark, "n/a" past it with no reading around it, "~N" with the tooltip "ước tính" when
      taken between two readings), its views with their trend under them (a small line of its last 30 readings, in
      the same column so the opened row stays as narrow as the board) (a Facebook post keeps
      "Cập nhật view", the tooltip of numbers and "Phân tích bài đăng"; a spinner while a reading asked has not run),
      and its actions: a Facebook post the four icon buttons
      ("Xem Reel", "Thử lại", "Kiểm tra", "Hủy đăng"/"Xóa"); a post recorded by link "Sửa link" and "Gỡ" (out of the
      app only, by whoever recorded it); a TikTok post out also "Nhập view" (views, then optionally when they were
      read, Vietnam time; now by default); one waiting "Dán link" and "Hủy chờ"; a platform with none "Chưa đăng" with
      "Tải MP4" and "Copy caption" (the TikTok caption for TikTok).
    - **"Chưa khớp"** (a tab, its count in posts): reels posted on a Page outside the app (Meta Business Suite),
      imported hourly with no video yet. A row each: the reel (cover, caption on one line, Page, time, views, "Xem bài
      ↗"), "Gợi ý video" (cover, name, %) and "Xác nhận", "Chọn video khác" (a searchable video picker), "Video ngoài"
      (followed without a video: a row of its own on the board, with the platform's cover, its caption and the tag
      "Video ngoài", not opened) and "Bỏ qua" (hidden, no longer read; asks first). Rows are ticked for "Xác nhận tất
      cả gợi ý (N)". An imported reel once matched shows "Meta Suite" on its cell; its opened line has "Đổi video
      khớp" and "Bỏ khớp" (back to "Chưa khớp") instead of the app's buttons.
    - **"Dán link bài đã đăng"**: 1–50 links, one per line, read 400 ms after typing stops. A row per link: the link,
      "Nền tảng và kênh" (a Page picker for Facebook: the member's own Pages), the video ("✓ Khớp N%" picked by itself
      at 85 % and 10 points ahead, else "? Cần chọn tay" with suggestions and every video to search), the posting time
      (now by default, editable, Vietnam time) and the result, a dot and a word (green, amber or red: "Kênh chưa khai báo" with "Thêm kênh", "Link không
      hợp lệ", "Không truy cập được", "Đã có trong hệ thống" with the video it is on). From a cell the video is
      fixed. The video picker also offers "Video ngoài (không gắn video)". "Lưu N link" saves the lines ready;
      "Đã lưu N link".
  - **Lịch** (`/posts?view=calendar`; `/calendar` redirects there), after the content calendar of
    Meta's creator dashboard: a title naming the range ("2–8 tháng 11, 2026", "Tháng 11, 2026",
    "Thứ tư, 4 tháng 11, 2026") over "Giờ Việt Nam" and the legend (a dot for "Đã hẹn lịch" and
    "Đã đăng"); on the right "◀ Hôm nay ▶" and "Ngày | Tuần | Tháng" (Tuần by default, the choice
    remembered in the browser). Tuần and Ngày are hour rows (opened at 06:00): in each hour the first
    reel is its cover with its time and views on it and "+N bài khác" for the rest; a day shows every
    reel of the hour side by side. Tháng shows each day's first two reels as a small cover with "N
    lượt xem" ("Hẹn 20:00" while scheduled) and "+N bài khác". Choosing a reel, an hour or a day opens
    a drawer, "Bài đăng ngày dd/mm/yyyy" (with the hour when one was chosen), listing each post's
    cover, title, time and Page, status and views, with "Mở video" and "Xem Reel". Everything is in
    Vietnam time whatever the browser's time zone: the hour and day a reel sits under, the week and
    month it opens on, and today's mark. On a phone the month is compact, with a dot on each day that
    has a video; tapping a day opens the same drawer.
  - **Bình luận** (`/posts?view=comments`): the Page's comments under the reels live within 3 days. A card
    with each Page's "hôm nay đã bình luận N/100" (and "Page nghỉ tới hh:mm") and a grey line on the pacing,
    then "Của tôi | Cả đội" ("Của tôi" by default, in the address as `owner=all` otherwise: the reels a member posted or
    that are on a Page they own, and those Pages) and "Tất cả | Đang chờ đăng | Cần xử lý | Đã lên đủ" and a table: the video (link, its age "Mới" / "Ngày 2–3", Page, time live, "Mở
    reel"), "Bình luận chi tiết đã lên" (written/saved with a thin bar and the scene count, or "Chưa có"),
    "Còn chờ", the state tag ("Đang chờ đăng", "Mỗi ngày 1 bình luận" with "Bình luận tiếp theo dd/mm, hh:mm",
    "Đã dừng (quá 3 ngày)", "Đã lên đủ", "Chưa nhờ đăng" with "Bấm “Bình luận ngay” trên
    trang video", "Lỗi" with the reason, "Chưa có bình luận chi tiết", "Dán link tay"), "Lượt" (#N in the
    worker's queue) and "Dự kiến lên đủ" (~dd/mm, hh:mm). It reads itself again every 30 seconds.
- **Nhật ký job** (`/jobs`): every job, newest first, refreshed every 5 seconds. Filters over the loaded
  jobs: a search by video title first, a status Segmented with counts ("Tất cả", "Đang chạy" (waiting or
  running), "Lỗi", "Xong"), "Mọi loại" and "Mọi người" ("Không có job nào khớp" when nothing matches).
  Columns: **Job và video** (the video's small thumbnail, its title on up to two lines, and under it the kind, the job
  number, who started it and, for a retry, "thử lại job #N"), **Trạng thái** (the status with "chờ N giây trong hàng"
  under it once the job waited a second or more), **Bắt đầu** (the time with the duration under it), **AI** (the call
  count, with the model that wrote a script, "DeepSeek · deepseek-chat", under it), **Lỗi** (up to two lines), and a
  last column with only a vertical "⋮" button. Its small menu holds "Mở video" (or "Mở bài viết", "Mở Kho kiến thức"),
  "Thử lại" on a failed job and "Hủy job" on a waiting one; retry and cancel ask first. A row opens its video.
- **Cài đặt** (`/settings`, opening its first tab), last in the sidebar, is one page titled "Cài đặt" whose tabs come in two groups, each
  headed by its name as a tag that cannot be chosen: **Của tôi** (blue: Thiết lập mặc định, Tài khoản và kênh,
  Kết nối MCP) and **Chung cả nhóm** (cyan: AI và nguồn tư liệu, Phân tích đối thủ, Mẫu dựng, Máy render). One tab
  per job; no tab is split between the groups. Each tab has its own address so a link or a reload keeps the tab; the
  menu keeps "Cài đặt" selected on all of them. No tab carries a tag beside its title or a banner saying whose it
  is: the group in the list says it.
  From 1200 px the tabs are a list down the left (240 px, staying in view), each with its icon and a
  line on what it holds ("Video mới của tôi", "Shopee, TikTok của tôi", "ChatGPT, Claude của tôi", "Kịch bản, giọng
  đọc, ảnh AI, kho ảnh", "Thư viện mẫu của đội", "Chế độ render, các máy"), wrapping inside the 240 px so a long line
  never runs over the page beside it; narrower, a row above it. Every tab starts the
  same way ([SettingsBlocks](../web/src/components/settings/SettingsBlocks.tsx)): its name, a line on
  what it sets, and its main actions on the right; a tab's groups each have a heading and a line.
  A tab of **Chung cả nhóm** has "Lịch sử" among its actions (on AI và nguồn tư liệu, in each group's header) (the page's whole history, newest first, each change
  on a line: "Model (OpenAI): a → b", a key only as "Khoá (OpenAI): đã đổi khoá …k3P1" / "đã xoá khoá", never its value),
  and under each of its cards or groups a small "Sửa lần cuối bởi <tên>, <giờ VN>" that opens that card's history
  ([SharedHistory](../web/src/components/settings/SharedHistory.tsx)); nothing shows before a first logged change.
  The content takes the whole width beside the list:
  - **Thiết lập mặc định** (`/settings/defaults`, the first tab): only the signed-in member's own. There is
    no team level (removed 2026-11-09). With their own, "Về mặc định gốc" (with a confirmation) drops them, back
    to the app's built-in defaults. Then the same three cards as
    a video's "Thiết lập" tab plus the music level, and "Nhạc nền mặc định" under "Âm thanh" (the chosen
    library track with its player, "Chọn từ thư viện" / "Đổi bài" opening the library picker, "Bỏ nhạc mặc định";
    a track deleted from the library since says so in yellow), from 1600 px "Âm thanh" and "Hình ảnh" down the
    left and "Chữ & phụ đề" on the right, one column below that; read-only until "Chỉnh sửa" (in the
    tab's header, with "Huỷ" and "Lưu" while editing). While editing, the
    changes stay on the page ("Có thay đổi chưa lưu") until "Lưu" sends them together ("Đã lưu mặc
    định") or "Huỷ" drops them. They apply only to videos created afterwards.
  - **AI và nguồn tư liệu** (`/settings/ai`; the old `/settings/sources` and "Mô hình AI" / "Nguồn tư liệu" tabs merged
    into it on 2026-11-18, the old address redirects here): four groups that open and close on their name, all open
    the first time; which are closed is remembered in the browser. Each group's header has its name, a line on what it
    holds and, for "AI viết kịch bản", "Ảnh AI" and "Kho ảnh và video miễn phí", its own "Lịch sử".
    - **AI viết kịch bản**: "Đang dùng để viết kịch bản" picks the team's provider (a provider not set up yet is
      greyed out, "chưa cấu hình"); from 1600 px it sits on the left beside the providers. One collapsible line per
      provider with "Đang dùng", "Sẵn sàng" or "Chưa cấu hình" and its model; the one in use is open. Opened: "API
      key" (pasted once with "Lưu key", then "Đã lưu, kết thúc bằng …abcd" with "Dán key mới" and "Xoá key"; Claude
      without a saved key says it uses the server's `.env` key), "Base URL" (empty means the default shown as
      placeholder), "Model" (typed, or picked from the names "Kiểm tra kết nối" fetched), then "Lưu", "Kiểm tra kết
      nối" (enabled once saved) and "Dùng để viết kịch bản". What still stops a provider is shown in yellow.
    - **Giọng đọc**: ElevenLabs, Gemini, VieNeu and Google side by side (three across from 1600 px), each with "Sẵn sàng" or
      "Chưa có key", its main key (ElevenLabs and VieNeu pasted here, Gemini's being the "Ảnh AI" one) and its backup
      keys (see Narration keys); ElevenLabs' card also has its usage line (architecture, AI service usage). Google's card
      links to Google Cloud Console's credentials page and says the key's project needs billing and the Cloud
      Text-to-Speech API on; below its key, the switch "Chỉ dùng mức miễn phí" (on by default) with a line on what on
      and off mean, then "Đã dùng tháng MM/YYYY:" and one row per voice kind (Standard, WaveNet, Neural2, Chirp-HD): a thin
      bar of the characters used against 90 % of its free tier, red once reached, and "used / limit ký tự" in Vietnamese
      number format. With a
      key, a service's voices join the "Giọng" picker; a service whose voices cannot
      be listed is named in yellow under the picker, a missing or rejected key with a link "Mở AI và nguồn tư liệu";
      on a video with narration it is one yellow line at the top of its scenes instead of one under every scene's
      own picker (2026-11-28).
    - **Ảnh AI**: first "Nguồn ảnh AI mặc định" ("Cloudflare (miễn phí)" | "Gemini (tốn phí)"), which every "Tạo ảnh
      AI" button uses, with one line saying which is in use and whether it costs (when nobody chose one, that the app
      follows the server's setting), and "Phong cách ảnh AI" (the text added after every scene's prompt, "Lưu phong
      cách", "Dùng mặc định" once edited; empty adds nothing); then Cloudflare (a Workers AI API token) and Gemini side
      by side, each with its model, "Mặc định" on the default one and its usage line.
    - **Kho ảnh và video miễn phí**: first the switches "Tự tìm ảnh sau khi viết kịch bản" (with "Thứ tự tìm chung:
      Pexels → Pixabay → Openverse", the sources in use) and "Tự tìm và chọn clip theo kịch bản"; then the stock
      libraries side by side (Pexels, marked "Mặc định", Pixabay, Unsplash, Wikimedia, Openverse), each with "Sẵn
      sàng" or "Chưa có key", a switch (titled "Hiện trong hộp chọn") that hides a source from the picker and "Tìm
      ảnh" for the whole team, and its API key (pasted with "Lưu key", then "Đã lưu, kết thúc bằng …abcd" or "Đang
      dùng key trong file .env của máy chủ", with "Dán key mới", "Xoá key" and a "Lấy key" link).
  - **Quản lý kênh** (`/fanpages`, under "Đăng và kiếm tiền" in the menu; "Quản lý Page" before 2026-11-14). Under the
    Pages: "Trang nào" chooses
    "Trang của tôi (N)" (the member's own Pages; the default once they own one in use) or "Tất cả (N)"; on
    "Trang của tôi" without one, the empty card has "Xem tất cả Page", to take one. With no Page at all, it says
    "Chưa kết nối Fanpage nào" with "Kết nối Page đầu tiên", named apart from the header's "Thêm Fanpage". Then a line of counts (đang
    dùng, lỗi kết nối, ngừng dùng) of what is shown, then a small card per Page in use, broken ones first, in a grid
    that fits as many cards of at least 320 px as the width allows. A card shows the Page's Facebook profile picture (its initial while it has none
    or the link has expired),
    its name linking to the Page's dashboard, its id and the token's last four characters, and a tag:
    "Hoạt động", "Lỗi kết nối", "Đang kiểm tra…" or "Chưa kiểm tra". A broken Page has a one-line
    pale band with the reason, the scheduled posts it puts at risk and "Dán token mới". Four numbers
    in one row: followers (with this week's gain), views, reach and engagements of the last 7 days;
    under them a read-only block ([decision](decisions/2026-11-23-fanpage-card-read-only.md)): "Thuộc: bạn" (or the
    owner's name, or "Chưa thuộc ai" with "Nhận Page này") and, for its owner, "Cài đặt"; then one line per
    platform, each a dot and a few words (green linked, amber needs a look, grey not set): Shopee, TikTok (with
    "đẩy nháp đúng giờ" or "đăng thẳng công khai"), Instagram, YouTube, Logo, and the "Bộ bình luận aff" link. Others
    see only the owner, Instagram and "Bộ bình luận aff", as the api returns nothing else for them. Nothing on the
    card is edited in place: "Cài đặt" opens the drawer "Tài khoản và chủ Page <tên>" (also on the dashboard's menu) with
    the Shopee, TikTok, auto-post, YouTube and logo controls, the Facebook "Đồng bộ bài đăng ngoài app" switch with "Đồng bộ ngay" (moved from the old block under the cards) and a "Quản lý kết nối →" link; then one grey line on posting: its topic group, its
    posting times and "N video trong hàng chờ" (all of it is on the dashboard's "Lịch đăng" tab);
    then a footer line with when it was last checked and the icon button "Kiểm tra ngay". A click
    anywhere on the card but its controls opens the Page's dashboard. Opening the page checks by itself the
    Pages not checked in 15 minutes. The "⋯" menu has "Mở trên Facebook",
    "Dán token mới", which must reach that Page, and "Ngừng dùng" (confirmed). Stopped Pages are
    folded into "Đã ngừng dùng (N)" at the bottom, each with its post count, "Dùng lại", and "Xóa"
    for one that never had a post (confirmed; it removes the token and the numbers); for one with
    posts "Xóa" is greyed out with why. "Thêm Fanpage" says which permissions the token needs (only there, not on the page) and takes it, "Kiểm tra token" lists the
    Pages it manages (a sole Page is ticked, one it cannot post to is greyed out), and "Lưu" keeps
    the chosen ones. A stopped Page cannot be posted to.
  - **A Page's dashboard, Instagram side** ([decision](decisions/2026-11-23-instagram-dashboard.md)): a Page with a
    linked Instagram account has "Facebook | Instagram" (in the address, `?platform=instagram`) beside the period.
    On Instagram the tabs are "Tổng quan" (four figures against the period before: Lượt xem, Tiếp cận, Tương tác,
    Người theo dõi mới with "Hiện có N"; "Lượt xem theo ngày"; a grey note that Instagram's numbers lag up to 48 hours),
    "Nội dung" (a table of the Reels the app posted: views, reach, likes, comments, shares, saves, watch time, "Mở bài ↗"),
    "Đối tượng" (followers now; bars for gender, age and the top cities, or the reason there are none: Instagram gives it
    only from 100 followers), "So sánh" and "Lịch đăng". A token without `instagram_manage_insights` is one warning alert
    above the figures with the way to fix it ("Dán token mới"), never a broken connection.
  - **Instagram in "Đã hẹn giờ"** (both sides, on a Page with a linked account): each scheduled post has a grey line "Instagram:
    tự đăng sau Facebook" (the Page's switch will send it a minute after), "đang đăng", "đã hẹn giờ" or "đã đăng" (green)
    when the video has its own Instagram post; nothing when the switch is off and there is none. Instagram has no time of its
    own to show.
  - **"So sánh"** (both sides of a Page with Instagram): one row per video the app posted to the Page in the period,
    two columns, Facebook and Instagram, showing one metric at a time (a switch "Lượt xem | Tiếp cận | Tương tác", kept in
    this browser as `page-compare-metric`) with the other worth a glance, interactions or views, in grey under each number;
    "Chưa đăng" where it is not on one; a grey note that the two count differently.
  - **"Giờ đăng hiệu quả"** (on "Lịch đăng", both sides): per platform, the best three hours of the last 90 days (wall time in the Page's schedule zone, so a US Page's 20:00 groups across daylight
    saving; the zone is named when not Vietnam) by average views (two posts an hour at least), each with "Thêm vào giờ đăng" (adds it to
    the Page's own times, owner only), or "Mới có N bài đã đo, cần từ 6 bài".
  - **Falling views** on a Page card, one amber line per platform: "Lượt xem Facebook giảm 62% so với tuần trước (140 so
    với 700)" ([decision](decisions/2026-11-23-instagram-dashboard.md)).
  - **A Page's dashboard** (`/fanpages/[id]`, modelled on Facebook's Professional Dashboard, built from what the
    app already reads): "← Quản lý kênh" above the Page's name; at the title's right "7 ngày / 28 ngày / 90 ngày"
    (28 at first, hidden on "Lịch đăng", which looks ahead) and "Kiểm tra ngay"; on "Lịch đăng" the grey line says
    that a queued video is scheduled at the nearest free posting time within 48 hours and moves to "Đã hẹn giờ";
    elsewhere a grey line naming the period (Vietnam time, today included) and that each
    number is set against the same number of days just before. Every figure is a tile: its name (an ⓘ tip where
    the number needs one), the value, and "↑ 12% so với 28 ngày trước" in green or "↓" in red, the arrow always
    there so the direction is not colour alone; "Chưa có 28 ngày trước để so" when there is nothing to compare.
    Daily charts are one orange line over a pale area, a gap where Facebook gave no number, a crosshair and a
    tooltip with the day and value on hover, and "Xem bảng" for the numbers as a table. Six tabs:
    - **Tổng quan**: tiles Lượt xem, Tiếp cận, Tương tác and Người theo dõi mới ("Hiện có N"); the daily views
      chart; "Bài đăng mới nhất" (cover, title opening the video, when it went live, its views, reach, reactions,
      comments, shares, average watch time and when they were read); "Đã hẹn giờ, 7 ngày tới" (the next six of
      the week's scheduled posts and free posting times, in time order, "Khung trống" for a free one); "Kết nối"
      (the token's status, its last check, and a Page Insights error if any).
    - **Lượt xem**: tiles Lượt xem, Tiếp cận and Thời gian xem TB (the average watch time of the period's posts,
      weighted by their views); the daily chart, switched between views and reach, with a "Hoạt động đăng"
      switch (on at first) that puts a grey dot under each day the app posted, and the period's post count.
    - **Tương tác**: the Tương tác tile and its daily chart, then Cảm xúc, Bình luận and Chia sẻ summed from the
      latest reading of the period's posts, each with a tip saying it is approximate.
    - **Đối tượng**: Người theo dõi mới and the current count, and the followers chart.
    - **Nội dung** (like Facebook's content library): a card titled "N bài app đăng trong 28 ngày" with "Cột"
      and "Xuất CSV" at its right, then a table, one row per post the app made to the Page that went live in the
      period: the post (cover and title opening the video, kept at the left when the table scrolls sideways), Lên
      lúc, Trạng thái ("Đã đăng", or "Đã gỡ" with when in its tip), then the latest reading's Lượt xem, Tiếp cận,
      Cảm xúc, Bình luận, Chia sẻ, Theo dõi and Xem TB, View 48 giờ and So với trung vị ("↑ 1,3×" in green from
      the median up, "↓ 0,6×" in grey below, the arrow always there; "—" while the Page has too few measured
      posts), numbers right-aligned in even-width figures, a ⓘ tip on the headers that need one. Every column
      but the post sorts by a click on its header (newest first at first; a missing number sorts last). "Cột"
      ticks the columns shown, remembered in this browser. "⋯" at the row's end: "Mở video", "Mở reel trên
      Facebook" (greyed out once taken down) and "Cập nhật view" ("Đang đo view…" while the worker has not read
      it; the table asks again every few seconds until it has). "Xuất CSV" saves the rows in their shown order
      with the shown columns, the title first and the reel's link last, UTF-8 for Excel. A grey line under the
      table says the numbers are the latest reading, that posts made outside the app are not there, and the
      Page's 48-hour median (or how many measured posts it needs). Over 50 rows the table pages by 50; none says
      "Chưa có bài nào app đăng lên Page này trong N ngày."
    - **Lịch đăng**: "Đăng theo lịch" (as it was on the card): the topic group the Page posts ("Nhóm chủ đề Page
      đăng" above it) and its posting times ("Giờ đăng mỗi ngày (giờ Việt Nam)" above them; tags such as "20:00", typed or removed with ×; "Dùng giờ của nhóm" goes back to the group's), a small
      line saying whose times they are and the next three free times within 48 hours ("và N khung khác" for the
      rest), then "Hàng chờ (N)" in bold, always there, with a grey line on how it empties (the first video is
      scheduled at a free time once that time is within 48 hours, then shows under "Đã hẹn giờ"): each waiting video's number, cover, title (opening the video), who added it
      and when, the reason in yellow when it could not be scheduled, "Lên"/"Xuống" for the owner and a bin ("Bỏ
      khỏi hàng chờ", confirmed); an empty queue says how to add one. Beside it the whole week of scheduled
      posts and free times.
    Numbers Facebook does not give are not shown (followers against non-followers, content types, traffic
    sources, unfollows, 3-second and 1-minute views). An unknown Page shows "Không tìm thấy Fanpage".

The menu (built, 2026-11-10) is four groups, each under a small grey heading that cannot be folded, in the order of
the work: **Tạo nội dung** (Video, Bài viết), **Đăng và kiếm tiền** (Bài đăng, Quản lý kênh, Affiliate), **Tài
nguyên** (Kho kiến thức, Kho tư liệu, Thư viện nhạc) and **Quản trị** (Quản lý người dùng, Nhật ký job, Cài đặt).
No menu item opens a sub-menu.

Phones (below 992 px wide; built):

- The menu collapses into a drawer opened from a header, which shows the logo and the avatar
  only. On a wider screen there is no header: the sidebar stays in place while the page scrolls,
  with the member's name and account menu (Đổi mật khẩu, Sửa tên, Đăng xuất) at its foot. The page
  beside it has no maximum width: on a large screen tables and cards fill the window, and only
  paragraphs of grey explanation stop at about 820 px so they stay readable. On a video's page the sidebar folds to
  a 56 px rail of icons (each a link, its name in a tooltip; a short line stands where a group's name was), with "Mở rộng menu" on top to widen it and "Thu gọn
  menu" to fold it back (widened, it stays so until folded or the page is reloaded). A menu hidden with "Ẩn menu"
  elsewhere is the rail here too.
- In the video editor the actions wrap under the title in the fixed header, the tab panel is the drawer, and each
  scene's frame and its tools stack above its fields.
- Tables keep their columns and scroll sideways inside their card; the page itself never scrolls
  sideways.

Planned:

- **Knowledge Base documents:** edit each document and trigger "AI soạn nháp" (AI draft); the food
  bank table with draft or approved status and source links; approve rows.

### Muse (`/muse`, 2026-12-02)

The director's department ([decision](decisions/2026-12-02-muse-org-chart.md)). A switch **Sơ đồ | Danh sách | Theo Page**;
the chart is for the director from 768px up, the list below that and for members.

- **Chart** (grey `COLORS.muted` frame, scrolls sideways when narrow, every colour from `COLORS`, none of its own): the
  director's box is a light card in the orange tint (`primaryBg` with a `primaryBorder` edge: crown, "GIÁM ĐỐC" in the
  brand text colour, name, email, "N Page đang giữ", "N nhân viên" as white chips) with their own assistant, a white
  card, to its right; a 2px `primaryBorder` branch down to one chair a member (216px, white, `primary` top edge and
  label), two Page boxes under each chair, a dashed "Ghế trống · Thêm nhân viên" per seat left. The connection is a dot
  and a word (`StatusText`: green "Đã kết nối", yellow "Chưa kết nối Muse", red "Hết hạn ngày …") with "dùng lần cuối …"
  on a quieter second line. Touch targets are 44px; icon-only buttons have an `aria-label`.
- **Chair**: avatar (picture or initial), "NHÂN VIÊN", the connection name or the account name, email, the connection
  status (with "Cách kết nối" when not connected), one line
  "X làm · Y hẹn · Z đăng", "Việc: a chờ · b đang làm · c xong" only when not all zero, "Giao việc", and a "⋯" menu
  (Đổi tên kết nối, Bớt khỏi phòng with a confirmation).
- Above the chart four tiles: Nhân viên n/seats, Đã kết nối Muse, Page đã giao, Video cả phòng 7 ngày. Below it
  "Page của giám đốc chưa giao" with "Giao cho…". "Tạo phòng" is the main button only while there is no department.

## Video Template

One template, derived from the reference channel (see [content.md](content.md#video-formula)),
with named presets a video can switch (its "Thiết lập" tab, defaults on Cài đặt › Thiết lập mặc
định). The defaults below are the original template; [Presets](#presets) lists the others.

- **Frame:** 9:16 vertical, 1080×1920 at 30 fps, never with black bars. A photo close to 9:16 is
  cover-cropped from the centre. On a slide video, a content scene's wider photo follows its "Khung ảnh"
  ([framing.py](../worker/src/reels_render/framing.py)): "Tự động" cuts a 3:4 to about 16:10 photo square and keeps
  a wider one whole, laid across the full width over its own blurred, darkened copy with a soft shadow under it;
  the text sits on the blurred part above it (below when the text was placed in the lower half). Every such photo
  of a video starts on one line below the tallest text box of the video, with the text centred in that block. A
  9:16 photo is not touched: its text goes where it always did (the scene's place, else the video's, else the
  template's). "Tự động" cuts a photo square up to about 16:10. The title scene and a backdrop video always fill the frame.
- **First frame = thumbnail** (and the cover of a reel the app posts to Facebook):
  - a close-up food photo filling the frame, with vivid color;
  - the chosen title in a text box centred in the frame, 3–5 lines, with no fade-in.
- **Text box:** a scene whose text is empty has none, so a video can mix scenes with and without
  text, or carry no text at all. An empty title scene leaves the thumbnail without a box, and the
  video is listed under its topic.
  - yellow background (`#FFD60A`) with black text (`#111111`). Outlined text without a box was
    rejected as the default because it is hard to read on bright photos; it is offered only as the
    opt-in "Không hộp" preset below;
  - bold, centered, at most 960 px wide; uppercase by default. "Dạng chữ" on a video's Thiết lập
    (and on Cài đặt › Mặc định video) keeps the text as typed instead, for the content scenes and
    their text layers, and on its own for the title ("Dạng chữ tiêu đề"); the red marked words keep
    their colour either way, and the editor's previews are drawn the same way;
  - "Nền tối mờ sau chữ" (Thiết lập › Chữ & phụ đề › Các cảnh, and Cài đặt › Mặc định video; off by default):
    a black band across the frame's width behind the content scenes' text, 45% at its darkest over the text
    and easing to nothing 260 px above and below it, so the text reads on a busy photo and the rest of the
    photo stays as it is. The title scene has none; the editor's previews draw it too;
  - "Ẩn chữ sau X giây" (only a video of the topic group "PC Shopee": Thiết lập › Chữ & phụ đề › Các cảnh "Thời gian hiện
    chữ", Suốt cảnh / 2 / 2,5 / 3,5 giây, 2,5 for a new PC Shopee video; and "Hiện chữ" on each content scene, 1 to 6 s in
    half seconds, over the video's): a content scene's text box shows from the scene's start for X seconds, then fades
    out over 0.25 s and is not drawn after, with the dark band behind it. The title scene and the last scene (the call to
    action) keep their text, and so does a scene whose X is within 0.3 s of its end. The logo is not touched. Not built
    yet from the spec: the text also shrinking to 96% as it fades. Every other group has none of this and renders as before;
  - "Phụ đề theo giọng đọc" has a fourth choice "Cộng dồn" for PC Shopee ([decision](decisions/2026-11-27-cumulative-captions.md)):
    the narration's words pile up in the lower zone (from 62% down) in the Neon game look (Bungee capitals, white, marked
    words aqua on their own larger line, dark outline, cyan glow, no box) and a phrase clears for the next; it replaces the
    content scenes' text (not the title's or the last scene's);
  - PC Shopee's compact text ([decision](decisions/2026-11-27-pc-text-tiers.md)), chosen on Thiết lập › Chữ & phụ đề and set for
    a new PC Shopee video: the title in three tiers (a 52 px small line, a 104 px main line in the look's marked colour, a
    64 px sub line, an optional orange "-50%" label tilted at the top right), at most 22% of the frame's height, starting
    290 px down, no box; a content scene's text in two (an orange numbered circle with a 80 px main line, then a 54 px sub line),
    at most 15% of the height, starting 290 px down, or in the lower zone (centred 68% down) when the scene is "Dưới"; looks Neon game, Thương hiệu, the five title presets ([decision](decisions/2026-11-27-title-presets.md)),
    and Thương hiệu ([decision](decisions/2026-11-27-pc-text-styles.md)). The last scene keeps its text box;
  - keywords marked `*...*` are drawn in red (`#E10600`);
  - long text wraps and shrinks, and is rejected only if it still does not fit: the title starts
    at 96 px and shrinks to 64 px (at most 5 lines); body text starts at 84 px and shrinks to
    60 px (at most 3 lines).
- **Body scenes:**
  - one item per scene, 3–5 seconds each (the renderer accepts any length of 1 s or more);
  - the item name plus one benefit line, separated by a manual line break;
  - text box at the top, starting 290 px down, clear of the apps' top bar; a member may drag it elsewhere inside the
    safe zone (see "Vị trí chữ" above).
- A card ("Thẻ") or a square inset photo reaching up to the text's place sends that scene's text to the bottom, unless
  a member placed it. A full-width inset goes under the text instead and never moves it.
- **Vùng an toàn** ([decision](decisions/2026-11-28-safe-layout.md); the numbers are in
  [reels_render/layout.py](../worker/src/reels_render/layout.py)), the same for every video and group:
  - "TikTok, Facebook" (default): text between x 65 and 1015, from y 290; captions end at y 1530; no text goes lower.
  - "Mọi nền tảng" (also Shorts, Instagram, ads): x 65–888, from y 290; captions end at y 1248.
  - A text nobody placed (title or scene) starts at y 290, centred across (moved left only when the right edge asks);
    captions are at most 696 px wide in the middle; the logo's ring is 120 px in the top right corner, over the text
    (y 160–280, its right side on the zone's: x 895 or 768), unless the video moves it, anywhere from y 120 down
    ([decision](decisions/2026-11-28-logo-top-corner.md)).
  - Sizes, fonts and styles are each video's and its topic group's own.
- **Motion:** every scene zooms in linearly around the centre, from 1.00 to 1.12. Scenes are
  joined by a 0.4 s crossfade centred on the boundary, so the total length equals the summed
  scene seconds.
- **Audio:** by default no music: the video has a silent track, and members pick music (from
  Claude's suggestions) inside TikTok or Facebook when posting, because those libraries cannot be
  used outside their apps and an uploaded copyrighted MP3 can get the video muted or demonetized.
  A member may add one MP3 per video, uploaded or picked from the team music library, at 25%
  volume by default, looped or cut to the video length with a 1.5 s fade-out.
- **Narration:** each scene's voice text, read in the ElevenLabs "Adam"
  voice, mixed at full level over the music, starting 0.2 s into the scene. A scene whose narration
  is longer than its seconds is lengthened to fit. The "Giọng đọc" card turns it off for the whole
  video. A scene with an empty voice text reads its on-screen text instead, and the editor shows
  what it will read; only a scene with neither is silent.
- **Font:** must render Vietnamese diacritics. The default is Be Vietnam Pro Black.
- **Length:** derived from the scene count. A title scene plus 5–7 scenes runs about 30–55 seconds with narration, which lengthens scenes to fit.

### Presets

Each video picks one of each ([reels_render/options.py](../worker/src/reels_render/options.py));
free colour or size sliders are not offered. A person watches a sample of each before they are
relied on (samples in the PR that added them).

- **Transition:** Mờ dần (the 0.4 s crossfade above), Cắt thẳng (hard cut; each scene is exactly its
  seconds), Trượt (the next scene slides in from the right over 0.4 s), and since 2026-11-19 Phóng qua
  (`zoomin`), Nháy sáng (`fadewhite`), Chớp đen (`fadeblack`), Nhoè lia (`hblur`) and Lướt mượt (`smoothleft`),
  the scene transitions `zoom`, `flash`, `black`, `blur` and `smooth_slide` below. Every one takes the same 0.4 s,
  so the total length is the same for all of them; the studio's bar offers the same eight.
- **Cỡ chữ** (`text_size` for the content scenes, `title_text_size` for the title; on "Thiết lập" › Chữ and on
  Cài đặt › Thiết lập mặc định): Lớn (the original template: the largest font that fits, the title 96 down to
  64 px in at most 5 lines, a scene 84 down to 60 px in 3), Vừa or Nhỏ. Vừa and Nhỏ start from the font Lớn would
  choose ×0,82 and ×0,68, never below 54 / 44 px for the title and 50 / 42 px for a scene, and shrink further only
  to fit, so they are smaller even for a long title, and a text too long for Lớn may fit at a smaller size (the
  "Chữ tràn hộp" check follows the size chosen). Requested by members: a long title filled half the screen.
- **A scene's own effects** ([reels_render/effects.py](../worker/src/reels_render/effects.py)), set in the
  studio's "Chỉnh cảnh N › Hiệu ứng", content scenes only (the title opens the video and is its cover):
  the transition into the scene, one of Mờ dần, Cắt thẳng, Trượt sang trái, Trượt lên, Quét ngang, Phóng
  vào, Mở vòng tròn, Qua màu đen, Chớp trắng, Hoà tan, Nhoè ngang, Vỡ điểm ảnh, Lướt mượt ("Theo cả video" takes the
  video's); and a colour preset graded on the picture only, never the text box: Gốc (as shot), Tự nhiên,
  Tươi sáng, Rực rỡ, Điện ảnh, Xanh cam, Phim cũ, Phim mờ, Nắng vàng, Ấm, Lạnh, Đêm xanh, Trầm, Pastel,
  Đen trắng. Every transition takes 0.4 s around the boundary, so the length never changes; a Cắt thẳng among
  other transitions cuts 0.2 s before the boundary. The phone shows each with CSS, close to the MP4 but not
  the same (no curves or per-tone colour in CSS). A clip's speed (0,5× to 2×) is offered there too. Sample:
  [samples/hieu-ung.json](../samples/hieu-ung.json) shows every transition and colour.
- **Text and sticker layers** ([reels_render/layers.py](../worker/src/reels_render/layers.py)), content scenes
  only, any number per scene, each for its own seconds from its own second of the scene (cut at the scene's
  end), centred where it was dropped and kept inside the frame, on top of everything (captions included). A text
  layer: its words (`*word*` in the accent colour, line breaks kept), Chữ viền (white, black outline, yellow
  accent) or a box (Hộp vàng, Hộp đen, Hộp trắng, Hộp đỏ), Nhỏ / Vừa / Lớn. A sticker, drawn by the render core
  itself (no image files): Mũi tên xuống, Mũi tên phải, Khoanh tròn, Ngôi sao, Trái tim, Dấu tích, Dấu X, Nhãn
  MỚI, Nhãn HOT, Nhãn SALE, and the kitchen set Lá xanh, Bát canh, Đôi đũa, Chén trà, Quả táo, Bông hoa (flat, white-edged, 2026-11-15),
  at 160, 240 or 340 px. The kitchen set and Trái tim, Ngôi sao, Dấu tích also cover a blurred patch the scene's
  text leaves showing (MCP, [chatgpt.md](chatgpt.md)). Sample of the set: [samples/sticker-nha-bep.json](../samples/sticker-nha-bep.json). Entrance: Hiện ngay, Mờ dần, Trượt lên (from 120 px lower),
  Trượt từ trái (from off the frame), each over 0.3 s and fading in. The studio shows the exact picture the render
  lays on. Sample: [samples/lop-chu-sticker.json](../samples/lop-chu-sticker.json).
- **Sound** ([reels_render/sounds.py](../worker/src/reels_render/sounds.py)), any scene, the title included.
  Sound effects made by FFmpeg itself (no sound files, so nothing to license): Vút, Lướt nhanh, Ting, Bụp, Tách,
  Bùm, Dâng lên, Hoàn thành, Sai rồi, Tiền về, Nhịp tim; each from its own second of the scene, at Nhỏ (×0,5), Vừa
  or To (×1,6), added over the music and narration. A scene's own music level: Tắt nhạc, Nhạc nhỏ (×0,4) or Nhạc to
  (×1,6), else the video's. "Bài nhạc bắt đầu từ giây" skips the song's intro for the whole video (0–600 s; past
  the end the song loops from its start). The studio plays the same sounds (the api makes them with the same
  filters) at their seconds, but a browser cannot play louder than full, so "To" and "Nhạc to" may sound like
  "Vừa" there. Sample: [samples/am-thanh.json](../samples/am-thanh.json), rendered with any music.
- **Mẫu dựng** ([autoedit.py](../api/src/reels_api/autoedit.py)): the effects above as rules for any video: the
  transitions into the content scenes in turn, one colour, sounds on every content scene and on the title, the
  title's music level, and layers on the last scene. "Gợi ý của app": Phóng vào, Trượt sang trái, Mờ dần, Quét
  ngang in turn, a soft "Vút" at the start of every content scene, a soft "Dâng lên" on the title, and "Lưu video lại
  *để xem sau nhé!*" sliding up near the top of the last scene. Applying a template replaces the transitions and
  colour and adds its sounds and layers (never the same one twice). Its layers never go on a last scene that has
  text or narration: that is the script's own call to action, so it is kept as written and only the template's
  other parts apply. A member's template is saved from a video in the
  studio (its scenes' transitions, most used colour, the first content scene's sounds that has any, the title's
  sounds and music level, the last scene's layers). Cài đặt › Mẫu dựng lists them (rename and remove, both shown to the
  template's maker only; "Xoá" first says how many members put it on their new videos and which groups hold it) and
  picks, under
  "Của tôi (theo người dùng)", the one put on the signed-in member's own new videos as soon as their scenes are
  written (AI script, clone or "Tự viết"); none by default, and a teammate's choice never reaches them.
  "Tạo video" with "AI viết kịch bản" has the box **"AI gợi ý hiệu ứng"** (off by default): the AI then picks each
  scene's transition, colour, a sound and a few lines of text in the same call (see
  [content.md](content.md#script-generation-contract)), changeable in the studio like any effect.
- **Motion (photos only):** Zoom vào (the default), Zoom ra (from the zoom back to 1.00), Lia ngang
  (held at the zoom, travelling left to right), Đứng yên; these four move at a steady rate. Added on 2026-11-19,
  easing in and out (sine) like a camera operator's move: Ken Burns chéo (zooming in while drifting from the top
  left to the bottom right), Lia dọc (held at the zoom, top to bottom), Cầm tay (held at half the zoom, shaking by
  two waves of unrelated periods within 60% of the room that leaves, so no edge shows) and Đẩy nhanh (all the way
  in over 0.3 s, easing out, then held). **Độ zoom:** Nhẹ 1.06, Vừa 1.12, Mạnh 1.18, Cực mạnh 1.6 (a low-resolution
  photo can look soft at it).
- **Text box:** a team box style ("box": its box colour, opacity, text and keyword colours, copied
  into the video; with nothing chosen it is the yellow box) or Không hộp. Opacity: Đặc 100%, Hơi
  trong 88%, Trong 70%, Rất trong 45%, Không nền (drawn exactly as Không hộp, the box colour as the outline's). The older presets below are no longer offered on the page and stay only so
  videos made with them render as before: Vàng (the default above), Trắng (white box, black text, red keywords), Tối (near-black
  box at 88%, white text, yellow keywords), Đỏ (`#E10600` box, white text, yellow keywords), Không
  hộp (white letters with a black outline 9% of the font size, yellow keywords). **Colours:** the
  text, the keywords and the box (the outline without a box) are each Theo kiểu (the style's own) or
  any colour, from a swatch or the picker; a custom box keeps the style's opacity (Tối stays 88%).
  Every colour is drawn as chosen: a pair below WCAG contrast 3 (text or keywords on their box or
  outline) only warns. Keywords on Theo kiểu take the style's keyword colour unless it is within
  RGB distance 100 of the text or below contrast 3 on the box, then the style's alternate (black on
  Vàng/Trắng, white on Tối/Đỏ, red without a box), then red, yellow, white or black. Near-black letters
  (luminance under 0.05) without a box get a white outline. The thumbnail and the scene previews are
  drawn in the chosen style and colours. **The title's look:** by default the title scene follows the
  choices above; it can instead have a look of its own (style, colours and opacity, the same choices
  as the scenes'), which wins over everything else. Videos made with the older "Kiểu tiêu đề: Hộp
  vàng" keep the original yellow box and black text on the title, whatever the scenes use.
- **Narration:** the voice (any of the account's ElevenLabs voices; the server's default otherwise),
  the speed (a tempo factor from 0.7 to 1.5 in steps of 0.05, applied with FFmpeg to the narration
  ElevenLabs returns; presets saved before the slider read as 0.8 / 1.0 / 1.2), the level (0–100%), and "Nhỏ nhạc khi có giọng
  đọc", which compresses the music under the narration (a sidechain, about a quarter of its level).
  Changing the voice or speed makes the narration again on the next render.
- **Captions (phụ đề theo giọng đọc):** content scenes with narration only, never the title scene.
  White bold 58 px text on a rounded black box at 67%, at most two lines and four words, at most 696 px wide, centred,
  its bottom on the captions' floor (y 1530, or 1248 on "Mọi nền tảng"; [decision](decisions/2026-11-28-safe-layout.md)). When the scene's text
  is still on screen where the caption would land, the caption goes just over it.
  "Từng cụm" shows each phrase while it is read; "Từng từ" also lights the word being read in
  yellow. Phrases break after punctuation. The timing is an estimate spread over the narration by
  letters, not ElevenLabs' timestamps, so it can run slightly ahead or behind.

### "MP4 tải lên" (a finished MP4)

A third kind, outside the two below and never a group's "Kiểu video": a finished MP4 sent in whole
([decision](decisions/2026-11-26-upload-mp4.md)). "Import MP4" sits beside "Tạo video" on the Video page (a group picker,
an optional idea of the group that has no video yet, title, caption, hashtags, a drop zone and a progress bar) and on every
plan idea without a video (the group and idea fixed). The list tags it "MP4 tải lên" and filters by "Kiểu video". Its page
shows the MP4's player, "1080×1920 · 27,4s · có tiếng", "Tải lên bởi … · dd/mm hh:mm", the sender's note and "Thay MP4"
(until it is posted) in place of the scenes; it has no "Kiểu video", voice or template and no "Thiết lập" tab, and "Đăng
bài" is the same as for any video, behind the same "Duyệt". The player
([UploadStage](../web/src/components/video/UploadStage.tsx)) has "Xem trước" (the sent file with each text over it for
its seconds, dragged into place) and "Bản đã xuất". Beside it
([UploadEdit](../web/src/components/video/UploadEdit.tsx), never in view mode): "Chữ trên video" (rows of text, "Trên /
Giữa / Dưới" or "Đã kéo", "Từ giây", "Tắt sau" (3s for a new text, empty: to the end), "Thêm chữ"), "Thiết lập chữ" (the
title scene's box style, colours, size, case, font and "Vùng an toàn"), "Nhạc nền" (the music panel, plus "Phát bài nhạc
từ giây") and, stuck at the foot, "Xuất video", enabled only with a change not yet exported; "Đang xuất video…" while its
job runs
([decision](decisions/2026-11-30-upload-text-music.md)).

### "Cấu hình Build PC" (2026-12-05, [decision](decisions/2026-12-05-sansale-buildpc-page.md))

Header "Cấu hình Build PC" with "Hướng dẫn" and "+ Tạo cấu hình". A labelled select "Cấu hình" (`<platform or name> · <purpose> · 30
triệu — x/8 món`), "Sửa" and "⋯" (Xoá cấu hình, confirmed). Four tiles in a grid (`auto-fit, minmax(220px, 1fr)`): Ngân sách (with
"Dự kiến 8 món"), Đã chi (the deal prices of the parts whose episode was made, i.e. that have a video; "Còn lại"; a product only chosen
in "Món tiếp theo" is not counted), Tiết kiệm so với giá tham khảo (made parts with both prices; the same rule, so both
tiles always agree with Tiến độ), Tiến độ ("x / 8 món" over an eight-segment bar, orange when done). "Món tiếp theo · Tập n · <part>" is
the part with the lowest number and no video, in a frame with a 2 px orange border: the stock select (names that say the
part first, "Hiện cả kho") or, after the "Chọn từ kho / Tự điền" switch, a typed product (name and deal price; the part
holds one or the other), "Giá deal (lấy từ kho)" read-only, "Giá tham khảo sàn khác", "Mẫu video" ("Tự chọn, khác tập
trước" or a picked look, "Chọn mẫu khác") and the one orange button "Tạo tập n", locked with its reason written beside it
(no product, no reference price, deal not under reference) and linked by `aria-describedby`. "Cả bộ 8 món" is eight wrapping
rows: made (green number, product, deal and reference price, "Chưa render"/"Đã render", "Mở video"), the next one (light orange,
"Đang làm: chọn sản phẩm ở khung phía trên"), the rest grey "Chưa tới". Test ids: `buildpc-stats`, `buildpc-next`,
`buildpc-next-reason`, `buildpc-look`, `buildpc-list`, `buildpc-row-n`, `slot-product-n`, `slot-episode-n`, `config-select`, `buildpc-entry`, `buildpc-manual-name`, `buildpc-manual-price`.

### A "Săn Sale" video's page (2026-12-05, [decision](decisions/2026-12-05-sansale-video-kind.md))

A video of kind `sansale-buildpc` or `sansale-review` has no scenes, so `/videos/[id]` draws `SansaleReview` instead of the
scenes page. A white header bar: back arrow (`aria-label` "Quay lại Cấu hình Build PC" or "Danh sách video"), "Tên nội
bộ · Build PC · Tập n / 8" (or "Review đơn") over the name, the status (said here only), the one main button and "⋯"
(Tải MP4, Xóa video). The main button is the step the video is at: "Render" (a Build PC episode or a review), "Đang render…" / "Chờ render…" (disabled,
the page polls), "Render lại" when the data changed after the MP4, "Đã render" (disabled) when it matches. A line beside it says why or what happened (the last error
when a render failed). The header has no progress percentage: the job reports none. Under the header, when `sansale.problems` is not empty, a "Cần xem lại" box: one row per problem with its words and
a link that scrolls to and focuses the input (`data-field`). Two columns that wrap (stacked on a phone): left 340 px, the
9:16 preview (the template's still: its colours and the hook lines, "Chưa render" until there is an MP4), "15 giây" (the api's `sansale.seconds`: 28.4 with three feature scenes and the fit scene) ·
1080×1920", "Mẫu đang dùng" with "Đổi mẫu" (a dialog of the ten looks) and the save line ("Đang lưu…", "Đã lưu"); right,
the scene strip of a Build PC episode (`SansaleScenes`), the same for a review ([decision](decisions/2026-12-10-review-scene-strip.md)): "Chung" (name, prices, shop of a review, voice, template, post title, music), then "Các cảnh" with one scene open at a time (hook, product, price, the features, the verdict of a review, the end), each with its caption, its "Lời đọc", the made seconds and "Nghe", and "Khi đăng". Every change is sent 600 ms after the last key.
Inputs are 44 px high with real `<label>`s. Test ids: `sansale-page`, `-header`, `-primary`, `-render-soon`, `-problems`, `-problem`,
`-preview`, `-not-rendered`, `-template`, `-look-picker`, `-look`, `-hook`, `-product`, `-review-block`, `-narration`, `-length`, `-voice-cost`, `-make-voice`, `-line-<key>`, `-music`, `-post`,
`-save-status`, `-publish`. "Đăng bài" (`PublishButton`, the same drawer as the other videos) sits beside the Render button once there is an MP4 that matches the data, a disabled button with a tooltip while it is outdated; the posts are listed in "Khi đăng" (`PostRows`) ([decision](decisions/2026-12-07-sansale-publish.md)). A Build PC episode has the "Tính năng" and "Hợp với ai" cards (`SansaleFeatures`, test ids `-features`, `-feature-<n>`, `-focus-<n>`, `-add-feature`, `-fit`) above "Lời đọc" ([decision](decisions/2026-12-07-sansale-features-page.md)). Not drawn yet: "Nhân bản". The sound: [decision](decisions/2026-12-07-sansale-voice-music.md).

### Video Modes ("Kiểu video")

A video is one of two kinds, chosen in "Tạo video" (except "Từ video mẫu", whose scenes are cut from the sample)
and changed at any time on the video page's "Kiểu video" switch, above the scenes, which asks first and says that every photo, clip
and "Ảnh món" is kept. "Tạo video" starts on the topic group's "Kiểu video" (Kho kiến thức, "Xen kẽ theo ngày"
resolved for today in Vietnam) and says so under the strip ("Theo kiểu video của nhóm: …, hôm nay …"); picking the
other kind makes it that video's only ("Chỉ video này; nhóm đang theo …"). A video made without the dialog (the
team's AI through MCP, the assistant) takes the group's too:

- **Slide ảnh** (the default, every older video): each scene over its own photo or clip, as below.
- **Video xuyên suốt:** one photo or clip, the title scene's, runs under the whole video ("5 công dụng của chuối
  xanh"). The title card says so; the content cards hide their picture, search terms and photo prompt unless a
  photo layer shows the scene's photo. Scenes join by hard cuts and the text fades in and out (0.3 s), so the
  backdrop never jumps; a short clip loops from the title scene's "Bắt đầu từ giây". In the studio a content scene has
  no transition, colour or speed of its own. Such a video uses only half-frame photos ("Ảnh chèn nửa khung", below;
  2026-11-09): a scene that names a dish gets one showing the scene's own photo, chosen with the scene's usual picture
  tools (shown on the card while it has no photo of its own), or a photo picked for it. The "Ảnh món" settings
  (frames, sizes, places, entrance) are gone from the page; an older video's "Ảnh món" still renders, and its card
  offers "Đổi ảnh món thành ảnh chèn". The preview and each card's frame play the backdrop under every scene, as the
  MP4 does.

**Thẻ** (2026-11-15, the comment-reading pages; slide videos and backdrops alike): a screenshot card of its own,
kept whole, centred across and hung from its top edge, under the scene's text and the other layers. A content scene's
card has a folded **"Thẻ (ảnh chụp bài đăng)"** under its fields (open, titled "Thẻ · hiện dần N phần" or "Thẻ", once
it has one; also a "Thẻ" section in the studio's "Chỉnh cảnh"): without a card, a line saying what it is and "Tải ảnh
thẻ", "Từ Kho" and "Dán link ảnh thẻ" + "Dùng"; with one, the card (160 px wide) beside "Cỡ thẻ (% bề rộng khung)"
(a 50–100 slider, saved on release), "Mép trên" (px, saved on leaving the field) and "Xoá thẻ" (asks first), then the
same three ways to change its picture (which keeps its size and place and drops its parts), then the "Hiện dần"
switch. On, it says to click the card to add a cut: each click draws a dashed pink line numbered with its part, and a
row per part, "Phần N" with a text field for the words read while it comes in (the first part starts with the scene's
narration) and a bin that merges it into the part below; "Lưu hiện dần" saves (the scene's narration becomes the
parts' words in order), "Huỷ" drops the changes; off, the parts go. An assistant does the same with
`set_scene_card` and `set_card_reveal`. On the studio's phone it is drawn in the scene's
picture like an inset photo and dragged only up and down by its top edge; deleting it asks first, as its own copy goes
with it. A card shown part by part ("Hiện dần") grows down on the phone as in the MP4: the rows below the part shown
stay hidden, nothing faded in ahead. Its name in lists is "Thẻ".

**Ảnh chèn** (only a "Video xuyên suốt"; a slide video has none, its scene's photo already fills the frame;
[2026-11-29](decisions/2026-11-29-inset-full-width.md)): the scene's photo across the frame, under its text, with the
margin above it equal to the one below it (86 px by default; a low photo gets wider, still equal, margins). A square or
wide photo shows whole; one a little taller than the room is cut top and bottom (at most a fifth), where "Vị trí cắt"
says; a taller one is shrunk whole and centred. Square corners at full width, rounded when narrower. A longer text
moves it down by itself; dragged by hand it stays put. It may reach the platforms' caption area at the bottom. It
shows with the scene's narration until the next scene, under the text, captions and the other layers; one photo layer
per scene. The last content scene is no different ([2026-11-29](decisions/2026-11-29-inset-on-last-scene.md)).
**Insets made before** keep the square: rounded, "Cỡ ảnh" 30–45% of the frame's height on each side, centred across.

A content scene's card on a "Video xuyên suốt" is laid out as a slide video's scene (2026-11-16; a 150 px grid from
2026-11-12 until then): on the left the 182 × 324 preview (the backdrop playing, the inset photo over it, the scene's
text box on top, as the render lays them) with **"Chỉnh vị trí chữ & ảnh chèn"** under it (the primary button, as wide
as the preview, its label on two lines, always there, with or without an inset); beside the preview the scene's own
picture tools in the same 222 px column as a slide video's scene ("Lấy ảnh", "Tìm ảnh", "Tạo mới"), while the inset
shows the scene's photo (or on an older scene's "Ảnh món"), with "Chỉnh khung" and "Sửa ảnh" under it; on the right
the text, narration, "Số giây", "Bắt đầu từ giây", "Từ khóa tìm ảnh" and "Prompt ảnh AI", with a small yellow "Chữ
đang đè lên ảnh chèn" when the saved text box covers part of a square inset or one placed by hand (never blocking), then the **"Ảnh chèn"**
block under them. A card narrower than 700 px puts the fields under the picture, and narrower than 440 px the tools
under the preview, as on a slide video's scene.

The block is its title and a switch on one row. Off, one line, "Đang tắt. Bật để chèn ảnh của cảnh.". On, for a
full-width inset: "Cỡ ảnh: 100% (full ngang)" with a "Full ngang" button and its slider (30–100); "Khung ảnh"
("Tự động (cắt theo vùng trống)" / "Không cắt"); only while the photo is really cut, "Vị trí cắt" (a "Trên … Dưới"
slider) and "Chỉnh khung" (a window with the whole photo and the kept part as a frame dragged up and down, or by the
arrow keys; "Lưu" / "Huỷ"); "Lề trên/dưới" (px, saved on leaving the field), which becomes "Mép trên" with "Vị trí
gốc" once placed by hand; and a line saying which of the two it is. Sliders move the preview while they are dragged.
For a square: the "Cỡ ảnh" slider (30–45, "Cỡ ảnh: 32% (hẹp hơn video)"), then "Dùng bố cục full ngang". The inset always shows the scene's photo, so changing
the scene's photo with the left column's tools changes it too; the block has no picture buttons of its own. An inset an
older edit gave a photo of its own keeps rendering it, with "Đang dùng ảnh riêng chọn từ trước." and "Dùng ảnh của
cảnh" in the block. Turning the switch off asks first only for such an inset (its own photo is lost); turned on again
while the card is open, the inset comes back with the layout, size and place it had. The Trên / Giữa / Dưới buttons are
gone. "Thiết lập" › "Hình ảnh" (and "Thiết lập mặc định", its own card) has "Cỡ ảnh chèn" and "Lề trên/dưới ảnh chèn"
for the scenes that set none of their own.

The button opens one window, titled "Vị trí chữ & ảnh chèn" ("Vị trí chữ" without an inset), with two tabs, **Chữ**
and **Ảnh chèn** (only Chữ without an inset), opening on Chữ, and "Bấm vào chữ hoặc ảnh chèn rồi kéo lên xuống (hoặc
dùng phím mũi tên); luôn ở giữa theo chiều ngang." Over a 9:16 frame drawn as the render lays it, the open tab's one is
dragged up and down (mouse, touch, or the up and down arrow keys, 10 px a press): `ns-resize` cursor, dashed outline
and ⇅ beside it; the other is dimmed (opacity 0.55) with a thin white dashed outline, and pressing it opens its tab and
drags it. The text stays inside the video's safe zone (darkened above and below it on the Chữ tab). A full-width inset
follows the text as it is dragged; dragged itself, it is placed by hand (and shrinks or is cut if dragged too low). A
square goes from flush with the top edge to flush with the bottom edge. "Vị trí gốc" puts the open tab's one back (the
inset under the text again, or the square flush with the bottom edge; the text unplaced), "Lưu" saves both and closes,
✕ drops what was not saved. The title scene and slide videos keep "Vị trí chữ" on the picture, as before.

Every preview clip in a scene card and its windows is muted from the moment it is made (the `muted` attribute written,
not only the property), so editing never plays a clip's sound; the clip player with controls starts muted and plays
sound only when a member turns it on.

"Nghỉ sau lời đọc" (Thiết lập › Âm thanh: Ngắn 0,4 s, Vừa 0,7 s, Dài 1 s) is the pause after each scene's
narration for scenes whose seconds follow it; changing it changes those scenes' seconds at once.

### Video Scenes

Any scene, the title scene included, can use a short video clip instead of a photo. The clip
takes the photo's place in the frame. Everything else stays the same: the text box, its
position, narration, music, and the crossfade. Upload limits, storage, and render details are in
[architecture.md](architecture.md#scene-video-clips).

- **Editor:** the scene card has "Tải video lên" (MP4/MOV/WebM, up to 50 MB). A scene with a clip
  shows a muted looping player, a "Bắt đầu từ giây" field next to "Số giây", and "Xoá video".
  A scene has a photo or a clip, never both. Switching from one to the other ("Tải video lên" on
  a photo scene; "Tải ảnh lên" on a clip scene) asks first.
- **Length:** a new clip sets the scene's seconds to the clip's length minus the crossfades around
  it, at most 10 s. Members may
  change both fields. A scene longer than the clip left after its start holds the last frame for
  the rest of the scene and shows a yellow warning, "Video ngắn hơn cảnh, khung cuối sẽ đứng yên", with **"Lặp clip"**
  beside it (2026-11-14): the clip then starts again from its start time for as long as the scene lasts, the
  warning goes, and "Clip lặp lại" with "Bỏ lặp" shows under the picture. "Lặp clip" and "Tiếng gốc" exclude each
  other (a looped clip's words would drift from their captions); a new or removed clip is not looped.
- **Fixes beside the reasons** (2026-11-14): a scene's reason has a button when one step fixes it: "Lặp clip" (above),
  "Tải ảnh lên" ("Cảnh chưa có ảnh", the card's file picker), "Nhập từ khóa", "Sửa chữ", "Sửa lời đọc" and "Sửa số
  giây" (the cursor goes to that field). None in view mode, while the video is locked, or on the studio's list.
- **Title scene as a clip:** the hook box appears on the very first frame with no fade-in. The
  thumbnail and the title-scene preview are the clip's frame at the start time, so the first
  frame of the MP4 still matches the thumbnail. Members choose the start time so that this frame
  is a good still.
- **Motion:** a clip gets no Ken Burns zoom, because it already moves. Adding a zoom on top of
  camera motion looks shaky. Photo scenes keep their zoom, so a video can mix photo and clip
  scenes.
- **Sound:** a clip's own audio is always dropped. The soundtrack is only the music and narration,
  so nobody's camera noise or copyrighted sound ends up in the MP4.
- **Source footage:** vertical 1080×1920 at 30 fps renders best. Other sizes are cover-cropped
  from the centre, and other frame rates are converted to 30 fps (24/25 fps material may judder
  in slow pans, see [Smooth Motion Rules](#smooth-motion-rules)). Clips should be steady, without
  fast pans, and contain no text or watermarks.

### Food Pairing Template (planned)

This is a second template, for the [food pairing formula](content.md#food-pairing-formula-planned).
The reference was 720×1280. Here it is scaled to the 1080×1920, 30 fps frame.

| Segment | Layout | Default length |
|---|---|---|
| Hook | Full frame: B-roll of the main food (e.g. a vegetable garden) with the hook box; an uploaded clip renders as a [video scene](#video-scenes) | 2.3 s |
| Pairing 1…N | Split frame: B-roll strip on top, pair plate below | 3.5 s each |
| Bridge (between pairings) | Full frame B-roll | 0.8 s |

With 4 pairings, the total is 2.3 + 4 × 3.5 + 3 × 0.8 = 18.7 s. It ends on the last pairing,
with no bridge and no CTA.

- **Split:** the top strip takes the upper third (y 0–640) and the plate photo takes the rest
  (y 640–1920). The two meet at a straight cut with no border.
- **Plate photo:** shot top-down with a white plate on a wooden table, cover-cropped so that the
  food sits between y ≈ 760 and y ≈ 1400. The bottom ~25% (y > 1440) is hidden under the Facebook
  caption and buttons.
  - The panel is 1080×1280 (27:32), a portrait rectangle, not a square. Source photos should be
    4:5 (e.g. 1080×1350), which loses only about 70 px of height to the crop. A 1:1 photo must
    be scaled up to 1280 px high and then loses about 100 px on each side, which can cut off X
    (left) or Y (right) at the plate's edges.
  - The plate is not centred in the panel. The panel's centre (y = 1280) would push the lower
    half of the plate under the caption area. The plate sits in the upper half of the photo, with
    empty table below it.
  - The pair's image prompt therefore becomes "top-down, white ceramic plate on wooden table, [X]
    on left, [Y] on right, plate in the upper half of the frame, empty wooden table below, soft
    natural light, photorealistic, 4:5". Uploaded or stock photos follow the same framing.
- **Hook box:** the same yellow box with black, bold uppercase text in 3 lines, centred, in the
  upper third of the frame. Pairings and bridges carry no text.
- **Audio:** soft instrumental piano and no narration. The narration switch is off by default for
  this template.

### Smooth Motion Rules

The rules below keep motion and cuts smooth. The ones marked (built) describe the current
renderer ([graph.py](../worker/src/reels_render/graph.py),
[timeline.py](../worker/src/reels_render/timeline.py)). The rest are rules for the
pairing template and for later tuning.

- **Constant frame rate (built):** the output is 30 fps CFR. Scene lengths are rounded to whole
  frames cumulatively, so durations never drift. B-roll footage must be converted to 30 fps
  (`fps=30`) before use. Material at 25 or 24 fps should be avoided: converting it repeats
  frames, which shows up as judder in slow pans.
- **No zoom jitter (built):** photos are scaled to 2× the frame before `zoompan`, so its
  integer crop steps fall below one output pixel. Fine textures such as wood grain or a plate rim
  can still shimmer. The fix is a slower zoom or `PRESCALE = 3–4`, at the cost of render time.
- **Slow, steady zoom:** zoom by 6–12% over the whole clip, at a steady rate (linear for the four original
  motions; the ones added on 2026-11-19 ease in and out).
  Short clips need a smaller range: a pairing of 3.5 s should zoom from 1.00 to 1.06 at most,
  because a range that suits 5 s looks rushed at 3.5 s. The zoom must not restart within one
  continuous shot.
- **A continuous top strip:** across all pairings and bridges, the B-roll is one unbroken clip:
  a single input that is trimmed and overlaid, never restarted per segment. Only the plate below
  cuts. The eye then reads the cut as "the plate changed" rather than as a jump.
- **Match cuts:** every plate shares the plate, table, camera angle, light, and the plate's
  position in the frame (upper half, 4:5). Only the food changes, so a hard cut looks like a swap,
  not a jump. The AI image prompt stays fixed apart from `[X]` and `[Y]`. Stock photos with different angles are
  rejected for this template.
- **Cuts on the beat:** the pairing template uses hard cuts with no crossfade, as the reference
  does. When a track is chosen, each boundary snaps to the nearest beat within ±0.15 s, at whole
  frames. The total length may change by a few frames. A crossfade (built: 0.4 s in the default
  template) suits slow, full-frame photos. On a split frame it blurs the two plates together.
- **Loop-friendly ending:** the last pairing ends with a hard cut and no music fade-out. The
  built 1.5 s fade is turned off for this template, and the track is cut at a beat. When the
  platform loops the video, it then jumps straight back to the hook with no silent gap.
- **Hook on the first frame (built):** the text box appears with no fade-in, so the thumbnail and
  the first frame are the same.
- **Encoding (built):** libx264, `-preset medium -crf 20`, yuv420p, `+faststart`. For the
  platforms' second compression pass, CRF 18 and a 2 s keyframe interval (`-g 60`) keep motion
  cleaner after Facebook re-encodes the video. This should be measured before adoption.

## Edit history ("Lịch sử")

Where something is edited, its history is shown there, not on a page of its own
([decision](decisions/2026-11-09-edit-history.md)). Kho kiến thức is the first place it is shown:

- **Under the group's name**, after "N video, N prompt đã sửa": "<member> sửa <part> lúc dd/mm/yyyy hh:mm" (Vietnam
  time), a link that opens the group's whole history, each entry naming the parts it changed.
- **"Lịch sử" on each card** (every prompt, Từ cấm, Gợi ý tìm ảnh, Giọng mặc định của nhóm, Kiểu video của nhóm, Chuyển động & âm thanh của nhóm, Chữ & phụ đề của nhóm, Prompt
  kế hoạch) opens a
  drawer on the right, newest first. Each entry: its action as a tag (Tạo green, Sửa blue, Xoá red, Khôi phục gold),
  the member, the time, "qua Claude" or "tự động" when it did not come from the web, and "Đang dùng" on the latest.
  - A prompt or a text: "+N −M dòng" and "Xem khác biệt", a dialog with the lines removed (red, "−") and added
    (green, "+") against the version before.
  - The banned words: the words added (green "+") and removed (red "−").
  - A short value (the voice): "old → new".
- **Under the entries**: "Bản trước khi có lịch sử" (what the first logged save replaced) and, for a prompt, "Bản mặc
  định của app", each with "Xem khác biệt" against what is in use.
- **"Khôi phục bản này"** on every version but the one in use, for any member. It asks first ("Có N lần sửa sau bản
  này…"); the version put back becomes a new "Khôi phục" entry and nothing is removed from the history. The card's
  box then shows it; text typed and not saved in another card stays.
- **The groups' list** has a history button on "Nhóm chủ đề": the groups made, renamed and deleted, so a deleted
  group's name is still found.

## Video row menu (2026-11-14)

On every list of videos the last column is a vertical "⋮" button (aria-label "Thao tác với video <tên>") that opens a
small dropdown, not a drawer. The video is read once, when the menu is first opened. It holds "Mở video", "Đăng bài,
hàng chờ, job…" (opens a drawer with the posting dialog, "Duyệt", the queue and retry/cancel, which need their own
forms; shown when there is an MP4 or a job), "Tải MP4", "Nhân bản", "Nhân bản y hệt" (an exact copy named "… (bản N)",
opened at once to be rendered; the video page's "⋯" menu has it too), "Nhân bản xáo cảnh" (below; in the video
page's "⋯" menu too), "Tạo bản TikTok" (a Facebook video), and, for the
maker only, "Chuyển sang nhóm khác" and "Xóa video" (red, after a divider; both off while a job runs). The maker of
the group a teammate's video sits in sees "Chuyển về nhóm của <tên>" instead, which lists only groups made by the
video's maker (the video page's "⋯" menu has the same item).
A posted video may be deleted ([decision](decisions/2026-12-01-delete-posted-videos.md)): the confirmation opens
with a warning that the app loses the posts' view numbers, comments and affiliate links, and a scheduled Facebook post
is said not to be cancelled ("Hủy hẹn" first). In bulk, one posted video in the choice asks to type the number.

"Nhân bản xáo cảnh" opens a drawer: "Số bản" (1–20, "Tối đa X bản khác nhau" beside it), "Giữ cố định cảnh cuối", "Ghim cảnh khác" (a folded
list of the content scenes, each a checkbox; shown from 3 scenes; a pinned scene has a pin in the preview),
"Đánh lại số thứ tự ở đầu chữ và lời đọc" (off and greyed when the scenes are not numbered), and "Xem trước": one
line per copy, "Bản 1: 5 → 3 → 2 → 4 → 1" with the scenes' short names under it, and "Xáo lại" to draw again. "Tạo N
bản" makes exactly the orders shown; one copy opens at once, several are listed as links in a notification that
stays until closed. A video with fewer than 2 scenes to move says "Cần ít nhất 2 cảnh xáo được" instead. On a copy,
a yellow banner under the header says "Bản xáo cảnh từ «nguồn» — hãy đổi Tiêu đề (cảnh tiêu đề) để tránh trùng
lặp." with "Đổi tiêu đề" (opens the title scene by "Tiêu đề" and its suggestions) and "Bỏ qua", and names any copy
or source with the same title; once changed it is a grey line. Lists say "Chưa đổi tiêu đề" under the status. Beside
"Mở tất cả" a copy has "Xáo lại cảnh" ("Xáo tất cả cảnh nội dung" or "Giữ cố định cảnh cuối"), whose toast offers
"Hoàn tác" for 8 seconds.


### Kho kiến thức: "Lịch đăng" and the video id

A group has a "Tài liệu" tab after the plan's tabs ("Kế hoạch 30 ngày", "Backlog"): its Markdown documents by section
(Job, Mẫu, Kế hoạch, Prompt, Báo cáo), with search, pins, who changed each last and when; the document is shown as
Markdown, and "Sửa", "Xoá", "Thêm tài liệu" and "Tải file .md" follow "Cho cả đội sửa". Then comes "Lịch đăng", which
is only a link: the one calendar of what is out and what is set to go is the Page's "Lịch đăng" tab on Quản lý kênh
(`/fanpages/{id}?tab=schedule`), so two copies never differ; the tab lists the Pages that post the group.
A plan day also shows a dashed "Khung trống HH:MM" button for each posting time its ideas do not fill; it adds an idea
to the day (the n-th idea takes the n-th time), whose "Tạo video" then opens the video flow.
A video 10× its Page's median at 48 hours shows a gold "Winner" tag in the group's video list and "Tạo 3 biến thể":
three draft copies named "(biến thể 1: đổi hook)", "(biến thể 2: đổi 1–2 món)" and "(biến thể 3: đổi dạng)", with no AI
call. On Quản lý kênh every figure names its source and period ("Facebook, 28 ngày"; "Tool" for what the tool adds up
from its posts' readings), and "Cửa đo 48h" above the tabs shows the median views and share/view at 48 hours, the
videos measured towards 14 and 30, the gate's state and the winners. The video table starts with an "ID" column, the number in the video's address (`/videos/<id>`).


### Kho kiến thức: the groups bar and "Cập nhật view"

The groups sit in one card above the group: the "Của tôi (n) / Cả đội (m)" switch and the new-group field on one line, the
groups as pills with their video count under it. "Của tôi" is the start (kept on the browser once chosen) and means the
groups of the member's Pages and the groups the member made; the group shown stays in the list whatever the switch. An
empty "Của tôi" says so and points to "Cả đội". "Cập nhật view", before "Tự duyệt khi render xong" on the Video tab, asks
the worker to read the numbers of every posted video of the group (`POST /api/posts/refresh?knowledge_topic_id=`), and
the list reads itself every 5 seconds for two minutes after.

The video table's title cell has a line under the title: the Page and when it was posted ("đăng") or is set ("hẹn"),
else the Page queue it waits in, else the time the plan suggests, then its content type and product count, joined with
commas; nothing when none applies.

### The other lists of videos (2026-11-14)

The same cell and merged columns as the Video list: a thumbnail and a title on up to two lines.
- **Kho kiến thức, a group's video table:** ID, **Video** (the line under the title: "Ngày N", another topic, where it is out or set to go, content type, product count), **Trạng thái** (status and platform icons, the kind tags under them), **Số liệu** ("View a, 48h b" over "Share c, share/view d"; dashes before a post is out), **Tạo**, then "⋮".
- **Bài đăng:** a video's row has **Số liệu** (its views added up, the latest post's time under it) in place of "Tổng view" and "Lần đăng gần nhất"; an opened video's posts have one **Bài đăng** column (Page, time and who posted, and who closed it) in place of "Fanpage" and "Giờ đăng".
- **Page › Nội dung** and **Affiliate › Video đã đăng:** the title takes up to two lines.
- **Nâng cấp lại:** a video shows its thumbnail, its topic on up to two lines and "#id, tạo <giờ>" under it.

### Kho kiến thức: the groups bar and the platform icons (2026-11-14)

The bar over a group is flat on the page, no card: a round switch "Của tôi / Cả đội" (an icon and a grey count each, and "N nhóm" beside it), the add-group box as a filled pill with a round tick button and the history button on the right, and the groups as pills under them: a quiet grey fill, the chosen one white with a brand outline and a soft shadow, each ending in its video count (amber when the group has no prompt).

On every list of videos and on a video's page, the platform icons beside "Đã đăng" open that platform's post in a new tab when the post has a link (the newest live Facebook reel, or the link recorded for TikTok, YouTube Shorts or Instagram); their tooltip then reads "Mở bài trên <nền tảng>", else "Đã đăng <nền tảng>". The api sends the links as `posted_links` next to `posted_on`. A TikTok post that is only a draft in its owner's inbox (the worker's auto-post in "draft" mode) is still listed in `posted_on`, but `posted_states` says `{"tiktok": "draft"}` and its icon has a dashed outline and an amber dot, with the tooltip "TikTok: bản nháp trong hộp thư, mở TikTok để đăng" (2026-11-23); before, it looked like a public post. A YouTube upload that is still private is not in `posted_on` at all, as before. A click on an icon does not open the row.

### Kho kiến thức: the groups in a column, "Sẵn sàng tạo video", tabs by the work, and the document reader (2026-11-25)

Replaces the groups bar of 2026-11-14 ([decision](decisions/2026-11-25-knowledge-workspace.md)).

- **The groups are a column on the left** (240 px; above the group on a phone): the "Của tôi (n) / Cả đội (m)" switch,
  one line per group (a dot, its name on one line, its video count) and the add-group field with the history button.
  The dot is green when the group has the two required steps below.
  A «‹» button folds the column to a 56 px strip (the choice is kept in the browser): one square per group with its
  first two initials and the status dot, the name, video count and what is missing in a tooltip; «›» opens it again.
- **"Sẵn sàng tạo video"** under the group's name replaces the orange sentence, as one line that folds: with a required
  step missing it is open ("Chưa sẵn sàng: thiếu 1/2 mục bắt buộc") and lists **Bắt buộc**: a Page that posts the group
  ("Quản lý kênh") and the script prompt ("Thêm prompt", the Prompt tab; the card still says the group cannot make videos
  with AI on the web), then **Nên có**: a document ("Thêm tài liệu"), a 30-day plan ("Lập kế hoạch") and an approved
  affiliate product ("Mở Affiliate", on this group). With the two required done it is one green line, "Sẵn sàng tạo
  video", with "nên có thêm: …" on the right, which a click unfolds (the member's choice holds until the page
  reloads). The dot of a group in the column is green only when both required steps are done, amber otherwise (the line's
  tooltip says what is missing). The api sends the counts as `readiness` of each group.
- **Tabs in the order of the work**, a thin line between the three parts: "Video (N)", "Kế hoạch 30 ngày", "Backlog",
  "Lịch đăng" | "Tư liệu", "Tài liệu", "Prompt" | "Cài đặt nhóm". The group still opens on "Video".
- **"Tài liệu":** the list has "📌 Ghim" first, then the rest (a title and "<mục> · <người sửa>, <lúc>"); the reader keeps
  its text in a column of at most 760 px, with "Sao chép" (the Markdown to the clipboard), and, for a document with
  three or more headings, "Trên trang này", a sticky outline whose entries scroll to the heading.

#### The group's own menu, "Quản lý nhóm" (2026-11-25)

The pencil, the "Cho cả đội sửa" switch, "Nhận nhóm" and the history link are gathered in one menu, the button "Quản lý
nhóm" (accessible name "Thao tác khác với nhóm") at the right of the group's name: "Đổi tên nhóm" (disabled for a member
who only reads the group; a double click on the name does the same), "Nhân bản nhóm", "Lịch sử thay đổi" (disabled until
the group has a logged change), "Cho cả đội sửa" as a switch that keeps the menu open (the maker only) or "Nhận nhóm"
(a group nobody is known to have made), then "Mở Quản lý kênh" and "Sản phẩm của nhóm trong Affiliate" (on this group),
then "Xoá nhóm" last, with its reason in the label while disabled. "Nhân bản nhóm" (`POST /api/knowledge/topics/{id}/duplicate`)
makes a group of the member's, named "<tên> (bản sao)" ("(bản sao 2)"…), with the prompts, từ cấm, "Gợi ý tìm ảnh", voice,
"Kiểu video", text and outro settings, "Mẫu dựng" and stock order of the source, none of its videos, plan, documents or linked
folder; any member may copy any group, and the copy opens. The line under the name keeps "chỉ <người tạo> sửa được nhóm
này" and the last change, in grey, a click on which still opens the history.

#### A group several Pages post: read it for one Page (2026-11-25)

With two or more active Pages posting a group, a line "Page: Tất cả Page | <Page> | <Page>" sits under the checklist (the
Page is in the address as `page`, and stays across the tabs). A Page chosen keeps to that Page: the "Video" tab lists
only the videos posted on, or waiting in the queue of, it (`GET /api/videos?fanpage_id=`), "Lịch đăng" only its link (the
calendar itself stays on the Page, [decision](decisions/2026-11-24-winner-gate-docs.md)), and a strip under the line shows its
orders of the last 30 days (`GET /api/affiliate-accounts/revenue?fanpage_id=`, the member's own orders whose sub id names
the Page) with "Bộ bình luận của Page" and "Lịch đăng của Page". The group's api payload lists its Pages as `page_list`.
In Affiliate › Sản phẩm, "Xuất file Custom Link" for such a group asks which Page the file is for.

#### The group column as one card with the group (2026-11-25)

The column and the group are one card, the column its left edge (a line between them). The column has a header ("Nhóm",
the history of the groups, "‹" to fold), "Của tôi n / Cả đội m" as underlined tabs like the group's own, a row per group
and a dashed "Thêm nhóm mới…" field (its tick shows once a name is typed). A row is the group's tile (two initials and a
status dot, green when it can make videos, amber while it lacks a required step), its name on up to two lines, and a grey
line "<n> video · <m> Page" (amber "<n> video · thiếu <prompt viết kịch bản | Page đăng nhóm>" while it lacks one). Folded,
the tiles alone remain, each with the same dot and a tooltip.

Under "Cả đội" the groups are listed under the member who made each, one small grey heading per member ("NamTC (bạn) · 4",
"Looper · 2", "Chưa có người tạo · 1" for a group nobody is known to have made): the member's own first, then the others by
name. "Của tôi" stays one list.

### "Hướng dẫn" on a screen (2026-11-25)

A "Hướng dẫn" button (a question mark) in the header of a screen opens a drawer with that screen's guides. With more than one
a switch at the top picks it (Affiliate has "màn Affiliate" and "gắn link affiliate hàng loạt bằng Custom Link"). A guide is
read like a document of Kho kiến thức: a text column of at most 760 px and, with three or more headings, a sticky "Trên
trang này" outline. Affiliate (two guides), Kho kiến thức (one) and Video (two: creating and finding videos, and editing, rendering and posting one) have it.


## "Săn Sale Build PC" video: the look of the scenes

Every scene of this style (`buildpc.py`, `buildpc_scenes.py`) stands on the same four background layers, from the spec "Đặc tả bố cục,
chuyển động, hình ảnh và giao diện" ([decision](decisions/2026-12-04-buildpc-visual-system.md)): the theme's `bg` (the default
orange theme: #07070A, not pure black), a 72 px grid of 1 px white lines at 6%, a floor glow in the accent colour (a radial
gradient centred below the frame, 28%–40%), and a vignette with 4% film grain. The layers never stop: the grid slides down
15 px per second, the glow breathes every 3 seconds, 24 specks rise 20–40 px per second and the camera pushes in from 1.00 to 1.06
over the scene, so no scene stands still. The same seeds give the same frames.

The eight parts of the board (scenes "danh sách linh kiện" and "tiến độ") are tiles with a line icon: a part not hunted yet is
dimmed (40%) with a padlock, the part this episode hunts has an accent border that blinks every 1.2 seconds, and a hunted part
has a green border, its deal price and a SALE flag. The palette of the orange theme is `accent` #FF7A1A, `positive` #2BF5A0 (the
deal), `warn` #FFC93C, `muted` #8A8F98 and `card` #121318. `red-hud` keeps its own colours.

The big texts of the orange theme (prices, titles, the model, the brand watermark) are set in Bungee at weight 400, in PC Shopee's "Neon game"
look: white, a dark outline, a cyan glow, and mint `#5EF2D0` for a marked word ([decision](decisions/2026-12-04-buildpc-neon-text.md)); labels, chips
and tile names stay in Be Vietnam Pro. A Build PC scene draws no second on-screen text over its own graphic.

The reference-price scene stacks the prices as cards that slide up one after another and then strikes through the stack with
one accent line (the deal scene after it counts the price down from them).

The product scene stands the product on a hologram base (two rings, the outer dashed, turning against each other at 20° a
second, tipped flat to a 520×90 ellipse under it), floats it 6 px every 3.5 seconds, sways it 2.5° and puts the brand name
behind it, 260 px at 6%, drifting sideways. A product photo that is a transparent PNG also gets a rim light (40 px, accent at 35%).

Not done yet (the rest of the spec): scenes of 1.5–2.5 seconds, its name typed in letter by letter,
chart-style scene transitions with sounds, word-timed events from the voice, CRF 18. A person has to watch a rendered sample
against this page before the look counts as done.

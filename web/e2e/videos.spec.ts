import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { expect, test, type Locator, type Page } from "@playwright/test";
import {
  SEED,
  addUser,
  chooseOption,
  connectFacebook,
  login,
  loginAsSeed,
  openPanel,
  closeSetup,
  openSetup,
  openDialog,
  openPublishDrawer,
  approveReview,
  markWrittenByMuse,
  openScene,
  resetDatabase,
  openVideoTab,
  sideTab,
} from "./helpers";

// The api, a real worker with FFmpeg, and fake Claude/stock sources (api/scripts/fake_services.py) all run.
test.beforeEach(() => resetDatabase());

test("topic to MP4: script, edits, render, play, seek, download and post", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await connectFacebook(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("xương khớp sau 50 tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);

  // The page follows the job by itself: no reload.
  const scenes = page.getByTestId("scene");
  await expect(scenes).toHaveCount(5, { timeout: 90_000 });
  const title = page.getByTestId("title-scene");
  // No automatic photo: every scene waits for the member's own.
  await expect(title.getByTestId("scene-no-preview")).toContainText("Chưa có ảnh");
  // A video never rendered opens ready to edit.
  await expect(page.getByTestId("editing-tag")).toBeVisible();
  await expect(page.getByRole("button", { name: "Xong" })).toBeVisible();
  await expect(page.getByTestId("render-bar").getByRole("button", { name: "Render" })).toBeDisabled();
  await uploadPhotos(page);
  await expect(title.getByTestId("scene-preview")).toBeVisible();
  // The music suggestions and the AI's safety review are no longer on the page.
  await expect(page.getByTestId("self-review")).toHaveCount(0);
  await expect(page.getByLabel("Gợi ý nhạc")).toHaveCount(0);

  // The choice is saved first, then shown as selected; the options open from the toolbar's "Tiêu đề".
  await page.getByRole("button", { name: "Chọn tiêu đề" }).click();
  const titleOptions = page.getByTestId("title-options");
  // A title typed by hand goes to the title scene too; the line under it says what the screen shows.
  await titleOptions.getByLabel("Tiêu đề tự nhập").fill("TIÊU ĐỀ TỰ GÕ");
  await titleOptions.getByRole("button", { name: "Lưu" }).click();
  await expect(title.getByLabel("Chữ trên màn hình")).toHaveValue("TIÊU ĐỀ TỰ GÕ");
  await expect(titleOptions.getByTestId("title-preview")).toContainText("Trên màn hình sẽ hiện: TIÊU ĐỀ TỰ GÕ");
  await page.getByRole("radio", { name: /^6 MÓN/ }).click();
  await expect(page.getByRole("radio", { name: /^6 MÓN/ })).toBeChecked();
  await expect(title.getByLabel("Chữ trên màn hình")).toHaveValue(/^6 MÓN/);
  // "Không dùng tiêu đề" empties it; "Hoàn tác" in "Lịch sử sửa" brings it back.
  // Saved first, then shown as ticked, as the suggestions are.
  await titleOptions.getByRole("checkbox", { name: "Không dùng tiêu đề" }).click();
  await expect(titleOptions.getByRole("checkbox", { name: "Không dùng tiêu đề" })).toBeChecked();
  await expect(title.getByLabel("Chữ trên màn hình")).toHaveValue("");
  await expect(titleOptions.getByTestId("title-preview")).toContainText("Không có chữ tiêu đề");
  await page.keyboard.press("Escape");
  const story = page.getByTestId("video-story");
  await story.getByText("Video này được làm như thế nào").click();
  await story.getByRole("tab", { name: /Lịch sử sửa/ }).click();
  const history = story.getByTestId("video-history");
  await expect(history).toContainText("Không dùng tiêu đề");
  await history.getByRole("button", { name: "Hoàn tác" }).first().click();
  await expect(title.getByLabel("Chữ trên màn hình")).toHaveValue(/^6 MÓN/);
  await expect(history).toContainText("đã hoàn tác");

  const first = scenes.first();
  await openScene(first);
  const text = first.getByLabel("Chữ trên màn hình");
  await text.fill("Cá nhỏ chiên\nGiàu *canxi*");
  await text.blur();
  await expect(first.getByText("Đã lưu")).toBeVisible();

  // The script's photo keywords are shown for the stock search; the uploaded photo stays until replaced.
  await expect(first.getByTestId("scene-preview")).toBeVisible();
  await expect(first.getByLabel("Từ khóa tìm ảnh")).toHaveValue("cá nhỏ, món ăn");

  await page.reload();
  await expect(page.getByTestId("scene").first().getByLabel("Chữ trên màn hình")).toHaveValue(
    "Cá nhỏ chiên\nGiàu *canxi*",
  );

  // A scene with a voice text reads only that; emptied, it says it reads its on-screen text, cleaned for speech.
  await expect(first.getByText("Sẽ đọc chữ trên màn hình")).toHaveCount(0);
  const second = scenes.nth(1);
  await openScene(second);
  const voice = second.getByLabel("Lời đọc");
  await voice.fill("");
  await voice.blur();
  await expect(second.getByText(/Sẽ đọc chữ trên màn hình: .+\. Giàu canxi\./)).toBeVisible();

  await page.getByTestId("render-bar").getByRole("button", { name: "Render" }).click();
  await expect(page.getByTestId("video-status")).toHaveText("Chờ duyệt", { timeout: 120_000 });
  // A script's scenes follow their narration ("Tự khớp lời đọc"): each lasts its fake narration of 0.3 s per word plus
  // 0.6 s and the MP3 padding, shorter or longer than it was set to: the title's 6 words take 2.5 s (it was set to 3),
  // the five scenes' 4 words 1.9 s each.
  await expect(page.getByTestId("render-time")).toContainText("12,0 giây");
  await openScene(first);
  await expect(first.getByTestId("voice-player")).toBeVisible();

  // The tab the member picked stays picked after the render; the MP4 is under "Xuất bản".
  // ▶ on the small MP4 opens it in a window, at the listener's volume, set under it.
  await page.getByTestId("ready-card").getByRole("button", { name: "Phát MP4" }).click();
  const player = page.getByRole("dialog", { name: "Xem MP4" });
  const mp4 = player.getByTestId("mp4-player");
  await player.getByTestId("listen-volume").getByRole("button", { name: "Tắt tiếng" }).click();
  await expect.poll(() => mp4.evaluate((element: HTMLVideoElement) => element.muted)).toBe(true);
  await player.getByTestId("listen-volume").getByRole("button", { name: "Bật tiếng" }).click();
  await expect.poll(() => mp4.evaluate((element: HTMLVideoElement) => element.muted)).toBe(false);
  // Seeking needs Range answers (206) through the web app's /api proxy.
  const src = await mp4.getAttribute("src");
  await player.locator(".ant-modal-close").click();
  await expect(player).toBeHidden();
  const range = await page.request.get(src ?? "", { headers: { Range: "bytes=100-199" } });
  expect(range.status()).toBe(206);
  expect((await range.body()).length).toBe(100);
  const download = await page.request.get(
    (await page.getByRole("link", { name: "Tải MP4" }).getAttribute("href")) ?? "",
  );
  expect(download.status()).toBe(200);
  expect(download.headers()["content-type"]).toBe("video/mp4");
  expect(download.headers()["content-disposition"]).toContain("attachment");

  await approveReview(page);
  await openPublish(page);
  await page.getByRole("dialog", { name: "Đăng bài" }).getByRole("button", { name: "Đăng", exact: true }).click();
  await expect(page.getByTestId("platform-row-facebook")).toHaveAttribute("data-status", "published", {
    timeout: 30_000,
  });
  await expect(page.getByTestId("ready-card")).toHaveAttribute("data-state", "published");
  await expect(page.getByTestId("platform-row-facebook").getByRole("link", { name: "Xem bài" })).toHaveAttribute(
    "href",
    /facebook\.com\/reel\//,
  );

  // A posted video may be deleted, after a dialog that says what goes with it.
  await page.getByRole("button", { name: "Thao tác khác với video" }).click();
  const deleting = page.getByRole("dialog", { name: "Xóa video này?" });
  await openDialog(
    page,
    page.getByRole("menuitem", { name: "Xóa video" }),
    deleting,
    deleting.getByTestId("delete-video-posted"),
  );
  await expect(deleting.getByTestId("delete-video-posted")).toContainText("Video đã đăng. Bạn chắc chắn muốn xóa?");
  await expect(deleting.getByTestId("delete-video-posts")).toContainText("Facebook: đã đăng lúc");
  await deleting.getByRole("button", { name: "Huỷ" }).click();
  await expect(deleting).toBeHidden();

  // Once posted, the card says so rather than "Chờ đăng".
  await page.goto("/videos");
  const card = page.getByTestId("video-card").first();
  await expect(card.getByTestId("video-status")).toHaveText("Đã đăng");
  await expect(card.locator("img")).toBeVisible();
  await expect(card).toContainText("6 MÓN");

  // Ticked and deleted in bulk: a posted video asks for the number even when it is the only one.
  await card.getByRole("checkbox").click();
  await page.getByTestId("bulk-bar").getByRole("button", { name: /Xóa$/ }).click();
  const bulk = page.getByRole("dialog", { name: "Xóa 1 video?" });
  await expect(bulk).toContainText("1 video đã đăng cũng bị xóa");
  const confirm = bulk.getByRole("button", { name: "Xóa 1 video" });
  await expect(confirm).toBeDisabled();
  await bulk.getByLabel("Gõ số video để xác nhận").fill("1");
  await confirm.click();
  await expect(page.getByText("Đã xóa 1 video")).toBeVisible();
  await expect(page.getByTestId("video-card")).toHaveCount(0);
});

test("review gate: a rendered video waits for approval before it can be posted", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await connectFacebook(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  await page.getByRole("dialog", { name: "Tạo video" }).getByLabel("Chủ đề", { exact: true }).fill("xương khớp");
  await page.getByRole("dialog", { name: "Tạo video" }).getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page.getByTestId("scene")).toHaveCount(5, { timeout: 90_000 });
  await uploadPhotos(page);
  await page.getByTestId("render-bar").getByRole("button", { name: "Render" }).click();
  await expect(page.getByTestId("video-status")).toHaveText("Chờ duyệt", { timeout: 120_000 });

  // Nothing can be posted yet: the review card says so and every posting button is off.
  await closeSetup(page);
  const review = page.getByTestId("review-card");
  await expect(review).toHaveAttribute("data-status", "pending_review");
  await expect(page.getByTestId("post-to-platforms")).toBeDisabled();
  await expect(page.getByTestId("needs-approval")).toContainText("Cần duyệt video trước khi đăng");
  await expect(
    page.getByTestId("publish-more").getByRole("button", { name: "Tùy chọn đăng khác", exact: true }),
  ).toBeDisabled();
  // The api refuses too, whatever the buttons say.
  const id = page.url().match(/\/videos\/(\d+)/)?.[1];
  const refused = await page.request.post(`/api/videos/${id}/publish`, {
    headers: { Origin: new URL(page.url()).origin },
    data: { fanpage_id: 1 },
  });
  expect(refused.status()).toBe(409);
  expect((await refused.json()).code).toBe("not_approved");
  // The menu counts the videos waiting (the video page folds the menu to icons, so look on the list).
  await page.goto("/videos");
  await expect(page.getByTestId("videos-review-badge")).toBeVisible();
  await expect(page.getByTestId("video-card").first().getByTestId("video-status")).toHaveText("Chờ duyệt");
  await page.goBack();
  await closeSetup(page);

  // Dropped, then restored.
  await review.getByTestId("review-reject").click();
  await page.locator(".ant-modal-confirm").getByRole("button", { name: "Bỏ video" }).click();
  await expect(review).toHaveAttribute("data-status", "rejected");
  await expect(page.getByTestId("video-status")).toHaveText("Đã bỏ");
  await review.getByTestId("review-restore").click();
  await expect(review).toHaveAttribute("data-status", "pending_review");

  // Approved: posting opens up.
  await approveReview(page);
  await expect(review).toContainText("Đã duyệt");
  await expect(page.getByTestId("post-to-platforms")).toBeEnabled();
  await expect(
    page.getByTestId("publish-more").getByRole("button", { name: "Tùy chọn đăng khác", exact: true }),
  ).toBeEnabled();
});

test("strategy and beats: a Muse video is edited by its beats, not by its scenes", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  await page.getByRole("dialog", { name: "Tạo video" }).getByLabel("Chủ đề", { exact: true }).fill("mỡ máu cao");
  await page.getByRole("dialog", { name: "Tạo video" }).getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page.getByTestId("scene")).toHaveCount(5, { timeout: 90_000 });
  const id = Number(page.url().match(/\/videos\/(\d+)/)?.[1]);
  const headers = { Origin: new URL(page.url()).origin };

  // Muse writes the strategy and the beats through MCP (its tool calls the same save); the video is marked as its.
  const detail = await (await page.request.get(`/api/videos/${id}`)).json();
  const first = detail.scenes[0].id;
  const saved = await page.request.put(`/api/strategy/${id}`, {
    headers,
    data: {
      strategy: {
        content_type: "hook_pain_solution",
        audience: "Người 40+",
        pain_point: "Sợ uống thuốc cả đời",
        promise: "3 món dễ mua",
      },
      beats: [
        {
          id: "b1",
          type: "hook",
          start: 0,
          end: 3,
          text: "Mỡ máu cao? Đừng bỏ qua 3 món này",
          scene_ids: [detail.title_scene.id],
          alt_hooks: ["Bác sĩ ít nói điều này", "90% người bỏ lỡ món số 2"],
        },
        { id: "b2", type: "pain", start: 3, end: 7, text: "Sợ phải uống thuốc cả đời", scene_ids: [] },
        { id: "b3", type: "cta", start: 7, end: 10, text: "Lưu lại và theo dõi", scene_ids: [first] },
      ],
    },
  });
  expect(saved.ok()).toBe(true);
  markWrittenByMuse(id);
  await page.reload();

  // The left column is the strategy and the beats: no scene cards, no "Thêm cảnh", no title row.
  await expect(page.getByTestId("strategy-card")).toContainText("Hook – Nỗi đau – Giải pháp");
  await expect(page.getByLabel("Đối tượng")).toHaveValue("Người 40+");
  await expect(page.getByTestId("beat")).toHaveCount(3);
  await expect(page.getByTestId("scene")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Thêm cảnh" })).toHaveCount(0);
  await expect(page.getByTestId("scenes-toolbar")).toHaveCount(0);

  // A beat's text is edited in place; it reaches its scene, which a render would show.
  const pain = page.getByTestId("beat").filter({ has: page.getByLabel("Nhịp b2") });
  await pain.getByLabel("Nhịp b2").fill("Sợ phải uống thuốc mãi");
  await pain.getByLabel("Nhịp b2").blur();
  await expect
    .poll(async () => (await (await page.request.get(`/api/videos/${id}`)).json()).beats[1].text)
    .toBe("Sợ phải uống thuốc mãi");

  // "Đổi hook" puts another hook in the beat and the scene it names; the old one becomes a choice.
  const hook = page.getByTestId("beat").filter({ has: page.getByLabel("Nhịp b1") });
  await hook.getByTestId("beat-swap-hook").click();
  await page.getByRole("menuitem", { name: "Bác sĩ ít nói điều này" }).click();
  await expect(hook.getByLabel("Nhịp b1")).toHaveValue("Bác sĩ ít nói điều này");
  await expect
    .poll(async () => (await (await page.request.get(`/api/videos/${id}`)).json()).title_scene.text)
    .toBe("Bác sĩ ít nói điều này");
  const after = await (await page.request.get(`/api/videos/${id}`)).json();
  expect(after.beats[0].alt_hooks).toContain("Mỡ máu cao? Đừng bỏ qua 3 món này");

  // The title and caption card replaces the title row.
  await closeSetup(page);
  await expect(page.getByTestId("title-caption-card").getByLabel("Tiêu đề video")).toHaveValue(
    "Bác sĩ ít nói điều này",
  );
  // The call to act names the products tab.
  await page.getByTestId("beat-products").click();
  await expect(page.getByRole("tab", { name: /Bình luận & Sản phẩm/ })).toHaveAttribute("aria-selected", "true");
});

test("after a render, editing a scene text marks the MP4 outdated", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await connectFacebook(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  await page.getByRole("dialog", { name: "Tạo video" }).getByLabel("Chủ đề", { exact: true }).fill("tim mạch");
  await page.getByRole("dialog", { name: "Tạo video" }).getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page.getByTestId("scene")).toHaveCount(5, { timeout: 90_000 });
  await uploadPhotos(page);
  const bar = page.getByTestId("render-bar");
  await expect(page.getByTestId("scene-count")).toHaveText("Cảnh tiêu đề + 5 cảnh");
  await expect(bar.getByTestId("render-bar-summary")).toContainText("chưa có MP4");
  await page.getByTestId("render-bar").getByRole("button", { name: "Render" }).click();
  // The bar says the render is on its way, wherever the member has scrolled, and when it is done.
  await expect(bar.getByTestId("render-bar-job")).toBeVisible();
  await expect(page.getByText("Đã render xong MP4")).toBeVisible({ timeout: 120_000 });
  await expect(page.getByTestId("video-status")).toHaveText("Chờ duyệt");
  await expect(bar.getByTestId("render-bar-job")).toHaveCount(0);
  await expect(bar).toContainText("MP4 đã theo bản mới nhất.");
  await expect(bar.getByRole("button", { name: "Render lại" })).toBeEnabled();

  await approveReview(page);
  await openPublish(page);
  await page.getByRole("dialog", { name: "Đăng bài" }).getByRole("radio", { name: "Hẹn giờ" }).click();
  await page.getByRole("dialog", { name: "Đăng bài" }).getByLabel("Giờ đăng").fill(vietnamTimeIn(2));
  await page.getByRole("dialog", { name: "Đăng bài" }).getByRole("button", { name: "Đăng", exact: true }).click();
  await expect(page.getByTestId("publication-status")).toContainText("Hẹn đăng lúc", { timeout: 30_000 });

  // Opened again, a rendered video is in view mode: scenes closed, nothing to change by a stray click.
  await page.reload();
  await expect(page.getByRole("button", { name: "Chỉnh sửa" })).toBeVisible();
  await expect(page.getByTestId("editing-tag")).toHaveCount(0);
  const second = page.getByTestId("scene").nth(1);
  await expect(second.getByTestId("scene-toggle")).toHaveAttribute("aria-expanded", "false");
  await expect(second.getByLabel("Chữ trên màn hình")).toHaveAttribute("readonly", "");
  await expect(page.getByRole("button", { name: "Thêm cảnh" })).toBeDisabled();
  await expect(page.getByTestId("render-bar").getByRole("button", { name: "Render" })).toBeEnabled();

  // The post texts stay editable in view mode, and do not outdate the MP4.
  const caption = page.getByLabel("Caption", { exact: true });
  await caption.fill("Caption mới");
  await caption.blur();
  await expect(page.getByText("Đã lưu")).toBeVisible();
  await expect(page.getByText("MP4 chưa cập nhật theo bản sửa")).toHaveCount(0);

  await page.getByRole("button", { name: "Chỉnh sửa" }).click();
  await expect(page.getByTestId("editing-tag")).toBeVisible();
  await second.getByTestId("scene-toggle").click();
  const text = second.getByLabel("Chữ trên màn hình");
  await text.fill("Sữa chua\nThêm *đạm*");
  // "Xong" saves the field being typed in, then locks the page again.
  await page.getByRole("button", { name: "Xong" }).click();
  await expect(page.getByTestId("render-bar").getByText("MP4 chưa cập nhật theo bản sửa")).toBeVisible();
  await expect(bar.getByTestId("render-bar-outdated")).toBeVisible();
  await expect(page.getByRole("button", { name: "Chỉnh sửa" })).toBeVisible();
  await expect(text).toHaveAttribute("readonly", "");
  await expect(text).toHaveValue("Sữa chua\nThêm *đạm*");
});

test("30-day plan: a ready video is approved from its idea card", async ({ page }) => {
  test.setTimeout(300_000);
  await loginAsSeed(page);
  await connectFacebook(page);
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const group = knowledge.topics.find((topic: { name: string }) => topic.name === "Sức khỏe").id;
  const headers = { Origin: new URL(page.url()).origin };
  // The plan's suggested time must be ahead: the plan starts tomorrow, one late post time.
  const tomorrow = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date(Date.now() + 24 * 3600 * 1000));
  const patched = await page.request.patch(`/api/plans/${group}`, {
    data: { start_date: tomorrow, post_times: ["23:00"] },
    headers,
  });
  expect(patched.ok()).toBe(true);
  const added = await page.request.post(`/api/plans/${group}/items`, {
    data: { day: 1, topic: "Uống nước ấm buổi sáng", pain_group: "", pain: "", hook: "" },
    headers,
  });
  expect(added.ok()).toBe(true);
  const plan = await added.json();
  const item = plan.items.find((entry: { topic: string }) => entry.topic === "Uống nước ấm buổi sáng");
  expect(item).toBeTruthy();
  expect(item.suggested_post_at).toBeTruthy();

  // Make the video from the idea, as the plan tab's "Tạo video" does.
  await page.goto(`/videos?plan_item=${item.id}`);
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await expect(dialog.getByLabel("Chủ đề", { exact: true })).toHaveValue("Uống nước ấm buổi sáng");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
  await expect(page.getByTestId("scene")).toHaveCount(5, { timeout: 90_000 });
  await uploadPhotos(page);
  await page.getByTestId("render-bar").getByRole("button", { name: "Render" }).click();
  await expect(page.getByTestId("video-status")).toHaveText("Chờ duyệt", { timeout: 120_000 });

  // The same approval is available on the video and its list card.
  await expect(page.getByRole("button", { name: "Duyệt", exact: true })).toBeVisible();
  await page.goto("/videos");
  const readyCard = page.getByTestId("video-card").filter({ hasText: "Uống nước ấm buổi sáng" });
  await expect(readyCard.getByRole("button", { name: "Duyệt", exact: true })).toBeVisible();

  // Today exposes the same approval; restore tomorrow before scheduling so the test works at any hour.
  const today = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Ho_Chi_Minh",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
  expect(
    (
      await page.request.patch(`/api/plans/${group}`, { headers, data: { start_date: today, post_times: ["23:59"] } })
    ).ok(),
  ).toBe(true);
  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  await page.locator('[data-topic="Sức khỏe"]').getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  await expect(page.getByTestId("plan-today-strip").getByTestId("plan-idea-approve")).toBeVisible();
  expect(
    (
      await page.request.patch(`/api/plans/${group}`, {
        headers,
        data: { start_date: tomorrow, post_times: ["23:00"] },
      })
    ).ok(),
  ).toBe(true);

  // Back on the plan tab, the ready idea carries a "Duyệt" button.
  // The idea's card lives in its day's drawer, so open day 1 first.
  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  const planTab = health.getByTestId("plan-tab");
  await planTab.getByRole("button", { name: "Chọn ngày 1", exact: true }).click();
  const card = page
    .getByTestId("plan-day-panel")
    .getByTestId("plan-idea")
    .filter({ hasText: "Uống nước ấm buổi sáng" });
  await expect(card.getByTestId("plan-idea-approve")).toBeVisible();
  await card.getByTestId("plan-idea-approve").click();
  const confirm = page.locator(".ant-popover", { hasText: "Duyệt đăng lúc" });
  await expect(confirm).toBeVisible();
  // The e2e video is short, so the confirmation lists its script warnings and the button says "Vẫn duyệt".
  await confirm.getByRole("button", { name: /^(Vẫn )?[Dd]uyệt$/ }).click();
  // The plan reloads: the idea is scheduled at the plan's suggested time.
  await expect(card).toContainText("Đã hẹn giờ", { timeout: 30_000 });
  await expect(card).toContainText("23:00");
});

test("knowledge topics: each opens from its line, keeps its own texts, and an empty one cannot make a video", async ({
  page,
}) => {
  await loginAsSeed(page);
  await page.getByRole("menuitem", { name: "Kho kiến thức" }).click();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  // A group opens on its videos; the prompts are one tab, each prompt chosen on its left.
  await expect(health.getByRole("tab", { name: /^Video/ })).toHaveAttribute("aria-selected", "true");
  await health.getByRole("tab", { name: "Prompt", exact: true }).click();
  const scriptCard = health.locator(".ant-card").filter({ hasText: "Prompt viết kịch bản" });
  const cloneCard = health.locator(".ant-card").filter({ hasText: "Prompt nhân bản" });
  const prompt = health.getByLabel("Prompt viết kịch bản", { exact: true });
  const clonePrompt = health.getByLabel("Prompt nhân bản", { exact: true });
  const scriptItem = health.getByRole("tab", { name: /^Viết kịch bản/ });
  const cloneItem = health.getByRole("tab", { name: /^Nhân bản/ });
  await expect(prompt).toHaveValue(/Chủ đề: \[Chủ đề\]/);
  await expect(cloneItem).toContainText("Mặc định");
  await cloneItem.click();
  await expect(clonePrompt).toHaveValue(/^Video gốc: "\[tiêu đề\]"/);

  await scriptItem.click();
  await prompt.fill("   ");
  await expect(scriptCard.getByRole("button", { name: "Lưu", exact: true })).toBeDisabled();
  await prompt.fill("Prompt mới cho [Chủ đề]");
  // Unsaved text in another prompt survives this save.
  await cloneItem.click();
  await clonePrompt.fill("Biến thể của [tiêu đề] chưa lưu");
  await scriptItem.click();
  await scriptCard.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(page.getByText("Đã lưu prompt viết kịch bản")).toBeVisible();
  await expect(scriptItem).toContainText("Đã sửa");
  await expect(health).toContainText("1 prompt đã sửa");
  await cloneItem.click();
  await expect(clonePrompt).toHaveValue("Biến thể của [tiêu đề] chưa lưu");
  await cloneCard.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(page.getByText("Đã lưu prompt nhân bản")).toBeVisible();
  await health.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await health.getByLabel("Từ cấm", { exact: true }).fill("thần dược\nđặc trị");
  await health.getByRole("button", { name: "Lưu từ cấm" }).click();
  await expect(page.getByText("Đã lưu danh sách từ cấm")).toBeVisible();

  await page.getByLabel("Tên nhóm chủ đề mới").fill("Làm đẹp");
  await page.getByRole("button", { name: "Thêm nhóm" }).click();
  await page.getByRole("button", { name: /Làm đẹp/ }).click();
  const beauty = page.locator('[data-topic="Làm đẹp"]');
  await expect(beauty).toContainText("chưa có prompt viết kịch bản");
  await expect(beauty.getByText("Nhóm này chưa có video nào")).toBeVisible();
  await expect(beauty.getByRole("button", { name: "Tạo video" })).toHaveCount(0);
  await beauty.getByRole("tab", { name: "Prompt", exact: true }).click();
  await expect(beauty.getByLabel("Prompt viết kịch bản", { exact: true })).toHaveValue("");
  await expect(beauty.getByRole("tab", { name: /^Viết kịch bản/ })).toContainText("Trống");
  await beauty.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await expect(beauty.getByLabel("Từ cấm", { exact: true })).toHaveValue("");
  await expect(prompt).toHaveValue("Prompt mới cho [Chủ đề]");

  await page.goto("/videos");
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Nhóm chủ đề").click();
  await expect(page.getByTitle("Làm đẹp (chưa có prompt)")).toHaveClass(/disabled/);
  await page.keyboard.press("Escape");
  await dialog.getByRole("button", { name: "Huỷ" }).click();

  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  await health.getByRole("tab", { name: "Prompt", exact: true }).click();
  await expect(prompt).toHaveValue("Prompt mới cho [Chủ đề]");
  await cloneItem.click();
  await expect(clonePrompt).toHaveValue("Biến thể của [tiêu đề] chưa lưu");
  await health.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await expect(health.getByLabel("Từ cấm", { exact: true })).toHaveValue("thần dược\nđặc trị");
  await health.getByRole("tab", { name: "Prompt", exact: true }).click();
  await scriptItem.click();
  // "Lịch sử" of the prompt: who saved what, the difference, and any version (the app's default too) put back.
  await expect(health).toContainText("Nguyễn Văn An sửa Từ cấm lúc");
  await scriptCard.getByRole("button", { name: "Lịch sử" }).click();
  const history = page.getByRole("dialog", { name: "Lịch sử: Prompt viết kịch bản" });
  const latest = history.getByTestId("edit-history-entry").first();
  await expect(latest).toContainText("Nguyễn Văn An");
  await expect(latest).toContainText("Đang dùng");
  await latest.getByRole("button", { name: "Xem khác biệt" }).click();
  const diff = page.getByTestId("edit-history-diff");
  await expect(diff).toContainText("+ Prompt mới cho [Chủ đề]");
  await expect(diff).toContainText("− Bạn là biên tập viên kênh Reels dưỡng sinh cho người 40+.");
  await page
    .getByRole("dialog", { name: /Bản trước → bản này/ })
    .getByRole("button", { name: "Đóng" })
    .click();
  await expect(diff).toBeHidden();
  await history
    .getByTestId("edit-history-version")
    .filter({ hasText: "Bản mặc định của app" })
    .getByRole("button", { name: "Khôi phục bản này" })
    .click();
  await page.getByRole("dialog", { name: "Khôi phục bản này?" }).getByRole("button", { name: "Khôi phục" }).click();
  await expect(prompt).toHaveValue(/^Bạn là biên tập viên kênh Reels dưỡng sinh cho người 40\+\./);
  await expect(history.getByTestId("edit-history-entry").first()).toContainText("Khôi phục");
  await history.getByRole("button", { name: "Đóng" }).click();
  await expect(scriptCard.getByRole("button", { name: "Khôi phục mặc định" })).toHaveCount(0);
  await cloneItem.click();
  await expect(clonePrompt).toHaveValue("Biến thể của [tiêu đề] chưa lưu");
  await expect(page.getByRole("dialog")).toBeHidden();

  // Renamed in place on its heading.
  await page.getByRole("button", { name: /Làm đẹp/ }).click();
  await beauty.getByRole("button", { name: "Thao tác khác với nhóm" }).click();
  await page.getByRole("menuitem", { name: "Đổi tên nhóm" }).click();
  await beauty.getByLabel("Tên nhóm chủ đề").fill("Làm đẹp da");
  await beauty.getByRole("button", { name: "Lưu tên" }).click();
  await expect(page.getByText("Đã lưu tên nhóm chủ đề")).toBeVisible();
  await expect(page.getByRole("button", { name: /Làm đẹp da/ })).toBeVisible();
  const renamed = page.locator('[data-topic="Làm đẹp da"]');
  await renamed.getByRole("button", { name: "Thao tác khác với nhóm" }).click();
  await page.getByRole("menuitem", { name: "Xoá nhóm" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Xoá" }).click();
  await expect(page.getByRole("button", { name: /Làm đẹp/ })).toHaveCount(0);
  // A deleted group stays in the list's history.
  await page.getByRole("button", { name: "Lịch sử nhóm chủ đề" }).click();
  const groups = page.getByRole("dialog", { name: "Lịch sử: Nhóm chủ đề" });
  await expect(groups.getByTestId("edit-history-entry").first()).toContainText("Xoá");
  await expect(groups.getByTestId("edit-history-entry").first()).toContainText("“Làm đẹp da”");
  await expect(groups).toContainText("Làm đẹp → Làm đẹp da");
});

test("knowledge topics: a group's Video tab lists its videos and makes a new one in it", async ({ page }) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  // "Loại nội dung" is typed on the video's page; the tags beside it say how the video was made.
  const kindLine = page.getByTestId("video-kind-line");
  await expect(kindLine).toContainText("AI viết");
  // Closed, "Video này được làm như thế nào" already says in one line what the video is made of.
  await expect(page.getByTestId("story-summary")).toContainText("không nhạc");
  await kindLine.getByLabel("Loại nội dung").fill("Hướng dẫn trồng");
  await kindLine.getByLabel("Loại nội dung").press("Enter");
  await page.reload();
  await expect(page.getByTestId("video-kind-line").getByLabel("Loại nội dung")).toHaveValue("Hướng dẫn trồng");
  // Every list shows the kind and, platform by platform, whether the video is out there yet.
  await page.goto("/videos");
  const card = page.getByTestId("video-card").first();
  await expect(card.getByTestId("video-content-type")).toHaveText("Hướng dẫn trồng");
  await expect(card.getByTestId("video-kind")).toContainText("AI viết");
  await expect(card.getByTestId("posted-platforms")).toHaveText("Chưa đăng");

  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const videos = page.locator('[data-topic="Sức khỏe"]').getByTestId("topic-videos");
  await expect(videos.getByTestId("video-content-type")).toHaveText("Hướng dẫn trồng");
  await expect(videos.getByTestId("posted-platforms")).toHaveCount(1);
  await expect(videos.getByRole("row")).toHaveCount(2); // the header and the one video
  // The video's title says its topic, so the row no longer repeats it on a second line.
  await expect(videos).toContainText(/rau mầm trồng tại nhà/i);
  await videos.getByLabel("Tìm video của nhóm").fill("khong co");
  await expect(videos.getByText("Không có video nào khớp")).toBeVisible();
  await videos.getByLabel("Tìm video của nhóm").fill("rau mam");
  await expect(videos.getByRole("row")).toHaveCount(2);
  // An unposted video shows dashes for its numbers, never a zero it does not have.
  await expect(videos.getByRole("columnheader", { name: "Số liệu" })).toBeVisible();
  await expect(videos.getByRole("row").nth(1)).toContainText("—");
  // "ID" is a column of "Cột", off until ticked.
  await expect(videos.getByRole("columnheader", { name: "ID", exact: true })).toHaveCount(0);
  await videos.getByRole("button", { name: "Cột" }).click();
  await page.getByRole("checkbox", { name: "ID", exact: true }).check();
  await page.getByRole("button", { name: "Áp dụng" }).click();
  await expect(videos.getByRole("columnheader", { name: "ID", exact: true })).toBeVisible();
  // "Cột" offers more than the first four: Nhóm chủ đề and Loại nội dung say the row's own group and type.
  await videos.getByRole("button", { name: "Cột" }).click();
  await page.getByRole("checkbox", { name: "Nhóm chủ đề", exact: true }).check();
  await page.getByRole("checkbox", { name: "Loại nội dung", exact: true }).check();
  await page.getByRole("button", { name: "Áp dụng" }).click();
  await expect(videos.getByRole("columnheader", { name: "Nhóm chủ đề", exact: true })).toBeVisible();
  await expect(videos.getByRole("row").nth(1).getByRole("cell", { name: "Sức khỏe", exact: true })).toBeVisible();
  await expect(
    videos.getByRole("row").nth(1).getByRole("cell", { name: "Hướng dẫn trồng", exact: true }),
  ).toBeVisible();
  // "Thẻ" keeps the search, and is remembered in this browser.
  await videos.getByLabel("Kiểu hiển thị").getByText("Thẻ", { exact: true }).click();
  await expect(videos.getByTestId("video-card")).toHaveCount(1);
  await expect(videos.getByLabel("Tìm video của nhóm")).toHaveValue("rau mam");
  await videos.getByLabel("Tìm video của nhóm").fill("khong co");
  await expect(videos.getByText("Không có video nào khớp")).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  await expect(videos.getByTestId("video-card")).toHaveCount(1);
  await videos.getByLabel("Kiểu hiển thị").getByText("Bảng", { exact: true }).click();
  await expect(videos.getByRole("row")).toHaveCount(2);

  // "Tạo video" on another group's tab opens the dialog on that group, not the first one.
  await page.getByLabel("Tên nhóm chủ đề mới").fill("Vườn rau");
  await page.getByRole("button", { name: "Thêm nhóm" }).click();
  const garden = page.locator('[data-topic="Vườn rau"]');
  await garden.getByRole("tab", { name: "Prompt", exact: true }).click();
  await garden.getByLabel("Prompt viết kịch bản", { exact: true }).fill("Viết kịch bản trồng rau về [Chủ đề]");
  await garden.getByRole("button", { name: "Lưu", exact: true }).first().click();
  await expect(page.getByText("Đã lưu prompt viết kịch bản")).toBeVisible();
  await garden.getByRole("tab", { name: /^Video/ }).click();
  await garden.getByTestId("topic-videos").getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  // The group's name shows in the dialog only as the chosen group (the list of groups is closed).
  await expect(dialog.getByLabel("Nhóm chủ đề")).toBeVisible();
  await expect(dialog).toContainText("Vườn rau");
  await expect(dialog).not.toContainText("Sức khỏe");
  await expect(page).toHaveURL(/\/videos$/);
});

test("knowledge topics: a group's own voice is what its new videos start with", async ({ page }) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await page.goto("/knowledge");
  await page.getByLabel("Tên nhóm chủ đề mới").fill("Già Mà Khỏe");
  await page.getByRole("button", { name: "Thêm nhóm" }).click();
  const group = page.locator('[data-topic="Già Mà Khỏe"]');
  await group.getByRole("tab", { name: "Prompt", exact: true }).click();
  await group.getByLabel("Prompt viết kịch bản", { exact: true }).fill("Viết kịch bản dưỡng sinh về [Chủ đề]");
  await group.getByRole("button", { name: "Lưu", exact: true }).first().click();
  await expect(page.getByText("Đã lưu prompt viết kịch bản")).toBeVisible();

  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  const card = group.locator(".ant-card").filter({ hasText: "Giọng mặc định của nhóm" });
  await expect(card).toContainText("Theo Thiết lập mặc định của người tạo");
  await expect(card.getByRole("button", { name: "Lưu giọng" })).toBeDisabled();
  // The card has two pickers now: the main voice first, then the backup ("Giọng phụ").
  await card.getByLabel("Giọng đọc").first().click();
  await card.getByLabel("Giọng đọc").first().fill("Mai");
  await page.keyboard.press("Enter");
  await card.getByRole("button", { name: "Lưu giọng" }).click();
  await expect(page.getByText("Đã lưu giọng của nhóm")).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: /Già Mà Khỏe/ }).click();
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await expect(card.locator(".ant-select").first()).toContainText("Mai");

  // A new video of the group reads with the group's voice, with nothing set on it by hand.
  await openVideoTab(page, group);
  await group.getByTestId("topic-videos").getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("ngâm chân nước ấm");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
  const id = page.url().split("/").pop();
  const video = await (await page.request.get(`/api/videos/${id}`)).json();
  expect(video.options.voice_id).toBe("fake-voice-mai");
});

test("a scene reads an uploaded MP3, and a group writes its voice by role", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "giọng đọc tải lên");
  const first = page.getByTestId("scene").first();
  await openScene(first);
  const mp3 = path.join(os.tmpdir(), `giong-${Date.now()}.mp3`);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=2", "-c:a", "libmp3lame", mp3]);
  await first.getByLabel("Tải file giọng đọc cho cảnh").setInputFiles(mp3);
  await expect(page.getByText("Đã dùng file giọng đọc cho cảnh")).toBeVisible();
  await expect(first.getByTestId("scene-voice-custom")).toContainText(path.basename(mp3));
  await expect(first.getByTestId("voice-player")).toBeVisible();
  // While the file reads the scene, its own voice is not picked.
  await expect(first.getByTestId("scene-voice")).toHaveCount(0);
  // One file among scenes the service reads: the scene's line and the settings say the voices are mixed.
  await expect(first.getByTestId("scene-mp3")).toHaveText("MP3 tải lên");
  await expect(page.getByTestId("scene-mp3")).toHaveCount(1);
  await openPanel(page, "Âm thanh");
  const note = page.getByTestId("uploaded-voice-note");
  await expect(note).toContainText("Trộn 2 nguồn giọng: 1 cảnh đọc MP3 tải lên");
  await first.getByRole("button", { name: "Bỏ file" }).click();
  await page.getByRole("button", { name: "Bỏ file", exact: true }).last().click();
  await expect(page.getByText("Đã bỏ file giọng đọc")).toBeVisible();
  await expect(first.getByTestId("scene-voice-custom")).toHaveCount(0);
  await expect(first.getByTestId("scene-voice")).toBeVisible();
  await expect(first.getByTestId("scene-mp3")).toHaveCount(0);
  await expect(note).toHaveCount(0);

  // The settings drop every uploaded file at once.
  await first.getByLabel("Tải file giọng đọc cho cảnh").setInputFiles(mp3);
  await expect(note).toBeVisible();
  await expect(async () => {
    const confirm = page.getByRole("button", { name: "Bỏ tất cả", exact: true });
    if ((await note.count()) > 0) {
      if (!(await confirm.isVisible())) {
        await note.getByRole("button", { name: "Bỏ tất cả file, dùng giọng dịch vụ" }).click({ timeout: 2_000 });
      }
      await confirm.click({ timeout: 2_000 });
    }
    await expect(note).toHaveCount(0, { timeout: 5_000 });
  }).toPass({ timeout: 30_000 });
  await expect(first.getByTestId("scene-voice")).toBeVisible();

  await page.goto("/knowledge");
  await page.getByLabel("Tên nhóm chủ đề mới").fill("Già Mà Khỏe");
  await page.getByRole("button", { name: "Thêm nhóm" }).click();
  const group = page.locator('[data-topic="Già Mà Khỏe"]');
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  const card = group.getByTestId("group-voice-format");
  await expect(card.getByRole("button", { name: "Lưu vai đọc" })).toBeDisabled();
  await card.getByText("Một giọng", { exact: true }).click();
  await card.getByLabel("Mã giọng của vai").fill("vieneu:Huyền My");
  await page.keyboard.press("Enter");
  await card.getByRole("button", { name: "Lưu vai đọc" }).click();
  await expect(page.getByText("Đã lưu giọng đọc theo vai")).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: /Già Mà Khỏe/ }).click();
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await expect(card).toContainText("vieneu:Huyền My");
});

test("settings: another speed after the narration is made says what it costs, with the way back", async ({ page }) => {
  test.setTimeout(150_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "đổi tốc độ đọc");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const preview = page.getByRole("dialog", { name: "Xem trước video" });
  await preview.getByRole("tab", { name: "Giọng đọc" }).click();
  const voiceBox = preview.getByTestId("preview-voice");
  await voiceBox.getByRole("button", { name: /^Tạo giọng ElevenLabs cho \d+ cảnh$/ }).click();
  await page.getByRole("button", { name: "Tạo giọng", exact: true }).click();
  await expect(voiceBox).toContainText("Mọi cảnh đã có giọng ElevenLabs", { timeout: 60_000 });
  await page.keyboard.press("Escape");
  await expect(preview).toHaveCount(0);

  await openPanel(page, "Âm thanh");
  const speed = page.locator("[data-side-panel]").getByRole("slider", { name: "Tốc độ đọc" });
  const before = await speed.getAttribute("aria-valuenow");
  const remake = page.getByTestId("speech-remake-note");
  await expect(async () => {
    if ((await speed.getAttribute("aria-valuenow")) === before) {
      await speed.focus();
      await page.keyboard.press("ArrowRight");
    }
    await expect(remake).toContainText(/Đã đổi tốc độ: lần render sau tạo lại lời đọc cho \d+ cảnh/, {
      timeout: 5_000,
    });
  }).toPass({ timeout: 30_000 });
  // The way back saves the old speed; the next change is told against the narration as it stands again.
  const undone = page.waitForResponse(
    (response) => /\/api\/videos\/\d+$/.test(response.url()) && response.request().method() === "PATCH",
  );
  await remake.getByRole("button", { name: "Hoàn tác" }).click();
  await undone;
  await expect(remake).toHaveCount(0);
  await expect(speed).toHaveAttribute("aria-valuenow", before!);

  // Another voice reads the same scenes again, and says nothing about the video's length.
  const voice = page.locator("[data-side-panel]").getByLabel("Giọng đọc", { exact: true });
  await voice.click();
  await voice.fill("Mai");
  await page.keyboard.press("Enter");
  await expect(remake).toContainText(/Đã đổi giọng: lần render sau tạo lại lời đọc cho \d+ cảnh \(tốn ký tự\)\./);
  await expect(remake).not.toContainText("video dài khoảng");
});

test("settings: every scene on an uploaded MP3 hides the voice and speed, and only the maker drops the files", async ({
  page,
  browser,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await addUser(page, "binh@doi.vn", "Trần Thị Bình", "tam-thoi-123");
  await newVideoWithScript(page, "mọi cảnh đọc bằng file");
  const address = new URL(page.url()).pathname;
  const id = address.split("/").pop();
  const video = await (await page.request.get(`/api/videos/${id}`)).json();
  const read: { id: number }[] = [video.title_scene, ...video.scenes].filter((scene) => scene?.spoken_text);
  expect(read.length).toBeGreaterThan(1);
  const mp3 = path.join(os.tmpdir(), `giong-ca-video-${Date.now()}.mp3`);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=1", "-c:a", "libmp3lame", mp3]);
  const buffer = await readFile(mp3);
  for (const scene of read) {
    const sent = await page.request.post(`/api/scenes/${scene.id}/voice`, {
      multipart: { file: { name: "giong.mp3", mimeType: "audio/mpeg", buffer } },
      headers: { Origin: new URL(page.url()).origin },
    });
    expect(sent.ok()).toBe(true);
  }
  await page.reload();

  // Nothing is mixed, so no scene is tagged; the story card says it while closed.
  await expect(page.getByTestId("story-summary")).toContainText(`MP3 tải lên ${read.length} cảnh`);
  await expect(page.getByTestId("story-summary")).not.toContainText("giọng dịch vụ");
  await expect(page.getByTestId("scene-mp3")).toHaveCount(0);
  await openPanel(page, "Âm thanh");
  const side = page.locator("[data-side-panel]");
  const note = page.getByTestId("uploaded-voice-note");
  await expect(note).toContainText(`Lời đọc là MP3 tải lên (${read.length} cảnh)`);
  await expect(side.getByLabel("Giọng đọc", { exact: true })).toHaveCount(0);
  await expect(side.getByRole("slider", { name: "Tốc độ đọc" })).toHaveCount(0);
  await expect(side.getByRole("slider", { name: "Âm lượng giọng" })).toBeVisible();
  // Closed, the group says where the narration comes from.
  const header = page.locator(".ant-collapse-header[aria-expanded]").filter({
    has: page.locator(".ant-collapse-title").getByText("Âm thanh", { exact: true }),
  });
  await header.click();
  await expect(header).toContainText(`MP3 tải lên ${read.length} cảnh`);
  await openPanel(page, "Âm thanh");

  // With the narration off there is nothing to say about the files.
  const reading = side.getByRole("switch", { name: "Đọc lời từng cảnh" });
  await reading.click();
  await expect(reading).not.toBeChecked();
  await expect(note).toHaveCount(0);
  await expect(page.getByTestId("story-summary")).toContainText("không lời đọc");
  await reading.click();
  await expect(note).toBeVisible();

  // A teammate reads the note, without the button that drops the files.
  const binh = await (await browser.newContext({ baseURL: "http://localhost:3100", locale: "vi-VN" })).newPage();
  await login(binh, "binh@doi.vn", "tam-thoi-123");
  await binh.getByLabel("Mật khẩu mới", { exact: true }).fill("binh-moi-1234");
  await binh.getByLabel("Nhập lại mật khẩu mới").fill("binh-moi-1234");
  await binh.getByRole("button", { name: "Lưu mật khẩu mới" }).click();
  await expect(binh).toHaveURL(/\/videos$/);
  await binh.goto(address);
  await openPanel(binh, "Âm thanh");
  await expect(binh.getByTestId("uploaded-voice-note")).toBeVisible();
  await expect(binh.getByRole("button", { name: "Bỏ tất cả file, dùng giọng dịch vụ" })).toHaveCount(0);
  await binh.close();

  // The maker drops them all at once, after a question, and the voice and speed are back.
  await expect(async () => {
    const confirm = page.getByRole("button", { name: "Bỏ tất cả", exact: true });
    if ((await note.count()) > 0) {
      if (!(await confirm.isVisible())) {
        await note.getByRole("button", { name: "Bỏ tất cả file, dùng giọng dịch vụ" }).click({ timeout: 2_000 });
      }
      await confirm.click({ timeout: 2_000 });
    }
    await expect(note).toHaveCount(0, { timeout: 15_000 });
  }).toPass({ timeout: 60_000 });
  await expect(side.getByLabel("Giọng đọc", { exact: true })).toBeVisible();
  await expect(side.getByRole("slider", { name: "Tốc độ đọc" })).toBeVisible();
  const after = await (await page.request.get(`/api/videos/${id}`)).json();
  expect([after.title_scene, ...after.scenes].some((scene) => scene?.voice_custom)).toBe(false);
});

test("video page: the scenes' card heads the list, the topic card sits under the header, and ← goes back", async ({
  page,
}) => {
  test.setTimeout(150_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "đậu phụ cho người lớn tuổi");
  // Not from a plan idea: the topic, maker and kind show at once, with nothing to open.
  await expect(page.getByTestId("video-kind-line")).toContainText("tạo bởi");
  await expect(page.getByTestId("plan-idea-card")).toHaveCount(0);
  // The title scene counts too, and is marked "T"; the others carry their number.
  await expect(page.getByTestId("scene-count")).toHaveText("Cảnh tiêu đề + 5 cảnh");
  await expect(page.getByTestId("title-scene").locator(".scene-thumb__badge")).toHaveText("T");
  await expect(page.getByTestId("scene").first().locator(".scene-thumb__badge")).toHaveText("1");
  await expect(page.getByTestId("scene").nth(4).locator(".scene-thumb__badge")).toHaveText("5");
  await page.getByRole("button", { name: "Thêm cảnh" }).click();
  await expect(page.getByTestId("scene-count")).toHaveText("Cảnh tiêu đề + 6 cảnh");
  await page.getByRole("link", { name: "Danh sách video" }).click();
  await expect(page).toHaveURL(/\/videos$/);
});

test("phone width: the video page keeps inside the screen, with the back button above the title", async ({ page }) => {
  test.setTimeout(150_000);
  await page.setViewportSize({ width: 390, height: 844 });
  await loginAsSeed(page);
  await newVideoWithScript(page, "cá hồi cho tim mạch");
  const back = page.getByRole("link", { name: "Danh sách video" });
  await expect(back).toBeInViewport();
  const button = await back.boundingBox();
  const title = await page.getByTestId("video-title").boundingBox();
  expect(title!.y).toBeGreaterThan(button!.y + button!.height - 1);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await back.click();
  await expect(page).toHaveURL(/\/videos$/);
});

test("knowledge topics: a group's text look from an AI suggestion is what its new videos start with", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await page.goto("/knowledge");
  await page.getByLabel("Tên nhóm chủ đề mới").fill("Chữ Riêng");
  await page.getByRole("button", { name: "Thêm nhóm" }).click();
  const group = page.locator('[data-topic="Chữ Riêng"]');
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await expect(group.getByRole("heading", { name: "Viết kịch bản & tìm ảnh" })).toBeVisible();
  await expect(group.getByRole("heading", { name: "Video mới của nhóm" })).toBeVisible();
  const card = group.getByTestId("group-text-look");
  await expect(card).toContainText("Tắt: video mới theo Thiết lập mặc định của người tạo video.");
  await expect(card.getByRole("button", { name: "Lưu chữ & phụ đề" })).toBeDisabled();

  // "AI gợi ý" is a job on the team's (fake) LLM: its looks show up once the worker has made them.
  await card.getByRole("button", { name: "AI gợi ý" }).click();
  const suggestions = card.getByTestId("text-suggestion");
  await expect(suggestions).toHaveCount(3, { timeout: 60_000 });
  await suggestions.filter({ hasText: "Nổi bật" }).getByRole("button", { name: "Dùng kiểu này" }).click();
  await expect(card.getByRole("switch", { name: "Nhóm có kiểu chữ riêng" })).toBeChecked();
  // The suggestion's box is no team style: it shows as the box in use, and can become one of the team's.
  await expect(card.getByRole("radio", { name: "Kiểu đang dùng" })).toBeChecked();
  await card.getByRole("button", { name: "Lưu thành kiểu của đội" }).click();
  const drawer = page.getByRole("dialog", { name: "Thêm kiểu hộp chữ" });
  await drawer.getByLabel("Tên kiểu").fill("Đỏ nổi bật");
  await drawer.getByRole("button", { name: "Thêm kiểu" }).click();
  await expect(card.getByRole("radio", { name: "Kiểu Đỏ nổi bật" })).toBeChecked();
  await expect(card.getByRole("radio", { name: "Kiểu đang dùng" })).toHaveCount(0);
  await card.getByRole("switch", { name: "AI chọn kiểu chữ cho từng video" }).click();
  await card.getByRole("button", { name: "Lưu chữ & phụ đề" }).click();
  await expect(page.getByText("Đã lưu chữ & phụ đề của nhóm")).toBeVisible();
  await expect(card.getByRole("button", { name: "Lưu chữ & phụ đề" })).toBeDisabled();

  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const topic = knowledge.topics.find((item: { name: string }) => item.name === "Chữ Riêng");
  expect(topic.text_ai).toBe(true);
  expect(topic.text_look).toMatchObject({
    text_style: "box",
    box_color: "#E10600",
    accent_color: "#FFD400",
    captions: "word",
  });
  const made = await page.request.post("/api/videos", {
    data: { topic: "rau mầm", knowledge_topic_id: topic.id, mode: "manual", script: "Một" },
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(made.ok()).toBe(true);
  const video = await made.json();
  expect(video.options).toMatchObject({ text_style: "box", box_color: "#E10600", captions: "word" });
});

test("video list: 5 videos a page until a member picks more, and the choice survives a reload", async ({ page }) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  for (let index = 1; index <= 7; index += 1) {
    const made = await page.request.post("/api/videos", {
      data: { topic: `món số ${index}`, knowledge_topic_id: knowledge.topics[0].id, mode: "manual", script: "Một" },
      headers: { Origin: new URL(page.url()).origin },
    });
    expect(made.ok()).toBe(true);
  }
  await page.goto("/videos");
  await page.getByLabel("Kiểu hiển thị").getByText("Bảng", { exact: true }).click();
  const rows = page.getByTestId("video-row");
  await expect(rows).toHaveCount(5);
  const pager = page.locator(".ant-table-pagination");
  await expect(pager.getByText("5 / trang")).toBeVisible();

  await pager.locator(".ant-pagination-options .ant-select").click();
  await page.locator(".ant-select-item-option").filter({ hasText: "10 / trang" }).click();
  await expect(rows).toHaveCount(7);
  await page.reload();
  await expect(rows).toHaveCount(7);
  await expect(pager.getByText("10 / trang")).toBeVisible();
});

test("video list: videos are ticked one, a stretch or all that match, and deleted together", async ({ page }) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  for (let index = 1; index <= 7; index += 1) {
    const made = await page.request.post("/api/videos", {
      data: { topic: `món số ${index}`, knowledge_topic_id: knowledge.topics[0].id, mode: "manual", script: "Một" },
      headers: { Origin: new URL(page.url()).origin },
    });
    expect(made.ok()).toBe(true);
  }
  await page.goto("/videos");
  await page.getByLabel("Kiểu hiển thị").getByText("Bảng", { exact: true }).click();
  const rows = page.getByTestId("video-row");
  await expect(rows).toHaveCount(5);
  const bar = page.getByTestId("bulk-bar");
  const header = page.locator(".ant-table-thead").getByRole("checkbox");

  // The header ticks the page shown and never opens a video; one unticked leaves it half ticked.
  await header.check();
  await expect(bar).toContainText("Đã chọn 5 video");
  await rows.nth(0).getByRole("checkbox").uncheck();
  await expect(bar).toContainText("Đã chọn 4 video");
  await expect(header).toHaveJSProperty("indeterminate", true);
  await expect(page).toHaveURL(/\/videos$/);
  await page.keyboard.press("Escape");
  await expect(bar).toBeHidden();

  // Shift-click ticks the whole stretch.
  await rows.nth(0).getByRole("checkbox").click();
  await rows
    .nth(3)
    .getByRole("checkbox")
    .click({ modifiers: ["Shift"] });
  await expect(bar).toContainText("Đã chọn 4 video");

  // The cards keep the choice; a card's tick never opens it.
  await page.getByLabel("Kiểu hiển thị").getByText("Thẻ", { exact: true }).click();
  await expect(bar).toContainText("Đã chọn 4 video");
  await page.getByTestId("video-card").nth(4).getByRole("checkbox").click();
  await expect(bar).toContainText("Đã chọn 5 video");
  await expect(page).toHaveURL(/\/videos$/);

  // A search clears the choice, so nothing out of sight is deleted.
  await page.getByLabel("Kiểu hiển thị").getByText("Bảng", { exact: true }).click();
  await page.getByLabel("Tìm theo tiêu đề hoặc chủ đề").fill("món số");
  await expect(bar).toBeHidden();

  // All that match, past the first page: the number is typed to confirm.
  await header.check();
  await page.getByRole("button", { name: "Chọn tất cả 7 video khớp bộ lọc" }).click();
  await expect(bar).toContainText("Đã chọn 7 video");
  await bar.getByRole("button", { name: /Xóa$/ }).click();
  const dialog = page.getByRole("dialog", { name: "Xóa 7 video?" });
  const confirm = dialog.getByRole("button", { name: "Xóa 7 video" });
  await expect(confirm).toBeDisabled();
  await dialog.getByLabel("Gõ số video để xác nhận").fill("7");
  await confirm.click();
  await expect(page.getByText("Đã xóa 7 video")).toBeVisible();
  await expect(rows).toHaveCount(0);
  await expect(bar).toBeHidden();
});

test("knowledge topics: a group's video mode is what its new videos take unless one is picked", async ({ page }) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await page.goto("/knowledge");
  await page.getByLabel("Tên nhóm chủ đề mới").fill("Món Quê");
  await page.getByRole("button", { name: "Thêm nhóm" }).click();
  const group = page.locator('[data-topic="Món Quê"]');
  await group.getByRole("tab", { name: "Prompt", exact: true }).click();
  await group.getByLabel("Prompt viết kịch bản", { exact: true }).fill("Viết kịch bản món quê về [Chủ đề]");
  await group.getByRole("button", { name: "Lưu", exact: true }).first().click();
  await expect(page.getByText("Đã lưu prompt viết kịch bản")).toBeVisible();
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  const card = group.locator(".ant-card").filter({ hasText: "Kiểu video của nhóm" });
  await expect(card.getByRole("radio", { name: "Slide ảnh" })).toBeChecked();
  await expect(card.getByRole("button", { name: "Lưu kiểu video" })).toBeDisabled();
  await card.getByText("Xen kẽ theo ngày (ngày lẻ: xuyên suốt, ngày chẵn: slide)").click();
  await card.getByRole("button", { name: "Lưu kiểu video" }).click();
  await expect(page.getByText("Đã lưu kiểu video của nhóm")).toBeVisible();
  await expect(card).toContainText("Hôm nay (giờ Việt Nam):");
  await card.getByText("Video xuyên suốt", { exact: true }).click();
  await card.getByRole("button", { name: "Lưu kiểu video" }).click();
  await expect(card.getByRole("button", { name: "Lưu kiểu video" })).toBeDisabled();
  await page.reload();
  await page.getByRole("button", { name: /Món Quê/ }).click();
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await expect(card.getByRole("radio", { name: "Video xuyên suốt" })).toBeChecked();

  // The dialog starts on the group's mode and says so; a video made with nothing picked takes it.
  await openVideoTab(page, group);
  await group.getByTestId("topic-videos").getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await expect(dialog).toContainText("Theo kiểu video của nhóm: Video xuyên suốt");
  await expect(
    dialog.getByLabel("Kiểu video", { exact: true }).getByRole("radio", { name: "Video xuyên suốt" }),
  ).toBeChecked();
  await dialog.getByText("Tự viết", { exact: true }).click();
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canh chua cá lóc");
  await dialog.getByRole("button", { name: "Tạo video" }).click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
  const id = page.url().split("/").pop();
  const video = await (await page.request.get(`/api/videos/${id}`)).json();
  expect(video.mode).toBe("single");
});

async function newVideoWithScript(page: Page, topic: string) {
  await page.goto("/videos");
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill(topic);
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  await uploadPhotos(page);
}

test("the pinned comment lists the scenes and follows an edited scene", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "canxi cho bữa sáng");
  await sideTab(page, "Bình luận & Sản phẩm");
  // A new script's comment: the title, the scenes numbered from 1, then the AI's question as "Dòng khảo sát".
  const field = page.getByLabel("Dòng khảo sát");
  const preview = page.getByTestId("pinned-preview");
  await expect(field).toHaveValue("Link sản phẩm ở đây nhé");
  await expect(preview).toContainText("1. ");
  await expect(preview).toContainText("Link sản phẩm ở đây nhé");
  // The free template and its variable buttons are gone.
  await expect(page.getByLabel("Bình luận ghim", { exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "{items}" })).toHaveCount(0);
  // No product attached: the "link" is flagged.
  await expect(page.getByText("Bình luận nhắc tới “link” nhưng video chưa gắn sản phẩm nào")).toBeVisible();

  // Editing a scene changes the comment, and says so; a number the scene already has is not repeated.
  const first = page.getByTestId("scene").first();
  await openScene(first);
  const text = first.getByLabel("Chữ trên màn hình");
  await text.fill("1. Cá nhỏ chiên\nGiàu *canxi*");
  await text.blur();
  await expect(page.getByText("Bình luận ghim đã được cập nhật theo cảnh")).toBeVisible();
  await expect(preview).toContainText("1. Cá nhỏ chiên");
  await expect(preview).not.toContainText("1. 1.");
  const id = page.url().split("/videos/")[1];
  await expect
    .poll(async () => (await (await page.request.get(`/api/videos/${id}`)).json()).pinned_comment_text)
    .toContain("1. Cá nhỏ chiên");

  // The preview follows the survey line as it is typed, and it is saved.
  await field.fill("Nhà bạn hay ăn món nào?");
  await expect(preview).toContainText("Nhà bạn hay ăn món nào?");
  await expect(preview).toContainText("1. Cá nhỏ chiên");
  await field.blur();
  await expect
    .poll(async () => (await (await page.request.get(`/api/videos/${id}`)).json()).pinned_survey)
    .toBe("Nhà bạn hay ăn món nào?");
  // Cleared, the comment ends with the list.
  await field.fill("");
  await field.blur();
  await expect(preview).not.toContainText("Nhà bạn hay ăn món nào?");
  await expect
    .poll(async () => (await (await page.request.get(`/api/videos/${id}`)).json()).pinned_comment_text)
    .not.toContain("Nhà bạn hay ăn món nào?");
});

test("a scene reuses a photo another video of its group already uses", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "canxi cho người lớn tuổi");
  await newVideoWithScript(page, "rau xanh cho người lớn tuổi");

  await openScene(page.getByTestId("scene").first());
  await page.getByTestId("scene").first().getByRole("button", { name: "Chọn từ kho" }).click();
  await page.getByRole("menuitem", { name: "Đã dùng trong nhóm" }).click();
  const picker = page.getByRole("dialog", { name: "Ảnh/video đã dùng trong nhóm" });
  const items = picker.getByTestId("group-media-item");
  await expect(items.first()).toBeVisible();
  await picker.getByLabel("Tìm ảnh đã dùng").fill("khong co tu nay");
  await expect(picker.getByText("Không có ảnh nào khớp")).toBeVisible();
  await picker.getByLabel("Tìm ảnh đã dùng").fill("");
  // The scene has its own photo already, so using another one asks first.
  await items.first().getByRole("button", { name: "Dùng" }).click();
  await page
    .getByRole("dialog", { name: "Thay ảnh/video hiện tại của cảnh này?" })
    .getByRole("button", { name: "Đổi" })
    .click();
  await expect(page.getByText("Đã dùng cho cảnh này")).toBeVisible();
  await expect(picker).toBeHidden();
});

test("video list: status and creator filters, grid or list view remembered", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "canxi cho người lớn tuổi");
  await page.goto("/videos");
  const cards = page.getByTestId("video-card");
  await expect(cards).toHaveCount(1);

  // A draft is under "Nháp", not under "Chờ đăng"; "Của tôi" keeps the member's own videos.
  await chooseOption(page, page.getByLabel("Lọc theo trạng thái"), "Chờ đăng");
  await expect(cards).toHaveCount(0);
  await expect(page.getByText("Không có video nào khớp")).toBeVisible();
  await chooseOption(page, page.getByLabel("Lọc theo trạng thái"), "Nháp");
  await expect(cards).toHaveCount(1);
  await chooseOption(page, page.getByLabel("Người tạo"), "Của tôi");
  await expect(cards).toHaveCount(1);
  await chooseOption(page, page.getByLabel("Lọc theo nhóm chủ đề"), "Sức khỏe (1)");
  await expect(cards).toHaveCount(1);

  // The list view shows one row per video; the choice, and the topic group, are remembered in this browser.
  await page.getByLabel("Kiểu hiển thị").getByText("Bảng", { exact: true }).click();
  await expect(page.getByTestId("video-row")).toHaveCount(1);
  await page.reload();
  await expect(page.getByTestId("video-row")).toHaveCount(1);
  await expect(page.locator(".ant-select").filter({ has: page.getByLabel("Lọc theo nhóm chủ đề") })).toContainText(
    "Sức khỏe",
  );
  await page.getByTestId("video-row").first().click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
  await page.goto("/videos");
  await page.getByLabel("Kiểu hiển thị").getByText("Thẻ", { exact: true }).click();
  await expect(cards).toHaveCount(1);
});

test("video list: Cần làm, the group's week, and a TikTok nudge on a card doing well", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "canxi cho người lớn tuổi");
  // How the list reads the video, without rendering and posting it for real: as it is, rendered and waiting, or out
  // on a Page at 4× its median at 48 hours.
  let as: "draft" | "done" | "posted" = "draft";
  await page.route(
    (url) => url.pathname === "/api/videos",
    async (route) => {
      const response = await route.fetch();
      const rows = await response.json();
      if (as !== "draft") {
        rows[0] = { ...rows[0], status: "done", status_label: "Chờ đăng", post_stage: "ready" };
      }
      if (as === "posted") {
        rows[0] = { ...rows[0], status_label: "Đã đăng", post_stage: "posted", posted_on: ["facebook"] };
        rows[0].post = {
          state: "posted",
          fanpage: "Vườn nhà",
          fanpages: ["Vườn nhà"],
          pages: 1,
          at: new Date().toISOString(),
          views: 4000,
          shares: 40,
          share_rate: 0.01,
          share_met: false,
          times_median: 4,
        };
      }
      await route.fulfill({ response, json: rows });
    },
  );
  await page.goto("/videos");
  const cards = page.getByTestId("video-card");
  await expect(cards).toHaveCount(1);

  // A draft made today is not yet "Cần làm"; the group's line counts this week's videos.
  await chooseOption(page, page.getByLabel("Lọc theo trạng thái"), "Cần làm");
  await expect(cards).toHaveCount(0);
  await chooseOption(page, page.getByLabel("Lọc theo nhóm chủ đề"), "Sức khỏe (1)");
  await expect(page.getByTestId("group-week")).toHaveText(
    "Sức khỏe, tuần này (từ thứ Hai): 1 video mới, 0 đã đăng, 1 còn nháp",
  );

  // Rendered and not posted anywhere: it waits on someone.
  as = "done";
  await page.reload();
  await chooseOption(page, page.getByLabel("Lọc theo trạng thái"), "Cần làm");
  await expect(cards).toHaveCount(1);
  await expect(page.getByTestId("card-make-tiktok")).toHaveCount(0);

  // Out and doing well: no longer to do, and the card offers a TikTok version, which opens the clone drawer.
  as = "posted";
  await page.reload();
  // The filter stays in the address over the reload: still on "Cần làm", where the video no longer is.
  await expect(page).toHaveURL(/[?&]status=todo/);
  await expect(cards).toHaveCount(0);
  await expect(page.getByTestId("group-week")).toContainText("1 đã đăng, 0 còn nháp");
  await page.goto("/videos");
  const nudge = page.getByTestId("card-make-tiktok");
  await expect(nudge).toHaveText("Tạo bản TikTok");
  await nudge.click();
  await expect(page.getByRole("dialog", { name: "Tạo bản TikTok" })).toBeVisible();
});

test("phone width: the editor title keeps the full width and the actions sit below it", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await loginAsSeed(page);
  await newVideoWithScript(page, "xương khớp sau 50 tuổi");
  const title = await page.getByTestId("video-title").boundingBox();
  const render = await page.getByTestId("render-bar").getByRole("button", { name: "Render" }).boundingBox();
  // Before the fix the actions kept their row and squeezed the title to one letter per line.
  expect(title!.width).toBeGreaterThan(300);
  expect(render!.y).toBeGreaterThan(title!.y + title!.height - 1);
  // A scene photo stays a thumbnail, not a full-screen-tall frame.
  const preview = await page.getByTestId("title-scene").getByTestId("scene-preview").boundingBox();
  expect(preview!.height).toBeLessThan(420);
  // "Render" stays on screen at the bottom, at the top of the page and deep among the scenes alike.
  await expect(page.getByTestId("render-bar").getByRole("button", { name: "Render" })).toBeInViewport();
  await page.getByTestId("scene").nth(3).scrollIntoViewIfNeeded();
  await expect(page.getByTestId("render-bar").getByRole("button", { name: "Render" })).toBeInViewport();
});

test("the render bar counts what blocks the render and jumps to it", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("xương khớp sau 50 tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  // No scene has a photo yet: each of the title and the five scenes is blocked.
  const bar = page.getByTestId("render-bar");
  await expect(bar.getByRole("button", { name: /^Còn 6 lỗi cần sửa/ })).toBeVisible();
  // A closed scene opens to show its reason: open them all, then fold them all with the same button.
  await page.getByRole("button", { name: "Mở tất cả" }).click();
  await page.getByRole("button", { name: "Thu gọn tất cả" }).click();
  await bar.getByRole("button", { name: /^Còn 6 lỗi cần sửa/ }).click();
  await expect(page.getByTestId("title-scene").getByTestId("scene-blocking")).toBeInViewport();
  await uploadPhotos(page);
  await expect(bar).toContainText("Sẵn sàng render.");
  await expect(bar.getByRole("button", { name: "Render" })).toBeEnabled();
});

test("scene cards open and close, count words, and crop a photo to 9:16", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "canh rau cho người lớn tuổi");
  const scenes = page.getByTestId("scene");
  const first = scenes.first();
  const toggle = first.getByTestId("scene-toggle");

  // A draft opens with one scene open, the first that blocked the render (the title, before its photo); a closed
  // one sums itself up in its title row.
  const titleToggle = page.getByTestId("title-scene").getByTestId("scene-toggle");
  await expect(titleToggle).toHaveAttribute("aria-expanded", "true");
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(first.getByTestId("scene-summary")).toBeVisible();
  await expect(first.getByLabel("Chữ trên màn hình")).toBeHidden();
  // One at a time: opening a scene closes the one that was open.
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await expect(titleToggle).toHaveAttribute("aria-expanded", "false");
  // ↓ on a scene's title row opens the next scene instead.
  await toggle.focus();
  await page.keyboard.press("ArrowDown");
  await expect(scenes.nth(1).getByTestId("scene-toggle")).toHaveAttribute("aria-expanded", "true");
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await page.getByRole("button", { name: "Mở tất cả" }).click();
  await expect(page.getByTestId("scene-toggle").and(page.locator('[aria-expanded="false"]'))).toHaveCount(0);
  // The same button now folds them.
  await expect(page.getByRole("button", { name: "Mở tất cả" })).toHaveCount(0);
  await page.getByRole("button", { name: "Thu gọn tất cả" }).click();
  await expect(page.getByTestId("scene-toggle").and(page.locator('[aria-expanded="true"]'))).toHaveCount(0);
  await toggle.click();

  // Words are counted without the red-word stars; above the script's 10 a yellow note says so, and it still saves.
  const text = first.getByLabel("Chữ trên màn hình");
  await text.fill("Một hai ba bốn năm sáu bảy tám chín *mười* thêm");
  // The first counter is the on-screen text's; the voice text has its own.
  await expect(first.getByTestId("word-count").first()).toHaveText("11 từ, nên tối đa 10 từ");
  await text.blur();
  await expect(first.getByText("Đã lưu")).toBeVisible();

  // "Chỉnh khung": the photo turned and cropped in the browser replaces the scene's photo.
  const before = await first.getByTestId("scene-preview").getAttribute("src");
  await first.getByRole("button", { name: "Chỉnh khung" }).click();
  const crop = page.getByRole("dialog", { name: "Chỉnh khung ảnh cảnh" });
  await crop.getByRole("button", { name: "Xoay 90°" }).click();
  await crop.getByRole("button", { name: "Lật ngang" }).click();
  await crop.getByRole("button", { name: "Áp dụng" }).click();
  await expect(crop).toHaveCount(0);
  await expect(first.getByTestId("scene-preview")).not.toHaveAttribute("src", before ?? "");
});

test("a scene dragged by its handle onto another takes its place, and the order is saved", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "canh rau cho người lớn tuổi");
  const scenes = page.getByTestId("scene");
  // The content scenes are closed (the title is open), so each sums itself up in its title row.
  const third = await scenes.nth(2).getByTestId("scene-summary").innerText();
  const first = await scenes.nth(0).getByTestId("scene-summary").innerText();
  await scenes.nth(2).getByTestId("scene-drag-handle").dragTo(scenes.nth(0));
  await expect(scenes.nth(0).getByTestId("scene-summary")).toHaveText(third);
  await expect(scenes.nth(1).getByTestId("scene-summary")).toHaveText(first);
  await page.reload();
  await expect(page.getByTestId("scene").nth(0).getByTestId("scene-summary")).toHaveText(third);
});

test("Sửa ảnh: erase a drawn box, edit in words, then bring back the original", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau xanh cho người lớn tuổi");
  const first = page.getByTestId("scene").first();
  await openScene(first);
  const preview = first.getByTestId("scene-preview");
  const original = await preview.getAttribute("src");

  // "Xóa vùng": nothing to erase until a box is drawn over the photo.
  await first.getByRole("button", { name: "Sửa ảnh" }).click();
  const dialog = page.getByRole("dialog", { name: "Sửa ảnh cảnh", exact: true });
  const erase = dialog.getByRole("button", { name: "Xóa vùng đã khoanh" });
  await expect(erase).toBeDisabled();
  const photo = dialog.getByRole("img", { name: "Ảnh của cảnh" });
  await expect.poll(() => photo.evaluate((element: HTMLImageElement) => element.naturalWidth)).toBeGreaterThan(0);
  // Measured once the dialog's opening zoom has finished, or the box can be drawn off the photo.
  const area = (await settledBox(page, dialog.getByTestId("image-edit-canvas")))!;
  await page.mouse.move(area.x + area.width * 0.3, area.y + area.height * 0.4);
  await page.mouse.down();
  await page.mouse.move(area.x + area.width * 0.6, area.y + area.height * 0.5, { steps: 5 });
  await page.mouse.up();
  await expect(dialog.getByTestId("edit-box")).toHaveCount(1);
  await expect(dialog.getByTestId("edit-box-count")).toHaveText("Đã khoanh 1 vùng");
  // LaMa runs only in the worker image; here the fake Cloudflare paints the box.
  await dialog.getByRole("radio", { name: /Cloudflare/ }).check();
  await erase.click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 120_000 });
  await expect(preview).not.toHaveAttribute("src", original ?? "", { timeout: 30_000 });
  await expect(first.getByTestId("image-edited")).toBeVisible();

  // "Sửa theo mô tả": Gemini edits the photo as asked, the original is still kept.
  const erased = await preview.getAttribute("src");
  await first.getByRole("button", { name: "Sửa ảnh" }).click();
  await dialog.getByRole("tab", { name: "Sửa theo mô tả" }).click();
  await dialog.getByLabel("Điều cần sửa trên ảnh").fill("làm nền sáng hơn");
  await dialog.getByRole("button", { name: "Sửa ảnh", exact: true }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 120_000 });
  await expect(preview).not.toHaveAttribute("src", erased ?? "", { timeout: 30_000 });

  // "Khôi phục ảnh gốc" brings back the photo from before the first edit.
  await first.getByRole("button", { name: "Khôi phục ảnh gốc" }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Khôi phục" }).click();
  await expect(first.getByTestId("image-edited")).toHaveCount(0);
  await expect(preview).toHaveAttribute("src", original ?? "");
});

test("preview before a render: plays scene by scene, starts from a chosen scene, shows the safe zone", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau củ cho người cao tuổi");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  let preview = page.getByRole("dialog", { name: "Xem trước video" });
  const now = preview.getByTestId("preview-scene");
  await expect(now).toContainText("Cảnh tiêu đề");
  // The Reels frame is drawn over the video by default; the template's safe zone is off until asked for.
  await expect(preview.getByTestId("platform-frame")).toHaveAttribute("data-platform", "reels");
  await expect(preview.getByTestId("preview-safe-zone")).toHaveCount(0);
  // It moves on by itself once a scene's seconds are up.
  await expect(now).toContainText("Cảnh 1", { timeout: 20_000 });
  await preview.getByRole("button", { name: "Cảnh sau" }).click();
  await expect(now).toContainText("Cảnh 2");
  await preview.getByRole("button", { name: "Tạm dừng" }).click();
  await expect(preview.getByRole("button", { name: "Tiếp tục" })).toBeVisible();
  // "Chỉnh cảnh 2": its seconds are at hand here; the page is not in "Chỉnh sửa", so they only show.
  const editor = preview.getByTestId("preview-scene-editor");
  await expect(editor).toContainText("Chỉnh cảnh 2");
  await expect(editor.getByLabel("Số giây của cảnh")).toBeVisible();

  // The timeline: a ruler in seconds and a playhead that goes to any second, paused there.
  const timeline = preview.getByTestId("preview-timeline");
  await expect(timeline.getByTestId("timeline-ruler")).toContainText("00:00");
  const playhead = timeline.getByRole("slider", { name: "Đầu phát" });
  await playhead.focus();
  await page.keyboard.press("Home");
  // Reached and moved from the keyboard, it shows where the focus is.
  await expect(playhead).toHaveCSS("outline-style", "solid");
  await expect(now).toContainText("Cảnh tiêu đề");
  await expect(timeline.getByTestId("preview-time")).toHaveText("00:00,0");
  await expect(preview.getByRole("button", { name: "Tiếp tục" })).toBeVisible();
  await page.keyboard.press("End");
  await expect(now).toContainText("Cảnh 5");
  await page.keyboard.press("Home");
  for (let step = 0; step < 3; step += 1) await page.keyboard.press("ArrowRight");
  await expect(timeline.getByTestId("preview-time")).toHaveText("00:01,5");
  await expect(preview.getByRole("button", { name: "Tiếp tục" })).toBeVisible();
  // Zooming in spreads the scenes wider than the timeline, which then scrolls.
  const viewport = timeline.getByTestId("timeline-viewport");
  await timeline.getByRole("button", { name: "Phóng to thanh thời gian" }).click();
  await timeline.getByRole("button", { name: "Phóng to thanh thời gian" }).click();
  await expect.poll(() => viewport.evaluate((element) => element.scrollWidth > element.clientWidth + 10)).toBe(true);
  await timeline.getByRole("button", { name: "Thu nhỏ thanh thời gian" }).click();
  await timeline.getByRole("button", { name: "Thu nhỏ thanh thời gian" }).click();
  await expect.poll(() => viewport.evaluate((element) => element.scrollWidth <= element.clientWidth + 1)).toBe(true);

  // The app frame and the safe zone are under "Khung" in the tools column.
  await preview.getByRole("tab", { name: "Khung" }).click();
  await preview.getByRole("switch", { name: "Vùng an toàn" }).click();
  await expect(preview.getByTestId("preview-safe-zone")).toBeVisible();
  await preview.getByText("TikTok", { exact: true }).click();
  await expect(preview.getByTestId("platform-frame")).toHaveAttribute("data-platform", "tiktok");
  await preview.getByText("Không", { exact: true }).click();
  await expect(preview.getByTestId("platform-frame")).toHaveCount(0);
  // A scene segment of the timeline jumps to that scene.
  await preview.getByRole("button", { name: "Xem Cảnh 4" }).click();
  await expect(now).toContainText("Cảnh 4");
  await page.keyboard.press("Escape");
  await expect(preview).toHaveCount(0);

  await page.getByTestId("scene").nth(2).getByRole("button", { name: "Xem từ cảnh này" }).click();
  preview = page.getByRole("dialog", { name: "Xem trước video" });
  await expect(preview.getByTestId("preview-scene")).toContainText("Cảnh 3");
  // The frame chosen last time is remembered in this browser.
  await expect(preview.getByTestId("platform-frame")).toHaveCount(0);

  // "Tạo giọng ElevenLabs": the fake reads the scenes without narration, after a confirmation.
  await preview.getByRole("tab", { name: "Giọng đọc" }).click();
  const voiceBox = preview.getByTestId("preview-voice");
  await expect(voiceBox).toContainText("chưa có giọng ElevenLabs");
  await expect(voiceBox.getByLabel("Giọng đọc")).toBeVisible();
  await voiceBox.getByRole("button", { name: /^Tạo giọng ElevenLabs cho \d+ cảnh$/ }).click();
  await page.getByRole("button", { name: "Tạo giọng", exact: true }).click();
  // Once every scene has its narration, the button goes and the voice choice stays.
  await expect(voiceBox).toContainText("Mọi cảnh đã có giọng ElevenLabs", { timeout: 60_000 });
  await expect(voiceBox.getByRole("button", { name: /^Tạo giọng ElevenLabs/ })).toHaveCount(0);

  // The listener's own volume: muting and the slider change what plays here, never the video's settings.
  const narration = preview.getByTestId("preview-narration");
  const volume = () => narration.evaluate((element: HTMLAudioElement) => element.volume);
  await expect.poll(volume).toBe(1);
  await preview.getByRole("button", { name: "Tắt tiếng" }).click();
  await expect.poll(volume).toBe(0);
  await preview.getByRole("button", { name: "Bật tiếng" }).click();
  await expect.poll(volume).toBe(1);
  const slider = preview.getByRole("slider", { name: "Âm lượng nghe" });
  await slider.focus();
  for (let step = 0; step < 50; step += 1) await page.keyboard.press("ArrowLeft");
  await expect(slider).toHaveAttribute("aria-valuenow", "50");
  await expect.poll(volume).toBeCloseTo(0.5);
  // Remembered in this browser, for every player.
  await page.reload();
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  preview = page.getByRole("dialog", { name: "Xem trước video" });
  await expect(preview.getByRole("slider", { name: "Âm lượng nghe" })).toHaveAttribute("aria-valuenow", "50");
});

test("preview: arrow keys held on Âm lượng nghe move the level and keep the page standing", async ({ page }) => {
  test.setTimeout(180_000);
  const crashes: string[] = [];
  page.on("pageerror", (error) => crashes.push(error.message));
  await loginAsSeed(page);
  await newVideoWithScript(page, "âm lượng nghe bằng bàn phím");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const preview = page.getByRole("dialog", { name: "Xem trước video" });
  const slider = preview.getByRole("slider", { name: "Âm lượng nghe" });
  await preview.getByRole("button", { name: "Tạm dừng" }).click();
  const scene = await preview.getByTestId("preview-scene").innerText();
  await slider.focus();
  // One press after another with no pause, as a held key sends them: enough of them took the whole page down.
  for (let round = 0; round < 4; round += 1) {
    for (const key of ["ArrowLeft", "ArrowRight"]) {
      for (let step = 0; step < 50 && crashes.length === 0; step += 1) await page.keyboard.press(key);
      expect(crashes).toEqual([]);
    }
  }
  await expect(slider).toHaveAttribute("aria-valuenow", "100");
  // Every key a slider answers to, to its two ends.
  for (const [key, level] of [
    ["Home", "0"],
    ["ArrowUp", "1"],
    ["PageUp", "11"],
    ["ArrowDown", "10"],
    ["PageDown", "0"],
    ["End", "100"],
    ["ArrowRight", "100"],
    ["ArrowLeft", "99"],
  ]) {
    await page.keyboard.press(key);
    await expect(slider).toHaveAttribute("aria-valuenow", level);
  }
  await expect(slider).toBeFocused();
  await expect(preview.getByTestId("listen-level")).toHaveText("99%");
  // The keys were the slider's alone: the arrows did not change scene underneath.
  await expect(preview.getByTestId("preview-scene")).toHaveText(scene, { useInnerText: true });
  // A drag sends as many changes as a held key.
  const rail = (await preview.getByTestId("listen-volume").locator(".ant-slider").boundingBox())!;
  const middle = rail.y + rail.height / 2;
  await page.mouse.move(rail.x + rail.width - 1, middle);
  await page.mouse.down();
  for (let round = 0; round < 3; round += 1) {
    await page.mouse.move(rail.x + 1, middle, { steps: 60 });
    await page.mouse.move(rail.x + rail.width - 1, middle, { steps: 60 });
  }
  await page.mouse.move(rail.x + rail.width / 2, middle, { steps: 30 });
  await page.mouse.up();
  await expect(slider).toHaveAttribute("aria-valuenow", /^(4[5-9]|5[0-5])$/);
  expect(crashes).toEqual([]);
});

/**
 * A browser voice that records what the preview asks of it, the way iOS Safari judges it: `gesture` says whether
 * `speak` was called inside the tap itself (Safari stays silent otherwise). `voices: false` is a browser without a
 * Vietnamese voice.
 */
async function fakeSpeech(page: Page, voices: boolean) {
  await page.addInitScript((withVoices: boolean) => {
    type Entry = { call: "speak" | "cancel"; text?: string; gesture: boolean; speaking: boolean };
    const log: Entry[] = [];
    (window as unknown as { speechLog: Entry[] }).speechLog = log;
    let gesture = false;
    window.addEventListener(
      "click",
      () => {
        gesture = true;
        window.setTimeout(() => (gesture = false), 0);
      },
      true,
    );
    const linh = { name: "Linh", lang: "vi-VN", voiceURI: "Linh", default: true, localService: true };
    class Utterance extends EventTarget {
      text: string;
      voice: unknown = null;
      lang = "";
      rate = 1;
      volume = 1;
      onend: ((event: Event) => void) | null = null;
      onerror: ((event: Event) => void) | null = null;
      constructor(text = "") {
        super();
        this.text = text;
      }
    }
    class Speech extends EventTarget {
      speaking = false;
      pending = false;
      paused = false;
      getVoices() {
        return withVoices ? [linh] : [];
      }
      speak(utterance: Utterance) {
        log.push({ call: "speak", text: utterance.text, gesture, speaking: this.speaking });
        this.speaking = true;
        window.setTimeout(() => {
          this.speaking = false;
          utterance.onend?.(new Event("end"));
        }, 50);
      }
      cancel() {
        log.push({ call: "cancel", gesture, speaking: this.speaking });
        this.speaking = false;
      }
      pause() {}
      resume() {}
    }
    Object.defineProperty(window, "speechSynthesis", { value: new Speech(), configurable: true });
    Object.defineProperty(window, "SpeechSynthesisUtterance", { value: Utterance, configurable: true });
  }, voices);
}

test("preview on an iPhone: the browser voice is started by the tap, and a missing one is said at once", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await fakeSpeech(page, true);
  await loginAsSeed(page);
  await newVideoWithScript(page, "trà gừng buổi sáng");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const preview = page.getByRole("dialog", { name: "Xem trước video" });
  await expect(preview.getByTestId("preview-scene")).toContainText("Cảnh tiêu đề");
  type Entry = { call: string; text?: string; gesture: boolean; speaking: boolean };
  const log = () => page.evaluate(() => (window as unknown as { speechLog: Entry[] }).speechLog);
  // The scene's own sentence is read once the preview runs.
  await expect.poll(async () => (await log()).some((entry) => entry.call === "speak" && entry.text?.trim())).toBe(true);
  const entries = await log();
  // iOS Safari only lets a page speak when its first sentence is started inside a tap.
  expect(entries.find((entry) => entry.call === "speak")?.gesture).toBe(true);
  // Cancelling a voice that is not speaking right before the next sentence can drop that sentence on Safari.
  const dropped = entries.filter(
    (entry, index) => entry.call === "speak" && entries[index - 1]?.call === "cancel" && !entries[index - 1].speaking,
  );
  expect(dropped).toHaveLength(0);
  await page.keyboard.press("Escape");

  // A browser without a Vietnamese voice says so in "Giọng đọc", without a section to open first.
  const bare = await page.context().newPage();
  await fakeSpeech(bare, false);
  await bare.goto(page.url());
  await bare.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const silent = bare.getByRole("dialog", { name: "Xem trước video" });
  await silent.getByRole("tab", { name: "Giọng đọc" }).click();
  await expect(silent.getByTestId("preview-no-voice")).toBeVisible();
});

test("studio: tracks under the scenes, a locked track, and a scene split at the playhead then undone", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const studio = page.getByRole("dialog", { name: "Xem trước video" });
  await studio.getByRole("button", { name: "Tạm dừng" }).click();

  // The tracks under the scenes: each scene's text, and its narration, dashed while only the browser reads it.
  const timeline = studio.getByTestId("preview-timeline");
  const names = timeline.getByTestId("timeline-tracks");
  await expect(names).toContainText("Cảnh");
  await expect(names).toContainText("Chữ");
  await expect(names).toContainText("Giọng");
  await expect(timeline.getByTestId("lane-text")).toHaveCount(6);
  await expect(timeline.getByTestId("lane-voice").first()).toHaveAttribute("aria-label", /^Giọng: Giọng tạm: /);
  // A block of a track plays its scene.
  await timeline.getByTestId("lane-text").nth(2).click();
  await expect(studio.getByTestId("preview-scene")).toContainText("Cảnh 2");
  await studio.getByRole("button", { name: "Tạm dừng" }).click();

  // Cảnh 1 made 4 seconds long, then the playhead 1.5 to 2 seconds into it.
  await timeline.getByRole("button", { name: "Xem Cảnh 1" }).click();
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const seconds = studio.getByTestId("preview-scene-editor").getByLabel("Số giây của cảnh");
  await seconds.fill("4");
  await seconds.press("Enter");
  await expect(timeline.getByRole("button", { name: "Xem Cảnh 1" })).toContainText("4s");
  const titleLabel = await timeline.getByRole("button", { name: "Xem Cảnh tiêu đề" }).innerText();
  const titleSeconds = Number(titleLabel.match(/([\d,]+)s/)![1].replace(",", "."));
  const playhead = timeline.getByRole("slider", { name: "Đầu phát" });
  await playhead.focus();
  await page.keyboard.press("Home");
  for (let step = 0; step < Math.ceil((titleSeconds + 1.5) / 0.5); step += 1) await page.keyboard.press("ArrowRight");
  await expect(studio.getByTestId("preview-scene")).toContainText("Cảnh 1");

  // Locked, the scenes' track keeps "Tách cảnh" and the seconds' edges out of reach.
  const toolbar = studio.getByTestId("preview-toolbar");
  const split = toolbar.getByRole("button", { name: "Tách cảnh tại đầu phát (S)" });
  await expect(split).toBeEnabled();
  await names.getByRole("button", { name: "Khoá tầng Cảnh" }).click();
  await expect(split).toBeDisabled();
  await expect(timeline.getByTestId("timeline-edge")).toHaveCount(0);
  await expect(studio.getByTestId("preview-locked")).toBeVisible();
  await names.getByRole("button", { name: "Mở khoá tầng Cảnh" }).click();
  await expect(timeline.getByTestId("timeline-edge")).toHaveCount(6);

  // S splits Cảnh 1 at the playhead: its rest becomes a new scene of the same picture, without text.
  await playhead.focus();
  await page.keyboard.press("s");
  await expect(timeline.getByRole("button", { name: /^Xem Cảnh \d$/ })).toHaveCount(6);
  await expect(timeline.getByTestId("lane-text")).toHaveCount(6);
  await expect(page.getByTestId("scene")).toHaveCount(6);
  // "Hoàn tác" puts the scene back whole.
  await page.keyboard.press("Control+z");
  await expect(timeline.getByRole("button", { name: /^Xem Cảnh \d$/ })).toHaveCount(5);
  await expect(page.getByTestId("scene")).toHaveCount(5);

  // "Chỉnh cảnh 1" beside the phone holds the scene card's own fields: text typed here is the card's text too.
  const inspector = studio.getByTestId("preview-scene-editor");
  await expect(inspector).toContainText("Chỉnh cảnh 1");
  const text = inspector.getByLabel("Chữ trên màn hình");
  await text.fill("Rau mầm *tươi* mỗi ngày");
  await text.blur();
  await expect(inspector.getByText("Đã lưu")).toBeVisible();
  await expect(timeline.getByTestId("lane-text").nth(1)).toHaveText("Rau mầm tươi mỗi ngày");
  await expect(page.getByTestId("scene").first().getByLabel("Chữ trên màn hình")).toHaveValue(
    "Rau mầm *tươi* mỗi ngày",
  );
  // Its photo's actions are here too, and the search terms fold away until opened.
  await expect(inspector.getByRole("button", { name: "Chọn từ kho" })).toBeVisible();
  await inspector.getByText("Tìm ảnh: từ khoá và prompt AI").click();
  await expect(inspector.getByLabel("Từ khóa tìm ảnh")).toBeVisible();
  // The keys and how to edit sit behind "Phím tắt".
  await studio.getByRole("button", { name: "Phím tắt" }).click();
  await expect(page.getByTestId("preview-shortcuts")).toContainText("S: tách cảnh tại đầu phát");
});

test("studio effects: a scene's own transition and colour, drawn on the phone and undone", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const studio = page.getByRole("dialog", { name: "Xem trước video" });
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const inspector = studio.getByTestId("preview-scene-editor");

  // The title scene opens the video and is its cover: no effects of its own.
  await expect(inspector).toContainText("không có chuyển cảnh hay màu riêng");

  await studio.getByRole("button", { name: "Xem Cảnh 2" }).click();
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const effects = inspector.getByTestId("scene-effects");
  const transition = effects.getByLabel("Chuyển cảnh vào cảnh này");
  await expect(effects).toContainText("Theo cả video (Mờ dần)");
  await chooseOption(page, transition, "Mở vòng tròn");
  await expect(effects).toContainText("Mở vòng tròn");

  // A colour preset is drawn on the phone's picture, the text box left as it is.
  const colors = effects.getByRole("group", { name: "Màu của cảnh" });
  await colors.getByRole("button", { name: "Đen trắng" }).click();
  await expect(colors.getByRole("button", { name: "Đen trắng" })).toHaveAttribute("aria-pressed", "true");
  const picture = studio.getByTestId("preview-stage").locator("[data-color]");
  await expect(picture).toHaveAttribute("data-color", "mono");
  await expect.poll(() => picture.evaluate((element) => getComputedStyle(element).filter)).toContain("saturate(0)");

  // "Hoàn tác" takes the colour back off, then the transition.
  await page.keyboard.press("Control+z");
  await expect(colors.getByRole("button", { name: "Gốc" })).toHaveAttribute("aria-pressed", "true");
  await expect(picture).toHaveCount(0);
  await page.keyboard.press("Control+z");
  await expect(effects).toContainText("Theo cả video (Mờ dần)");
});

test("studio layers: a sticker and a text over a scene, changed, removed with Delete and put back", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const studio = page.getByRole("dialog", { name: "Xem trước video" });
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const timeline = studio.getByTestId("preview-timeline");
  await expect(timeline.getByTestId("timeline-tracks")).toContainText("Lớp");

  // Not on the title scene: it is the video's cover.
  await studio.getByRole("tab", { name: "Chữ & sticker" }).click();
  const tools = studio.getByTestId("layer-tools");
  await expect(tools.getByRole("button", { name: "Thêm chữ" })).toBeDisabled();

  await timeline.getByRole("button", { name: "Xem Cảnh 1" }).click();
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  await tools.getByRole("button", { name: "Thêm sticker Trái tim" }).click();
  await tools.getByRole("button", { name: "Thêm chữ" }).click();
  const layers = studio.getByTestId("preview-stage").getByTestId("preview-layer");
  await expect(layers).toHaveCount(2);
  await expect(layers.first()).toBeVisible();
  await expect(timeline.getByTestId("lane-layers")).toHaveCount(2);

  // The text just added is open in "Chỉnh cảnh 1": its words and its look.
  const inspector = studio.getByTestId("preview-scene-editor");
  const words = inspector.getByLabel("Chữ của lớp", { exact: true });
  await words.fill("Giảm *50%*");
  await words.blur();
  await expect(timeline.getByTestId("lane-layers").nth(1)).toHaveText("Chữ: Giảm 50%");
  await chooseOption(page, inspector.getByLabel("Kiểu chữ của lớp"), "Hộp vàng");
  // A new look is a new picture from the api.
  const textPicture = layers.nth(1);
  await expect(inspector.getByTitle("Hộp vàng", { exact: true })).toBeVisible();
  await expect(textPicture).toHaveAttribute("src", /image\.png\?v=/);

  // Delete takes the picked layer, not the scene; Ctrl+Z puts it back.
  await timeline.getByRole("slider", { name: "Đầu phát" }).focus();
  await page.keyboard.press("Delete");
  await expect(timeline.getByTestId("lane-layers")).toHaveCount(1);
  await expect(page.getByTestId("scene")).toHaveCount(5);
  await expect(studio.getByRole("button", { name: "Hoàn tác: xoá lớp (Ctrl+Z)" })).toBeVisible();
  await page.keyboard.press("Control+z");
  await expect(timeline.getByTestId("lane-layers")).toHaveCount(2);

  // Locked, the layers' track takes no new layer.
  await timeline.getByTestId("timeline-tracks").getByRole("button", { name: "Khoá tầng Lớp" }).click();
  await expect(tools.getByRole("button", { name: "Thêm sticker Trái tim" })).toBeDisabled();
});

test("inset photo: only on a backdrop video, the scene's photo full width under the text, placed with it in one window", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau dền trứng gà");
  const file = path.join(os.tmpdir(), `e2e-half-photo-${process.pid}.jpg`);
  execFileSync("ffmpeg", [
    "-v",
    "error",
    "-y",
    "-f",
    "lavfi",
    "-i",
    "testsrc2=size=1600x1200:rate=1",
    "-frames:v",
    "1",
    file,
  ]);
  const card = page.getByTestId("scene").first();
  // A slide video stays as it was: no inset photo.
  await expect(card.getByTestId("half-photo-panel")).toHaveCount(0);
  await page.getByTestId("video-mode").getByText("Video xuyên suốt").click();
  await page.getByRole("button", { name: "Đổi", exact: true }).click();
  await openScene(card);

  // Off: one line; the one place button is there all the same, and there is no inset-only one.
  const panel = card.getByTestId("half-photo-panel");
  const block = panel.getByTestId("inset-block");
  await expect(panel.getByTestId("inset-off")).toHaveText("Đang tắt. Bật để chèn ảnh của cảnh.");
  await expect(panel.getByRole("button", { name: "Chỉnh vị trí chữ & ảnh chèn" })).toBeVisible();
  await expect(panel.getByRole("button", { name: /Chỉnh vị trí ảnh chèn/ })).toHaveCount(0);

  // On, it shows the scene's photo, chosen with the scene's own picture tools; the block has no picture buttons.
  await panel.getByRole("switch", { name: "Ảnh chèn" }).click();
  await card.getByLabel("Tải ảnh/video lên cho cảnh", { exact: true }).setInputFiles(file);
  await expect(block.getByTestId("inset-size")).toHaveText("Cỡ ảnh: 100% (full ngang)");
  await expect(block.getByRole("button", { name: "Full ngang" })).toBeDisabled();
  // A 4:3 photo is not cut: no "Vị trí cắt".
  await expect(block.getByTestId("inset-crop")).toHaveCount(0);
  await expect(block.getByTestId("inset-own-image")).toHaveCount(0);

  // The same layout as a slide video's scene: the 182 px preview, the place button under it, and the picture's tools
  // column beside it, its top level with the preview's.
  const stageBox = await panel.getByTestId("half-photo-stage").boundingBox();
  const toolsBox = await panel.getByTestId("scene-media-tools").boundingBox();
  const placeBox = await panel.getByRole("button", { name: "Chỉnh vị trí chữ & ảnh chèn" }).boundingBox();
  expect(Math.round(stageBox!.width)).toBe(182);
  expect(toolsBox!.x).toBeGreaterThan(stageBox!.x + stageBox!.width);
  expect(Math.abs(toolsBox!.y - stageBox!.y)).toBeLessThan(2);
  expect(placeBox!.y).toBeGreaterThan(stageBox!.y + stageBox!.height);
  expect(placeBox!.width).toBeLessThanOrEqual(stageBox!.width + 1);

  // Full width, 810 of 1920 px tall; where it starts depends on the text above it.
  const photo = panel.getByTestId("half-photo-stage").getByTestId("preview-layer");
  await expect(photo).toBeVisible();
  const place = () =>
    photo.evaluate((element) =>
      [element.style.left, element.style.width, element.style.height].map(
        (value) => Math.round(parseFloat(value) * 10) / 10,
      ),
    );
  await expect.poll(place).toEqual([0, 100, 42.2]);
  const down = () => photo.evaluate((element) => Math.round(parseFloat(element.style.top) * 10) / 10);
  const underTheText = await down();
  expect(underTheText).toBeGreaterThan(15);

  // The window opens on the text; pressing the dimmed inset picks it, then arrow keys move it.
  await panel.getByRole("button", { name: "Chỉnh vị trí chữ & ảnh chèn" }).click();
  let dialog = page.getByRole("dialog", { name: "Vị trí chữ & ảnh chèn" });
  await expect(dialog.getByRole("slider", { name: "Hộp chữ" })).toBeVisible();
  await expect(dialog.getByTestId("place-inset")).toHaveCSS("opacity", "0.55");
  // hover() waits for the window's opening animation to end, so the boxes below are where they stay.
  await dialog.getByTestId("place-inset").hover();
  await dialog.getByTestId("place-inset").click();
  let inset = dialog.getByRole("slider", { name: "Ảnh chèn" });
  const home = Number(await inset.getAttribute("aria-valuenow"));
  await expect(dialog.getByTestId("place-text")).toHaveCSS("opacity", "0.55");
  await inset.focus();
  await page.keyboard.press("ArrowUp");
  await expect(inset).toHaveAttribute("aria-valuenow", String(home - 10));
  // ✕ drops what was not saved.
  await dialog.getByRole("button", { name: "Đóng", exact: true }).click();
  await panel.getByRole("button", { name: "Chỉnh vị trí chữ & ảnh chèn" }).click();
  dialog = page.getByRole("dialog", { name: "Vị trí chữ & ảnh chèn" });
  // Dragged straight from the text's tab up past the frame's top and sideways: the inset is picked, stays centred
  // across, stops flush with the top edge and is from then on placed by hand.
  const resting = dialog.getByTestId("place-inset");
  // Measure and drag only once the zoom-in has finished (settledBox), or the
  // pointer can land on the text instead of the inset and the inset is never picked.
  const from = (await settledBox(page, resting))!;
  const frame = (await dialog.getByTestId("place-frame").boundingBox())!;
  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
  await page.mouse.down();
  await page.mouse.move(from.x + from.width / 2 + 40, frame.y + 2, { steps: 8 });
  await page.mouse.up();
  inset = dialog.getByRole("slider", { name: "Ảnh chèn" });
  await expect(inset).toHaveAttribute("aria-valuenow", "0");
  // The window stays open after the drag.
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button", { name: "Lưu" }).click();
  await expect(dialog).toHaveCount(0);
  await expect.poll(down).toBe(0);
  await expect(block.getByLabel("Mép trên của ảnh chèn")).toHaveValue("0");

  // Turned off and on again in the card, it comes back where it was.
  await panel.getByRole("switch", { name: "Ảnh chèn" }).click();
  await expect(photo).toHaveCount(0);
  await panel.getByRole("switch", { name: "Ảnh chèn" }).click();
  await expect(photo).toBeVisible();
  await expect.poll(down).toBe(0);

  // "Vị trí gốc": under the text again, with the margin to change.
  await block.getByRole("button", { name: "Vị trí gốc" }).click();
  await expect.poll(down).toBe(underTheText);
  await expect(block.getByLabel("Lề trên/dưới của ảnh chèn")).toHaveValue("86");

  // The last scene's lies across the frame too.
  const last = page.getByTestId("scene").last();
  await openScene(last);
  const lastPanel = last.getByTestId("half-photo-panel");
  await lastPanel.getByRole("switch", { name: "Ảnh chèn" }).click();
  await expect(lastPanel.getByTestId("inset-size")).toHaveText("Cỡ ảnh: 100% (full ngang)");
});

test("studio sounds: a sound effect added at the playhead, heard, made louder and undone", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const studio = page.getByRole("dialog", { name: "Xem trước video" });
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const timeline = studio.getByTestId("preview-timeline");
  await expect(timeline.getByTestId("timeline-tracks")).toContainText("Âm");

  // Each sound is made by the api with the render's own FFmpeg filters, to hear before adding it.
  const heard = await page.request.get("/api/sounds/library/ding.mp3");
  expect(heard.status()).toBe(200);
  expect(heard.headers()["content-type"]).toBe("audio/mpeg");

  await timeline.getByRole("button", { name: "Xem Cảnh 2" }).click();
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  await studio.getByRole("tab", { name: "Âm thanh" }).click();
  await studio.getByTestId("sound-tools").getByRole("button", { name: "Thêm âm Ting" }).click();
  await expect(timeline.getByTestId("lane-sounds")).toHaveCount(1);
  await expect(timeline.getByTestId("lane-sounds")).toHaveText("Ting");

  // "Âm thanh (1)" in "Chỉnh cảnh 2": its level.
  const inspector = studio.getByTestId("preview-scene-editor");
  await expect(inspector).toContainText("Âm thanh (1)");
  const row = inspector.getByTestId("sound-row");
  await row.getByText("To", { exact: true }).click();
  await expect(row.getByRole("radio", { name: "To" })).toBeChecked();

  // "Hoàn tác" twice: back to "Vừa", then the sound is gone.
  await timeline.getByRole("slider", { name: "Đầu phát" }).focus();
  await page.keyboard.press("Control+z");
  await expect(row.getByRole("radio", { name: "Vừa" })).toBeChecked();
  await expect(studio.getByRole("button", { name: "Hoàn tác: thêm âm (Ctrl+Z)" })).toBeVisible();
  await page.keyboard.press("Control+z");
  await expect(timeline.getByTestId("lane-sounds")).toHaveCount(0);
});

test("studio notes: a comment at the playhead, sent to the AI, which fixes the scene and answers", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const studio = page.getByRole("dialog", { name: "Xem trước video" });
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const timeline = studio.getByTestId("preview-timeline");
  await timeline.getByRole("button", { name: "Xem Cảnh 2" }).click();
  await studio.getByRole("button", { name: "Tạm dừng" }).click();

  // Typed under the timeline, kept at the playhead's second, shown as a dot on the ruler.
  const box = studio.getByLabel("Góp ý tại đầu phát");
  await box.fill("Chữ cảnh này dài quá, thêm dòng giảm giá");
  await box.press("Enter");
  await expect(box).toHaveValue("");
  await expect(timeline.getByTestId("note-mark")).toHaveCount(1);
  await studio.getByRole("tab", { name: "Góp ý" }).click();
  const tools = studio.getByTestId("note-tools");
  await expect(tools.getByTestId("note")).toContainText("Chưa gửi");

  // "Nhờ AI sửa" asks first (it costs an AI call), then the job changes Cảnh 2 and answers the note.
  await tools.getByRole("button", { name: "Nhờ AI sửa (1 góp ý)" }).click();
  await page.getByRole("button", { name: "Gửi", exact: true }).click();
  await expect(tools.getByTestId("note")).toContainText("Đã sửa", { timeout: 60_000 });
  await expect(tools.getByTestId("note-reply")).toHaveText("↳ Đã sửa theo góp ý 1.");
  await expect(timeline.getByTestId("lane-text").nth(2)).toHaveText("Đã sửa theo góp ý");
  await expect(timeline.getByTestId("lane-layers")).toHaveCount(1);
  await expect(page.getByTestId("scene").nth(1).getByLabel("Chữ trên màn hình")).toHaveValue("Đã sửa\n*theo góp ý*");
});

test("knowledge topics: a group's own template dresses its new videos, over its maker's", async ({ page }) => {
  await loginAsSeed(page);
  await page.goto("/knowledge");
  await page.getByLabel("Tên nhóm chủ đề mới").fill("Mẫu riêng");
  await page.getByRole("button", { name: "Thêm nhóm" }).click();
  const group = page.locator('[data-topic="Mẫu riêng"]');
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  const card = group.locator(".ant-card").filter({ hasText: "Mẫu dựng của nhóm" });
  await expect(card.getByRole("button", { name: "Lưu mẫu dựng" })).toBeDisabled();
  await chooseOption(page, card.getByLabel("Mẫu cho video mới của nhóm"), "Gợi ý của app");
  await card.getByRole("button", { name: "Lưu mẫu dựng" }).click();
  await expect(page.getByText("Đã lưu mẫu dựng của nhóm")).toBeVisible();

  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const topic = knowledge.topics.find((item: { name: string }) => item.name === "Mẫu riêng");
  expect(topic.edit_template_default).toBe("app");
  // The api's CSRF guard wants the web's Origin, which the browser sends on its own.
  const made = await page.request.post("/api/videos", {
    data: { topic: "rau mầm", knowledge_topic_id: topic.id, mode: "manual", script: "Một\n\nHai" },
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(made.ok()).toBe(true);
  const video = await made.json();
  expect(video.scenes.map((scene: { transition: string | null }) => scene.transition)).toEqual(["zoom", "slide"]);
  expect(video.edit_template).toEqual({ id: "app", name: "Gợi ý của app", source: "group" });
});

test("auto edit: the app's template on a video, undone, saved as a template and put on my new videos", async ({
  page,
}) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const studio = page.getByRole("dialog", { name: "Xem trước video" });
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const timeline = studio.getByTestId("preview-timeline");

  // "Gợi ý của app": a sound on every scene; its closing line stays off, as the script's last scene is its own call
  // to action. Ctrl+Z takes it all back.
  await studio.getByRole("tab", { name: "Tự dựng" }).click();
  const panel = studio.getByTestId("auto-edit");
  await panel.getByRole("button", { name: "Áp mẫu Gợi ý của app" }).click();
  await expect(timeline.getByTestId("lane-sounds")).toHaveCount(6);
  await expect(timeline.getByTestId("lane-layers")).toHaveCount(0);

  // Its look, saved as the team's own template.
  await panel.getByLabel("Tên mẫu mới").fill("Vườn nhà");
  await panel.getByRole("button", { name: "Lưu" }).click();
  await expect(panel.getByTestId("template")).toHaveCount(2);
  await expect(panel.getByTestId("template").nth(1)).toContainText("Âm mỗi cảnh: Vút");

  await expect(studio.getByRole("button", { name: "Hoàn tác: áp mẫu Gợi ý của app (Ctrl+Z)" })).toBeVisible();
  await timeline.getByRole("slider", { name: "Đầu phát" }).focus();
  await page.keyboard.press("Control+z");
  await expect(timeline.getByTestId("lane-sounds")).toHaveCount(0);
  await expect(timeline.getByTestId("lane-layers")).toHaveCount(0);
  await page.keyboard.press("Escape");

  // Cài đặt › Mẫu dựng: "Vườn nhà" for every new video, put on as soon as its script is written.
  await page.goto("/settings/templates");
  await expect(page.getByTestId("template-card")).toHaveCount(2);
  await chooseOption(page, page.getByLabel("Mẫu cho video mới"), "Vườn nhà");
  await expect(page.getByTestId("template-card").nth(1)).toContainText("Video mới của tôi tự áp");
  // Its maker renames and deletes it; before deleting, they are told who puts it on their new videos.
  await page.getByRole("button", { name: "Xoá Vườn nhà" }).click();
  await expect(page.getByTestId("template-delete-usage")).toHaveText(
    "1 người đang chọn làm mẫu cho video mới. Xoá thì video mới của họ không còn tự áp mẫu này; video đã có giữ nguyên.",
  );
  await page.getByRole("tooltip").getByRole("button", { name: "Huỷ" }).click();
  await newVideoWithScript(page, "cải mầm cho người mới");
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  await expect(
    page.getByRole("dialog", { name: "Xem trước video" }).getByTestId("preview-timeline").getByTestId("lane-sounds"),
  ).toHaveCount(6);
});

test("AI suggested effects: chosen when making the video, the script comes with each scene's effects", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.goto("/videos");
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("rau mầm trồng tại nhà");
  await dialog.getByRole("checkbox", { name: "AI gợi ý hiệu ứng" }).check();
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  await uploadPhotos(page);

  // The (fake) AI gave every scene a transition, the first a "Ting" and the second a line of text.
  await page.getByTestId("render-bar").getByRole("button", { name: "Xem trước" }).click();
  const studio = page.getByRole("dialog", { name: "Xem trước video" });
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  const timeline = studio.getByTestId("preview-timeline");
  await expect(timeline.getByTestId("lane-sounds")).toHaveText(["Ting"]);
  await expect(timeline.getByTestId("lane-layers")).toHaveText(["Chữ: Dễ trồng"]);
  await timeline.getByRole("button", { name: "Xem Cảnh 1" }).click();
  await studio.getByRole("button", { name: "Tạm dừng" }).click();
  await expect(studio.getByTestId("scene-effects")).toContainText("Mở vòng tròn");
});

/** A rendered video with its Page connected, open on its own page. */
async function renderedVideo(page: Page) {
  await loginAsSeed(page);
  await connectFacebook(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  await page.getByRole("dialog", { name: "Tạo video" }).getByLabel("Chủ đề", { exact: true }).fill("xương khớp");
  await page.getByRole("dialog", { name: "Tạo video" }).getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page.getByTestId("scene")).toHaveCount(5, { timeout: 90_000 });
  await jobFinished(page);
  await uploadPhotos(page);
  await page.getByTestId("render-bar").getByRole("button", { name: "Render" }).click();
  await expect(page.getByTestId("video-status")).toHaveText("Chờ duyệt", { timeout: 120_000 });
  await approveReview(page);
}

async function openPublish(page: Page) {
  await openPublishDrawer(page);
}

/** A `datetime-local` value some hours from now: "Giờ đăng" is read as Vietnam time, not the browser's. */
function vietnamTimeIn(hours: number) {
  return new Date(Date.now() + (hours + 7) * 3600 * 1000).toISOString().slice(0, 16);
}

async function confirmPost(page: Page) {
  await page.getByRole("dialog", { name: "Đăng bài" }).getByRole("button", { name: "Đăng", exact: true }).click();
}

test("Đăng bài: a Facebook video's MP4 goes to TikTok and YouTube Shorts from one drawer", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  await openPublish(page);
  const drawer = page.getByRole("dialog", { name: "Đăng bài" });
  // A Facebook video opens on Facebook; every platform is a tab of the same drawer.
  await expect(drawer.getByRole("tab", { name: "Facebook" })).toHaveAttribute("aria-selected", "true");
  await expect(drawer.getByLabel("Fanpage")).toBeVisible();

  // TikTok takes the Facebook video's own MP4; its Shopee products do not go in TikTok's cart.
  await drawer.getByRole("tab", { name: "TikTok" }).click();
  await expect(drawer.getByTestId("tiktok-from-facebook")).toContainText("Tạo bản TikTok");
  // Sending needs a connected TikTok account (none here); the form says where to connect one.
  await expect(drawer.getByTestId("tiktok-publish")).toContainText("Chưa có tài khoản TikTok nào đã kết nối");

  // YouTube Shorts is posted by hand and recorded with its link; the drawer has no "Đăng" button for it.
  await drawer.getByRole("tab", { name: "YouTube Shorts" }).click();
  await expect(drawer.getByRole("button", { name: "Đăng", exact: true })).toHaveCount(0);
  const youtube = drawer.getByTestId("manual-post-youtube");
  await youtube.getByLabel("Link bài YouTube Shorts").fill("https://evil.vn/shorts/AbCdEf12345");
  await youtube.getByRole("button", { name: "Ghi bài đã đăng" }).click();
  await expect(page.getByText("Link YouTube phải có dạng")).toBeVisible();
  await youtube.getByLabel("Link bài YouTube Shorts").fill("https://youtube.com/shorts/AbCdEf12345");
  await youtube.getByRole("button", { name: "Ghi bài đã đăng" }).click();
  await expect(youtube.getByTestId("manual-post")).toHaveCount(1);
  await expect(drawer.getByRole("tab", { name: "YouTube Shorts (1)" })).toBeVisible();
  await page.keyboard.press("Escape");

  // The video's posts on every platform are listed together, and its card says where else it is out.
  await expect(page.getByTestId("platform-row-youtube")).toContainText("YouTube Shorts");

  // A Content ID claim found in YouTube Studio is noted by hand: the YouTube row shows "Bị chặn" until it is cleared.
  const claim = page.getByTestId("youtube-claim");
  await claim.getByRole("button", { name: "Ghi claim YouTube" }).click();
  const noting = page.getByRole("dialog", { name: "Ghi claim YouTube" });
  await noting.getByLabel("Ghi chú claim").fill("Nhạc nền, HAAWK Publishing, chặn toàn cầu 26/11");
  await noting.getByRole("button", { name: "Ghi claim" }).click();
  await expect(page.getByTestId("youtube-blocked")).toBeVisible();
  await expect(claim).toContainText("HAAWK Publishing");
  await claim.getByRole("button", { name: "Đã xử lý claim" }).click();
  await page.getByRole("button", { name: "Đã xử lý", exact: true }).click();
  await expect(page.getByTestId("youtube-blocked")).toHaveCount(0);
  await expect(claim.getByRole("button", { name: "Ghi claim YouTube" })).toBeVisible();

  await page.getByRole("menuitem", { name: "Video" }).click();
  const platforms = page.getByTestId("video-card").first().getByTestId("posted-platforms");
  await expect(platforms.locator('[data-platform="youtube"]')).toHaveAttribute("data-posted", "true");
  // The icon opens that post: the link the member recorded.
  await expect(platforms.getByRole("link", { name: "Mở bài trên YouTube" })).toHaveAttribute("href", /^https:\/\//);
  // Only the platforms it is out on are shown.
  await expect(platforms.locator('[data-platform="instagram"]')).toHaveCount(0);
});

test("a video opens with its Page's TikTok account already chosen", async ({ page }) => {
  test.setTimeout(300_000);
  await loginAsSeed(page);
  // TikTok's consent page, answered as TikTok does once the member allows the app (see affiliate.spec.ts).
  await page.route("https://www.tiktok.com/**", (route) => {
    const asked = new URL(route.request().url());
    if (asked.pathname !== "/v2/auth/authorize/") {
      return route.abort();
    }
    const back = `/api/tiktok/oauth/callback?code=fake-tiktok-code&state=${asked.searchParams.get("state")}`;
    return route.fulfill({ status: 302, headers: { location: `http://localhost:3100${back}` } });
  });
  await page.goto("/settings/affiliate-accounts");
  await page.getByRole("button", { name: "Thêm kết nối" }).click();
  await page.getByRole("menuitem", { name: "Kết nối TikTok" }).click();
  await expect(page.getByText("Đã kết nối tài khoản TikTok")).toBeVisible();

  await connectFacebook(page);
  // The Page posts the "Sức khỏe" group, the group the new video will belong to.
  await page.getByRole("menuitem", { name: "Quản lý kênh" }).click();
  await page.getByRole("link", { name: "Trang Dưỡng Sinh" }).click();
  await page.getByRole("tab", { name: "Lịch đăng" }).click();
  const queue = page.getByRole("tabpanel", { name: "Lịch đăng" }).getByTestId("page-queue");
  await chooseOption(page, queue.getByLabel("Nhóm chủ đề của Trang Dưỡng Sinh"), "Sức khỏe");
  await expect(queue).toContainText("Theo giờ đăng của nhóm chủ đề (giờ Việt Nam).");
  // The Page's TikTok account, picked once on its card.
  await page.getByRole("menuitem", { name: "Quản lý kênh" }).click();
  const owner = page.getByTestId("fanpage-card").getByTestId("fanpage-owner");
  await expect(owner).toContainText("Thuộc: bạn");
  await page.getByRole("button", { name: "Cài đặt Trang Dưỡng Sinh" }).click();
  const settings = page.getByRole("dialog", { name: /Tài khoản và chủ Page/ });
  await chooseOption(
    page,
    settings.getByLabel("Tài khoản TikTok của Trang Dưỡng Sinh"),
    "TikTok: An Lành SK (@anlanhsk)",
  );
  await expect(owner).toContainText("TikTok: An Lành SK");
  await page.keyboard.press("Escape");

  await renderedVideo(page);
  await openPublish(page);
  const drawer = page.getByRole("dialog", { name: "Đăng bài" });
  await drawer.getByRole("tab", { name: "TikTok" }).click();
  // The Page's account is already chosen: no tap on the account picker.
  await expect(
    drawer.locator(".ant-select").filter({ has: page.getByLabel("Tài khoản TikTok đã kết nối") }),
  ).toContainText("An Lành SK (@anlanhsk)");
});

test("Đăng bài: the status card picks the platforms, posts, and a note says how it went", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  const card = page.getByTestId("ready-card");
  // Rendered, not out: the MP4 with its facts and a row per platform, Facebook picked for a Facebook video.
  await expect(card).toHaveAttribute("data-state", "ready");
  await expect(card.getByTestId("publish-status")).toHaveText("Sẵn sàng đăng");
  await expect(card).toContainText("Video đã render xong");
  await expect(card.getByTestId("render-time")).toContainText(/^MP4 · [\d,]+ giây · 1080×1920/);
  await expect(card.getByRole("checkbox", { name: "Facebook" })).toBeChecked();
  await expect(card.getByRole("checkbox", { name: "TikTok" })).not.toBeChecked();
  // Every platform is a checkbox (YouTube Shorts uploaded private, Instagram through the Page).
  await expect(card.getByRole("checkbox", { name: "YouTube Shorts" })).not.toBeChecked();
  await expect(card.getByRole("checkbox", { name: "Instagram" })).not.toBeChecked();
  // Only the badge and the name show: TikTok's "Nháp vào hộp thư" is its tooltip and its checkbox's description.
  await expect(card.getByRole("checkbox", { name: "TikTok" })).toHaveAccessibleDescription("Nháp vào hộp thư");
  await expect(card.getByText("Nháp vào hộp thư")).toBeHidden();
  // The posting drawer has no button on the card itself; it is "Tùy chọn đăng khác" just under the card.
  await expect(card.getByRole("button", { name: "Tùy chọn khác" })).toHaveCount(0);
  // The MP4 takes 2 parts of the card's width, its facts 3, at 9:16.
  const thumb = await card.locator(".publish-card__thumb").boundingBox();
  const body = await card.locator(".publish-card__body").boundingBox();
  expect(thumb!.width / (body!.width - 16)).toBeCloseTo(0.4, 1);
  expect(thumb!.height / thumb!.width).toBeCloseTo(16 / 9, 1);
  // With "Hẹn giờ" TikTok stays picked: its draft goes at once, Facebook at the time.
  await card.getByTestId("platform-option-tiktok").click();
  await expect(card.getByTestId("post-to-platforms")).toHaveText("Đăng lên 2 nền tảng");
  await card.getByRole("radio", { name: "Hẹn giờ" }).check();
  await expect(card.getByRole("checkbox", { name: "TikTok" })).toBeEnabled();
  await expect(card.getByTestId("post-to-platforms")).toHaveText("Hẹn đăng lên 2 nền tảng");
  await card.getByRole("radio", { name: "Đăng ngay" }).check();
  await card.getByTestId("platform-option-tiktok").click();
  await expect(card.getByTestId("post-to-platforms")).toHaveText("Đăng lên 1 nền tảng");

  // A red QC check asks first (the e2e MP4s have silent narration).
  await card.getByTestId("post-to-platforms").click();
  const ask = page.locator(".ant-modal-confirm").filter({ hasText: "MP4 chưa đạt kiểm tra chất lượng" });
  await ask.getByRole("button", { name: "Vẫn đăng" }).click();

  // The note at the top right says where it went; the card turns to "Đã đăng" with a green row per platform.
  const toast = page.getByTestId("post-toast");
  await expect(toast).toContainText("Đã đăng lên Facebook", { timeout: 30_000 });
  await expect(toast.getByTestId("post-toast-error")).toHaveCount(0);
  // Fixed 16 px from the window's top right, 380 px wide; "Xem chi tiết →" goes to the status card.
  await expect(toast).toHaveAttribute("role", "status");
  const note = await toast.boundingBox();
  const width = page.viewportSize()!.width;
  expect(note!.y).toBeCloseTo(16, 0);
  expect(note!.x + note!.width).toBeCloseTo(width - 16, 0);
  expect(note!.width).toBeCloseTo(Math.min(380, width - 32), 0);
  await toast.getByRole("button", { name: "Xem chi tiết →" }).click();
  await expect(card).toBeInViewport();
  await toast.getByRole("button", { name: "Đóng", exact: true }).click();
  await expect(toast).toHaveCount(0);
  // "● Đã đăng · dd/mm, hh:mm", the rows of the platforms tried, and "+ Đăng thêm" for another.
  await expect(card).toHaveAttribute("data-state", "published");
  await expect(card.getByTestId("publish-status")).toHaveText(/^Đã đăng\s*· \d{2}\/\d{2}, \d{2}:\d{2}$/);
  await expect(card).toContainText("Đã đăng lên 1/1 nền tảng");
  await expect(card.getByRole("button", { name: "+ Đăng thêm" })).toBeVisible();
  await expect(page.getByTestId("platform-row-facebook")).toHaveAttribute("data-status", "published");
  await expect(page.getByTestId("platform-row-facebook")).toContainText(/✓ \d{2}:\d{2}/);
  // "Kiểm tra", "Sửa link reel" and "Xóa" stay inside the row in the 440 px side panel: they wrap to a second line
  // instead of running out of the card (cut off at the right before).
  const row = (await page.getByTestId("platform-row-facebook").boundingBox())!;
  for (const name of ["Kiểm tra", "Sửa link reel", "Xóa"]) {
    const button = (await page.getByTestId("platform-row-facebook").getByRole("button", { name }).boundingBox())!;
    expect(button.x + button.width, name).toBeLessThanOrEqual(row.x + row.width);
  }
  // The progress line's "Đăng" step counts the platforms, in green.
  await expect(page.getByTestId("progress-post")).toHaveAttribute("data-state", "posted");
  await expect(page.getByTestId("progress-post")).toContainText(/1\/1 nền tảng · \d{2}:\d{2}/);
});

test("Đăng bài: Instagram goes through the Page's linked account, at a time or now", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  const card = () => page.getByTestId("ready-card");
  await card().getByTestId("platform-option-facebook").click();
  await card().getByTestId("platform-option-instagram").click();
  // The Page's account is read by the worker's check of the Page; the pick stays across a reload.
  await expect(async () => {
    await page.reload();
    await expect(card().getByTestId("instagram-account")).toHaveText("Instagram: @duongsinh.ig", { timeout: 3_000 });
  }).toPass({ timeout: 60_000 });
  const confirmQc = async () => {
    const ask = page.locator(".ant-modal-confirm").filter({ hasText: "MP4 chưa đạt kiểm tra chất lượng" });
    await ask.getByRole("button", { name: "Vẫn đăng" }).click();
  };

  // At a time, like Facebook: the row says when, and "Hủy hẹn" takes it back before anything reaches Instagram.
  await card().getByRole("radio", { name: "Hẹn giờ" }).check();
  const inTwoHours = new Date(Date.now() + (2 + 7) * 3_600_000).toISOString().slice(0, 16);
  await card().getByLabel("Giờ hẹn đăng").fill(inTwoHours);
  await expect(card().getByTestId("post-to-platforms")).toHaveText("Hẹn đăng lên 1 nền tảng");
  await card().getByTestId("post-to-platforms").click();
  await confirmQc();
  await expect(page.getByTestId("post-toast")).toContainText("Đã hẹn giờ trên Instagram", { timeout: 30_000 });
  const row = page.getByTestId("platform-row-instagram");
  await expect(row).toContainText("Hẹn đăng lúc");
  await expect(card()).toHaveAttribute("data-state", "scheduled");
  // The time is a line of its own under the platform's badge, not pushed to the row's right end.
  await expect(async () => {
    const badge = (await row.locator(".platform-badge").boundingBox())!;
    const status = (await row.locator(".post-row__status").boundingBox())!;
    expect(Math.abs(status.x - badge.x)).toBeLessThan(1);
    expect(status.y).toBeGreaterThanOrEqual(badge.y + badge.height);
  }).toPass({ timeout: 15_000 });
  await row.getByRole("button", { name: "Hủy hẹn" }).click();
  await page.locator(".ant-popconfirm").getByRole("button", { name: "Hủy hẹn" }).click();
  await expect(row).toHaveCount(0);

  // Now: the worker posts it and the row links to the Reel.
  await card().getByRole("radio", { name: "Đăng ngay" }).check();
  await card().getByTestId("post-to-platforms").click();
  await confirmQc();
  await expect(page.getByTestId("post-toast")).toContainText("Đã đăng lên Instagram", { timeout: 60_000 });
  await expect(row).toHaveClass(/post-row--ok/);
  await expect(row.getByRole("link", { name: "Xem bài trên Instagram (mở tab mới)" })).toHaveAttribute(
    "href",
    /^https:\/\/www\.instagram\.com\/reel\//,
  );
});

test("the side panel: three tabs at its top, the blocks in order on each, the Logo block in two rows", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await renderedVideo(page);
  const panel = page.locator("[data-side-panel]");
  // 60% for the scenes, 40% for the panel.
  const scenes = await page.getByTestId("editor-column").boundingBox();
  const side = await panel.boundingBox();
  expect(side!.width / (scenes!.width + side!.width)).toBeGreaterThan(0.36);
  expect(side!.width / (scenes!.width + side!.width)).toBeLessThan(0.44);
  // Three tabs, in this order.
  await expect(panel.getByRole("tab")).toHaveText(["Đăng bài", "Bình luận & Sản phẩm", "Thiết lập"]);
  // Đăng bài: status, caption, hashtags, in that order; no comments, no products, no music, no AI review.
  const blockOrder = (selector: string) =>
    panel
      .locator(selector)
      .evaluateAll((elements) =>
        elements.map((element) => element.getAttribute("data-post-block") ?? element.getAttribute("data-testid")),
      );
  const blocks = '[data-testid="ready-card"], [data-post-block], [data-testid="hashtag-block"]';
  expect(await blockOrder(`[data-testid="publish-tab"] :is(${blocks})`)).toEqual([
    "ready-card",
    "caption",
    "hashtag-block",
  ]);
  await expect(panel.getByText("Rà soát an toàn của AI")).toHaveCount(0);
  // Bình luận & Sản phẩm: the comments, then the products; an orange dot on its name while no product is attached.
  expect(await blockOrder(`[data-testid="engage-blocks"] :is(${blocks})`)).toEqual(["comments", "products"]);
  const engage = panel.getByRole("tab", { name: "Bình luận & Sản phẩm", exact: true });
  await expect(engage.locator(".ant-badge-dot")).toBeVisible();
  // The progress line's "Affiliate" opens that tab on the products.
  await page.getByTestId("progress-affiliate").click();
  await expect(engage).toHaveAttribute("aria-selected", "true");
  await expect(panel.locator('[data-post-block="products"]')).toBeInViewport();
  // A comment typed there stays when the member goes to another tab and back, and is saved.
  const pinned = panel.getByLabel("Dòng khảo sát");
  await pinned.fill("Ghim thử khi đổi tab");
  await sideTab(page, "Đăng bài");
  await sideTab(page, "Bình luận & Sản phẩm");
  await expect(pinned).toHaveValue("Ghim thử khi đổi tab");
  const id = page.url().split("/videos/")[1];
  await expect
    .poll(async () => (await (await page.request.get(`/api/videos/${id}`)).json()).pinned_survey)
    .toBe("Ghim thử khi đổi tab");
  await sideTab(page, "Đăng bài");
  // The panel scrolls on its own; its tabs stay in view at its top.
  await panel.evaluate((element) => element.scrollTo(0, element.scrollHeight));
  await expect(panel.getByRole("tab", { name: "Thiết lập", exact: true })).toBeInViewport();

  // Thiết lập: the Logo block is two rows, with no preview frame; its switch and channel stay.
  await openSetup(page);
  const logo = page.getByTestId("logo-settings");
  await expect(logo.getByRole("switch", { name: "Gắn logo vào video" })).toBeVisible();
  await expect(logo.getByLabel("Kênh của video")).toBeVisible();
  await expect(logo.getByRole("link", { name: /Quản lý kênh/ })).toBeVisible();
  await expect(page.getByTestId("logo-frame")).toHaveCount(0);
  expect((await logo.boundingBox())!.height).toBeLessThan(110);
});

test("a posted video appears in Bài đăng and its calendar", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  await openPublish(page);
  await confirmPost(page);
  await expect(page.getByTestId("platform-row-facebook")).toHaveAttribute("data-status", "published", {
    timeout: 30_000,
  });

  await page.getByRole("menuitem", { name: "Bài đăng" }).click();
  await expect(page).toHaveURL(/\/posts$/);
  // A row per rendered video and a cell per platform: Facebook says it is out (sent by the app), TikTok and YouTube
  // offer the MP4 and a link to paste.
  const groups = page.getByTestId("post-group");
  await expect(groups).toHaveCount(1);
  await expect(groups.locator("img")).toHaveAttribute("src", /\/thumbnail\.jpg/);
  await expect(groups.getByTestId("cell-facebook")).toContainText("API");
  await expect(groups.getByTestId("cell-tiktok").getByRole("button", { name: "Tải MP4" })).toBeVisible();
  await expect(groups.getByTestId("cell-youtube").getByRole("button", { name: "Dán link" })).toBeVisible();
  // Opening the row lists each post with its own actions, and the platforms it is not on yet.
  await groups.locator(".ant-table-row-expand-icon").click();
  const posts = page.getByTestId("post-rows");
  await expect(posts.getByRole("link", { name: "Xem Reel" })).toBeVisible();
  await expect(posts.getByText("Chưa đăng", { exact: true })).toHaveCount(2);
  // On a phone the table scrolls inside its card instead of being cut off.
  await expect(posts.locator(".ant-table-content").first()).toHaveCSS("overflow-x", "auto");
  // Every post has the same action buttons; those that do not apply are greyed out.
  await expect(posts.getByRole("button", { name: "Thử lại" })).toBeDisabled();
  await expect(posts.getByRole("button", { name: "Kiểm tra" })).toBeEnabled();
  // Numbers come from the worker, which reads a reel as soon as it is live; "Cập nhật view" asks again.
  await expect(posts.getByTestId("post-views")).toHaveText("1.200", { timeout: 30_000 });
  await posts.getByRole("button", { name: "Cập nhật view" }).click();
  await expect(posts.getByTestId("post-views")).toHaveText("1.200", { timeout: 30_000 });
  await expect(groups.getByTestId("cell-facebook")).toContainText("1.200 view", { timeout: 30_000 });
  // The reading asked for is done: until then the button under the mouse is "Đang đo view", disabled, and its tooltip
  // can stay open over the one hovered next.
  await expect(posts.getByRole("button", { name: "Cập nhật view" })).toBeEnabled({ timeout: 30_000 });
  // The views stay on one line: the details sit in a tooltip.
  await expect(posts.getByText("3 share, 5 bình luận, 40 cảm xúc")).toHaveCount(0);
  await posts.getByTestId("post-views").hover();
  const viewsTip = page.getByRole("tooltip").filter({ hasText: "3 share, 5 bình luận, 40 cảm xúc" });
  await expect(viewsTip).toBeVisible();
  await expect(viewsTip).toContainText("Xem TB 8,4 giây");
  // "Phân tích": every number, and the retention curve split by the posted MP4's scenes.
  await posts.getByRole("button", { name: "Phân tích bài đăng" }).click();
  const insights = page.getByTestId("post-insights");
  await expect(insights.getByTestId("insight-avg-watch")).toContainText("8,4 giây");
  await expect(insights.getByTestId("retention-chart")).toBeVisible();
  await expect(insights.getByTestId("scene-drop-off").getByRole("row")).toHaveCount(7); // header, title, 5 scenes
  await page.getByRole("dialog", { name: "Phân tích bài đăng" }).getByRole("button", { name: "Đóng" }).click(); // antd's vi_VN label for the X
  // No weekly KPIs and no "Sẵn sàng đăng" or "Nhân bản" blocks on this page any more.
  await expect(page.getByTestId("kpi-card")).toHaveCount(0);
  await chooseOption(page, page.getByLabel("Sắp xếp"), "Tổng view");
  await expect(groups).toHaveCount(1);
  // The tabs count videos: one out on Facebook is not unposted, scheduled or failed.
  const tabs = page.getByLabel("Lọc theo trạng thái");
  await expect(tabs.getByText("Đã đăng (1)")).toBeVisible();
  await expect(tabs.getByText("Chưa đăng (0)")).toBeVisible();
  await expect(tabs.getByText("Thất bại (0)")).toBeVisible();
  await tabs.getByText("Đã hẹn lịch (0)").click();
  await expect(groups).toHaveCount(0);
  await expect(page.getByText("Không có video nào khớp")).toBeVisible();
  await tabs.getByText("Tất cả (1)").click();
  await expect(groups).toHaveCount(1);
  // "Chưa có trên: TikTok" keeps it, "Chưa có trên: Facebook" does not.
  await chooseOption(page, page.getByLabel("Chưa có trên", { exact: true }), "Chưa có trên TikTok");
  await expect(groups).toHaveCount(1);
  await chooseOption(page, page.getByLabel("Chưa có trên", { exact: true }), "Chưa có trên Facebook");
  await expect(groups).toHaveCount(0);
  await expect(page).toHaveURL(/[?&]missing=facebook/);
  await page.goto("/posts?sort=views");
  await expect(groups).toHaveCount(1);
  // The search keeps videos whose title has the words.
  await page.getByLabel("Tìm theo tiêu đề").fill("không có tiêu đề này");
  await expect(groups).toHaveCount(0);
  await page.getByLabel("Tìm theo tiêu đề").fill("");
  await expect(groups).toHaveCount(1);

  // "Lịch" is a view of the same page; the sort chosen above stays in the address beside it.
  await page.getByLabel("Kiểu hiển thị").getByText("Lịch", { exact: true }).click();
  await expect(page).toHaveURL(/\/posts\?sort=views&view=calendar$/);
  await expect(page.getByRole("columnheader", { name: "T2" })).toBeVisible();
  // Choosing a day opens its posts in a drawer, each with a link to its video.
  // The week view is the default on a wide screen: a reel's cover sits in its hour.
  await page.getByTestId("week-post").first().click();
  const drawer = page.getByRole("dialog", { name: /^Bài đăng ngày / });
  await expect(drawer.getByTestId("calendar-drawer-post")).toHaveCount(1);
  await drawer.getByRole("link", { name: "Mở video" }).click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);

  // A phone shows the compact month with a dot; tapping the day opens its posts the same way.
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/calendar"); // an old link lands on the calendar view
  await expect(page).toHaveURL(/\/posts\?view=calendar$/);
  await expect(page.locator(".ant-picker-cell-today [data-testid='calendar-dot']")).toBeVisible();
  await page.locator(".ant-picker-cell-today").click();
  await page
    .getByRole("dialog", { name: /^Bài đăng ngày / })
    .getByRole("link", { name: "Mở video" })
    .click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
});

test("a posted video is a row of its Page's Nội dung tab, with columns to choose and a CSV file", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  await openPublish(page);
  await confirmPost(page);
  await expect(page.getByTestId("platform-row-facebook")).toHaveAttribute("data-status", "published", {
    timeout: 30_000,
  });

  await page.getByRole("menuitem", { name: "Quản lý kênh" }).click();
  await page.getByRole("link", { name: "Trang Dưỡng Sinh" }).click();
  await page.getByRole("tab", { name: "Nội dung" }).click();
  const tab = page.getByRole("tabpanel", { name: "Nội dung" });
  const table = tab.getByTestId("content-table");
  const rows = table.locator("tbody tr.ant-table-row");
  await expect(rows).toHaveCount(1);
  await expect(tab).toContainText("1 bài app đăng trong 28 ngày");
  await expect(rows.getByText("Đã đăng", { exact: true })).toBeVisible();
  // A fresh reel has no numbers until the worker reads them; "Cập nhật view" in the row's menu asks for them.
  await expect(tab).toContainText("Cần ít nhất 5 bài có view 48 giờ để so với trung vị.");
  // One menu per row: the video's entries and the post's.
  await expect(rows.getByRole("button")).toHaveCount(1);
  await rows.getByRole("button", { name: /^Thao tác với video / }).click();
  await expect(page.getByRole("menuitem", { name: "Mở reel trên Facebook" })).toBeVisible();
  await expect(page.getByRole("menuitem", { name: /^Thao tác bài đăng/ })).toBeVisible();
  await page.getByRole("menuitem", { name: "Cập nhật view" }).click();
  await expect(rows.getByRole("cell", { name: "1.200", exact: true })).toBeVisible({ timeout: 30_000 });
  for (const value of ["900", "40", "5", "3", "4", "8,4 giây", "2 giờ 48 phút"]) {
    await expect(rows.getByRole("cell", { name: value, exact: true })).toBeVisible();
  }

  // A number column sorts, most first.
  await table.getByRole("columnheader", { name: "Lượt xem" }).click();
  await expect(table.getByRole("columnheader", { name: "Lượt xem" })).toHaveAttribute("aria-sort", "descending");

  // "Cột" hides a column only once "Áp dụng" is pressed ("Hủy" drops the change), and the choice stays in this browser.
  await tab.getByRole("button", { name: "Cột" }).click();
  await page.getByRole("checkbox", { name: "Tiếp cận" }).uncheck();
  await expect(table.getByRole("columnheader", { name: "Tiếp cận" })).toBeVisible();
  await page.getByRole("button", { name: "Hủy" }).click();
  await expect(table.getByRole("columnheader", { name: "Tiếp cận" })).toBeVisible();
  await tab.getByRole("button", { name: "Cột" }).click();
  await page.getByPlaceholder("Tìm cột").fill("tiếp");
  await expect(page.getByRole("checkbox", { name: "Lượt xem" })).toHaveCount(0);
  await page.getByRole("checkbox", { name: "Tiếp cận" }).uncheck();
  await page.getByRole("button", { name: "Áp dụng" }).click();
  await expect(table.getByRole("columnheader", { name: "Tiếp cận" })).toHaveCount(0);
  await page.reload();
  await page.getByRole("tab", { name: "Nội dung" }).click();
  await expect(table.getByRole("columnheader", { name: "Lượt xem" })).toBeVisible();
  await expect(table.getByRole("columnheader", { name: "Tiếp cận" })).toHaveCount(0);

  // The file has the shown columns of the shown rows, the title first and the reel's link last.
  const download = page.waitForEvent("download");
  await tab.getByRole("button", { name: "Xuất CSV" }).click();
  const file = await download;
  expect(file.suggestedFilename()).toMatch(/^noi-dung-page-\d+-28-ngay\.csv$/);
  const text = (await readFile(await file.path(), "utf-8")).replace(/^﻿/, "");
  const [header, line] = text.split("\r\n");
  expect(header).toBe(
    "Tiêu đề,Lên lúc,Trạng thái,Lượt xem,Cảm xúc,Bình luận,Chia sẻ,Theo dõi,Xem TB,Thời gian xem,View 48 giờ,So với trung vị,Link reel",
  );
  expect(line).toContain(",Đã đăng,1200,40,5,3,4,8.4,10080,,,https://www.facebook.com/reel/");

  // "Thống kê" puts the Page in a row of its own, with the post's watch time and a link to its dashboard.
  await page.getByRole("menuitem", { name: "Thống kê" }).click();
  await expect(page.getByRole("heading", { name: "Thống kê" })).toBeVisible();
  const stats = page.getByTestId("stats-table").locator("tbody tr.ant-table-row", { hasText: "Trang Dưỡng Sinh" });
  await expect(stats).toHaveCount(1);
  await expect(stats).toContainText("2 giờ 48 phút");
  await expect(stats.getByRole("link", { name: "Mở" })).toHaveAttribute("href", /\/fanpages\/\d+$/);
  await page.getByText("TikTok", { exact: true }).click();
  await expect(page.getByText("TikTok chưa có nguồn số liệu để so sánh.")).toBeVisible();

  // The title opens the video.
  await page.goBack();
  await page.getByRole("tab", { name: "Nội dung" }).click();
  await rows.getByRole("link").first().click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
});

test("a rendered video waits in Chưa đăng until its Facebook cell posts it", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  const videoUrl = page.url();

  await page.getByRole("menuitem", { name: "Bài đăng" }).click();
  const tabs = page.getByLabel("Lọc theo trạng thái");
  await tabs.getByText("Chưa đăng (1)").click();
  await expect(page).toHaveURL(/[?&]tab=unposted/);
  const groups = page.getByTestId("post-group");
  await expect(groups).toHaveCount(1);

  // "Đăng / Hẹn giờ" opens the video with its dialog open and the only Page picked; the address drops the request.
  await groups.getByTestId("cell-facebook").getByRole("link", { name: "Đăng / Hẹn giờ" }).click();
  const dialog = page.getByRole("dialog", { name: "Đăng bài" });
  await expect(dialog).toBeVisible();
  await expect(page).toHaveURL(videoUrl);
  await expect(dialog.getByLabel("Fanpage")).toBeVisible();
  await confirmPost(page);
  await expect(page.getByTestId("platform-row-facebook")).toHaveAttribute("data-status", "published", {
    timeout: 30_000,
  });

  await page.getByRole("menuitem", { name: "Bài đăng" }).click();
  await expect(tabs.getByText("Chưa đăng (0)")).toBeVisible();
  await expect(tabs.getByText("Đã đăng (1)")).toBeVisible();
});

test("Tải MP4 for TikTok waits for its link, and pasting it records the post", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  // A TikTok channel added from its link on Cài đặt › Tài khoản và kênh.
  await page.goto("/settings/affiliate-accounts");
  await page.getByRole("button", { name: "Thêm kết nối" }).click();
  await page.getByRole("menuitem", { name: "Thêm kênh bằng link" }).click();
  const linkDrawer = page.getByRole("dialog", { name: "Thêm kênh bằng link" });
  await linkDrawer.getByLabel("Link kênh TikTok hoặc YouTube").fill("https://www.tiktok.com/@kenhthu");
  await linkDrawer.getByRole("button", { name: "Thêm kênh" }).click();
  await expect(page.getByTestId("connection-tiktok")).toContainText("@kenhthu");

  await page.getByRole("menuitem", { name: "Bài đăng" }).click();
  const groups = page.getByTestId("post-group");
  const download = page.waitForEvent("download");
  await groups.getByTestId("cell-tiktok").getByRole("button", { name: "Tải MP4" }).click();
  await download;
  const waiting = groups.getByTestId("cell-tiktok").getByRole("button", { name: /^Dán link TikTok/ });
  await expect(waiting).toContainText("Chờ dán link");
  await expect(page.getByLabel("Lọc theo trạng thái").getByText("Chờ dán link (1)")).toBeVisible();

  // The cell opens the paste window with the video fixed; the link is read and its channel found.
  await waiting.click();
  const dialog = page.getByRole("dialog", { name: "Dán link bài đã đăng" });
  await dialog
    .getByLabel("Link bài đã đăng")
    .fill("https://www.tiktok.com/@kenhthu/video/7301234567890123456?is_from_webapp=1");
  await expect(dialog.getByText("Sẵn sàng")).toBeVisible({ timeout: 15_000 });
  await dialog.getByRole("button", { name: "Lưu 1 link" }).click();
  await expect(page.getByText("Đã lưu 1 link")).toBeVisible();
  await expect(groups.getByTestId("cell-tiktok")).toContainText("Link tay");
  await expect(page.getByLabel("Lọc theo trạng thái").getByText("Chờ dán link (0)")).toBeVisible();

  // The same link again is already there.
  await page.getByRole("button", { name: "Dán link bài đã đăng" }).click();
  await page
    .getByRole("dialog", { name: "Dán link bài đã đăng" })
    .getByLabel("Link bài đã đăng")
    .fill("https://www.tiktok.com/@kenhthu/video/7301234567890123456");
  await expect(
    page.getByRole("dialog", { name: "Dán link bài đã đăng" }).getByText("Đã có trong hệ thống"),
  ).toBeVisible({
    timeout: 15_000,
  });
});

test("a scheduled video appears in Bài đăng and its calendar without a link to the reel", async ({ page }) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  await openPublish(page);
  await page.getByRole("dialog", { name: "Đăng bài" }).getByLabel("Hẹn giờ").check();
  const typed = vietnamTimeIn(1);
  await page.getByRole("dialog", { name: "Đăng bài" }).getByLabel("Giờ đăng").fill(typed);
  await confirmPost(page);
  // The time comes back as it was typed, whatever the browser's time zone.
  const [date, time] = typed.split("T");
  const shown = `${date.split("-").reverse().join("/")} ${time}`;
  await expect(page.getByTestId("publication-status")).toContainText(`Hẹn đăng lúc ${shown}`, { timeout: 30_000 });

  // "Xóa video" first says where the video is posted, so nobody deletes it unaware that its posts stay on the platform.
  await page.getByRole("button", { name: "Thao tác khác với video" }).click();
  const deleting = page.getByRole("dialog", { name: "Xóa video này?" });
  await openDialog(
    page,
    page.getByRole("menuitem", { name: "Xóa video" }),
    deleting,
    deleting.getByTestId("delete-video-posts"),
  );
  await expect(deleting.getByTestId("delete-video-posts")).toContainText("Facebook: hẹn đăng lúc");
  await expect(deleting.getByTestId("delete-video-posts")).toContainText("Trang Dưỡng Sinh");
  await expect(deleting).toContainText("Video đang có 1 bài trên nền tảng");
  await expect(deleting).toContainText("Bài đã hẹn giờ trên Facebook không tự hủy");
  await deleting.getByRole("button", { name: "Huỷ" }).click();
  await expect(deleting).toBeHidden();

  await page.getByRole("menuitem", { name: "Bài đăng" }).click();
  await expect(page.getByTestId("cell-facebook")).toContainText("Hẹn lịch");
  await page.getByTestId("post-group").locator(".ant-table-row-expand-icon").click();
  await expect(page.getByTestId("post-rows").getByText("Hẹn lịch", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Xem Reel" })).toHaveCount(0);
  await expect(page.getByTestId("post-rows").getByRole("button", { name: "Xem Reel" })).toBeDisabled();

  await page.getByLabel("Kiểu hiển thị").getByText("Lịch", { exact: true }).click();
  // The week view opens on this week; an hour ahead can already be next week, one "Sau" away.
  await expect(page.getByTestId("calendar-title")).toBeVisible();
  const reel = page.getByTestId("week-post");
  if ((await reel.count()) === 0) {
    await page.getByLabel("Sau").click();
  }
  await reel.first().click();
  await page
    .getByRole("dialog", { name: /^Bài đăng ngày / })
    .getByRole("link", { name: "Mở video" })
    .click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
});

test("a scheduled post is cancelled, a posted one deleted, and both stay in Bài đăng with who did it", async ({
  page,
}) => {
  test.setTimeout(240_000);
  await renderedVideo(page);
  await openPublish(page);
  await page.getByRole("dialog", { name: "Đăng bài" }).getByLabel("Hẹn giờ").check();
  await page.getByRole("dialog", { name: "Đăng bài" }).getByLabel("Giờ đăng").fill(vietnamTimeIn(1));
  await confirmPost(page);
  await expect(page.getByTestId("publication-status")).toContainText("Hẹn đăng lúc", { timeout: 30_000 });

  // "Kiểm tra" reads the reel on Facebook; the fake still holds it for its time, so nothing changes.
  await page.getByRole("button", { name: "Kiểm tra" }).click();
  await expect(page.getByTestId("job-status")).toBeVisible();
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 30_000 });
  await expect(page.getByTestId("publication-status")).toContainText("Hẹn đăng lúc");

  await page.getByRole("button", { name: "Hủy đăng" }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Hủy đăng" }).click();
  // A cancelled post leaves the status card: the video is ready to post again, the post kept in its history.
  await expect(page.getByTestId("ready-card")).toHaveAttribute("data-state", "ready", { timeout: 30_000 });
  await expect(page.getByTestId("post-history")).toContainText("Đã hủy", { timeout: 30_000 });

  // Facebook no longer holds this MP4, so it can go out again.
  await openPublish(page);
  await confirmPost(page);
  await expect(page.getByTestId("platform-row-facebook")).toHaveAttribute("data-status", "published", {
    timeout: 30_000,
  });

  await page.getByRole("menuitem", { name: "Bài đăng" }).click();
  // One row for the video: its Facebook cell shows the live post; the cancelled one counts under "Đã gỡ/hủy".
  const groups = page.getByTestId("post-group");
  const tabs = page.getByLabel("Lọc theo trạng thái");
  await expect(groups).toHaveCount(1);
  await expect(tabs.getByText("Đã gỡ/hủy (1)")).toBeVisible();
  await groups.locator(".ant-table-row-expand-icon").click();
  const posts = page.getByTestId("post-rows");
  await posts.getByRole("button", { name: "Cập nhật view" }).click();
  await expect(posts.getByTestId("post-views")).toHaveText("1.200", { timeout: 30_000 });
  await posts.getByRole("button", { name: "Xóa", exact: true }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Xóa", exact: true }).click();
  // Deleted, it is history: the cell says "Đã gỡ" and the video is unposted on Facebook again.
  await expect(groups.getByTestId("cell-facebook")).toContainText("Đã gỡ", { timeout: 30_000 });
  await expect(posts.getByText("Đã gỡ", { exact: true })).toBeVisible();
  // A deleted reel's last numbers are history: said as such, not bold like a live one's, and left out of the total.
  await expect(posts.getByTestId("post-views")).toHaveCount(0);
  await expect(posts.getByTestId("post-views-at-close")).toContainText("Lúc xóa: 1.200 view (đo lúc ");
  await expect(groups.getByText("1.200", { exact: true })).toHaveCount(0);
  await expect(posts.getByText("Đã hủy", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Xem Reel" })).toHaveCount(0);
  // Who took each down and when, under its channel; their action buttons are all greyed out.
  await expect(posts.getByText(new RegExp(`^Xóa: ${SEED.name}, `))).toBeVisible();
  await expect(posts.getByText(new RegExp(`^Hủy: ${SEED.name}, `))).toBeVisible();
  // The cancelled post (listed last, the oldest) is greyed out; a deleted one may still be checked (2026-11-13).
  await expect(posts.getByRole("button", { name: "Kiểm tra" }).last()).toBeDisabled();
  await expect(tabs.getByText("Đã gỡ/hủy (1)")).toBeVisible();
  await expect(tabs.getByText("Chưa đăng (1)")).toBeVisible();
});

test("a posted reel takes an approved product and its link goes in the pinned comment", async ({ page, context }) => {
  test.setTimeout(240_000);
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await renderedVideo(page);
  await openPublish(page);
  await confirmPost(page);
  await expect(page.getByTestId("platform-row-facebook")).toHaveAttribute("data-status", "published", {
    timeout: 30_000,
  });

  // Through the browser's fetch, so the request carries the Origin the CSRF guard wants.
  await page.evaluate(async () => {
    const send = (path: string, method = "GET", body?: unknown) =>
      fetch(`/api/affiliate-products${path}`, {
        method,
        headers: { "Content-Type": "application/json" },
        body: body === undefined ? undefined : JSON.stringify(body),
      }).then((response) => response.json());
    const { topics } = await send("/options");
    const fields = {
      knowledge_topic_id: topics[0].id,
      shop_name: "Nhà Vừng",
      shop_type: "mall",
      rating: 4.8,
      sold: 500,
      price: 100000,
      commission_rate: 10,
    };
    const sesame = await send("", "POST", { ...fields, name: "Vừng đen rang", url: "https://s.shopee.vn/vung" });
    const tea = await send("", "POST", { ...fields, name: "Trà sen", url: "https://s.shopee.vn/tra", price: 50000 });
    await send(`/${sesame.id}/approve`, "POST");
    await send(`/${tea.id}/approve`, "POST");
  });

  await page.getByRole("menuitem", { name: "Affiliate" }).click();
  const picker = page.getByLabel(/^Sản phẩm của video/);
  await chooseOption(page, picker, "Vừng đen rang (~10.000đ)");
  await expect(page.getByRole("row").getByText("Vừng đen rang", { exact: true }).first()).toBeVisible();
  await page.keyboard.press("Escape");
  await chooseOption(page, picker, "Trà sen (~5.000đ)");
  await page.keyboard.press("Escape");
  await page.reload();

  // "Sao chép bình luận và link" is under the row's ⋯ (decisions/2026-11-18-affiliate-comment-links.md).
  const copied = async () => {
    await expect(async () => {
      await page.getByRole("button", { name: /^Thêm thao tác bình luận/ }).click();
      await page.getByRole("menuitem", { name: "Sao chép bình luận và link" }).click({ timeout: 2_000 });
    }).toPass();
    await expect(page.getByText("Đã sao chép bình luận và link").last()).toBeVisible();
    return page.evaluate(() => navigator.clipboard.readText());
  };
  // The pinned comment (the title, the scenes one per line, the script's sentence), then one line per product.
  // The Windows clipboard turns \n into \r\n.
  const both = (await copied()).split(/\r?\n/);
  const sentence = both.indexOf("Link sản phẩm ở đây nhé");
  expect(both[1]).toMatch(/^1\. /);
  expect(sentence).toBeGreaterThan(1);
  expect(both.slice(sentence + 1).sort()).toEqual([
    "Trà sen: https://s.shopee.vn/tra",
    "Vừng đen rang: https://s.shopee.vn/vung",
  ]);

  // A product that lost its approval stays on the reel with a warning, but its link is not copied.
  await page.getByRole("tab", { name: "Sản phẩm" }).click();
  await page
    .getByRole("row", { name: /Trà sen/ })
    .getByRole("button", { name: "Bỏ duyệt" })
    .click();
  await expect(page.getByRole("row", { name: /Trà sen/ }).getByRole("button", { name: "Duyệt" })).toBeVisible();
  await page.getByRole("tab", { name: "Video đã đăng" }).click();
  await expect(page.getByText("Đã bỏ duyệt: Trà sen")).toBeVisible();
  const rest = await copied();
  expect(rest).toContain("Vừng đen rang: https://s.shopee.vn/vung");
  expect(rest).not.toContain("https://s.shopee.vn/tra");

  // The filters: the reel now has a product to look at again, and none without a product.
  const linked = page.getByLabel("Lọc theo sản phẩm đã gắn");
  await expect(linked.getByText("Cần xem lại (1)")).toBeVisible();
  await linked.getByText("Chưa gắn (0)").click();
  await expect(page.getByText("Không có video nào khớp")).toBeVisible();
  await linked.getByText("Cần xem lại (1)").click();
  await expect(page.getByText("Đã bỏ duyệt: Trà sen")).toBeVisible();
  await chooseOption(page, page.getByLabel("Lọc theo nền tảng"), "TikTok");
  await expect(page.getByText("Không có video nào khớp")).toBeVisible();

  // By product: the videos it is attached to, and the count beside its name.
  await chooseOption(page, page.getByLabel("Lọc theo nền tảng"), "Facebook");
  await chooseOption(page, page.getByLabel("Lọc theo sản phẩm", { exact: true }), "Vừng đen rang (1 video)");
  await expect(page.getByText("Đã bỏ duyệt: Trà sen")).toBeVisible();
  await expect(linked.getByText("Tất cả (1)")).toBeVisible();
});

/** Gives the title and every content scene a photo, as a member does after the script is written. */
async function uploadPhotos(page: Page) {
  const file = path.join(os.tmpdir(), `e2e-photo-${process.pid}.jpg`);
  execFileSync("ffmpeg", [
    "-v",
    "error",
    "-y",
    "-f",
    "lavfi",
    "-i",
    "testsrc2=size=1080x1280:rate=1",
    "-frames:v",
    "1",
    file,
  ]);
  await page.getByLabel("Tải ảnh/video lên cho cảnh tiêu đề").setInputFiles(file);
  await expect(page.getByTestId("title-scene").getByTestId("scene-preview")).toBeVisible();
  const scenes = page.getByTestId("scene");
  for (let index = 0; index < (await scenes.count()); index++) {
    await scenes.nth(index).getByLabel("Tải ảnh/video lên cho cảnh", { exact: true }).setInputFiles(file);
    await expect(scenes.nth(index).getByTestId("scene-preview")).toHaveCount(1);
  }
}

/** Scenes appear when the script is saved; the job then still assigns photos until this banner goes. */
async function jobFinished(page: Page) {
  await expect(page.getByTestId("scene")).toHaveCount(5, { timeout: 90_000 });
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 90_000 });
}

function makeMp3(): string {
  const file = path.join(os.tmpdir(), `e2e-tone-${process.pid}.mp3`);
  execFileSync("ffmpeg", [
    "-v",
    "error",
    "-y",
    "-f",
    "lavfi",
    "-i",
    "sine=frequency=440:duration=3",
    "-ac",
    "2",
    "-c:a",
    "libmp3lame",
    "-b:a",
    "96k",
    file,
  ]);
  return file;
}

test("photos from the stock picker: pick from the grid for the title and a scene, find one for another", async ({
  page,
}) => {
  test.setTimeout(180_000);
  const picker = page.getByRole("dialog", { name: "Chọn từ kho ảnh/video", exact: true });
  async function openPicker(scene: Locator) {
    await scene.getByRole("button", { name: "Chọn từ kho" }).click();
    const item = page.getByRole("menuitem", { name: /Kho ảnh\/video miễn phí/ });
    const menu = page.locator(".ant-dropdown:visible", { has: item });
    await expect(menu).toBeVisible();
    // Wait for the dropdown to finish moving before clicking the option.
    await expect(menu).not.toHaveClass(/-(appear|enter|leave)/);
    await menu.getByRole("menuitem", { name: /Kho ảnh\/video miễn phí/ }).click();
    await expect(picker).toBeVisible();
  }
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho người lớn tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  const render = page.getByTestId("render-bar").getByRole("button", { name: "Render" });
  await expect(render).toBeDisabled();

  // The title scene: the grid opens on its first keyword and shows every result as a large-enough thumbnail.
  const title = page.getByTestId("title-scene");
  await openPicker(title);
  await expect(picker.getByLabel("Từ khóa tìm ảnh")).toHaveValue("calcium rich food");
  await expect(picker.getByTestId("stock-hit")).toHaveCount(3);
  // Measured once the dialog's opening zoom has finished.
  await expect
    .poll(async () => (await picker.getByTestId("stock-hit").first().boundingBox())?.width)
    .toBeGreaterThanOrEqual(140);
  const chosen = page.waitForRequest((request) => request.method() === "POST" && /\/stock$/.test(request.url()));
  await picker.getByTestId("stock-hit").nth(1).click();
  // The full-size address goes back with the source and the keyword it was found with.
  const body = (await chosen).postDataJSON() as { source: string; keyword: string; url: string };
  expect(body.source).toBe("pexels");
  expect(body.keyword).toBe("calcium rich food");
  expect(body.url).toMatch(/\/img\/\w+\.jpg$/);
  await expect(picker).toBeHidden();
  // The chosen photo is served by the app, not linked from Pexels.
  await expect(title.getByTestId("scene-preview")).toHaveAttribute("src", /^\/api\/scenes\/\d+\/preview\.jpg/);
  await expect(title.getByRole("button", { name: "Tìm ảnh (Pexels)" })).toBeVisible();
  // The card's frame is 182 × 324; its tools are a column of their own beside it, in three groups, always shown.
  const frame = await title.locator(".scene-media__image").boundingBox();
  expect(Math.round(frame!.width)).toBe(182);
  expect(Math.round(frame!.height)).toBe(324);
  const tools = title.getByTestId("scene-media-tools");
  await expect(tools).toBeVisible();
  await expect(tools.locator(".group-label")).toHaveText(["Lấy ảnh", "Tìm ảnh", "Tạo mới"]);
  await expect(tools.getByRole("button", { name: "Tìm trên Google" })).toHaveText("Google");
  await expect(tools.getByRole("button", { name: "Dán ảnh/link" })).toHaveText("Dán link");
  const toolsBox = await tools.boundingBox();
  expect(Math.abs(toolsBox!.height - frame!.height)).toBeLessThanOrEqual(10);
  await expect(title.getByText("Tự chọn, kiểm tra lại")).toHaveCount(0);
  // The frame's own tools lie inside it, shown while it is pointed at.
  const quick = title.getByTestId("scene-media-actions");
  await expect(quick).toHaveCSS("opacity", "0");
  await title.locator(".scene-media__image").hover();
  await expect(quick).toHaveCSS("opacity", "1");
  await expect(quick.getByRole("button", { name: "Chỉnh khung" })).toBeVisible();

  // A content scene: a new keyword searches again, and the keyword that found the photo is kept first.
  const scenes = page.getByTestId("scene");
  const first = scenes.nth(0);
  await openScene(first);
  await openPicker(first);
  await expect(picker.getByLabel("Từ khóa tìm ảnh")).toHaveValue("small fried fish");
  const firstResult = picker.getByTestId("stock-hit").first().locator("img");
  await expect(firstResult).toBeVisible();
  const oldThumbnail = await firstResult.getAttribute("src");
  await picker.getByLabel("Từ khóa tìm ảnh").fill("cá cơm chiên");
  await picker.getByLabel("Từ khóa tìm ảnh").press("Enter");
  // The fake returns different photos per keyword: wait for the new keyword's results before choosing.
  await expect(firstResult).not.toHaveAttribute("src", oldThumbnail ?? "");
  await picker.getByTestId("stock-hit").nth(2).click();
  await expect(picker).toBeHidden();
  await expect(first.getByTestId("scene-preview")).toBeVisible();
  // The typed keyword was searched on Pexels, so it now leads the English list (not shown on the
  // card); the card's field is the Vietnamese list, unchanged.
  await expect(first.getByLabel("Từ khóa tìm ảnh")).toHaveValue("cá nhỏ, món ăn");

  // "Tìm ảnh" takes the first photo for the saved keywords; pressed again it moves on to another one.
  const second = scenes.nth(1);
  await openScene(second);
  await second.getByRole("button", { name: "Tìm ảnh" }).click();
  await expect(second.getByTestId("scene-preview")).toBeVisible();
  const before = await second.getByTestId("scene-preview").getAttribute("src");
  await second.getByRole("button", { name: "Tìm ảnh" }).click();
  await expect(second.getByTestId("scene-preview")).not.toHaveAttribute("src", before ?? "");

  // Without keywords the api's own message is shown, with a pointer to the keyword field.
  const third = scenes.nth(2);
  await openScene(third);
  await third.getByLabel("Từ khóa tìm ảnh").fill("");
  await third.getByLabel("Từ khóa tìm ảnh").blur();
  await expect(third.getByText("Đã lưu")).toBeVisible();
  await third.getByRole("button", { name: "Tìm ảnh" }).click();
  await expect(third.getByTestId("image-error")).toHaveText("Hãy nhập từ khóa tìm ảnh trước");
  await expect(third.getByTestId("keywords-hint")).toBeVisible();
  // The grid then waits for a keyword to be typed instead of searching nothing.
  await openPicker(third);
  await expect(picker.getByTestId("picker-hint")).toBeVisible();
  await expect(picker.getByTestId("stock-hit")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(picker).toBeHidden();
  await third.getByLabel("Từ khóa tìm ảnh").fill("đậu phụ rán");
  await third.getByLabel("Từ khóa tìm ảnh").blur();
  await expect(third.getByText("Đã lưu")).toBeVisible();

  // Once every scene has a photo the render is no longer blocked.
  for (let index = 2; index < 5; index++) {
    await openScene(scenes.nth(index));
    await scenes.nth(index).getByRole("button", { name: "Tìm ảnh" }).click();
    await expect(scenes.nth(index).getByTestId("scene-preview")).toHaveCount(1);
  }
  await expect(page.getByTestId("scene-blocking")).toHaveCount(0);
  await expect(render).toBeEnabled();
  await page.reload();
  await expect(page.getByTestId("scene-preview")).toHaveCount(6);

  // On a phone the grid fits the screen: no sideways scroll, thumbnails still large enough to tell apart.
  await page.setViewportSize({ width: 390, height: 844 });
  await openScene(page.getByTestId("scene").first());
  await openPicker(page.getByTestId("scene").first());
  // The photo this scene already shows is hidden ("Ẩn ảnh đã dùng trong video này" is on by default).
  await expect(picker.getByTestId("stock-hit")).toHaveCount(2);
  for (const hit of await picker.getByTestId("stock-hit").all()) {
    await expect.poll(async () => (await hit.boundingBox())?.width).toBeGreaterThanOrEqual(140);
    const place = await hit.boundingBox();
    expect((place?.x ?? 0) + (place?.width ?? 0)).toBeLessThanOrEqual(390);
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

// A 1×1 PNG, as Google Ảnh's thumbnails arrive: a data: address rather than a file.
const PNG_DATA_URL =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

test("photos from other sites: paste a photo or its link, drag one from another tab, open Google Ảnh", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho người lớn tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  const scenes = page.getByTestId("scene");

  // "Tìm trên Google" lists the scene's keywords; the one picked opens Google Ảnh, tall photos only.
  await page.context().route("https://www.google.com/**", (route) => route.fulfill({ body: "Google Ảnh" }));
  await openScene(scenes.nth(0));
  await scenes.nth(0).getByRole("button", { name: "Tìm trên Google" }).click();
  const second = page.locator(".ant-dropdown:visible").getByRole("menuitem").nth(1);
  const picked = (await second.innerText()).trim();
  const opened = page.waitForEvent("popup");
  await second.click();
  const google = new URL((await opened).url());
  expect(google.pathname).toBe("/search");
  expect(google.searchParams.get("q")).toBe(picked);
  expect(google.searchParams.get("udm")).toBe("2");
  expect(google.searchParams.get("tbs")).toBe("iar:t");

  // "Tìm trên TikTok" offers the Vietnamese keywords; the second one opens TikTok's video search. Google's menu
  // fades out first, or the same keyword would be found in both menus.
  await expect(page.locator(".ant-dropdown:visible")).toHaveCount(0);
  await page.context().route("https://www.tiktok.com/**", (route) => route.fulfill({ body: "TikTok" }));
  await scenes.nth(0).getByRole("button", { name: "Tìm trên TikTok" }).click();
  const tiktokOpened = page.waitForEvent("popup");
  await page.locator(".ant-dropdown:visible").getByRole("menuitem", { name: picked, exact: true }).click();
  const tiktok = new URL((await tiktokOpened).url());
  expect(tiktok.pathname).toBe("/search/video");
  expect(tiktok.searchParams.get("q")).toBe(picked);

  // "Dán ảnh/link" without clipboard permission opens a box; a copied thumbnail's data: address is uploaded.
  await scenes.nth(0).getByRole("button", { name: "Dán ảnh/link" }).click();
  let paste = page.getByRole("dialog", { name: /Dán ảnh hoặc video cho/ });
  await paste.getByLabel("Link ảnh").fill(PNG_DATA_URL);
  const uploaded = page.waitForRequest((request) => request.method() === "POST" && /\/image$/.test(request.url()));
  await paste.getByRole("button", { name: "Lấy về" }).click();
  await uploaded;
  await expect(scenes.nth(0).getByTestId("scene-preview")).toBeVisible();

  // A link is fetched by the api, which only reaches the public internet: this machine's address is refused.
  await openScene(scenes.nth(1));
  await scenes.nth(1).getByRole("button", { name: "Dán ảnh/link" }).click();
  paste = page.getByRole("dialog", { name: /Dán ảnh hoặc video cho/ });
  await paste.getByLabel("Link ảnh").fill("http://127.0.0.1:9/anh.jpg");
  await paste.getByRole("button", { name: "Lấy về" }).click();
  await expect(scenes.nth(1).getByTestId("image-error")).toContainText("địa chỉ nội bộ");

  // A photo dragged from another tab arrives as its <img>, not as a file.
  const transfer = await page.evaluateHandle((src) => {
    const data = new DataTransfer();
    data.setData("text/html", `<img src="${src}" alt="">`);
    return data;
  }, PNG_DATA_URL);
  await openScene(scenes.nth(2));
  await scenes.nth(2).getByTestId("scene-dropzone").dispatchEvent("drop", { dataTransfer: transfer });
  await expect(scenes.nth(2).getByTestId("scene-preview")).toBeVisible();
});

test("picker filters: keyword chips, photo shape, and photos already in the video", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho người lớn tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  const scenes = page.getByTestId("scene");

  // The first scene takes the first result; the second scene's picker, on the same keyword, no longer offers it.
  await openScene(scenes.nth(0));
  await scenes.nth(0).getByRole("button", { name: "Chọn từ kho" }).click();
  await page.getByRole("menuitem", { name: "Kho ảnh/video miễn phí" }).click();
  let picker = page.getByRole("dialog", { name: "Chọn từ kho ảnh" });
  await expect(picker.getByTestId("stock-hit")).toHaveCount(3);
  const taken = await picker.getByTestId("stock-hit").first().locator("img").getAttribute("src");
  await picker.getByTestId("stock-hit").first().click();
  await expect(picker).toBeHidden();

  await openScene(scenes.nth(1));
  await scenes.nth(1).getByRole("button", { name: "Chọn từ kho" }).click();

  await page.getByRole("menuitem", { name: "Kho ảnh/video miễn phí" }).click();
  picker = page.getByRole("dialog", { name: "Chọn từ kho ảnh" });
  // The scene's own keywords are one tap away; the first scene's keyword finds the photo already taken.
  await expect(picker.getByTestId("keyword-chips")).toContainText("yogurt");
  await picker.getByLabel("Từ khóa tìm ảnh").fill("small fried fish");
  await picker.getByLabel("Từ khóa tìm ảnh").press("Enter");
  await expect(picker.getByTestId("stock-hit")).toHaveCount(2);
  await expect(picker.locator(`img[src="${taken}"]`)).toHaveCount(0);
  await picker.getByText("Ẩn ảnh đã dùng trong video này").click();
  await expect(picker.getByTestId("stock-hit")).toHaveCount(3);

  // Another shape searches again with it.
  const square = page.waitForRequest((request) => /\/stock\?.*orientation=square/.test(request.url()));
  await picker.getByLabel("Hướng ảnh").getByText("Vuông").click();
  await square;
  const chip = page.waitForRequest((request) => /\/stock\?q=yogurt&/.test(request.url()));
  await picker.getByTestId("keyword-chips").getByText("yogurt", { exact: true }).click();
  await chip;
  await expect(picker.getByLabel("Từ khóa tìm ảnh")).toHaveValue("yogurt");
});

test("photos from Pexels and Openverse: switch sources inside the picker", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "món ăn tốt cho xương");
  const scene = page.getByTestId("scene").first();
  await openScene(scene);
  await scene.getByRole("button", { name: "Chọn từ kho" }).click();
  await page.getByRole("menuitem", { name: "Kho ảnh/video miễn phí" }).click();
  const picker = page.getByRole("dialog", { name: "Chọn từ kho ảnh" });
  // Pexels is the default source: its three fake photos show first.
  await expect(picker.getByText(/ảnh từ Pexels cho/)).toBeVisible();
  await expect(picker.getByTestId("stock-hit")).toHaveCount(3);
  await picker.getByText("Pixabay", { exact: true }).click();
  await expect(picker.getByText(/ảnh từ Pixabay cho/)).toBeVisible();
  // The page polls the video every 2.5 s; a poll must not send the picker back to Pexels.
  const poll = (response: { url(): string; request(): { method(): string } }) =>
    /\/api\/videos\/\d+$/.test(response.url()) && response.request().method() === "GET";
  await page.waitForResponse(poll);
  await page.waitForResponse(poll);
  await expect(picker.getByText(/ảnh từ Pixabay cho/)).toBeVisible();
  await expect(picker.getByRole("radio", { name: "Pixabay" })).toBeChecked();
  await expect(picker.getByTestId("stock-hit")).toHaveCount(3);
  await picker.getByTestId("stock-hit").first().click();
  await expect(picker).toBeHidden();
  await expect(scene.getByTestId("scene-preview")).toBeVisible();

  // Reopen and take a photo from Openverse instead; the picker starts on Pexels again.
  await scene.getByRole("button", { name: "Chọn từ kho" }).click();
  await page.getByRole("menuitem", { name: "Kho ảnh/video miễn phí" }).click();
  await picker.getByText("Openverse", { exact: true }).click();
  await expect(picker.getByText(/ảnh từ Openverse cho/)).toBeVisible();
  await expect(picker.getByTestId("stock-hit")).toHaveCount(3);
  await picker.getByTestId("stock-hit").nth(1).click();
  await expect(picker).toBeHidden();
  await expect(scene.getByTestId("scene-preview")).toBeVisible();

  // "Tìm ảnh" searches Pexels until another source is picked from its arrow menu.
  const find = scene.getByRole("button", { name: "Tìm ảnh (Pexels)" });
  await expect(find).toBeVisible();
  await scene.getByRole("button", { name: "Đổi nguồn ảnh" }).click();
  await page.getByRole("menuitem", { name: "Openverse" }).click();
  const fromOpenverse = page.waitForRequest(
    (request) => request.method() === "POST" && /\/find-image\?source=openverse$/.test(request.url()),
  );
  await scene.getByRole("button", { name: "Tìm ảnh (Openverse)" }).click();
  await fromOpenverse;
  await expect(scene.getByTestId("image-error")).toHaveCount(0);
  await expect(scene.getByTestId("scene-preview")).toBeVisible();
});

test("a topic group puts Wikimedia first: the picker and “Tìm ảnh” follow it", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const group = page.locator('[data-topic="Sức khỏe"]');
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  const card = group.getByTestId("stock-order-card");
  await expect(card).toContainText("Nhóm đang dùng thứ tự chung của app.");
  await expect(card.getByTestId("stock-order-item").first()).toContainText("Pexels");
  // Wikimedia is fourth in the app's order: three steps up.
  for (let step = 0; step < 3; step++) {
    await card.getByRole("button", { name: "Đưa Wikimedia Commons lên" }).click();
  }
  await card.getByRole("button", { name: "Lưu thứ tự" }).click();
  await expect(card).toContainText("Nhóm đang dùng thứ tự riêng.");
  await expect(card.getByTestId("stock-order-item").first()).toContainText("Wikimedia Commons");

  await newVideoWithScript(page, "canh chua cá");
  const scene = page.getByTestId("scene").first();
  await openScene(scene);
  await expect(scene.getByRole("button", { name: "Tìm ảnh (Wikimedia Commons)" })).toBeVisible();
  await scene.getByRole("button", { name: "Chọn từ kho" }).click();
  await page.getByRole("menuitem", { name: "Kho ảnh/video miễn phí" }).click();
  const picker = page.getByRole("dialog", { name: "Chọn từ kho ảnh" });
  await expect(picker.getByRole("radio", { name: "Wikimedia Commons" })).toBeChecked();
  await expect(picker.getByText(/ảnh từ Wikimedia Commons cho/)).toBeVisible();
  await expect(picker.getByTestId("stock-hit")).toHaveCount(3);
  await picker.getByTestId("stock-hit").first().click();
  await expect(picker).toBeHidden();
  // The fake's photos are public domain: no credit asked.
  await expect(scene.getByTestId("image-credit")).toHaveCount(0);

  // Back to the app's order.
  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  await group.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await card.getByRole("button", { name: "Dùng thứ tự chung" }).click();
  await expect(card).toContainText("Nhóm đang dùng thứ tự chung của app.");
  await expect(card.getByTestId("stock-order-item").first()).toContainText("Pexels");
});

test("AI photos fill the scenes that have none, then the video can render", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho xương khớp");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);

  // No scene has a photo yet: the AI button is offered and Render stays blocked.
  await expect(page.getByTestId("render-bar").getByRole("button", { name: "Render" })).toBeDisabled();
  await page.getByRole("button", { name: "Tạo ảnh AI cho cảnh thiếu" }).click();
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 120_000 });

  await expect(page.getByTestId("title-scene").getByTestId("scene-preview")).toBeVisible({ timeout: 30_000 });
  const scenes = page.getByTestId("scene");
  for (let index = 0; index < (await scenes.count()); index++) {
    await expect(scenes.nth(index).getByTestId("scene-preview")).toHaveCount(1);
  }
  // Every scene has a photo now: the button is gone and Render is unblocked.
  await expect(page.getByRole("button", { name: "Tạo ảnh AI cho cảnh thiếu" })).toHaveCount(0);
  await expect(page.getByTestId("render-bar").getByRole("button", { name: "Render" })).toBeEnabled();
});

test("an AI photo for one scene, then a new one in its place", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho xương khớp");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  const scenes = page.getByTestId("scene");

  // Only the chosen scene gets a photo; the others stay empty.
  await openScene(scenes.nth(1));
  await scenes.nth(1).getByRole("button", { name: "Tạo ảnh AI" }).click();
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 120_000 });
  const preview = scenes.nth(1).getByTestId("scene-preview");
  await expect(preview).toBeVisible({ timeout: 30_000 });
  await expect(scenes.nth(0).getByTestId("scene-preview")).toHaveCount(0);
  await expect(scenes.nth(2).getByTestId("scene-preview")).toHaveCount(0);

  // An AI photo can be made again, after a confirmation, and replaces the one shown.
  const first = await preview.getAttribute("src");
  await scenes.nth(1).getByRole("button", { name: "Tạo lại ảnh AI" }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Đổi" }).click();
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 120_000 });
  await expect(preview).not.toHaveAttribute("src", first ?? "", { timeout: 30_000 });
});

test("AI image provider: the team default on AI và nguồn tư liệu, another one for a single press", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await page.goto("/settings/ai");
  // The starting default depends on the server's .env (IMAGE_GEN_PROVIDER); choosing one here wins over it.
  const choice = page.getByTestId("ai-provider");
  await choice.getByLabel("Nguồn ảnh AI mặc định").getByText("Cloudflare (miễn phí)").click();
  // The radio's checked state, not .ant-segmented-item-selected: that class is left off while the thumb slides.
  await expect(choice.getByRole("radio", { name: "Cloudflare (miễn phí)" })).toBeChecked();
  await choice.getByLabel("Nguồn ảnh AI mặc định").getByText("Gemini (tốn phí)").click();
  await expect(choice.getByRole("radio", { name: "Gemini (tốn phí)" })).toBeChecked();
  // The shared style every AI prompt ends with: edited here, kept after a reload, back to the default on request.
  const style = choice.getByLabel("Phong cách ảnh AI");
  await expect(style).toHaveValue(/no text/);
  await style.fill("watercolor illustration, pastel colours");
  await choice.getByRole("button", { name: "Lưu phong cách" }).click();
  await page.reload();
  await expect(page.getByTestId("ai-provider").getByLabel("Phong cách ảnh AI")).toHaveValue(
    "watercolor illustration, pastel colours",
  );
  await page.getByTestId("ai-provider").getByRole("button", { name: "Dùng mặc định" }).click();
  await expect(page.getByTestId("ai-provider").getByLabel("Phong cách ảnh AI")).toHaveValue(/no text/);

  await page.goto("/videos");
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho xương khớp");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);

  // The script writes an English AI prompt for the title scene too.
  await expect(page.getByTestId("title-scene").getByLabel("Prompt ảnh AI")).toHaveValue(/Calcium-rich/);

  // One scene with Cloudflare, picked from the arrow; then the rest with the team's default (Gemini).
  await openScene(page.getByTestId("scene").nth(0));
  await page.getByTestId("scene").nth(0).getByRole("button", { name: "Chọn nguồn ảnh AI" }).click();
  await page.getByRole("menuitem", { name: /Tạo bằng Cloudflare/ }).click();
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 120_000 });
  await expect(page.getByTestId("scene").nth(0).getByTestId("scene-preview")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Tạo ảnh AI cho cảnh thiếu" }).click();
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 120_000 });
  await expect(page.getByRole("button", { name: "Tạo ảnh AI cho cảnh thiếu" })).toHaveCount(0, { timeout: 30_000 });

  // The job log names the provider each image job used.
  await page.getByRole("menuitem", { name: "Nhật ký job" }).click();
  await expect(page.getByRole("row", { name: /Tạo ảnh AI \(1 cảnh\).*Cloudflare/ })).toBeVisible();
  await expect(page.getByRole("row", { name: /Tạo ảnh AI(?! \(1 cảnh\)).*Gemini/ })).toBeVisible();
});

test("Tự tìm ảnh: after the script every scene gets a stock photo marked to check", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  // Off for the other E2E tests (api/scripts/e2e_reset.py); on by default for a real team.
  await page.goto("/settings/ai");
  const auto = page.getByRole("switch", { name: "Tự tìm ảnh sau khi viết kịch bản" });
  await expect(auto).not.toBeChecked();
  await auto.click();
  await expect(auto).toBeChecked();

  await page.goto("/videos");
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho xương khớp");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await expect(page.getByTestId("scene")).toHaveCount(5, { timeout: 90_000 });

  // The photo search runs as its own job after the script; every scene, the title included, gets a photo.
  await expect(page.getByTestId("scene-preview")).toHaveCount(6, { timeout: 120_000 });
  await expect(page.getByTestId("job-status")).toHaveCount(0, { timeout: 60_000 });
  // The card no longer marks the picks ("Tự chọn, kiểm tra lại" and "Giữ ảnh này" are gone).
  await expect(page.getByTestId("image-auto")).toHaveCount(0);
  await expect(page.getByTestId("render-bar").getByRole("button", { name: "Render" })).toBeEnabled();

  // A member replaces a pick from the card's tools; the scene keeps a drawn preview.
  await openScene(page.getByTestId("scene").nth(1));
  await page.getByTestId("scene").nth(1).getByRole("button", { name: "Tìm ảnh" }).click();
  await expect(page.getByTestId("scene").nth(1).getByTestId("scene-preview")).toBeVisible();

  await page.getByRole("menuitem", { name: "Nhật ký job" }).click();
  await expect(page.getByRole("row", { name: /Tự tìm ảnh/ })).toBeVisible();
});

test("add and remove music", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau củ tốt cho tim");

  await openPanel(page, "Nhạc nền");
  await page.getByLabel("Tải nhạc MP3 lên").setInputFiles(makeMp3());
  await expect(page.getByTestId("music-name")).toHaveText(/e2e-tone-\d+\.mp3/);
  await expect(page.getByText("Âm lượng: 25%")).toBeVisible();
  await page.getByLabel("Tải nhạc MP3 lên").setInputFiles({
    name: "gia.mp3",
    mimeType: "audio/mpeg",
    buffer: Buffer.from("RIFF0000WAVEfmt fake audio"),
  });
  await expect(page.getByText("File nhạc phải là MP3 thật", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Gỡ nhạc" }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Gỡ nhạc" }).click();
  await expect(page.getByRole("button", { name: "Tải nhạc MP3 lên" })).toBeVisible();
});

test("add a track to the music library, then choose it for a video", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.goto("/music");
  await page.getByLabel("Chọn file MP3 cho thư viện").setInputFiles(makeMp3());
  const add = page.getByRole("dialog", { name: "Thêm vào thư viện nhạc" });
  await add.getByLabel("Tên bài").fill("Piano xương khớp");
  // The topics are the groups of Kho kiến thức plus "chung"; the seed group is "Sức khỏe".
  await chooseOption(page, add.getByLabel("Chủ đề"), "Sức khỏe");
  // A multiple select stays open after a pick and would cover the Mood field: click away to close it.
  await add.getByText("File:").click();
  await chooseOption(page, add.getByLabel("Mood"), "piano");
  await add.getByRole("button", { name: "Thêm" }).click();
  await expect(add).toBeHidden();
  const rows = page.locator(".ant-table-tbody .ant-table-row");
  await expect(rows.filter({ hasText: "Piano xương khớp" })).toHaveCount(1);

  await newVideoWithScript(page, "xương khớp sau 50 tuổi");
  await openPanel(page, "Nhạc nền");
  await page.getByRole("button", { name: "Chọn từ thư viện" }).click();
  const picker = page.getByRole("dialog", { name: "Chọn nhạc từ thư viện" });
  // The unfiltered list arrives first, so the empty result below really comes from the filter.
  await expect(picker.getByTestId("library-track")).toHaveCount(1);
  await expect(picker.getByText("Chưa ghi nguồn / giấy phép")).toBeVisible();
  await picker.getByRole("button", { name: "Sửa thông tin" }).click();
  const quickEdit = page.getByRole("dialog", { name: "Sửa bài nhạc" });
  await quickEdit.getByLabel("Nguồn / giấy phép").fill("Nhạc tự thu của nhóm");
  // Returning to the tab reloads the video; it must not reset the unsaved library form.
  const refreshedWhileEditing = page.waitForResponse(
    (response) => /\/api\/videos\/\d+$/.test(response.url()) && response.request().method() === "GET",
  );
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await refreshedWhileEditing;
  await expect(quickEdit.getByLabel("Nguồn / giấy phép")).toHaveValue("Nhạc tự thu của nhóm");
  await quickEdit.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(quickEdit).toBeHidden();
  await expect(picker.getByText("Nhạc tự thu của nhóm")).toBeVisible();
  await chooseOption(page, picker.getByLabel("Lọc theo mood"), "vui tươi");
  await expect(picker.getByTestId("library-track")).toHaveCount(0);
  await chooseOption(page, picker.getByLabel("Lọc theo mood"), "piano");
  await expect(picker.getByTestId("library-track")).toHaveCount(1);
  await picker.getByRole("button", { name: "Dùng bài này" }).click();
  await expect(picker).toBeHidden();
  await expect(page.getByTestId("music-name")).toHaveText("Piano xương khớp");
  await expect(page.getByText("Âm lượng: 25%")).toBeVisible();

  // An upload can go to the library too, then plays on the video.
  await page.getByRole("checkbox", { name: "Lưu file tải lên vào thư viện nhạc" }).check();
  await page.getByLabel("Tải nhạc MP3 lên").setInputFiles(makeMp3());
  const save = page.getByRole("dialog", { name: "Thêm vào thư viện nhạc" });
  await save.getByLabel("Tên bài").fill("Tim nhẹ nhàng");
  await chooseOption(page, save.getByLabel("Chủ đề"), "chung");
  await save.getByText("File:").click();
  await chooseOption(page, save.getByLabel("Mood"), "nhẹ nhàng");
  await save.getByRole("button", { name: "Thêm" }).click();
  await expect(save).toBeHidden();
  await expect(page.getByTestId("music-name")).toHaveText("Tim nhẹ nhàng");
  await page.goto("/music");
  await expect(rows.filter({ hasText: "Tim nhẹ nhàng" })).toHaveCount(1);

  // Edit and delete in the library; the video keeps its own copy.
  await rows.filter({ hasText: "Tim nhẹ nhàng" }).getByRole("button", { name: "Sửa" }).click();
  const edit = page.getByRole("dialog", { name: "Sửa bài nhạc" });
  await expect(edit.getByLabel("Tên bài")).toHaveValue("Tim nhẹ nhàng");
  await edit.getByLabel("Tên bài").fill("Tim buổi sáng");
  await edit.getByRole("button", { name: "Lưu" }).click();
  await expect(edit).toBeHidden();
  await expect(rows.filter({ hasText: "Tim buổi sáng" })).toHaveCount(1);
  await rows.filter({ hasText: "Tim buổi sáng" }).getByRole("button", { name: "Xoá" }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Xoá" }).click();
  await expect(rows.filter({ hasText: "Tim buổi sáng" })).toHaveCount(0);
  await page.goBack();
  await expect(page.getByTestId("music-name")).toHaveText("Tim nhẹ nhàng");
});

test("clone a video with a change request, then see every job in the job log", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "xương khớp sau 50 tuổi");
  await openPanel(page, "Nhạc nền");
  await page.getByLabel("Tải nhạc MP3 lên").setInputFiles(makeMp3());
  await expect(page.getByTestId("music-name")).toBeVisible();
  const sourceUrl = page.url();
  await closeSetup(page);

  // The menu has no plain "Nhân bản" any more (2026-11-28); the change-request clone opens from the address, as
  // "Bản cho Page khác" on "Bài đăng" does.
  await page.goto(`${sourceUrl}?clone=page`);
  const dialog = page.getByRole("dialog", { name: "Nhân bản video" });
  await dialog.getByLabel("Yêu cầu đổi").fill("đổi sang mốc 45 tuổi, tim mạch");
  await dialog.getByRole("button", { name: "Tạo bản nhân bản" }).click();

  await expect(page).not.toHaveURL(sourceUrl);
  await expect(page.getByTestId("clone-of")).toContainText("đổi sang mốc 45 tuổi, tim mạch");
  await jobFinished(page);
  await openPanel(page, "Nhạc nền");
  await expect(page.getByTestId("music-name")).toBeVisible();
  await closeSetup(page);

  await page.getByRole("menuitem", { name: "Nhật ký job" }).click();
  await expect(page).toHaveURL(/\/jobs$/);
  const rows = page.locator(".ant-table-tbody .ant-table-row");
  await expect(rows.filter({ hasText: "Nhân bản" })).toHaveCount(1);
  await expect(rows.filter({ hasText: "Viết kịch bản" })).toHaveCount(1);
  await expect(rows.first()).toContainText("Xong");
  await expect(rows.first()).toContainText(SEED.name);
  await rows.filter({ hasText: "Viết kịch bản" }).click();
  await expect(page).toHaveURL(sourceUrl);
});

function makeClip(): string {
  const file = path.join(os.tmpdir(), `e2e-clip-${process.pid}.mp4`);
  execFileSync("ffmpeg", [
    "-v",
    "error",
    "-y",
    "-f",
    "lavfi",
    "-i",
    "testsrc2=size=1280x720:rate=25:duration=3",
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    file,
  ]);
  return file;
}

test("Làm mờ vùng: a box drawn over a clip is saved, shown in the preview, then taken away", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau ngót cho người lớn tuổi");
  const first = page.getByTestId("scene").first();
  await openScene(first);
  await first.getByLabel("Tải ảnh/video lên cho cảnh", { exact: true }).setInputFiles(makeClip());
  await page
    .getByRole("dialog")
    .filter({ hasText: "Video sẽ thay ảnh của cảnh này?" })
    .getByRole("button", { name: "Đổi" })
    .click();
  await expect(first.getByTestId("scene-video")).toBeVisible();
  // Every clip in the card is silent from the start: the muted attribute is written, not only the property.
  const clips = first.locator("video");
  for (const clip of await clips.all()) {
    await expect(clip).toHaveAttribute("muted", "");
    await expect(clip).toHaveJSProperty("muted", true);
  }
  const preview = first.getByTestId("scene-preview");
  const plain = await preview.getAttribute("src");

  await first.getByRole("button", { name: "Làm mờ vùng" }).click();
  const dialog = page.getByRole("dialog", { name: "Làm mờ vùng trên video cảnh" });
  const frame = dialog.getByRole("img", { name: "Khung hình của cảnh" });
  await expect.poll(() => frame.evaluate((element: HTMLImageElement) => element.naturalWidth)).toBeGreaterThan(0);
  const area = (await dialog.getByTestId("image-edit-canvas").boundingBox())!;
  await page.mouse.move(area.x + area.width * 0.6, area.y + area.height * 0.05);
  await page.mouse.down();
  await page.mouse.move(area.x + area.width * 0.95, area.y + area.height * 0.12, { steps: 5 });
  await page.mouse.up();
  await expect(dialog.getByTestId("blur-box-count")).toHaveText("1 vùng sẽ được làm mờ");
  await dialog.getByRole("button", { name: "Lưu vùng mờ" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(first.getByTestId("clip-blurred")).toHaveText("Làm mờ 1 vùng trên video");
  await expect(preview).not.toHaveAttribute("src", plain ?? "");

  // "Bỏ làm mờ" takes the boxes away and the preview is the plain clip again.
  await first.getByRole("button", { name: "Làm mờ vùng" }).click();
  await dialog.getByRole("button", { name: "Bỏ làm mờ" }).click();
  await expect(first.getByTestId("clip-blurred")).toHaveCount(0);
  await expect(preview).toHaveAttribute("src", plain ?? "");
});

test("a field's banned words are one yellow line in the post text, and a lone warning shows as it is", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "canxi cho xương");
  // The fake script is under the group's 20–55 seconds: one warning is shown as it is, in the yellow box.
  await expect(page.getByTestId("video-warnings")).toContainText("Tổng độ dài 8 giây, nên trong khoảng 20–55 giây");

  // Three banned words in the caption: one line listing them, not three boxes.
  const caption = page.getByLabel("Caption", { exact: true });
  await caption.fill("Chữa khỏi xương khớp, đặc trị đau lưng, khắc tinh của loãng xương");
  await caption.blur();
  const post = page.getByTestId("post-warnings");
  await expect(post.getByTestId("warning-banned-words")).toHaveText(/Từ cấm:\s*chữa khỏi\s*đặc trị\s*khắc tinh/);
  await expect(post.getByTestId("warning-banned-words")).toHaveCount(1);
});

test("a clip shorter than its scene: Lặp clip beside the warning takes it away, and Bỏ lặp brings it back", async ({
  page,
}) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau muống xào tỏi");
  const first = page.getByTestId("scene").first();
  await openScene(first);
  await first.getByLabel("Tải ảnh/video lên cho cảnh", { exact: true }).setInputFiles(makeClip());
  await page
    .getByRole("dialog")
    .filter({ hasText: "Video sẽ thay ảnh của cảnh này?" })
    .getByRole("button", { name: "Đổi" })
    .click();
  await expect(first.getByTestId("scene-video")).toBeVisible();
  // Eight seconds of scene over a three-second clip: its last frame would hold.
  const seconds = first.getByLabel("Số giây");
  await seconds.fill("8");
  await seconds.blur();
  const warning = first.getByTestId("scene-warning").filter({ hasText: "khung cuối sẽ đứng yên" });
  await expect(warning).toBeVisible();
  await warning.getByRole("button", { name: "Lặp clip" }).click();
  await expect(warning).toHaveCount(0);
  await expect(first.getByTestId("clip-looped")).toContainText("Clip lặp lại");

  await first.getByTestId("clip-looped").getByRole("button", { name: "Bỏ lặp" }).click();
  await expect(first.getByTestId("clip-looped")).toHaveCount(0);
  await expect(warning).toBeVisible();

  // Another reason points at its field: "Sửa chữ" puts the cursor in the scene's text.
  const text = first.getByLabel("Chữ trên màn hình");
  await text.fill("Một hai ba bốn năm sáu bảy tám chín mười mười một");
  await text.blur();
  const words = first.getByTestId("scene-warning").filter({ hasText: "nên tối đa 10 từ" });
  await words.getByRole("button", { name: "Sửa chữ" }).click();
  await expect(text).toBeFocused();
});

test("a scene's warnings sit in one box by field, banned words on one line, and a voice key problem shows once", async ({
  page,
}) => {
  test.setTimeout(180_000);
  // The voice services answer with a key that cannot read: a line for the video, not one under every scene.
  const KEY = "Key Google Cloud không được phép gọi Text-to-Speech: kiểm tra giới hạn của key";
  await page.route("**/api/settings/voices", async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), problems: [KEY] } });
  });
  await loginAsSeed(page);
  await newVideoWithScript(page, "trứng chiên lá lốt");
  await expect(page.getByTestId("voice-problems")).toHaveCount(1);
  await expect(page.getByTestId("voice-problems")).toContainText(KEY);
  const first = page.getByTestId("scene").first();
  await openScene(first);
  await expect(first.getByTestId("scene-voice")).toBeVisible();
  await expect(first.getByTestId("scene-voice")).not.toContainText(KEY);

  // Eleven words with two banned ones on the screen, the same two read aloud: five warnings.
  const text = first.getByLabel("Chữ trên màn hình");
  await text.fill("Lá lốt chữa khỏi đau lưng thay thuốc bổ cho cả nhà");
  await text.blur();
  const voice = first.getByLabel("Lời đọc", { exact: true });
  await voice.fill("Lá lốt chữa khỏi đau lưng, ăn thay thuốc luôn nha");
  await voice.blur();
  const box = first.getByTestId("scene-warnings");
  await expect(box).toContainText("5 cảnh báo");

  // Opened again with five, the box starts folded to one line naming the fields.
  await page.reload();
  await openScene(first);
  await expect(box.getByTestId("scene-warnings-toggle")).toHaveAttribute("aria-expanded", "false");
  await expect(box.getByTestId("scene-warnings-summary")).toHaveText("ở chữ trên màn hình, lời đọc");
  await expect(box.getByTestId("scene-warning")).toHaveCount(0);

  await box.getByTestId("scene-warnings-toggle").click();
  const groups = box.getByTestId("scene-warning");
  await expect(groups).toHaveCount(2);
  const onScreen = groups.filter({ hasText: "Chữ trên màn hình" });
  await expect(onScreen).toContainText("Chữ có 12 từ, nên tối đa 10 từ");
  await expect(onScreen.getByTestId("scene-banned-words")).toHaveText(/Từ cấm:\s*chữa khỏi\s*thay thuốc/);
  await expect(onScreen.getByRole("button")).toHaveCount(1);
  const spoken = groups.filter({ hasText: "Lời đọc" });
  await expect(spoken.getByTestId("scene-banned-words")).toHaveText(/Từ cấm:\s*chữa khỏi\s*thay thuốc/);
  // One button per field: it puts the cursor in that field.
  await spoken.getByRole("button", { name: "Sửa lời đọc" }).click();
  await expect(voice).toBeFocused();
  await onScreen.getByRole("button", { name: "Sửa chữ" }).click();
  await expect(text).toBeFocused();

  await box.getByTestId("scene-warnings-toggle").click();
  await expect(groups).toHaveCount(0);
});

test("a title clip with a start time renders, and removing it asks for a photo again", async ({ page }) => {
  test.setTimeout(240_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau dền nấu theo cách này");

  const title = page.getByTestId("title-scene");
  const before = await title.getByTestId("scene-preview").getAttribute("src");
  // The title has a photo: the clip replaces it only after a confirmation.
  const media = title.getByLabel("Tải ảnh/video lên cho cảnh tiêu đề");
  await media.setInputFiles(makeClip());
  await page
    .getByRole("dialog")
    .filter({ hasText: "Video sẽ thay ảnh của cảnh này?" })
    .getByRole("button", { name: "Đổi" })
    .click();
  await expect(title.getByTestId("scene-video")).toBeVisible();
  await expect(title.getByTestId("scene-preview")).not.toHaveAttribute("src", before ?? "");
  // 3 s of clip minus the 0.2 s the title plays into its crossfade.
  await expect(title.getByLabel("Số giây")).toHaveValue("2.8");

  // Switching back to a photo asks first; cancelling keeps the clip.
  await media.setInputFiles(path.join(os.tmpdir(), `e2e-photo-${process.pid}.jpg`));
  const confirm = page.getByRole("dialog").filter({ hasText: "Ảnh sẽ thay video của cảnh này?" });
  await confirm.getByRole("button", { name: "Huỷ" }).click();
  await expect(title.getByTestId("scene-video")).toBeVisible();

  // "Cắt video": the two handles pick the part the scene plays; too short a part cannot be applied.
  await title.getByRole("button", { name: "Cắt video" }).click();
  const trim = page.getByRole("dialog", { name: "Cắt video cảnh tiêu đề" });
  const from = trim.getByRole("slider").first();
  await from.focus();
  for (let step = 0; step < 25; step++) {
    await from.press("ArrowRight");
  }
  await expect(trim.getByTestId("trim-problem")).toBeVisible();
  await expect(trim.getByRole("button", { name: "Áp dụng" })).toBeDisabled();
  for (let step = 0; step < 20; step++) {
    await from.press("ArrowLeft");
  }
  // 3 s of clip from 0.5 s, less the title's 0.2 s crossfade.
  await expect(trim.getByTestId("trim-range")).toContainText("cảnh dài 2,3 giây");
  await trim.getByRole("button", { name: "Áp dụng" }).click();
  await expect(trim).toHaveCount(0);
  await expect(title.getByLabel("Số giây")).toHaveValue("2.3");

  const start = title.getByLabel("Bắt đầu từ giây");
  await expect(start).toHaveValue("0.5");
  await start.fill("1,5");
  await start.blur();
  await expect(title.getByText("Video ngắn hơn cảnh, khung cuối sẽ đứng yên")).toBeVisible();

  // "Tốc độ clip": the scene keeps its seconds, and a clip too short at that speed warns instead of refusing.
  await title.getByRole("button", { name: "Cắt video" }).click();
  const speed = trim.getByRole("slider").last();
  await speed.focus();
  for (let step = 0; step < 4; step++) {
    await speed.press("ArrowRight");
  }
  await expect(trim.getByTestId("trim-speed")).toHaveText("2×");
  await expect(trim.getByTestId("trim-range")).toContainText("cảnh dài 2,3 giây");
  await expect(trim.getByTestId("trim-short")).toContainText("cảnh cần 5 giây clip");
  await trim.getByRole("button", { name: "Xem thử" }).click();
  await expect
    .poll(() => trim.getByTestId("trim-player").evaluate((video: HTMLVideoElement) => video.playbackRate))
    .toBe(2);
  await trim.getByRole("button", { name: "Áp dụng" }).click();
  await expect(trim).toHaveCount(0);
  await expect(title.getByLabel("Số giây")).toHaveValue("2.3");
  await expect(title.getByText("Ở tốc độ 2× video ngắn hơn cảnh, khung cuối sẽ đứng yên")).toBeVisible();

  await page.getByTestId("render-bar").getByRole("button", { name: "Render" }).click();
  await expect(page.getByTestId("video-status")).toHaveText("Chờ duyệt", { timeout: 120_000 });

  await title.getByRole("button", { name: "Xoá video" }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Xoá" }).click();
  await expect(title.getByTestId("scene-video")).toHaveCount(0);
  await expect(title.getByTestId("scene-no-preview")).toHaveText("Chưa có ảnh");
  await expect(page.getByTestId("render-bar").getByText("MP4 chưa cập nhật theo bản sửa")).toBeVisible();
});

test("AI model settings: set up an OpenAI-compatible provider, check it, and write a script with it", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.getByRole("menuitem", { name: "Cài đặt" }).click();
  // A tab clicked before /settings redirects to its first tab loses to that redirect.
  await expect(page).toHaveURL(/\/settings\/defaults$/);
  await page.getByRole("tab", { name: "AI và nguồn tư liệu" }).click();
  await expect(page).toHaveURL(/\/settings\/ai$/);
  // With nothing set, the team writes with Claude from the server's environment.
  const claude = page.getByTestId("provider-anthropic");
  await expect(claude.getByTestId("key-status")).toHaveText("Đang dùng key trong file .env của máy chủ");

  await page.getByRole("button", { name: /Tùy chỉnh \(chuẩn OpenAI\)/ }).click();
  const custom = page.getByTestId("provider-custom");
  await custom.getByLabel("API key Tùy chỉnh (chuẩn OpenAI)").fill("fake-openai-key");
  await custom.getByRole("button", { name: "Lưu key" }).click();
  await expect(custom.getByTestId("key-status")).toHaveText("Đã lưu, kết thúc bằng …-key");
  await custom.getByLabel("Base URL Tùy chỉnh (chuẩn OpenAI)").fill("http://127.0.0.1:8199/openai/v1");
  await custom.getByLabel("Model Tùy chỉnh (chuẩn OpenAI)").fill("fake-gpt-mini");
  await custom.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(page.getByText("Đã lưu Tùy chỉnh (chuẩn OpenAI)")).toBeVisible();
  await custom.getByRole("button", { name: "Kiểm tra kết nối" }).click();
  await expect(page.getByText("Kết nối được Tùy chỉnh (chuẩn OpenAI) (2 model)")).toBeVisible();
  await custom.getByRole("button", { name: "Dùng để viết kịch bản" }).click();
  await expect(page.getByText("Từ giờ kịch bản được viết bằng Tùy chỉnh (chuẩn OpenAI)")).toBeVisible();
  await expect(page.getByLabel("Nhà cung cấp đang dùng").locator("..")).toContainText(
    "Tùy chỉnh (chuẩn OpenAI), fake-gpt-mini",
  );

  await page.getByRole("menuitem", { name: "Video" }).click();
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await expect(dialog.getByTestId("llm-line")).toContainText("Viết bằng: Tùy chỉnh (chuẩn OpenAI), fake-gpt-mini");
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("xương khớp sau 50 tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  await expect(page.getByTestId("script-by")).toHaveText("Kịch bản viết bởi Tùy chỉnh (chuẩn OpenAI) · fake-gpt-mini");

  await page.getByRole("menuitem", { name: "Nhật ký job" }).click();
  await expect(page.locator(".ant-table-tbody .ant-table-row").first()).toContainText(
    "Tùy chỉnh (chuẩn OpenAI) · fake-gpt-mini",
  );
});

test("video settings: a member's defaults reach their new video, which then changes its own", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.getByRole("menuitem", { name: "Cài đặt" }).click();
  await page.getByRole("tab", { name: "Thiết lập mặc định" }).click();
  await expect(page).toHaveURL(/\/settings\/defaults$/);
  // The page opens on the signed-in member's own defaults: none saved yet, so nothing to set back.
  await expect(page.getByRole("button", { name: "Về mặc định gốc" })).toHaveCount(0);
  // Read-only until "Chỉnh sửa"; "Huỷ" drops what was changed.
  await expect(page.getByRole("slider", { name: "Tốc độ đọc" })).toHaveAttribute("aria-disabled", "true");
  await page.getByRole("button", { name: "Chỉnh sửa" }).click();
  await page.getByLabel("Chuyển cảnh").getByText("Trượt").click();
  await page.getByRole("button", { name: "Huỷ" }).click();
  // The radio's checked state, not .ant-segmented-item-selected: that class is left off while the thumb slides,
  // and the thumb sliding back as "Huỷ" disables the control may never finish.
  await expect(page.getByLabel("Chuyển cảnh").getByRole("radio", { name: "Trượt" })).not.toBeChecked();
  await page.getByRole("button", { name: "Chỉnh sửa" }).click();
  await page.getByLabel("Chuyển cảnh").getByText("Cắt thẳng").click();
  // The reading speed slider: three steps up from 1 make 1.15.
  const speed = page.getByRole("slider", { name: "Tốc độ đọc" });
  for (const shown of ["1,05", "1,10", "1,15"]) {
    await expect(speed).not.toHaveAttribute("aria-disabled", "true");
    await speed.focus();
    await speed.press("ArrowRight");
    await expect(page.getByText(`Tốc độ đọc: ${shown}×`)).toBeVisible();
  }
  await expect(page.getByTestId("audio-settings")).toContainText("Adam (mặc định)");
  // The volume sliders follow the mouse while dragged (they used to stay put), and save when let go.
  const volume = page.getByRole("slider", { name: "Âm lượng giọng" });
  await expect(volume).not.toHaveAttribute("aria-disabled", "true");
  const handle = await volume.boundingBox();
  const rail = await page.getByTestId("audio-settings").locator(".ant-slider-rail").nth(1).boundingBox();
  if (!handle || !rail) throw new Error("the voice volume slider is not on the page");
  await page.mouse.move(handle.x + handle.width / 2, handle.y + handle.height / 2);
  await page.mouse.down();
  await page.mouse.move(rail.x + rail.width / 2, handle.y + handle.height / 2, { steps: 10 });
  await expect(page.getByText("Âm lượng giọng: 50%")).toBeVisible();
  await page.mouse.up();
  await expect(volume).toHaveAttribute("aria-valuenow", "50");
  await page.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(page.getByText("Đã lưu mặc định của bạn")).toBeVisible();
  await expect(page.getByRole("button", { name: "Về mặc định gốc" })).toBeVisible();

  await page.getByRole("menuitem", { name: "Video" }).click();
  await newVideoWithScript(page, "xương khớp sau 50 tuổi");
  await openSetup(page);
  // A closed panel's controls are left out of role queries: open "Hình ảnh" to read its choice.
  await openPanel(page, "Hình ảnh");
  const motion = page.getByTestId("motion-settings");
  await expect(motion.getByLabel("Chuyển cảnh").getByRole("radio", { name: "Cắt thẳng" })).toBeChecked();
  // On the video's tab the speed is shown beside its slider, not in its label.
  await expect(page.getByTestId("audio-settings").getByTestId("slider-value").first()).toHaveText("1,15×");
  await expect(page.getByRole("slider", { name: "Tốc độ đọc" })).toHaveAttribute("aria-valuenow", "1.15");
  await openPanel(page, "Chữ & phụ đề");

  // The old preset boxes are gone: a member adds a team style, which the video picks at once.
  const preview = page.getByTestId("title-scene").getByTestId("scene-preview");
  const before = await preview.getAttribute("src");
  await expect(page.getByRole("radio", { name: "Kiểu Vàng" })).toHaveCount(0);
  await page.getByRole("button", { name: "Thêm kiểu" }).click();
  const editor = page.getByRole("dialog", { name: "Thêm kiểu hộp chữ" });
  await editor.getByLabel("Tên kiểu").fill("Tối");
  await editor.getByRole("radio", { name: "Kiểu nền Đen" }).click();
  await editor.getByLabel("Độ trong của kiểu").getByText("Hơi trong").click();
  await editor.getByRole("radio", { name: "Kiểu chữ Trắng" }).click();
  await editor.getByRole("button", { name: "Thêm kiểu" }).click();
  await expect(page.getByText("Đã thêm kiểu “Tối”")).toBeVisible();
  await expect(page.getByRole("radio", { name: "Kiểu Tối" })).toHaveAttribute("aria-checked", "true");
  await expect(preview).not.toHaveAttribute("src", before ?? "");
  // Black letters would vanish into the dark box: allowed, with a warning; yellow ones redraw the previews again.
  await page.getByRole("radio", { name: "Màu Đen" }).click();
  await expect(page.getByTestId("color-warning")).toContainText("Chữ khó đọc trên nền hộp này.");
  // The video's own colours no longer match the team style, which stays as it was.
  await expect(page.getByRole("radio", { name: "Kiểu Tối" })).toHaveAttribute("aria-checked", "false");
  const dark = await preview.getAttribute("src");
  await page.getByRole("radio", { name: "Màu Vàng" }).click();
  await expect(page.getByRole("radio", { name: "Màu Vàng" })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByTestId("color-warning")).toHaveCount(0);
  await expect(preview).not.toHaveAttribute("src", dark ?? "");
  // A box colour and an opacity of its own redraw them too.
  const yellow = await preview.getAttribute("src");
  await page.getByRole("radio", { name: "Nền Xanh dương" }).click();
  await expect(page.getByRole("radio", { name: "Nền Xanh dương" })).toHaveAttribute("aria-checked", "true");
  await expect(preview).not.toHaveAttribute("src", yellow ?? "");
  const blue = await preview.getAttribute("src");
  await page.getByLabel("Độ trong của hộp").getByText("Đặc").click();
  await expect(preview).not.toHaveAttribute("src", blue ?? "");
  // No background outlines the letters, in the box colour.
  const solid = await preview.getAttribute("src");
  await page.getByLabel("Độ trong của hộp").getByText("Không nền").click();
  await expect(page.getByRole("radio", { name: "Viền Xanh dương" })).toHaveAttribute("aria-checked", "true");
  await expect(preview).not.toHaveAttribute("src", solid ?? "");
  // Picking the style again brings its colours back; deleting it leaves the video's copy alone.
  await page.getByRole("radio", { name: "Kiểu Tối" }).click();
  await expect(page.getByRole("radio", { name: "Kiểu Tối" })).toHaveAttribute("aria-checked", "true");
  const styled = await preview.getAttribute("src");
  await page.getByRole("button", { name: "Xoá kiểu" }).click();
  await page.getByRole("button", { name: "Xoá", exact: true }).click();
  await expect(page.getByRole("radio", { name: "Kiểu Tối" })).toHaveCount(0);
  await expect(preview).toHaveAttribute("src", styled ?? "");
  // No box keeps the text colour and brings its own outline.
  await page.getByRole("radio", { name: "Kiểu Không hộp" }).click();
  await expect(page.getByRole("radio", { name: "Kiểu Không hộp" })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("radio", { name: "Màu Trắng" })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("radio", { name: "Viền Theo kiểu" })).toHaveAttribute("aria-checked", "true");
  // The title takes a look of its own, with the same controls; the scenes keep theirs.
  const titlePreview = page.getByTestId("title-scene").getByTestId("scene-preview");
  const scenePreview = page.getByTestId("scene").first().getByTestId("scene-preview");
  const outlinedTitle = await titlePreview.getAttribute("src");
  const outlinedScene = await scenePreview.getAttribute("src");
  await page.getByLabel("Chỉnh chữ cho").getByText("Tiêu đề").click();
  const follows = page.getByRole("checkbox", { name: "Tiêu đề giống các cảnh" });
  await expect(follows).toBeChecked();
  await expect(page.getByLabel("Phụ đề theo giọng đọc")).toHaveCount(0);
  // The box follows what the api saved, so it is clicked and then awaited.
  await follows.click();
  await expect(follows).not.toBeChecked();
  // It starts from the scenes' look, so nothing changes until a choice of its own.
  await expect(page.getByRole("radio", { name: "Kiểu Không hộp" })).toHaveAttribute("aria-checked", "true");
  await page.getByRole("radio", { name: "Màu Đỏ" }).click();
  await expect(page.getByRole("radio", { name: "Màu Đỏ" })).toHaveAttribute("aria-checked", "true");
  await expect(titlePreview).not.toHaveAttribute("src", outlinedTitle ?? "");
  await expect(scenePreview).toHaveAttribute("src", outlinedScene ?? "");
  // Following the scenes again drops the title's own look.
  await follows.click();
  await expect(follows).toBeChecked();
  await expect(titlePreview).toHaveAttribute("src", outlinedTitle ?? "");
  await page.getByLabel("Chỉnh chữ cho").getByText("Các cảnh").click();

  // Captions need narration.
  await page.getByRole("switch", { name: "Đọc lời từng cảnh" }).click();
  await expect(page.getByLabel("Phụ đề theo giọng đọc").locator("input").first()).toBeDisabled();
  await expect(page.getByText("Cần bật giọng đọc.")).toBeVisible();
});

test("stock clips: pick a vertical clip for a scene, and a source turned off leaves the picker", async ({ page }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("canxi cho người lớn tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);

  const scene = page.getByTestId("scene").first();
  await openScene(scene);
  await scene.getByRole("button", { name: "Chọn từ kho" }).click();
  await page.getByRole("menuitem", { name: "Kho ảnh/video miễn phí" }).click();
  const picker = page.getByRole("dialog", { name: "Chọn từ kho ảnh/video" });
  await picker.getByText("Video", { exact: true }).click();
  // Pixabay offers clips too, Openverse does not.
  await expect(picker.getByLabel("Nguồn video")).toContainText("Pexels");
  await expect(picker.getByLabel("Nguồn video")).not.toContainText("Openverse");
  await expect(picker.getByTestId("clip-hit")).toHaveCount(3);
  await picker.getByRole("button", { name: "Chọn video 2" }).click();
  await expect(picker).toBeHidden({ timeout: 30_000 });
  await expect(scene.getByTestId("scene-video")).toBeVisible();
  const videoUrl = page.url();

  await page.getByRole("menuitem", { name: "Cài đặt" }).click();
  await expect(page).toHaveURL(/\/settings\/defaults$/);
  await page.getByRole("tab", { name: "AI và nguồn tư liệu" }).click();
  await expect(page).toHaveURL(/\/settings\/ai$/);
  await page.getByRole("switch", { name: "Bật Pexels" }).click();
  await expect(page.getByRole("switch", { name: "Bật Pexels" })).not.toBeChecked();
  // A key pasted here is stored encrypted and only its last characters come back.
  const pixabayKey = page.getByTestId("key-pixabay");
  await expect(pixabayKey.getByTestId("key-status")).toHaveText("Đang dùng key trong file .env của máy chủ");
  await pixabayKey.getByRole("button", { name: "Dán key mới" }).click();
  await pixabayKey.getByLabel("API key Pixabay").fill("fake-pixabay-key");
  await pixabayKey.getByRole("button", { name: "Lưu key" }).click();
  await expect(pixabayKey.getByTestId("key-status")).toHaveText("Đã lưu, kết thúc bằng …-key");
  // The team's settings say who changed them last, and their history never shows a key, only its last characters.
  const stockSection = page.getByTestId("group-stock");
  await expect(stockSection.getByTestId("last-edit")).toContainText(`Sửa lần cuối bởi ${SEED.name}`);
  await page.getByTestId("history-stock").getByRole("button", { name: "Lịch sử" }).click();
  const history = page.getByRole("dialog", { name: "Lịch sử: Kho ảnh và video miễn phí" });
  await expect(history.getByTestId("edit-history-entry")).toHaveCount(2);
  await expect(history).toContainText("Khoá (Pixabay): đã thêm khoá …-key");
  await expect(history).toContainText("Hiện trong hộp chọn (Pexels): Bật → Tắt");
  await expect(history).not.toContainText("fake-pixabay-key");
  await page.keyboard.press("Escape");
  // The ElevenLabs key for narration is pasted on the same page.
  const voiceKey = page.getByTestId("key-elevenlabs");
  await voiceKey.getByRole("button", { name: "Dán key mới" }).click();
  await voiceKey.getByLabel("API key ElevenLabs").fill("fake-elevenlabs-key");
  await voiceKey.getByRole("button", { name: "Lưu key" }).click();
  await expect(voiceKey.getByTestId("key-status")).toHaveText("Đã lưu, kết thúc bằng …-key");
  await expect(page.getByTestId("source-elevenlabs")).toContainText("Sẵn sàng");
  await page.goto(videoUrl);
  await openScene(page.getByTestId("scene").nth(1));
  await page.getByTestId("scene").nth(1).getByRole("button", { name: "Chọn từ kho" }).click();
  await page.getByRole("menuitem", { name: "Kho ảnh/video miễn phí" }).click();
  await expect(picker.getByLabel("Nguồn ảnh")).not.toContainText("Pexels");
});

test("video defaults: only the member's own, saved and set back to the app's built-in ones", async ({ page }) => {
  await loginAsSeed(page);
  await page.goto("/settings/defaults");
  // A tab of the member's own: the menu says so, the page has no team level ("Của nhóm").
  await expect(page.getByRole("tab", { name: "Của tôi", exact: true })).toBeVisible();
  await expect(page.getByText("Của nhóm")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Về mặc định gốc" })).toHaveCount(0);
  await page.getByRole("button", { name: "Chỉnh sửa" }).click();
  await page.getByLabel("Chuyển cảnh").getByText("Cắt thẳng").click();
  await page.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(page.getByRole("button", { name: "Về mặc định gốc" })).toBeVisible();
  await expect(page.getByLabel("Chuyển cảnh").getByRole("radio", { name: "Cắt thẳng" })).toBeChecked();

  await page.getByRole("button", { name: "Về mặc định gốc" }).click();
  await page.getByRole("tooltip").getByRole("button", { name: "Về mặc định gốc" }).click();
  await expect(page.getByRole("button", { name: "Về mặc định gốc" })).toHaveCount(0);
  await expect(page.getByLabel("Chuyển cảnh").getByRole("radio", { name: "Cắt thẳng" })).not.toBeChecked();
});

test("text settings from an api without the colour options still open, on Theo kiểu", async ({ page }) => {
  // An api older than the page (e.g. not restarted after an update) leaves the new colours out.
  await page.route(/\/api\/settings\/my-video-defaults$/, async (route) => {
    const response = await route.fetch();
    const older = await response.json();
    delete older.box_color;
    delete older.accent_color;
    await route.fulfill({ response, json: older });
  });
  await loginAsSeed(page);
  await page.goto("/settings/defaults");
  const text = page.getByTestId("text-settings");
  await expect(text.getByRole("radio", { name: "Nền Theo kiểu" })).toHaveAttribute("aria-checked", "true");
  await expect(text.getByRole("radio", { name: "Đánh dấu Theo kiểu" })).toHaveAttribute("aria-checked", "true");
});

test("text size: a smaller size on Thiết lập redraws the scenes' previews, the title on its own", async ({ page }) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  const scenePreview = page.getByTestId("scene").first().getByTestId("scene-preview");
  const titlePreview = page.getByTestId("title-scene").getByTestId("scene-preview");
  const [sceneBefore, titleBefore] = [await scenePreview.getAttribute("src"), await titlePreview.getAttribute("src")];
  await openSetup(page);
  await openPanel(page, "Chữ & phụ đề");
  const text = page.getByTestId("text-settings");
  await text.getByLabel("Cỡ chữ", { exact: true }).getByText("Nhỏ", { exact: true }).click();
  await expect(scenePreview).not.toHaveAttribute("src", sceneBefore ?? "");

  await text.getByText("Tiêu đề", { exact: true }).click();
  await text.getByLabel("Cỡ chữ tiêu đề", { exact: true }).getByText("Vừa", { exact: true }).click();
  await expect(titlePreview).not.toHaveAttribute("src", titleBefore ?? "");
});

test("text case: keeping the text as typed redraws the scenes' previews, and the title has its own", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau mầm trồng tại nhà");
  const scenePreview = page.getByTestId("scene").first().getByTestId("scene-preview");
  const titlePreview = page.getByTestId("title-scene").getByTestId("scene-preview");
  const [sceneBefore, titleBefore] = [await scenePreview.getAttribute("src"), await titlePreview.getAttribute("src")];
  await openSetup(page);
  await openPanel(page, "Chữ & phụ đề");
  const text = page.getByTestId("text-settings");
  const sceneCase = text.getByLabel("Dạng chữ", { exact: true });
  // Capitals, the original template, until a member chooses otherwise.
  await expect(sceneCase.getByRole("radio", { name: "Viết hoa toàn bộ" })).toBeChecked();
  await sceneCase.getByText("Giữ nguyên như đã nhập", { exact: true }).click();
  await expect(scenePreview).not.toHaveAttribute("src", sceneBefore ?? "");
  await expect(titlePreview).toHaveAttribute("src", titleBefore ?? "");

  await text.getByText("Tiêu đề", { exact: true }).click();
  const titleCase = text.getByLabel("Dạng chữ tiêu đề", { exact: true });
  await expect(titleCase.getByRole("radio", { name: "Viết hoa toàn bộ" })).toBeChecked();
  await titleCase.getByText("Giữ nguyên như đã nhập", { exact: true }).click();
  await expect(titlePreview).not.toHaveAttribute("src", titleBefore ?? "");
  // Saved with the video: a reload keeps both choices.
  await page.reload();
  await openSetup(page);
  await expect(
    text.getByLabel("Dạng chữ", { exact: true }).getByRole("radio", { name: "Giữ nguyên như đã nhập" }),
  ).toBeChecked();
});

/** A dialog's box once its zoom-in has finished, so what is measured or dragged is where it stays. */
async function settledBox(page: Page, locator: ReturnType<Page["locator"]>) {
  await expect(page.locator('.ant-modal[class*="zoom"]')).toHaveCount(0);
  return locator.boundingBox();
}

test("drag a scene's text box inside the safe zone, for that scene or every scene, and move the title", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "xương khớp sau 50 tuổi");
  const first = page.getByTestId("scene").first();
  const second = page.getByTestId("scene").nth(1);
  const firstPreview = first.getByTestId("scene-preview");
  const secondPreview = second.getByTestId("scene-preview");
  const firstBefore = await firstPreview.getAttribute("src");
  const secondBefore = await secondPreview.getAttribute("src");

  // Dragged far up, the box stops at the top of the safe zone (y 290), clear of the platform's top bar.
  await openScene(first);
  await first.getByRole("button", { name: "Vị trí chữ" }).click();
  const dialog = page.getByRole("dialog", { name: "Vị trí chữ của cảnh" });
  const box = dialog.getByTestId("position-box");
  await expect(box).toBeVisible();
  await expect(box).toHaveAttribute("aria-valuetext", /^x 540, /);
  const start = await settledBox(page, box);
  const grab = [(start?.x ?? 0) + (start?.width ?? 0) / 2, (start?.y ?? 0) + (start?.height ?? 0) / 2];
  await page.mouse.move(grab[0], grab[1]);
  await page.mouse.down();
  await page.mouse.move(grab[0], grab[1] - 260, { steps: 8 });
  await page.mouse.up();
  const frame = await dialog.getByTestId("position-frame").boundingBox();
  const moved = await box.boundingBox();
  expect(Math.abs((moved?.y ?? 0) - (frame?.y ?? 0) - 72.5)).toBeLessThanOrEqual(1); // 290 px at a quarter size
  await dialog.getByRole("button", { name: "Lưu cho cảnh này" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(firstPreview).not.toHaveAttribute("src", firstBefore ?? "");
  await expect(secondPreview).toHaveAttribute("src", secondBefore ?? "");
  await expect(first.getByRole("button", { name: "Vị trí chữ (riêng)" })).toBeVisible();

  // The arrow keys move it too; "Lưu cho mọi cảnh" moves the scenes without a place of their own.
  await openScene(second);
  await second.getByRole("button", { name: "Vị trí chữ" }).click();
  const secondBox = page.getByRole("dialog", { name: "Vị trí chữ của cảnh" }).getByTestId("position-box");
  await expect(secondBox).toBeVisible();
  await secondBox.focus();
  for (let step = 0; step < 30; step += 1) {
    await page.keyboard.press("ArrowDown");
  }
  await page.getByRole("button", { name: "Lưu cho mọi cảnh" }).click();
  await expect(secondPreview).not.toHaveAttribute("src", secondBefore ?? "");
  await openScene(first);
  const firstOwn = await firstPreview.getAttribute("src");
  await expect(first.getByRole("button", { name: "Vị trí chữ (riêng)" })).toBeVisible();
  expect(await firstPreview.getAttribute("src")).toBe(firstOwn);

  // Giving the scene's own place back makes it follow the video's.
  await first.getByRole("button", { name: "Vị trí chữ (riêng)" }).click();
  await page.getByRole("button", { name: "Bỏ vị trí riêng của cảnh này" }).click();
  await expect(first.getByRole("button", { name: "Vị trí chữ (riêng)" })).toHaveCount(0);

  // The title moves only up and down.
  const title = page.getByTestId("title-scene");
  const titleBefore = await title.getByTestId("scene-preview").getAttribute("src");
  await openScene(title);
  await title.getByRole("button", { name: "Vị trí chữ" }).click();
  const titleBox = page.getByRole("dialog", { name: "Vị trí chữ cảnh tiêu đề" }).getByTestId("position-box");
  await expect(titleBox).toBeVisible();
  // Placed once its image has loaded: the title starts 290 down, centred across (x 539 or 540, as its width is
  // odd or even). Its place is read from the box's value, not from the screen.
  await expect(titleBox).toHaveAttribute("aria-valuetext", /^x 5(39|40), y [345]\d\d$/);
  const [centredX, centredY] = ((await titleBox.getAttribute("aria-valuetext")) ?? "").match(/\d+/g)!.map(Number);
  await titleBox.focus();
  await page.keyboard.press("ArrowLeft");
  await page.keyboard.press("ArrowDown");
  // Left does nothing, down moves it one step (10 frame pixels).
  await expect(titleBox).toHaveAttribute("aria-valuetext", `x ${centredX}, y ${centredY + 10}`);
  await page.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(title.getByTestId("scene-preview")).not.toHaveAttribute("src", titleBefore ?? "");
});

test("each member sees who else has the video open, and whether they are editing it", async ({ page, browser }) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await addUser(page, "binh@doi.vn", "Trần Thị Bình", "tam-thoi-123");
  await page.goto("/videos");
  await page.getByRole("button", { name: "Tạo video" }).click();
  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await dialog.getByLabel("Chủ đề", { exact: true }).fill("xương khớp sau 50 tuổi");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  await jobFinished(page);
  // A draft opens in "Chỉnh sửa"; nobody else is here yet.
  await expect(page.getByRole("button", { name: "Xong" })).toBeVisible();
  await expect(page.getByTestId("presence")).toHaveCount(0);

  const binh = await (await browser.newContext({ baseURL: "http://localhost:3100", locale: "vi-VN" })).newPage();
  await login(binh, "binh@doi.vn", "tam-thoi-123");
  await binh.getByLabel("Mật khẩu mới", { exact: true }).fill("binh-moi-1234");
  await binh.getByLabel("Nhập lại mật khẩu mới").fill("binh-moi-1234");
  await binh.getByRole("button", { name: "Lưu mật khẩu mới" }).click();
  await expect(binh).toHaveURL(/\/videos$/);
  await binh.goto(new URL(page.url()).pathname);
  await binh.getByRole("button", { name: "Xong" }).click();

  // Each sees the other within one report (10 s); An is editing, Bình only looking.
  const later = { timeout: 15_000 };
  await expect(binh.getByLabel(`${SEED.name} đang chỉnh sửa`)).toBeVisible(later);
  await expect(page.getByLabel("Trần Thị Bình đang xem")).toBeVisible(later);

  // Bình starts editing too: told that An is already editing, but not stopped.
  await binh.getByRole("button", { name: "Chỉnh sửa" }).click();
  await expect(binh.getByText("An đang chỉnh sửa video này.", { exact: false })).toBeVisible();
  await expect(binh.getByRole("button", { name: "Xong" })).toBeVisible();
  await expect(page.getByLabel("Trần Thị Bình đang chỉnh sửa")).toBeVisible(later);

  // Closing the tab leaves at once rather than after the 30 s time-out.
  await binh.close();
  await expect(page.getByTestId("presence")).toHaveCount(0, later);
});

test("video page: one poll at a time, none while the tab is hidden, and the menu prefetches no pages", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "rau xanh cho người lớn tuổi");
  const address = page.url();

  // The menu's pages are not rendered ahead: each prefetch is a server render through the slow web worker.
  const prefetched: string[] = [];
  page.on("request", (request) => {
    if (request.headers()["next-router-prefetch"]) {
      prefetched.push(request.url());
    }
  });
  await page.goto(address);
  await expect(page.getByTestId("title-scene")).toBeVisible();
  await page.waitForTimeout(3000);
  expect(prefetched).toEqual([]);

  // An answer slower than the 2.5 s refresh: the next poll waits for it instead of piling up.
  let polls = 0;
  let waiting = 0;
  let mostWaiting = 0;
  await page.route(/\/api\/videos\/\d+$/, async (route) => {
    if (route.request().method() !== "GET") {
      return route.continue();
    }
    polls += 1;
    waiting += 1;
    mostWaiting = Math.max(mostWaiting, waiting);
    await new Promise((resolve) => setTimeout(resolve, 4000));
    const response = await route.fetch();
    waiting -= 1;
    await route.fulfill({ response });
  });
  await page.waitForTimeout(12_000);
  expect(polls).toBeGreaterThanOrEqual(2);
  expect(mostWaiting).toBe(1);
  await page.unrouteAll({ behavior: "wait" });

  // A hidden tab stops asking; coming back asks at once.
  const setHidden = (hidden: boolean) =>
    page.evaluate((value) => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => value });
      document.dispatchEvent(new Event("visibilitychange"));
    }, hidden);
  await setHidden(true);
  await page.waitForTimeout(3000);
  let hiddenPolls = 0;
  page.on("request", (request) => {
    if (/\/api\/videos\/\d+$/.test(request.url()) && request.method() === "GET") {
      hiddenPolls += 1;
    }
  });
  await page.waitForTimeout(6000);
  expect(hiddenPolls).toBe(0);
  await Promise.all([
    page.waitForRequest((request) => /\/api\/videos\/\d+$/.test(request.url()) && request.method() === "GET", {
      timeout: 1500,
    }),
    setHidden(false),
  ]);
});

test("30-day plan: the plan prompt's history puts back the app's default", async ({ page }) => {
  await loginAsSeed(page);
  await page.getByRole("menuitem", { name: "Kho kiến thức" }).click();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  const plan = health.getByTestId("plan-tab");
  await plan.getByRole("button", { name: "Prompt kế hoạch" }).click();
  const prompt = plan.getByLabel("Prompt kế hoạch");
  const original = await prompt.inputValue();
  await prompt.fill("Lên 30 ngày ý tưởng cho [Chủ đề nhóm]");
  await plan.getByRole("button", { name: "Lưu", exact: true }).click();
  await expect(page.getByText("Đã lưu prompt kế hoạch")).toBeVisible();
  await expect(plan.getByRole("button", { name: "Khôi phục mặc định" })).toHaveCount(0);

  await plan.getByRole("button", { name: "Lịch sử" }).click();
  const history = page.getByRole("dialog", { name: "Lịch sử: Prompt kế hoạch" });
  await expect(history.getByTestId("edit-history-entry")).toHaveCount(1);
  await history
    .getByTestId("edit-history-version")
    .filter({ hasText: "Bản mặc định của app" })
    .getByRole("button", { name: "Khôi phục bản này" })
    .click();
  await page.getByRole("dialog", { name: "Khôi phục bản này?" }).getByRole("button", { name: "Khôi phục" }).click();
  await expect(prompt).toHaveValue(original);
  await expect(history.getByTestId("edit-history-entry")).toHaveCount(2);
});

test("30-day plan: an idea added for today becomes a video, linked both ways", async ({ page }) => {
  await loginAsSeed(page);
  // The banner shows the plans of the member's own groups only: those their Pages post.
  await connectFacebook(page);
  await page.getByRole("menuitem", { name: "Quản lý kênh" }).click();
  await page.getByRole("link", { name: "Trang Dưỡng Sinh" }).click();
  await page.getByRole("tab", { name: "Lịch đăng" }).click();
  const queue = page.getByRole("tabpanel", { name: "Lịch đăng" }).getByTestId("page-queue");
  await chooseOption(page, queue.getByLabel("Nhóm chủ đề của Trang Dưỡng Sinh"), "Sức khỏe");
  await expect(queue).toContainText("Theo giờ đăng của nhóm chủ đề (giờ Việt Nam).");
  await page.getByRole("menuitem", { name: "Kho kiến thức" }).click();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  const plan = health.getByTestId("plan-tab");
  await expect(plan.getByLabel("Prompt kế hoạch")).toHaveCount(0);

  // Day 1 is today in Vietnam.
  await plan.getByRole("button", { name: "Thiết lập" }).click();
  await plan.getByPlaceholder("Chọn ngày 1").fill(vietnamDate(0));
  await page.keyboard.press("Enter");
  await plan.getByTestId("plan-settings").getByRole("button", { name: "Lưu" }).click();
  await expect(plan.getByTestId("plan-today")).toHaveText("Hôm nay là ngày 1/30");

  // A day opens in a drawer, where its ideas are added and worked on.
  await plan.getByRole("button", { name: "Chọn ngày 1", exact: true }).click();
  await page.getByRole("button", { name: "Thêm ý tưởng ngày 1", exact: true }).click();
  const add = page.getByRole("dialog", { name: "Thêm ý tưởng ngày 1" });
  await add.getByLabel("Chủ đề").fill("5 món sáng giúp ổn định huyết áp");
  await add.getByLabel("Nỗi đau người xem").fill("Sợ tai biến khi huyết áp lên xuống");
  await add.getByLabel("Góc hook").fill("Bỏ muối rồi vẫn chóng mặt?");
  await add.getByRole("button", { name: "Thêm" }).click();
  const idea = page.getByTestId("plan-day-panel").getByTestId("plan-idea");
  await expect(idea).toContainText("5 món sáng giúp ổn định huyết áp");
  await expect(idea).toContainText("Ý tưởng");

  await page.goto("/videos");
  await expect(page.getByTestId("plan-banner")).toHaveText(/ngày 1: hôm nay còn 1\/1 video/);
  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  await plan.getByRole("button", { name: "Chọn ngày 1", exact: true }).click();
  await idea.getByRole("link", { name: "Tạo video" }).click();

  const dialog = page.getByRole("dialog", { name: "Tạo video" });
  await expect(dialog.getByTestId("picked-idea")).toContainText("Theo kế hoạch, ngày 1");
  await expect(dialog.getByLabel("Chủ đề", { exact: true })).toHaveValue("5 món sáng giúp ổn định huyết áp");
  await dialog.getByRole("button", { name: "Viết kịch bản" }).click();
  const planIdea = page.getByTestId("plan-idea-card");
  await expect(planIdea).toContainText("Nỗi đau: Sợ tai biến khi huyết áp lên xuống");
  // The idea is one line; the topic, maker and tags open under it.
  await expect(page.getByTestId("video-kind-line")).toBeHidden();
  await planIdea.getByRole("button", { name: "Chi tiết" }).click();
  await expect(page.getByTestId("video-kind-line")).toContainText("tạo bởi");
  await planIdea.getByRole("button", { name: "Thu gọn" }).click();
  await expect(page.getByTestId("video-kind-line")).toBeHidden();

  await page.goto("/videos");
  await expect(page.getByTestId("plan-banner")).toHaveText(/đã làm đủ 1 video hôm nay/);
  await page.goto("/knowledge");
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  await plan.getByRole("button", { name: "Chọn ngày 1", exact: true }).click();
  await expect(idea).toContainText(/Đã tạo video|Đã viết kịch bản/);
  await expect(idea.getByRole("link", { name: /Mở video/ })).toBeVisible();
});

test("30-day plan: 2 ideas a day, and each idea is edited from its Sửa button", async ({ page }) => {
  await loginAsSeed(page);
  await page.getByRole("menuitem", { name: "Kho kiến thức" }).click();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  const plan = health.getByTestId("plan-tab");

  // Pages post 1-2 videos a day: 2 is accepted and kept.
  await plan.getByRole("button", { name: "Thiết lập" }).click();
  const perDay = plan.getByLabel("Số ý tưởng mỗi ngày");
  await perDay.fill("2");
  await plan.getByTestId("plan-settings").getByRole("button", { name: "Lưu" }).click();
  await expect(plan.getByTestId("plan-settings")).toBeHidden();
  await page.reload();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  await plan.getByRole("button", { name: "Thiết lập" }).click();
  await expect(perDay).toHaveValue("2");
  await plan.getByTestId("plan-settings").getByRole("button", { name: "Huỷ" }).click();
  await plan.getByRole("button", { name: "Chọn ngày 5" }).click();

  // Two ideas on day 5, typed in; the day says nothing about being short.
  for (const topic of ["Uống nước ấm buổi sáng", "Đi bộ sau bữa tối"]) {
    await page.getByRole("button", { name: "Thêm ý tưởng ngày 5", exact: true }).click();
    const add = page.getByRole("dialog", { name: "Thêm ý tưởng ngày 5" });
    await add.getByLabel("Chủ đề").fill(topic);
    await add.getByRole("button", { name: "Thêm" }).click();
    await expect(add).toBeHidden();
  }
  const day = page.getByTestId("plan-day-panel");
  await expect(page.getByTestId("plan-day-title")).toContainText("Ngày 5");
  await expect(day.getByTestId("plan-idea")).toHaveCount(2);
  await expect(day).not.toContainText("nên có");

  // "Sửa" is on every card without hovering, in "Gọn" too.
  const second = day.getByTestId("plan-idea").filter({ hasText: "Đi bộ sau bữa tối" });
  await expect(day.getByRole("button", { name: "Sửa" })).toHaveCount(2);
  const filters = page.getByTestId("plan-filters");
  await filters.getByText("Gọn", { exact: true }).click();
  await expect(day.getByRole("button", { name: "Sửa" })).toHaveCount(2);
  await filters.getByText("Đầy đủ", { exact: true }).click();
  // The text itself is not editable any more: one way to edit.
  await expect(day.getByRole("button", { name: /Sửa chủ đề/ })).toHaveCount(0);

  // "Huỷ" leaves the idea as it was and asks nothing of the server.
  let patches = 0;
  page.on("request", (request) => {
    if (/\/api\/plans\/items\/\d+$/.test(request.url()) && request.method() === "PATCH") patches += 1;
  });
  await second.getByRole("button", { name: "Sửa" }).click();
  const edit = page.getByRole("dialog", { name: "Sửa ý tưởng" });
  await expect(edit.getByLabel("Chủ đề")).toHaveValue("Đi bộ sau bữa tối");
  await edit.getByLabel("Chủ đề").fill("Không lưu");
  await edit.getByRole("button", { name: "Huỷ" }).click();
  // Typing is not dropped without asking.
  await page
    .locator(".ant-modal-confirm")
    .filter({ hasText: "Bỏ các thay đổi chưa lưu?" })
    .getByRole("button", { name: "Bỏ thay đổi" })
    .click();
  await expect(edit).toBeHidden();
  await expect(second).toContainText("Đi bộ sau bữa tối");
  expect(patches).toBe(0);

  // An error from the server shows in the form, which stays open.
  await second.getByRole("button", { name: "Sửa" }).click();
  await expect(edit.getByLabel("Chủ đề")).toHaveValue("Đi bộ sau bữa tối");
  await edit.getByLabel("Chủ đề").fill("Uống nước ấm buổi sáng");
  await edit.getByRole("button", { name: "Lưu" }).click();
  await expect(edit.getByRole("alert")).toContainText("Kế hoạch đã có chủ đề này");
  await expect(edit).toBeVisible();

  // "Lưu" saves the four fields in one request.
  await edit.getByLabel("Chủ đề").fill("Đi bộ 15 phút sau bữa tối");
  await edit.getByLabel("Nhóm nỗi đau").fill("Tiêu hoá");
  await edit.getByLabel("Nỗi đau người xem").fill("Đầy bụng khó ngủ");
  await edit.getByLabel("Góc hook").fill("Nằm ngay sau ăn là sai");
  patches = 0;
  await edit.getByRole("button", { name: "Lưu" }).click();
  await expect(edit).toBeHidden();
  expect(patches).toBe(1);
  const edited = day.getByTestId("plan-idea").filter({ hasText: "Đi bộ 15 phút sau bữa tối" });
  await expect(edited).toContainText("Tiêu hoá");
  await expect(edited).toContainText("Đầy bụng khó ngủ");
  await expect(edited).toContainText("Nằm ngay sau ăn là sai");

  // Closing the drawer keeps the page where it was; the day's chips show the edit.
  const scrolled = await page.evaluate(() => window.scrollY);
  // Scoped to the day's drawer: the plan's other drawers ("Thêm ý tưởng vào Backlog") have a "Đóng" too.
  await page.getByTestId("plan-day-drawer").getByRole("button", { name: "Đóng" }).click();
  await expect(day).toBeHidden();
  expect(await page.evaluate(() => window.scrollY)).toBe(scrolled);
  await expect(
    plan.getByTestId("plan-day-5").getByTestId("plan-chip").filter({ hasText: "Đi bộ 15 phút" }),
  ).toHaveCount(1);
});

/** "dd/mm/yyyy" of today in Vietnam, moved by `days`; with the short weekday the calendar shows ("CN 08/11"). */
function vietnamDate(days: number): string {
  return vietnamDay(days).full;
}

function vietnamDay(days: number): { full: string; short: string; cell: string; long: string } {
  const [year, month, day] = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Ho_Chi_Minh" })
    .format(new Date())
    .split("-")
    .map(Number);
  const date = new Date(Date.UTC(year, month - 1, day + days));
  const pad = (n: number) => String(n).padStart(2, "0");
  const short = `${pad(date.getUTCDate())}/${pad(date.getUTCMonth() + 1)}`;
  const weekday = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"][date.getUTCDay()];
  const long = ["Chủ nhật", "Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy"][date.getUTCDay()];
  return { full: `${short}/${date.getUTCFullYear()}`, short, cell: `${weekday} ${short}`, long: `${long}, ${short}` };
}

test("30-day plan: weeks of days, today's ideas on top, and settings saved together", async ({ page }) => {
  await loginAsSeed(page);
  await page.getByRole("menuitem", { name: "Kho kiến thức" }).click();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  const plan = health.getByTestId("plan-tab");
  await expect(plan.getByTestId("plan-strip")).toHaveCount(0);
  await expect(plan.getByTestId("plan-legend")).toContainText("Đã hẹn giờ");

  // Thiết lập: "Huỷ" drops what was changed, "Lưu" sends the changed fields once.
  let patches = 0;
  page.on("request", (request) => {
    if (/\/api\/plans\/\d+$/.test(request.url()) && request.method() === "PATCH") patches += 1;
  });
  const settings = plan.getByTestId("plan-settings");
  await plan.getByRole("button", { name: "Thiết lập" }).click();
  const perDay = settings.getByLabel("Số ý tưởng mỗi ngày");
  const before = await perDay.inputValue();
  await perDay.fill(before === "3" ? "4" : "3");
  await settings.getByRole("button", { name: "Huỷ" }).click();
  await expect(settings).toBeHidden();
  await plan.getByRole("button", { name: "Thiết lập" }).click();
  await expect(perDay).toHaveValue(before);
  expect(patches).toBe(0);

  // Today is day 7.
  await settings.getByPlaceholder("Chọn ngày 1").fill(vietnamDate(-6));
  await page.keyboard.press("Enter");
  await perDay.fill("3");
  await settings.getByLabel("Mục tiêu video").fill("12");
  await settings.getByRole("button", { name: "Lưu" }).click();
  await expect(settings).toBeHidden();
  expect(patches).toBe(1);
  await expect(plan.getByTestId("plan-verdict")).toContainText("/12 video");

  // The calendar: day 7 is today, with its weekday and date; a day opens in a drawer only when picked.
  const seventh = plan.getByTestId("plan-day-7");
  await expect(seventh).toContainText(vietnamDay(0).cell);
  await expect(seventh).toContainText("Hôm nay");
  const dayPanel = page.getByTestId("plan-day-panel");
  const dayTitle = page.getByTestId("plan-day-title");
  await expect(dayPanel).toHaveCount(0);
  await plan.getByRole("button", { name: "Chọn ngày 7" }).click();
  await expect(dayTitle).toHaveText(`Ngày 7 — ${vietnamDay(0).long}`);
  await page.getByTestId("plan-day-drawer").getByRole("button", { name: "Đóng" }).click();
  await expect(dayPanel).toBeHidden();
  await expect(plan.getByTestId("plan-week-2")).toContainText(
    `Tuần 2, ${vietnamDay(1).short} – ${vietnamDay(7).short}`,
  );

  // An empty day offers "+ Thêm ý"; the idea lands on that day, which is then shown.
  await plan.getByRole("button", { name: "Thêm ý ngày 12" }).click();
  const add = page.getByRole("dialog", { name: "Thêm ý tưởng ngày 12" });
  await add.getByLabel("Chủ đề").fill("Ngủ trưa 20 phút cho tim khoẻ");
  await add.getByRole("button", { name: "Thêm" }).click();
  await expect(add).toBeHidden();
  await expect(plan.getByTestId("plan-day-12").getByTestId("plan-chip")).toHaveText(/Ngủ trưa 20 phút/);
  await expect(dayTitle).toHaveText(`Ngày 12 — ${vietnamDay(5).long}`);
  await expect(dayPanel.getByTestId("plan-idea")).toHaveCount(1);
  await expect(plan.getByTestId("plan-week-2")).toContainText("1 ý tưởng, 0 đã làm, 0 đã lên lịch");

  // Another day opens in the drawer in its place.
  await page.getByTestId("plan-day-drawer").getByRole("button", { name: "Đóng" }).click();
  await plan.getByRole("button", { name: "Chọn ngày 13" }).click();
  await expect(dayTitle).toContainText("Ngày 13");
  await expect(dayPanel).toContainText("Chưa có ý tưởng");
  await page.getByTestId("plan-day-drawer").getByRole("button", { name: "Đóng" }).click();

  // Dragging a chip onto another day moves the idea there.
  await plan.getByTestId("plan-day-12").getByTestId("plan-chip").dragTo(plan.getByTestId("plan-day-13"));
  await expect(plan.getByTestId("plan-day-13").getByTestId("plan-chip")).toHaveText(/Ngủ trưa 20 phút/);
  await expect(plan.getByTestId("plan-day-12").getByTestId("plan-chip")).toHaveCount(0);

  // Today's strip lists today's ideas with their next step and "Sửa".
  const strip = plan.getByTestId("plan-today-strip");
  await expect(plan.getByTestId("plan-today")).toHaveText("Hôm nay là ngày 7/30");
  await plan.getByRole("button", { name: "Chọn ngày 7" }).click();
  await page.getByRole("button", { name: "Thêm ý tưởng ngày 7", exact: true }).click();
  const addToday = page.getByRole("dialog", { name: "Thêm ý tưởng ngày 7" });
  await addToday.getByLabel("Chủ đề").fill("Uống trà gừng sau bữa sáng");
  await addToday.getByRole("button", { name: "Thêm" }).click();
  const todayIdea = strip.getByTestId("plan-today-idea").filter({ hasText: "Uống trà gừng sau bữa sáng" });
  await expect(todayIdea).toContainText("Ý tưởng");
  await expect(todayIdea.getByRole("link", { name: "Tạo video" })).toBeVisible();
  await expect(todayIdea.getByRole("button", { name: "Sửa" })).toBeVisible();
  await expect(plan.getByTestId("plan-summary")).toHaveText(/^Đã làm \d+\/\d+, đã lên lịch \d+, ngày còn trống \d+$/);

  // The filters apply to the day in the drawer, not to the calendar, and stay when it is closed.
  await page.getByTestId("plan-filters").getByLabel("Tìm ý tưởng").fill("không có ý nào như thế");
  await expect(dayPanel).toContainText("Không có ý tưởng khớp");
  await expect(plan.getByTestId("plan-day-13").getByTestId("plan-chip")).toHaveCount(1);
  await page.getByTestId("plan-day-drawer").getByRole("button", { name: "Đóng" }).click();
  await plan.getByRole("button", { name: "Chọn ngày 13" }).click();
  await expect(page.getByTestId("plan-filters").getByLabel("Tìm ý tưởng")).toHaveValue("không có ý nào như thế");
  await expect(dayPanel).toContainText("Không có ý tưởng khớp");

  // A press on the mask outside the drawer closes it too, and keeps the scroll, the filters and the chosen day.
  const scrolled = await page.evaluate(() => window.scrollY);
  await page.locator(".ant-drawer-mask").click({ position: { x: 20, y: 300 } });
  await expect(dayPanel).toBeHidden();
  expect(await page.evaluate(() => window.scrollY)).toBe(scrolled);
  await plan.getByRole("button", { name: "Chọn ngày 13" }).click();
  await expect(dayTitle).toContainText("Ngày 13");
  await expect(page.getByTestId("plan-filters").getByLabel("Tìm ý tưởng")).toHaveValue("không có ý nào như thế");
  // A press inside it, or on one of its pop-ups, leaves it open.
  await page.getByTestId("plan-filters").getByLabel("Lọc trạng thái").click();
  await page.locator(".ant-select-dropdown").getByText("Ý tưởng", { exact: true }).click();
  await expect(dayPanel).toBeVisible();
});

test("knowledge topics: a group's maker turns off Cho cả đội sửa, and a teammate only reads and uses it", async ({
  page,
  browser,
}) => {
  await loginAsSeed(page);
  await addUser(page, "binh@doi.vn", "Trần Bình", "mat-khau-tam-1");
  await page.getByRole("menuitem", { name: "Kho kiến thức" }).click();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  // Nobody is known to have made "Sức khỏe": it is claimed first, as a Page is.
  await health.getByRole("button", { name: "Thao tác khác với nhóm" }).click();
  await page.getByRole("menuitem", { name: "Nhận nhóm" }).click();
  await health.getByRole("button", { name: "Thao tác khác với nhóm" }).click();
  const teamEdit = page.getByRole("switch", { name: "Cho cả đội sửa" });
  await expect(teamEdit).toBeChecked();
  await teamEdit.click();
  await expect(teamEdit).not.toBeChecked();
  await page.keyboard.press("Escape");

  const binh = await (await browser.newContext({ baseURL: "http://localhost:3100", locale: "vi-VN" })).newPage();
  await login(binh, "binh@doi.vn", "mat-khau-tam-1");
  await binh.getByLabel("Mật khẩu mới", { exact: true }).fill("binh-moi-1234");
  await binh.getByLabel("Nhập lại mật khẩu mới").fill("binh-moi-1234");
  await binh.getByRole("button", { name: "Lưu mật khẩu mới" }).click();
  await expect(binh).toHaveURL(/\/videos$/);
  await binh.goto("/knowledge");
  await binh.getByRole("button", { name: /Sức khỏe/ }).click();
  const theirs = binh.locator('[data-topic="Sức khỏe"]');
  await expect(theirs.getByTestId("group-locked")).toContainText(`chỉ ${SEED.name} sửa được nhóm này`);
  await theirs.getByRole("button", { name: "Thao tác khác với nhóm" }).click();
  await expect(binh.getByRole("switch", { name: "Cho cả đội sửa" })).toHaveCount(0);
  await expect(binh.getByRole("menuitem", { name: "Đổi tên nhóm" })).toHaveAttribute("aria-disabled", "true");
  await binh.keyboard.press("Escape");
  // Its videos are still made by anyone; its prompts are read, not edited.
  await expect(theirs.getByRole("link", { name: "Tạo video" })).toBeEnabled();
  await theirs.getByRole("tab", { name: "Prompt", exact: true }).click();
  await expect(theirs.getByLabel("Prompt viết kịch bản", { exact: true })).toBeDisabled();
  await theirs.getByRole("tab", { name: "Cài đặt nhóm" }).click();
  await expect(theirs.getByLabel("Từ cấm", { exact: true })).toBeDisabled();

  // Turned back on, the teammate edits again.
  await health.getByRole("button", { name: "Thao tác khác với nhóm" }).click();
  await teamEdit.click();
  await expect(teamEdit).toBeChecked();
  await page.keyboard.press("Escape");
  await binh.reload();
  await binh.getByRole("button", { name: /Sức khỏe/ }).click();
  await expect(theirs.getByTestId("group-locked")).toHaveCount(0);
  await theirs.getByRole("button", { name: "Thao tác khác với nhóm" }).click();
  await expect(binh.getByRole("menuitem", { name: "Đổi tên nhóm" })).not.toHaveAttribute("aria-disabled", "true");
});

test("30-day plan: a file is loaded by overwriting, adding to its days, into the next empty days or replacing its days", async ({
  page,
}) => {
  await loginAsSeed(page);
  await page.getByRole("menuitem", { name: "Kho kiến thức" }).click();
  await page.getByRole("button", { name: /Sức khỏe/ }).click();
  const health = page.locator('[data-topic="Sức khỏe"]');
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  const plan = health.getByTestId("plan-tab");
  const preview = page.getByRole("dialog", { name: "Xem trước file nhập" });
  const report = page.getByRole("dialog", { name: "Đã nạp kế hoạch" });

  async function load(days: Record<number, string[]>, mode?: string) {
    const file = {
      days: Object.entries(days).map(([day, topics]) => ({
        day: Number(day),
        ideas: topics.map((topic) => ({ topic })),
      })),
    };
    await plan.locator('input[type="file"]').setInputFiles({
      name: "ke_hoach.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(file)),
    });
    await expect(preview).toBeVisible();
    if (mode) {
      await preview.getByRole("radio", { name: mode }).check();
    }
  }
  async function dayIdeas(day: number) {
    await plan.getByRole("button", { name: `Chọn ngày ${day}`, exact: true }).click();
    const ideas = page.getByTestId("plan-day-panel").getByTestId("plan-idea");
    const topics = await ideas.allTextContents();
    await page.keyboard.press("Escape");
    await expect(page.getByTestId("plan-day-panel")).toBeHidden();
    return topics;
  }

  // Overwriting the whole plan stays the default.
  await load({ 1: ["Cũ 1"], 2: ["Cũ 2"] });
  await expect(preview.getByRole("radio", { name: "Ghi đè toàn bộ" })).toBeChecked();
  await preview.getByRole("button", { name: "Lưu kế hoạch" }).click();
  await expect(report).toContainText("Điền mới: ngày 1, 2");
  await report.getByRole("button", { name: "Đã xem" }).click();

  // Adding to the end of the file's days skips a topic the plan already has, and says so.
  await load({ 1: ["Mới 1", "cũ 2"] }, "Thêm vào cuối ngày");
  await expect(preview).toContainText("ngày 1");
  await preview.getByRole("button", { name: "Lưu kế hoạch" }).click();
  await expect(report).toContainText("Thêm ý tưởng: ngày 1");
  await expect(report).toContainText("Bỏ qua 1 ý tưởng trùng chủ đề");
  await expect(report).toContainText("“cũ 2” (đã có ở ngày 2)");
  await report.getByRole("button", { name: "Đã xem" }).click();
  const first = await dayIdeas(1);
  expect(first.map((text) => (text.includes("Mới 1") ? "Mới 1" : text.includes("Cũ 1") ? "Cũ 1" : text))).toEqual([
    "Cũ 1",
    "Mới 1",
  ]);

  // Into the next empty days, in the file's order.
  await load({ 1: ["Đợt 2 a"], 2: ["Đợt 2 b"] }, "Thêm vào ngày trống tiếp theo");
  await expect(preview).toContainText("vào ngày 3, 4");
  await preview.getByRole("button", { name: "Lưu kế hoạch" }).click();
  await expect(report).toContainText("Điền mới: ngày 3, 4");
  await expect(report).toContainText("Ngày 1 của file → ngày 3");
  await report.getByRole("button", { name: "Đã xem" }).click();

  // Too few empty days: warned first, and Huỷ leaves the plan as it was.
  const many = Object.fromEntries(Array.from({ length: 27 }, (_, index) => [index + 1, [`Đợt 3 ngày ${index + 1}`]]));
  await load(many, "Thêm vào ngày trống tiếp theo");
  await expect(preview).toContainText("Còn 26 ngày trống, file có 27 ngày");
  await expect(preview.getByRole("button", { name: "Nạp phần vừa" })).toBeVisible();
  await preview.getByRole("button", { name: "Huỷ" }).click();
  await expect(plan.getByTestId("plan-summary")).toContainText("ngày còn trống 26");

  // Replacing the file's days lists them first and warns of a day that already has a video, which stays.
  const origin = new URL(page.url()).origin;
  const topics = await (await page.request.get("/api/knowledge")).json();
  const healthId = topics.topics.find((topic: { name: string }) => topic.name === "Sức khỏe").id;
  const items = (await (await page.request.get(`/api/plans/${healthId}`)).json()).items;
  const two = items.find((item: { topic: string }) => item.topic === "Cũ 2");
  const made = await page.request.post("/api/videos", {
    data: { topic: "Cũ 2", knowledge_topic_id: healthId, plan_item_id: two.id, mode: "manual", script: "Một" },
    headers: { Origin: origin },
  });
  expect(made.ok()).toBe(true);
  await page.reload();
  await health.getByRole("tab", { name: "Kế hoạch 30 ngày" }).click();
  await load({ 2: ["Thay 2"], 4: ["Thay 4"] }, "Thay các ngày có trong file");
  const days = preview.getByTestId("plan-replaced-days");
  await expect(days).toContainText("Ngày 2");
  await expect(days).toContainText("Ngày 4");
  await expect(days).toContainText("Ngày 2 đã có video");
  await preview.getByRole("button", { name: "Lưu kế hoạch" }).click();
  await expect(report).toContainText("Thay: ngày 2, 4");
  await report.getByRole("button", { name: "Đã xem" }).click();
  expect((await page.request.get(`/api/videos/${(await made.json()).id}`)).ok()).toBe(true);
});

test("Thẻ: a card uploaded over a scene, resized, cut into parts shown as they are read, and removed", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "đọc bình luận threads");
  const first = page.getByTestId("scene").first();
  await openScene(first);
  await first.getByText("Thẻ (ảnh chụp bài đăng)").click();
  const panel = first.getByTestId("card-panel");
  // A 1×1 white PNG: the card keeps it whole, square at its width.
  await panel.getByTestId("card-file").setInputFiles({
    name: "the.png",
    mimeType: "image/png",
    buffer: Buffer.from(
      "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
      "base64",
    ),
  });
  const picture = panel.getByTestId("card-picture");
  await expect(picture.getByRole("img", { name: "Thẻ" })).toBeVisible();

  // Its top edge, saved on leaving the field.
  const top = panel.getByLabel("Mép trên của thẻ");
  await top.fill("400");
  await top.blur();
  const id = page.url().split("/videos/")[1];
  await expect
    .poll(async () => {
      const video = await (await page.request.get(`/api/videos/${id}`)).json();
      return video.scenes[0].layers.find((layer: { style: string }) => layer.style === "card")?.y;
    })
    .toBe(400);

  // "Hiện dần": a click halfway down the card makes two parts, each with its words.
  await panel.getByRole("switch", { name: "Hiện dần" }).click();
  const box = await picture.boundingBox();
  await picture.click({ position: { x: (box?.width ?? 160) / 2, y: (box?.height ?? 160) / 2 } });
  await expect(panel.getByTestId("card-cut")).toHaveCount(1);
  await panel.getByLabel("Lời đọc phần 1").fill("Bạn từng quê nhất lúc nào");
  await panel.getByLabel("Lời đọc phần 2").fill("Mình gọi sếp là mẹ");
  await panel.getByRole("button", { name: "Lưu hiện dần" }).click();
  await expect(panel.getByTestId("card-reveal-summary")).toHaveText("2 phần");
  await expect(first.getByLabel("Lời đọc", { exact: true })).toHaveValue(
    "Bạn từng quê nhất lúc nào Mình gọi sếp là mẹ",
  );

  await panel.getByRole("button", { name: "Xoá thẻ" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Xoá" }).click();
  await expect(panel.getByRole("button", { name: "Tải ảnh thẻ" })).toBeVisible();
});

test("a video is renamed in place and the new name is kept", async ({ page }) => {
  test.setTimeout(120_000);
  await loginAsSeed(page);
  await newVideoWithScript(page, "xương khớp sau 50 tuổi");
  await page.getByRole("button", { name: "Đổi tên video" }).click();
  const box = page.getByRole("textbox", { name: "Tên video" });
  await box.fill("Tên mới (copy) (copy)");
  await page.getByRole("button", { name: "Bỏ (copy)" }).click();
  await expect(box).toHaveValue("Tên mới");
  await box.press("Enter");
  await expect(page.getByTestId("video-title")).toHaveText("Tên mới");
  await page.reload();
  await expect(page.getByTestId("video-title")).toHaveText("Tên mới");
});

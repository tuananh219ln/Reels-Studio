import { execFileSync } from "node:child_process";
import path from "node:path";
import { expect, type Locator, type Page } from "@playwright/test";
import { API_PYTHON, E2E_DATABASE_URL } from "../playwright.config";

export const SEED = { email: "an@doi.vn", name: "Nguyễn Văn An", password: "mat-khau-dung-1" };

/** Migrate reels_e2e, wipe it and recreate the seed user (the script refuses any other database). */
export function resetDatabase() {
  execFileSync(API_PYTHON, [path.resolve(__dirname, "../../api/scripts/e2e_reset.py")], {
    env: { ...process.env, DATABASE_URL: E2E_DATABASE_URL },
    stdio: "inherit",
  });
}

/** Marks a video as written by Muse through MCP: the api only sets that on a connection's own video, which a test
 * cannot make without a real assistant. Runs against the e2e database only. */
export function markWrittenByMuse(videoId: number) {
  execFileSync(
    API_PYTHON,
    [
      "-c",
      "import os, sys\nfrom sqlalchemy import create_engine, text\n" +
        "with create_engine(os.environ['DATABASE_URL']).begin() as c:\n" +
        "    c.execute(text(\"UPDATE videos SET assistant_app='Muse', written_via='assistant' WHERE id=:i\"), {'i': int(sys.argv[1])})",
      String(videoId),
    ],
    { env: { ...process.env, DATABASE_URL: E2E_DATABASE_URL }, stdio: "inherit" },
  );
}

/** Connects the fake Facebook Page (api/scripts/fake_services.py). */
export async function connectFacebook(page: Page) {
  await page.getByRole("menuitem", { name: "Quản lý kênh" }).click();
  // The header button is always there; with no Page yet the empty state adds a second one once the list loads.
  await page.getByRole("button", { name: "Thêm Fanpage" }).first().click();
  const dialog = page.getByRole("dialog", { name: "Thêm Fanpage" });
  await dialog.getByLabel("Token", { exact: true }).fill("fake-facebook-user-token");
  await dialog.getByRole("button", { name: "Kiểm tra token" }).click();
  // The token manages one Page, so it is already ticked.
  await expect(dialog.getByRole("checkbox", { name: /Trang Dưỡng Sinh/ })).toBeChecked();
  await dialog.getByRole("button", { name: "Lưu" }).click();
  const card = page.getByTestId("fanpage-card").filter({ hasText: "Trang Dưỡng Sinh" });
  await expect(card.getByText("ID 1234567, token …oken")).toBeVisible();
  await page.getByRole("menuitem", { name: "Video" }).click();
}

export async function login(page: Page, email = SEED.email, password = SEED.password) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Mật khẩu").fill(password);
  await page.getByRole("button", { name: "Đăng nhập" }).click();
}

export async function loginAsSeed(page: Page) {
  await login(page);
  await expect(page).toHaveURL(/\/videos$/);
}

export async function addUser(page: Page, email: string, name: string, password: string) {
  await page.goto("/users");
  await page.getByRole("button", { name: "Thêm người dùng" }).click();
  const dialog = page.getByRole("dialog", { name: "Thêm người dùng" });
  await dialog.getByLabel("Email").fill(email);
  await dialog.getByLabel("Tên").fill(name);
  await dialog.getByLabel("Mật khẩu tạm").fill(password);
  await dialog.getByRole("button", { name: "Thêm" }).click();
  await expect(page.getByRole("row", { name: new RegExp(email) })).toBeVisible();
}

export function row(page: Page, email: string) {
  return page.getByRole("row", { name: new RegExp(email.replace(".", "\\.")) });
}

export async function openAccountMenu(page: Page) {
  await page.getByTestId("header-name").click();
}

/** Clicks the menu item `item` and waits for `dialog` to show `content`. The item is clicked once its menu has finished
 * opening, and again only while the menu is still open with no dialog: a click can be lost on a slow machine. When the
 * dialog still does not show, the page as it was then is printed, as CI keeps no screenshot or trace to read. */
export async function openDialog(page: Page, item: Locator, dialog: Locator, content: Locator) {
  const errors: string[] = [];
  const keep = (error: Error) => errors.push(error.message);
  page.on("pageerror", keep);
  try {
    const menu = page.locator(".ant-dropdown:visible", { has: item });
    await expect(menu).toBeVisible();
    await expect(menu).not.toHaveClass(/-(appear|enter|leave)/);
    await expect(async () => {
      // A menu that closed without opening the dialog fails here, as its item can no longer be clicked.
      if (!(await dialog.isVisible())) await item.click({ timeout: 2_000 });
      await expect(dialog, "the dialog opens").toBeVisible({ timeout: 3_000 });
    }).toPass({ timeout: 20_000 });
    await expect(content, "the dialog shows its content").toBeVisible();
  } catch (error) {
    console.log(
      `dialogs open: ${await page.getByRole("dialog").count()}; page errors: ${errors.join(" | ") || "none"}`,
    );
    console.log(await page.locator("body").ariaSnapshot());
    throw error;
  } finally {
    page.off("pageerror", keep);
  }
}

/** Picks an option of an antd Select. The option is clicked only once its dropdown has finished opening:
 * a click during the opening animation can be lost on a slow machine. */
export async function chooseOption(page: Page, select: Locator, option: string) {
  await select.click();
  const item = page.getByTitle(option, { exact: true });
  const dropdown = page.locator(".ant-select-dropdown:visible", { has: item });
  await expect(dropdown).toBeVisible();
  await expect(dropdown).not.toHaveClass(/-(appear|enter|leave)/);
  await dropdown.getByTitle(option, { exact: true }).click();
}

/**
 * Opens a block of the video page's side panel by its title. "Bình luận" and "Sản phẩm Shopee" are blocks of the
 * "Bình luận & Sản phẩm" tab, always open; the rest are groups of the "Thiết lập" tab, which start closed (but for
 * "Âm thanh") and stay mounted, so a hidden field can be read but not seen or clicked.
 */
export async function openPanel(page: Page, title: string) {
  if (title === "Bình luận" || title === "Sản phẩm Shopee") {
    await sideTab(page, "Bình luận & Sản phẩm");
    return;
  }
  await openSetup(page);
  const header = page.locator(".ant-collapse-header[aria-expanded]").filter({
    has: page.locator(".ant-collapse-title").getByText(title, { exact: true }),
  });
  if ((await header.getAttribute("aria-expanded")) !== "true") await header.click();
  await expect(header).toHaveAttribute("aria-expanded", "true");
}

/** Picks a tab of the video page's side panel. */
export async function sideTab(page: Page, name: "Đăng bài" | "Bình luận & Sản phẩm" | "Thiết lập") {
  const tab = page.locator("[data-side-panel]").getByRole("tab", { name, exact: true });
  await tab.click();
  await expect(tab).toHaveAttribute("aria-selected", "true");
}

/** Back on the side panel's "Đăng bài" tab, after the video's settings. */
export async function closeSetup(page: Page) {
  await sideTab(page, "Đăng bài");
}

/** The side panel's "Thiết lập" tab: the video's own settings. */
export async function openSetup(page: Page) {
  await sideTab(page, "Thiết lập");
}

/**
 * The review gate (docs/decisions/2026-11-26-review-gate.md): a rendered video reads "Chờ duyệt" and cannot be posted
 * until "✓ Duyệt" on the "Đăng bài" tab's review card. The e2e videos are short, so the script checks warn and the
 * member answers "Vẫn duyệt".
 */
export async function approveReview(page: Page) {
  await closeSetup(page);
  const card = page.getByTestId("review-card");
  await expect(card).toHaveAttribute("data-status", "pending_review");
  await card.getByTestId("review-approve").click();
  const ask = page.locator(".ant-modal-confirm").filter({ hasText: "mục chưa đạt" });
  if (await ask.isVisible({ timeout: 2_000 }).catch(() => false)) {
    await ask.getByRole("button", { name: "Vẫn duyệt" }).click();
  }
  await expect(card).toHaveAttribute("data-status", "approved");
  await expect(page.getByTestId("video-status")).toHaveText("Chờ đăng");
}

/**
 * "Tùy chọn đăng khác" under the status card of the side panel's "Đăng bài" tab: the drawer with every platform's own
 * options (a Page's queue, TikTok posted directly, a post made by hand). A red QC check asks first (the e2e MP4s have
 * silent narration); the test goes on to the drawer either way.
 */
export async function openPublishDrawer(page: Page) {
  await closeSetup(page);
  await page.getByTestId("publish-more").getByRole("button", { name: "Tùy chọn đăng khác", exact: true }).click();
  const ask = page.locator(".ant-modal-confirm").filter({ hasText: "MP4 chưa đạt kiểm tra chất lượng" });
  const drawer = page.getByRole("dialog", { name: "Đăng bài" });
  await expect(ask.or(drawer).first()).toBeVisible();
  if (await ask.isVisible()) await ask.getByRole("button", { name: "Vẫn đăng" }).click();
  await expect(drawer).toBeVisible();
  await expect(page.locator("[data-side-panel]").getByRole("tab", { name: "Đăng bài", exact: true })).toHaveAttribute(
    "aria-selected",
    "true",
  );
}

/**
 * Opens a scene card on the video page if it is closed. One card is open at a time, so opening this one closes the
 * one that was open; a closed card keeps its fields, which can be read but not seen or clicked.
 */
export async function openScene(scene: Locator) {
  const toggle = scene.getByTestId("scene-toggle");
  if ((await toggle.getAttribute("aria-expanded")) !== "true") await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
}

/** Opens "Nhập / Xuất" on Affiliate › Sản phẩm and picks one of its items ("Xuất danh sách (CSV)" is a link, the others menu items). */
export async function importExportItem(page: Page, name: string | RegExp) {
  await page.getByRole("button", { name: /Nhập \/ Xuất/ }).click();
  const item = page.getByRole("menuitem", { name });
  await item.click();
}

/** The "Xuất danh sách (CSV)" link, with the "Nhập / Xuất" menu open; close it again with `closeImportExport`. */
export async function exportCsvLink(page: Page) {
  await page.getByRole("button", { name: /Nhập \/ Xuất/ }).click();
  return page.getByRole("link", { name: "Xuất danh sách (CSV)" });
}

export async function closeImportExport(page: Page) {
  await page.keyboard.press("Escape");
  await expect(page.getByRole("link", { name: "Xuất danh sách (CSV)" })).toBeHidden();
}

/**
 * Opens a group's "Video" tab. The group's tabs scroll when they do not fit beside the group column, and the first
 * one is hidden while a later tab is the open one, so this goes by the address (`tab=videos`) rather than a click.
 */
export async function openVideoTab(page: Page, group: Locator) {
  const url = new URL(page.url());
  url.searchParams.set("tab", "videos");
  await page.goto(url.toString());
  await expect(group.getByRole("tab", { name: /^Video/ })).toHaveAttribute("aria-selected", "true");
}

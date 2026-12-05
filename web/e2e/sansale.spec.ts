import { expect, test, type Page } from "@playwright/test";
import { loginAsSeed, resetDatabase } from "./helpers";

// A "Săn Sale" video (api kind "sansale-buildpc"): no scenes, its own compact page, saved as it is typed.
test.beforeEach(() => resetDatabase());

const EPISODE = {
  tap: 2,
  theme: "cyberTim",
  variants: { hook: "slide", product: "specs", price: "bars", outro: "poll" },
  slot: "CPU",
  art: "cpu",
  hook: ["CPU 6 NHÂN", "GIẢM", "550K?!"],
  brand: "INTEL CORE *I5-12400F*",
  shortName: "i5-12400F",
  callout: { label: "LGA1700", sub: "KHỚP MAIN TUF B760M" },
  next: "RAM",
  poll: ["RAM", "SSD"],
  specs: ["6 NHÂN / 12 LUỒNG", "BOOST 4.4 GHZ", "SOCKET LGA1700"],
  oldPrice: 2_900_000,
  dealPrice: 2_350_000,
  stamp: "GIÁ SỐC",
  captions: ["Một", "Hai", "Ba", "Bốn"],
};

async function sansaleVideo(page: Page): Promise<number> {
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const group = knowledge.topics.find((topic: { name: string }) => topic.name === "Sức khỏe").id;
  const made = await page.request.post("/api/videos", {
    data: { topic: "", knowledge_topic_id: group, kind: "sansale-buildpc", episode: EPISODE },
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(made.ok()).toBe(true);
  return (await made.json()).id;
}

test("a Săn Sale video has its own page: one main button, Render, and no scenes", async ({ page }) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  await expect(page.getByTestId("sansale-page")).toBeVisible();
  // A Build PC episode can be rendered (the e2e stack has no Remotion, so it is not clicked here).
  await expect(page.getByTestId("sansale-primary")).toBeEnabled();
  await expect(page.getByTestId("sansale-primary")).toHaveText("Render");
  await expect(page.getByTestId("sansale-render-note")).toContainText("Tạo MP4");
  await expect(page.getByTestId("sansale-not-rendered")).toHaveText("Chưa render");
  await expect(page.getByTestId("scene")).toHaveCount(0);
  await expect(page.getByTestId("scene-count")).toHaveCount(0);
});

test("a change is saved 600 ms after the last key and the warnings follow it", async ({ page }) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  // Nothing wrong with the data; the post has no title and no affiliate link yet.
  const problems = page.getByTestId("sansale-problems");
  await expect(problems.getByTestId("sansale-problem")).toHaveCount(2);
  await page.locator("#sansale-post-title").fill("CPU 6 nhân giảm 550K");
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  await expect(problems.getByTestId("sansale-problem")).toHaveCount(1);
  // A hook line that is too long is named, and its link focuses the input.
  await page.locator("#sansale-hook-2").fill("MỘT DÒNG HOOK QUÁ DÀI NHÉ");
  await expect(page.getByText(/Dòng hook 2 dài 25 ký tự/)).toBeVisible();
  await page.getByTestId("sansale-problem").filter({ hasText: "Dòng hook 2" }).click();
  await expect(page.locator("#sansale-hook-2")).toBeFocused();
  // It was kept: a reload shows the same text.
  await page.reload();
  await expect(page.locator("#sansale-hook-2")).toHaveValue("MỘT DÒNG HOOK QUÁ DÀI NHÉ");
});

test("a price not under the reference price is kept and named, and the template can be changed", async ({ page }) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  await page.locator("#sansale-price").fill("3000000");
  await expect(page.getByTestId("sansale-problem").filter({ hasText: "Giá deal phải thấp hơn" })).toBeVisible();
  await page.getByTestId("sansale-template").getByRole("button", { name: "Đổi mẫu" }).click();
  await page.getByTestId("sansale-look").filter({ hasText: "Mẫu 03" }).click();
  await expect(page.getByTestId("sansale-template")).toContainText("Mẫu 03 · Hổ Phách");
});

test("a review (Review đơn) has the same main button, Render", async ({ page }) => {
  await loginAsSeed(page);
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const group = knowledge.topics.find((topic: { name: string }) => topic.name === "Sức khỏe").id;
  const { tap, slot, art, shortName, callout, next, poll, ...common } = EPISODE;
  void [tap, slot, art, shortName, callout, next, poll];
  const made = await page.request.post("/api/videos", {
    data: {
      topic: "",
      knowledge_topic_id: group,
      kind: "sansale-review",
      episode: {
        ...common,
        variants: { ...EPISODE.variants, outro: "cta" },
        review: { pros: ["Chạy mát"], cons: ["Hơi ồn"], fit: ["Game", "Đồ hoạ"], score: 8.5 },
        cta: ["LINK DEAL", "Ở BÌNH LUẬN"],
      },
    },
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(made.ok()).toBe(true);
  await page.goto(`/videos/${(await made.json()).id}`);
  await expect(page.getByTestId("sansale-primary")).toBeEnabled();
  await expect(page.getByTestId("sansale-primary")).toHaveText("Render");
  await expect(page.getByTestId("sansale-render-note")).toContainText("Tạo MP4");
});

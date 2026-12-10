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

async function sansaleVideo(page: Page, episode = EPISODE): Promise<number> {
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const group = knowledge.topics.find((topic: { name: string }) => topic.name === "Sức khỏe").id;
  const made = await page.request.post("/api/videos", {
    data: { topic: "", knowledge_topic_id: group, kind: "sansale-buildpc", episode },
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
  // Nothing to post before there is an MP4 (the e2e stack has no Remotion, so "Đăng bài" after a render is the api test's).
  await expect(page.getByTestId("sansale-publish")).toHaveCount(0);
});

test("a change is saved 600 ms after the last key and the warnings follow it", async ({ page }) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  // Nothing wrong with the data; the post has no title, no affiliate link and the product has no picture yet.
  const problems = page.getByTestId("sansale-problems");
  await expect(problems.getByTestId("sansale-problem")).toHaveCount(3);
  await page.locator("#sansale-post-title").fill("CPU 6 nhân giảm 550K");
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  await expect(problems.getByTestId("sansale-problem")).toHaveCount(2);
  // The page opens the first scene that has a warning (the product's picture); the hook is one click away.
  await page.getByTestId("sansale-line-hook").click();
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

test("Tạo video Review: locked with its reason until there is a product, a higher reference price and, for a long name, a display name", async ({
  page,
}) => {
  await loginAsSeed(page);
  const product = (id: number, name: string, price: number) => ({ id, name, price });
  // The stock list only; the api's own checks and the video it makes are covered by api/tests/test_sansale_video.py.
  await page.route("**/api/affiliate-products/page**", (route) =>
    route.fulfill({
      json: {
        items: [
          product(1, "Chuột Logitech G304", 450_000),
          product(2, "Bàn phím cơ Aula AU75 | Gasket, hot-swap | Bản 3 mode, bảo hành 12 tháng", 1_119_000),
        ],
      },
    }),
  );
  await page.goto("/videos");
  await page.getByTestId("new-review-button").click();
  const reason = page.getByTestId("review-reason");
  const make = page.getByTestId("review-make");
  await expect(reason).toHaveText("Chưa chọn sản phẩm trong kho.");
  await expect(make).toBeDisabled();
  await page.getByTestId("review-product").click();
  await page.getByText("Chuột Logitech G304", { exact: false }).click();
  await expect(reason).toHaveText("Chưa nhập giá tham khảo sàn khác.");
  await page.locator("#review-reference").fill("450000");
  await expect(reason).toHaveText("Giá deal phải thấp hơn giá tham khảo.");
  await page.locator("#review-reference").fill("600000");
  await expect(make).toBeEnabled(); // a short name: the display name is optional
  await expect(page.getByTestId("review-display")).toBeVisible();
  // A long name with "|": the display name is required.
  await page.getByTestId("review-product").click();
  await page.getByText("Bàn phím cơ Aula AU75", { exact: false }).click();
  await page.locator("#review-reference").fill("1400000");
  await expect(reason).toHaveText("Chưa nhập tên hiển thị trong video.");
  await expect(make).toBeDisabled();
  await page.getByTestId("review-display").fill("Aula AU75 3 mode");
  await expect(make).toBeEnabled();
});

test("the voice switch shows a line per scene with its own spoken text, the cost and the music card", async ({
  page,
}) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  await expect(page.getByTestId("sansale-length")).toContainText("Chưa có giọng đọc");
  await page.locator("#sansale-voice").click();
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  // Four scenes have a caption (hook, product, price, closing); none has its audio yet.
  for (const key of ["hook", "product", "price", "outro"]) {
    await expect(page.getByTestId(`sansale-line-${key}`)).toContainText("chưa tạo");
  }
  await expect(page.getByTestId("sansale-voice-cost")).toContainText("4 câu cần tạo");
  // What is said can differ from the caption, and is kept. One scene is open at a time.
  await page.getByTestId("sansale-line-price").click();
  await page.locator("#sansale-voice-price").fill("hai củ ba rưỡi");
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  await page.reload();
  await page.getByTestId("sansale-line-price").click();
  await expect(page.locator("#sansale-voice-price")).toHaveValue("hai củ ba rưỡi");
  await expect(page.getByTestId("sansale-music")).toBeVisible();
});

test("the Tính năng and Dành cho scenes are edited scene by scene and kept after a reload", async ({ page }) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  await page.getByTestId("sansale-add-feature").click();
  await page.locator("#sansale-feature-1-label").fill("wifi 6");
  await page.getByTestId("sansale-add-feature").click();
  await page.locator("#sansale-feature-2-label").fill("4 khe ram");
  // The second feature goes first.
  await page.getByRole("button", { name: "Đưa tính năng 2 lên" }).click();
  await expect(page.getByTestId("sansale-scene-label")).toContainText("Cảnh 4 · Tính năng 1");
  await page.getByTestId("sansale-line-fit").click();
  await page.getByRole("switch", { name: "Bật cảnh Dành cho" }).click();
  await page.locator("#sansale-fit-tags").fill("NÂNG CẤP");
  await page.locator("#sansale-fit-tags").press("Enter");
  await expect(page.getByTestId("sansale-save-status")).toContainText("Đã lưu");
  await page.reload();
  await expect(page.getByTestId("sansale-strip").getByRole("button")).toHaveCount(7);
  await page.getByRole("button", { name: "Mở Tính năng 1" }).click();
  await expect(page.locator("#sansale-feature-1-label")).toHaveValue("4 KHE RAM");
  await page.getByRole("button", { name: "Mở Tính năng 2" }).click();
  await expect(page.locator("#sansale-feature-2-label")).toHaveValue("WIFI 6");
  await expect(page.getByTestId("sansale-line-fit")).toContainText("NÂNG CẤP");
  await expect(page.getByText("Vùng nhấn")).toHaveCount(0);
  await expect(page.getByText("Biểu tượng")).toHaveCount(0);
});

test("a scene's picture: the suggested Google search, a file from the computer, and removing it", async ({ page }) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  await page.getByTestId("sansale-add-feature").click();
  await page.locator("#sansale-feature-1-label").fill("XUNG 4,4 GHZ");
  const row = page.getByTestId("sansale-photo");
  await expect(row.getByTestId("sansale-photo-query")).toHaveText("intel core i5-12400f boost clock");
  await expect(row.getByRole("link", { name: "Tìm Google" })).toHaveAttribute(
    "href",
    "https://www.google.com/search?tbm=isch&tbs=isz:l&q=intel%20core%20i5-12400f%20boost%20clock",
  );
  const data = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 900;
    canvas.getContext("2d")!.fillRect(0, 0, 900, 900);
    return canvas.toDataURL("image/png").split(",")[1];
  });
  await row.locator('input[type="file"]').setInputFiles({
    name: "chip.png",
    mimeType: "image/png",
    buffer: Buffer.from(data, "base64"),
  });
  await expect(row.getByTestId("sansale-photo-state")).toContainText("900×900");
  // The pointer: a click on the picture puts the dot there, and it is kept.
  await page.getByRole("button", { name: "Đặt điểm chỉ trên ảnh" }).click();
  await expect(page.getByTestId("sansale-point-dot")).toBeVisible();
  await expect(page.getByTestId("sansale-save-status")).toContainText("Đã lưu");
  await page.reload();
  await page.getByRole("button", { name: "Mở Tính năng 1" }).click();
  await expect(row.getByTestId("sansale-photo-state")).toContainText("900×900");
  await expect(page.getByTestId("sansale-point-dot")).toBeVisible();
  await row.getByRole("button", { name: "Xoá ảnh" }).click();
  await expect(row.getByTestId("sansale-photo-state")).toContainText("cảnh chỉ chữ");
});

test("a Review đơn page adds, fills and moves Tính năng scenes, and the length warning follows", async ({ page }) => {
  await loginAsSeed(page);
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const group = knowledge.topics.find((topic: { name: string }) => topic.name === "Sức khỏe").id;
  const review = {
    theme: "aurora",
    variants: { hook: "depth", product: "orbit", price: "tag", outro: "cta" },
    hook: ["PHÍM CƠ 75%", "CHỈ", "1,3 TRIỆU?!"],
    brand: "AULA *AU75*",
    stamp: "GIÁ TỐT",
    specs: ["HOT-SWAP", "81 PHÍM", "3 MODE"],
    oldPrice: 1_399_000,
    dealPrice: 1_310_000,
    review: { pros: ["Gõ êm"], cons: ["Hơi nặng"], fit: ["Chơi game", "Văn phòng"], score: 9 },
    cta: ["LINK DEAL", "Ở BÌNH LUẬN"],
    captions: ["Một", "Hai", "Ba", "Bốn"],
  };
  const made = await page.request.post("/api/videos", {
    data: { topic: "", knowledge_topic_id: group, kind: "sansale-review", episode: review },
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(made.ok()).toBe(true);
  await page.goto(`/videos/${(await made.json()).id}`);
  // A Review is edited scene by scene like a Build PC episode: the strip has its scenes, the verdict among them.
  const strip = page.getByTestId("sansale-strip");
  await expect(strip.getByRole("button", { name: "Mở Đánh giá" })).toBeVisible();
  // The product scene has its own photo row (Dán, Tìm Google, Chọn từ máy), as the Build PC's product scene does.
  await strip.getByRole("button", { name: "Mở Sản phẩm" }).click();
  await expect(page.getByTestId("sansale-line-product").getByTestId("sansale-photo")).toBeVisible();
  // The product's Google search asks for transparent photos (a feature's does not: see the test above).
  await expect(page.getByTestId("sansale-line-product").getByRole("link", { name: "Tìm Google" })).toHaveAttribute(
    "href",
    /tbs=ic%3Atrans%2Cisz%3Al|tbs=ic:trans,isz:l/,
  );
  // The product's shop is a field of its own; a Review made without a product starts with none.
  await expect(page.locator("#sansale-shop")).toHaveValue("");
  await expect(page.getByTestId("sansale-say-shop")).toBeDisabled();
  await page.locator("#sansale-shop").fill("Flash Titan");
  await expect(page.getByTestId("sansale-say-shop").locator("xpath=ancestor::label")).toContainText("Flash Titan");
  await page.getByTestId("sansale-say-shop").check();
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  await page.getByTestId("sansale-add-feature").click();
  await page.locator("#sansale-feature-1-label").fill("hot-swap");
  await page.getByTestId("sansale-add-feature").click();
  await page.locator("#sansale-feature-2-label").fill("3 mode");
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  // The second one goes first, and the choice is kept after a reload.
  await page.getByRole("button", { name: "Đưa tính năng 2 lên" }).click();
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  await page.reload();
  await page.getByTestId("sansale-strip").getByRole("button", { name: "Mở Tính năng 1" }).click();
  await expect(page.locator("#sansale-feature-1-label")).toHaveValue("3 MODE");
  // A review of 15 s plus two scenes is still under 25 s: the page says so.
  await expect(page.getByTestId("sansale-problem").filter({ hasText: "ngắn hơn 25 giây" })).toBeVisible();
  // The verdict scene holds the pros, cons, who it suits and the score; what is typed there is kept.
  await page.getByTestId("sansale-strip").getByRole("button", { name: "Mở Đánh giá" }).click();
  await page.locator("#sansale-score").fill("7.5");
  await expect(page.getByTestId("sansale-save-status")).toHaveText("Đã lưu");
  await page.reload();
  await page.getByTestId("sansale-strip").getByRole("button", { name: "Mở Đánh giá" }).click();
  await expect(page.locator("#sansale-score")).toHaveValue("7.5");
  await expect(page.locator("#sansale-pro-1")).toHaveValue("Gõ êm");
});

test("episode 1 has an Intro block: turned on, its scenes come before the hook and can be shortened", async ({
  page,
}) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page, { ...EPISODE, tap: 1 });
  await page.goto(`/videos/${id}`);
  await page.getByRole("switch", { name: "Bật cảnh Intro" }).click();
  // Three scenes before the hook, with the series' own lines filled in by the api.
  await page.getByRole("button", { name: "Mở Intro 1" }).click();
  await expect(page.locator("#sansale-caption-intro1")).toHaveValue(/^Dạo này/);
  await expect(page.locator("#sansale-voice-intro1")).toHaveValue(/kiểu ráp máy/);
  await expect(page.getByTestId("sansale-scene-label")).toContainText("Cảnh 1 · Intro 1");
  await page.getByTestId("sansale-intro").getByText("Ngắn (3–5 giây)").click();
  await expect(page.getByRole("button", { name: "Mở Intro 1" })).toHaveCount(0);
  await expect(page.getByTestId("sansale-save-status")).toContainText("Đã lưu");
  await page.reload();
  await page.getByRole("button", { name: "Mở Intro", exact: true }).click();
  await expect(page.locator("#sansale-caption-intro")).toHaveValue(/8 món 8 tập/);
});

test("an episode after the first has no Intro block", async ({ page }) => {
  await loginAsSeed(page);
  const id = await sansaleVideo(page);
  await page.goto(`/videos/${id}`);
  await expect(page.getByTestId("sansale-narration")).toBeVisible();
  await expect(page.getByTestId("sansale-intro")).toHaveCount(0);
});

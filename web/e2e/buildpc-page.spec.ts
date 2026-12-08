import { expect, test, type Page } from "@playwright/test";
import { loginAsSeed, resetDatabase } from "./helpers";

// "Cấu hình Build PC": the next part's frame and its locked "Tạo tập" button. Making the episode itself (the api fills it in
// from the part) is covered by api/tests/test_sansale_buildpc.py.
test.beforeEach(() => resetDatabase());

async function newConfig(page: Page): Promise<void> {
  const knowledge = await (await page.request.get("/api/knowledge")).json();
  const group = knowledge.topics.find((topic: { name: string }) => topic.name === "Sức khỏe").id;
  const made = await page.request.post("/api/buildpc-configs", {
    data: { name: "Cấu hình 1", knowledge_topic_id: group, platform: "Intel", purpose: "Game", budget: 30_000_000 },
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(made.ok()).toBe(true);
}

test("the next part has its frame, and Tạo tập is locked with its reason until there is a product and a price", async ({
  page,
}) => {
  await loginAsSeed(page);
  await newConfig(page);
  await page.goto("/buildpc");
  await expect(page.getByTestId("config-select")).toContainText("Intel · Game · 30 triệu — 0/8 món");
  await expect(page.getByTestId("buildpc-stats")).toContainText("Dự kiến 8 món");
  await expect(page.getByTestId("buildpc-stats")).toContainText("0 / 8 món");
  const next = page.getByTestId("buildpc-next");
  await expect(next).toContainText("Món tiếp theo · Tập 1 · Mainboard");
  await expect(page.getByTestId("slot-episode-1")).toBeDisabled();
  await expect(page.getByTestId("buildpc-next-reason")).toHaveText("Chưa chọn sản phẩm đã duyệt trong kho.");
  await expect(page.getByTestId("buildpc-look")).toContainText("Mẫu 01 (tập đầu của bộ)");
  // Eight rows, one number each: the first is "Đang làm", the others "Chưa tới".
  await expect(page.getByTestId("buildpc-list").locator("[data-testid^=buildpc-row-]")).toHaveCount(8);
  await expect(page.getByTestId("buildpc-row-1")).toContainText("Đang làm: chọn sản phẩm ở khung phía trên");
  await expect(page.getByTestId("buildpc-row-2")).toContainText("Chưa tới");
  // A look can be picked and un-picked.
  await next.getByRole("button", { name: "Chọn mẫu khác" }).click();
  await page.getByTestId("sansale-look").filter({ hasText: "Mẫu 03" }).click();
  await expect(page.getByTestId("buildpc-look")).toContainText("Mẫu 03 · Hổ Phách");
  await page.getByRole("button", { name: "Bỏ chọn mẫu" }).click();
  await expect(page.getByTestId("buildpc-look")).toContainText("Mẫu 01 (tập đầu của bộ)");
});

test("Đã chi and Tiết kiệm count only the parts whose episode was made, not the product chosen for the next one", async ({
  page,
}) => {
  await loginAsSeed(page);
  await newConfig(page);
  // The first part has its episode; the second only has a product chosen in "Món tiếp theo".
  await page.route(/\/api\/buildpc-configs\/\d+$/, async (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    const body = await (await route.fetch()).json();
    const pick = (
      slot: { product: unknown; reference_price: number | null; video_id: number | null },
      price: number,
      video: number | null,
    ) => {
      slot.product = { id: price, name: "Sản phẩm", price, image: null };
      slot.reference_price = price + 500_000;
      slot.video_id = video;
    };
    pick(body.slots[0], 2_903_000, 7);
    pick(body.slots[1], 3_480_000, null);
    return route.fulfill({ json: body });
  });
  await page.goto("/buildpc");
  const stats = page.getByTestId("buildpc-stats");
  await expect(stats).toContainText("1 / 8 món");
  await expect(stats).toContainText("2.903.000đ");
  await expect(stats).toContainText("Còn lại 27.097.000đ");
  await expect(stats).not.toContainText("6.383.000");
  await expect(stats).toContainText("500.000đ"); // the saving of the first part alone
});

test("a warned part asks before Tạo tập, listing the warnings", async ({ page }) => {
  await loginAsSeed(page);
  await newConfig(page);
  const message = "RAM DDR5 không lắp được main DDR4 (tập 1).";
  // The warning itself is the api's (test_buildpc_compat.py); here, what the page does with it.
  await page.route(/\/api\/buildpc-configs\/\d+$/, async (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    const body = await (await route.fetch()).json();
    body.slots[0].product = { id: 1, name: "RAM", price: 100_000, image: null, variants_ambiguous: false };
    body.slots[0].reference_price = 200_000;
    body.slots[0].compat = {
      status: "warn",
      rules: [{ code: "ram_type", status: "warn", message, with_position: 1 }],
    };
    return route.fulfill({ json: body });
  });
  await page.goto("/buildpc");
  await expect(page.getByTestId("buildpc-compat")).toContainText(`⚠ ${message}`);
  await page.getByTestId("slot-episode-1").click();
  await expect(page.getByTestId("buildpc-warnings")).toContainText(message);
  await expect(page.getByRole("button", { name: "Vẫn tạo" })).toBeVisible();
  await page.getByRole("button", { name: "Chọn món khác" }).click();
  await expect(page.getByTestId("buildpc-warnings")).toBeHidden();
  await expect(page).toHaveURL(/\/buildpc$/);
});

test("a part can take a product typed in instead of the stock's, and Tạo tập makes the episode from it", async ({
  page,
}) => {
  await loginAsSeed(page);
  await newConfig(page);
  await page.goto("/buildpc");
  await page.getByTestId("buildpc-entry").getByText("Tự điền").click();
  await expect(page.getByTestId("buildpc-next-reason")).toHaveText("Chưa nhập tên sản phẩm và giá deal.");
  await page.locator("#buildpc-manual-name").fill("Mainboard ASUS TUF B760M-PLUS");
  await page.locator("#buildpc-manual-price").fill("2760000");
  await page.locator("#buildpc-manual-price").blur();
  await page.locator("#buildpc-manual-url").fill("https://s.shopee.vn/abc123");
  await page.locator("#buildpc-manual-url").blur();
  await expect(page.getByTestId("buildpc-next-reason")).toHaveText("Chưa nhập giá tham khảo sàn khác.");
  await page.locator("#buildpc-next-reference").fill("3680000");
  await page.locator("#buildpc-next-reference").blur();
  await expect(page.getByTestId("slot-episode-1")).toBeEnabled();
  await page.getByTestId("slot-episode-1").click();
  await expect(page).toHaveURL(/\/videos\/\d+$/);
  await expect(page.getByTestId("sansale-page")).toBeVisible();
  await expect(page.locator("#sansale-price")).toHaveValue("2.760.000");
  await expect(page.locator("#sansale-old-price")).toHaveValue("3.680.000");
  await expect(page.locator("#sansale-buy-link")).toHaveValue("https://s.shopee.vn/abc123");
});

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
  await expect(page.getByTestId("buildpc-look")).toContainText("Tự chọn, khác tập trước");
  // Eight rows, one number each: the first is "Đang làm", the others "Chưa tới".
  await expect(page.getByTestId("buildpc-list").locator("[data-testid^=buildpc-row-]")).toHaveCount(8);
  await expect(page.getByTestId("buildpc-row-1")).toContainText("Đang làm: chọn sản phẩm ở khung phía trên");
  await expect(page.getByTestId("buildpc-row-2")).toContainText("Chưa tới");
  // A look can be picked and un-picked.
  await next.getByRole("button", { name: "Chọn mẫu khác" }).click();
  await page.getByTestId("sansale-look").filter({ hasText: "Mẫu 03" }).click();
  await expect(page.getByTestId("buildpc-look")).toContainText("Mẫu 03 · Hổ Phách");
  await page.getByRole("button", { name: "Để tự chọn" }).click();
  await expect(page.getByTestId("buildpc-look")).toContainText("Tự chọn, khác tập trước");
});

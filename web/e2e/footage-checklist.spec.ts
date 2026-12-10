// The footage checklist of a Review's features (src/lib/footageChecklist.ts): pure, so these tests open no page.
import { expect, test } from "@playwright/test";
import { footageFor } from "../src/lib/footageChecklist";

test("a product's name picks the list of its category", () => {
  expect(footageFor("AULA AU75 bàn phím cơ")?.name).toBe("bàn phím cơ");
  expect(footageFor("Chuột gaming Logitech G102")?.name).toBe("chuột");
  expect(footageFor("Tai nghe bluetooth Soundcore")?.name).toBe("tai nghe");
  expect(footageFor("Màn hình 27 inch 165Hz")?.name).toBe("màn hình");
  expect(footageFor("Loa bluetooth JBL")?.name).toBe("loa");
  expect(footageFor("SSD NVMe 1TB")?.name).toBe("ổ cứng / SSD");
  expect(footageFor("Pin dự phòng 20000mAh")?.name).toBe("sạc / pin dự phòng / cáp");
});

test("a name with no known category has no list, and a keyboard-and-mouse combo gets the keyboard list (first match wins)", () => {
  expect(footageFor("Áo thun cotton")).toBeNull();
  expect(footageFor("Bàn phím và chuột combo")?.name).toBe("bàn phím cơ");
});

test("every list has items to shoot", () => {
  for (const name of ["bàn phím", "chuột", "tai nghe", "màn hình", "loa", "webcam", "ssd", "sạc"]) {
    expect(footageFor(name)?.items.length).toBeGreaterThanOrEqual(5);
  }
});

# A review is edited in the scene strip, like a Build PC episode

Date: 2026-12-10. Replaces the remaining point of [the verdict scene](2026-12-08-review-verdict-scene.md): "Review still uses the page
of 4 voice lines (no scene strip)". Closes the "editor dải cảnh" item of #541.

**Decision.** `SansaleReview` shows `SansaleScenes` for both kinds. A review has the scenes hook, product, price, up to five features
(a Build PC episode three), the verdict and the end. The verdict scene holds the pros, cons with their level, "Dành cho", "Không hợp
với" and the score; the end scene holds the two call-to-action lines. A review's feature scene also has the clip cutter, the picture's
source and "ăn tiền". "Chung" carries the shop and its "say it" box. The footage hint is above the scenes.

`sansale_issues.scene_of_field` tells each problem on the scene whose field it names (the verdict's fields, the four captions, the
features by id), so the strip marks it; a caption problem now focuses the caption box of its scene.

**Why.** Two editors for the same template meant every change was made twice, and a review could not be edited a scene at a time.

**Cost.** The old review form (about 450 lines) and `SansaleReviewFeatures.tsx` are gone. An input with a problem is shown with a red
border only on the verdict and the source box, not on every field as before.

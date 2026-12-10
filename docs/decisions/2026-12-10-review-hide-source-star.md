# The review feature scene no longer shows "Nguồn ảnh" and "Tính năng ăn tiền"

Date: 2026-12-10. Replaces [the source and star of a review's features](2026-12-08-review-feature-source-star.md) for the page.

**Decision.** The two boxes are taken off a review's feature scene: members did not use them. The `feature_no_source` reminder
("ảnh chưa ghi nguồn") is gone with the box, since nothing on the page could fix it.

**Kept.** The data and the API stay as they were: `source` and `star` are still saved with a feature, `star` still makes the scene
last at least 4 s with larger words (`sansale.extra_frames`, `episodes.ts`), the limit of two is still enforced, and the MCP tool
`update_sansale_features` still takes both. So a video that already has a starred feature renders as before.

**Why.** Two boxes nobody fills in, and a yellow reminder for one of them on every feature with a picture.

# Săn Sale Build PC page: edited scene by scene (2026-12-07)

Step 2 of the owner's "trang video Săn Sale, phương án 2" spec, over [the data of step 1](2026-12-07-sansale-scene-photos.md).

- Two columns: the open scene on the left (sticky), "Chung" and the scenes on the right, one open at a time. Each thing
  has one place to edit it; the separate "Cảnh tính năng" block, "Biểu tượng", "Vùng nhấn" and the feature style are
  gone from the page (the data and the MCP tool keep them for old episodes).
- **Review đơn keeps its page**: the spec is about Build PC episodes.
- The API sends the scenes with their times and `issues`, each on a scene (`sansale_issues.py`); `problems` is
  unchanged.
- Until the live preview (step 3) the left column plays the rendered MP4 and jumps to the open scene, or sketches the
  scene when there is none.

# 2026-12-07 — The Tính năng and "Hợp với ai" scenes are edited on the video's page

Asked by the owner: the "later PR" of [the features decision](2026-12-06-sansale-features.md), where only the MCP tool
`update_sansale_features` could write these scenes.

## Decision

- **Two cards on a Build PC episode's page** (`SansaleFeatures`): up to three features (big text, small line, caption, icon,
  the region on the product's picture drawn by dragging, up/down, delete), the style of the scenes (zoom, callout, split), and
  "Hợp với ai" (up to three chips, a note, a caption).
- **The same save as the rest of the page and as the MCP tool** (`PATCH /api/sansale/{id}`); no api change, so the limits and
  the "chưa render lại" fingerprint are the api's.
- **Moving or deleting a feature moves the spoken text typed for it** (`voice.lines` f1…f3 are by position).
- **The region needs the episode's product picture** (`episode.photo`); without it the card says so.
- **A "Hợp với ai" with no chip is not stored** (the api's rule); the card says so.
- **Not done:** choosing the region with the keyboard.

# Săn Sale: a pointer line to the part a scene talks about (2026-12-07)

Issue #506. The owner liked the product scene's callout line and asked for it to reach the right part. This changes one
point of [the scene pictures decision](2026-12-07-sansale-scene-photos.md): an `own_photo` feature scene now draws a dot
and a line **when a point is set** (still no other overlay or icon).

- **`point` = {x, y}** as fractions of the scene's own picture, on `features[]` and on the episode (the product scene).
  No point, no change: a feature scene draws nothing, the product scene keeps its fixed line, and the fingerprint of an
  existing render is the same.
- **A point belongs to its picture.** It is dropped when the picture changes or goes.
- **Who sets it:** a member by clicking the picture on the video page, or an assistant through MCP
  (`view_sansale_photo`, then `points` of `update_sansale_features`). The app calls no vision AI itself, so it costs
  nothing to the team; an assistant can be wrong, so a person checks the render.
- Product scene: only the `tilt` and `blueprint` styles have a line. The other styles ignore the point, and the page
  says so.
- Same change, a bug on main: with three "Hợp với ai" chips the DEAL line was drawn over the third; three chips are now
  smaller.

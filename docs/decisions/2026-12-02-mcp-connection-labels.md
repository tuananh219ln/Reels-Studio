# 2026-12-02 — A name for each MCP connection, and when it was last used

Asked by the owner (step 2 of [departments](2026-12-02-departments.md)): with five Muse connected, every one reads
"Muse"; the director needs to tell them apart.

- **`mcp_authorizations.label` and `mcp_connections.label`** (migration 0155, at most 60 characters, spaces squeezed): typed on the
  consent screen (both the api's own page and `/settings/mcp`), copied to the connection when the code is exchanged and
  kept by refresh. A member renames their own (`PATCH /api/mcp/connections/{id}`); the director renames a department
  member's (`PATCH /api/departments/{id}/members/{user}/connections/{connection}`). Empty falls back to the app's name.
- **`mcp_connections.last_used_at`** is set when a tool runs through the connection (`mcp_auth.touch`), at most once a
  minute, so a busy assistant does not write on every call. It says when, not that the assistant is online.
- **The email shown is the Reels Studio member's.** Meta does not give the Muse account's email through OAuth, so the app
  cannot show it; a note field for it was left out.
- **Videos keep saying "Muse"** (`videos.assistant_app`): which connection wrote one is not stored. The member who made
  it is the way to tell, as each Muse is its own member.

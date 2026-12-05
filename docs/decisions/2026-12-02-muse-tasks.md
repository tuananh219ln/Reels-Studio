# 2026-12-02 — The director gives tasks to the members of a department

Asked by the owner (step 3 of [departments](2026-12-02-departments.md)): "giao việc trong tool". The tool cannot push a
command to Muse (MCP is pull-only: the assistant calls the tool), so a task is a row Muse reads when it is told to work.

- **`muse_tasks`** (migration 0156): kind (`make_videos`, `fill_footage`, `fix_video`, `custom`), body, count (1 to 20, for
  `make_videos` only), the assignee's Page (it must be the assignee's) and a video, status `pending` → `doing` → `done`
  (with a note) or `cancelled`. Only the director gives (`POST /api/muse-tasks`) and cancels; the assignee starts and finishes
  their own, on /muse or through MCP (`list_my_tasks`, `update_my_task`). The assignee must belong to a department. A fix with
  a video and no assignee goes to the member who made the video. A member sees only their tasks.
- **Telegram:** a new task is told to the assignee at once (`telegram.tell_task`), a new notice kind "task" that a member can
  mute; the bot off, Telegram not linked or muted only means no message, never a failed task.
- **No "Giao việc sửa" button on the video page yet** (the interface comes later); a fix is given from /muse with the video's
  number.
- **Nothing runs by itself.** A task does no work: the assistant does it with its other tools, inside the rights of its
  connection, and reports. No scheduling, no retries.

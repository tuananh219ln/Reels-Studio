from datetime import UTC, date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    event,
    false,
    func,
    inspect,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from . import product_specs

# A new video's "Dòng khảo sát" (pinned.py), when no script gave it a question of its own.
DEFAULT_PINNED_SURVEY = "Bạn hay ăn cặp nào nhất? Bình luận số thứ tự nhé"

NAMING = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)  # always stored normalized (lowercase)
    name: Mapped[str] = mapped_column(String(60))
    password_hash: Mapped[str] = mapped_column(String(255))
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The member's own "Mẫu cho video mới" (autoedit.chosen_template): "app" or an edit_templates id; None for none.
    edit_template_default: Mapped[object | None] = mapped_column(JSONB(none_as_null=True))
    # "Tự duyệt" (migration 0083): their finished renders are approved by the app (auto_approve.py).
    auto_approve: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Their last "Cập nhật view" on "Bài đăng" (migration 0088): once per 5 minutes (routes_posts.REFRESH_EVERY).
    views_refreshed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # When their "Đối thủ" page last said the competitor extension is there (migration 0098): MCP tells the
    # assistant whether a queued scan will be picked up (competitors.scanner_online).
    competitor_scanner_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # "Có gì mới" (migration 0132): when the newest change they were shown was merged; changes merged later are new.
    changelog_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Private Telegram messages (migration 0133, telegram.py): the chat the bot tells them about their own work, linked
    # once through the bot's /start link; the link's one-time code (hashed) while it is valid; the kinds they muted.
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    telegram_username: Mapped[str | None] = mapped_column(String(64))
    telegram_linked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    telegram_link_code_hash: Mapped[str | None] = mapped_column(String(64))
    telegram_link_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    telegram_muted: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))

    # The director (migration 0154, docs/decisions/2026-12-02-departments.md): set by `python -m reels_api set-director`,
    # makes and runs departments. The department the member works in, if any: one at most.
    is_director: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), index=True)
    # The member's picture (migration 0158, docs/decisions/2026-12-02-member-avatar.md): a storage key, null for none.
    avatar_key: Mapped[str | None] = mapped_column(Text)
    # The picture of the member's own Muse assistant, the director's box on the chart (same migration).
    assistant_avatar_key: Mapped[str | None] = mapped_column(Text)

    sessions: Mapped[list["Session"]] = relationship(back_populates="user")
    department: Mapped["Department | None"] = relationship(foreign_keys=[department_id])


class MuseTask(Base):
    """A job the director gives a member of a department (muse_tasks.py): "make 3 videos about X for Page A", fill a
    video's footage, fix a video. The member's assistant reads its own through MCP and reports back."""

    __tablename__ = "muse_tasks"
    __table_args__ = (Index("ix_muse_tasks_assignee_status", "assignee_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), index=True)
    assignee_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    fanpage_id: Mapped[int | None] = mapped_column(ForeignKey("fanpages.id", ondelete="SET NULL"))
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    kind: Mapped[str] = mapped_column(String(16))  # make_videos | fill_footage | fix_video | custom
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    count: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="pending", server_default="pending")
    result: Mapped[str] = mapped_column(Text, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    assignee: Mapped[User] = relationship(foreign_keys=[assignee_id])
    fanpage: Mapped["Fanpage | None"] = relationship(foreign_keys=[fanpage_id])


class Department(Base):
    """A group of members (the director's "muse") that the director runs from /muse; each member has at most
    `departments.PAGE_LIMIT` Pages (departments.py)."""

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Chairs drawn on the department chart; a member needs one (migration 0157).
    seats: Mapped[int] = mapped_column(default=5, server_default="5")


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="sessions")


class RenderNode(Base):
    """A member's own computer that renders for the team (render_nodes.py), known by a token shown once."""

    __tablename__ = "render_nodes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by: Mapped["User"] = relationship()


class McpClient(Base):
    __tablename__ = "mcp_clients"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    redirect_uri: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class McpAuthorization(Base):
    __tablename__ = "mcp_authorizations"

    ticket_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    client_id: Mapped[str] = mapped_column(ForeignKey("mcp_clients.id", ondelete="CASCADE"))
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"))
    challenge: Mapped[str] = mapped_column(String(128))
    resource: Mapped[str] = mapped_column(Text)
    scopes: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(Text)
    # The callback this grant goes back to: one the client registered (a loopback one on this session's port).
    # Empty on grants made before Claude could connect, which used the client's only callback.
    redirect_uri: Mapped[str] = mapped_column(Text, server_default="")
    # The name the member gave the connection on the consent screen (migration 0155); "" for none.
    label: Mapped[str] = mapped_column(String(60), default="", server_default="")
    code_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    client: Mapped[McpClient] = relationship()


class McpConnection(Base):
    __tablename__ = "mcp_connections"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    client_id: Mapped[str] = mapped_column(ForeignKey("mcp_clients.id", ondelete="CASCADE"))
    scopes: Mapped[str] = mapped_column(String(100))
    resource: Mapped[str] = mapped_column(Text)
    access_hash: Mapped[str] = mapped_column(String(64), unique=True)
    refresh_hash: Mapped[str] = mapped_column(String(64), unique=True)
    access_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Its name ("Muse 1") from the consent screen, kept when the tokens rotate, and when a tool last ran through it
    # (mcp_auth.touch, at most once a minute) (migration 0155).
    label: Mapped[str] = mapped_column(String(60), default="", server_default="")
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    client: Mapped[McpClient] = relationship()


# A video is locked while it has one of these jobs; a partial unique index allows only one per video.
ACTIVE_JOB_STATUSES = ("queued", "running")


DEFAULT_POST_TIMES = ("07:00", "11:30", "17:00", "20:00", "21:30")
DEFAULT_POST_TIMES_SQL = '\'["07:00", "11:30", "17:00", "20:00", "21:30"]\'::jsonb'


knowledge_topic_templates = Table(
    "knowledge_topic_templates",
    Base.metadata,
    Column("knowledge_topic_id", ForeignKey("knowledge_topics.id", ondelete="CASCADE"), primary_key=True),
    Column("edit_template_id", ForeignKey("edit_templates.id", ondelete="CASCADE"), primary_key=True),
)


class KnowledgeTopic(Base):
    """One line of /knowledge: the prompts and banned words of the videos in this topic. Empty until written."""

    __tablename__ = "knowledge_topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    script_prompt: Mapped[str] = mapped_column(Text, default="")
    clone_prompt: Mapped[str] = mapped_column(Text, default="")
    # "Nhờ AI sửa" (the studio's notes): empty uses prompts/revise_default.txt.
    revise_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    banned_words: Mapped[list] = mapped_column(JSONB, default=list)
    # "Gợi ý tìm ảnh": what the group's photos show (growing plants, not cooked dishes...), added to the script and
    # clone prompts so the AI writes the scenes' search keywords and image prompts for it. Empty: nothing added.
    photo_hint: Mapped[str] = mapped_column(Text, default="", server_default="")
    # The group's own narration voice (an ElevenLabs id, "vieneu:<id>" or "google:<name>"): a new video of the group starts with it,
    # over its maker's defaults (video_options.apply_defaults). Empty: the maker's defaults decide.
    voice_id: Mapped[str] = mapped_column(String(200), default="", server_default="")
    # The group's backup voice: a narration whose own voice cannot be read (every key of its service wrong or spent) is
    # read with this one instead (jobs.narrate). Empty: no backup.
    voice_backup_id: Mapped[str] = mapped_column(String(200), default="", server_default="")
    # "Giọng đọc theo vai" (migration 0127, voice_format.py): each role's voice and source (a TTS service or an
    # uploaded file) and the group's narration rules, read by whoever builds its videos; {} for none. Not applied.
    voice_format: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'::jsonb"))
    # "Từ video mẫu" (reference.py): the prompt that writes a script from a sample video, and the one that analyses
    # the sample on its own (ways B, C and D). Empty: the default in prompts/.
    learn_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    analyze_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    # "Prompt viết bài" (articles.py): the caption of an article ("Bài viết"). Empty: prompts/article_default.txt.
    article_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    # The 30-day plan (plans.py): its prompt (empty: the default one), the date of day 1 in Vietnam, how many ideas
    # a day the AI is asked for, and the AI's last plan, kept for a member to look at before it replaces the plan.
    plan_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    plan_start_date: Mapped[date | None] = mapped_column(Date)
    plan_per_day: Mapped[int] = mapped_column(Integer, default=4, server_default="4")
    plan_draft: Mapped[dict | None] = mapped_column(JSONB)
    # "HH:MM" in Vietnam: the n-th idea of a plan day is suggested to be posted at the n-th time.
    plan_post_times: Mapped[list] = mapped_column(
        JSONB, default=lambda: list(DEFAULT_POST_TIMES), server_default=text(DEFAULT_POST_TIMES_SQL)
    )
    # The IANA zone `plan_post_times` are written in (schedule_tz.py, migration 0134): VN or a US zone.
    # Server default only, so a row made while the database is at an older revision (the migration tests) leaves it out.
    schedule_timezone: Mapped[str] = mapped_column(String(40), server_default="Asia/Ho_Chi_Minh")
    # How many videos the group's trial counts towards ("Tiến độ verdict" on its plan); None: no banner. Only a count:
    # the verdict itself is decided by the team in a meeting.
    video_target: Mapped[int | None] = mapped_column(Integer)
    # "Cho cả đội sửa" (migration 0071): off, only the group's maker (`created_by_id`) edits the group and its plan;
    # everyone still uses it (ownership.ensure_group_editor).
    team_edit: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # "Kiểu video" of its new videos (migration 0073, videos.GROUP_VIDEO_MODES): "slides", "single" ("Video xuyên
    # suốt") or "alternate" (odd Vietnam calendar days "single", even days "slides"). A mode asked for the one video
    # wins (videos.resolve_video_mode).
    video_mode: Mapped[str] = mapped_column(String(20), default="slides", server_default="slides")
    # "Chữ & phụ đề" of its new videos (migration 0074, text_looks.FIELDS), over their maker's defaults; None: the
    # maker's. `text_ai`: the script call also picks each video's own look over it. `text_suggestions`: the AI's
    # last looks for the group ("AI gợi ý"), kept for a member to pick one.
    text_look: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    text_ai: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # "Chuyển động & âm thanh" of its new videos (migration 0142, video_options.GROUP_VIDEO_FIELDS: motion, narration,
    # music), over their maker's defaults; None: the maker's.
    video_look: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # "Không dùng cảnh có người" (migration 0090, owner 2026-11-15): the group's scenes show no faces or bodies (hands
    # at work are fine). The assistants read it from the video and pick footage by it; on for "Ăn Lành Sống Khỏe".
    no_people: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # "Cảnh kết Theo dõi & Chia sẻ" (migration 0115, outro.py): its new videos end on the shared follow-and-share
    # scene, which takes the place of a closing call to action of their script.
    outro_cta: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    text_suggestions: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # "Mô tả YouTube" (migration 0126, youtube_meta.py): the YouTube hashtags, keywords, Subscribe line and disclaimer
    # its videos' uploads carry instead of the Facebook caption; None: the caption and the video's hashtags.
    youtube_meta: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # "QC & duyệt" (migration 0136, qc_config.py): the group's yellow ranges and whether approving asks for a title;
    # None: the app's defaults, as every group before.
    qc_config: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # The group's "Mẫu dựng" (part 2 of docs/specs/per-user-settings-ownership), picked from the saved ones, and the
    # one its new videos take ("app" or one of them; None for none), over their maker's own (autoedit).
    edit_templates: Mapped[list["EditTemplate"]] = relationship(
        secondary=knowledge_topic_templates, order_by="EditTemplate.name"
    )
    edit_template_default: Mapped[object | None] = mapped_column(JSONB(none_as_null=True))
    # "Thứ tự nguồn ảnh": the stock sources in the order its videos ask them ("Tự tìm ảnh", the picker, "Tìm ảnh").
    # None: the app's order (routes_videos.STOCK_SOURCES). Sources missing from it follow in the app's order.
    stock_order: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    # "Tư liệu" (migration 0076): the folder of the team's one "Kho tư liệu" the group uses, its view showing that
    # folder with its subfolders; None: none linked. A folder belongs to at most one group; renaming the folder on
    # /media follows here, clearing it unlinks (docs/decisions/2026-11-11-media-folders.md).
    media_folder: Mapped[str | None] = mapped_column(String(200), unique=True)
    # Who made the group: only they delete it (ownership.py); None (made before 2026-11-09, maker unknown): nobody.
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TopicPlanItem(Base):
    """One video idea of a topic group's 30-day plan, or of its Backlog when it has no day. Its status comes from the
    linked video and its posts (plans.item_status), so it can never disagree with them; deleting the video unlinks
    it."""

    __tablename__ = "topic_plan_items"
    __table_args__ = (
        CheckConstraint("day IS NULL OR day BETWEEN 1 AND 30", name="day"),
        Index("ix_topic_plan_items_knowledge_topic_id_day", "knowledge_topic_id", "day", "position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_topic_id: Mapped[int] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="CASCADE"))
    day: Mapped[int | None] = mapped_column(Integer)  # None: in the Backlog
    position: Mapped[int] = mapped_column(Integer)  # 1-5 within the day; any number in the Backlog
    topic: Mapped[str] = mapped_column(Text)  # becomes the video's Chủ đề
    pain_group: Mapped[str] = mapped_column(String(100), default="", server_default="")
    pain: Mapped[str] = mapped_column(Text, default="", server_default="")
    hook: Mapped[str] = mapped_column(Text, default="", server_default="")
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"), unique=True)
    # Who added the idea (by hand, or by saving a plan or a Backlog list): only they delete it.
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TopicDoc(Base):
    """A document of a topic group ("Tài liệu" on Kho kiến thức): a Markdown file of how the group's Page is run (a
    template, a plan, a prompt, a report, the daily job). The copy here is the master; assistants read it through
    MCP (`list_docs`, `get_doc`) instead of having its rules pasted into their jobs."""

    __tablename__ = "topic_docs"
    __table_args__ = (UniqueConstraint("knowledge_topic_id", "name", name="uq_topic_docs_topic_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_topic_id: Mapped[int] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="CASCADE"), index=True)
    section: Mapped[str] = mapped_column(String(20))  # a key of topic_docs.SECTIONS
    name: Mapped[str] = mapped_column(String(120))  # its file name, e.g. "mau-chung.md"
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    pinned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class VideoReference(Base):
    """A sample video members learn from ("Từ video mẫu", reference.py): its file stays stored so scene clips can be
    cut from it, by any number of videos. `frames` are the stills the AI looks at: [{"second", "key", "note"}], the
    note written by the analysis. `analysis` is empty until the AI analysed it; members may edit it."""

    __tablename__ = "video_references"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_url: Mapped[str | None] = mapped_column(Text)  # None: an uploaded file
    source_name: Mapped[str] = mapped_column(String(300))  # the link or the uploaded file's name, display only
    video_key: Mapped[str | None] = mapped_column(String(200))  # None until a link is downloaded by the job
    seconds: Mapped[float | None] = mapped_column(Float)
    transcript: Mapped[str] = mapped_column(Text, default="", server_default="")
    # The same words with their seconds, [{"text", "start", "end"}]: "Edit từ footage" cuts and captions by them.
    words: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    frames: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    analysis: Mapped[str] = mapped_column(Text, default="", server_default="")
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    created_by: Mapped[User] = relationship()


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic: Mapped[str] = mapped_column(Text)
    # Its name in the app's lists, when it is not the title scene's text: "… (copy)" for "Nhân bản y hệt" (duplicate.py).
    # Never drawn on the video.
    name: Mapped[str | None] = mapped_column(String(200))
    knowledge_topic_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_topics.id"))
    has_script: Mapped[bool] = mapped_column(Boolean, default=False)
    # "Tự viết": a member wrote the script, so no AI wrote it and none reviewed its safety.
    hand_written: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Where a "Tự viết" script came from: the imported file's name or what an assistant gave (a source video's link).
    source_note: Mapped[str] = mapped_column(String(300), default="", server_default="")
    # "assistant": the script was written by a member's own Claude through MCP (on their plan, at no cost to the
    # team's AI service); "": by the team's AI service in a job, or typed by a member.
    written_via: Mapped[str] = mapped_column(String(20), default="", server_default="")
    # Which assistant wrote it through MCP (mcp_auth.app_of: ChatGPT, Claude, Claude Code, Gemini, Antigravity, Muse); "" when unknown
    # (made before this was kept) or not written through MCP.
    assistant_app: Mapped[str] = mapped_column(String(20), default="", server_default="")
    title_options: Mapped[list] = mapped_column(JSONB, default=list)
    caption: Mapped[str] = mapped_column(Text, default="")
    hashtags: Mapped[list] = mapped_column(JSONB, default=list)
    affiliates: Mapped[list] = mapped_column(JSONB, default=list)
    # The pinned comment's template before migration 0110; no longer read or written, kept for a while in case the
    # change has to be undone (docs/decisions/2026-11-19-pinned-comment-fixed-shape.md).
    pinned_comment: Mapped[str] = mapped_column(Text, default="")
    # "Dòng khảo sát": the pinned comment's last line, under the title and the scenes (pinned.py); "" for none.
    pinned_survey: Mapped[str] = mapped_column(
        Text, default=DEFAULT_PINNED_SURVEY, server_default=DEFAULT_PINNED_SURVEY
    )
    # "Bình luận thêm": more comments the Page writes under each reel after the first, in order (post_comments.py).
    extra_comments: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    self_review: Mapped[list] = mapped_column(JSONB, default=list)
    music_suggestions: Mapped[list] = mapped_column(JSONB, default=list)
    thumbnail_key: Mapped[str | None] = mapped_column(String(200))
    # "Đã dán link tay" (migration 0071): a member pasted its affiliate links on Facebook, so the worker never writes or
    # edits a comment under its posts; products attached to it are only a record.
    manual_comment: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    # "Bình luận aff tự động" for this video alone (aff_sets.py, migration 0113): none at all, or these sets (ids of any
    # Page's sets, in order; a Page none of them belongs to plans its own) instead of the app's choice.
    aff_comments_off: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    aff_set_ids: Mapped[list | None] = mapped_column(JSONB)
    # "Giữ media": the worker never cleans this video's files (media_cleanup.py); `media_cleaned_at` is when it did, and
    # `media_freed_bytes` how much that freed. The MP4s and the thumbnail stay.
    keep_media: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    media_cleaned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    media_freed_bytes: Mapped[int | None] = mapped_column(BigInteger)
    mp4_key: Mapped[str | None] = mapped_column(String(200))
    mp4_seconds: Mapped[float | None] = mapped_column(Float)
    # "MP4 tải lên" (mode "upload", upload_mp4.py): the finished MP4 a member or Muse sent, as stored
    # ({storage_key, url, size_bytes, sha256, uploaded_at, uploaded_by}), what ffprobe read from it ({width, height,
    # duration_s, fps, video_codec, audio_codec, has_audio}), the sender's note and the key that makes a repeated send
    # return this video. None on every other video.
    source_mp4: Mapped[dict | None] = mapped_column(JSONB)
    media_info: Mapped[dict | None] = mapped_column(JSONB)
    upload_note: Mapped[str | None] = mapped_column(Text)
    upload_key: Mapped[str | None] = mapped_column(String(100), index=True)
    # The MP4's automatic QC (qc.py), measured by the render job that made it: {"status", "checks": [...]}.
    qc: Mapped[dict | None] = mapped_column(JSONB)
    render_seconds: Mapped[float | None] = mapped_column(Float)
    # Fingerprint of everything that changes the MP4, taken at render time (see videos.render_signature).
    rendered_signature: Mapped[str | None] = mapped_column(String(64))
    rendered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The review gate (review.py, docs/decisions/2026-11-26-review-gate.md): nothing is scheduled or posted until a
    # member approves the MP4. `pending_review` is the start (and what every render goes back to), then `approved`
    # or `rejected`. "Scheduled" and "published" are not stored: they are read from the video's posts.
    review_status: Mapped[str] = mapped_column(String(16), default="pending_review", server_default="pending_review")
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # web | muse_chat | auto | legacy (approved by being posted before the gate existed)
    approved_via: Mapped[str | None] = mapped_column(String(16))
    # The MP4's fingerprint (rendered_signature) at approval: an approval holds only for that MP4.
    approved_signature: Mapped[str | None] = mapped_column(String(64))
    # "Chiến lược" and "Kịch bản theo nhịp" (strategy.py): what the video is about and its beats, written by Muse
    # through MCP and edited on the video page; None for a video made without them.
    strategy: Mapped[dict | None] = mapped_column(JSONB)
    beats: Mapped[list | None] = mapped_column(JSONB)
    music_key: Mapped[str | None] = mapped_column(String(200))
    music_name: Mapped[str | None] = mapped_column(String(200))  # the uploaded file's name, display only
    music_volume: Mapped[int] = mapped_column(Integer, default=25)  # percent
    # "AI gợi ý hiệu ứng" when the video was made: its script call also picks each scene's effects.
    ai_effects: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Where in the song the video's music starts, in seconds ("Bài nhạc bắt đầu từ giây").
    music_start: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    voice_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    # The video's own settings (video_options.DEFAULTS keys); None renders the original template.
    options: Mapped[dict | None] = mapped_column(JSONB)
    # Snapshot taken when "Nhân bản" was pressed: the source's title, topic, edited script and the change
    # request. A clone draft keeps it, so cancelling and writing again reruns the same clone.
    clone_source: Mapped[dict | None] = mapped_column(JSONB)
    # "Clone" from "Phân tích đối thủ" (migration 0109, clone.py): the competitor's video it was built from, kept as
    # plain text (its Facebook link, the channel's name then) plus the row its sample comments are read from, which
    # goes when the competitor is deleted while the link and name stay. Copies ("Nhân bản", shuffles) keep all three.
    competitor_source_url: Mapped[str | None] = mapped_column(Text)
    competitor_source_name: Mapped[str | None] = mapped_column(String(200))
    competitor_source_video_id: Mapped[int | None] = mapped_column(
        ForeignKey("competitor_videos.id", ondelete="SET NULL"), index=True
    )
    # The "Mẫu dựng" last put on the video ({id, name, source: video|group|member, data}): another one put on later
    # takes its sounds and layers off first (autoedit.put), and "video" (chosen on it) wins when its scenes are
    # written again.
    edit_template: Mapped[dict | None] = mapped_column(JSONB)
    # "Từ video mẫu": the sample video the script is learned from and the way it was asked for (reference.MODES:
    # quick, twostep, review, reuse). Deleting the sample keeps the video and its clips.
    reference_id: Mapped[int | None] = mapped_column(ForeignKey("video_references.id", ondelete="SET NULL"), index=True)
    reference_mode: Mapped[str | None] = mapped_column(String(16))
    # Where the video is made for: facebook (a Reel, Shopee links) or tiktok (posted by hand, TikTok Shop's cart). A
    # TikTok version is its own video, cloned from the Facebook one it names in `variant_of_id`.
    platform: Mapped[str] = mapped_column(String(16), default="facebook", server_default="facebook")
    # How the video is built (videos.MODES): "slides", each scene over its own photo or clip; "single" ("Video xuyên
    # suốt"), the title scene's photo or clip under every scene, a scene's own photo shown only as its photo layer.
    # Switching keeps every photo, clip and layer, so switching back loses nothing. "upload" is a finished MP4 sent in
    # whole: no scenes, never rendered (videos.UPLOAD).
    mode: Mapped[str] = mapped_column(String(16), default="slides", server_default="slides")
    # "Săn Sale Build PC" (mode "buildpc", buildpc.py): the episode's checked data; null for every other video.
    buildpc: Mapped[dict | None] = mapped_column(JSONB)
    # The video's kind (sansale.KINDS): "chia-canh" is every video made of scenes; "sansale-buildpc" and "sansale-review"
    # are made from one episode of remotion/sansale/, kept in `sansale` (the template's data, sansale.check_episode, and
    # "rendered": the fingerprint of the data its last render used). Null `sansale` for a "chia-canh" video.
    kind: Mapped[str] = mapped_column(String(20), default="chia-canh", server_default="chia-canh")
    sansale: Mapped[dict | None] = mapped_column(JSONB)
    # "Loại nội dung": what kind of content a member says it is (Hướng dẫn, Mẹo nhanh...), free text; "" for none.
    content_type: Mapped[str] = mapped_column(String(40), default="", server_default="")
    variant_of_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    # "Nhân bản xáo cảnh" (shuffle.py): the video this copy was shuffled from (the first one, for a copy of a copy),
    # its content scenes' order as that video's scene ids ("12,10,11"), so later copies take another order, and the
    # title the copy started with: "Đổi tiêu đề" is asked for while the title scene still says it. "Bỏ qua" clears it.
    shuffled_from_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"), index=True)
    scene_order: Mapped[str | None] = mapped_column(Text)
    review_title: Mapped[str | None] = mapped_column(Text)
    # "Không dùng tiêu đề" (migration 0136): the member chose no title text, so approving does not ask for one even in a
    # group that does (review.qc_report); `kept_title` is the text the title scene had then, given back when unticked.
    no_title: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    kept_title: Mapped[str | None] = mapped_column(Text)
    # Shopee product suggestions (affiliate_suggest.py): asked for, with whose account, done, and what went wrong.
    suggest_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suggest_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    suggested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suggest_error: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id])
    scenes: Mapped[list["Scene"]] = relationship(
        back_populates="video", order_by="(Scene.is_title.desc(), Scene.position, Scene.id)", passive_deletes=True
    )


class Scene(Base):
    __tablename__ = "scenes"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    is_title: Mapped[bool] = mapped_column(Boolean, default=False)
    position: Mapped[int] = mapped_column(Integer, default=0)
    text: Mapped[str] = mapped_column(Text, default="")
    seconds: Mapped[float] = mapped_column(Float)
    # "Tự khớp lời đọc": once its narration is made, the scene lasts as long as it (videos.auto_seconds). Typing the
    # seconds turns it off. The scenes the app writes (script, "Tự viết", "Thêm cảnh") start on; older ones off.
    seconds_auto: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    keywords: Mapped[list] = mapped_column(JSONB, default=list)
    # The same search terms in English: Western stock libraries (Pixabay, Pexels) index in English,
    # so their searches use these; the Vietnamese list stays for Openverse and for display.
    keywords_en: Mapped[list] = mapped_column(JSONB, default=list)
    image_prompt: Mapped[str] = mapped_column(Text, default="")
    image_key: Mapped[str | None] = mapped_column(String(200))
    # "upload" or the Pixabay URL the image came from: "Tìm lại ảnh" must pick a different one.
    image_source: Mapped[str | None] = mapped_column(Text)
    image_error: Mapped[str | None] = mapped_column(Text)
    # Picked by the app after the script ("Tự tìm ảnh"): shown as "Tự chọn, kiểm tra lại" until the photo changes.
    image_auto: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # A stock photo whose licence asks for credit (a Wikimedia CC BY/BY-SA photo): {url, license, author, page, source,
    # line}. It counts only while `url` is still the scene's image_source, so any other photo silently ends it.
    image_credit: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # "Sửa ảnh" (image_edit.py): the photo the scene had before its first edit, so "Khôi phục ảnh gốc" brings it back.
    # None for a photo never edited; any new photo, clip or removal drops it (videos.drop_original).
    image_original_key: Mapped[str | None] = mapped_column(String(200))
    # "Tìm chữ/logo tự động" (image_marks job): {"key": the photo it looked at, "boxes": [[x, y, w, h], ...]}, offered
    # as boxes in "Xóa vùng" while the scene still shows that photo.
    image_marks: Mapped[dict | None] = mapped_column(JSONB)
    # "Khung ảnh" (reels_render.framing): None is "Tự động", by the photo's shape; "cover" fills the frame as every
    # photo once did, "whole" keeps the photo's shape and "square" cuts it square, both over its blurred copy. Only a
    # content scene's photo on a slide video is framed so; the title and a backdrop video always fill the frame.
    image_fit: Mapped[str | None] = mapped_column(String(8))
    # Where the square is cut along the photo's longer side, 0 to 1; None: the middle. A new photo drops it.
    image_crop_offset: Mapped[float | None] = mapped_column(Float)
    # "Ẩn chữ sau X giây" of this scene (1 to 6, steps of 0.5): its text fades out after this many seconds. None: the
    # video's own (video_options "text_hold_sec"). Never applied to the title scene or the last scene.
    text_hold_sec: Mapped[float | None] = mapped_column(Float)
    # Where PC Shopee's tiers and "Cộng dồn" captions sit in this scene: "top" (14–30% of the frame) or None, the lower
    # zone (62–78%), clear of the platforms' caption bars.
    text_zone: Mapped[str | None] = mapped_column(String(6))
    # "Làm mờ vùng" on a clip: {"key": the clip, "boxes": [[x, y, w, h], ...]} as fractions of the 1080x1920 frame,
    # blurred for the whole scene (reels_render/blur.py) while the scene still shows that clip.
    video_blur: Mapped[dict | None] = mapped_column(JSONB)
    voice_text: Mapped[str] = mapped_column(Text, default="")
    # The scene's own narration voice (an ElevenLabs id, vieneu:<name> or google:<name>); None reads with the video's
    # (video_options.scene_voice), as every scene did before migration 0091.
    voice_id: Mapped[str | None] = mapped_column(String(64))
    # "Hiện dần" of the scene's card ("Thẻ", reels_render.layers.CARD): {"parts": [{"until": the fraction of the card's
    # height shown from this part on, "words": the part's narration words}, ...]}, the last part's until 1. The render
    # lays the card once per part, each with its lower rows cleared, coming in as the narration reaches it
    # (videos.reveal_steps). None: the card shows whole.
    reveal: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # The last narration MP3 made for this scene and the tts.voice_signature it was made from: it is reused
    # while the signature still matches, so a re-render does not pay ElevenLabs again.
    voice_key: Mapped[str | None] = mapped_column(String(200))
    # "custom:<hash>" for an MP3 a member uploaded (videos.set_custom_voice): never made again by a voice job, and
    # `voice_name` is its file's name. Both go when it is removed.
    voice_signature: Mapped[str | None] = mapped_column(String(64))
    voice_seconds: Mapped[float | None] = mapped_column(Float)
    voice_name: Mapped[str | None] = mapped_column(String(200))
    # Each spoken word's seconds in the narration MP3, [{"text", "start", "end"}], from ElevenLabs' `with-timestamps` while
    # "Cộng dồn" is on; None: unknown (another service, an uploaded file, or narration made before), and the render
    # estimates them. Cleared whenever the narration changes.
    voice_words: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    # A clip shown instead of the photo: a scene has one or the other, never both.
    video_key: Mapped[str | None] = mapped_column(String(200))
    video_seconds: Mapped[float | None] = mapped_column(Float)  # the clip's probed length
    video_start: Mapped[float] = mapped_column(Float, default=0)
    video_speed: Mapped[float] = mapped_column(Float, default=1)
    # "Lặp clip": a clip shorter than its scene starts again from its start time instead of holding its last frame.
    video_loop: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # "Tiếng gốc": the clip's own sound is heard in the render ("Edit từ footage" turns it on); off, it is left out.
    video_sound: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # What the clip's sound says, [{"text", "start", "end"}] in the clip's own seconds (ElevenLabs Speech-to-Text):
    # captions follow these real times. None for every other clip; any new clip drops them.
    words: Mapped[list | None] = mapped_column(JSONB)
    # Where a member dragged the text box (its centre in the 1080×1920 frame); None: the video's place for its
    # scenes, else the template's. The renderer keeps the box inside the platforms' safe zone.
    text_x: Mapped[int | None] = mapped_column(Integer)
    text_y: Mapped[int | None] = mapped_column(Integer)
    # The studio's per-scene effects (reels_render.effects): the transition into this scene, None for the video's;
    # its colour preset, None for the picture as shot. The title scene has neither.
    transition: Mapped[str | None] = mapped_column(String(16))
    color: Mapped[str | None] = mapped_column(String(24))
    # The music's level during this scene (reels_render.sounds.MUSIC_LEVELS); None: the video's.
    music_level: Mapped[str | None] = mapped_column(String(8))
    # A "Cảnh động" (motion.py): HyperFrames markup an assistant wrote, rendered by the worker into the scene's clip.
    # {"html", "seconds", "photo_key": a copy of the scene's photo the markup may show, "clip_key": the clip it
    # made}. The scene shows it while video_key is still clip_key; another photo or clip simply takes its place.
    motion: Mapped[dict | None] = mapped_column(JSONB)
    # The scene of the first video a "Nhân bản xáo cảnh" copy comes from (shuffle.py), for its order; None otherwise.
    source_scene_id: Mapped[int | None] = mapped_column(Integer)

    video: Mapped[Video] = relationship(back_populates="scenes")
    layers: Mapped[list["SceneLayer"]] = relationship(
        back_populates="scene", order_by="SceneLayer.position", cascade="all, delete-orphan", passive_deletes=True
    )
    sounds: Mapped[list["SceneSound"]] = relationship(
        back_populates="scene", order_by="SceneSound.id", cascade="all, delete-orphan", passive_deletes=True
    )


class SceneSound(Base):
    """A sound effect heard from a second of its scene (reels_render.sounds), added in the studio."""

    __tablename__ = "scene_sounds"

    id: Mapped[int] = mapped_column(primary_key=True)
    scene_id: Mapped[int] = mapped_column(ForeignKey("scenes.id", ondelete="CASCADE"), index=True)
    sound: Mapped[str] = mapped_column(String(24))
    start: Mapped[float] = mapped_column(Float, default=0)  # seconds into the scene
    volume: Mapped[str] = mapped_column(String(8), default="normal")
    # "manual": a member put it there; "auto_title_reveal": the title motion's ting for slot `slot_index`
    # (title_motion.sync_title_sfx owns those rows).
    origin: Mapped[str] = mapped_column(String(20), default="manual", server_default="manual")
    slot_index: Mapped[int | None] = mapped_column(Integer)

    scene: Mapped[Scene] = relationship(back_populates="sounds")


class SceneLayer(Base):
    """A text, sticker or photo layer over a scene for its own seconds (reels_render.layers), added in the studio."""

    __tablename__ = "scene_layers"

    id: Mapped[int] = mapped_column(primary_key=True)
    scene_id: Mapped[int] = mapped_column(ForeignKey("scenes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)  # laid on in this order, the last on top
    kind: Mapped[str] = mapped_column(String(8))  # "text" | "sticker" | "photo"
    text: Mapped[str] = mapped_column(Text, default="")
    sticker: Mapped[str] = mapped_column(String(24), default="")
    start: Mapped[float] = mapped_column(Float, default=0)  # seconds into the scene
    seconds: Mapped[float] = mapped_column(Float, default=2)
    x: Mapped[int] = mapped_column(Integer, default=540)  # its centre in the 1080×1920 frame
    y: Mapped[int] = mapped_column(Integer, default=960)
    size: Mapped[str] = mapped_column(String(8), default="medium")
    style: Mapped[str] = mapped_column(String(16), default="outline")
    animation: Mapped[str] = mapped_column(String(16), default="fade")
    # The photo of a half-frame photo layer (style "half"), its own copy; "Ảnh món" shows its scene's photo instead.
    image_key: Mapped[str | None] = mapped_column(String(200))
    # A half-frame photo's height in percent of the frame (30-45); other layers ignore it.
    height: Mapped[int] = mapped_column(Integer, default=38, server_default="38")
    # An inset photo's full-width layout (reels_render.inset); `inset_layout` null: the old square above. A null width
    # or gap is the video's ("Thiết lập"), a null fit "auto_crop", a null cut the middle; the top only when "manual".
    inset_layout: Mapped[str | None] = mapped_column(String(8))
    inset_width_pct: Mapped[int | None] = mapped_column(Integer)
    inset_gap_px: Mapped[int | None] = mapped_column(Integer)
    inset_fit: Mapped[str | None] = mapped_column(String(16))
    inset_crop_pct: Mapped[float | None] = mapped_column(Float)
    inset_top_px: Mapped[int | None] = mapped_column(Integer)

    scene: Mapped[Scene] = relationship(back_populates="layers")


class EditTemplate(Base):
    """A team's "Mẫu dựng", saved from a video it likes (autoedit.Template as JSON)."""

    __tablename__ = "edit_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    data: Mapped[dict] = mapped_column(JSONB)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class VideoNote(Base):
    """A member's comment at a second of the video ("Góp ý" in the studio), sent to the AI with "Nhờ AI sửa"."""

    __tablename__ = "video_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    at: Mapped[float] = mapped_column(Float)  # seconds from the video's start
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(8), default="open")  # open | sent (to a revise job) | done
    reply: Mapped[str] = mapped_column(Text, default="")  # the AI's answer once done
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        Index(
            "uq_jobs_active_video", "video_id", unique=True, postgresql_where=text("status IN ('queued', 'running')")
        ),
        Index("ix_jobs_status_id", "status", "id"),
        Index(
            "uq_jobs_active_article",
            "article_id",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
        Index(
            "uq_jobs_active_plan",
            "knowledge_topic_id",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running') AND kind = 'plan'"),
        ),
        Index(
            "uq_jobs_active_slot_comments",
            "plan_slot_id",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running') AND kind = 'slot_comments'"),
        ),
        Index(
            "uq_jobs_active_text_look",
            "knowledge_topic_id",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running') AND kind = 'text_look'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Every job belongs to a video, except a plan job ("Tạo bằng AI" on /knowledge) and a text_look job ("AI gợi ý"
    # of a group's "Chữ & phụ đề"), which belong to a topic group,
    # and an article_caption job, which belongs to an article.
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    knowledge_topic_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="CASCADE"))
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"))
    # script | clone | learn | render | publish | unpublish | check | image | photos | voice | plan | revise
    # | article_caption | motion | tiktok_publish | youtube_publish | image_edit | image_marks | script_split (of a
    # topic group: its input and answer are in `params`)
    kind: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16), default="queued")  # queued | running | done | failed | cancelled
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    retry_of_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"))
    # An image job for one scene ("Tạo ảnh AI" on its card); None: every scene without a photo or clip.
    scene_id: Mapped[int | None] = mapped_column(Integer)
    # The AI image provider of an image job ("cloudflare" | "gemini"), fixed when it is queued.
    image_provider: Mapped[str | None] = mapped_column(String(16))
    # An image_edit job ("Sửa ảnh"): its engine is in image_provider ("lama" | "cloudflare" | "gemini"), the boxes a
    # member drew as [x, y, width, height] fractions of the photo, and what they asked for in words.
    edit_boxes: Mapped[list | None] = mapped_column(JSONB)
    edit_prompt: Mapped[str | None] = mapped_column(Text)
    # The post an unpublish job takes down, or the TikTok post a tiktok_publish job sends.
    publication_id: Mapped[int | None] = mapped_column(Integer)
    # A slot_comments job ("Tạo bình luận ghim") belongs to a plan script; `params` says {"index": n} for one comment
    # only and {"overwrite": true} when a member asked for it by hand.
    plan_slot_id: Mapped[int | None] = mapped_column(ForeignKey("article_plan_slots.id", ondelete="CASCADE"))
    params: Mapped[dict | None] = mapped_column(JSONB)
    # A render or motion job handed to a member's render machine (render_nodes.py): "ready" once the VPS has packed
    # what it needs, "taken" while a machine renders it; None for a job the worker runs itself. The job stays
    # `running` meanwhile, so the video stays locked and the worker's restart and exit checks leave it alone.
    node_stage: Mapped[str | None] = mapped_column(String(8))
    node_id: Mapped[int | None] = mapped_column(ForeignKey("render_nodes.id", ondelete="SET NULL"))
    node_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # the machine's last word on it
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    error_detail: Mapped[str | None] = mapped_column(Text)
    claude_calls: Mapped[int] = mapped_column(Integer, default=0)
    image_calls: Mapped[int] = mapped_column(
        Integer, default=0
    )  # Gemini calls of an image job, counted like claude_calls
    # The LLM a script or clone job wrote with (llm.py's provider id and the model name); claude_calls counts its calls.
    llm_provider: Mapped[str | None] = mapped_column(String(32))
    llm_model: Mapped[str | None] = mapped_column(String(200))

    created_by: Mapped[User] = relationship()


class Fanpage(Base):
    """A Facebook Page connected on /fanpages. `token_encrypted` is the Page's own token (see fanpages.py)."""

    __tablename__ = "fanpages"

    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    token_encrypted: Mapped[str] = mapped_column(Text)
    token_tail: Mapped[str] = mapped_column(String(8))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # The worker's last check of the token (fanpages.check): when, what went wrong (None when it worked), when a member
    # asked for one with "Kiểm tra ngay", and the Page's followers it read.
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    check_error: Mapped[str | None] = mapped_column(Text)
    check_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    followers_count: Mapped[int | None] = mapped_column(Integer)
    # The Page's profile picture as Facebook links it (migration 0075), refreshed by every check; None until one.
    picture_url: Mapped[str | None] = mapped_column(Text)
    # What went wrong reading the Page's daily numbers at the last check (fanpages.read_insights), None when it worked.
    insights_error: Mapped[str | None] = mapped_column(Text)
    # The member whose Page it is: only they set its Shopee and TikTok accounts — the Shopee one whose links its
    # comments carry, the TikTok one its videos open with on their Đăng TikTok card.
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    shopee_account_id: Mapped[int | None] = mapped_column(ForeignKey("affiliate_accounts.id", ondelete="SET NULL"))
    # The TikTok account the Page's videos open with on their Đăng TikTok card (migration 0080).
    tiktok_account_id: Mapped[int | None] = mapped_column(ForeignKey("affiliate_accounts.id", ondelete="SET NULL"))
    # The one topic group the Page posts; its queue takes its owner's videos of that group (page_queue.py).
    knowledge_topic_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="SET NULL"))
    # "HH:MM" in Vietnam, when its queue posts; None: the group's posting times.
    post_times: Mapped[list | None] = mapped_column(JSONB)
    # The zone `post_times` are written in; None: Vietnam when the Page has its own times, else the group's zone.
    schedule_timezone: Mapped[str | None] = mapped_column(String(40))
    # Pacing of the comments the worker writes under its reels (post_comments.py, migration 0104): the earliest time the
    # next one may go, and how many went out on `comments_day` (Vietnam date).
    comments_next_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    comments_day: Mapped[date | None] = mapped_column(Date)
    comments_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # What the worker sends to TikTok when a video of the Page goes live on Facebook (migration 0084, jobs.queue_tiktok_posts):
    # "draft" into the owner's TikTok inbox, or "direct" (public).
    tiktok_auto_mode: Mapped[str] = mapped_column(String(16), default="draft", server_default="draft")
    # On: a video of the Page that goes live on Facebook at its slot is also posted to the linked Instagram account
    # (migration 0117, jobs.queue_instagram_auto_posts).
    instagram_auto: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # On: a video of the Page that goes live on Facebook at its slot is also uploaded (private) to the Page's
    # YouTube channel (migration 0118, jobs.queue_youtube_auto_posts).
    youtube_auto: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # The YouTube channel the Page's videos open with on their "Tải lên YouTube" (migration 0097): one its owner
    # connected (youtube_connections).
    youtube_channel_id: Mapped[int | None] = mapped_column(ForeignKey("channels.id", ondelete="SET NULL"))
    # "Đồng bộ bài ngoài app" (meta_sync.py, migration 0089): reels posted on the Page outside the app are imported
    # hourly; when that last worked, was tried, was asked for ("Đồng bộ ngay"), and what went wrong.
    sync_external_posts: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sync_tried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sync_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sync_error: Mapped[str | None] = mapped_column(Text)
    # The Instagram Business/Creator account linked to the Page, read at each check (migration 0111): where "Đăng bài" ›
    # Instagram posts, with the Page's own token (ig_publish.py). None when the Page has none.
    instagram_user_id: Mapped[str | None] = mapped_column(String(32))
    instagram_username: Mapped[str | None] = mapped_column(String(100))
    # Why the last check could not read the linked account (migration 0112), shown on "Quản lý kênh"; None when it read.
    instagram_error: Mapped[str | None] = mapped_column(Text)
    # Why the last check could not read the account's numbers (migration 0119, `instagram_manage_insights`); None when it
    # did. The account's followers as of that check, and its days in `instagram_insights`.
    instagram_insights_error: Mapped[str | None] = mapped_column(Text)
    instagram_followers_count: Mapped[int | None] = mapped_column(Integer)
    # The followers' gender, age and city as of the last check ({"gender": {"F": 72.0, ...}, "age": {...}, "city": {...}},
    # shares in percent), and why they could not be read (Instagram gives them only from 100 followers).
    instagram_audience: Mapped[dict | None] = mapped_column(JSONB)
    instagram_audience_error: Mapped[str | None] = mapped_column(Text)
    # "Bộ bình luận" settings (aff_sets.DEFAULTS names them and fills what is missing; migration 0113).
    aff_settings: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")

    updated_by: Mapped[User | None] = relationship(foreign_keys=[updated_by_id])
    owner: Mapped[User | None] = relationship(foreign_keys=[owner_id])


class Brand(Base):
    """A "Kênh": one brand with one logo, which is laid on the MP4 at render (brands.py). It groups one Facebook Page,
    one TikTok account and one YouTube channel, kept to filter where a video may be posted."""

    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    logo_path: Mapped[str | None] = mapped_column(String(255))  # the uploaded picture's storage key
    logo_badge_path: Mapped[str | None] = mapped_column(String(255))  # the round badge made from it
    logo_version: Mapped[str | None] = mapped_column(String(16))  # content hash: the badge's ?v= and what an MP4 shows
    fanpage_id: Mapped[int | None] = mapped_column(ForeignKey("fanpages.id", ondelete="SET NULL"), unique=True)
    tiktok_username: Mapped[str | None] = mapped_column(String(64))
    tiktok_account_id: Mapped[str | None] = mapped_column(String(64))
    youtube_channel_id: Mapped[str | None] = mapped_column(String(64))
    youtube_handle: Mapped[str | None] = mapped_column(String(64))
    logo_default_on: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # "Kiểu tiêu đề" of the Page's videos (title_motion.py): "classic" or "motion" is what a title built for the first time
    # shows; None: the motion title.
    title_style: Mapped[str | None] = mapped_column(String(8))
    # The logo on an article's photos (photo_logo.py): a white version for dark photos, used when the photo under
    # the logo is darker than `photo_logo_alt_threshold` (0–1, None: never); where it sits (PHOTO_LOGO_POSITIONS),
    # its width and its distance from the edges in % of the photo's width, and its opacity (0–1).
    logo_alt_path: Mapped[str | None] = mapped_column(String(255))
    logo_alt_version: Mapped[str | None] = mapped_column(String(16))
    photo_logo_position: Mapped[str] = mapped_column(String(16), default="bottom_right", server_default="bottom_right")
    photo_logo_size: Mapped[float] = mapped_column(Float, default=12, server_default="12")
    photo_logo_margin: Mapped[float] = mapped_column(Float, default=3, server_default="3")
    photo_logo_opacity: Mapped[float] = mapped_column(Float, default=1, server_default="1")
    photo_logo_alt_threshold: Mapped[float | None] = mapped_column(Float)
    # Its shape (PHOTO_LOGO_SHAPES: a round or rounded badge with a ring, or "none": the logo as uploaded), the ring on
    # or off and its colour, and a soft shadow under it.
    photo_logo_shape: Mapped[str] = mapped_column(String(8), default="circle", server_default="circle")
    photo_logo_border: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    photo_logo_border_color: Mapped[str] = mapped_column(String(7), default="#FFFFFF", server_default="#FFFFFF")
    photo_logo_shadow: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    fanpage: Mapped[Fanpage | None] = relationship()
    owner: Mapped[User] = relationship(foreign_keys=[owner_id])


class PageQueueItem(Base):
    """A rendered video waiting in a Page's queue: the worker gives the first one the Page's next free posting time and
    schedules it on Facebook (page_queue.py). The row goes once the post is made; one it could not post keeps why."""

    __tablename__ = "page_queue_items"
    __table_args__ = (
        Index("uq_page_queue_items_video_id", "video_id", unique=True),
        Index("ix_page_queue_items_fanpage_id_position", "fanpage_id", "position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    fanpage_id: Mapped[int] = mapped_column(ForeignKey("fanpages.id", ondelete="CASCADE"))
    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    auto_comment: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    added_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    tried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)

    fanpage: Mapped[Fanpage] = relationship()
    video: Mapped[Video] = relationship()
    added_by: Mapped[User] = relationship()


class FanpageFollowers(Base):
    """A Page's followers on one day (Vietnam time), the last number read that day, for the gain of a week."""

    __tablename__ = "fanpage_followers"
    __table_args__ = (Index("uq_fanpage_followers_fanpage_id_day", "fanpage_id", "day", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    fanpage_id: Mapped[int] = mapped_column(ForeignKey("fanpages.id", ondelete="CASCADE"))
    day: Mapped[date] = mapped_column(Date)
    followers: Mapped[int] = mapped_column(Integer)


class FanpageInsights(Base):
    """A Page's numbers for one day (Vietnam time) from Page Insights, read by the worker's check: views of its content,
    the people reached and the engagements on its posts; None when Facebook gave no number."""

    __tablename__ = "fanpage_insights"
    __table_args__ = (Index("uq_fanpage_insights_fanpage_id_day", "fanpage_id", "day", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    fanpage_id: Mapped[int] = mapped_column(ForeignKey("fanpages.id", ondelete="CASCADE"))
    day: Mapped[date] = mapped_column(Date)
    views: Mapped[int | None] = mapped_column(Integer)
    reach: Mapped[int | None] = mapped_column(Integer)
    engagements: Mapped[int | None] = mapped_column(Integer)


class InstagramInsights(Base):
    """A Page's Instagram numbers for one day (Vietnam time), read by the worker's check: views of its content, the
    accounts reached, the interactions (likes, comments, shares, saves) and the follows that day; None when Instagram
    gave no number."""

    __tablename__ = "instagram_insights"
    __table_args__ = (Index("uq_instagram_insights_fanpage_id_day", "fanpage_id", "day", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    fanpage_id: Mapped[int] = mapped_column(ForeignKey("fanpages.id", ondelete="CASCADE"))
    day: Mapped[date] = mapped_column(Date)
    views: Mapped[int | None] = mapped_column(Integer)
    reach: Mapped[int | None] = mapped_column(Integer)
    interactions: Mapped[int | None] = mapped_column(Integer)
    follows: Mapped[int | None] = mapped_column(Integer)


class LlmProvider(Base):
    """A provider's settings from /settings/ai; the list of providers is fixed in llm.py. The key is encrypted
    like a Fanpage token (see crypto.py) and empty fields fall back to the provider's defaults."""

    __tablename__ = "llm_providers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    base_url: Mapped[str] = mapped_column(String(500), default="")
    model: Mapped[str] = mapped_column(String(200), default="")
    key_encrypted: Mapped[str | None] = mapped_column(Text)
    key_tail: Mapped[str | None] = mapped_column(String(8))
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    updated_by: Mapped[User | None] = relationship()


class UserVideoDefaults(Base):
    """A member's own "Thiết lập mặc định": every setting their new videos start with, the team's (AppSetting
    "video_defaults") copied when they first saved their own and changed since. No row: the team's apply."""

    __tablename__ = "user_video_defaults"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    value: Mapped[dict] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class VideoEvent(Base):
    """One step of a video's review (review.py), or a YouTube claim noted by hand (youtube_claims.py): who did what,
    from which channel, and when."""

    __tablename__ = "video_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    # approved | rejected | restored | review_requested | publish_skipped | youtube_claim | youtube_claim_cleared
    type: Mapped[str] = mapped_column(String(24))
    from_status: Mapped[str | None] = mapped_column(String(16))
    to_status: Mapped[str | None] = mapped_column(String(16))
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    channel: Mapped[str] = mapped_column(
        String(16), default="web", server_default="web"
    )  # web | muse_chat | auto | telegram | system
    payload: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TelegramNotice(Base):
    """One private Telegram message to a member (telegram.py): written when something of theirs needs them, sent by the
    worker. The key is unique per member, so the same thing is never told twice (`review:<event>`, `job:<id>`, ...)."""

    __tablename__ = "telegram_notices"
    __table_args__ = (
        UniqueConstraint("user_id", "key"),
        Index("ix_telegram_notices_unsent", "id", postgresql_where=text("sent_at IS NULL")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(16))  # review | failed | connection | reminder (telegram.KINDS)
    text: Mapped[str] = mapped_column(Text)  # Telegram HTML
    # A video waiting for review: its MP4 goes with the message, and the Duyệt / Bỏ buttons.
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    link: Mapped[str | None] = mapped_column(Text)  # the app's page about it, a path like /videos/12
    tries: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AutoApproval(Base):
    """What "Tự duyệt" did with a video after its render: scheduled it ("approved") or left it for its maker ("held",
    with why). Muse reads these (MCP "Xem kết quả tự duyệt") and tells the member on WhatsApp."""

    __tablename__ = "auto_approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    outcome: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str] = mapped_column(Text, default="", server_default="")
    fanpage_name: Mapped[str] = mapped_column(String(200), default="", server_default="")
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserLastChoices(Base):
    """What a member last picked where a form asks for a Page or a topic group (brief part B3): the forms start on it,
    each member on their own. A removed Page or group leaves the choice empty."""

    __tablename__ = "user_last_choices"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    fanpage_id: Mapped[int | None] = mapped_column(ForeignKey("fanpages.id", ondelete="SET NULL"))
    knowledge_topic_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AppSetting(Base):
    """A team-wide setting from the Cài đặt pages, by key (e.g. "llm_provider")."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[object] = mapped_column(JSONB)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ApiKey(Base):
    """A backup narration key of the team (source_keys.py), under the main key on the settings pages and tried in
    `position` order after it once it fails. `service`: elevenlabs, gemini or vieneu. The key is stored encrypted
    (crypto) and never sent back; `tail` keeps its last characters for the pages and the logs. `error`/`error_at`:
    why and when a narration last could not use it (wrong key, quota spent), shown on its row until it reads again."""

    __tablename__ = "api_keys"
    __table_args__ = (Index("ix_api_keys_service_position", "service", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    service: Mapped[str] = mapped_column(String(20))
    label: Mapped[str] = mapped_column(String(40))
    key_encrypted: Mapped[str] = mapped_column(Text)
    tail: Mapped[str] = mapped_column(String(8))
    position: Mapped[int] = mapped_column(Integer)
    error: Mapped[str | None] = mapped_column(Text)
    error_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AiServiceCall(Base):
    """One request the app sent to Gemini or Cloudflare Workers AI (service_usage.py), for the calls-today count on
    Cài đặt › AI và nguồn tư liệu. `kind`: image, edit or voice. Rows older than a few weeks are removed as new ones come."""

    __tablename__ = "ai_service_calls"
    __table_args__ = (Index("ix_ai_service_calls_service_created_at", "service", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    service: Mapped[str] = mapped_column(String(20))
    kind: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Publication(Base):
    """One post of a video, or of an article ("Bài viết"), to a platform; posted again, it has one row per post, kept
    after it is cancelled or deleted. The publish job reads what to do from the one pending row. Code that lists every
    post and reads its video must keep to `video_id IS NOT NULL` (articles.py has the articles' side)."""

    __tablename__ = "publications"
    __table_args__ = (
        Index(
            "uq_publications_pending", "video_id", "platform", unique=True, postgresql_where=text("status = 'pending'")
        ),
        Index(
            "uq_publications_pending_article",
            "article_id",
            "platform",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_publications_article_id", "article_id"),
        # Neither for a reel imported from the Page (meta_suite) or a "Video ngoài" recorded by link (migration 0089).
        CheckConstraint(
            "(video_id IS NULL OR article_id IS NULL) "
            "AND (video_id IS NOT NULL OR article_id IS NOT NULL OR source IN ('meta_suite', 'manual_link'))",
            name="one_target",
        ),
        Index(
            "uq_publications_platform_external_id",
            "platform",
            "external_id",
            unique=True,
            postgresql_where=text("external_id IS NOT NULL"),
        ),
        Index(
            "uq_publications_pending_link",
            "video_id",
            "platform",
            unique=True,
            postgresql_where=text("status = 'pending_link'"),
        ),
        Index("ix_publications_retry_at", "retry_at", postgresql_where=text("retry_at IS NOT NULL")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"))
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"))
    # An article's text as sent (caption, product line, hashtags), so a retry after a lost answer finds that very post.
    post_text: Mapped[str | None] = mapped_column(Text)
    platform: Mapped[str] = mapped_column(String(16))  # facebook
    fanpage_id: Mapped[int | None] = mapped_column(ForeignKey("fanpages.id"))
    # pending | scheduled | published | cancelled (never went live) | deleted (taken off the platform after going live)
    # | private (a YouTube upload waiting for its member to make it public in YouTube Studio; `scheduled_at` is the
    # time they planned, only a reminder) | pending_link
    status: Mapped[str] = mapped_column(String(16), default="pending")
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The Page's slot this post was given by its queue ("HH:MM" in `slot_timezone`, migration 0135); null for a post
    # scheduled by hand. A post whose moment is no longer one of the Page's slots is "Ngoài khung".
    slot_local: Mapped[str | None] = mapped_column(String(5))
    slot_timezone: Mapped[str | None] = mapped_column(String(40))
    # The platform's id, saved before the upload, so "Thử lại" continues this reel instead of posting a second one.
    remote_id: Mapped[str | None] = mapped_column(String(64))
    remote_mp4_key: Mapped[str | None] = mapped_column(String(200))  # the MP4 sent as `remote_id`
    # Set before Facebook is asked to publish `remote_id`: from then on it may go live even if the answer was lost.
    finish_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # An article's post that failed for a passing reason is tried again by itself (article_posts.plan_retry): how many
    # tries were planned since a member last pressed "Đăng" or "Thử lại", and when the next is queued (None: none).
    auto_retries: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # when it was cancelled or deleted
    # None when the reel was found gone or stopped on Facebook by a check, not taken down from the app.
    closed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    # When a check last read the reel on Facebook, or was queued to: one automatic check per scheduled time.
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The worker's last reading of the reel's numbers (metrics.py), and what went wrong with it; None once one works.
    metrics_tried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metrics_error: Mapped[str | None] = mapped_column(Text)
    # "Cập nhật view": the worker reads the numbers in its next round, even for a post past the days it follows.
    metrics_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The affiliate comment the worker writes under the reel once it is live (post_comments.py). Only posts made with
    # "Tự bình luận" on get one by themselves; `comment_id` is Facebook's, so the comment is edited, never posted twice.
    auto_comment: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    comment_id: Mapped[str | None] = mapped_column(String(64))
    comment_text: Mapped[str | None] = mapped_column(Text)  # what was sent last
    # The video's "Bình luận thêm" written under it: Facebook's ids and the texts sent, by place, so each is edited.
    extra_comment_ids: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    extra_comment_texts: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    # The affiliate set comments written after them (aff_sets.py): the sets chosen, kept from the first one written so
    # the choice never changes under a live reel, and Facebook's ids and the texts sent, by place.
    aff_set_ids: Mapped[list | None] = mapped_column(JSONB)
    aff_comment_ids: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    aff_comment_texts: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    # How many times in a row the worker retried a failed set comment by itself (post_comments.AFF_RETRIES; 0114).
    aff_retries: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    comment_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # set before asking Facebook
    commented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # Facebook took it
    comment_error: Mapped[str | None] = mapped_column(Text)
    comment_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # "Bình luận ngay"
    # When the worker last read the visitors' comments under the reel (comments_inbox.py), and what went wrong then.
    comments_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    comments_error: Mapped[str | None] = mapped_column(Text)
    # The Page's own comments under the reel at that reading: "link" (one holds a Shopee link), "no_link" or "none";
    # NULL until read. Covers links pasted by hand on Facebook (post_comments.link_state).
    own_comment: Mapped[str | None] = mapped_column(String(10))
    # Where each scene starts and ends in the MP4 sent as `remote_id` ({label, start, end} in seconds), taken when it
    # was uploaded, so the retention curve is read against the scenes that were posted, not later edits.
    scene_marks: Mapped[list | None] = mapped_column(JSONB)
    # A TikTok post, made by hand in TikTok's app and recorded with its link, or sent through TikTok's API (`remote_id`
    # is then TikTok's publish_id): the member's TikTok account and the link, which a member adds once it is posted.
    affiliate_account_id: Mapped[int | None] = mapped_column(ForeignKey("affiliate_accounts.id", ondelete="SET NULL"))
    post_url: Mapped[str | None] = mapped_column(Text)
    # A TikTok post sent through the API: "draft" (to the member's TikTok inbox) or "direct"; None for any other post.
    publish_mode: Mapped[str | None] = mapped_column(String(16))
    # A direct post's privacy level, as TikTok names it (SELF_ONLY...); None for a draft and any other post.
    privacy_level: Mapped[str | None] = mapped_column(String(32))
    # Where the post came from: "app_api" (sent by the app), "manual_link" (posted by hand, recorded with its link)
    # or "meta_suite" (found on the Page, later). Shown as the label beside its numbers on "Bài đăng".
    source: Mapped[str] = mapped_column(String(16), default="app_api", server_default="app_api")
    # The platform's id of the post (Facebook video id, TikTok video id, YouTube id), unique per platform, so the
    # same link is never recorded twice (post_links.py). None for a post not on the platform yet.
    external_id: Mapped[str | None] = mapped_column(String(64))
    # The YouTube channel a YouTube post is on (TikTok posts have `affiliate_account_id`, Facebook `fanpage_id`).
    channel_id: Mapped[int | None] = mapped_column(ForeignKey("channels.id", ondelete="SET NULL"))
    # A YouTube upload's resumable session (youtube_publish.py), saved before the file is sent so a retry asks YouTube
    # about that very upload instead of making a second video; None once it is done, and for every other post.
    upload_url: Mapped[str | None] = mapped_column(Text)
    # "Tải MP4" for TikTok or YouTube on "Bài đăng": the post waits for its link (status `pending_link`) since then.
    mp4_downloaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Whether `published_at` was read from the platform ("api") or typed or defaulted by the member ("user").
    published_at_source: Mapped[str | None] = mapped_column(String(8))
    # When the worker reads the post's numbers next (metrics.next_reading, migration 0088); None before its first
    # reading (it is then due as soon as it is live) and once it is no longer followed.
    next_snapshot_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The views at each mark, set once (metrics.settle_marks); `marks_estimated` names those taken between readings.
    views_1h: Mapped[int | None] = mapped_column(BigInteger)
    views_24h: Mapped[int | None] = mapped_column(BigInteger)
    views_48h: Mapped[int | None] = mapped_column(BigInteger)
    views_7d: Mapped[int | None] = mapped_column(BigInteger)
    views_30d: Mapped[int | None] = mapped_column(BigInteger)
    marks_estimated: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    # The first reading that found a YouTube post missing; a second an hour later marks it removed.
    gone_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Which video the post is (migration 0089): "confirmed" (its video_id, or an article's post), "suggested" and
    # "unmatched" (an imported reel waiting on "Chưa khớp"), "external" ("Video ngoài": followed without a video),
    # "ignored" (hidden and no longer read). The best guess and its score (post_links.match_video).
    match_status: Mapped[str] = mapped_column(String(16), default="confirmed", server_default="confirmed")
    match_score: Mapped[float | None] = mapped_column(Float)
    suggested_video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    # What the platform says of a post the app did not send: its caption, length and cover.
    caption: Mapped[str | None] = mapped_column(Text)
    duration_sec: Mapped[float | None] = mapped_column(Float)
    thumbnail_url: Mapped[str | None] = mapped_column(Text)

    fanpage: Mapped[Fanpage | None] = relationship()
    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id])
    closed_by: Mapped[User | None] = relationship(foreign_keys=[closed_by_id])
    affiliate_account: Mapped["AffiliateAccount | None"] = relationship()
    channel: Mapped["Channel | None"] = relationship()
    metrics: Mapped[list["PostMetrics"]] = relationship(lazy="selectin", passive_deletes=True)


class Channel(Base):
    """A YouTube channel the team posts Shorts to, added on "Quản lý kênh" from its link. TikTok accounts are
    `affiliate_accounts` and Facebook Pages `fanpages`; this holds what neither has."""

    __tablename__ = "channels"
    __table_args__ = (Index("uq_channels_platform_handle", "platform", text("lower(handle)"), unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    platform: Mapped[str] = mapped_column(String(16))  # youtube
    handle: Mapped[str] = mapped_column(String(100))  # "@anngonsongkhoe", or the channel id "UC…" when it has none
    external_id: Mapped[str | None] = mapped_column(String(64))  # YouTube's channel id, when known
    name: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(Text)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    created_by: Mapped[User] = relationship()


class PostMetricSnapshot(Base):
    """One reading of a post's numbers, kept as a time series: the board's marks and trend are read from these.
    `raw` says where it came from."""

    __tablename__ = "post_metric_snapshots"
    __table_args__ = (Index("ix_post_metric_snapshots_publication_captured", "publication_id", "captured_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    publication_id: Mapped[int] = mapped_column(ForeignKey("publications.id", ondelete="CASCADE"))
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    hours_since_publish: Mapped[float | None] = mapped_column(Numeric(8, 2, asdecimal=False))
    views: Mapped[int | None] = mapped_column(BigInteger)
    likes: Mapped[int | None] = mapped_column(BigInteger)
    comments: Mapped[int | None] = mapped_column(BigInteger)
    shares: Mapped[int | None] = mapped_column(BigInteger)
    raw: Mapped[dict | None] = mapped_column(JSONB)


class PostMetrics(Base):
    """A post's numbers on Facebook: `latest`, rewritten by every reading, and `48h`, the first reading at least 48 hours
    after the post went live, kept as it is so posts are compared at the same age (docs/decisions.md). A number is None
    when Facebook does not give it."""

    __tablename__ = "post_metrics"
    __table_args__ = (Index("uq_post_metrics_publication_id_window", "publication_id", "window", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    publication_id: Mapped[int] = mapped_column(ForeignKey("publications.id", ondelete="CASCADE"))
    window: Mapped[str] = mapped_column(String(8))  # latest | 48h
    views: Mapped[int | None] = mapped_column(Integer)
    shares: Mapped[int | None] = mapped_column(Integer)
    comments: Mapped[int | None] = mapped_column(Integer)
    reactions: Mapped[int | None] = mapped_column(Integer)
    plays: Mapped[int | None] = mapped_column(BigInteger)  # plays without replays
    replays: Mapped[int | None] = mapped_column(BigInteger)
    reach: Mapped[int | None] = mapped_column(BigInteger)  # people who saw the reel, estimated by Facebook
    avg_watch_ms: Mapped[int | None] = mapped_column(BigInteger)  # per play, replays included
    view_time_ms: Mapped[int | None] = mapped_column(BigInteger)  # all plays together
    followers: Mapped[int | None] = mapped_column(BigInteger)  # follows the reel brought the Page
    # Share of plays still watching at each evenly spaced point of the reel, from 1.0 at the start.
    retention: Mapped[list | None] = mapped_column(JSONB)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PageComment(Base):
    """A visitor's comment under a reel or article the app posted, read by the worker (comments_inbox.py). The app's
    reply to it (comment_replies.py) is `reply_id`, `reply_text`, `reply_sent_at`, `replied_by` and `handled_by_id`; a
    reading never writes them. `reply_requested_at` and the hide columns are from the "Bình luận" page, gone on
    2026-11-10."""

    __tablename__ = "page_comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    publication_id: Mapped[int] = mapped_column(ForeignKey("publications.id", ondelete="CASCADE"), index=True)
    remote_id: Mapped[str] = mapped_column(String(80), unique=True)  # Facebook's comment id
    author_name: Mapped[str] = mapped_column(String(200), default="")
    message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # The Page already answered it on Facebook (found by the worker), or through the app (`reply_id`).
    answered: Mapped[bool] = mapped_column(Boolean, default=False)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    # Closed, no answer needed: Facebook no longer has the comment (or "Bỏ qua" on the old page).
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reply_text: Mapped[str | None] = mapped_column(Text)
    reply_id: Mapped[str | None] = mapped_column(String(80))
    reply_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reply_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hide_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hide_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)  # why the latest reply failed
    handled_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    replied_by: Mapped[str | None] = mapped_column(String(120))  # what sent the reply, such as "Claude (MCP)"

    handled_by: Mapped[User | None] = relationship()
    publication: Mapped[Publication] = relationship()


class CommentReplyLog(Base):
    """One call to reply to a visitor's comment, refused ones too (comment_replies.py); the limits are counted from it.
    `comment_id` is what the caller asked for, so it may name no comment."""

    __tablename__ = "comment_reply_log"
    __table_args__ = (Index("ix_comment_reply_log_fanpage_id_created_at", "fanpage_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    comment_id: Mapped[int] = mapped_column(Integer, index=True)
    fanpage_id: Mapped[int | None] = mapped_column(ForeignKey("fanpages.id", ondelete="SET NULL"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    app: Mapped[str] = mapped_column(String(80), default="")  # the assistant of the connection, such as "Claude"
    message: Mapped[str] = mapped_column(Text, default="")
    code: Mapped[str] = mapped_column(String(40), default="")  # "ok", "sending", or why not
    attempted: Mapped[bool] = mapped_column(Boolean, default=False)  # the call went on to ask Facebook
    facebook_code: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


ARTICLE_KINDS = ("kien_thuc", "meo", "cau_hoi", "canh_bao", "tra_loi_binh_luan", "checklist", "san_pham")
# Where an article's photo came from (article_images.source).
ARTICLE_IMAGE_SOURCES = ("upload", "link", "stock", "library", "ai", "text_card", "composite")
ARTICLE_IMAGE_ASPECTS = ("1:1", "4:5", "1.91:1")
PHOTO_LOGO_SHAPES = ("circle", "rounded", "none")
PHOTO_LOGO_POSITIONS = (
    "top_left",
    "top_center",
    "top_right",
    "middle_left",
    "center",
    "middle_right",
    "bottom_left",
    "bottom_center",
    "bottom_right",
)


class Article(Base):
    """A photo or text post for a Page ("Bài viết", articles.py): a cheap test of a topic before a reel is made.
    Named "article" in code because "post" already means a `publications` row. Its posting status will come from its
    publications, as a video's does; until then it is a draft. Its photos are `article_images` (1–10, in order);
    without one it is a text-only post."""

    __tablename__ = "articles"
    __table_args__ = (
        CheckConstraint(f"kind IN {ARTICLE_KINDS}", name="kind"),
        Index("ix_articles_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_topic_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="SET NULL"))
    kind: Mapped[str] = mapped_column(String(32))  # one of ARTICLE_KINDS
    topic: Mapped[str] = mapped_column(Text, default="", server_default="")  # what it is about ("Chủ đề")
    caption: Mapped[str] = mapped_column(Text, default="", server_default="")
    hashtags: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    # "Từ khóa tìm ảnh" (the stock search's words), the AI photo's prompt ("Nâng cao: Prompt ảnh AI") and the shape
    # an AI photo is made in, one of ARTICLE_IMAGE_ASPECTS.
    image_query: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_aspect: Mapped[str] = mapped_column(String(8), default="4:5", server_default="4:5")
    # The comment the worker writes under the post opens with this, then the products' links (as a video's).
    pinned_comment: Mapped[str] = mapped_column(Text, default="", server_default="")
    # "Đăng kèm bình luận": the plan script's pinned comments are written under the post once it is live.
    post_comments_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # Product ideas to search Shopee for ("Tìm sản phẩm"), and that search, as on a video (affiliate_rounds.suggest).
    affiliates: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    suggest_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suggest_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    suggested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suggest_error: Mapped[str | None] = mapped_column(Text)
    # The visitor's comment a "tra_loi_binh_luan" article answers.
    source_comment_id: Mapped[int | None] = mapped_column(ForeignKey("page_comments.id", ondelete="SET NULL"))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id])
    source_comment: Mapped[PageComment | None] = relationship()


class ArticleImage(Base):
    """One photo of an article, in `position` order (0 first). The stored file is the photo as chosen; the Page's logo
    is laid on a copy when the article is posted, for the Page posted to, so the original never changes
    (photo_logo.py)."""

    __tablename__ = "article_images"
    __table_args__ = (Index("ix_article_images_article", "article_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    image_key: Mapped[str] = mapped_column(String(200))
    source: Mapped[str] = mapped_column(String(16))  # one of ARTICLE_IMAGE_SOURCES
    # What the photo came from, for a copyright claim: the link or stock photo's address, "ai:<model>", a library
    # item's link; None for an upload or a text card.
    source_ref: Mapped[str | None] = mapped_column(Text)
    credit: Mapped[str | None] = mapped_column(Text)  # the line a stock licence asks for (Wikimedia CC BY...)
    logo_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    logo_position: Mapped[str | None] = mapped_column(String(16))  # one of PHOTO_LOGO_POSITIONS; None: the brand's
    # A "composite" photo only: what it was made from, to open it again (article_composite.py): the lines, tag, preset,
    # mode and focus, and `source_key`, a copy of the dish photo that goes with the row.
    opts: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ArticlePlan(Base):
    """A Page's 30-day plan of article scripts ("Kế hoạch 30 ngày" on Bài viết, article_plans.py): one per Page.
    Day 1 is `start_date` (Vietnam time); each day has `per_day` slots posted at `post_times`. The topic groups, the
    mix of kinds and the voice are what "Tạo bằng AI" writes from."""

    __tablename__ = "article_plans"
    __table_args__ = (CheckConstraint("per_day BETWEEN 1 AND 10", name="per_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    fanpage_id: Mapped[int] = mapped_column(ForeignKey("fanpages.id", ondelete="CASCADE"), unique=True)
    start_date: Mapped[date | None] = mapped_column(Date)
    per_day: Mapped[int] = mapped_column(Integer, default=3, server_default="3")
    post_times: Mapped[list] = mapped_column(
        JSONB, default=lambda: ["07:00", "11:30", "20:00"], server_default=text('\'["07:00", "11:30", "20:00"]\'')
    )
    topic_group_ids: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    kind_mix: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'::jsonb"))  # kind -> %
    tone: Mapped[str] = mapped_column(Text, default="", server_default="")
    # Who the Page's comments are written for ("35–55 tuổi"), read by "Tạo bình luận ghim" (slot_comments.py).
    audience: Mapped[str] = mapped_column(String(200), default="", server_default="")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    fanpage: Mapped[Fanpage] = relationship()


ARTICLE_SLOT_SOURCES = ("ai", "import", "manual")


class ArticlePlanSlot(Base):
    """One article script of a plan, on a day and slot, or in the plan's Backlog when both are None. "Đã dùng" while
    an article made from it exists (`article_id`; deleting the article frees it again); `skipped` is "Bỏ qua"."""

    __tablename__ = "article_plan_slots"
    __table_args__ = (
        CheckConstraint("(day IS NULL) = (slot IS NULL)", name="day_and_slot"),
        CheckConstraint("day IS NULL OR day BETWEEN 1 AND 30", name="day"),
        CheckConstraint("slot IS NULL OR slot BETWEEN 1 AND 10", name="slot"),
        Index(
            "uq_article_plan_slots_cell",
            "plan_id",
            "day",
            "slot",
            unique=True,
            postgresql_where=text("day IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("article_plans.id", ondelete="CASCADE"), index=True)
    day: Mapped[int | None] = mapped_column(Integer)
    slot: Mapped[int | None] = mapped_column(Integer)
    hook: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    cta: Mapped[str] = mapped_column(Text, default="", server_default="")
    hashtags: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    image_brief: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_urls: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    kind: Mapped[str | None] = mapped_column(String(32))  # one of ARTICLE_KINDS
    knowledge_topic_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="SET NULL"))
    keywords: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    source: Mapped[str] = mapped_column(String(8), default="manual", server_default="manual")
    # "Bình luận ghim" (slot_comments.py): up to 5 comments of {"type", "text"}, in the order they are posted under
    # the article; `pin_index` is the one to pin. `comments_edited` is set when a member changes them by hand, so a
    # bulk "Tạo bình luận ghim" leaves them alone.
    pinned_comments: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    pin_index: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    comments_source: Mapped[str | None] = mapped_column(String(8))  # one of ARTICLE_SLOT_SOURCES
    comments_edited: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    comments_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    skipped: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id", ondelete="SET NULL"), unique=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


POST_COMMENT_STATUSES = ("pending", "posted", "pinned", "need_manual_pin", "failed", "skipped")


class PostComment(Base):
    """One of the pinned comments written under a posted article (slot_comments.py). Made once the post is live, as a
    copy of the plan script's comments at that moment, so editing the script later never changes what was posted."""

    __tablename__ = "post_comments"
    __table_args__ = (
        CheckConstraint(f"status IN {POST_COMMENT_STATUSES}", name="status"),
        Index("ix_post_comments_publication", "publication_id", "order"),
        Index("ix_post_comments_status_due", "status", "due_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    publication_id: Mapped[int] = mapped_column(ForeignKey("publications.id", ondelete="CASCADE"))
    script_id: Mapped[int | None] = mapped_column(ForeignKey("article_plan_slots.id", ondelete="SET NULL"))
    order: Mapped[int] = mapped_column(Integer)  # 0–4, the place in the script
    text: Mapped[str] = mapped_column(Text)
    type: Mapped[str | None] = mapped_column(String(16))
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    fb_comment_id: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(16), default="pending", server_default="pending")
    error: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # None: waits for the comment before it
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MediaItem(Base):
    """A photo or clip in the team's "Kho tư liệu" (routes_media.py): uploaded, a whole folder at a time, or downloaded
    from a pasted link (a photo from Google Ảnh, a TikTok video). Using it in a scene copies the file, like "Đã dùng
    trong nhóm", so deleting it never changes a video."""

    __tablename__ = "media_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(8))  # photo | clip
    storage_key: Mapped[str] = mapped_column(String(200))
    name: Mapped[str] = mapped_column(String(200))
    # The folder it was dragged in with ("noi-chien-5L/canh-quay"), or one a member typed; "" for none.
    folder: Mapped[str] = mapped_column(String(200), default="", server_default="", index=True)
    source_url: Mapped[str | None] = mapped_column(Text)  # the link it came from, kept for a copyright claim
    seconds: Mapped[float | None] = mapped_column(Float)  # a clip's length
    # What it shows, for looking it up (media_tags.py, migration 0077): lowercase, no accents, "-" between words.
    tags: Mapped[list] = mapped_column(JSONB, default=list, server_default=text("'[]'::jsonb"))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    created_by: Mapped[User] = relationship()


class MusicTrack(Base):
    """A track in the team library. Choosing it for a video copies the file into the video's folder, so editing
    or deleting the track never changes a video."""

    __tablename__ = "music_tracks"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    topics: Mapped[list] = mapped_column(
        JSONB, default=list
    )  # names of Kho kiến thức groups, or "chung" (music_topics.py)
    mood: Mapped[str] = mapped_column(String(40))  # a value from music.MOODS
    license_note: Mapped[str] = mapped_column(Text, default="")
    # "Đã bị claim trên YouTube" (migration 0136, docs/decisions/2026-11-26-youtube-claimed-music.md): YouTube's Content
    # ID claimed a video that used it, so no video takes it any more (music_claims.py); copies already in videos stay.
    claimed_on_youtube: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    claimed_note: Mapped[str] = mapped_column(Text, default="", server_default="")  # which video, who claimed, when
    storage_key: Mapped[str] = mapped_column(String(200))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    created_by: Mapped[User] = relationship()


class AffiliateAccount(Base):
    """A member's own account on an affiliate platform: Shopee (with the Open API's App ID and Secret, which only ever
    go in) or TikTok (the TikTok account itself, whose cart is TikTok Shop's). Only its owner sees or changes it."""

    __tablename__ = "affiliate_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    platform: Mapped[str] = mapped_column(String(16))  # shopee | tiktok
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    app_id: Mapped[str | None] = mapped_column(String(64))
    secret_encrypted: Mapped[str | None] = mapped_column(Text)
    secret_tail: Mapped[str | None] = mapped_column(String(8))
    profile_url: Mapped[str | None] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # The worker's last reading of the account's orders (affiliate_rounds.py), and what went wrong then.
    report_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    report_error: Mapped[str | None] = mapped_column(Text)


class TikTokConnection(Base):
    """A member's TikTok account connected through TikTok's Login Kit (tiktok_connections.py), on their TikTok
    AffiliateAccount. Both tokens are encrypted like a Fanpage token (crypto.py) and never leave the server; TikTok
    gives a new refresh token with every refresh, so both are saved over the old ones each time."""

    __tablename__ = "tiktok_connections"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    affiliate_account_id: Mapped[int] = mapped_column(
        ForeignKey("affiliate_accounts.id", ondelete="CASCADE"), unique=True
    )
    open_id: Mapped[str] = mapped_column(String(100), unique=True)  # TikTok's id of the account, for this app
    username: Mapped[str] = mapped_column(String(100))
    display_name: Mapped[str] = mapped_column(String(200))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    access_token_encrypted: Mapped[str] = mapped_column(Text)
    refresh_token_encrypted: Mapped[str] = mapped_column(Text)
    access_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    refresh_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    scopes: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # What went wrong refreshing the tokens (TikTok revoked them...): the member has to connect again.
    last_error: Mapped[str | None] = mapped_column(Text)


class YouTubeConnection(Base):
    """A member's YouTube channel connected through Google's OAuth (youtube_connections.py), on its `channels` row.
    Both tokens are encrypted like a Fanpage token (crypto.py) and never leave the server. Videos go up private only
    (docs/decisions/2026-11-17-youtube-private-upload.md)."""

    __tablename__ = "youtube_connections"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"), unique=True)
    google_channel_id: Mapped[str] = mapped_column(String(64), unique=True)  # YouTube's id of the channel, "UC…"
    title: Mapped[str] = mapped_column(String(200))
    access_token_encrypted: Mapped[str] = mapped_column(Text)
    refresh_token_encrypted: Mapped[str] = mapped_column(Text)
    access_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    scopes: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # What went wrong refreshing the tokens (revoked on Google, or ended): the member has to connect again.
    last_error: Mapped[str | None] = mapped_column(Text)


class YouTubeOAuthState(Base):
    """A "Kết nối YouTube" on its way through Google's consent page: the hash of its `state`, the member who started
    it, and when it lapses. Used once."""

    __tablename__ = "youtube_oauth_states"

    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class TikTokOAuthState(Base):
    """A "Kết nối TikTok" on its way through TikTok's authorize page: the hash of its `state`, the member who started
    it, and when it lapses. Used once."""

    __tablename__ = "tiktok_oauth_states"

    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class AffiliateProduct(Base):
    """A product the team may promote, on Shopee or TikTok Shop: typed in by a member or found through Shopee's API
    (`shopee_item_id`). Rows start as drafts; only a member's approval makes one usable, and changing an approved row
    undoes that."""

    __tablename__ = "affiliate_products"

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_topic_id: Mapped[int] = mapped_column(ForeignKey("knowledge_topics.id"))
    name: Mapped[str] = mapped_column(String(300))
    platform: Mapped[str] = mapped_column(String(16), default="shopee", server_default="shopee")  # | tiktok_shop
    # The affiliate link a member pasted. Products found through the API have none: each Page gets its own link.
    url: Mapped[str | None] = mapped_column(Text)
    page_url: Mapped[str | None] = mapped_column(Text)  # the product's own page, from the API
    image_url: Mapped[str | None] = mapped_column(Text)  # where the picture comes from
    # The app's own copy of it (product_images.py, migration 0149): its key, the link it was taken from, and the tries
    # at a link not fetched yet.
    image_key: Mapped[str | None] = mapped_column(String(100))
    image_from: Mapped[str | None] = mapped_column(Text)
    image_tried_url: Mapped[str | None] = mapped_column(Text)
    image_tries: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    image_tried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    image_error: Mapped[str | None] = mapped_column(Text)
    image_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    shopee_item_id: Mapped[int | None] = mapped_column(BigInteger)
    commission_end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    offer_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # the daily check, last done
    # A pasted link or an imported row waits for the worker to read the product from Shopee (affiliate_rounds.lookup).
    lookup_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lookup_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    lookup_error: Mapped[str | None] = mapped_column(Text)
    shop_name: Mapped[str] = mapped_column(String(200))
    shop_type: Mapped[str] = mapped_column(String(16))  # a key of affiliate.SHOP_TYPES
    rating: Mapped[float] = mapped_column(Float)
    sold: Mapped[int] = mapped_column(Integer)
    price: Mapped[int] = mapped_column(Integer)  # VND
    commission_rate: Mapped[float] = mapped_column(Float)  # percent, the total Shopee Affiliate shows
    # The part of commission_rate the shop pays as "Xtra" (percent); None: nobody said. It only changes the estimate
    # (affiliate.expected_commission), so editing it keeps the approval.
    xtra_rate: Mapped[float | None] = mapped_column(Float)
    # When price, commission_rate or xtra_rate was last written, or Shopee's API last confirmed them (migration 0148).
    commission_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # From the member's Google Sheet (sheet_sync.py, migration 0146): the category and the product's code (the sheet's
    # key, unique in a member's stock; both go in the affiliate link as sub ids), the sheet's note ("TREO" or "BỎ" in
    # it: make no content), and the words a post is written from.
    sub_id1: Mapped[str | None] = mapped_column(String(50))
    sub_id2: Mapped[str | None] = mapped_column(String(50))
    note: Mapped[str] = mapped_column(Text, default="", server_default="")
    hook: Mapped[str] = mapped_column(Text, default="", server_default="")
    benefits: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    # A new link the sheet gives where the product already has another, waiting for its owner: {url, page_url,
    # shopee_item_id, fields (the rest of the row, when it is another item), dismissed}.
    pending_link: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # What a "Bộ bình luận" comment calls it, its group and the words matching it to a video (aff_sets.py); editing
    # them keeps the approval.
    short_name: Mapped[str | None] = mapped_column(String(60))
    category: Mapped[str | None] = mapped_column(String(60))
    tags: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    # A PC part's "Thông số linh kiện" (product_specs.py, migration 0162), {} for anything else.
    specs: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    status: Mapped[str] = mapped_column(String(16), default="draft")  # draft | approved
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checked_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    topic: Mapped[KnowledgeTopic] = relationship()
    checked_by: Mapped[User | None] = relationship(foreign_keys=[checked_by_id])
    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id])


@event.listens_for(AffiliateProduct, "before_update")
def _stamp_commission_figures(mapper, connection, product: AffiliateProduct) -> None:
    """Every writer of a product's figures (the form, a file, the sheet, Shopee) goes through here."""
    attributes = inspect(product).attrs
    if any(attributes[name].history.has_changes() for name in ("price", "commission_rate", "xtra_rate")):
        product.commission_updated_at = datetime.now(UTC)


@event.listens_for(AffiliateProduct, "before_insert")
@event.listens_for(AffiliateProduct, "before_update")
def _read_specs(mapper, connection, product: AffiliateProduct) -> None:
    """A new or renamed product has its specs read from the name, whoever wrote it."""
    if inspect(product).attrs.name.history.has_changes():
        product.specs = product_specs.refreshed(product.specs, product.name)


class SheetConnection(Base):
    """A member's Google Sheet of products, read into their own stock (sheet_sync.py): one per member, and a sheet is
    one member's, so nobody pulls a teammate's sheet into their own stock."""

    __tablename__ = "sheet_connections"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    spreadsheet_id: Mapped[str] = mapped_column(String(120), unique=True)
    tab: Mapped[str] = mapped_column(String(100), default="TONG_HOP")
    # The group new products go into.
    knowledge_topic_id: Mapped[int] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="CASCADE"))
    requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # "Đồng bộ ngay", for the worker
    tried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # the last reading that worked
    error: Mapped[str | None] = mapped_column(Text)
    # What the last reading that worked did (sheet_sync.sync).
    result: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    topic: Mapped[KnowledgeTopic] = relationship()


class VideoAffiliateProduct(Base):
    """A product whose link goes in the pinned comment of a posted reel."""

    __tablename__ = "video_affiliate_products"

    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("affiliate_products.id", ondelete="CASCADE"), primary_key=True)


class ArticleAffiliateProduct(Base):
    """A product whose link goes in the comment under a posted article; at most articles.MAX_PRODUCTS per article."""

    __tablename__ = "article_affiliate_products"

    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("affiliate_products.id", ondelete="CASCADE"), primary_key=True)


class AffiliateLink(Base):
    """A Shopee short link made with a Page's account for one video, or one article, on that Page, so an order names
    both."""

    __tablename__ = "affiliate_links"
    __table_args__ = (
        Index(
            "uq_affiliate_links_video",
            "product_id",
            "account_id",
            "video_id",
            "fanpage_id",
            unique=True,
            postgresql_where=text("video_id IS NOT NULL"),
        ),
        Index(
            "uq_affiliate_links_article",
            "product_id",
            "account_id",
            "article_id",
            "fanpage_id",
            unique=True,
            postgresql_where=text("article_id IS NOT NULL"),
        ),
        CheckConstraint("(video_id IS NULL) <> (article_id IS NULL)", name="one_target"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("affiliate_products.id", ondelete="CASCADE"))
    account_id: Mapped[int] = mapped_column(ForeignKey("affiliate_accounts.id", ondelete="CASCADE"))
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"))
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"))
    fanpage_id: Mapped[int] = mapped_column(ForeignKey("fanpages.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AffiliateSuggestion(Base):
    """A product Shopee's search gave for one of the product ideas of a video, or of an article, best first."""

    __tablename__ = "affiliate_suggestions"
    __table_args__ = (CheckConstraint("(video_id IS NULL) <> (article_id IS NULL)", name="one_target"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), index=True)
    article_id: Mapped[int | None] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"), index=True)
    keyword: Mapped[str] = mapped_column(String(200))
    product_id: Mapped[int] = mapped_column(ForeignKey("affiliate_products.id", ondelete="CASCADE"))
    rank: Mapped[int] = mapped_column(Integer)

    product: Mapped[AffiliateProduct] = relationship()


class AffCommentSet(Base):
    """A Page's "Bộ bình luận": an opening line, up to aff_sets.MAX_ITEMS products and a closing line, written as one
    comment under the Page's reels after the food comments (aff_sets.py)."""

    __tablename__ = "aff_comment_sets"

    id: Mapped[int] = mapped_column(primary_key=True)
    fanpage_id: Mapped[int] = mapped_column(ForeignKey("fanpages.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    intro_text: Mapped[str] = mapped_column(Text, default="", server_default="")
    outro_text: Mapped[str] = mapped_column(Text, default="", server_default="")
    tags: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    priority: Mapped[int] = mapped_column(Integer, default=3, server_default="3")  # 1-5, higher first
    # When one of its comments was last written under a reel, and how many were: the rotation reads them.
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    use_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    items: Mapped[list["AffCommentSetItem"]] = relationship(
        order_by="AffCommentSetItem.position", cascade="all, delete-orphan", passive_deletes=True
    )


class AffCommentSetItem(Base):
    """A product of a set, at its place in the comment (1 first)."""

    __tablename__ = "aff_comment_set_items"

    set_id: Mapped[int] = mapped_column(ForeignKey("aff_comment_sets.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("affiliate_products.id", ondelete="CASCADE"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer)

    product: Mapped[AffiliateProduct] = relationship()


class AffiliateConversion(Base):
    """One item of an order Shopee credits to a member's account, with the video and Page its link was made for."""

    __tablename__ = "affiliate_conversions"
    __table_args__ = (UniqueConstraint("account_id", "external_id", name="uq_affiliate_conversions_order"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("affiliate_accounts.id", ondelete="CASCADE"))
    external_id: Mapped[str] = mapped_column(String(100))  # Shopee's order and item
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    fanpage_id: Mapped[int | None] = mapped_column(ForeignKey("fanpages.id", ondelete="SET NULL"))
    purchased_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    item_name: Mapped[str] = mapped_column(String(300))
    commission: Mapped[int] = mapped_column(Integer)  # VND
    status: Mapped[str] = mapped_column(String(32))
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Setting(Base):
    """The prompts and banned words before knowledge_topics; no longer read, kept so a rollback finds them."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[object] = mapped_column(JSONB)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class EditLog(Base):
    """One create, edit, delete or restore of a thing the team edits, listed under "Lịch sử" where it is edited
    (edit_log.py). Keyed by the thing's kind and id, with no foreign key, so a deleted thing's history stays."""

    __tablename__ = "edit_logs"
    __table_args__ = (Index("ix_edit_logs_entity", "entity_type", "entity_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[int] = mapped_column(Integer)
    # "create", "update", "delete" or "restore".
    action: Mapped[str] = mapped_column(String(16))
    # The thing's name when it happened, readable after the thing is deleted.
    label: Mapped[str] = mapped_column(String(200), default="", server_default="")
    # {field: {"old": value, "new": value}}: whole values, so any version can be read and put back.
    changes: Mapped[dict] = mapped_column(JSONB, default=dict)
    # Where the change came from: "web" for now; "mcp" and "auto" when those edits are logged.
    source: Mapped[str] = mapped_column(String(16), default="web", server_default="web")
    # A restore: the entry whose version was put back.
    restored_from_id: Mapped[int | None] = mapped_column(Integer)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    user: Mapped[User | None] = relationship()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class VideoPresence(Base):
    """One open video page ("tab": a random id the page picks when it opens), so members see who else is on the
    video and whether they are editing. Rows silent for longer than routes_presence.TIMEOUT are deleted."""

    __tablename__ = "video_presence"

    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"), primary_key=True)
    tab: Mapped[str] = mapped_column(String(40), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    editing: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# "Phân tích đối thủ" (competitors.py, migration 0098): a member's competitors on Facebook, read in their own Chrome by
# the team's extension, never by the server (docs/decisions/2026-11-17-competitor-analyzer.md).
COMPETITOR_KINDS = ("page", "profile")
SCAN_STATUSES = ("queued", "running", "partial", "done", "failed")
COMPETITOR_VIDEO_TYPES = ("reel", "video")


class Competitor(Base):
    """A Facebook Page or profile one member follows; `fb_url` is its canonical address (competitors.parse_url)."""

    __tablename__ = "competitors"
    __table_args__ = (
        UniqueConstraint("owner_id", "fb_url", name="uq_competitors_owner_url"),
        CheckConstraint(f"kind IN {COMPETITOR_KINDS}", name="kind"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # The member who scans it: the whole team reads it, only they scan it again, resume or delete it.
    owner: Mapped[User] = relationship()
    fb_url: Mapped[str] = mapped_column(Text)
    # The numeric id of a profile.php address; None for a vanity name.
    fb_id: Mapped[str | None] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(16))
    name: Mapped[str | None] = mapped_column(String(200))
    followers: Mapped[int | None] = mapped_column(BigInteger)
    bio: Mapped[str | None] = mapped_column(Text)
    # What the scan read from the Page's header (migration 0101): the avatar is a small copy kept in storage (never
    # Facebook's signed, expiring link), `custom_name` is the member's own name for it and wins over `name`.
    avatar_key: Mapped[str | None] = mapped_column(Text)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    custom_name: Mapped[str | None] = mapped_column(String(200))
    meta_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Which videos of a scan are kept (migration 0102): auto (a channel with many 100K+ videos keeps only those),
    # all, 100k or 1m; see competitors.apply_threshold.
    video_threshold_mode: Mapped[str] = mapped_column(String(8), default="auto", server_default="auto")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CompetitorScan(Base):
    """One reading of a competitor's videos. Queued by the page or MCP, claimed by the member's open "Đối thủ" page,
    which drives the extension and sends the videos back in batches; a stalled or stopped one can be resumed."""

    __tablename__ = "competitor_scans"
    __table_args__ = (CheckConstraint(f"status IN {SCAN_STATUSES}", name="status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    competitor_id: Mapped[int] = mapped_column(ForeignKey("competitors.id", ondelete="CASCADE"), index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="queued", server_default="queued")
    # {"reels": true, "videos": false, "max_videos": 500}.
    scope: Mapped[dict] = mapped_column(JSONB, default=dict)
    videos_found: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # "Cập nhật thông tin kênh" (migration 0101): reads only the Page's header, no videos; never a competitor's
    # "latest scan" for numbers.
    meta_only: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # What was read against what was kept (migration 0102): `threshold_applied` is the views a video needed to be
    # kept (None: all were kept). `stats_snapshot` holds the numbers summed over everything read, taken before the
    # videos under the threshold were dropped, so total, median and buckets never shrink with the list.
    scanned_count: Mapped[int | None] = mapped_column(Integer)
    stored_count: Mapped[int | None] = mapped_column(Integer)
    threshold_applied: Mapped[int | None] = mapped_column(BigInteger)
    stats_snapshot: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The last word from the scanning page; a running scan silent for competitors.STALLED_AFTER is claimed again.
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)

    competitor: Mapped[Competitor] = relationship()


class CompetitorVideo(Base):
    """A reel or video seen on the competitor's grid. The grid shows only the views; the rest comes later (M3)."""

    __tablename__ = "competitor_videos"
    __table_args__ = (
        UniqueConstraint("scan_id", "fb_video_id", name="uq_competitor_videos_scan_video"),
        CheckConstraint(f"type IN {COMPETITOR_VIDEO_TYPES}", name="type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("competitor_scans.id", ondelete="CASCADE"), index=True)
    fb_video_id: Mapped[str] = mapped_column(String(40))
    url: Mapped[str] = mapped_column(Text)
    type: Mapped[str] = mapped_column(String(8), default="reel")
    # Normalized from views_raw (competitors.parse_views); None when the grid showed no number.
    views: Mapped[int | None] = mapped_column(BigInteger)
    views_raw: Mapped[str | None] = mapped_column(String(60))
    # Place on the grid, newest first, as the page lists them: the order of posting while dates are unknown.
    position: Mapped[int | None] = mapped_column(Integer)
    caption: Mapped[str | None] = mapped_column(Text)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The posting time as the video's own page wrote it ("3 ngày", "17 tháng 10"; migration 0099): posted_at is
    # read from it (competitors.parse_posted), so a relative one is approximate.
    posted_raw: Mapped[str | None] = mapped_column(String(80))
    duration_s: Mapped[int | None] = mapped_column(Integer)
    audio_name: Mapped[str | None] = mapped_column(Text)
    reactions: Mapped[int | None] = mapped_column(BigInteger)
    comments: Mapped[int | None] = mapped_column(BigInteger)
    shares: Mapped[int | None] = mapped_column(BigInteger)
    # A small copy of the video's picture, kept in storage (migration 0105); only the videos whose own page was opened.
    thumb_key: Mapped[str | None] = mapped_column(Text)


class CompetitorComment(Base):
    """A sample of the comments under one of the most viewed reels (M4): their text and likes only, never who wrote
    them. Replaced whole each time the reel is read again."""

    __tablename__ = "competitor_comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("competitor_videos.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    text: Mapped[str] = mapped_column(Text)
    like_count: Mapped[int | None] = mapped_column(BigInteger)


class CompetitorVideoMark(Base):
    """ "Đánh dấu đã làm": a member says a competitor's video has been made already, when the app cannot tell on its
    own. By Facebook's video id, so it stays when the competitor is scanned again (competitor_done.py)."""

    __tablename__ = "competitor_video_marks"
    __table_args__ = (UniqueConstraint("competitor_id", "fb_video_id", name="uq_competitor_video_marks_video"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    competitor_id: Mapped[int] = mapped_column(ForeignKey("competitors.id", ondelete="CASCADE"))
    fb_video_id: Mapped[str] = mapped_column(String(40))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CompetitorCloneDraft(Base):
    """ "Lưu nháp" in "Clone video": the title and script saved for a competitor's video before it is cloned
    (competitor_draft.py). By Facebook's video id."""

    __tablename__ = "competitor_clone_drafts"
    __table_args__ = (UniqueConstraint("competitor_id", "fb_video_id", name="uq_competitor_clone_drafts_video"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    competitor_id: Mapped[int] = mapped_column(ForeignKey("competitors.id", ondelete="CASCADE"))
    fb_video_id: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(Text)
    script: Mapped[str] = mapped_column(Text)
    # Whisper's result as text (whisper_host.report); "" for a draft saved without one.
    transcript: Mapped[str] = mapped_column(Text, default="", server_default="")
    # Migration 0153: the group chosen; "studio" (built in the app) or "muse" (built by Muse); Muse's prompt.
    knowledge_topic_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_topics.id", ondelete="SET NULL"))
    build: Mapped[str] = mapped_column(String(10), default="studio", server_default="studio")
    muse_prompt: Mapped[str] = mapped_column(Text, default="", server_default="")
    saved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CompetitorReport(Base):
    """The analysis the member's Claude saved through MCP (competitor_report_save): topics, pains and recommendations
    as it wrote them, the report as markdown, and the scan's numbers at that moment, summed in code."""

    __tablename__ = "competitor_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("competitor_scans.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # The assistant that saved it (mcp_auth.app_of), "" when unknown.
    written_by: Mapped[str] = mapped_column(String(40), default="", server_default="")
    # The member whose Claude saved it (migration 0100): any member may save one on any scan.
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_by: Mapped[User | None] = relationship()
    summary: Mapped[dict] = mapped_column(JSONB, default=dict)
    topics: Mapped[list] = mapped_column(JSONB, default=list)
    pain_points: Mapped[list] = mapped_column(JSONB, default=list)
    recommendations: Mapped[list] = mapped_column(JSONB, default=list)
    markdown: Mapped[str] = mapped_column(Text, default="")


class BuildpcConfig(Base):
    """A "Cấu hình" of the Build PC series: one PC built from eight products of a group's Shopee stock, one episode a
    day (docs/decisions/2026-12-04-buildpc-config.md)."""

    __tablename__ = "buildpc_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    platform: Mapped[str] = mapped_column(String(80), default="", server_default="")  # "AMD AM5 · DDR5 · ATX"
    purpose: Mapped[str] = mapped_column(String(80), default="", server_default="")  # "Game + edit video"
    budget: Mapped[int] = mapped_column(Integer)  # VND, for the whole PC
    knowledge_topic_id: Mapped[int] = mapped_column(ForeignKey("knowledge_topics.id"))
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    slots: Mapped[list["BuildpcSlot"]] = relationship(
        back_populates="config", order_by="BuildpcSlot.position", cascade="all, delete-orphan"
    )


class BuildpcSlot(Base):
    """One part of a configuration, in the order its episode comes: the product chosen for it, the reference price and
    the episode made from it."""

    __tablename__ = "buildpc_slots"
    __table_args__ = (UniqueConstraint("config_id", "position", name="uq_buildpc_slots_position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    config_id: Mapped[int] = mapped_column(ForeignKey("buildpc_configs.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)  # 1..8, the episode number
    part: Mapped[str] = mapped_column(String(16))  # a key of buildpc_config.PARTS
    planned: Mapped[int] = mapped_column(Integer)  # the part's share of the budget, VND
    product_id: Mapped[int | None] = mapped_column(ForeignKey("affiliate_products.id", ondelete="SET NULL"))
    reference_price: Mapped[int | None] = mapped_column(Integer)  # the price elsewhere, VND (the stock holds one)
    variant: Mapped[str | None] = mapped_column(String(60))  # "i5 14400F", where the product's link sells several
    # A product typed in instead of one of the stock (its price is the deal price, VND): the stock's prices lag Shopee's.
    manual_name: Mapped[str | None] = mapped_column(String(120))
    manual_price: Mapped[int | None] = mapped_column(Integer)
    manual_url: Mapped[str | None] = mapped_column(
        String(500)
    )  # the member's own affiliate link for it (pinned comment)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("videos.id", ondelete="SET NULL"))
    config: Mapped[BuildpcConfig] = relationship(back_populates="slots")
    product: Mapped["AffiliateProduct | None"] = relationship()

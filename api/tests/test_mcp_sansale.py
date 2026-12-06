"""The MCP tool that writes the Tính năng and "Hợp với ai" scenes of a Build PC episode (sansale_features.py): the same
checks as the page's save, errors by feature, and "Đọc video" showing what was written."""

from typing import get_args

from conftest import first_topic
from test_mcp import call, grant, mcp_client, payload, rpc  # noqa: F401  (mcp_client is a fixture)
from test_sansale import BUILD, REVIEW

from reels_api import sansale
from reels_api.models import Video

WIFI = {"label": "Wi-Fi 6", "sub": "Kết nối không dây", "caption": "Có sẵn wifi, khỏi mua card rời.", "icon": "wifi"}
RAM = {"label": "4 khe RAM", "focus": {"x": 0.7, "y": 0.07, "w": 0.25, "h": 0.62}, "icon": "ram"}


def made(client, db, kind="sansale-buildpc", episode=BUILD):
    response = client.post(
        "/api/videos", json={"topic": "", "knowledge_topic_id": first_topic(db).id, "kind": kind, "episode": episode}
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def stored(db, video_id) -> dict:
    db.expire_all()
    return db.get(Video, video_id).sansale["episode"]


def test_the_tool_lists_its_limits_in_its_schema(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    catalog = rpc(mcp_client, tokens["access_token"], "tools/list").json()["result"]["tools"]
    tool = next(item for item in catalog if item["name"] == "update_sansale_features")
    assert tool["annotations"]["readOnlyHint"] is False
    properties = tool["inputSchema"]["properties"]
    assert "3 tính năng" in tool["description"] and "0–1" in tool["description"]
    features = next(option for option in properties["features"]["anyOf"] if option.get("type") == "array")
    assert features["maxItems"] == sansale.FEATURES_MAX
    schema = tool["inputSchema"]["$defs"]
    assert schema["Feature"]["properties"]["label"]["maxLength"] == sansale.FEATURE_LABEL_MAX
    assert tuple(schema["Feature"]["properties"]["icon"]["enum"]) == sansale.FEATURE_ICONS
    assert schema["Focus"]["properties"]["x"]["maximum"] == 1 and schema["Focus"]["properties"]["x"]["minimum"] == 0


def test_features_are_written_through_the_pages_checks_and_read_back(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    video_id = made(mcp_client, db)
    done = call(
        mcp_client,
        token,
        "update_sansale_features",
        video_id=video_id,
        features=[WIFI, RAM],
        fit={"tags": ["build pc mới", "nâng cấp main"], "note": "Kiểm tra CPU và RAM"},
        feature_style="split",
    )
    assert not done.get("isError"), done
    answer = payload(done)
    assert [item["label"] for item in answer["features"]] == ["WI-FI 6", "4 KHE RAM"]
    assert answer["fit"]["tags"] == ["BUILD PC MỚI", "NÂNG CẤP MAIN"] and answer["feature_style"] == "split"
    assert answer["extra_seconds"] == round((96 + 96 + 90) / 30, 1) and answer["editor_url"].endswith(
        f"/videos/{video_id}"
    )
    episode = stored(db, video_id)
    assert episode["features"][1]["focus"] == RAM["focus"] and episode["variants"]["features"] == "split"
    # "Đọc video" shows them in the episode.
    read = payload(call(mcp_client, token, "get_video", video_id=video_id))["sansale"]["episode"]
    assert read["features"] == episode["features"] and read["fit"] == episode["fit"]
    assert read["variants"]["features"] == "split"


def test_fit_changes_only_what_is_sent_and_empty_lists_take_the_scenes_away(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    video_id = made(mcp_client, db)
    call(
        mcp_client,
        token,
        "update_sansale_features",
        video_id=video_id,
        features=[WIFI],
        fit={"tags": ["GAMING"], "note": "A"},
    )
    call(mcp_client, token, "update_sansale_features", video_id=video_id, fit={"note": "B"})
    assert stored(db, video_id)["fit"] == {"tags": ["GAMING"], "note": "B", "caption": ""}
    call(mcp_client, token, "update_sansale_features", video_id=video_id, features=[], fit={"tags": []})
    episode = stored(db, video_id)
    assert "features" not in episode and "fit" not in episode


def test_a_refusal_names_the_field_or_the_feature(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    video_id = made(mcp_client, db)
    before = stored(db, video_id)

    def refused(**arguments):
        result = call(mcp_client, token, "update_sansale_features", video_id=video_id, **arguments)
        assert result["isError"], result
        return str(result)

    assert "features" in refused(features=[WIFI] * 4)
    assert "label" in refused(features=[{**WIFI, "label": "A" * 17}])
    assert "icon" in refused(features=[{**WIFI, "icon": "rocket"}])
    assert "focus" in refused(features=[{**WIFI, "focus": {"x": 2, "y": 0, "w": 0.2, "h": 0.2}}])
    assert "tags" in refused(fit={"tags": ["a", "b", "c", "d"]})
    # What the schema cannot say (words) is refused by the page's own check, naming the feature.
    assert "Tính năng 2: dòng phụ của tính năng tối đa 4 từ" in refused(
        features=[WIFI, {**WIFI, "sub": "một hai ba bốn năm"}]
    )
    assert "Truyền ít nhất một" in refused()
    assert stored(db, video_id) == before


def test_a_review_or_a_missing_video_is_refused(mcp_client, db):  # noqa: F811
    _, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    review = made(mcp_client, db, "sansale-review", REVIEW)
    result = call(mcp_client, token, "update_sansale_features", video_id=review, features=[WIFI])
    assert result["isError"] and "Build PC" in str(result)
    assert call(mcp_client, token, "update_sansale_features", video_id=999_999, features=[WIFI])["isError"]


def test_the_icons_of_the_tool_are_the_icons_of_the_template():
    from reels_api.sansale_features import Feature

    assert get_args(Feature.model_fields["icon"].annotation) == sansale.FEATURE_ICONS

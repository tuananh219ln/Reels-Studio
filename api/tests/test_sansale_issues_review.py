"""A review's problems are told on the scene they belong to (sansale_issues.issues), so the scene strip marks that scene."""

from reels_api import sansale_issues

EPISODE = {"features": [{"id": "f_aaaaaa"}, {"id": "f_bbbbbb"}]}


def scene_and_field(problem_id: str, field: str) -> tuple[str, str]:
    return sansale_issues.scene_of_field(EPISODE, field)


def test_the_verdict_fields_belong_to_the_verdict_scene():
    for field in ("sansale-pro-2", "sansale-con-1", "sansale-fit", "sansale-not-fit", "sansale-score"):
        assert scene_and_field("x", field)[0] == "verdict"


def test_hook_spec_and_cta_fields_belong_to_their_scenes():
    assert scene_and_field("hook_words", "sansale-hook-1")[0] == "hook"
    assert scene_and_field("spec_x", "sansale-spec-2")[0] == "product"
    assert scene_and_field("x", "sansale-cta-1")[0] == "outro"


def test_a_caption_problem_points_to_the_caption_box_of_its_scene():
    assert scene_and_field("price_caption", "sansale-caption-3") == ("price", "sansale-caption-price")
    assert scene_and_field("price_caption", "sansale-caption-4") == ("outro", "sansale-caption-outro")


def test_a_feature_problem_belongs_to_the_feature_by_its_id():
    assert scene_and_field("feature_no_source", "sansale-feature-2-source") == (
        "f:f_bbbbbb",
        "sansale-feature-2-source",
    )
    assert scene_and_field("feature_no_photo", "sansale-feature-1-photo")[0] == "f:f_aaaaaa"


def test_a_field_of_no_scene_stays_general():
    assert scene_and_field("empty", "sansale-brand")[0] == "general"
    assert scene_and_field("review_short", "sansale-features")[0] == "general"

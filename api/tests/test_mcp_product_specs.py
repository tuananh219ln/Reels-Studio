"""The MCP tools over a PC part's specs and a configuration's compatibility (product_specs.py, buildpc_compat.py)."""

from conftest import first_topic
from test_affiliate_accounts import product
from test_mcp import call, grant, mcp_client, payload  # noqa: F401  (mcp_client is a fixture)


def test_an_assistant_writes_a_measure_with_its_page_and_checks_a_configuration(mcp_client, db):  # noqa: F811
    me, _, tokens, _ = grant(mcp_client, db)
    token = tokens["access_token"]
    board = product(db, me, name="Mainboard Asrock B760M Pro/Rs DDR4", price=2_500_000)
    memory = product(db, me, name="Kingston FURY Beast DDR5 32GB (2x16GB)", price=3_000_000)

    fields = {"ram_slots": 4, "tdp_w": 65}
    assert call(mcp_client, token, "set_product_specs", product_id=board.id, fields=fields)["isError"]
    url = "https://www.asrock.com/b760m"
    done = call(mcp_client, token, "set_product_specs", product_id=board.id, fields=fields, source_url=url)
    assert not done.get("isError"), done
    specs = payload(call(mcp_client, token, "get_product_specs", product_id=board.id))["specs"]
    assert specs["source"]["ram_slots"] == "mcp" and specs["source_url"]["tdp_w"] == url

    config = mcp_client.post(
        "/api/buildpc-configs",
        json={"name": "Bộ 1", "knowledge_topic_id": first_topic(db).id, "budget": 30_000_000},
    ).json()
    mcp_client.put(f"/api/buildpc-configs/{config['id']}/slots/1", json={"product_id": board.id})
    answer = payload(call(mcp_client, token, "check_buildpc_compat", config_id=config["id"], product_id=memory.id))
    assert answer["position"] == 3 and answer["status"] == "warn"
    listed = payload(
        call(mcp_client, token, "list_affiliate_products", query="Kingston", buildpc_config_id=config["id"])
    )
    assert listed["products"][0]["compat"]["status"] == "warn"

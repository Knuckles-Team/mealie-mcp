# Mealie

[Pages](https://knuckles-team.github.io/mealie-mcp/) | [Canopy](https://knuckles-team.github.io/architecture/#repo=mealie-mcp) | [Organization](https://knuckles-team.github.io/)

[![PyPI](https://img.shields.io/pypi/v/mealie-mcp)](https://pypi.org/project/mealie-mcp/) [![License](https://img.shields.io/pypi/l/mealie-mcp)](LICENSE) [![CI](https://github.com/Knuckles-Team/mealie-mcp/actions/workflows/connector.yml/badge.svg)](https://github.com/Knuckles-Team/mealie-mcp/actions/workflows/connector.yml)

Search, add and edit the recipes, meal plans and shopping lists in your Mealie kitchen, with every delete or merge held for your approval.

## What you can ask

- Which of my recipes use chickpeas and take under thirty minutes?
- Plan dinners for next week and put everything I need on the shopping list.
- Import this recipe page into Mealie and tag it as vegetarian.

## Use it through Arbora

```bash
arbora plugin install --harness <harness>
```

`<harness>` is one of `claude-code`, `opencode`, `codex`, `grok`. Then ask your harness to find the tools: `find(intent="Mealie tools")`. Arbora serves this connector as the fleet server `mealie-mcp`.

If `find` does not list the tools, the connector is not enabled in your Arbora yet. Ask the operator of your Arbora to enable `mealie-mcp`, or start it yourself as below.

Without Arbora, install the package and start the server yourself:

```bash
pip install mealie-mcp
MEALIE_BASE_URL=https://mealie.example.com MEALIE_TOKEN=your-api-token mealie-mcp --transport stdio
```

## Example

Lists the recipes in your Mealie library; nothing is changed.

```python
act(
    op="fleet.call",
    params={
        "server": "mealie-mcp",
        "tool": "mealie_get_recipes",
        "arguments": {},
    },
)
```

## Tools by purpose

254 tools; 113 only read and change nothing. The last column names every tool that changes or removes data.

| Purpose | What you can do | Tools that change or remove data |
|---|---|---|
| Recipes | Find, read, create, edit, duplicate, bulk-tag and delete recipes, and get suggestions. | `mealie_bulk_categorize_recipes`, `mealie_bulk_delete_recipes`, `mealie_bulk_export_recipes`, `mealie_bulk_settings_recipes`, `mealie_bulk_tag_recipes`, `mealie_delete_recipes_slug`, `mealie_duplicate_one`, `mealie_patch_many`, `mealie_patch_one`, `mealie_post_recipes`, `mealie_put_recipes`, `mealie_put_recipes_slug`, `mealie_recipe_create`, `mealie_recipe_patch`, `mealie_recipe_update`, `mealie_update_last_made` |
| Recipe import and parsing | Create recipes from a web page, HTML or JSON, an image or a zip, and parse ingredient text. | `mealie_create_recipe_from_html_or_json`, `mealie_create_recipe_from_image`, `mealie_create_recipe_from_zip`, `mealie_parse_ingredient`, `mealie_parse_ingredients`, `mealie_parse_recipe_url`, `mealie_parse_recipe_url_bulk`, `mealie_post_parser_ingredient`, `mealie_scrape_image_url`, `mealie_test_parse_recipe_url` |
| Recipe images, assets and exports | Read and replace recipe images and attachments, and export recipes in a template format. | `mealie_delete_recipe_image`, `mealie_purge_export_data`, `mealie_update_event_image`, `mealie_update_recipe_image`, `mealie_upload_recipe_asset` |
| Foods and units | List, add, edit, merge, delete and seed the foods and units that ingredients use. | `mealie_delete_foods_item_id`, `mealie_delete_units_item_id`, `mealie_post_foods`, `mealie_post_units`, `mealie_put_foods_item_id`, `mealie_put_foods_merge`, `mealie_put_units_item_id`, `mealie_put_units_merge`, `mealie_recipe_food_create`, `mealie_recipe_unit_create`, `mealie_seed_foods`, `mealie_seed_labels`, `mealie_seed_units` |
| Organizers | Manage the categories, tags and tools that organise recipes. | `mealie_delete_organizers_categories_item_id`, `mealie_delete_organizers_tools_item_id`, `mealie_delete_recipe_tag`, `mealie_post_organizers_categories`, `mealie_post_organizers_tags`, `mealie_post_organizers_tools`, `mealie_put_organizers_categories_item_id`, `mealie_put_organizers_tags_item_id`, `mealie_put_organizers_tools_item_id` |
| Favorites, ratings and comments | Mark favorites, rate recipes and read or write recipe comments. | `mealie_add_favorite`, `mealie_post_comments`, `mealie_put_comments_item_id`, `mealie_remove_favorite`, `mealie_set_rating` |
| Timeline and sharing | Keep a recipe's timeline of events and share recipes by link or zip. | `mealie_delete_recipes_timeline_events_item_id`, `mealie_delete_shared_recipes_item_id`, `mealie_post_recipes_timeline_events`, `mealie_post_shared_recipes`, `mealie_put_recipes_timeline_events_item_id` |
| Meal plans | Plan meals by day, set the rules for plans and pick a random meal. | `mealie_create_random_meal`, `mealie_delete_households_mealplans_item_id`, `mealie_delete_households_mealplans_rules_item_id`, `mealie_post_households_mealplans`, `mealie_post_households_mealplans_rules`, `mealie_put_households_mealplans_item_id`, `mealie_put_households_mealplans_rules_item_id` |
| Shopping lists | Create shopping lists, add or check off items and add a recipe's ingredients. | `mealie_add_recipe_ingredients_to_list`, `mealie_add_single_recipe_ingredients_to_list`, `mealie_delete_households_shopping_items`, `mealie_delete_households_shopping_items_item_id`, `mealie_delete_households_shopping_lists_item_id`, `mealie_post_households_shopping_items`, `mealie_post_households_shopping_items_create_bulk`, `mealie_post_households_shopping_lists`, `mealie_put_households_shopping_items`, `mealie_put_households_shopping_items_item_id`, `mealie_put_households_shopping_lists_item_id`, `mealie_remove_recipe_ingredients_from_list` |
| Cookbooks, actions and webhooks | Manage cookbooks, recipe actions, webhooks and event notifications. | `mealie_delete_households_cookbooks_item_id`, `mealie_delete_households_events_notifications_item_id`, `mealie_delete_households_recipe_actions_item_id`, `mealie_delete_households_webhooks_item_id`, `mealie_post_households_cookbooks`, `mealie_post_households_events_notifications`, `mealie_post_households_recipe_actions`, `mealie_post_households_webhooks`, `mealie_put_households_cookbooks`, `mealie_put_households_cookbooks_item_id`, `mealie_put_households_events_notifications_item_id`, `mealie_put_households_recipe_actions_item_id`, `mealie_put_households_webhooks_item_id`, `mealie_rerun_webhooks`, `mealie_test_notification`, `mealie_test_one`, `mealie_trigger_action` |
| Households and groups | Read and edit households, groups, their members, preferences, labels and reports. | `mealie_delete_admin_groups_item_id`, `mealie_delete_admin_households_item_id`, `mealie_delete_groups_labels_item_id`, `mealie_delete_groups_reports_item_id`, `mealie_post_admin_groups`, `mealie_post_admin_households`, `mealie_post_groups_labels`, `mealie_put_admin_groups_item_id`, `mealie_put_admin_households_item_id`, `mealie_put_groups_labels_item_id`, `mealie_set_member_permissions`, `mealie_update_group_preferences`, `mealie_update_household_preferences`, `mealie_update_label_settings` |
| Users and sign-in | Manage users, passwords, invitations and API tokens, and sign in or out. | `mealie_create`, `mealie_create_invite_token`, `mealie_delete`, `mealie_delete_admin_users_item_id`, `mealie_email_invitation`, `mealie_forgot_password`, `mealie_generate_token`, `mealie_get_token`, `mealie_logout`, `mealie_post_admin_users`, `mealie_put_admin_users_item_id`, `mealie_register_new_user`, `mealie_reset_password`, `mealie_unlock_users`, `mealie_update_password`, `mealie_update_user`, `mealie_update_user_image` |
| Server administration | Check the server, view its statistics and storage, run backups and clean-up, and import data. | `mealie_clean_images`, `mealie_clean_recipe_folders`, `mealie_clean_temp`, `mealie_debug_openai`, `mealie_delete_admin_backups_file_name`, `mealie_import_one`, `mealie_post_admin_backups`, `mealie_send_test_email`, `mealie_start_data_migration`, `mealie_upload_one` |
| Knowledge graph | Load Mealie recipes into the knowledge graph as typed nodes. | `mealie_ingest_recipes` |

## Settings

| Setting | Required | What it does |
|---|---|---|
| `MEALIE_BASE_URL` | yes | The address of your Mealie server. |
| `MEALIE_TOKEN` | yes | An API token created in your Mealie user profile. |

Transport, port, TLS profile and telemetry settings that every connector shares come from the SDK (`SCION_*` and `MCP_*`; see the scion-sdk documentation). Secrets are never written to logs.

## Development

```bash
scripts/bootstrap.sh
uv run pytest
```

Architecture and the full environment-variable reference are in [`docs/`](docs/).

## License

MIT. See [LICENSE](LICENSE).

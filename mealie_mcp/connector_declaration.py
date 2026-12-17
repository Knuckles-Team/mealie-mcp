"""What Mealie provides to the core (CONN-MEALIE-MCP-CONNECTOR-CONTENT-R007).

The ``PROFILE`` block is what the README and the connector page are rendered from.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import ConnectorDeclaration
from scion_sdk.manifest.connector_profile import (
    ConnectorProfile,
    ProfileExample,
    ProfilePurpose,
    ProfileSetting,
)

PROFILE = ConnectorProfile(
    sentence=(
        "Search, add and edit the recipes, meal plans and shopping lists in your Mealie "
        "kitchen, with every delete or merge held for your approval."
    ),
    asks=(
        "Which of my recipes use chickpeas and take under thirty minutes?",
        "Plan dinners for next week and put everything I need on the shopping list.",
        "Import this recipe page into Mealie and tag it as vegetarian.",
    ),
    example=ProfileExample(
        tool="mealie_get_recipes",
        arguments={},
        text="Lists the recipes in your Mealie library; nothing is changed.",
    ),
    purposes=(
        ProfilePurpose(
            purpose="Recipes",
            can_do="Find, read, create, edit, duplicate, bulk-tag and delete recipes, and get suggestions.",
            tools=("mealie_recipe_create", "mealie_recipe_update", "mealie_recipe_patch", "mealie_get_recipes", "mealie_get_recipes_slug", "mealie_get_recipe", "mealie_get_household_recipe", "mealie_get_recipes_suggestions", "mealie_post_recipes", "mealie_put_recipes", "mealie_put_recipes_slug", "mealie_delete_recipes_slug", "mealie_duplicate_one", "mealie_patch_one", "mealie_patch_many", "mealie_update_last_made", "mealie_get_empty_tags", "mealie_get_all_empty", "mealie_bulk_*", "mealie_get_explore_groups_group_slug_recipes*",),
        ),
        ProfilePurpose(
            purpose="Recipe import and parsing",
            can_do="Create recipes from a web page, HTML or JSON, an image or a zip, and parse ingredient text.",
            tools=("mealie_create_recipe_from_*", "mealie_parse_*", "mealie_test_parse_recipe_url", "mealie_scrape_image_url", "mealie_post_parser_ingredient",),
        ),
        ProfilePurpose(
            purpose="Recipe images, assets and exports",
            can_do="Read and replace recipe images and attachments, and export recipes in a template format.",
            tools=("mealie_*recipe_image", "mealie_get_recipe_img", "mealie_get_recipe_asset", "mealie_upload_recipe_asset", "mealie_get_recipe_as_format", "mealie_get_recipe_formats_and_templates", "mealie_get_exported_data*", "mealie_purge_export_data", "mealie_download_file", "mealie_update_event_image", "mealie_get_recipe_timeline_event_img",),
        ),
        ProfilePurpose(
            purpose="Foods and units",
            can_do="List, add, edit, merge, delete and seed the foods and units that ingredients use.",
            tools=("mealie_recipe_food*", "mealie_recipe_unit*", "mealie_*_foods_*", "mealie_*_units_*", "mealie_get_foods", "mealie_post_foods", "mealie_get_units", "mealie_post_units", "mealie_seed_*", "mealie_get_explore_groups_group_slug_foods",),
        ),
        ProfilePurpose(
            purpose="Organizers",
            can_do="Manage the categories, tags and tools that organise recipes.",
            tools=("mealie_*_organizers_*", "mealie_delete_recipe_tag",),
        ),
        ProfilePurpose(
            purpose="Favorites, ratings and comments",
            can_do="Mark favorites, rate recipes and read or write recipe comments.",
            tools=("mealie_add_favorite", "mealie_remove_favorite", "mealie_get_favorites", "mealie_get_logged_in_user_favorites", "mealie_set_rating", "mealie_get_ratings", "mealie_get_logged_in_user_rating*", "mealie_get_comments*", "mealie_post_comments", "mealie_put_comments_item_id", "mealie_get_recipe_comments",),
        ),
        ProfilePurpose(
            purpose="Timeline and sharing",
            can_do="Keep a recipe's timeline of events and share recipes by link or zip.",
            tools=("mealie_*_recipes_timeline_events*", "mealie_*_shared_recipe*",),
        ),
        ProfilePurpose(
            purpose="Meal plans",
            can_do="Plan meals by day, set the rules for plans and pick a random meal.",
            tools=("mealie_*_households_mealplans*", "mealie_create_random_meal", "mealie_get_todays_meals",),
        ),
        ProfilePurpose(
            purpose="Shopping lists",
            can_do="Create shopping lists, add or check off items and add a recipe's ingredients.",
            tools=("mealie_*_households_shopping_*", "mealie_add_*_to_list", "mealie_remove_recipe_ingredients_from_list",),
        ),
        ProfilePurpose(
            purpose="Cookbooks, actions and webhooks",
            can_do="Manage cookbooks, recipe actions, webhooks and event notifications.",
            tools=("mealie_*_households_cookbooks*", "mealie_*_households_recipe_actions*", "mealie_trigger_action", "mealie_*_households_webhooks*", "mealie_rerun_webhooks", "mealie_*_households_events_notifications*", "mealie_test_notification", "mealie_test_one",),
        ),
        ProfilePurpose(
            purpose="Households and groups",
            can_do="Read and edit households, groups, their members, preferences, labels and reports.",
            tools=("mealie_*_admin_groups*", "mealie_*_admin_households*", "mealie_get_all_households", "mealie_get_household", "mealie_get_one_household", "mealie_get_household_[mp]*", "mealie_update_household_preferences", "mealie_get_group_*", "mealie_update_group_preferences", "mealie_get_logged_in_user_group", "mealie_get_logged_in_user_household", "mealie_*_groups_labels*", "mealie_update_label_settings", "mealie_*_groups_reports*", "mealie_set_member_permissions", "mealie_get_explore_groups_group_slug_cookbooks*", "mealie_get_explore_groups_group_slug_households",),
        ),
        ProfilePurpose(
            purpose="Users and sign-in",
            can_do="Manage users, passwords, invitations and API tokens, and sign in or out.",
            tools=("mealie_*_admin_users*", "mealie_get_logged_in_user", "mealie_get_user_image", "mealie_update_user*", "mealie_update_password", "mealie_reset_password", "mealie_forgot_password", "mealie_register_new_user", "mealie_unlock_users", "mealie_*invite*", "mealie_email_invitation", "mealie_generate_token", "mealie_delete", "mealie_get_token", "mealie_refresh_token", "mealie_logout", "mealie_oauth_*", "mealie_get_validation_text", "mealie_create",),
        ),
        ProfilePurpose(
            purpose="Server administration",
            can_do="Check the server, view its statistics and storage, run backups and clean-up, and import data.",
            tools=("mealie_*_admin_backups*", "mealie_check_*", "mealie_clean_*", "mealie_debug_openai", "mealie_get_app_*", "mealie_get_startup_info", "mealie_get_statistics", "mealie_get_maintenance_summary", "mealie_get_storage*", "mealie_send_test_email", "mealie_import_one", "mealie_start_data_migration", "mealie_upload_one",),
        ),
        ProfilePurpose(
            purpose="Knowledge graph",
            can_do="Load Mealie recipes into the knowledge graph as typed nodes.",
            tools=("mealie_ingest_recipes",),
        ),
    ),
    settings=(
        ProfileSetting(
            name="MEALIE_BASE_URL",
            required=True,
            meaning="The address of your Mealie server.",
            example="https://mealie.example.com",
        ),
        ProfileSetting(
            name="MEALIE_TOKEN",
            required=True,
            meaning="An API token created in your Mealie user profile.",
            example="your-api-token",
        ),
    ),
)

DECLARATION = ConnectorDeclaration.provides_nothing(
    title="Mealie",
    profile=PROFILE,
)

# Requirements traceability (NFR-07)

Paths are inside `finance/` unless they start with `ui/`, `scripts/` or `tests/`.

## Functional

| Requirement | Design element | Implementation | Tests |
|---|---|---|---|
| FR-01 Accounts | `users` table, scrypt | `auth/passwords.py`, `services/auth_service.py`, `ui/auth.py` | `test_password_hash_is_salted_and_verifies`, `test_plain_password_is_never_stored`, `test_register_rejects_bad_input`, `test_duplicate_username_rejected_ignoring_case` |
| FR-02 JWT | Guard, `revoked_tokens` table | `auth/tokens.py`, `auth/guard.py` | `test_token_has_documented_claims`, `test_bad_tokens_are_rejected_by_a_protected_operation`, `test_logout_revokes_the_token` |
| FR-03 Transactions | `transactions` table | `services/transaction_service.py`, `ui/transactions.py` | `test_edit_delete_and_search`, `test_transaction_rules`, `test_valid_amounts`, `test_invalid_amounts` |
| FR-04 Categories | Composite foreign keys | `services/category_service.py`, `ui/categories.py` | `test_category_rules`, `test_database_itself_blocks_cross_user_category` |
| FR-05 Budgets | `budgets` table, unique slot index | `services/budget_service.py`, `ui/budgets.py` | `test_budget_duplicates_edits_and_copy` |
| FR-06 Calculations | Totals from SQL | `services/analytics_service.py` | `test_summary`, `test_transactions_persist_and_summary_is_correct`, `test_date_filter_includes_both_ends`, `test_empty_period_gives_zero_totals` |
| FR-07 Monitoring | `budget_status` | `services/budget_service.py`, `ui/dashboard.py` | `test_budget_boundaries`, `test_budget_warnings_and_report_follow_saved_transactions` |
| FR-08 Analytics | Category and trend queries | `services/analytics_service.py`, `ui/analytics.py` | `test_category_totals_and_trend` |
| FR-09 Recurring | `recurring` table, pure date rules | `periods.py`, `services/recurring_service.py`, `ui/recurring.py` | `test_monthly_rule_on_31st_uses_month_end_and_returns_to_31st`, `test_weekly_and_leap_year_rules`, `test_recurring_posts_each_due_item_once`, `test_paused_rule_skips_missed_items_and_end_date_is_respected` |
| FR-10 Dashboard | Streamlit pages | `ui/`, `app.py` at the project root | `test_login_every_page_and_logout` |
| FR-11 Reports | CSV and text report | `services/report_service.py`, `ui/reports.py` | `test_owner_export_contains_the_record`, `test_lists_totals_and_exports_hold_only_own_data`, `test_csv_cells_cannot_become_formulas` |

## Non-functional

| Requirement | How it is met | Evidence |
|---|---|---|
| NFR-01 Usability | Plain words, starter categories, delete confirmation, coloured budget status | `ui/` |
| NFR-02 Maintainability | Presentation, business and data-access layers | `ui/`, `services/`, `repositories/` |
| NFR-03 Modularity | One service per topic, joined in `container.py` | `services/` |
| NFR-04 Reliability | All input passes through `validation.py` | `tests/unit/test_rules.py` |
| NFR-05 Data integrity | Foreign keys, CHECK rules, rollback on any error, no stored totals | `test_failed_unit_of_work_leaves_nothing_behind` |
| NFR-06 Portability | `run.bat`, `requirements.txt`, README steps | CI installs on a clean machine |
| NFR-07 Traceability | This file | |
| NFR-08 Privacy | Guard, ownership filter in SQL, composite foreign keys | `tests/integration/test_privacy.py` |

## Demonstration data and CI

| Requirement | Implementation | Evidence |
|---|---|---|
| Two users, several months | `scripts/seed_demo.py` | `test_demo_data_works_on_any_day_and_reset_keeps_real_users` |
| Isolated tests | `tests/conftest.py` | Temporary database per test |
| GitHub Actions | `.github/workflows/tests.yml` | Actions tab |
| Deliberate failure | `tests/demo/test_deliberate_failure.py` | Manual run with the demo box ticked |

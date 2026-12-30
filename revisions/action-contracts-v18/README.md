# Public action contract v18

Separate post-observation revision after all three v17 full-story runs stopped at the reminder-proposal boundary. The unapproved proposals used reminder_time/reminder_date fields without the existing create_calendar_reminder operation, so the workflow could not recognise them as calendar proposals. This is a known-case development fix, not an unseen result.

The tool catalog now publishes the actual sandbox API operation and fields: owner and timezone-bearing ISO remind_at for calendar reminders. No case dates, parties, court facts or evaluation labels appear in the contract. New calendar proposals with aliases, missing owner/time, an invalid time or unknown operation are rejected before saving. Legacy non-calendar proposals remain supported. Exact trusted-approval preparation bypasses this new unapproved-proposal validation; approval/current-source/exact-payload execution checks remain unchanged. No automatic conversion of a model's mistaken field values or execution without approval is introduced.

All163 offline checks pass in the actual isolated runtime. Live proposal/full-story validation has not yet run: tools/validate_action_contract.py is plan-only unless --execute. The proposal test reuses the actual v17 pre-S04 input prefix; it is not another independent or held-out scenario. Earlier failures remain preserved.

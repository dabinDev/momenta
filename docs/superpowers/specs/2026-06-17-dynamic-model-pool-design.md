# Dynamic Model Pool Design

## Background

The admin workflow must support generic OpenAI-compatible providers where an administrator manually enters a Base URL and API key, fetches the provider's model list, tests models, and then explicitly adds selected passing models into the official platform model pool.

The current implementation mixes provider synchronization with the official model catalog: fetched provider models are written directly into `ai_model_catalog`. That is not the desired behavior. Fetching and testing should be a staging workflow. Only an explicit administrator action should add models to the model pool or remove them from it.

## Goals

- Let administrators manually configure provider Base URLs and API keys.
- Fetch model lists dynamically from generic protocol providers, normally through `/v1/models`.
- Display fetched models in a staging list before they become official models.
- Let administrators batch test discovered models.
- Let administrators choose tested models and add only selected models to the official model pool.
- Let administrators batch remove models from the official model pool.
- Let administrators define display names for models, including batch prefixes such as `KK-` or labels such as `0.1-discount`.
- Ensure runtime generation only uses official model pool entries, not unapproved discovered models.
- Record enough test detail to explain why a model failed, including backend/provider return details where available.

## Non-Goals

- Automatically adding all fetched models to the model pool.
- Automatically deleting or disabling official model pool entries during provider sync.
- Automatically deleting provider keys because a model failed.
- Building a marketplace or billing system for provider costs.
- Guaranteeing every nonstandard video or image provider can be classified perfectly on the first pass. Unknown models should remain visible in staging with enough metadata for admin review.

## Recommended Approach

Use a two-layer model management design:

1. Provider discovery layer: stores provider credentials and fetched models that are not yet official.
2. Official model pool: stores models that administrators have explicitly approved for platform use.

This keeps synchronization and testing separate from production runtime selection.

## Data Model

### AIProvider

Stores manually configured provider credentials and metadata.

Important fields:

- `id`
- `name`
- `protocol`
- `base_url`
- `api_key`
- `is_enabled`
- `priority`
- `notes`
- `last_sync_at`
- `last_test_status`
- `last_error`

Existing `AIProvider` can be reused.

### AIProviderDiscoveredModel

New staging table for fetched provider models.

Suggested fields:

- `id`
- `provider_id`
- `remote_model_id`
- `service_type`
- `owned_by`
- `raw_payload`
- `capabilities`
- `suggested_display_name`
- `admin_display_name`
- `test_status`: empty, success, failed
- `test_message`
- `test_response`
- `tested_at`
- `is_selected`
- `is_added_to_pool`
- `model_catalog_id`
- `created_at`
- `updated_at`

Notes:

- `remote_model_id` keeps the provider's exact model ID.
- `suggested_display_name` can be generated as `KK-<model_id>` or `mok-<model_id>` when the admin chooses a batch prefix.
- `admin_display_name` is the final editable name shown to administrators and users.
- `test_response` should store a truncated provider/backend response for diagnosis.
- `is_added_to_pool` prevents accidental duplicate additions.

### AIModelCatalog

Official model pool. Runtime generation and global model switching read from this table only.

Required provider-related fields:

- `provider_id`
- `service_type`
- `model_id`
- `display_name`
- `is_active`
- `is_visible`
- `test_status`
- `test_message`
- `tested_at`
- `raw_payload`

When a discovered model is added to the pool, copy:

- provider ID
- service type
- provider model ID
- admin display name
- raw payload
- latest test status and message

Do not remove or deactivate official pool entries during provider fetch. Only explicit admin remove actions should change official pool membership.

## Backend API Design

Keep existing provider CRUD endpoints, but change synchronization semantics and add staging/model-pool actions.

### Provider Setup

- `GET /api/v1/model_catalog/providers`
- `POST /api/v1/model_catalog/provider/save`
- `POST /api/v1/model_catalog/provider/delete`

Deleting a provider should require care:

- If provider has official model pool entries, either block deletion or mark provider disabled.
- It should not silently delete official model pool entries unless the admin explicitly confirms a destructive cleanup action.

### Discovery

- `POST /api/v1/model_catalog/provider/fetch`

Input:

- `provider_id`

Behavior:

- Calls `/v1/models` using the provider Base URL and API key.
- Upserts rows into `AIProviderDiscoveredModel`.
- Does not write into `AIModelCatalog`.
- Does not delete official model pool rows.

Output:

- discovered model rows
- raw count from provider
- classified count by service type
- unknown/unclassified count
- fetch errors if any

### Discovered Model List

- `GET /api/v1/model_catalog/provider/discovered`

Filters:

- `provider_id`
- `service_type`
- `test_status`
- `added_to_pool`

### Batch Test Discovered Models

- `POST /api/v1/model_catalog/provider/discovered/test`

Input:

- `provider_id`
- `discovered_model_ids`

Behavior:

- Tests selected discovered models.
- Updates `test_status`, `test_message`, `test_response`, and `tested_at`.
- Does not add models to the official model pool.
- Does not remove failed discovered models automatically.

### Batch Update Display Names

- `POST /api/v1/model_catalog/provider/discovered/display-name`

Input:

- `discovered_model_ids`
- `prefix`
- optional `suffix`
- optional explicit name map

Behavior:

- Updates `admin_display_name`.
- Examples:
  - prefix `KK-` turns `gemini-2.5-flash` into `KK-gemini-2.5-flash`
  - suffix `-0.1-discount` turns `KK-gemini-2.5-flash` into `KK-gemini-2.5-flash-0.1-discount`

### Add To Official Model Pool

- `POST /api/v1/model_catalog/provider/discovered/add-to-pool`

Input:

- `discovered_model_ids`

Behavior:

- Only selected discovered models are added.
- Failed models are rejected unless an explicit override is added later.
- Creates or updates `AIModelCatalog` rows.
- Marks discovered rows as `is_added_to_pool = true` and stores `model_catalog_id`.
- Uses `admin_display_name` as `AIModelCatalog.display_name`.

### Official Model Pool

- `GET /api/v1/model_catalog/pool`
- `POST /api/v1/model_catalog/pool/test`
- `POST /api/v1/model_catalog/pool/remove`
- `POST /api/v1/model_catalog/pool/display-name`
- `POST /api/v1/model_catalog/pool/apply`

Pool behavior:

- Batch testing re-tests official pool entries and updates their status.
- Batch remove is explicit and admin-driven.
- Remove should set `is_active = false` or equivalent soft deletion, not hard delete by default.
- Apply changes the active global model for a service type.

## Admin UI Design

The model center should have three clear areas.

### Provider Form

Fields:

- provider name
- protocol
- Base URL
- API key
- enabled
- priority
- notes

Actions:

- save provider
- fetch model list

### Discovered Models

This is a staging table.

Columns:

- checkbox
- provider model ID
- service type
- suggested/admin display name
- provider owner
- test status
- test message
- added to pool status
- actions: test, edit name

Batch actions:

- select all current filter
- batch test
- batch set display prefix/suffix
- add selected passing models to model pool

Important UI rule:

- Fetching models should never make them available for runtime use.
- The admin must explicitly click "Add to model pool".

### Official Model Pool

This table is the runtime-approved list.

Columns:

- checkbox
- display name
- provider model ID
- service type
- provider name
- Base URL
- test status
- current global model marker
- enabled/visible marker
- actions: test, apply, edit name

Batch actions:

- batch test
- batch remove from pool
- batch set display prefix/suffix

## Runtime Data Flow

Generation should use only official pool entries:

1. Admin applies a model from `AIModelCatalog`.
2. The platform global config stores service type, model ID, provider ID, Base URL, and API key.
3. User-facing generation reads the effective config.
4. The gateway calls the provider using the selected Base URL, key, and model ID.

Discovered models are ignored by runtime generation until they are added to the official pool.

## Error Handling

Provider fetch errors:

- Store provider last error.
- Return readable admin message.
- Preserve previous discovered rows unless admin clears them.

Model test errors:

- Mark model as failed.
- Store a short `test_message`.
- Store truncated `test_response` for diagnosis.
- Keep failed rows visible in staging until admin removes or retries them.

Add-to-pool errors:

- Reject models without successful test status.
- Reject missing display names.
- Reject models whose provider has been disabled.

Remove errors:

- If removing the currently applied global model, require the admin to switch away first or confirm a fallback behavior.

## Testing Plan

Backend tests:

- Provider save preserves existing key when API key is left blank.
- Fetch writes only discovered rows and does not create `AIModelCatalog` rows.
- Batch test updates discovered model statuses and records failure messages.
- Add-to-pool creates catalog rows only for selected successful models.
- Failed discovered models cannot be added by default.
- Pool remove soft-deactivates only selected rows.
- Applying a pool model updates the global config with correct Base URL, key, and model ID.

Frontend tests/manual checks:

- Admin can save Base URL and key.
- Fetch displays discovered models.
- Batch test shows success and failure statuses.
- Batch prefix updates display names before adding to pool.
- Add-to-pool moves selected successful models into the official pool.
- Pool batch remove removes selected models from runtime options.
- Applying a pool model changes the global config summary.

End-to-end check:

- Configure a mock provider.
- Fetch models.
- Test models.
- Add selected passing models to pool.
- Apply one text, image, speech, and video model.
- Verify user-facing generation uses the selected pool model credentials.

## Migration Notes

The current implementation already has provider fields on `AIModelCatalog`. During migration:

- Keep existing official catalog rows active.
- Move provider sync behavior to the new discovered table.
- Existing provider-backed `AIModelCatalog` rows can remain as official pool entries if they were already intentionally configured.
- Future provider fetches should not create official catalog rows.

## Open Decisions Resolved

- Add to pool happens only after admin selection.
- Removing from pool is always admin-driven.
- Display names are admin-defined.
- Batch prefixes such as `KK-` are supported for discovered models and official pool models.
- Fetching and testing never automatically delete official model pool rows.

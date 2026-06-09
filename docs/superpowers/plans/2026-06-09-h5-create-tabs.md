# H5 Create Tabs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build sticky `文案 / 图片 / 视频` tabs on the H5 create page, hide the old video mode entry, and add backend endpoints for copy and image generation.

**Architecture:** Add narrow backend schemas and service methods beside the existing creative task API, then update the H5 page to render three tab-specific panels while keeping the existing video submission path fixed to `simple`. Image generation uses the existing per-user image model configuration and stores remote generated image content through the existing local media layer when possible.

**Tech Stack:** FastAPI, Pydantic, httpx, Vue 3 Composition API, Vite, node:test, PowerShell image generation wrapper.

---

## File Map

- Modify `backend/app/schemas/video_task.py`: add request schemas for copy and image generation.
- Modify `backend/app/services/llm_gateway.py`: add copy generation with template-specific system prompts.
- Create `backend/app/services/image_gateway.py`: OpenAI-compatible image generation client.
- Modify `backend/app/services/business_gateway.py`: add `create_copy` and `generate_image` orchestration.
- Modify `backend/app/api/tasks.py`: add `POST /api/create-copy` and `POST /api/generate-image`.
- Create `backend/tests/test_create_assist_api.py`: route-level backend tests with mocked gateways.
- Modify `elderly-video-app/src/api/index.js`: add `createCopy` and `generateImage` helpers.
- Create `elderly-video-app/src/utils/createTabs.js`: tab constants and image payload helper.
- Create `elderly-video-app/test/createTabs.test.mjs`: frontend helper tests.
- Modify `elderly-video-app/src/pages/CreatePage.vue`: add sticky tabs and tab-specific panels.
- Modify `elderly-video-app/src/styles/base.css`: add tab, copy output, and generated image styles consistent with current H5.
- Create `elderly-video-app/public/create-tabs/copy.png` and `elderly-video-app/public/create-tabs/image.png`: generated tab icons.

## Tasks

### Task 1: Backend Schemas And Route Tests

**Files:**
- Modify: `backend/app/schemas/video_task.py`
- Create: `backend/tests/test_create_assist_api.py`
- Later modify: `backend/app/api/tasks.py`

- [ ] **Step 1: Write failing backend route tests**

Create `backend/tests/test_create_assist_api.py` with async tests that call `create_copy` and `generate_image` directly, patch `CTX_USER_ID.get`, and patch `business_gateway_service`.

Expected behaviors:
- `create_copy` passes `user_id`, `text`, and `template_key`.
- `generate_image` rejects empty prompt plus empty images with HTTP 400.
- `generate_image` returns gateway image payload.

- [ ] **Step 2: Run tests and verify RED**

Run: `python -m unittest backend.tests.test_create_assist_api -v`

Expected: import or attribute failure because `CopyCreateIn`, `ImageGenerateIn`, `create_copy`, or `generate_image` does not exist yet.

- [ ] **Step 3: Add schemas and routes**

Add schemas:
- `CopyCreateIn(text: str, template_key: str | None)`
- `ImageGenerateIn(prompt: str | None, images: list[str])`

Add routes:
- `POST /create-copy`
- `POST /generate-image`

Both routes use `DependAuth`. The image route explicitly rejects no prompt and no images with `HTTPException(status_code=400, detail="请输入图片描述或上传参考图")`.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `python -m unittest backend.tests.test_create_assist_api -v`

Expected: all new route tests pass.

### Task 2: Backend Gateway Implementations

**Files:**
- Modify: `backend/app/services/llm_gateway.py`
- Create: `backend/app/services/image_gateway.py`
- Modify: `backend/app/services/business_gateway.py`
- Test: `backend/tests/test_create_assist_api.py`

- [ ] **Step 1: Extend tests for service orchestration**

Add tests that patch `resolve_effective_user_app_config`, `llm_gateway_service.create_copy`, and `image_gateway_service.generate_image`, verifying:
- copy templates are passed through and text is returned;
- image service requires configured image base URL, API key, and model.

- [ ] **Step 2: Run tests and verify RED**

Run: `python -m unittest backend.tests.test_create_assist_api -v`

Expected: failure because service methods and `image_gateway_service` do not exist.

- [ ] **Step 3: Implement minimal services**

In `llm_gateway.py`, add `create_copy(config, text, template_key)` using the existing `_chat` helper with a template-specific Chinese short-video copywriting system prompt.

In `image_gateway.py`, add an OpenAI-compatible client that posts to `/v1/images/generations` with `model`, `prompt`, and optional `image` reference URLs. Extract image URL from common response shapes: `data[0].url`, `data[0].b64_json`, `url`, or `image_url`.

In `business_gateway.py`, add:
- `create_copy(user_id, text, template_key)`
- `generate_image(user_id, prompt, images)`

- [ ] **Step 4: Run backend tests**

Run: `python -m unittest backend.tests.test_create_assist_api -v`

Expected: pass.

### Task 3: Frontend Helpers

**Files:**
- Modify: `elderly-video-app/src/api/index.js`
- Create: `elderly-video-app/src/utils/createTabs.js`
- Create: `elderly-video-app/test/createTabs.test.mjs`

- [ ] **Step 1: Write failing frontend tests**

Add tests for:
- `CREATE_TABS` order is `copy`, `image`, `video`.
- `buildImageCreationPayload({ prompt, uploadedImages })` trims prompt and maps uploaded `path` or `url` into `images`.
- empty image payload reports no creation signal.

- [ ] **Step 2: Run tests and verify RED**

Run: `node elderly-video-app/test/createTabs.test.mjs`

Expected: module not found.

- [ ] **Step 3: Implement helpers and API calls**

Add `createTabs.js` exports:
- `CREATE_TABS`
- `COPY_TEMPLATES`
- `buildImageCreationPayload`
- `hasImageCreationSignal`

Add API helpers:
- `createCopy(data)` posts `/api/create-copy`
- `generateImage(data)` posts `/api/generate-image`

- [ ] **Step 4: Run frontend helper tests**

Run: `node elderly-video-app/test/createTabs.test.mjs`

Expected: pass.

### Task 4: H5 Create Page UI

**Files:**
- Modify: `elderly-video-app/src/pages/CreatePage.vue`
- Modify: `elderly-video-app/src/styles/base.css`

- [ ] **Step 1: Update Vue state**

Add `activeCreateTab`, copy draft state, image draft state, image upload/result state, and handlers:
- `setCreateTab(tabKey)`
- `handleCreateCopy()`
- `handleCopyOutput()`
- `handleCreativeImagesSelected(event)`
- `removeCreativeImage(index)`
- `handleGenerateImage()`

- [ ] **Step 2: Add sticky tab template**

Add a sticky `create-tabbar` above the existing workspace. Each tab button includes an icon image for `文案` and `图片`, and a built-in icon-style mark or existing visual treatment for `视频`.

- [ ] **Step 3: Split panels**

Render:
- copy panel when `activeCreateTab === 'copy'`
- image panel when `activeCreateTab === 'image'`
- existing video panel when `activeCreateTab === 'video'`

Remove the visible mode switch button and do not render `AppSheet` for old modes. Keep `activeMode` fixed to `simple`.

- [ ] **Step 4: Add styles**

Add CSS for sticky tab bar, selected tab state, copy result textarea/action row, generated image preview, and responsive behavior. Reuse existing color variables and button/card classes.

### Task 5: Generated Icons

**Files:**
- Create: `elderly-video-app/public/create-tabs/copy.png`
- Create: `elderly-video-app/public/create-tabs/image.png`

- [ ] **Step 1: Generate copy icon**

Use `C:\Users\dabin\.agents\skills\image-provider-constraint\scripts\gpt_image_2.ps1` with prompt: `soft modern app tab icon for copywriting, document and sparkle motif, no text, transparent-friendly simple shape, matches warm friendly mobile creative app`

- [ ] **Step 2: Generate image icon**

Use the same wrapper with prompt: `soft modern app tab icon for image creation, picture frame and sparkle motif, no text, transparent-friendly simple shape, matches warm friendly mobile creative app`

- [ ] **Step 3: Save assets**

Save the final PNGs under `elderly-video-app/public/create-tabs/` and verify files exist.

### Task 6: Verification

**Files:**
- Validate all changed backend and H5 files.

- [ ] **Step 1: Backend tests**

Run: `python -m unittest backend.tests.test_create_assist_api backend.tests.test_public_workbench_route -v`

Expected: pass.

- [ ] **Step 2: Frontend tests**

Run: `node elderly-video-app/test/createTabs.test.mjs`

Expected: pass.

- [ ] **Step 3: H5 build**

Run: `npm run build` in `elderly-video-app`

Expected: Vite build succeeds.

- [ ] **Step 4: Browser verification**

Start the H5 dev server, open `/app/create`, and verify the tab bar is sticky and the three panels switch cleanly. If auth blocks local manual verification, verify the built asset and static UI code paths and report the auth limitation.

## Self-Review

Spec coverage: the plan covers sticky tabs, hidden old video modes, copy templates/output/copying, image prompt/uploads/result, backend endpoints, generated icons, and verification.

Placeholder scan: no TBD/TODO placeholders remain.

Type consistency: endpoint names are consistently `/api/create-copy` and `/api/generate-image`; frontend helper names match planned Vue handlers.

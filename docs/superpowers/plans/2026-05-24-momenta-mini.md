# Momenta Mini Program Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a standalone WeChat Mini Program client in `momenta-mini/` that mirrors the existing Momenta user-side product flow, supports guest-first entry, and adds WeChat-friendly invite activation while reusing the current FastAPI backend where possible.

**Architecture:** The mini program will be a thin native WeChat client with business logic concentrated in reusable utility and API modules. Authentication will be redesigned around guest browsing, protected-action guards, WeChat-first login, and account/invite fallback flows. The backend will keep legacy account APIs intact while adding a dedicated mini-program WeChat auth layer.

**Tech Stack:** WeChat Mini Program native runtime, JavaScript, WXML/WXSS, Node test runner for pure logic modules

---

### Task 1: Scaffold The Mini Program Project

**Files:**
- Create: `momenta-mini/app.js`
- Create: `momenta-mini/app.json`
- Create: `momenta-mini/app.wxss`
- Create: `momenta-mini/project.config.json`
- Create: `momenta-mini/sitemap.json`
- Create: `momenta-mini/pages/launch/index.js`
- Create: `momenta-mini/pages/launch/index.wxml`
- Create: `momenta-mini/pages/launch/index.wxss`

- [ ] Create the root app config and page registration.
- [ ] Add a launch page that restores session and redirects to login or create.
- [ ] Verify the generated file tree is complete and internally consistent.

### Task 2: Build Shared Foundations

**Files:**
- Create: `momenta-mini/api/request.js`
- Create: `momenta-mini/api/index.js`
- Create: `momenta-mini/utils/storage.js`
- Create: `momenta-mini/utils/format.js`
- Create: `momenta-mini/utils/create-task.js`
- Create: `momenta-mini/stores/auth.js`
- Create: `momenta-mini/tests/create-task.test.js`
- Create: `momenta-mini/tests/storage.test.js`
- Create: `momenta-mini/package.json`

- [ ] Write failing tests for create-mode payload mapping and storage helpers.
- [ ] Implement storage, formatting, and create-task utility modules to satisfy tests.
- [ ] Implement the shared request layer and auth store.
- [ ] Run the tests and confirm the helper layer is green.

### Task 3: Redesign Authentication For Guest Entry And WeChat Binding

**Files:**
- Modify: `backend/app/api/v1/__init__.py`
- Create: `backend/app/api/v1/wechat/__init__.py`
- Create: `backend/app/api/v1/wechat/wechat.py`
- Create: `backend/app/controllers/wechat_auth.py`
- Create: `backend/app/schemas/wechat_auth.py`
- Modify: `backend/app/models/admin.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/core/init_app.py`
- Modify: `momenta-mini/app.js`
- Modify: `momenta-mini/app.json`
- Modify: `momenta-mini/api/index.js`
- Modify: `momenta-mini/stores/auth.js`
- Modify: `momenta-mini/utils/storage.js`
- Create: `momenta-mini/utils/auth-guard.js`
- Create: `momenta-mini/tests/auth-store.test.js`
- Create: `momenta-mini/tests/auth-guard.test.js`
- Create: `momenta-mini/tests/wechat-auth.test.js`
- Create: `momenta-mini/pages/login/index.js`
- Create: `momenta-mini/pages/login/index.wxml`
- Create: `momenta-mini/pages/login/index.wxss`
- Create: `momenta-mini/pages/register/index.js`
- Create: `momenta-mini/pages/register/index.wxml`
- Create: `momenta-mini/pages/register/index.wxss`
- Create: `momenta-mini/pages/forgot-password/index.js`
- Create: `momenta-mini/pages/forgot-password/index.wxml`
- Create: `momenta-mini/pages/forgot-password/index.wxss`

- [ ] Add failing tests for WeChat auth branching, guest session storage, and protected-action guards.
- [ ] Add backend WeChat identity storage and mini-program auth endpoints.
- [ ] Update launch behavior to enter the create tab instead of redirecting to login.
- [ ] Implement a shared auth guard that opens login or activation flows only for protected actions.
- [ ] Redesign auth pages around WeChat quick login, existing-account bind, and invite activation.
- [ ] Verify guest-to-auth-to-return navigation works conceptually from code paths.

### Task 4: Make Create Workbench Guest-Aware

**Files:**
- Modify: `momenta-mini/pages/create/index.js`
- Modify: `momenta-mini/pages/create/index.wxml`
- Modify: `momenta-mini/pages/create/index.wxss`
- Create: `momenta-mini/utils/media.js`
- Create: `momenta-mini/utils/voice.js`

- [ ] Keep create tab browseable as a guest.
- [ ] Gate submission and protected AI actions through the shared auth guard.
- [ ] Preserve existing mode switching and upload flows for logged-in users.
- [ ] Verify successful auth resumes the original create action.

### Task 5: Make History Guest-Aware

**Files:**
- Modify: `momenta-mini/pages/history/index.js`
- Modify: `momenta-mini/pages/history/index.wxml`
- Modify: `momenta-mini/pages/history/index.wxss`

- [ ] Show a guest empty state instead of forcing login.
- [ ] Gate history loading and protected actions through the shared auth guard.
- [ ] Keep list, summary, polling, retry, delete, and preview behaviors unchanged after auth.

### Task 6: Make Me/Settings And Secondary Pages Guest-Aware

**Files:**
- Modify: `momenta-mini/pages/settings/index.js`
- Modify: `momenta-mini/pages/settings/index.wxml`
- Modify: `momenta-mini/pages/settings/index.wxss`
- Create: `momenta-mini/pages/invite/index.js`
- Create: `momenta-mini/pages/invite/index.wxml`
- Create: `momenta-mini/pages/invite/index.wxss`
- Create: `momenta-mini/pages/recharge/index.js`
- Create: `momenta-mini/pages/recharge/index.wxml`
- Create: `momenta-mini/pages/recharge/index.wxss`
- Create: `momenta-mini/pages/profile/index.js`
- Create: `momenta-mini/pages/profile/index.wxml`
- Create: `momenta-mini/pages/profile/index.wxss`
- Create: `momenta-mini/pages/change-password/index.js`
- Create: `momenta-mini/pages/change-password/index.wxml`
- Create: `momenta-mini/pages/change-password/index.wxss`

- [ ] Show guest-mode benefit content and login entry in the me tab.
- [ ] Gate invite, recharge, profile, and password routes through the shared auth guard.
- [ ] Keep invite overview, recharge entry, profile editing, password change, release info, and logout for logged-in users.

### Task 7: Implement Preview, Download, And Save

**Files:**
- Create: `momenta-mini/pages/video-preview/index.js`
- Create: `momenta-mini/pages/video-preview/index.wxml`
- Create: `momenta-mini/pages/video-preview/index.wxss`
- Create: `momenta-mini/utils/download.js`

- [ ] Implement preview page for remote video playback.
- [ ] Implement download via backend task-download endpoint.
- [ ] Implement save-to-album flow when platform permissions allow it.

### Task 8: Verification And Documentation

**Files:**
- Modify: `README.md`
- Create: `momenta-mini/README.md`

- [ ] Run mini-program helper tests.
- [ ] Run backend verification for the new WeChat auth layer as far as local tooling allows.
- [ ] Inspect generated mini-program file structure.
- [ ] Document how to configure and run `momenta-mini`.
- [ ] Summarize mini-program-specific auth differences versus Flutter/H5.

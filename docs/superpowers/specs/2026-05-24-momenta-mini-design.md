# Momenta Mini Program Design

> Scope: Build a new WeChat Mini Program client under `momenta-mini/` that reuses the existing FastAPI backend and mirrors the current user-side product flow from Flutter App and H5.

## Goal

Create a standalone WeChat Mini Program named `momenta-mini` that reproduces the current user-facing business capabilities of Momenta: authentication, AI video creation, task history, invite center, recharge entry, profile management, release information, and video preview/download workflows.

## Product Boundary

The mini program is a new user client only. It will not replace:

- The FastAPI backend in `backend/`
- The H5 client in `elderly-video-app/`
- The Flutter client in `lib/`
- The admin console in `frontend/`

The mini program must reuse the existing backend APIs and business rules as-is whenever possible.

## Source Of Truth

The mini program should follow these precedence rules:

1. Backend APIs and payloads are the business source of truth.
2. H5 is the preferred reference for page flow, field mapping, and lightweight client behavior.
3. Flutter is the preferred reference for device-adjacent features such as recording, media preview, and save/download flows.

## User Features In Scope

### Authentication

- Guest-first homepage entry
- Deferred auth for protected actions
- WeChat-first login for mini program users
- Existing account login and WeChat binding for migrated users
- Invite-code activation for new WeChat users
- Forgot password for existing account users
- Change password
- Edit current profile
- Restore token and current user on app launch

### Create Workbench

- Load workbench manifest from `/api/create-workbench`
- Support `simple`, `starter`, and `custom` creation modes
- Text input
- AI text correction
- AI prompt generation
- Image upload
- Reference video upload
- Voice transcription through backend `/api/voice/transcribe`
- Duration selection
- Task submission
- Polling current task status
- Result preview

### History

- List tasks
- Filter by `all`, `completed`, `processing`, `failed`
- Poll processing tasks
- Retry failed task
- Delete single task
- Clear all tasks
- Download completed video

### Settings / Me

- Display current user profile
- Show points balance and per-video cost
- Invite center
- Recharge entry
- Release information
- Logout

## Mini Program Auth Redesign

The mini program must not copy the existing H5 and App startup behavior of forcing login before the user can see any content. The new mini-program-specific auth model is:

1. Open the mini program and enter the create tab directly.
2. Keep the three primary tabs visible in guest mode.
3. Allow users to browse create, history, and me surfaces as a guest.
4. Only trigger login when the user attempts a protected action such as generating a video, viewing history details, opening invite center, or entering recharge.

Protected auth should use a dual-path model:

- Primary path: WeChat quick login.
- Compatibility path: existing username/password login plus WeChat binding.
- New-user activation path: WeChat login followed by invite-code activation.

This means mini program auth is no longer equivalent to the current `/api/v1/base/access_token` and `/api/v1/base/register` flow. The backend needs a mini-program-specific auth layer that can represent:

- a WeChat identity that is already bound to a platform user
- a WeChat identity that is not yet activated
- an existing platform user that wants to bind WeChat after account login

## Backend Extension Strategy

To preserve compatibility with H5 and Flutter, the current account/password and invite registration APIs remain in place. The mini program adds a new WeChat auth surface:

- `/api/v1/wechat/auth/login`
- `/api/v1/wechat/auth/bind-account`
- `/api/v1/wechat/auth/activate-invite`
- `/api/v1/wechat/auth/profile` if needed for later expansion

The recommended storage model is a dedicated WeChat identity table instead of packing WeChat-only fields directly into the existing `user` table. This keeps the old clients stable and makes binding status explicit.

## Guest UX Rules

Guest mode behavior should be intentionally useful rather than blocked:

- Create tab: show mode switching, template examples, prompt input, and feature explanation, but gate task submission and protected AI actions.
- History tab: show a guest empty state with a call to login to view records.
- Me tab: show product benefits, login entry, and FAQ-style content; after login it becomes the real account center.

When auth succeeds, the mini program should return the user to the exact action they were trying to perform instead of sending them to a generic home page.

## Out Of Scope For First Pass

- Mini Program payment execution flow beyond showing recharge products/orders/entry
- Full parity with Android APK installation/update behavior
- Admin-side capabilities
- Full WeChat payment flow

## Architecture

The mini program should be organized as a thin client over the existing backend. Business mapping logic should live in reusable JavaScript utility modules so that request building, response normalization, status formatting, and storage rules stay testable and decoupled from WeChat page files.

The app should use native WeChat app/page lifecycles plus a lightweight store layer built from shared singletons in `utils/` and `stores/` rather than introducing a heavy framework. The goal is predictable platform-native behavior and straightforward debugging.

## Project Structure

The new client should live entirely under `momenta-mini/`.

Planned top-level structure:

- `momenta-mini/app.js`: global bootstrapping and session restore
- `momenta-mini/app.json`: page registration and navigation
- `momenta-mini/app.wxss`: shared app styles
- `momenta-mini/project.config.json`: WeChat devtools config
- `momenta-mini/sitemap.json`: mini program sitemap
- `momenta-mini/api/`: HTTP client and endpoint wrappers
- `momenta-mini/utils/`: formatting, storage, request payload building, file helpers
- `momenta-mini/stores/`: auth/app state singletons
- `momenta-mini/components/`: reusable UI components
- `momenta-mini/pages/`: page implementations
- `momenta-mini/tests/`: Node-based tests for pure logic modules

## Page Map

- `pages/launch/index`: startup gate and redirect
- `pages/login/index`
- `pages/register/index`
- `pages/forgot-password/index`
- `pages/create/index`
- `pages/history/index`
- `pages/settings/index`
- `pages/invite/index`
- `pages/recharge/index`
- `pages/profile/index`
- `pages/change-password/index`
- `pages/video-preview/index`

## Navigation Model

The mini program should mimic the existing three primary user areas:

- Create
- History
- Settings

These should be implemented as tab pages if possible, with secondary pages for invite, recharge, profile, password, and preview.

## API Integration

The mini program should wrap the same endpoints already used by H5:

- `/api/v1/base/access_token`
- `/api/v1/base/register`
- `/api/v1/base/userinfo`
- `/api/v1/base/forgot_password`
- `/api/v1/base/change_password`
- `/api/v1/base/update_profile`
- `/api/create-workbench`
- `/api/correct-text`
- `/api/generate-prompt`
- `/api/upload-images`
- `/api/upload-reference-video`
- `/api/voice/transcribe`
- `/api/tasks`
- `/api/starter-tasks`
- `/api/custom-tasks`
- `/api/tasks/{id}`
- `/api/tasks/summary`
- `/api/tasks/{id}/retry`
- `/api/tasks/{id}`
- `/api/tasks`
- `/api/invite/overview`
- `/api/points/summary`
- `/api/points/transactions`
- `/api/recharge/products`
- `/api/recharge/orders`
- `/api/app/releases/latest`

## Data And State Strategy

Persistent state:

- token
- current user
- latest release snapshot

Transient page state:

- create form
- uploaded image metadata
- current task
- history list
- invite overview
- recharge data

Storage should use WeChat local storage APIs and match H5 naming semantics where practical.

## Platform Mapping

H5 / Flutter capability to Mini Program mapping:

- Local storage -> `wx.getStorageSync` / `wx.setStorageSync`
- HTTP -> `wx.request` / `wx.uploadFile` / `wx.downloadFile`
- Audio capture -> `wx.getRecorderManager`
- Video preview -> page-level `video` component
- Save video -> `wx.saveVideoToPhotosAlbum`
- Clipboard -> `wx.setClipboardData`
- File temp paths -> WeChat temp file system

## Error Handling

All network wrappers should normalize backend envelope failures into one readable `message` field. Pages should only consume normalized error objects and should avoid parsing raw backend payloads directly.

Insufficient points, auth expiration, upload failure, and unsupported save/download capabilities should receive special-case user messaging because they are central to the product flow.

## Verification Strategy

We should verify in layers:

1. Pure logic module tests in `momenta-mini/tests/`
2. Static configuration validation by reading generated project files
3. Manual flow validation against the current backend

The initial automated test focus should cover:

- create task payload mapping
- mode defaults
- points gating
- response/status formatting
- storage helpers

## Delivery Strategy

Build the mini program incrementally:

1. Scaffold app shell and config
2. Add API and storage foundations
3. Implement auth flow
4. Implement create workbench
5. Implement history flow
6. Implement settings/invite/recharge flow
7. Add preview/download/save support
8. Run verification and document usage

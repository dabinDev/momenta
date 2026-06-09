# H5 Create Tabs Design

## Goal

Refactor the H5 create page into three sticky top-level creation tabs: `文案`, `图片`, and `视频`. The old video sub-mode entry (`简单 / 入门 / 自定义`) is hidden, and the video tab keeps the existing default video creation flow.

## User Experience

The create page shows a sticky segmented tab bar near the top of `/app/create`. The tab bar uses the same soft card surface, rounded controls, spacing, and accent colors already used by the H5 app. Switching tabs preserves drafts so users can move between `文案`, `图片`, and `视频` without losing typed content or selected images.

`视频` is the default tab. It keeps the current simple video workflow: content input, AI correction, prompt generation, prompt textarea, reference image upload, duration selection, submit button, and task result panel. The existing mode switch button and sheet are hidden from users.

`文案` shows one input textarea, a compact template selector, an AI generate button, and a long output textarea. Initial templates are `带货`, `介绍`, `祝福`, and `口播`. The generated output can be copied with one button. Empty input blocks generation with a toast. Loading disables generation controls.

`图片` shows a short prompt textarea, an optional reference image uploader with a maximum of three images, a generate button, and a generated image preview area below. The reference upload should visually match the existing upload grid. Empty prompt and no images blocks generation because the backend needs at least one creation signal. Loading disables generation controls.

## Backend

Add two authenticated H5-facing endpoints under the existing creative task API:

- `POST /api/create-copy`
  - Request: `{ "text": string, "template_key": string | null }`
  - Response data: `{ "text": string, "template_key": string | null }`
  - Uses the existing LLM configuration for the current user.

- `POST /api/generate-image`
  - Request: `{ "prompt": string | null, "images": string[] }`
  - Response data: `{ "image_url": string, "images": string[] }`
  - Uses the configured image generation service for the current user.

The image endpoint should accept uploaded reference image paths from the existing `/api/upload-images` endpoint. It should return a displayable local or remote URL. If the image service is not configured, it should return a clear 502 message.

## Frontend

Add API helpers in `elderly-video-app/src/api/index.js` for the two new endpoints. Extend `CreatePage.vue` with `activeCreateTab`, separate draft state for copy and image creation, and tab-specific handlers. Keep the existing video state and submit logic intact.

The visual treatment should stay consistent with the current H5 create page:

- Reuse `surface-card`, `section-head`, `field`, `secondary-btn`, `primary-btn`, `chip-row`, `upload-grid`, and `upload-tile` patterns.
- Use compact icon+label tab buttons.
- Make the tab bar sticky without covering page content.
- Avoid new color themes that compete with the app palette.

## Icons

Generate two raster PNG assets for the new `文案` and `图片` tabs using Image Gen. Save them inside the H5 public assets, for example:

- `elderly-video-app/public/create-tabs/copy.png`
- `elderly-video-app/public/create-tabs/image.png`

The icons should be small, readable at tab size, visually compatible with the existing soft modern app style, and not contain text.

## Testing

Backend tests cover:

- Copy endpoint rejects empty text through schema validation.
- Copy endpoint calls the business gateway with the selected template and returns generated text.
- Image endpoint rejects requests with neither prompt nor reference images.
- Image endpoint returns the generated image URL when the gateway succeeds.

Frontend tests cover pure helper behavior where practical:

- Copy/image API helper request shapes.
- Any extracted tab/image payload helper logic.

Manual verification covers:

- `/app/create` defaults to the `视频` tab.
- Top tab bar sticks while scrolling.
- Switching tabs preserves drafts.
- `文案` can generate and copy text.
- `图片` can upload up to three reference images and render a generated result.
- `视频` still creates video tasks using the existing default flow.

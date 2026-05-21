import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  activePromptTemplateKeyFor,
  applyCreateModeDefaults,
  buildCreateTaskPayload,
  canConsumePointsBeforeCreate,
} from '../src/utils/createTaskPayload.js'

const workbench = {
  durations: [5, 10, 20],
  prompt_templates: [
    { key: 'prompt-default', is_default: true },
    { key: 'prompt-festival' },
  ],
  video_templates: [
    { key: 'simple-template', is_default: true, default_duration: 10 },
    { key: 'starter-template' },
    { key: 'custom-template', default_duration: 20 },
  ],
  modes: [
    { code: 'simple', default_video_template_key: 'simple-template' },
    { code: 'starter', default_video_template_key: 'starter-template' },
    {
      code: 'custom',
      default_prompt_template_key: 'prompt-festival',
      default_video_template_key: 'custom-template',
    },
  ],
}

test('simple task keeps raw and polished text like the App', () => {
  const payload = buildCreateTaskPayload({
    modeCode: 'simple',
    form: {
      inputText: '校准后的文案',
      prompt: 'english prompt',
      duration: 10,
      selectedPromptTemplateKey: 'prompt-festival',
      selectedVideoTemplateKey: 'simple-template',
    },
    uploadedImages: [{ path: '/media/a.png' }],
    referenceVideo: {},
    workbench,
    correctionDraft: {
      rawText: '原始文案',
      correctedText: '校准后的文案',
    },
  })

  assert.equal(payload.input_text, '原始文案')
  assert.equal(payload.polished_text, '校准后的文案')
  assert.equal(payload.prompt_template_key, undefined)
  assert.equal(payload.video_template_key, 'simple-template')
})

test('starter task uses starter mode default video template and no prompt template', () => {
  const payload = buildCreateTaskPayload({
    modeCode: 'starter',
    form: {
      inputText: '补充说明',
      prompt: 'starter prompt',
      referenceLink: 'https://example.com/video',
      duration: 5,
      selectedPromptTemplateKey: 'prompt-festival',
      selectedVideoTemplateKey: 'simple-template',
    },
    uploadedImages: [{ url: '/media/a.png' }],
    referenceVideo: {},
    workbench,
    correctionDraft: {},
  })

  assert.equal(payload.prompt_template_key, undefined)
  assert.equal(payload.video_template_key, 'starter-template')
  assert.equal(payload.reference_link, 'https://example.com/video')
  assert.equal(payload.supplemental_text, '补充说明')
})

test('custom task sends prompt template, selected video template, and reference video', () => {
  const payload = buildCreateTaskPayload({
    modeCode: 'custom',
    form: {
      inputText: '自定义说明',
      prompt: 'custom prompt',
      referenceLink: 'https://example.com/video',
      duration: 20,
      selectedPromptTemplateKey: '',
      selectedVideoTemplateKey: 'custom-template',
    },
    uploadedImages: [{ url: '/media/a.png' }],
    referenceVideo: { url: '/media/reference.mp4' },
    workbench,
    correctionDraft: {},
  })

  assert.equal(payload.prompt_template_key, 'prompt-festival')
  assert.equal(payload.video_template_key, 'custom-template')
  assert.equal(payload.reference_video_path, '/media/reference.mp4')
})

test('only custom mode uses active prompt templates', () => {
  assert.equal(activePromptTemplateKeyFor(workbench, 'simple', 'prompt-festival'), undefined)
  assert.equal(activePromptTemplateKeyFor(workbench, 'starter', 'prompt-festival'), undefined)
  assert.equal(activePromptTemplateKeyFor(workbench, 'custom', ''), 'prompt-festival')
})

test('mode defaults follow backend manifest durations and template defaults', () => {
  const next = applyCreateModeDefaults({
    workbench,
    modeCode: 'custom',
    form: {
      duration: 7,
      selectedPromptTemplateKey: '',
      selectedVideoTemplateKey: '',
    },
  })

  assert.equal(next.duration, 20)
  assert.equal(next.selectedPromptTemplateKey, 'prompt-festival')
  assert.equal(next.selectedVideoTemplateKey, 'custom-template')
})

test('point guard redirects to recharge only when payment is enabled', () => {
  assert.deepEqual(
    canConsumePointsBeforeCreate({
      pointsEnabled: true,
      pointsBalance: 2,
      videoGenerationCost: 10,
      rechargeEnabled: true,
      paymentEnabled: true,
    }),
    { ok: false, reason: 'recharge' }
  )
  assert.deepEqual(
    canConsumePointsBeforeCreate({
      pointsEnabled: true,
      pointsBalance: 2,
      videoGenerationCost: 10,
      rechargeEnabled: false,
      paymentEnabled: false,
    }),
    { ok: false, reason: 'disabled' }
  )
})

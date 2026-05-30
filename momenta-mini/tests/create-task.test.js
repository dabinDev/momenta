const test = require('node:test')
const assert = require('node:assert/strict')

const {
  CREATE_MODES,
  activePromptTemplateKeyFor,
  applyCreateModeDefaults,
  buildCreateTaskPayload,
  canConsumePointsBeforeCreate,
} = require('../utils/create-task')

const workbench = {
  prompt_templates: [
    { key: 'prompt-default', is_default: true },
  ],
  video_templates: [
    { key: 'video-default', is_default: true, default_duration: 10 },
    { key: 'starter-video', default_duration: 20 },
  ],
  modes: [
    {
      code: 'starter',
      default_video_template_key: 'starter-video',
    },
    {
      code: 'custom',
      default_prompt_template_key: 'prompt-default',
      default_video_template_key: 'video-default',
    },
  ],
  durations: [5, 10, 20],
}

test('applyCreateModeDefaults uses starter defaults and template duration', () => {
  const next = applyCreateModeDefaults({
    workbench,
    modeCode: CREATE_MODES.starter,
    form: {
      duration: 5,
      selectedPromptTemplateKey: '',
      selectedVideoTemplateKey: '',
    },
  })

  assert.equal(next.selectedVideoTemplateKey, 'starter-video')
  assert.equal(next.duration, 20)
})

test('activePromptTemplateKeyFor returns undefined outside custom mode', () => {
  assert.equal(activePromptTemplateKeyFor(workbench, CREATE_MODES.simple, ''), undefined)
})

test('buildCreateTaskPayload maps custom mode payload correctly', () => {
  const payload = buildCreateTaskPayload({
    modeCode: CREATE_MODES.custom,
    form: {
      inputText: '原始文案',
      prompt: 'prompt',
      referenceLink: 'https://example.com/video',
      duration: 10,
      selectedPromptTemplateKey: '',
      selectedVideoTemplateKey: 'video-default',
    },
    uploadedImages: [{ path: '/tmp/a.png' }],
    referenceVideo: { url: '/media/reference.mp4' },
    workbench,
    correctionDraft: {},
  })

  assert.deepEqual(payload, {
    task_source: 'mini',
    input_text: '原始文案',
    images: ['/tmp/a.png'],
    duration: 10,
    prompt: 'prompt',
    prompt_template_key: 'prompt-default',
    video_template_key: 'video-default',
    reference_link: 'https://example.com/video',
    reference_video_path: '/media/reference.mp4',
    supplemental_text: '原始文案',
  })
})

test('canConsumePointsBeforeCreate blocks and suggests recharge when enabled', () => {
  const result = canConsumePointsBeforeCreate({
    pointsEnabled: true,
    videoGenerationCost: 10,
    pointsBalance: 0,
    rechargeEnabled: true,
    paymentEnabled: true,
  })

  assert.deepEqual(result, {
    ok: false,
    reason: 'recharge',
  })
})

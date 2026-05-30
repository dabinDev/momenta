const CREATE_MODES = {
  simple: 'simple',
  starter: 'starter',
  custom: 'custom',
}

function normalizeNullableText(value) {
  const normalized = String(value ?? '').trim()
  return normalized ? normalized : undefined
}

function getModeConfig(workbench, modeCode) {
  const modes = Array.isArray(workbench && workbench.modes) ? workbench.modes : []
  const normalizedCode = String(modeCode || '').trim().toLowerCase()
  return modes.find((item) => String(item && item.code || '').trim().toLowerCase() === normalizedCode) || null
}

function getDefaultTemplateKey(templates) {
  const items = Array.isArray(templates) ? templates : []
  const defaultItem = items.find((item) => item && item.is_default)
  return (defaultItem && defaultItem.key) || (items[0] && items[0].key) || ''
}

function getModeDefaultPromptTemplateKey(workbench, modeCode) {
  const config = getModeConfig(workbench, modeCode)
  return (config && config.default_prompt_template_key) || ''
}

function getModeDefaultVideoTemplateKey(workbench, modeCode) {
  const config = getModeConfig(workbench, modeCode)
  return (config && config.default_video_template_key) || ''
}

function supportsPromptTemplate(modeCode) {
  return modeCode === CREATE_MODES.custom
}

function activePromptTemplateKeyFor(workbench, modeCode, selectedPromptTemplateKey) {
  if (!supportsPromptTemplate(modeCode)) {
    return undefined
  }
  return (
    normalizeNullableText(selectedPromptTemplateKey) ||
    normalizeNullableText(getModeDefaultPromptTemplateKey(workbench, modeCode)) ||
    normalizeNullableText(getDefaultTemplateKey(workbench && workbench.prompt_templates))
  )
}

function applyCreateModeDefaults(options) {
  const workbench = options.workbench
  const modeCode = options.modeCode
  const form = options.form
  const next = Object.assign({}, form)
  const durations = Array.isArray(workbench && workbench.durations) && workbench.durations.length
    ? workbench.durations
    : [5, 10, 20]
  if (!durations.includes(next.duration)) {
    next.duration = durations[0]
  }

  const customPromptDefault =
    getModeDefaultPromptTemplateKey(workbench, CREATE_MODES.custom) ||
    getDefaultTemplateKey(workbench && workbench.prompt_templates)
  if (supportsPromptTemplate(modeCode)) {
    next.selectedPromptTemplateKey =
      getModeDefaultPromptTemplateKey(workbench, modeCode) ||
      next.selectedPromptTemplateKey ||
      customPromptDefault
  } else {
    next.selectedPromptTemplateKey = next.selectedPromptTemplateKey || customPromptDefault
  }

  const videoTemplates = Array.isArray(workbench && workbench.video_templates) ? workbench.video_templates : []
  const firstVideoTemplateKey = getDefaultTemplateKey(videoTemplates)
  const modeVideoDefault = getModeDefaultVideoTemplateKey(workbench, modeCode)
  if (modeCode === CREATE_MODES.starter) {
    next.selectedVideoTemplateKey = modeVideoDefault || next.selectedVideoTemplateKey || firstVideoTemplateKey
  } else {
    next.selectedVideoTemplateKey = next.selectedVideoTemplateKey || modeVideoDefault || firstVideoTemplateKey
  }

  const selectedTemplate = videoTemplates.find((item) => item && item.key === next.selectedVideoTemplateKey)
  if (selectedTemplate && selectedTemplate.default_duration && durations.includes(selectedTemplate.default_duration)) {
    next.duration = selectedTemplate.default_duration
  }
  return next
}

function canConsumePointsBeforeCreate(user) {
  if (!user || !user.pointsEnabled) {
    return { ok: true, reason: '' }
  }

  const cost = Number(user.videoGenerationCost || 0)
  const balance = Number(user.pointsBalance || 0)
  if (cost <= 0 || balance >= cost) {
    return { ok: true, reason: '' }
  }

  if (user.rechargeEnabled && user.paymentEnabled) {
    return { ok: false, reason: 'recharge' }
  }
  return { ok: false, reason: 'disabled' }
}

function stripUndefined(value) {
  return Object.fromEntries(Object.entries(value).filter((entry) => entry[1] !== undefined))
}

function buildCreateTaskPayload(options) {
  const mode = options.modeCode || CREATE_MODES.simple
  const form = options.form || {}
  const uploadedImages = Array.isArray(options.uploadedImages) ? options.uploadedImages : []
  const referenceVideo = options.referenceVideo || {}
  const workbench = options.workbench
  const correctionDraft = options.correctionDraft || {}

  const images = uploadedImages
    .map((item) => item && (item.path || item.url))
    .filter(Boolean)
  const currentInputText = String(form.inputText || '').trim()
  const correctedText =
    correctionDraft.correctedText && currentInputText === correctionDraft.correctedText
      ? correctionDraft.correctedText
      : ''
  const rawInputText = correctedText ? correctionDraft.rawText : currentInputText

  const base = {
    task_source: 'mini',
    input_text: normalizeNullableText(rawInputText),
    images,
    duration: form.duration,
  }

  if (mode === CREATE_MODES.starter) {
    return stripUndefined({
      ...base,
      prompt: normalizeNullableText(form.prompt),
      reference_link: normalizeNullableText(form.referenceLink),
      video_template_key: normalizeNullableText(getModeDefaultVideoTemplateKey(workbench, CREATE_MODES.starter)),
      supplemental_text: normalizeNullableText(currentInputText),
    })
  }

  if (mode === CREATE_MODES.custom) {
    return stripUndefined({
      ...base,
      prompt: normalizeNullableText(form.prompt),
      prompt_template_key: activePromptTemplateKeyFor(workbench, CREATE_MODES.custom, form.selectedPromptTemplateKey),
      video_template_key: normalizeNullableText(form.selectedVideoTemplateKey),
      reference_link: normalizeNullableText(form.referenceLink),
      reference_video_path: normalizeNullableText(referenceVideo.url),
      supplemental_text: normalizeNullableText(currentInputText),
    })
  }

  return stripUndefined({
    ...base,
    polished_text: normalizeNullableText(correctedText),
    prompt: normalizeNullableText(form.prompt),
    video_template_key: normalizeNullableText(form.selectedVideoTemplateKey),
  })
}

module.exports = {
  CREATE_MODES,
  normalizeNullableText,
  getModeConfig,
  getDefaultTemplateKey,
  getModeDefaultPromptTemplateKey,
  getModeDefaultVideoTemplateKey,
  supportsPromptTemplate,
  activePromptTemplateKeyFor,
  applyCreateModeDefaults,
  canConsumePointsBeforeCreate,
  buildCreateTaskPayload,
}

const test = require('node:test')
const assert = require('node:assert/strict')

function createWxStub() {
  return {
    _storage: new Map(),
    _calls: [],
    _modalConfirm: true,
    getStorageSync(key) {
      return this._storage.get(key)
    },
    setStorageSync(key, value) {
      this._storage.set(key, value)
    },
    removeStorageSync(key) {
      this._storage.delete(key)
    },
    request() {},
    uploadFile() {},
    chooseMedia() {},
    getRecorderManager() {
      return {
        onStop() {},
        offStop() {},
        onError() {},
        offError() {},
        start() {},
        stop() {},
      }
    },
    showToast(payload) {
      this._calls.push({ fn: 'showToast', payload })
    },
    showModal(payload) {
      this._calls.push({ fn: 'showModal', payload })
      if (payload && typeof payload.success === 'function') {
        payload.success({ confirm: this._modalConfirm, cancel: !this._modalConfirm })
      }
    },
    navigateTo(payload) {
      this._calls.push({ fn: 'navigateTo', payload })
    },
    switchTab(payload) {
      this._calls.push({ fn: 'switchTab', payload })
    },
  }
}

function attachSetData(config) {
  return Object.assign({}, config, {
    setData(patch) {
      this.data = Object.assign({}, this.data, patch)
    },
  })
}

function createPage(modulePath) {
  let pageConfig = null
  global.Page = (config) => {
    pageConfig = attachSetData(config)
    return pageConfig
  }
  delete require.cache[require.resolve(modulePath)]
  require(modulePath)
  return pageConfig
}

test('create page guest submit should preserve full draft before login', async () => {
  global.wx = createWxStub()
  global.getApp = () => ({ globalData: { apiBaseUrl: 'https://memo.cylonai.cn' } })
  delete require.cache[require.resolve('../stores/auth')]

  const authStore = require('../stores/auth')
  authStore.logout()

  const page = createPage('../pages/create/index.js')
  page.setData({
    activeMode: 'custom',
    form: {
      inputText: 'test input',
      prompt: 'prompt',
      referenceLink: 'https://example.com/reference',
      duration: 5,
      selectedPromptTemplateKey: 'prompt-template-a',
      selectedVideoTemplateKey: 'video-template-a',
    },
    uploadedImages: [{ path: '/tmp/a.png' }, { path: '/tmp/b.png' }],
    referenceVideo: {
      url: 'https://memo.cylonai.cn/media/reference.mp4',
      name: 'reference.mp4',
    },
  })

  const submitPromise = page.submitTask.call(page)

  assert.equal(authStore.getPendingAction().action, 'submit-task')
  assert.equal(page.data.quickAuthSheet.visible, true)
  assert.equal(page.data.quickAuthSheet.title, '快捷登录')
  assert.deepEqual(authStore.getPendingAction().payload, {
    mode: 'custom',
    draft: {
      inputText: 'test input',
      prompt: 'prompt',
      referenceLink: 'https://example.com/reference',
      duration: 5,
      selectedPromptTemplateKey: 'prompt-template-a',
      selectedVideoTemplateKey: 'video-template-a',
      uploadedImages: [{ path: '/tmp/a.png' }, { path: '/tmp/b.png' }],
      referenceVideo: {
        url: 'https://memo.cylonai.cn/media/reference.mp4',
        name: 'reference.mp4',
      },
    },
  })
  assert.equal(global.wx._calls.length, 0)

  page.confirmQuickAuthSheet.call(page)
  await submitPromise

  assert.deepEqual(global.wx._calls[0], {
    fn: 'navigateTo',
    payload: {
      url: '/pages/login/index',
    },
  })
})

test('create page guest transcribe should prompt quick login before action', async () => {
  global.wx = createWxStub()
  global.getApp = () => ({ globalData: { apiBaseUrl: 'https://memo.cylonai.cn' } })
  delete require.cache[require.resolve('../stores/auth')]

  const authStore = require('../stores/auth')
  authStore.logout()

  const page = createPage('../pages/create/index.js')

  const transcribePromise = page.transcribeVoice.call(page)

  assert.equal(authStore.getPendingAction().action, 'transcribe-voice')
  assert.equal(page.data.quickAuthSheet.visible, true)
  assert.deepEqual(authStore.getPendingAction().payload, {
    draft: {
      inputText: '',
      prompt: '',
      referenceLink: '',
      duration: 5,
      selectedPromptTemplateKey: '',
      selectedVideoTemplateKey: '',
      uploadedImages: [],
      referenceVideo: {
        url: '',
        name: '',
      },
    },
  })
  assert.equal(global.wx._calls.length, 0)

  page.confirmQuickAuthSheet.call(page)
  await transcribePromise

  assert.deepEqual(global.wx._calls[0], {
    fn: 'navigateTo',
    payload: {
      url: '/pages/login/index',
    },
  })
})

test('create page restores draft after quick login for custom mode', () => {
  global.wx = createWxStub()
  global.getApp = () => ({ globalData: { apiBaseUrl: 'https://memo.cylonai.cn' } })
  delete require.cache[require.resolve('../stores/auth')]

  const page = createPage('../pages/create/index.js')
  page.setData({
    workbench: {
      durations: [5, 10, 20],
      modes: [
        { code: 'simple', label: 'simple' },
        { code: 'custom', label: 'custom' },
      ],
      prompt_templates: [{ key: 'prompt-template-default', is_default: true }],
      video_templates: [
        { key: 'video-template-default', is_default: true, default_duration: 5 },
      ],
    },
    modes: [
      { code: 'simple', label: 'simple' },
      { code: 'custom', label: 'custom' },
    ],
    activeMode: 'simple',
    uploadedImages: [],
    referenceVideo: {
      url: '',
      name: '',
    },
    form: {
      inputText: '',
      prompt: '',
      referenceLink: '',
      duration: 5,
      selectedPromptTemplateKey: '',
      selectedVideoTemplateKey: '',
    },
  })

  page.pendingPostAuthAction = {
    source: 'create',
    action: 'submit-task',
    route: '/pages/create/index',
    payload: {
      mode: 'custom',
      draft: {
        inputText: 'restored input text',
        prompt: 'restored prompt',
        referenceLink: 'https://example.com/restored',
        duration: 10,
        selectedPromptTemplateKey: 'prompt-template-a',
        selectedVideoTemplateKey: 'video-template-a',
        uploadedImages: [{ path: '/tmp/a.png' }, { path: '/tmp/b.png' }],
        referenceVideo: {
          url: 'https://memo.cylonai.cn/media/restored.mp4',
          name: 'restored.mp4',
        },
      },
    },
  }

  page.applyPostAuthAction.call(page)

  assert.equal(page.data.activeMode, 'custom')
  assert.deepEqual(page.data.uploadedImages, [{ path: '/tmp/a.png' }, { path: '/tmp/b.png' }])
  assert.deepEqual(page.data.referenceVideo, {
    url: 'https://memo.cylonai.cn/media/restored.mp4',
    name: 'restored.mp4',
  })
  assert.equal(page.data.form.inputText, 'restored input text')
  assert.equal(page.data.form.prompt, 'restored prompt')
  assert.equal(page.data.form.referenceLink, 'https://example.com/restored')
  assert.equal(page.data.form.duration, 10)
  assert.equal(page.data.form.selectedPromptTemplateKey, 'prompt-template-a')
  assert.equal(page.data.form.selectedVideoTemplateKey, 'video-template-a')
  assert.equal(page.pendingPostAuthAction, null)
})

test('create page submits simple task for logged-in user and stores current task', async () => {
  const calls = []
  global.wx = createWxStub()
  global.getApp = () => ({ globalData: { apiBaseUrl: 'https://memo.cylonai.cn' } })
  global.setInterval = () => 1
  global.clearInterval = () => {}
  delete require.cache[require.resolve('../stores/auth')]

  const authStore = require('../stores/auth')
  authStore.hydrate = () => {}
  authStore.getToken = () => 'jwt-token'
  authStore.getUser = () => ({
    pointsEnabled: true,
    videoGenerationCost: 10,
    pointsBalance: 100,
    rechargeEnabled: true,
    paymentEnabled: true,
  })
  authStore.fetchCurrentUser = async () => {
    calls.push('refresh-user')
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.createSimpleTask = async (payload) => {
    calls.push({ type: 'create', payload })
    return {
      id: 88,
      status: 'queued',
      prompt: payload.prompt,
      duration: payload.duration,
      points_cost: 10,
    }
  }

  const page = createPage('../pages/create/index.js')
  page.setData({
    activeMode: 'simple',
    workbench: {
      modes: [{ code: 'simple', label: 'simple' }],
      durations: [5, 10, 20],
      prompt_templates: [],
      video_templates: [{ key: 'video-default', is_default: true, default_duration: 10 }],
    },
    modes: [{ code: 'simple', label: 'simple' }],
    uploadedImages: [{ path: '/tmp/a.png' }],
    form: {
      inputText: '原始文案',
      prompt: 'video prompt',
      referenceLink: '',
      duration: 10,
      selectedPromptTemplateKey: '',
      selectedVideoTemplateKey: 'video-default',
    },
  })

  await page.submitTask.call(page)

  assert.equal(calls.length >= 2, true)
  assert.equal(page.data.currentTask.id, 88)
  assert.equal(page.data.currentTaskPointsLabel, '已扣 10 积分')
  assert.equal(global.wx._calls.some((item) => item.fn === 'showToast'), true)
})

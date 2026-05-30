const api = require('../../api/index')
const authStore = require('../../stores/auth')
const {
  CREATE_MODES,
  applyCreateModeDefaults,
  buildCreateTaskPayload,
  canConsumePointsBeforeCreate,
} = require('../../utils/create-task')
const { showError, showInfo, showSuccess, promptQuickLogin } = require('../../utils/ui')
const { recordOnce } = require('../../utils/voice')
const { buildPointsLabel } = require('../../utils/task-view')
const { createProtectedActionContext } = require('../../utils/auth-guard')
const { mixinQuickAuthSheet } = require('../../utils/quick-auth-sheet')

let pollTimer = null

Page(mixinQuickAuthSheet({
  data: {
    loadingWorkbench: false,
    correcting: false,
    prompting: false,
    submitting: false,
    uploadingReferenceVideo: false,
    transcribing: false,
    workbench: null,
    activeMode: CREATE_MODES.simple,
    modes: [],
    videoTemplates: [],
    durations: [5, 10, 20],
    modeInfo: {
      label: '简单',
      title: 'AI 快速创作',
      subtitle: '先输入内容，再完成 AI 处理和任务提交。',
      highlights: [],
    },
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
    correctionDraft: {
      rawText: '',
      correctedText: '',
    },
    currentTask: null,
    currentTaskPointsLabel: '',
    isGuest: false,
  },

  pendingPostAuthAction: null,

  buildDraftPayload() {
    const form = this.data.form || {}
    const uploadedImages = Array.isArray(this.data.uploadedImages) ? this.data.uploadedImages : []
    const referenceVideo = this.data.referenceVideo || {}
    return {
      inputText: form.inputText || '',
      prompt: form.prompt || '',
      referenceLink: form.referenceLink || '',
      duration: form.duration || 5,
      selectedPromptTemplateKey: form.selectedPromptTemplateKey || '',
      selectedVideoTemplateKey: form.selectedVideoTemplateKey || '',
      uploadedImages: uploadedImages.map((item) => Object.assign({}, item)),
      referenceVideo: {
        url: referenceVideo.url || '',
        name: referenceVideo.name || '',
      },
    }
  },

  onShow() {
    authStore.hydrate()
    const isGuest = !authStore.getToken()
    this.setData({ isGuest })
    this.pendingPostAuthAction = isGuest ? null : authStore.consumePostAuthAction()
    if (!this.data.workbench) {
      this.loadWorkbench()
      return
    }
    this.applyPostAuthAction()
  },

  onHide() {
    this.stopPolling()
  },

  onUnload() {
    this.stopPolling()
  },

  async ensureProtectedAction(action, payload) {
    authStore.hydrate()
    if (authStore.getToken()) {
      return true
    }

    authStore.setPendingAction(
      createProtectedActionContext({
        source: 'create',
        action,
        route: '/pages/create/index',
        payload: Object.assign(
          {
            draft: this.buildDraftPayload(),
          },
          payload || {}
        ),
      })
    )

    const confirmed = await promptQuickLogin({
      page: this,
      content: '使用语音转文字、AI 校准、生成提示词、上传图片、上传参考视频和开始创作前，需要先登录赛隆视创账号。',
    })
    if (confirmed) {
      wx.navigateTo({
        url: '/pages/login/index',
      })
    }
    return false
  },

  async loadWorkbench() {
    this.setData({ loadingWorkbench: true })
    try {
      const workbench = await api.fetchWorkbench()
      const modes = Array.isArray(workbench && workbench.modes) ? workbench.modes : []
      const durations =
        Array.isArray(workbench && workbench.durations) && workbench.durations.length
          ? workbench.durations
          : [5, 10, 20]
      const defaultMode =
        (workbench && workbench.default_mode) || (modes[0] && modes[0].code) || CREATE_MODES.simple
      const activeMode = modes.some((item) => item.code === this.data.activeMode)
        ? this.data.activeMode
        : defaultMode
      const form = applyCreateModeDefaults({
        workbench,
        modeCode: activeMode,
        form: this.data.form,
      })
      this.setData({
        workbench,
        modes,
        videoTemplates: Array.isArray(workbench && workbench.video_templates)
          ? workbench.video_templates
          : [],
        durations,
        activeMode,
        form,
      })
      this.syncModeInfo(activeMode)
      this.applyPostAuthAction()
    } catch (error) {
      showError(error, '读取创作配置失败')
    } finally {
      this.setData({ loadingWorkbench: false })
    }
  },

  onModeChange(event) {
    const modeCode = event.currentTarget.dataset.mode
    const form = applyCreateModeDefaults({
      workbench: this.data.workbench,
      modeCode,
      form: this.data.form,
    })
    const nextReferenceVideo =
      modeCode === CREATE_MODES.custom ? this.data.referenceVideo : { url: '', name: '' }
    this.setData({
      activeMode: modeCode,
      form,
      referenceVideo: nextReferenceVideo,
    })
    this.syncModeInfo(modeCode)
  },

  syncModeInfo(modeCode) {
    const mode = (this.data.modes || []).find((item) => item.code === modeCode) || {}
    this.setData({
      modeInfo: {
        label: mode.label || modeCode,
        title: mode.title || mode.label || modeCode,
        subtitle: mode.subtitle || '沿用现有后端的工作台配置与模板规则。',
        highlights: Array.isArray(mode.highlights) ? mode.highlights : [],
      },
    })
  },

  applyPostAuthAction() {
    const actionContext = this.pendingPostAuthAction
    if (!actionContext || actionContext.route !== '/pages/create/index') {
      this.pendingPostAuthAction = null
      return
    }

    const payload = actionContext.payload || {}
    const desiredMode = payload.mode
    const hasDesiredMode = desiredMode && (this.data.modes || []).some((item) => item.code === desiredMode)
    const nextMode = hasDesiredMode ? desiredMode : this.data.activeMode

    const form = applyCreateModeDefaults({
      workbench: this.data.workbench,
      modeCode: nextMode,
      form: Object.assign({}, this.data.form, payload.draft || {}),
    })
    const draft = payload.draft || {}
    const nextUploadedImages = Array.isArray(draft.uploadedImages)
      ? draft.uploadedImages.map((item) => Object.assign({}, item))
      : this.data.uploadedImages
    const nextReferenceVideo =
      nextMode === CREATE_MODES.custom
        ? {
            url:
              (draft.referenceVideo && draft.referenceVideo.url) ||
              (this.data.referenceVideo && this.data.referenceVideo.url) ||
              '',
            name:
              (draft.referenceVideo && draft.referenceVideo.name) ||
              (this.data.referenceVideo && this.data.referenceVideo.name) ||
              '',
          }
        : { url: '', name: '' }
    this.setData({
      activeMode: nextMode,
      form,
      uploadedImages: nextUploadedImages,
      referenceVideo: nextReferenceVideo,
    })
    this.syncModeInfo(nextMode)
    this.pendingPostAuthAction = null
  },

  onFieldInput(event) {
    const field = event.currentTarget.dataset.field
    this.setData({
      [`form.${field}`]: event.detail.value,
    })
  },

  onDurationTap(event) {
    const duration = Number(event.currentTarget.dataset.duration || 0)
    this.setData({
      'form.duration': duration,
    })
  },

  onTemplateTap(event) {
    const key = event.currentTarget.dataset.key
    const template = this.data.videoTemplates.find((item) => item.key === key)
    const nextData = {
      'form.selectedVideoTemplateKey': key,
    }
    if (template && template.default_duration && this.data.durations.includes(template.default_duration)) {
      nextData['form.duration'] = template.default_duration
    }
    this.setData(nextData)
  },

  async chooseImages() {
    if (!(await this.ensureProtectedAction('choose-images'))) {
      return
    }
    try {
      const result = await new Promise((resolve, reject) => {
        wx.chooseMedia({
          count: Math.max(1, 3 - this.data.uploadedImages.length),
          mediaType: ['image'],
          sourceType: ['album'],
          success: resolve,
          fail: reject,
        })
      })
      const filePaths = (result.tempFiles || []).map((item) => item.tempFilePath).filter(Boolean)
      if (!filePaths.length) {
        return
      }
      const uploaded = await api.uploadImages(filePaths)
      const images = Array.isArray(uploaded && uploaded.images) ? uploaded.images : []
      this.setData({
        uploadedImages: this.data.uploadedImages.concat(images).slice(0, 3),
      })
      showSuccess(`已上传 ${images.length} 张参考图`)
    } catch (error) {
      showError(error, '上传图片失败')
    }
  },

  removeImage(event) {
    const index = Number(event.currentTarget.dataset.index || -1)
    if (index < 0) {
      return
    }
    const next = this.data.uploadedImages.slice()
    next.splice(index, 1)
    this.setData({
      uploadedImages: next,
    })
  },

  async chooseReferenceVideo() {
    if (!(await this.ensureProtectedAction('choose-reference-video'))) {
      return
    }
    this.setData({ uploadingReferenceVideo: true })
    try {
      const result = await new Promise((resolve, reject) => {
        wx.chooseMedia({
          count: 1,
          mediaType: ['video'],
          sourceType: ['album'],
          success: resolve,
          fail: reject,
        })
      })
      const filePath = result.tempFiles && result.tempFiles[0] && result.tempFiles[0].tempFilePath
      if (!filePath) {
        return
      }
      const uploaded = await api.uploadReferenceVideo(filePath)
      this.setData({
        referenceVideo: {
          url: uploaded.path || uploaded.url || '',
          name: uploaded.name || '参考视频',
        },
      })
      showSuccess('参考视频上传成功')
    } catch (error) {
      showError(error, '上传参考视频失败')
    } finally {
      this.setData({ uploadingReferenceVideo: false })
    }
  },

  async correctText() {
    if (!(await this.ensureProtectedAction('correct-text'))) {
      return
    }
    const text = String(this.data.form.inputText || '').trim()
    if (!text) {
      showInfo('请先输入要校准的内容')
      return
    }
    this.setData({ correcting: true })
    try {
      const result = await api.correctText({ text })
      const correctedText = String((result && (result.text || result.result)) || text).trim()
      this.setData({
        'form.inputText': correctedText,
        correctionDraft: {
          rawText: text,
          correctedText,
        },
      })
      showSuccess('AI 校准完成')
    } catch (error) {
      showError(error, 'AI 校准失败')
    } finally {
      this.setData({ correcting: false })
    }
  },

  async generatePrompt() {
    if (!(await this.ensureProtectedAction('generate-prompt'))) {
      return
    }
    const sourceText = String(this.data.form.inputText || this.data.form.prompt || '').trim()
    if (!sourceText) {
      showInfo('请先输入创作内容')
      return
    }
    this.setData({ prompting: true })
    try {
      const result = await api.generatePrompt({
        text: sourceText,
      })
      this.setData({
        'form.prompt': String((result && (result.prompt || result.text || result.result)) || '').trim(),
      })
      showSuccess('提示词生成完成')
    } catch (error) {
      showError(error, '提示词生成失败')
    } finally {
      this.setData({ prompting: false })
    }
  },

  async transcribeVoice() {
    if (!(await this.ensureProtectedAction('transcribe-voice'))) {
      return
    }
    if (this.data.transcribing) {
      return
    }
    this.setData({ transcribing: true })
    try {
      showInfo('开始录音，请在 60 秒内完成口述')
      const filePath = await recordOnce(60000)
      const result = await api.transcribeAudio(filePath)
      const text = String((result && result.text) || '').trim()
      if (!text) {
        throw new Error('未识别到清晰语音，请重试')
      }
      const currentText = String(this.data.form.inputText || '').trim()
      this.setData({
        'form.inputText': currentText ? `${currentText}\n${text}` : text,
        correctionDraft: {
          rawText: '',
          correctedText: '',
        },
      })
      showSuccess('语音已转成文字')
    } catch (error) {
      showError(error, '语音转写失败')
    } finally {
      this.setData({ transcribing: false })
    }
  },

  validateBeforeSubmit() {
    const form = this.data.form
    if (!String(form.prompt || '').trim()) {
      throw new Error('请先生成或填写视频提示词')
    }
    if (!this.data.uploadedImages.length) {
      throw new Error('请至少上传 1 张参考图片')
    }
    if (this.data.activeMode === CREATE_MODES.starter && !String(form.referenceLink || '').trim()) {
      throw new Error('请先填写参考视频链接')
    }
    if (
      this.data.activeMode === CREATE_MODES.custom &&
      !String(form.selectedVideoTemplateKey || '').trim()
    ) {
      throw new Error('请选择视频模板')
    }
  },

  async submitTask() {
    if (this.data.submitting) {
      return
    }
    if (
      !(await this.ensureProtectedAction('submit-task', {
        mode: this.data.activeMode,
      }))
    ) {
      return
    }
    try {
      this.validateBeforeSubmit()
    } catch (error) {
      showInfo(error.message)
      return
    }

    const pointGuard = canConsumePointsBeforeCreate(authStore.getUser())
    if (!pointGuard.ok) {
      showInfo(
        pointGuard.reason === 'recharge'
          ? '当前积分不足，请先充值后再生成视频'
          : '当前积分不足，且充值功能未开启'
      )
      return
    }

    this.setData({ submitting: true })
    try {
      const payload = buildCreateTaskPayload({
        modeCode: this.data.activeMode,
        form: this.data.form,
        uploadedImages: this.data.uploadedImages,
        referenceVideo: this.data.referenceVideo,
        workbench: this.data.workbench,
        correctionDraft: this.data.correctionDraft,
      })

      let task
      if (this.data.activeMode === CREATE_MODES.starter) {
        task = await api.createStarterTask(payload)
      } else if (this.data.activeMode === CREATE_MODES.custom) {
        task = await api.createCustomTask(payload)
      } else {
        task = await api.createSimpleTask(payload)
      }

      this.setData({
        currentTask: task,
        currentTaskPointsLabel: buildPointsLabel(task),
      })
      await authStore.fetchCurrentUser()
      this.startPolling()
      showSuccess('任务已提交，正在生成视频')
    } catch (error) {
      showError(error, '视频生成失败')
    } finally {
      this.setData({ submitting: false })
    }
  },

  startPolling() {
    this.stopPolling()
    const currentTask = this.data.currentTask
    if (!currentTask || !currentTask.id) {
      return
    }
    pollTimer = setInterval(async () => {
      try {
        const task = await api.getTask(currentTask.id)
        this.setData({
          currentTask: task,
          currentTaskPointsLabel: buildPointsLabel(task),
        })
        if (task.status === 'completed' || task.status === 'failed') {
          this.stopPolling()
          await authStore.fetchCurrentUser()
        }
      } catch (_) {
        this.stopPolling()
      }
    }, 3000)
  },

  stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer)
      pollTimer = null
    }
  },

  openCurrentPreview() {
    const task = this.data.currentTask
    if (!task || !(task.video_url || task.videoUrl)) {
      return
    }
    const url = encodeURIComponent(task.video_url || task.videoUrl)
    wx.navigateTo({
      url: `/pages/video-preview/index?taskId=${task.id}&url=${url}`,
    })
  },
}))

const api = require('../../api/index')
const authStore = require('../../stores/auth')
const { downloadTaskVideo } = require('../../utils/download')
const { showError, showSuccess, confirm, promptQuickLogin } = require('../../utils/ui')
const {
  buildPaginationState,
  hasProcessingTasks,
  normalizeTaskList,
} = require('../../utils/task-view')
const { createProtectedActionContext } = require('../../utils/auth-guard')
const { mixinQuickAuthSheet } = require('../../utils/quick-auth-sheet')

let pollTimer = null

Page(mixinQuickAuthSheet({
  data: {
    loading: false,
    filter: 'all',
    tasks: [],
    summary: {
      total: 0,
      completed: 0,
      processing: 0,
      failed: 0,
    },
    page: 1,
    limit: 10,
    total: 0,
    totalPages: 1,
    canPrev: false,
    canNext: false,
    isGuest: false,
  },

  onShow() {
    authStore.hydrate()
    const isGuest = !authStore.getToken()
    this.setData({ isGuest })
    if (isGuest) {
      this.setData({
        tasks: [],
        summary: {
          total: 0,
          completed: 0,
          processing: 0,
          failed: 0,
        },
      })
      return
    }
    const postAuthAction = authStore.consumePostAuthAction()
    if (
      postAuthAction &&
      postAuthAction.route === '/pages/history/index' &&
      postAuthAction.action === 'filter-history' &&
      postAuthAction.payload &&
      postAuthAction.payload.filter
    ) {
      this.setData({
        filter: postAuthAction.payload.filter,
      })
    }
    this.loadHistory(true)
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
        source: 'history',
        action,
        route: '/pages/history/index',
        payload: payload || null,
      })
    )

    const confirmed = await promptQuickLogin({
      page: this,
      content: '查看历史记录、预览视频、下载结果和管理个人任务前，需要先登录赛隆视创账号。',
    })
    if (confirmed) {
      wx.navigateTo({
        url: '/pages/login/index',
      })
    }
    return false
  },

  async loadHistory(reset) {
    if (this.data.loading) {
      return
    }
    this.setData({ loading: true })
    try {
      const list = await api.listTasks({
        page: reset ? 1 : this.data.page,
        limit: this.data.limit,
        filter: this.data.filter,
      })
      const summary = await api.getTaskSummary()
      const pagination = buildPaginationState(list.page || 1, list.total || 0, this.data.limit)
      this.setData({
        tasks: normalizeTaskList(list.items || []),
        page: pagination.page,
        total: pagination.total,
        totalPages: pagination.totalPages,
        canPrev: pagination.canPrev,
        canNext: pagination.canNext,
        summary,
      })
      this.syncPolling()
    } catch (error) {
      showError(error, '加载历史记录失败')
    } finally {
      this.setData({ loading: false })
    }
  },

  async onFilterTap(event) {
    if (!(await this.ensureProtectedAction('filter-history'))) {
      return
    }
    const filter = event.currentTarget.dataset.filter
    this.setData({ filter })
    this.loadHistory(true)
  },

  syncPolling() {
    if (hasProcessingTasks(this.data.tasks)) {
      this.startPolling()
      return
    }
    this.stopPolling()
  },

  startPolling() {
    this.stopPolling()
    pollTimer = setInterval(() => {
      this.loadHistory(false)
    }, 3000)
  },

  stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer)
      pollTimer = null
    }
  },

  async openPreview(event) {
    if (!(await this.ensureProtectedAction('open-history-preview'))) {
      return
    }
    const taskId = event.currentTarget.dataset.taskId
    const url = event.currentTarget.dataset.url
    if (!taskId || !url) {
      return
    }
    wx.navigateTo({
      url: `/pages/video-preview/index?taskId=${taskId}&url=${encodeURIComponent(url)}`,
    })
  },

  async downloadTask(event) {
    if (!(await this.ensureProtectedAction('download-history-task'))) {
      return
    }
    const taskId = event.currentTarget.dataset.taskId
    try {
      const tempFilePath = await downloadTaskVideo(taskId)
      await wx.shareFileMessage({
        filePath: tempFilePath,
        fileName: `sailong-task-${taskId}.mp4`,
      })
    } catch (error) {
      showError(error, '下载失败')
    }
  },

  async retryTask(event) {
    if (!(await this.ensureProtectedAction('retry-history-task'))) {
      return
    }
    const taskId = event.currentTarget.dataset.taskId
    try {
      await api.retryTask(taskId)
      await authStore.fetchCurrentUser()
      showSuccess('任务已重新提交')
      this.loadHistory(true)
    } catch (error) {
      showError(error, '重试失败')
    }
  },

  async deleteTask(event) {
    if (!(await this.ensureProtectedAction('delete-history-task'))) {
      return
    }
    const taskId = event.currentTarget.dataset.taskId
    const confirmed = await confirm({
      title: '删除任务',
      content: '确定删除这条任务记录吗？',
    })
    if (!confirmed) {
      return
    }
    try {
      await api.deleteTask(taskId)
      showSuccess('任务记录已删除')
      this.loadHistory(true)
    } catch (error) {
      showError(error, '删除失败')
    }
  },

  async clearAll() {
    if (!(await this.ensureProtectedAction('clear-history'))) {
      return
    }
    const confirmed = await confirm({
      title: '清空历史',
      content: '确定清空当前账号的历史任务吗？',
    })
    if (!confirmed) {
      return
    }
    try {
      await api.clearTasks()
      showSuccess('历史记录已清空')
      this.loadHistory(true)
    } catch (error) {
      showError(error, '清空失败')
    }
  },

  async loadPrevPage() {
    if (!(await this.ensureProtectedAction('prev-history-page'))) {
      return
    }
    if (!this.data.canPrev) {
      return
    }
    this.setData({
      page: this.data.page - 1,
    })
    this.loadHistory(false)
  },

  async loadNextPage() {
    if (!(await this.ensureProtectedAction('next-history-page'))) {
      return
    }
    if (!this.data.canNext) {
      return
    }
    this.setData({
      page: this.data.page + 1,
    })
    this.loadHistory(false)
  },
}))

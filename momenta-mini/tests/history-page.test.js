const test = require('node:test')
const assert = require('node:assert/strict')

function attachSetData(config) {
  return Object.assign({}, config, {
    setData(patch) {
      const nextData = Object.assign({}, this.data)
      Object.keys(patch || {}).forEach((key) => {
        if (!key.includes('.')) {
          nextData[key] = patch[key]
          return
        }
        const segments = key.split('.')
        let cursor = nextData
        for (let index = 0; index < segments.length - 1; index += 1) {
          const segment = segments[index]
          cursor[segment] = Object.assign({}, cursor[segment] || {})
          cursor = cursor[segment]
        }
        cursor[segments[segments.length - 1]] = patch[key]
      })
      this.data = nextData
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

test('history page clears task list in guest mode on show', () => {
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    showModal() {},
    shareFileMessage() {},
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.hydrate = () => {}
  authStore.getToken = () => ''

  const page = createPage('../pages/history/index.js')
  page.onShow.call(page)

  assert.equal(page.data.isGuest, true)
  assert.deepEqual(page.data.tasks, [])
  assert.deepEqual(page.data.summary, {
    total: 0,
    completed: 0,
    processing: 0,
    failed: 0,
  })
})

test('history page loads tasks and summary for logged-in users', async () => {
  const timerCalls = []
  global.setInterval = (fn, ms) => {
    timerCalls.push({ fn, ms })
    return 1
  }
  global.clearInterval = () => {}
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    showModal() {},
    shareFileMessage() {},
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.listTasks = async () => ({
    page: 1,
    total: 2,
    items: [
      {
        id: 1,
        status: 'completed',
        prompt: 'task-1',
        duration: 10,
        points_cost: 10,
        video_url: '/media/a.mp4',
      },
      {
        id: 2,
        status: 'processing',
        prompt: 'task-2',
        duration: 20,
        points_cost: 0,
      },
    ],
  })
  api.getTaskSummary = async () => ({
    total: 2,
    completed: 1,
    processing: 1,
    failed: 0,
  })

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.hydrate = () => {}
  authStore.getToken = () => 'jwt-token'
  authStore.consumePostAuthAction = () => null

  const page = createPage('../pages/history/index.js')
  await page.loadHistory.call(page, true)

  assert.equal(page.data.tasks.length, 2)
  assert.equal(page.data.tasks[0].displayTitle, 'task-1')
  assert.equal(page.data.tasks[0].pointsLabel, '已扣 10 积分')
  assert.equal(page.data.summary.completed, 1)
  assert.equal(page.data.canNext, false)
  assert.equal(timerCalls.length, 1)
  page.onHide.call(page)
})

test('history page applies post-auth filter payload before loading history', async () => {
  global.setInterval = () => 1
  global.clearInterval = () => {}
  global.wx = {
    navigateTo() {},
    switchTab() {},
    showToast() {},
    showModal() {},
    shareFileMessage() {},
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.listTasks = async (params) => ({
    page: params.page,
    total: 0,
    items: [],
  })
  api.getTaskSummary = async () => ({
    total: 0,
    completed: 0,
    processing: 0,
    failed: 0,
  })

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.hydrate = () => {}
  authStore.getToken = () => 'jwt-token'
  authStore.consumePostAuthAction = () => ({
    route: '/pages/history/index',
    action: 'filter-history',
    payload: { filter: 'completed' },
  })

  const page = createPage('../pages/history/index.js')
  page.setData({ filter: 'completed' })
  await page.loadHistory.call(page, true)

  assert.equal(page.data.filter, 'completed')
  page.onHide.call(page)
})

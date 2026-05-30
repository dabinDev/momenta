const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')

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

test('profile page hydrates form from current user on show', () => {
  global.wx = {
    showToast() {},
    navigateBack() {},
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.hydrate = () => {}
  authStore.getUser = () => ({
    alias: '赛隆用户',
    email: 'demo@example.com',
    phone: '13800000000',
  })

  const page = createPage('../pages/profile/index.js')
  page.onShow.call(page)

  assert.deepEqual(page.data.form, {
    alias: '赛隆用户',
    email: 'demo@example.com',
    phone: '13800000000',
  })
})

test('profile page prevents submit when alias or email missing', async () => {
  const toastCalls = []
  global.wx = {
    showToast(payload) {
      toastCalls.push(payload)
    },
    navigateBack() {},
  }

  const page = createPage('../pages/profile/index.js')
  page.data = {
    ...page.data,
    form: {
      alias: '',
      email: '',
      phone: '',
    },
  }

  await page.submit.call(page)

  assert.equal(toastCalls.length, 1)
})

test('profile page submits update and refreshes user', async () => {
  const calls = []
  global.wx = {
    showToast(payload) {
      calls.push({ type: 'toast', payload })
    },
    navigateBack() {
      calls.push({ type: 'back' })
    },
  }
  global.setTimeout = (fn) => {
    fn()
    return 1
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.updateCurrentProfile = async (payload) => {
    calls.push({ type: 'api', payload })
  }

  delete require.cache[require.resolve('../stores/auth')]
  const authStore = require('../stores/auth')
  authStore.fetchCurrentUser = async () => {
    calls.push({ type: 'refresh' })
  }

  const page = createPage('../pages/profile/index.js')
  page.data = {
    ...page.data,
    form: {
      alias: '赛隆用户',
      email: 'demo@example.com',
      phone: '13800000000',
    },
  }

  await page.submit.call(page)

  assert.deepEqual(calls[0], {
    type: 'api',
    payload: {
      alias: '赛隆用户',
      email: 'demo@example.com',
      phone: '13800000000',
    },
  })
  assert.equal(calls.some((item) => item.type === 'refresh'), true)
  assert.equal(calls.some((item) => item.type === 'back'), true)
})

test('profile page template should expose correct chinese copy', () => {
  const template = fs.readFileSync(
    path.join(__dirname, '../pages/profile/index.wxml'),
    'utf8'
  )

  assert.equal(template.includes('编辑个人资料'), true)
  assert.equal(template.includes('昵称'), true)
  assert.equal(template.includes('保存资料'), true)
})

const test = require('node:test')
const assert = require('node:assert/strict')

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

test('recharge page loads products and orders on show', async () => {
  global.wx = {
    showToast() {},
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.fetchRechargeProducts = async () => ({
    items: [{ package_code: 'pkg_1', package_name: '入门包' }],
    summary: { points_balance: 88 },
  })
  api.fetchRechargeOrders = async () => ({
    items: [{ id: 1, order_no: 'R2026', status: 'pending' }],
  })

  const page = createPage('../pages/recharge/index.js')
  await page.onShow.call(page)

  assert.equal(page.data.products.length, 1)
  assert.equal(page.data.orders.length, 1)
  assert.deepEqual(page.data.summary, { points_balance: 88 })
  assert.equal(page.data.loading, false)
})

test('recharge page creates order and reloads list', async () => {
  const calls = []
  global.wx = {
    showToast(payload) {
      calls.push({ type: 'toast', payload })
    },
  }

  delete require.cache[require.resolve('../api/index')]
  const api = require('../api/index')
  api.fetchRechargeProducts = async () => ({
    items: [],
    summary: null,
  })
  api.fetchRechargeOrders = async () => ({
    items: [],
  })
  api.createRechargeOrder = async (payload) => {
    calls.push({ type: 'createOrder', payload })
    return {
      payment_hint: '订单已创建',
    }
  }

  const page = createPage('../pages/recharge/index.js')
  page.onShow = async function onShowMock() {
    calls.push({ type: 'reload' })
  }

  await page.createOrder.call(page, {
    currentTarget: {
      dataset: {
        packageCode: 'pkg_2',
      },
    },
  })

  assert.deepEqual(calls[0], {
    type: 'createOrder',
    payload: {
      package_code: 'pkg_2',
      pay_method: 'wechat',
    },
  })
  assert.equal(calls.some((item) => item.type === 'reload'), true)
})

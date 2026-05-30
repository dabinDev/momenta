const api = require('../../api/index')
const { showError, showSuccess } = require('../../utils/ui')

Page({
  data: {
    loading: false,
    products: [],
    orders: [],
    summary: null,
  },

  async onShow() {
    this.setData({ loading: true })
    try {
      const productPayload = await api.fetchRechargeProducts()
      const ordersPayload = await api.fetchRechargeOrders({
        page: 1,
        page_size: 20,
      })
      this.setData({
        products: productPayload.items || [],
        summary: productPayload.summary || null,
        orders: ordersPayload.items || [],
      })
    } catch (error) {
      showError(error, '读取充值信息失败')
    } finally {
      this.setData({ loading: false })
    }
  },

  async createOrder(event) {
    const packageCode = event.currentTarget.dataset.packageCode
    try {
      const payload = await api.createRechargeOrder({
        package_code: packageCode,
        pay_method: 'wechat',
      })
      showSuccess(payload.payment_hint || '充值订单已创建')
      this.onShow()
    } catch (error) {
      showError(error, '创建订单失败')
    }
  },
})

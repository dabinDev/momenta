<template>
  <AppSheet
    :model-value="modelValue"
    title="积分充值"
    subtitle="套餐、支付方式和订单状态都来自后端配置。"
    eyebrow="积分中心"
    size="lg"
    position="side"
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="recharge-sheet">
      <div class="settings-block">
        <div class="settings-row">
          <span>当前积分</span>
          <strong>{{ user?.pointsBalance ?? 0 }}</strong>
        </div>
        <div class="settings-row">
          <span>生成消耗</span>
          <strong>每次 {{ user?.videoGenerationCost ?? 0 }} 积分</strong>
        </div>
      </div>

      <div v-if="!canRecharge" class="empty-placeholder">
        当前未开启 H5 充值能力，请联系管理员或稍后再试。
      </div>

      <template v-else>
        <section class="block-stack">
          <div class="inline-head">
            <div>
              <h4>支付方式</h4>
              <p>选择当前已启用的支付方式后再创建订单。</p>
            </div>
          </div>
          <div class="chip-row">
            <button
              v-for="method in enabledMethods"
              :key="method.value"
              class="chip chip--button"
              :class="{ 'is-active': selectedPayMethod === method.value }"
              type="button"
              @click="selectedPayMethod = method.value"
            >
              {{ method.label }}
            </button>
          </div>
        </section>

        <section class="block-stack">
          <div class="inline-head">
            <div>
              <h4>充值套餐</h4>
              <p>创建订单后等待后台确认到账，到账后积分自动刷新。</p>
            </div>
            <button class="ghost-btn" type="button" :disabled="loading" @click="refreshAll">
              {{ loading ? '刷新中...' : '刷新' }}
            </button>
          </div>

          <div v-if="loading && !products.length" class="empty-placeholder">正在加载充值套餐...</div>
          <div v-else class="recharge-product-grid">
            <article
              v-for="product in products"
              :key="product.code"
              class="recharge-product"
              :class="{ 'is-disabled': !product.available }"
            >
              <div>
                <strong>{{ product.name }}</strong>
                <p>{{ product.amount_label || amountLabel(product.amount_fen) }}</p>
              </div>
              <div class="recharge-product__points">{{ product.points }} 积分</div>
              <p v-if="product.disabled_reason" class="task-card__error">{{ product.disabled_reason }}</p>
              <button
                class="secondary-btn"
                type="button"
                :disabled="!product.available || creatingCode === product.code || !selectedPayMethod"
                @click="createOrder(product)"
              >
                {{ creatingCode === product.code ? '创建中...' : '创建订单' }}
              </button>
            </article>
          </div>
        </section>

        <section class="block-stack">
          <div class="inline-head">
            <div>
              <h4>最近订单</h4>
              <p>订单到账由后台确认，刷新后即可看到最新状态。</p>
            </div>
          </div>
          <div v-if="!orders.length" class="empty-placeholder">还没有充值订单。</div>
          <div v-else class="recharge-order-list">
            <article v-for="order in orders" :key="order.order_no || order.id" class="recharge-order">
              <div>
                <strong>{{ order.package_name || order.packageName || '充值订单' }}</strong>
                <p>{{ order.order_no || order.orderNo }}</p>
              </div>
              <div>
                <span>{{ order.status_label || order.status }}</span>
                <strong>{{ order.points_amount || order.pointsAmount || 0 }} 积分</strong>
              </div>
            </article>
          </div>
        </section>
      </template>
    </div>
  </AppSheet>
</template>

<script setup>
import { computed, ref, watch } from 'vue'

import * as api from '@/api'
import AppSheet from '@/components/AppSheet.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['update:modelValue'])

const authStore = useAuthStore()
const toastStore = useToastStore()

const loading = ref(false)
const creatingCode = ref('')
const selectedPayMethod = ref('')
const products = ref([])
const orders = ref([])

const user = computed(() => authStore.user)
const enabledMethods = computed(() => {
  const items = []
  if (user.value?.wechatPayEnabled) {
    items.push({ value: 'wechat', label: '微信支付' })
  }
  if (user.value?.alipayPayEnabled) {
    items.push({ value: 'alipay', label: '支付宝' })
  }
  return items
})
const canRecharge = computed(
  () => user.value?.pointsEnabled && user.value?.rechargeEnabled && user.value?.paymentEnabled
)

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) {
      refreshAll()
    }
  }
)

async function refreshAll() {
  loading.value = true
  try {
    await authStore.fetchCurrentUser()
    const methods = enabledMethods.value
    if (!methods.some((item) => item.value === selectedPayMethod.value)) {
      selectedPayMethod.value = methods[0]?.value || ''
    }
    if (!canRecharge.value) {
      products.value = []
      orders.value = []
      return
    }
    const [productResult, orderResult] = await Promise.all([
      api.fetchRechargeProducts(),
      api.fetchRechargeOrders({ page: 1, page_size: 20 }),
    ])
    products.value = Array.isArray(productResult?.items) ? productResult.items : []
    orders.value = Array.isArray(orderResult?.items) ? orderResult.items : []
  } catch (error) {
    toastStore.push(error.message || '加载充值信息失败', 'danger')
  } finally {
    loading.value = false
  }
}

async function createOrder(product) {
  if (!selectedPayMethod.value) {
    toastStore.push('请先选择支付方式', 'warn')
    return
  }

  creatingCode.value = product.code
  try {
    const result = await api.createRechargeOrder({
      package_code: product.code,
      pay_method: selectedPayMethod.value,
    })
    const order = result?.order || result
    toastStore.push(order?.payment_hint || result?.payment_hint || '充值订单已创建，请等待确认到账', 'success')
    await refreshAll()
  } catch (error) {
    toastStore.push(error.message || '创建充值订单失败', 'danger')
  } finally {
    creatingCode.value = ''
  }
}

function amountLabel(amountFen) {
  const value = Number(amountFen || 0) / 100
  return `${value.toFixed(2)}元`
}

defineExpose({ refreshAll })
</script>

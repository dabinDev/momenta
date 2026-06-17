<script setup>
import { computed, h, onMounted, reactive, ref } from 'vue'
import {
  NButton,
  NDataTable,
  NEmpty,
  NForm,
  NFormItem,
  NInput,
  NInputNumber,
  NPopconfirm,
  NSelect,
  NSpace,
  NSwitch,
  NTabPane,
  NTag,
  NTooltip,
  NTabs,
} from 'naive-ui'

import CommonPage from '@/components/page/CommonPage.vue'
import api from '@/api'

defineOptions({ name: '模型管理' })

const providers = ref([])
const discoveredModels = ref([])
const poolModels = ref([])
const globalConfig = ref(createGlobalConfig())
const activeProviderId = ref(null)
const activeService = ref('llm')
const selectedDiscoveredIds = ref([])
const selectedPoolIds = ref([])
const providerLoading = ref(false)
const discoveredLoading = ref(false)
const poolLoading = ref(false)
const savingProvider = ref(false)
const fetchingModels = ref(false)
const testingDiscovered = ref(false)
const namingDiscovered = ref(false)
const addingToPool = ref(false)
const testingPool = ref(false)
const removingPool = ref(false)
const applyLoading = ref('')
const rowTestLoading = ref('')

const providerForm = reactive(createProviderForm())
const namePatch = reactive({ prefix: '', suffix: '' })

const serviceMeta = {
  llm: { label: '文字模型', field: 'llm_model', type: 'success' },
  image: { label: '图片模型', field: 'image_model', type: 'info' },
  speech: { label: '语音模型', field: 'speech_model', type: 'warning' },
  video: { label: '视频模型', field: 'video_model', type: 'error' },
}

const protocolOptions = [
  { label: 'OpenAI Compatible', value: 'openai_compatible' },
  { label: 'New API / One API', value: 'new_api' },
  { label: 'Sub2API Gateway', value: 'sub2api' },
]

const serviceOptions = Object.entries(serviceMeta).map(([value, item]) => ({ value, label: item.label }))

const providerOptions = computed(() =>
  providers.value.map(item => ({
    label: `${item.name} · ${item.base_url}`,
    value: item.id,
  }))
)

const activeProvider = computed(() => providers.value.find(item => item.id === activeProviderId.value) || null)

const filteredDiscoveredModels = computed(() =>
  discoveredModels.value.filter(item => (item.service_type || 'llm') === activeService.value)
)

const filteredPoolModels = computed(() =>
  poolModels.value.filter(item => (item.service_type || 'llm') === activeService.value)
)

const summaryCards = computed(() =>
  Object.entries(serviceMeta).map(([key, meta]) => ({
    key,
    label: meta.label,
    value: globalConfig.value[meta.field] || '未设置',
    type: meta.type,
  }))
)

const providerHealth = computed(() => {
  const provider = activeProvider.value
  if (!provider) {
    return {
      status: '未选择',
      tagType: 'default',
      summary: '请选择或新增一个供应商',
      lastSync: '未获取',
    }
  }
  const status = provider.last_test_status || 'untested'
  const tagType = status === 'success' ? 'success' : status === 'failed' ? 'error' : 'default'
  return {
    status: status === 'success' ? '正常' : status === 'failed' ? '异常' : '未测试',
    tagType,
    summary: provider.maintenance_summary || provider.last_error || '暂无错误',
    lastSync: formatDateTime(provider.last_sync_at) || '未获取',
  }
})

const discoveredColumns = computed(() => [
  { type: 'selection', width: 42 },
  {
    title: '供应商模型',
    key: 'remote_model_id',
    minWidth: 220,
    render(row) {
      return h('div', { class: 'model-name' }, [
        h('strong', row.remote_model_id),
        h('span', row.owned_by || row.provider_name || activeProvider.value?.name || ''),
      ])
    },
  },
  {
    title: '显示名称',
    key: 'admin_display_name',
    minWidth: 240,
    render(row) {
      return h(NInput, {
        value: row.admin_display_name || row.suggested_display_name || row.remote_model_id,
        size: 'small',
        onUpdateValue: value => {
          row.admin_display_name = value
        },
      })
    },
  },
  {
    title: '测试',
    key: 'test_status',
    width: 190,
    render(row) {
      return renderStatus(row)
    },
  },
  {
    title: '状态',
    key: 'is_added_to_pool',
    width: 110,
    render(row) {
      return row.is_added_to_pool
        ? h(NTag, { type: 'success', size: 'small' }, { default: () => '已入池' })
        : h(NTag, { size: 'small' }, { default: () => '暂存' })
    },
  },
])

const poolColumns = computed(() => [
  { type: 'selection', width: 42 },
  {
    title: '模型',
    key: 'model_id',
    minWidth: 240,
    render(row) {
      return h('div', { class: 'model-name' }, [
        h('strong', row.display_name || row.model_id),
        h('span', row.model_id),
      ])
    },
  },
  {
    title: '供应商',
    key: 'provider_name',
    minWidth: 180,
    render(row) {
      return h('span', row.provider_name || activeProvider.value?.name || '供应商')
    },
  },
  {
    title: '测试',
    key: 'test_status',
    width: 190,
    render(row) {
      return renderStatus(row)
    },
  },
  {
    title: '操作',
    key: 'actions',
    width: 210,
    render(row) {
      return h(NSpace, { size: 8 }, {
        default: () => [
          h(NButton, {
            size: 'small',
            loading: rowTestLoading.value === `pool-${row.id}`,
            onClick: () => testPoolRow(row),
          }, { default: () => '测试' }),
          h(NButton, {
            size: 'small',
            type: 'primary',
            loading: applyLoading.value === String(row.id),
            disabled: !row.is_visible,
            onClick: () => applyModel(row),
          }, { default: () => '设为当前' }),
        ],
      })
    },
  },
])

onMounted(async () => {
  await Promise.all([loadGlobalConfig(), loadProviders()])
})

async function loadGlobalConfig() {
  const res = await api.getGlobalAppConfig()
  globalConfig.value = { ...createGlobalConfig(), ...(res.data || {}) }
}

async function loadProviders() {
  providerLoading.value = true
  try {
    const res = await api.getModelProviders()
    providers.value = Array.isArray(res.data) ? res.data : []
    if (!activeProviderId.value && providers.value.length) {
      selectProvider(providers.value[0])
    } else if (activeProviderId.value) {
      fillProviderForm(providers.value.find(item => item.id === activeProviderId.value))
    }
  } finally {
    providerLoading.value = false
  }
}

async function loadDiscoveredModels() {
  if (!activeProviderId.value) {
    discoveredModels.value = []
    selectedDiscoveredIds.value = []
    return
  }
  discoveredLoading.value = true
  try {
    const res = await api.getDiscoveredProviderModels({ provider_id: activeProviderId.value })
    discoveredModels.value = Array.isArray(res.data) ? res.data : []
    selectedDiscoveredIds.value = []
  } finally {
    discoveredLoading.value = false
  }
}

async function loadPoolModels() {
  if (!activeProviderId.value) {
    poolModels.value = []
    selectedPoolIds.value = []
    return
  }
  poolLoading.value = true
  try {
    const res = await api.getProviderModels({ provider_id: activeProviderId.value })
    poolModels.value = Array.isArray(res.data) ? res.data : []
    selectedPoolIds.value = []
  } finally {
    poolLoading.value = false
  }
}

function selectProvider(item) {
  activeProviderId.value = item?.id || null
  fillProviderForm(item)
  loadDiscoveredModels()
  loadPoolModels()
}

function fillProviderForm(item) {
  Object.assign(providerForm, createProviderForm(), item || {})
  providerForm.api_key = item?.api_key && !String(item.api_key).includes('...') ? item.api_key : ''
}

function startCreateProvider() {
  activeProviderId.value = null
  discoveredModels.value = []
  poolModels.value = []
  selectedDiscoveredIds.value = []
  selectedPoolIds.value = []
  Object.assign(providerForm, createProviderForm())
}

async function saveProvider() {
  savingProvider.value = true
  try {
    const res = await api.saveModelProvider({ ...providerForm, id: activeProviderId.value })
    window.$message?.success('供应商已保存')
    activeProviderId.value = res.data?.id || activeProviderId.value
    await loadProviders()
    await Promise.all([loadDiscoveredModels(), loadPoolModels()])
  } finally {
    savingProvider.value = false
  }
}

async function fetchProviderModels() {
  if (!activeProviderId.value) return
  fetchingModels.value = true
  try {
    await api.syncModelProvider({ provider_id: activeProviderId.value })
    window.$message?.success('模型列表已获取')
    await Promise.all([loadProviders(), loadDiscoveredModels()])
  } finally {
    fetchingModels.value = false
  }
}

async function testSelectedDiscovered() {
  if (!selectedDiscoveredIds.value.length) return
  testingDiscovered.value = true
  try {
    await api.testDiscoveredProviderModels({
      provider_id: activeProviderId.value,
      discovered_model_ids: selectedDiscoveredIds.value,
    })
    window.$message?.success('发现模型测试完成')
    await loadDiscoveredModels()
  } finally {
    testingDiscovered.value = false
  }
}

async function saveSelectedNames() {
  if (!selectedDiscoveredIds.value.length) return
  namingDiscovered.value = true
  try {
    await api.updateDiscoveredProviderModelNames({
      provider_id: activeProviderId.value,
      discovered_model_ids: selectedDiscoveredIds.value,
      prefix: namePatch.prefix,
      suffix: namePatch.suffix,
      display_names: collectDisplayNames(selectedDiscoveredIds.value),
    })
    window.$message?.success('显示名称已保存')
    await loadDiscoveredModels()
  } finally {
    namingDiscovered.value = false
  }
}

async function addSelectedToPool() {
  if (!selectedDiscoveredIds.value.length) return
  addingToPool.value = true
  try {
    await saveSelectedNames()
    await api.addDiscoveredProviderModelsToPool({
      provider_id: activeProviderId.value,
      discovered_model_ids: selectedDiscoveredIds.value,
    })
    window.$message?.success('已添加到模型池')
    await Promise.all([loadDiscoveredModels(), loadPoolModels()])
  } finally {
    addingToPool.value = false
  }
}

async function testSelectedPool() {
  if (!selectedPoolIds.value.length) return
  testingPool.value = true
  try {
    await api.testProviderPoolModels({ model_catalog_ids: selectedPoolIds.value })
    window.$message?.success('模型池测试完成')
    await loadPoolModels()
  } finally {
    testingPool.value = false
  }
}

async function removeSelectedPool() {
  if (!selectedPoolIds.value.length) return
  removingPool.value = true
  try {
    await api.removeProviderPoolModels({ model_catalog_ids: selectedPoolIds.value })
    window.$message?.success('已从模型池移除')
    await Promise.all([loadDiscoveredModels(), loadPoolModels()])
  } finally {
    removingPool.value = false
  }
}

async function testPoolRow(model) {
  rowTestLoading.value = `pool-${model.id}`
  try {
    await api.testProviderModel({ model_catalog_id: model.id })
    window.$message?.success('测试完成')
    await loadPoolModels()
  } finally {
    rowTestLoading.value = ''
  }
}

async function applyModel(model) {
  applyLoading.value = String(model.id)
  try {
    await api.applyProviderModel({ model_catalog_id: model.id })
    window.$message?.success(`${serviceMeta[model.service_type]?.label || '模型'}已切换为 ${model.model_id}`)
    await Promise.all([loadGlobalConfig(), loadPoolModels()])
  } finally {
    applyLoading.value = ''
  }
}

function selectAllDiscoveredInService() {
  selectedDiscoveredIds.value = filteredDiscoveredModels.value.map(item => item.id)
}

function selectSuccessDiscoveredInService() {
  selectedDiscoveredIds.value = filteredDiscoveredModels.value
    .filter(item => item.test_status === 'success' && !item.is_added_to_pool)
    .map(item => item.id)
}

function selectAllPoolInService() {
  selectedPoolIds.value = filteredPoolModels.value.map(item => item.id)
}

function collectDisplayNames(ids) {
  const idSet = new Set(ids)
  return discoveredModels.value.reduce((acc, item) => {
    if (idSet.has(item.id)) {
      acc[item.id] = item.admin_display_name || item.suggested_display_name || item.remote_model_id
    }
    return acc
  }, {})
}

function renderStatus(row) {
  const status = row.test_status
  const message = row.test_message || row.test_response || ''
  const testedAt = formatDateTime(row.tested_at)
  const tag = status === 'success'
    ? h(NTag, { type: 'success', size: 'small' }, { default: () => '通过' })
    : status === 'failed'
      ? h(NTag, { type: 'error', size: 'small' }, { default: () => '失败' })
      : h(NTag, { size: 'small' }, { default: () => '未测' })
  const content = h('div', { class: 'test-state' }, [
    tag,
    testedAt ? h('span', testedAt) : null,
  ])
  if (message && status === 'failed') {
    return h(NTooltip, { trigger: 'hover', placement: 'top' }, {
      trigger: () => content,
      default: () => message,
    })
  }
  return content
}

function formatDateTime(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  const pad = number => String(number).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function createProviderForm() {
  return {
    name: '',
    protocol: 'openai_compatible',
    base_url: '',
    api_key: '',
    is_enabled: true,
    priority: 10,
    notes: '',
  }
}

function createGlobalConfig() {
  return {
    llm_model: '',
    image_model: '',
    speech_model: '',
    video_model: '',
  }
}
</script>

<template>
  <CommonPage show-footer>
    <template #header>
      <div class="model-header">
        <div>
          <p class="eyebrow">AI Provider Console</p>
          <h2>供应商与模型池</h2>
        </div>
        <div class="header-actions">
          <NButton quaternary :loading="providerLoading" @click="loadProviders">刷新</NButton>
          <NButton type="primary" @click="startCreateProvider">新增供应商</NButton>
        </div>
      </div>
    </template>

    <section class="summary-strip">
      <article v-for="item in summaryCards" :key="item.key" class="summary-item">
        <NTag :type="item.type" size="small">{{ item.label }}</NTag>
        <strong>{{ item.value }}</strong>
      </article>
    </section>

    <section class="workspace">
      <div class="provider-panel">
        <div class="section-head">
          <h3>供应商</h3>
          <NSelect
            v-model:value="activeProviderId"
            size="small"
            filterable
            :options="providerOptions"
            placeholder="选择供应商"
            @update:value="value => selectProvider(providers.find(item => item.id === value))"
          />
        </div>

        <div class="provider-health">
          <div>
            <span>供应商状态</span>
            <NTag :type="providerHealth.tagType" size="small">{{ providerHealth.status }}</NTag>
          </div>
          <div>
            <span>最近获取</span>
            <strong>{{ providerHealth.lastSync }}</strong>
          </div>
          <p>{{ providerHealth.summary }}</p>
        </div>

        <NForm class="provider-form" :model="providerForm" label-placement="top">
          <NFormItem label="名称">
            <NInput v-model:value="providerForm.name" placeholder="KK / mok / OpenAI" />
          </NFormItem>
          <NFormItem label="协议">
            <NSelect v-model:value="providerForm.protocol" :options="protocolOptions" />
          </NFormItem>
          <NFormItem label="Base URL">
            <NInput v-model:value="providerForm.base_url" placeholder="https://api.example.com" />
          </NFormItem>
          <NFormItem label="API Key">
            <NInput v-model:value="providerForm.api_key" type="password" show-password-on="mousedown" placeholder="编辑时留空保留原密钥" />
          </NFormItem>
          <div class="form-grid">
            <NFormItem label="启用">
              <NSwitch v-model:value="providerForm.is_enabled" />
            </NFormItem>
            <NFormItem label="优先级">
              <NInputNumber v-model:value="providerForm.priority" :min="1" :max="999" />
            </NFormItem>
          </div>
          <NFormItem label="备注">
            <NInput v-model:value="providerForm.notes" type="textarea" placeholder="折扣、额度、负责人" />
          </NFormItem>
        </NForm>

        <NSpace>
          <NButton type="primary" :loading="savingProvider" @click="saveProvider">保存供应商</NButton>
          <NButton :disabled="!activeProviderId" :loading="fetchingModels" @click="fetchProviderModels">获取模型</NButton>
        </NSpace>

        <div v-if="activeProvider" class="provider-meta">
          <span>{{ activeProvider.base_url }}</span>
          <span>模型池 {{ activeProvider.model_count || 0 }}</span>
          <span>可用 {{ activeProvider.visible_model_count || 0 }}</span>
        </div>
      </div>

      <div class="model-panel">
        <div class="section-head">
          <div>
            <h3>模型工作台</h3>
          </div>
          <NSelect v-model:value="activeService" size="small" :options="serviceOptions" class="service-select" />
        </div>

        <NTabs animated>
          <NTabPane name="discovered" tab="发现列表">
            <div class="toolbar">
              <NSpace>
                <NButton size="small" @click="selectAllDiscoveredInService">全选当前类型</NButton>
                <NButton size="small" @click="selectSuccessDiscoveredInService">选择通过项</NButton>
                <NButton size="small" :disabled="!selectedDiscoveredIds.length" :loading="testingDiscovered" @click="testSelectedDiscovered">批量测试</NButton>
              </NSpace>
              <NSpace>
                <NInput v-model:value="namePatch.prefix" size="small" placeholder="前缀 KK-" class="name-input" />
                <NInput v-model:value="namePatch.suffix" size="small" placeholder="后缀 0.1折" class="name-input" />
                <NButton size="small" :disabled="!selectedDiscoveredIds.length" :loading="namingDiscovered" @click="saveSelectedNames">保存名称</NButton>
                <NButton size="small" type="primary" :disabled="!selectedDiscoveredIds.length" :loading="addingToPool" @click="addSelectedToPool">加入模型池</NButton>
              </NSpace>
            </div>

            <NDataTable
              v-if="filteredDiscoveredModels.length"
              v-model:checked-row-keys="selectedDiscoveredIds"
              :columns="discoveredColumns"
              :data="filteredDiscoveredModels"
              :loading="discoveredLoading"
              :row-key="row => row.id"
              size="small"
              striped
            />
            <NEmpty v-else description="暂无发现模型" />
          </NTabPane>

          <NTabPane name="pool" tab="模型池">
            <div class="toolbar">
              <NSpace>
                <NButton size="small" @click="selectAllPoolInService">全选当前类型</NButton>
                <NButton size="small" :disabled="!selectedPoolIds.length" :loading="testingPool" @click="testSelectedPool">批量测试</NButton>
                <NPopconfirm @positive-click="removeSelectedPool">
                  <template #trigger>
                    <NButton size="small" type="error" :disabled="!selectedPoolIds.length" :loading="removingPool">批量移除</NButton>
                  </template>
                  确认从模型池移除选中模型？
                </NPopconfirm>
              </NSpace>
            </div>

            <NDataTable
              v-if="filteredPoolModels.length"
              v-model:checked-row-keys="selectedPoolIds"
              :columns="poolColumns"
              :data="filteredPoolModels"
              :loading="poolLoading"
              :row-key="row => row.id"
              size="small"
              striped
            />
            <NEmpty v-else description="模型池为空" />
          </NTabPane>
        </NTabs>
      </div>
    </section>
  </CommonPage>
</template>

<style scoped>
.model-header,
.section-head,
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.model-header h2,
.section-head h3 {
  margin: 0;
  white-space: nowrap;
}

.eyebrow {
  margin: 0 0 4px;
  color: #6b7280;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: uppercase;
}

.header-actions,
.toolbar {
  flex-wrap: wrap;
}

.summary-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1px;
  margin-bottom: 16px;
  border: 1px solid #e5e7eb;
  background: #e5e7eb;
}

.summary-item {
  min-width: 0;
  padding: 14px 16px;
  background: #fff;
}

.summary-item strong {
  display: block;
  margin-top: 8px;
  overflow: hidden;
  color: #111827;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.workspace {
  display: grid;
  grid-template-columns: minmax(320px, 380px) minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.provider-panel,
.model-panel {
  min-width: 0;
  padding: 16px;
  border: 1px solid #e5e7eb;
  background: #fff;
}

.provider-form {
  margin-top: 14px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.provider-meta {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 14px;
  color: #6b7280;
  font-size: 12px;
}

.provider-health {
  display: grid;
  gap: 8px;
  margin-top: 14px;
  padding: 12px;
  border: 1px solid #dbeafe;
  background: #f8fbff;
  color: #42526b;
  font-size: 12px;
}

.provider-health > div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.provider-health strong {
  color: #111827;
  font-weight: 700;
}

.provider-health p {
  display: -webkit-box;
  margin: 0;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.service-select {
  width: 140px;
}

.toolbar {
  margin-bottom: 12px;
}

.name-input {
  width: 140px;
}

.model-name {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 2px;
}

.model-name strong,
.model-name span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.model-name span {
  color: #6b7280;
  font-size: 12px;
}

.test-state {
  display: grid;
  gap: 4px;
  align-items: start;
}

.test-state span {
  color: #6b7280;
  font-size: 11px;
  line-height: 1.2;
}

@media (max-width: 1100px) {
  .workspace {
    grid-template-columns: 1fr;
  }

  .summary-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .model-header,
  .section-head,
  .toolbar {
    align-items: stretch;
    flex-direction: column;
  }

  .summary-strip {
    grid-template-columns: 1fr;
  }

  .service-select,
  .name-input {
    width: 100%;
  }
}
</style>

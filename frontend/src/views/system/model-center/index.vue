<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  NButton,
  NCheckbox,
  NCheckboxGroup,
  NEmpty,
  NForm,
  NFormItem,
  NInput,
  NInputNumber,
  NSelect,
  NSwitch,
  NTabPane,
  NTag,
  NTabs,
} from 'naive-ui'

import CommonPage from '@/components/page/CommonPage.vue'
import api from '@/api'

defineOptions({ name: '模型管理' })

const providers = ref([])
const models = ref([])
const globalConfig = ref(createGlobalConfig())
const activeProviderId = ref(null)
const activeService = ref('llm')
const providerLoading = ref(false)
const modelLoading = ref(false)
const savingProvider = ref(false)
const syncingProvider = ref(false)
const savingVisible = ref(false)
const applyLoading = ref('')
const testLoading = ref('')
const visibleModelIds = ref([])

const providerForm = reactive(createProviderForm())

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

const providerOptions = computed(() =>
  providers.value.map(item => ({
    label: `${item.name} · ${item.base_url}`,
    value: item.id,
  }))
)

const activeProvider = computed(() =>
  providers.value.find(item => item.id === activeProviderId.value) || null
)

const groupedModels = computed(() => {
  const groups = { llm: [], image: [], speech: [], video: [] }
  for (const item of models.value) {
    const key = groups[item.service_type] ? item.service_type : 'llm'
    groups[key].push(item)
  }
  return groups
})

const visibleModels = computed(() =>
  models.value.filter(item => item.is_visible)
)

const activeModels = computed(() =>
  visibleModels.value.filter(item => item.service_type === activeService.value)
)

const summaryCards = computed(() =>
  Object.entries(serviceMeta).map(([key, meta]) => ({
    key,
    label: meta.label,
    value: globalConfig.value[meta.field] || '未设置',
    type: meta.type,
  }))
)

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
      const next = providers.value.find(item => item.id === activeProviderId.value)
      if (next) fillProviderForm(next)
    }
  } finally {
    providerLoading.value = false
  }
}

async function loadProviderModels() {
  if (!activeProviderId.value) {
    models.value = []
    visibleModelIds.value = []
    return
  }
  modelLoading.value = true
  try {
    const res = await api.getProviderModels({ provider_id: activeProviderId.value })
    models.value = Array.isArray(res.data) ? res.data : []
    visibleModelIds.value = models.value.filter(item => item.is_visible).map(item => item.id)
  } finally {
    modelLoading.value = false
  }
}

function selectProvider(item) {
  activeProviderId.value = item?.id || null
  fillProviderForm(item)
  loadProviderModels()
}

function fillProviderForm(item) {
  Object.assign(providerForm, createProviderForm(), item || {})
  providerForm.api_key = item?.api_key && !String(item.api_key).includes('...') ? item.api_key : ''
}

function startCreateProvider() {
  activeProviderId.value = null
  models.value = []
  visibleModelIds.value = []
  Object.assign(providerForm, createProviderForm())
}

async function saveProvider() {
  savingProvider.value = true
  try {
    const res = await api.saveModelProvider({ ...providerForm, id: activeProviderId.value })
    window.$message?.success('供应商已保存')
    activeProviderId.value = res.data?.id || activeProviderId.value
    await loadProviders()
    await loadProviderModels()
  } finally {
    savingProvider.value = false
  }
}

async function syncProvider() {
  if (!activeProviderId.value) return
  syncingProvider.value = true
  try {
    await api.syncModelProvider({ provider_id: activeProviderId.value })
    window.$message?.success('模型目录已同步')
    await Promise.all([loadProviders(), loadProviderModels()])
  } finally {
    syncingProvider.value = false
  }
}

async function saveVisibleModels() {
  if (!activeProviderId.value) return
  savingVisible.value = true
  try {
    await api.saveProviderVisibleModels({
      provider_id: activeProviderId.value,
      model_ids: visibleModelIds.value,
    })
    window.$message?.success('可选模型已保存')
    await loadProviderModels()
  } finally {
    savingVisible.value = false
  }
}

function selectAllCurrentService() {
  const ids = groupedModels.value[activeService.value].map(item => item.id)
  visibleModelIds.value = Array.from(new Set([...visibleModelIds.value, ...ids]))
}

function clearCurrentService() {
  const ids = new Set(groupedModels.value[activeService.value].map(item => item.id))
  visibleModelIds.value = visibleModelIds.value.filter(id => !ids.has(id))
}

async function applyModel(model) {
  applyLoading.value = String(model.id)
  try {
    await api.applyProviderModel({ model_catalog_id: model.id })
    window.$message?.success(`${serviceMeta[model.service_type].label}已切换为 ${model.model_id}`)
    await Promise.all([loadGlobalConfig(), loadProviderModels()])
  } finally {
    applyLoading.value = ''
  }
}

async function testModel(model) {
  testLoading.value = String(model.id)
  try {
    await api.testProviderModel({ model_catalog_id: model.id })
    window.$message?.success('测试完成')
    await loadProviderModels()
  } finally {
    testLoading.value = ''
  }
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

function testTagType(status) {
  if (status === 'success') return 'success'
  if (status === 'failed') return 'error'
  return 'default'
}
</script>

<template>
  <CommonPage show-footer>
    <template #header>
      <div class="model-header">
        <div>
          <p class="eyebrow">AI Provider Console</p>
          <h2>供应商接入与模型切换</h2>
          <p>管理员配置 Base URL 与密钥，批量同步模型后勾选对用户可见的能力，再为文字、图片、语音、视频分别启用当前模型。</p>
        </div>
        <div class="header-actions">
          <NButton quaternary :loading="providerLoading" @click="loadProviders">刷新供应商</NButton>
          <NButton type="primary" @click="startCreateProvider">新增供应商</NButton>
        </div>
      </div>
    </template>

    <div class="model-page">
      <section class="summary-grid">
        <article v-for="item in summaryCards" :key="item.key" class="summary-card">
          <span>{{ item.label }}</span>
          <strong>{{ item.value }}</strong>
          <NTag :type="item.type" :round="false">当前生效</NTag>
        </article>
      </section>

      <section class="workspace">
        <div class="provider-panel">
          <div class="panel-head">
            <div>
              <p class="eyebrow">Provider</p>
              <h3>手动配置供应商</h3>
            </div>
            <NSelect
              v-model:value="activeProviderId"
              :options="providerOptions"
              clearable
              placeholder="选择已保存供应商"
              @update:value="value => selectProvider(providers.find(item => item.id === value))"
            />
          </div>

          <NForm class="provider-form" :model="providerForm" label-placement="top">
            <NFormItem label="供应商名称">
              <NInput v-model:value="providerForm.name" placeholder="OpenAI / New API / 99hub" />
            </NFormItem>
            <NFormItem label="协议类型">
              <NSelect v-model:value="providerForm.protocol" :options="protocolOptions" />
            </NFormItem>
            <NFormItem label="Base URL">
              <NInput v-model:value="providerForm.base_url" placeholder="https://api.example.com" />
            </NFormItem>
            <NFormItem label="API Key">
              <NInput v-model:value="providerForm.api_key" type="password" show-password-on="mousedown" placeholder="编辑时留空将保留原密钥" />
            </NFormItem>
            <div class="form-row">
              <NFormItem label="启用">
                <NSwitch v-model:value="providerForm.is_enabled" />
              </NFormItem>
              <NFormItem label="优先级">
                <NInputNumber v-model:value="providerForm.priority" :min="1" :max="999" />
              </NFormItem>
            </div>
            <NFormItem label="备注">
              <NInput v-model:value="providerForm.notes" type="textarea" placeholder="可记录用途、额度、负责人" />
            </NFormItem>
          </NForm>

          <div class="panel-actions">
            <NButton type="primary" :loading="savingProvider" @click="saveProvider">保存配置</NButton>
            <NButton :disabled="!activeProviderId" :loading="syncingProvider" @click="syncProvider">批量获取模型</NButton>
          </div>

          <div v-if="activeProvider" class="provider-meta">
            <NTag :type="activeProvider.is_enabled ? 'success' : 'default'" :round="false">
              {{ activeProvider.is_enabled ? '已启用' : '已停用' }}
            </NTag>
            <NTag :round="false">模型 {{ activeProvider.model_count || 0 }}</NTag>
            <NTag :round="false">可见 {{ activeProvider.visible_model_count || 0 }}</NTag>
            <NTag v-if="activeProvider.last_sync_at" :round="false">同步 {{ activeProvider.last_sync_at }}</NTag>
          </div>
        </div>

        <div class="models-panel">
          <div class="panel-head">
            <div>
              <p class="eyebrow">Visibility</p>
              <h3>勾选用户可选模型</h3>
            </div>
            <div class="panel-actions">
              <NButton quaternary @click="selectAllCurrentService">全选当前能力</NButton>
              <NButton quaternary @click="clearCurrentService">清空当前能力</NButton>
              <NButton type="primary" :loading="savingVisible" @click="saveVisibleModels">保存勾选</NButton>
            </div>
          </div>

          <NTabs v-model:value="activeService" type="segment" animated>
            <NTabPane v-for="(meta, key) in serviceMeta" :key="key" :name="key" :tab="meta.label">
              <NCheckboxGroup v-model:value="visibleModelIds">
                <div v-if="groupedModels[key].length" class="model-list">
                  <article v-for="model in groupedModels[key]" :key="model.id" class="model-card">
                    <div class="model-main">
                      <NCheckbox :value="model.id" />
                      <div>
                        <strong>{{ model.model_id }}</strong>
                        <p>{{ model.provider_name || activeProvider?.name || '供应商' }} · {{ model.owned_by || model.source_kind }}</p>
                        <div class="tag-row">
                          <NTag v-if="model.is_visible" type="success" :round="false">可选</NTag>
                          <NTag v-if="globalConfig[meta.field] === model.model_id" type="primary" :round="false">当前生效</NTag>
                          <NTag :type="testTagType(model.test_status)" :round="false">{{ model.test_status || '未测试' }}</NTag>
                          <NTag v-if="model.supports_image_input" :round="false">图生视频</NTag>
                        </div>
                        <small v-if="model.test_message">{{ model.test_message }}</small>
                      </div>
                    </div>
                    <div class="model-actions">
                      <NButton size="small" :loading="testLoading === String(model.id)" @click="testModel(model)">测试</NButton>
                      <NButton size="small" type="primary" :loading="applyLoading === String(model.id)" @click="applyModel(model)">设为当前</NButton>
                    </div>
                  </article>
                </div>
                <NEmpty v-else :description="modelLoading ? '正在加载模型' : '暂无模型，先保存供应商并批量获取模型'" />
              </NCheckboxGroup>
            </NTabPane>
          </NTabs>
        </div>
      </section>
    </div>
  </CommonPage>
</template>

<style scoped>
.model-header,
.header-actions,
.panel-head,
.panel-actions,
.form-row,
.provider-meta,
.tag-row,
.model-main,
.model-actions {
  display: flex;
  gap: 12px;
}

.model-header,
.panel-head {
  align-items: flex-end;
  justify-content: space-between;
}

.model-header h2,
.panel-head h3 {
  margin: 0;
  color: var(--app-text);
}

.model-header p:last-child {
  max-width: 880px;
  margin: 8px 0 0;
  color: var(--app-muted);
  line-height: 1.7;
}

.eyebrow {
  margin: 0 0 6px;
  color: var(--brand-primary);
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
}

.model-page,
.summary-grid,
.workspace,
.provider-form,
.model-list {
  display: grid;
  gap: 16px;
}

.summary-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.summary-card,
.provider-panel,
.models-panel,
.model-card {
  border: 1px solid var(--shell-border);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.78);
  box-shadow: var(--soft-shadow);
}

.summary-card {
  display: grid;
  gap: 8px;
  padding: 16px;
}

.summary-card span,
.model-card p,
.model-card small {
  color: var(--app-muted);
}

.summary-card strong,
.model-card strong {
  color: var(--app-text);
}

.workspace {
  grid-template-columns: minmax(360px, 0.8fr) minmax(520px, 1.2fr);
  align-items: start;
}

.provider-panel,
.models-panel {
  padding: 18px;
}

.provider-form {
  margin-top: 16px;
}

.form-row {
  align-items: center;
}

.provider-meta,
.tag-row {
  flex-wrap: wrap;
}

.provider-meta {
  margin-top: 14px;
}

.models-panel {
  min-width: 0;
}

.model-list {
  margin-top: 16px;
}

.model-card {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 14px;
}

.model-main {
  min-width: 0;
  align-items: flex-start;
}

.model-main p {
  margin: 4px 0 8px;
}

.model-main small {
  display: block;
  margin-top: 8px;
}

.model-actions {
  flex-shrink: 0;
}

@media (max-width: 1200px) {
  .summary-grid,
  .workspace {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .model-header,
  .header-actions,
  .panel-head,
  .panel-actions,
  .model-card {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>

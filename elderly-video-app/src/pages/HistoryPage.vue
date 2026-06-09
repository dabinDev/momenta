<template>
  <div class="workspace workspace--history">
    <article class="surface-card history-card">
      <div class="section-head history-head">
        <div>
          <p class="eyebrow">创作记录</p>
          <h3>历史记录</h3>
          <p>文案、图片和视频结果都会保存在这里，可按创作类型和任务状态筛选查看。</p>
        </div>
        <div class="button-row history-head__actions">
          <button class="secondary-btn" type="button" :disabled="loading" @click="loadHistory(true)">
            {{ loading ? '刷新中...' : '刷新' }}
          </button>
          <button class="ghost-btn" type="button" @click="handleClearAll">清空记录</button>
        </div>
      </div>

      <div class="summary-row">
        <div class="summary-chip">
          <strong>{{ summary.total || 0 }}</strong>
          <span>全部</span>
        </div>
        <div class="summary-chip summary-chip--success">
          <strong>{{ summary.completed || 0 }}</strong>
          <span>已完成</span>
        </div>
        <div class="summary-chip summary-chip--warn">
          <strong>{{ summary.processing || 0 }}</strong>
          <span>处理中</span>
        </div>
        <div class="summary-chip summary-chip--danger">
          <strong>{{ summary.failed || 0 }}</strong>
          <span>失败</span>
        </div>
      </div>

      <section class="history-filter-panel">
        <div class="history-filter-group">
          <span>创作类型</span>
          <div class="chip-row chip-row--filter">
            <button
              v-for="item in typeFilters"
              :key="item.value"
              class="chip chip--button"
              :class="{ 'is-active': typeFilter === item.value }"
              type="button"
              @click="changeTypeFilter(item.value)"
            >
              {{ item.label }}
            </button>
          </div>
        </div>
        <div class="history-filter-group">
          <span>任务状态</span>
          <div class="chip-row chip-row--filter">
            <button
              v-for="item in statusFilters"
              :key="item.value"
              class="chip chip--button"
              :class="{ 'is-active': statusFilter === item.value }"
              type="button"
              @click="changeStatusFilter(item.value)"
            >
              {{ item.label }}
            </button>
          </div>
        </div>
      </section>

      <div v-if="loading && !tasks.length" class="empty-placeholder">正在加载创作记录...</div>
      <div v-else-if="!tasks.length" class="empty-placeholder">{{ emptyText }}</div>
      <div v-else class="task-list history-list">
        <TaskCard
          v-for="task in tasks"
          :key="task.id"
          :task="task"
          @play="handlePlay"
          @download="handleDownload"
          @retry="handleRetry"
          @remove="handleDelete"
        />
      </div>

      <div v-if="pagination.total > pagination.pageSize" class="pagination-row">
        <button class="ghost-btn" type="button" :disabled="pagination.page <= 1" @click="loadHistory(false, pagination.page - 1)">
          上一页
        </button>
        <span>第 {{ pagination.page }} / {{ totalPages }} 页</span>
        <button
          class="ghost-btn"
          type="button"
          :disabled="pagination.page >= totalPages"
          @click="loadHistory(false, pagination.page + 1)"
        >
          下一页
        </button>
      </div>
    </article>

    <VideoPreviewSheet
      v-model="preview.visible"
      :url="preview.url"
      @download="handleDownload(preview.task)"
    />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'

import * as api from '@/api'
import TaskCard from '@/components/TaskCard.vue'
import VideoPreviewSheet from '@/components/VideoPreviewSheet.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { isWeChatBrowser } from '@/utils/browser'
import { APP_TAB_RESELECT_EVENT, emitRechargeRequest } from '@/utils/events'
import {
  HISTORY_STATUS_FILTERS,
  HISTORY_TYPE_FILTERS,
  buildHistoryQuery,
} from '@/utils/historyItems'

const authStore = useAuthStore()
const toastStore = useToastStore()

const typeFilters = HISTORY_TYPE_FILTERS
const statusFilters = HISTORY_STATUS_FILTERS

const typeFilter = ref('all')
const statusFilter = ref('all')
const loading = ref(false)
const tasks = ref([])
const summary = ref({
  total: 0,
  completed: 0,
  processing: 0,
  failed: 0,
})
const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0,
})
const preview = reactive({
  visible: false,
  url: '',
  task: null,
})
const pollTimer = ref(null)
const polling = ref(false)

const totalPages = computed(() =>
  Math.max(1, Math.ceil((pagination.total || 0) / pagination.pageSize))
)
const hasProcessingTasks = computed(() =>
  tasks.value.some((task) => ['queued', 'processing'].includes(task?.status))
)
const emptyText = computed(() => {
  if (typeFilter.value === 'copy') {
    return '还没有文案创作记录，去文案页生成一条试试。'
  }
  if (typeFilter.value === 'image') {
    return '还没有图片创作记录，去图片页生成一张试试。'
  }
  if (typeFilter.value === 'video') {
    return '还没有视频创作记录，去视频页生成一条试试。'
  }
  return '还没有创作记录，先去创建页面生成内容吧。'
})

async function loadHistory(reset = false, page = 1) {
  loading.value = true
  try {
    const list = await api.listTasks(
      buildHistoryQuery({
        page,
        pageSize: pagination.pageSize,
        status: statusFilter.value,
        type: typeFilter.value,
      })
    )
    tasks.value = Array.isArray(list?.items) ? list.items : []
    pagination.page = Number(list?.page || page)
    pagination.total = Number(list?.total || 0)
    try {
      summary.value = await api.getTaskSummary()
    } catch (_) {
      // Keep the last summary snapshot when the stats request fails.
    }
    syncPolling()
    if (reset) {
      await authStore.fetchCurrentUser()
    }
  } catch (error) {
    toastStore.push(error.message || '加载历史记录失败', 'danger')
  } finally {
    loading.value = false
  }
}

function startPolling() {
  if (pollTimer.value || !hasProcessingTasks.value) {
    return
  }
  pollTimer.value = window.setInterval(async () => {
    if (polling.value || loading.value || document.hidden) {
      return
    }
    polling.value = true
    try {
      await loadHistory(false, pagination.page)
    } finally {
      polling.value = false
    }
  }, 3000)
}

function stopPolling() {
  if (!pollTimer.value) {
    return
  }
  window.clearInterval(pollTimer.value)
  pollTimer.value = null
}

function syncPolling() {
  if (hasProcessingTasks.value) {
    startPolling()
    return
  }
  stopPolling()
}

function changeTypeFilter(nextFilter) {
  if (typeFilter.value === nextFilter) {
    return
  }
  typeFilter.value = nextFilter
  loadHistory(true, 1)
}

function changeStatusFilter(nextFilter) {
  if (statusFilter.value === nextFilter) {
    return
  }
  statusFilter.value = nextFilter
  loadHistory(true, 1)
}

function handlePlay(task) {
  preview.url = task.video_url || task.videoUrl || ''
  preview.task = task
  preview.visible = true
}

async function handleDownload(task) {
  if (!task?.id) {
    return
  }
  if (isWeChatBrowser()) {
    toastStore.push('微信内不支持直接下载，请在系统浏览器中打开', 'warn', 3200)
    return
  }

  try {
    const response = await api.downloadTaskVideo(task.id)
    const contentDisposition = response.headers['content-disposition'] || ''
    const matched = contentDisposition.match(/filename=\"?([^"]+)\"?/)
    const fileName = matched?.[1] || `赛隆视创-${task.id}.mp4`
    const url = window.URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = url
    link.download = decodeURIComponent(fileName)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    toastStore.push('视频开始下载', 'success')
  } catch (error) {
    toastStore.push(error.message || '下载失败', 'danger')
  }
}

async function handleRetry(task) {
  try {
    await api.retryTask(task.id)
    toastStore.push('任务已重新提交', 'success')
    await Promise.all([loadHistory(true, pagination.page), authStore.fetchCurrentUser()])
  } catch (error) {
    if (String(error.message || '').includes('积分不足')) {
      emitRechargeRequest('insufficient-points')
      toastStore.push('积分不足，请先充值后再重新生成视频', 'warn', 3200)
      return
    }
    toastStore.push(error.message || '重新生成失败', 'danger')
  }
}

async function handleDelete(task) {
  if (!window.confirm('确定删除这条创作记录吗？')) {
    return
  }

  try {
    await api.deleteTask(task.id)
    toastStore.push('创作记录已删除', 'success')
    await loadHistory(true, pagination.page)
  } catch (error) {
    toastStore.push(error.message || '删除失败', 'danger')
  }
}

async function handleClearAll() {
  if (!tasks.value.length) {
    return
  }
  if (!window.confirm('确定清空当前账号的历史记录吗？')) {
    return
  }
  try {
    await api.clearTasks()
    toastStore.push('历史记录已清空', 'success')
    await loadHistory(true, 1)
  } catch (error) {
    toastStore.push(error.message || '清空失败', 'danger')
  }
}

function handleTabReselect(event) {
  if (event.detail?.tab === 'history') {
    loadHistory(true, 1)
  }
}

onMounted(async () => {
  await loadHistory(true, 1)
  window.addEventListener(APP_TAB_RESELECT_EVENT, handleTabReselect)
})

onBeforeUnmount(() => {
  stopPolling()
  window.removeEventListener(APP_TAB_RESELECT_EVENT, handleTabReselect)
})
</script>

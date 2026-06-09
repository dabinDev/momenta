<template>
  <article class="task-card" :data-type="itemType">
    <div class="task-card__head">
      <div class="task-card__title-wrap">
        <div class="task-card__type-line">
          <span class="task-type-badge">{{ typeLabel }}</span>
          <span class="task-card__time">{{ formatDateTime(task.created_at || task.createdAt) }}</span>
        </div>
        <h4>{{ title }}</h4>
      </div>
      <StatusPill :label="status.label" :tone="status.tone" />
    </div>

    <p v-if="task.error_message || task.errorMessage" class="task-card__error">
      {{ task.error_message || task.errorMessage }}
    </p>

    <template v-else-if="itemType === 'image'">
      <div v-if="imageUrl" class="task-card__image">
        <img :src="imageUrl" :alt="title" />
      </div>
      <p class="task-card__prompt">{{ task.prompt || task.display_text || task.displayText || '暂无图片描述' }}</p>
    </template>

    <template v-else-if="itemType === 'copy'">
      <p class="task-card__copy">{{ copyText || '暂无文案内容' }}</p>
    </template>

    <p v-else class="task-card__prompt">{{ task.prompt || task.display_text || task.displayText || '暂无提示词' }}</p>

    <div class="task-card__meta">
      <span v-if="itemType === 'video'">{{ formatDuration(task.duration) }}</span>
      <span v-if="pointsLabel">{{ pointsLabel }}</span>
      <span>{{ modeLabel }}</span>
    </div>

    <div class="task-card__actions">
      <button
        v-if="canPlay"
        class="secondary-btn"
        type="button"
        @click="$emit('play', task)"
      >
        播放
      </button>
      <button
        v-if="canDownload"
        class="secondary-btn"
        type="button"
        @click="$emit('download', task)"
      >
        下载
      </button>
      <button
        v-if="itemType === 'copy' && copyText"
        class="secondary-btn"
        type="button"
        @click="copyToClipboard"
      >
        复制文案
      </button>
      <a
        v-if="itemType === 'image' && imageUrl"
        class="secondary-btn"
        :href="imageUrl"
        target="_blank"
        rel="noreferrer"
      >
        查看图片
      </a>
      <button
        v-if="canRetry"
        class="secondary-btn"
        type="button"
        @click="$emit('retry', task)"
      >
        重新生成
      </button>
      <button class="ghost-btn" type="button" @click="$emit('remove', task)">
        删除
      </button>
    </div>
  </article>
</template>

<script setup>
import { computed } from 'vue'

import StatusPill from '@/components/StatusPill.vue'
import { formatDateTime, formatDuration, statusMeta } from '@/utils/format'
import { getHistoryItemType, getHistoryTypeLabel } from '@/utils/historyItems'

const props = defineProps({
  task: {
    type: Object,
    required: true,
  },
})

defineEmits(['play', 'download', 'retry', 'remove'])

const itemType = computed(() => getHistoryItemType(props.task))
const typeLabel = computed(() => getHistoryTypeLabel(props.task))

const payload = computed(() => {
  const raw = props.task.provider_payload || props.task.providerPayload
  if (!raw || typeof raw !== 'object') {
    return {}
  }
  return raw.data && typeof raw.data === 'object' ? raw.data : raw
})

const copyText = computed(() =>
  String(payload.value.text || props.task.prompt || props.task.display_text || props.task.displayText || '').trim()
)

const imageUrl = computed(() => {
  const images = payload.value.images
  return String(
    props.task.cover_image_url ||
      props.task.coverImageUrl ||
      payload.value.image_url ||
      payload.value.url ||
      (Array.isArray(images) ? images[0] : '') ||
      ''
  ).trim()
})

const title = computed(() => {
  if (itemType.value === 'copy') {
    return props.task.input_text || props.task.inputText || '未命名文案'
  }
  if (itemType.value === 'image') {
    return props.task.input_text || props.task.inputText || props.task.prompt || '未命名图片'
  }
  return props.task.display_text || props.task.displayText || props.task.prompt || '未命名视频任务'
})

const status = computed(() => statusMeta(props.task.status))

const pointsLabel = computed(() => {
  const cost = Number(props.task.points_cost ?? props.task.pointsCost ?? 0)
  const refunded = props.task.points_refunded === true || props.task.pointsRefunded === true
  if (cost <= 0) {
    return ''
  }
  return refunded ? `已退回 ${cost} 积分` : `已扣 ${cost} 积分`
})

const modeLabel = computed(() => {
  if (itemType.value !== 'video') {
    return typeLabel.value
  }
  switch (props.task.creation_mode || props.task.creationMode) {
    case 'starter':
      return '入门'
    case 'custom':
      return '自定义'
    default:
      return '视频创作'
  }
})

const canPlay = computed(() =>
  itemType.value === 'video' &&
  props.task.status === 'completed' &&
  Boolean(props.task.video_url || props.task.videoUrl)
)
const canDownload = canPlay
const canRetry = computed(() => itemType.value === 'video' && props.task.status === 'failed')

async function copyToClipboard() {
  await navigator.clipboard.writeText(copyText.value)
}
</script>

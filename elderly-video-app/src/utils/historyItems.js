export const HISTORY_TYPE_FILTERS = [
  { label: '全部', value: 'all' },
  { label: '文案创作', value: 'copy' },
  { label: '图片创作', value: 'image' },
  { label: '视频创作', value: 'video' },
]

export const HISTORY_STATUS_FILTERS = [
  { label: '全部', value: 'all' },
  { label: '已完成', value: 'completed' },
  { label: '处理中', value: 'processing' },
  { label: '失败', value: 'failed' },
]

export function getHistoryItemType(task) {
  const taskType = String(task?.task_type || task?.taskType || '').trim()
  if (taskType === 'copywriting') {
    return 'copy'
  }
  if (taskType === 'image_generation') {
    return 'image'
  }
  return 'video'
}

export function getHistoryTypeLabel(task) {
  switch (getHistoryItemType(task)) {
    case 'copy':
      return '文案创作'
    case 'image':
      return '图片创作'
    default:
      return '视频创作'
  }
}

export function buildHistoryQuery({ page, pageSize, status, type }) {
  return {
    page,
    limit: pageSize,
    filter: status || 'all',
    type: type || 'all',
  }
}

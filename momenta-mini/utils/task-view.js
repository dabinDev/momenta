const { formatDateTime, formatDuration, statusMeta } = require('./format')

function buildPointsLabel(task) {
  const cost = Number(((task && (task.points_cost ?? task.pointsCost)) || 0))
  const refunded = Boolean(task && (task.points_refunded === true || task.pointsRefunded === true))
  if (cost <= 0) {
    return ''
  }
  return refunded ? `已退回 ${cost} 积分` : `已扣 ${cost} 积分`
}

function buildModeLabel(task) {
  switch (String((task && (task.creation_mode || task.creationMode || task.task_type)) || '').toLowerCase()) {
    case 'starter':
      return '入门'
    case 'custom':
      return '自定义'
    case 'simple':
      return '简易'
    case 'image_to_video':
      return '图生视频'
    case 'text_to_video':
      return '文生视频'
    default:
      return '简易'
  }
}

function normalizeTask(task) {
  return Object.assign({}, task, {
    statusMeta: statusMeta(task && task.status),
    createdAtLabel: formatDateTime(task && (task.created_at || task.createdAt)),
    durationLabel: formatDuration(task && task.duration),
    pointsLabel: buildPointsLabel(task),
    modeLabel: buildModeLabel(task),
    displayTitle: (task && (task.display_text || task.displayText || task.prompt)) || '未命名任务',
    playableUrl: (task && (task.video_url || task.videoUrl)) || '',
  })
}

function normalizeTaskList(items) {
  return (Array.isArray(items) ? items : []).map(normalizeTask)
}

function hasProcessingTasks(items) {
  return (Array.isArray(items) ? items : []).some((task) => {
    const status = String((task && task.status) || '').toLowerCase()
    return status === 'queued' || status === 'processing'
  })
}

function buildPaginationState(page, total, limit) {
  const safePage = Math.max(1, Number(page || 1))
  const safeLimit = Math.max(1, Number(limit || 10))
  const safeTotal = Math.max(0, Number(total || 0))
  const totalPages = Math.max(1, Math.ceil(safeTotal / safeLimit))
  return {
    page: safePage,
    total: safeTotal,
    limit: safeLimit,
    totalPages,
    canPrev: safePage > 1,
    canNext: safePage < totalPages,
  }
}

module.exports = {
  buildPointsLabel,
  buildModeLabel,
  normalizeTask,
  normalizeTaskList,
  hasProcessingTasks,
  buildPaginationState,
}

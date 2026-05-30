function normalizeStatus(status) {
  return String(status || '').trim().toLowerCase()
}

function statusMeta(status) {
  switch (normalizeStatus(status)) {
    case 'completed':
      return { label: '已完成', tone: 'success' }
    case 'failed':
      return { label: '已失败', tone: 'danger' }
    case 'queued':
      return { label: '排队中', tone: 'warn' }
    case 'processing':
      return { label: '生成中', tone: 'primary' }
    default:
      return { label: '处理中', tone: 'muted' }
  }
}

function formatDateTime(value) {
  if (!value) {
    return '--'
  }
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) {
    return String(value)
  }
  const year = date.getFullYear()
  const month = `${date.getMonth() + 1}`.padStart(2, '0')
  const day = `${date.getDate()}`.padStart(2, '0')
  const hour = `${date.getHours()}`.padStart(2, '0')
  const minute = `${date.getMinutes()}`.padStart(2, '0')
  return `${year}-${month}-${day} ${hour}:${minute}`
}

function formatDuration(seconds) {
  const value = Number(seconds || 0)
  return value > 0 ? `${value} 秒` : '--'
}

module.exports = {
  statusMeta,
  formatDateTime,
  formatDuration,
}

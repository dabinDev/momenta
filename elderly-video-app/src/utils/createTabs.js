export const CREATE_TABS = [
  {
    key: 'copy',
    label: '文案',
    icon: '/create-tabs/copy.png',
  },
  {
    key: 'image',
    label: '图片',
    icon: '/create-tabs/image.png',
  },
  {
    key: 'video',
    label: '视频',
    icon: '',
  },
]

export const COPY_TEMPLATES = [
  { key: 'sales', label: '带货' },
  { key: 'intro', label: '介绍' },
  { key: 'blessing', label: '祝福' },
  { key: 'spoken', label: '口播' },
]

export const CREATION_COSTS = {
  copy: 0,
  image: 1,
}

export function creationCostFor(tabKey) {
  return Number(CREATION_COSTS[tabKey] || 0)
}

export function creationCostLabel(tabKey, user) {
  if (tabKey === 'copy') {
    return '免费'
  }
  if (!user || !user.pointsEnabled) {
    return ''
  }
  const cost = creationCostFor(tabKey)
  return cost > 0 ? `${cost}积分` : '免费'
}

export function canConsumePointsForCreation(tabKey, user) {
  const cost = creationCostFor(tabKey)
  if (!user || !user.pointsEnabled || cost <= 0) {
    return { ok: true, reason: '', cost }
  }

  const balance = Number(user.pointsBalance || 0)
  if (balance >= cost) {
    return { ok: true, reason: '', cost }
  }

  if (user.rechargeEnabled && user.paymentEnabled) {
    return { ok: false, reason: 'recharge', cost }
  }
  return { ok: false, reason: 'disabled', cost }
}

export function buildImageCreationPayload({ prompt, uploadedImages }) {
  return {
    prompt: String(prompt || '').trim(),
    images: (Array.isArray(uploadedImages) ? uploadedImages : [])
      .map((item) => item?.path || item?.url)
      .filter(Boolean),
  }
}

export function hasImageCreationSignal(payload) {
  return Boolean(String(payload?.prompt || '').trim() || payload?.images?.length)
}

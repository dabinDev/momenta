const { getToken, clearSession } = require('../utils/storage')

function normalizeError(payload, fallbackMessage) {
  if (payload && typeof payload === 'object') {
    return (
      payload.msg ||
      payload.detail ||
      (payload.error && payload.error.message) ||
      fallbackMessage
    )
  }
  if (typeof payload === 'string' && payload.trim()) {
    return payload.trim()
  }
  return fallbackMessage
}

function request(options) {
  const app = getApp()
  const token = getToken()
  const headers = Object.assign(
    {
      'Content-Type': 'application/json',
    },
    options.headers || {}
  )
  if (token) {
    headers.Authorization = `Bearer ${token}`
    headers.token = token
  }

  return new Promise((resolve, reject) => {
    wx.request({
      url: `${app.globalData.apiBaseUrl}${options.url}`,
      method: options.method || 'GET',
      data: options.data,
      header: headers,
      timeout: options.timeout || 120000,
      success(response) {
        const payload = response.data || {}
        if (response.statusCode === 401) {
          clearSession()
        }
        if (response.statusCode >= 400 || payload.success === false || Number(payload.code || 200) >= 400) {
          reject({
            statusCode: response.statusCode,
            message: normalizeError(payload, '请求处理失败，请稍后重试'),
            payload,
          })
          return
        }
        resolve(payload.data)
      },
      fail(error) {
        reject({
          statusCode: 0,
          message: error.errMsg || '网络请求失败，请稍后重试',
          payload: null,
        })
      },
    })
  })
}

function uploadFile({ url, filePath, name, formData, timeout }) {
  const app = getApp()
  const token = getToken()
  const header = {}
  if (token) {
    header.Authorization = `Bearer ${token}`
    header.token = token
  }
  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: `${app.globalData.apiBaseUrl}${url}`,
      filePath,
      name,
      formData,
      timeout: timeout || 180000,
      header,
      success(response) {
        let payload = {}
        try {
          payload = JSON.parse(response.data)
        } catch (_) {
          payload = {}
        }
        if (Number(response.statusCode || 200) >= 400 || payload.success === false || Number(payload.code || 200) >= 400) {
          reject({
            statusCode: response.statusCode,
            message: normalizeError(payload, '上传失败，请稍后重试'),
            payload,
          })
          return
        }
        resolve(payload.data)
      },
      fail(error) {
        reject({
          statusCode: 0,
          message: error.errMsg || '上传失败，请稍后重试',
          payload: null,
        })
      },
    })
  })
}

module.exports = {
  request,
  uploadFile,
}

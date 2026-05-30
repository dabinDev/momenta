const { request, uploadFile } = require('./request')
const {
  buildAccountBindPayload,
  buildInviteActivationPayload,
  buildWechatLoginPayload,
} = require('../utils/wechat-auth')

function login(data) {
  return request({
    url: '/api/v1/base/access_token',
    method: 'POST',
    data,
  })
}

function registerAccount(data) {
  return request({
    url: '/api/v1/base/register',
    method: 'POST',
    data,
  })
}

function forgotPassword(data) {
  return request({
    url: '/api/v1/base/forgot_password',
    method: 'POST',
    data,
  })
}

function wechatLogin(data) {
  return request({
    url: '/api/v1/wechat/auth/login',
    method: 'POST',
    data: buildWechatLoginPayload(data),
  })
}

function bindWechatAccount(data) {
  return request({
    url: '/api/v1/wechat/auth/bind-account',
    method: 'POST',
    data: buildAccountBindPayload(data),
  })
}

function activateWechatInvite(data) {
  return request({
    url: '/api/v1/wechat/auth/activate-invite',
    method: 'POST',
    data: buildInviteActivationPayload(data),
  })
}

function bindWechatPhone(data) {
  return request({
    url: '/api/v1/wechat/auth/bind-phone',
    method: 'POST',
    data,
  })
}

function getCurrentUser() {
  return request({
    url: '/api/v1/base/userinfo',
  })
}

function updateCurrentProfile(data) {
  return request({
    url: '/api/v1/base/update_profile',
    method: 'POST',
    data,
  })
}

function changePassword(data) {
  return request({
    url: '/api/v1/base/change_password',
    method: 'POST',
    data,
  })
}

function fetchWorkbench() {
  return request({
    url: '/api/create-workbench',
  })
}

function correctText(data) {
  return request({
    url: '/api/correct-text',
    method: 'POST',
    data,
  })
}

function generatePrompt(data) {
  return request({
    url: '/api/generate-prompt',
    method: 'POST',
    data,
  })
}

function createSimpleTask(data) {
  return request({
    url: '/api/tasks',
    method: 'POST',
    data,
  })
}

function createStarterTask(data) {
  return request({
    url: '/api/starter-tasks',
    method: 'POST',
    data,
  })
}

function createCustomTask(data) {
  return request({
    url: '/api/custom-tasks',
    method: 'POST',
    data,
  })
}

function getTask(taskId) {
  return request({
    url: `/api/tasks/${taskId}`,
  })
}

function listTasks(params) {
  return request({
    url: '/api/tasks',
    data: params,
  })
}

function getTaskSummary() {
  return request({
    url: '/api/tasks/summary',
  })
}

function retryTask(taskId) {
  return request({
    url: `/api/tasks/${taskId}/retry`,
    method: 'POST',
  })
}

function deleteTask(taskId) {
  return request({
    url: `/api/tasks/${taskId}`,
    method: 'DELETE',
  })
}

function clearTasks() {
  return request({
    url: '/api/tasks',
    method: 'DELETE',
  })
}

function fetchInviteOverview() {
  return request({
    url: '/api/invite/overview',
  })
}

function fetchPointsSummary() {
  return request({
    url: '/api/points/summary',
  })
}

function fetchRechargeProducts() {
  return request({
    url: '/api/recharge/products',
  })
}

function fetchRechargeOrders(params) {
  return request({
    url: '/api/recharge/orders',
    data: params,
  })
}

function createRechargeOrder(data) {
  return request({
    url: '/api/recharge/orders',
    method: 'POST',
    data,
  })
}

function checkLatestRelease(params) {
  return request({
    url: '/api/app/releases/latest',
    data: params,
  })
}

function uploadImages(filePaths) {
  return Promise.all(
    filePaths.map((filePath) =>
      uploadFile({
        url: '/api/upload-images',
        filePath,
        name: 'images',
      })
    )
  ).then((items) => {
    const images = []
    items.forEach((item) => {
      if (Array.isArray(item && item.images)) {
        images.push(...item.images)
      }
    })
    return { images }
  })
}

function uploadReferenceVideo(filePath) {
  return uploadFile({
    url: '/api/upload-reference-video',
    filePath,
    name: 'video',
  })
}

function transcribeAudio(filePath, taskId) {
  return uploadFile({
    url: '/api/voice/transcribe',
    filePath,
    name: 'audio',
    formData: taskId ? { task_id: taskId } : undefined,
  })
}

module.exports = {
  login,
  registerAccount,
  forgotPassword,
  wechatLogin,
  bindWechatAccount,
  activateWechatInvite,
  bindWechatPhone,
  getCurrentUser,
  updateCurrentProfile,
  changePassword,
  fetchWorkbench,
  correctText,
  generatePrompt,
  createSimpleTask,
  createStarterTask,
  createCustomTask,
  getTask,
  listTasks,
  getTaskSummary,
  retryTask,
  deleteTask,
  clearTasks,
  fetchInviteOverview,
  fetchPointsSummary,
  fetchRechargeProducts,
  fetchRechargeOrders,
  createRechargeOrder,
  checkLatestRelease,
  uploadImages,
  uploadReferenceVideo,
  transcribeAudio,
}

const authStore = require('./stores/auth')
const storage = require('./utils/storage')

App({
  globalData: {
    user: null,
    latestRelease: null,
    apiBaseUrl: 'https://memo.cylonai.cn',
  },

  onLaunch(options) {
    authStore.hydrate()
    this.globalData.user = authStore.getUser()
    const inviteCode = options && options.query && options.query.inviteCode
    if (inviteCode) {
      storage.setShareInviteCode(inviteCode)
    }
  },
})

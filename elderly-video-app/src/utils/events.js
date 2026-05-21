export const APP_TAB_RESELECT_EVENT = 'cylon-app-tab-reselect'
export const APP_RECHARGE_REQUEST_EVENT = 'cylon-app-recharge-request'

export function emitTabReselect(tab) {
  window.dispatchEvent(
    new CustomEvent(APP_TAB_RESELECT_EVENT, {
      detail: { tab },
    })
  )
}

export function emitRechargeRequest(reason = '') {
  window.dispatchEvent(
    new CustomEvent(APP_RECHARGE_REQUEST_EVENT, {
      detail: { reason },
    })
  )
}

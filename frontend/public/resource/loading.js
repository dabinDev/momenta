function addThemeColorCssVars() {
  const key = '__THEME_COLOR__'
  const defaultColor = '#438DFF'
  const themeColor = window.localStorage.getItem(key) || defaultColor
  const cssVars = `--primary-color: ${themeColor}`
  document.documentElement.style.cssText = cssVars
}

function initLoadingLogo(id) {
  const appEl = document.querySelector(id)
  if (!appEl) {
    return
  }
  const mark = document.createElement('img')
  mark.className = 'loading-logo__mark'
  mark.src = `${window.__APP_BASE__ || '/'}cylon-icon.png`
  mark.alt = '赛隆视创'
  appEl.appendChild(mark)
}

addThemeColorCssVars()
initLoadingLogo('#loadingLogo')

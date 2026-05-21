<template>
  <router-link class="side-logo" to="/">
    <div class="side-logo__mark">
      <img class="side-logo__mark-image" :src="logoSrc" alt="赛隆视创" />
    </div>
    <div v-show="!appStore.collapsed" class="side-logo__copy">
      <p class="side-logo__eyebrow">赛隆视创</p>
      <h2>{{ title }}</h2>
      <span>管理后台</span>
    </div>
  </router-link>
</template>

<script setup>
import { useAppStore } from '@/store'

const title = import.meta.env.VITE_TITLE
const publicPath = import.meta.env.VITE_PUBLIC_PATH || '/'
const logoSrc = `${publicPath}cylon-icon.png`
const appStore = useAppStore()
</script>

<style scoped>
.side-logo {
  display: flex;
  align-items: center;
  gap: 14px;
  margin: 10px;
  padding: 14px 16px;
  border: 1px solid rgba(67, 141, 255, 0.08);
  border-radius: 18px;
  background: rgba(247, 252, 255, 0.7);
  box-shadow: var(--soft-shadow);
  backdrop-filter: blur(18px);
}

.side-logo__mark {
  position: relative;
  display: grid;
  width: 46px;
  height: 46px;
  place-items: center;
  overflow: hidden;
  border-radius: 14px;
  background: #ffffff;
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.36),
    0 10px 22px rgba(37, 95, 214, 0.22);
}

.side-logo__mark-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.side-logo__copy {
  min-width: 0;
}

.side-logo__eyebrow {
  margin: 0 0 4px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--brand-primary);
}

.side-logo__copy h2 {
  margin: 0;
  overflow: hidden;
  font-size: 18px;
  font-weight: 800;
  color: var(--app-text);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.side-logo__copy span {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: var(--app-muted);
}
</style>

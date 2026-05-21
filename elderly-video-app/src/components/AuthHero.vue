<template>
  <section class="auth-hero">
    <BrandMark :size="84" :radius="24" />
    <div class="auth-hero__copy">
      <p class="eyebrow">赛隆视创</p>
      <h1>面向高效创作的 AI 视频生成平台</h1>
      <p>
        保持和 App 一致的极光蓝层次、轻玻璃结构与三段式主导航，把登录、创作、记录、设置统一到同一套后端服务。
      </p>
    </div>
    <div v-if="apkDownloadUrl" class="auth-hero__actions">
      <a class="primary-btn auth-hero__download" :href="apkDownloadUrl" target="_blank" rel="noopener">
        下载 Android APK
      </a>
      <span>V1.3.6 正式版</span>
    </div>
    <div class="auth-hero__pills">
      <span>语音输入</span>
      <span>一键生成</span>
      <span>邀请注册</span>
    </div>
  </section>
</template>

<script setup>
import BrandMark from '@/components/BrandMark.vue'

const apkDownloadUrl = String(import.meta.env.VITE_APK_DOWNLOAD_URL || '').trim()
</script>

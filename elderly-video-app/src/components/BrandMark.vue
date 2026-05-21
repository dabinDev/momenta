<template>
  <div class="brand-mark" :style="styleObject">
    <img class="brand-mark__image" src="/cylon-icon.png" alt="赛隆视创" />
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  size: {
    type: Number,
    default: 64,
  },
  radius: {
    type: Number,
    default: 22,
  },
})

const styleObject = computed(() => ({
  width: `${props.size}px`,
  height: `${props.size}px`,
  borderRadius: `${props.radius}px`,
  '--brand-mark-size': `${props.size}px`,
}))
</script>

<style scoped>
.brand-mark {
  display: grid;
  place-items: center;
  isolation: isolate;
  overflow: hidden;
  background: #ffffff;
  box-shadow:
    0 10px 24px rgba(37, 95, 214, 0.24),
    inset 0 0 0 1px rgba(255, 255, 255, 0.42);
}

.brand-mark__image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>

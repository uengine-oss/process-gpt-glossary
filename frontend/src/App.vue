<script setup lang="ts">
import { computed } from 'vue'

import { GlossaryTab } from '@/features/glossary'

const apiBaseUrl = computed(
  () => (import.meta.env.VITE_ROBO_API_BASE_URL || 'http://127.0.0.1:5504/robo').replace(/\/+$/, '')
)
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div>
        <p class="eyebrow">ROBO Data Glossary</p>
        <h1>Glossary Frontend</h1>
        <p class="subtitle">백엔드 REST API 전용 standalone 화면입니다.</p>
      </div>
      <div class="endpoint-card">
        <span class="endpoint-label">Backend</span>
        <code>{{ apiBaseUrl }}</code>
      </div>
    </header>

    <main class="app-main">
      <GlossaryTab />
    </main>
  </div>
</template>

<style scoped lang="scss">
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 24px 28px 16px;
  border-bottom: 1px solid var(--color-border);
  background:
    radial-gradient(circle at top left, rgba(59, 130, 246, 0.08), transparent 28%),
    var(--color-bg);

  h1 {
    margin: 0;
    font-size: 28px;
    line-height: 1.2;
  }
}

.eyebrow {
  margin: 0 0 6px;
  color: var(--color-accent);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.subtitle {
  margin: 8px 0 0;
  color: var(--color-text-light);
}

.endpoint-card {
  align-self: flex-start;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 280px;
  padding: 12px 14px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  background: var(--color-bg-secondary);

  code {
    font-size: 12px;
    word-break: break-all;
  }
}

.endpoint-label {
  font-size: 11px;
  font-weight: 700;
  color: var(--color-text-light);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.app-main {
  flex: 1;
  min-height: 0;
}

@media (max-width: 900px) {
  .app-header {
    flex-direction: column;
  }

  .endpoint-card {
    min-width: 0;
    width: 100%;
  }
}
</style>

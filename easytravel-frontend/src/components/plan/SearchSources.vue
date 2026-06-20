<template>
  <div v-if="planStore.sources.length > 0" class="search-sources glass-panel">
    <div class="search-sources__header">
      <div class="search-sources__title-row">
        <Search :size="16" class="search-sources__icon" />
        <h3>数据来源</h3>
        <span class="search-sources__badge">{{ planStore.sources.length }} 路搜索</span>
      </div>
      <p class="search-sources__desc">通过多引擎检索获取以下信息</p>
    </div>

    <div class="search-sources__grid">
      <div
        v-for="(s, i) in planStore.sources"
        :key="i"
        class="search-sources__card"
      >
        <div class="search-sources__card-top">
          <span class="search-sources__engine" :class="`search-sources__engine--${engineClass(s.engine)}`">
            <component :is="engineIcon(s.engine)" :size="14" />
            {{ engineLabel(s.engine) }}
          </span>
          <span class="search-sources__query-text">{{ s.query }}</span>
        </div>
        <div v-if="s.domains.length > 0" class="search-sources__links">
          <a
            v-for="domain in s.domains.slice(0, 5)"
            :key="domain"
            :href="'https://' + domain"
            target="_blank"
            rel="noopener noreferrer"
            class="search-sources__link"
          >
            <ExternalLink :size="11" />
            {{ domain }}
          </a>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Search, ExternalLink, Globe, Database } from 'lucide-vue-next'
import { usePlanStore } from '@/stores/usePlanStore'

const planStore = usePlanStore()

const engineLabels: Record<string, string> = {
  serpapi: 'SerpAPI',
  bocha: '博查',
  serpapi_error: 'SerpAPI',
  bocha_error: '博查',
}

function engineLabel(engine: string): string {
  return engineLabels[engine] || engine
}

function engineClass(engine: string): string {
  if (engine.includes('error')) return 'error'
  return engine
}

function engineIcon(engine: string) {
  return engine === 'bocha' || engine === 'bocha_error' ? Database : Globe
}
</script>

<style scoped>
.search-sources {
  padding: 20px 24px;
  margin-bottom: 20px;
}

.search-sources__header {
  margin-bottom: 16px;
}

.search-sources__title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search-sources__icon {
  color: #6366f1;
  flex-shrink: 0;
}

.search-sources__title-row h3 {
  font-size: 16px;
  font-weight: 600;
  color: #1e293b;
  margin: 0;
}

.search-sources__badge {
  font-size: 11px;
  font-weight: 500;
  color: #6366f1;
  background: rgba(99,102,241,0.08);
  padding: 2px 10px;
  border-radius: 20px;
}

.search-sources__desc {
  margin: 4px 0 0 24px;
  font-size: 12px;
  color: #94a3b8;
}

.search-sources__grid {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 300px;
  overflow-y: auto;
}

.search-sources__card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 10px;
  background: rgba(248,250,252,0.8);
  border: 1px solid rgba(0,0,0,0.04);
  transition: background 0.15s;
}

.search-sources__card:hover {
  background: rgba(241,245,249,0.9);
}

.search-sources__card-top {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.search-sources__engine {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  flex-shrink: 0;
  letter-spacing: 0.02em;
}

.search-sources__engine--serpapi {
  background: rgba(99,102,241,0.1);
  color: #4f46e5;
}

.search-sources__engine--bocha {
  background: rgba(16,185,129,0.1);
  color: #059669;
}

.search-sources__engine--error {
  background: rgba(239,68,68,0.1);
  color: #dc2626;
}

.search-sources__query-text {
  font-size: 13px;
  color: #334155;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.search-sources__links {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  flex-shrink: 0;
}

.search-sources__link {
  display: flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  color: #6366f1;
  text-decoration: none;
  padding: 2px 8px;
  border-radius: 5px;
  background: rgba(99,102,241,0.06);
  transition: all 0.15s;
}

.search-sources__link:hover {
  background: rgba(99,102,241,0.14);
  color: #4338ca;
}

.search-sources__grid::-webkit-scrollbar {
  width: 4px;
}

.search-sources__grid::-webkit-scrollbar-thumb {
  background: rgba(0,0,0,0.1);
  border-radius: 4px;
}
</style>

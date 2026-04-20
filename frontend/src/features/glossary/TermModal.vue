<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { IconPlus, IconX } from '@/components/icons'
import {
  glossaryApi,
  type GlossaryDomain,
  type GlossaryOwner,
  type GlossaryTag,
  type Term,
} from '@/services/api'
import { useSessionStore } from '@/stores/session'

const props = defineProps<{
  glossaryId: string
  term?: Term | null
}>()

const emit = defineEmits<{
  close: []
  saved: []
}>()

const sessionStore = useSessionStore()

const formData = ref({
  name: '',
  description: '',
  status: 'Draft',
  synonyms: [] as string[],
  domains: [] as string[],
  owners: [] as string[],
  reviewers: [] as string[],
  tags: [] as string[],
})

const availableDomains = ref<GlossaryDomain[]>([])
const availableOwners = ref<GlossaryOwner[]>([])
const availableTags = ref<GlossaryTag[]>([])

const loading = ref(false)
const error = ref<string | null>(null)
const newSynonym = ref('')
const newDomain = ref('')
const newOwner = ref('')
const newReviewer = ref('')
const newTag = ref('')

const isEditMode = computed(() => !!props.term)
const modalTitle = computed(() => (isEditMode.value ? '용어 수정' : '새 용어 추가'))

const statusOptions = [
  { value: 'Draft', label: '초안' },
  { value: 'Pending', label: '검토중' },
  { value: 'Approved', label: '승인됨' },
  { value: 'Deprecated', label: '폐기됨' },
]

const extractNames = (items: unknown): string[] => {
  if (!Array.isArray(items)) return []

  return items.flatMap((item) => {
    if (typeof item === 'string') {
      const value = item.trim()
      return value ? [value] : []
    }

    if (item && typeof item === 'object' && 'name' in item && typeof item.name === 'string') {
      const value = item.name.trim()
      return value ? [value] : []
    }

    return []
  })
}

const loadMetadata = async () => {
  try {
    const headers = sessionStore.getHeaders()
    const [domainsRes, ownersRes, tagsRes] = await Promise.all([
      glossaryApi.getDomains(headers),
      glossaryApi.getOwners(headers),
      glossaryApi.getTags(headers),
    ])
    availableDomains.value = domainsRes.domains
    availableOwners.value = ownersRes.owners
    availableTags.value = tagsRes.tags
  } catch (cause) {
    console.error('메타데이터 로드 실패:', cause)
  }
}

const initForm = () => {
  if (props.term) {
    formData.value = {
      name: props.term.name,
      description: props.term.description || '',
      status: props.term.status,
      synonyms: [...(props.term.synonyms || [])],
      domains: extractNames(props.term.domains),
      owners: extractNames(props.term.owners),
      reviewers: extractNames(props.term.reviewers),
      tags: extractNames(props.term.tags),
    }
  } else {
    formData.value = {
      name: '',
      description: '',
      status: 'Draft',
      synonyms: [],
      domains: [],
      owners: [],
      reviewers: [],
      tags: [],
    }
  }
}

const pushUniqueValue = (nextValue: string, collection: string[], reset: () => void) => {
  const normalized = nextValue.trim()
  if (normalized && !collection.includes(normalized)) {
    collection.push(normalized)
    reset()
  }
}

const addSynonym = () => {
  pushUniqueValue(newSynonym.value, formData.value.synonyms, () => {
    newSynonym.value = ''
  })
}

const addDomain = () => {
  pushUniqueValue(newDomain.value, formData.value.domains, () => {
    newDomain.value = ''
  })
}

const addOwner = () => {
  pushUniqueValue(newOwner.value, formData.value.owners, () => {
    newOwner.value = ''
  })
}

const addReviewer = () => {
  pushUniqueValue(newReviewer.value, formData.value.reviewers, () => {
    newReviewer.value = ''
  })
}

const addTag = () => {
  pushUniqueValue(newTag.value, formData.value.tags, () => {
    newTag.value = ''
  })
}

const removeAt = (collection: string[], index: number) => {
  collection.splice(index, 1)
}

const save = async () => {
  if (!formData.value.name.trim()) {
    error.value = '용어 이름을 입력해주세요.'
    return
  }

  loading.value = true
  error.value = null

  try {
    const headers = sessionStore.getHeaders()

    if (isEditMode.value && props.term) {
      await glossaryApi.updateTerm(headers, props.glossaryId, props.term.id, {
        name: formData.value.name,
        description: formData.value.description,
        status: formData.value.status,
        synonyms: formData.value.synonyms,
        domains: formData.value.domains,
        owners: formData.value.owners,
        reviewers: formData.value.reviewers,
        tags: formData.value.tags,
      })
    } else {
      await glossaryApi.createTerm(headers, props.glossaryId, {
        name: formData.value.name,
        description: formData.value.description,
        status: formData.value.status,
        synonyms: formData.value.synonyms,
        domains: formData.value.domains,
        owners: formData.value.owners,
        reviewers: formData.value.reviewers,
        tags: formData.value.tags,
      })
    }

    emit('saved')
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '저장에 실패했습니다.'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  initForm()
  void loadMetadata()
})

watch(
  () => props.term,
  () => {
    initForm()
  }
)
</script>

<template>
  <div class="modal-overlay" @click.self="emit('close')">
    <div class="modal-container">
      <header class="modal-header">
        <h2>{{ modalTitle }}</h2>
        <button class="btn-close" type="button" @click="emit('close')">
          <IconX :size="20" />
        </button>
      </header>

      <div class="modal-body">
        <div v-if="error" class="error-message">{{ error }}</div>

        <section class="form-section">
          <h3>기본 정보</h3>

          <div class="form-group">
            <label for="name">용어 이름 <span class="required">*</span></label>
            <input
              id="name"
              v-model="formData.name"
              type="text"
              placeholder="예: Customer, Order, Revenue"
              autofocus
            />
          </div>

          <div class="form-group">
            <label for="description">설명</label>
            <textarea
              id="description"
              v-model="formData.description"
              placeholder="용어에 대한 상세 설명을 입력하세요..."
              rows="4"
            />
          </div>

          <div class="form-group">
            <label for="status">상태</label>
            <select id="status" v-model="formData.status">
              <option v-for="opt in statusOptions" :key="opt.value" :value="opt.value">
                {{ opt.label }}
              </option>
            </select>
          </div>
        </section>

        <section class="form-section">
          <h3>동의어</h3>

          <div class="tag-input-group">
            <input
              v-model="newSynonym"
              type="text"
              placeholder="동의어 입력 후 Enter"
              @keydown.enter.prevent="addSynonym"
            />
            <button class="btn-add" type="button" @click="addSynonym">
              <IconPlus :size="16" />
            </button>
          </div>

          <div class="tag-list">
            <span v-for="(synonym, idx) in formData.synonyms" :key="idx" class="tag">
              {{ synonym }}
              <button type="button" @click="removeAt(formData.synonyms, idx)">
                <IconX :size="12" />
              </button>
            </span>
            <span v-if="formData.synonyms.length === 0" class="no-items">동의어 없음</span>
          </div>
        </section>

        <section class="form-section">
          <h3>도메인</h3>

          <div class="tag-input-group">
            <input
              v-model="newDomain"
              type="text"
              placeholder="도메인 입력 후 Enter"
              list="domain-list"
              @keydown.enter.prevent="addDomain"
            />
            <datalist id="domain-list">
              <option v-for="domain in availableDomains" :key="domain.id" :value="domain.name" />
            </datalist>
            <button class="btn-add" type="button" @click="addDomain">
              <IconPlus :size="16" />
            </button>
          </div>

          <div class="tag-list">
            <span v-for="(domain, idx) in formData.domains" :key="idx" class="tag tag-domain">
              {{ domain }}
              <button type="button" @click="removeAt(formData.domains, idx)">
                <IconX :size="12" />
              </button>
            </span>
            <span v-if="formData.domains.length === 0" class="no-items">도메인 없음</span>
          </div>
        </section>

        <section class="form-section">
          <h3>소유자</h3>

          <div class="tag-input-group">
            <input
              v-model="newOwner"
              type="text"
              placeholder="소유자 이름 입력 후 Enter"
              list="owner-list"
              @keydown.enter.prevent="addOwner"
            />
            <datalist id="owner-list">
              <option v-for="owner in availableOwners" :key="owner.id" :value="owner.name" />
            </datalist>
            <button class="btn-add" type="button" @click="addOwner">
              <IconPlus :size="16" />
            </button>
          </div>

          <div class="tag-list">
            <span v-for="(owner, idx) in formData.owners" :key="idx" class="tag tag-owner">
              {{ owner }}
              <button type="button" @click="removeAt(formData.owners, idx)">
                <IconX :size="12" />
              </button>
            </span>
            <span v-if="formData.owners.length === 0" class="no-items">소유자 없음</span>
          </div>
        </section>

        <section class="form-section">
          <h3>검토자</h3>

          <div class="tag-input-group">
            <input
              v-model="newReviewer"
              type="text"
              placeholder="검토자 이름 입력 후 Enter"
              list="reviewer-list"
              @keydown.enter.prevent="addReviewer"
            />
            <datalist id="reviewer-list">
              <option v-for="owner in availableOwners" :key="owner.id" :value="owner.name" />
            </datalist>
            <button class="btn-add" type="button" @click="addReviewer">
              <IconPlus :size="16" />
            </button>
          </div>

          <div class="tag-list">
            <span v-for="(reviewer, idx) in formData.reviewers" :key="idx" class="tag tag-owner">
              {{ reviewer }}
              <button type="button" @click="removeAt(formData.reviewers, idx)">
                <IconX :size="12" />
              </button>
            </span>
            <span v-if="formData.reviewers.length === 0" class="no-items">검토자 없음</span>
          </div>
        </section>

        <section class="form-section">
          <h3>태그</h3>

          <div class="tag-input-group">
            <input
              v-model="newTag"
              type="text"
              placeholder="태그 입력 후 Enter"
              list="tag-list"
              @keydown.enter.prevent="addTag"
            />
            <datalist id="tag-list">
              <option v-for="tag in availableTags" :key="tag.id" :value="tag.name" />
            </datalist>
            <button class="btn-add" type="button" @click="addTag">
              <IconPlus :size="16" />
            </button>
          </div>

          <div class="tag-list">
            <span v-for="(tag, idx) in formData.tags" :key="idx" class="tag tag-color">
              {{ tag }}
              <button type="button" @click="removeAt(formData.tags, idx)">
                <IconX :size="12" />
              </button>
            </span>
            <span v-if="formData.tags.length === 0" class="no-items">태그 없음</span>
          </div>
        </section>
      </div>

      <footer class="modal-footer">
        <button class="btn-secondary" type="button" :disabled="loading" @click="emit('close')">
          취소
        </button>
        <button class="btn-primary" type="button" :disabled="loading" @click="save">
          {{ loading ? '저장 중...' : isEditMode ? '수정' : '추가' }}
        </button>
      </footer>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  backdrop-filter: blur(2px);
  padding: 16px;
}

.modal-container {
  width: min(560px, 100%);
  max-height: 90vh;
  background: var(--color-bg);
  border-radius: var(--radius-lg);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  border-bottom: 1px solid var(--color-border);

  h2 {
    font-size: 18px;
    font-weight: 600;
    color: var(--color-text);
    margin: 0;
  }
}

.btn-close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  background: none;
  border: none;
  border-radius: var(--radius-md);
  color: var(--color-text-light);
  cursor: pointer;
  transition: all 0.15s ease;

  &:hover {
    background: var(--color-bg-tertiary);
    color: var(--color-text);
  }
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.error-message {
  padding: 12px 16px;
  background: rgba(239, 68, 68, 0.1);
  border: 1px solid rgba(239, 68, 68, 0.3);
  border-radius: var(--radius-md);
  color: #ef4444;
  font-size: 13px;
  margin-bottom: 16px;
}

.form-section {
  margin-bottom: 24px;

  h3 {
    font-size: 14px;
    font-weight: 600;
    color: var(--color-text);
    margin: 0 0 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--color-border);
  }
}

.form-group {
  margin-bottom: 16px;

  label {
    display: block;
    font-size: 13px;
    font-weight: 500;
    color: var(--color-text);
    margin-bottom: 6px;
  }

  .required {
    color: #ef4444;
  }

  input,
  textarea,
  select {
    width: 100%;
    padding: 10px 12px;
    background: var(--color-bg-secondary);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-md);
    font-size: 14px;
    color: var(--color-text);
    transition: border-color 0.15s ease;

    &:focus {
      outline: none;
      border-color: var(--color-accent);
    }

    &::placeholder {
      color: var(--color-text-light);
    }
  }

  textarea {
    resize: vertical;
    min-height: 100px;
  }

  select {
    cursor: pointer;
  }
}

.tag-input-group {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;

  input {
    flex: 1;
    padding: 8px 12px;
    background: var(--color-bg-secondary);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-md);
    font-size: 13px;
    color: var(--color-text);

    &:focus {
      outline: none;
      border-color: var(--color-accent);
    }
  }
}

.btn-add {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background: var(--color-accent);
  border: none;
  border-radius: var(--radius-md);
  color: #fff;
  cursor: pointer;
  transition: background 0.15s ease;

  &:hover {
    background: var(--color-accent-hover);
  }
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  min-height: 32px;
}

.tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  background: var(--color-bg-tertiary);
  border-radius: 12px;
  font-size: 12px;
  color: var(--color-text);

  button {
    display: flex;
    align-items: center;
    justify-content: center;
    background: none;
    border: none;
    color: var(--color-text-light);
    cursor: pointer;
    padding: 0;

    &:hover {
      color: #ef4444;
    }
  }

  &.tag-domain {
    background: rgba(59, 130, 246, 0.15);
    color: #3b82f6;
  }

  &.tag-owner {
    background: rgba(139, 92, 246, 0.15);
    color: #8b5cf6;
  }

  &.tag-color {
    background: rgba(16, 185, 129, 0.15);
    color: #10b981;
  }
}

.no-items {
  font-size: 13px;
  color: var(--color-text-light);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 24px;
  border-top: 1px solid var(--color-border);
}

.btn-secondary {
  padding: 10px 20px;
  background: var(--color-bg-tertiary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text);
  cursor: pointer;
  transition: all 0.15s ease;

  &:hover:not(:disabled) {
    background: var(--color-bg-secondary);
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
}

.btn-primary {
  padding: 10px 20px;
  background: var(--color-accent);
  border: none;
  border-radius: var(--radius-md);
  font-size: 14px;
  font-weight: 500;
  color: #fff;
  cursor: pointer;
  transition: background 0.15s ease;

  &:hover:not(:disabled) {
    background: var(--color-accent-hover);
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
}
</style>

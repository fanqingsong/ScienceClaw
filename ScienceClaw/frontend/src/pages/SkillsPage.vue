<template>
  <div class="flex flex-col h-full w-full overflow-hidden">
    <!-- Hero Header -->
    <div class="flex-shrink-0 relative overflow-hidden">
      <div class="absolute inset-0 bg-gradient-to-br from-violet-600 via-fuchsia-600 to-pink-600"></div>
      <div class="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHZpZXdCb3g9IjAgMCA2MCA2MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZyBmaWxsPSJub25lIiBmaWxsLXJ1bGU9ImV2ZW5vZGQiPjxnIGZpbGw9IiNmZmYiIGZpbGwtb3BhY2l0eT0iMC4wNCI+PHBhdGggZD0iTTM2IDM0djZoLTZ2LTZoNnptMC0zMHY2aC02VjRoNnoiLz48L2c+PC9nPjwvc3ZnPg==')] opacity-50"></div>
      <div class="relative px-6 py-5">
        <div class="flex items-center justify-between">
          <div>
            <h1 class="text-xl font-bold text-white flex items-center gap-2">
              <span class="inline-flex items-center justify-center size-8 rounded-lg bg-white/15 backdrop-blur-sm">
                <svg class="size-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" /></svg>
              </span>
              {{ t('Skills Library') }}
            </h1>
            <p class="text-white/60 text-xs mt-1">{{ skills.length }} skills installed</p>
          </div>
          <div class="relative group">
            <Search class="absolute left-3 top-1/2 -translate-y-1/2 text-white/40 size-4 group-focus-within:text-white/70 transition-colors" />
            <input v-model="searchQuery" type="text" :placeholder="t('Search local or online skills...')"
              class="w-72 bg-white/10 backdrop-blur-sm border border-white/10 rounded-lg pl-9 pr-3 py-2 text-sm text-white placeholder-white/30 focus:outline-none focus:bg-white/15 focus:border-white/25 focus:ring-1 focus:ring-white/20 transition-all duration-200">
          </div>
        </div>
      </div>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-y-auto p-5 bg-[#f8f9fb] dark:bg-[#111]">
      <!-- Empty State -->
      <div v-if="skills.length === 0 && !loading && !isSearching" class="flex flex-col items-center justify-center h-full text-[var(--text-tertiary)] gap-3">
        <div class="size-16 rounded-2xl bg-gray-100 dark:bg-gray-800 flex items-center justify-center">
          <Box :size="28" class="text-gray-300 dark:text-gray-600" />
        </div>
        <span class="text-sm">{{ t('No external skills installed') }}</span>
        <p class="text-xs opacity-60">Use the chat to install skills via find-skills</p>
      </div>

      <!-- Skeleton Loading -->
      <div v-else-if="loading" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-4 max-w-[1800px] mx-auto">
        <div v-for="i in 8" :key="i" class="rounded-xl border border-gray-100 dark:border-gray-800 bg-white dark:bg-[#1e1e1e] p-4 animate-pulse">
          <div class="flex items-start gap-3 mb-3">
            <div class="size-10 rounded-xl bg-gray-200 dark:bg-gray-700"></div>
            <div class="flex-1 space-y-2"><div class="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4"></div><div class="h-3 bg-gray-100 dark:bg-gray-800 rounded w-1/2"></div></div>
          </div>
          <div class="space-y-2"><div class="h-3 bg-gray-100 dark:bg-gray-800 rounded"></div><div class="h-3 bg-gray-100 dark:bg-gray-800 rounded w-4/5"></div></div>
        </div>
      </div>

      <div v-else class="max-w-[1800px] mx-auto space-y-6">
        <div v-if="installSuccess" class="rounded-xl border border-emerald-200 dark:border-emerald-800/50 bg-emerald-50 dark:bg-emerald-900/20 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          {{ installSuccess }}
        </div>

        <!-- Local skills -->
        <section>
          <div v-if="isSearching" class="mb-3 flex items-center justify-between">
            <h2 class="text-sm font-semibold text-[var(--text-primary)]">{{ t('Local skills') }}</h2>
            <span class="text-xs text-[var(--text-tertiary)]">{{ filteredSkills.length }}</span>
          </div>
          <div v-if="filteredSkills.length > 0" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-4">
            <div v-for="(skill, idx) in filteredSkills" :key="skill.name"
              class="skill-card group relative rounded-xl border border-gray-100 dark:border-gray-800 bg-white dark:bg-[#1e1e1e] cursor-pointer overflow-hidden"
              :style="{ '--delay': `${Math.min(idx, 20) * 30}ms` }"
              @click="openSkill(skill)">
              <div class="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none">
                <div class="absolute -inset-px rounded-xl bg-gradient-to-r from-violet-400/20 via-fuchsia-400/20 to-pink-400/20"></div>
              </div>
              <div class="relative p-4">
                <div class="flex items-start gap-3 mb-2.5">
                  <div class="size-10 rounded-xl flex items-center justify-center text-white text-sm font-bold flex-shrink-0 shadow-lg transition-transform duration-300 group-hover:scale-110 group-hover:rotate-3"
                    :style="{ background: getSkillGradient(skill.name) }">
                    {{ skill.name.charAt(0).toUpperCase() }}
                  </div>
                  <div class="min-w-0 flex-1">
                    <h3 class="text-sm font-semibold text-[var(--text-primary)] truncate group-hover:text-transparent group-hover:bg-clip-text group-hover:bg-gradient-to-r group-hover:from-violet-600 group-hover:to-fuchsia-600 transition-all duration-300">
                      {{ skill.name }}
                    </h3>
                    <span class="inline-block mt-0.5 text-[10px] px-2 py-0.5 rounded-full bg-gray-100 dark:bg-gray-800 text-[var(--text-tertiary)]">
                      {{ skill.files?.length || 0 }} files
                    </span>
                  </div>
                  <div v-if="!skill.builtin" class="flex items-center gap-0.5 flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                    <button @click.stop="handleToggleBlock(skill)" class="p-1.5 rounded-lg transition-colors"
                      :class="skill.blocked ? 'text-amber-500 bg-amber-50 dark:bg-amber-900/20' : 'text-[var(--text-tertiary)] hover:bg-gray-100 dark:hover:bg-gray-800'">
                      <EyeOff v-if="skill.blocked" :size="13" /><Eye v-else :size="13" />
                    </button>
                    <button v-if="isAdmin" @click.stop="confirmDeleteSkill(skill)" class="p-1.5 rounded-lg text-[var(--text-tertiary)] hover:bg-red-50 hover:text-red-500 dark:hover:bg-red-900/20 transition-colors">
                      <Trash2 :size="13" />
                    </button>
                  </div>
                </div>
                <div class="space-y-0.5 text-[10px] font-mono text-[var(--text-tertiary)] min-h-[2.5rem]">
                  <div v-for="file in (skill.files || []).slice(0, 3)" :key="file" class="flex items-center gap-1.5 truncate">
                    <span class="opacity-40">{{ file.endsWith('/') ? '📁' : '📄' }}</span>
                    <span>{{ file }}</span>
                  </div>
                  <div v-if="(skill.files || []).length > 3" class="opacity-40">+{{ skill.files.length - 3 }} more</div>
                </div>
                <div class="mt-3 flex items-center justify-between">
                  <span v-if="skill.builtin" class="text-[10px] px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 font-medium">Built-in</span>
                  <span v-else-if="skill.blocked" class="text-[10px] px-2 py-0.5 rounded-full bg-amber-50 dark:bg-amber-900/20 text-amber-600 dark:text-amber-400 font-medium">Blocked</span>
                  <span v-else class="text-[10px] text-[var(--text-tertiary)]">Agent skill</span>
                  <div class="text-[10px] text-violet-500 opacity-0 group-hover:opacity-100 transition-all duration-300 translate-x-1 group-hover:translate-x-0 flex items-center gap-0.5">
                    Open <svg class="size-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" /></svg>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <p v-else-if="isSearching" class="text-sm text-[var(--text-tertiary)] py-4">{{ t('No local skills match') }}</p>
        </section>

        <!-- Online skills -->
        <section v-if="canSearchOnline">
          <div class="mb-3 flex items-center justify-between">
            <h2 class="text-sm font-semibold text-[var(--text-primary)]">{{ t('Online skills') }}</h2>
            <span v-if="!hubLoading && !hubError" class="text-xs text-[var(--text-tertiary)]">{{ hubResults.length }}</span>
          </div>
          <p v-if="hubLoading" class="text-sm text-[var(--text-tertiary)] py-4">{{ t('Searching online skills...') }}</p>
          <p v-else-if="hubError" class="text-sm text-red-500 py-4">{{ hubError }}</p>
          <p v-else-if="hubResults.length === 0" class="text-sm text-[var(--text-tertiary)] py-4">{{ t('No online skills found') }}</p>
          <div v-else class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-4">
            <div v-for="item in hubResults" :key="item.id"
              class="rounded-xl border border-gray-100 dark:border-gray-800 bg-white dark:bg-[#1e1e1e] p-4">
              <div class="flex items-start gap-3 mb-3">
                <div class="size-10 rounded-xl flex items-center justify-center text-white text-sm font-bold flex-shrink-0 shadow-lg"
                  :style="{ background: getSkillGradient(item.name) }">
                  {{ item.name.charAt(0).toUpperCase() }}
                </div>
                <div class="min-w-0 flex-1">
                  <h3 class="text-sm font-semibold text-[var(--text-primary)] truncate">{{ item.name }}</h3>
                  <p class="text-[11px] text-[var(--text-tertiary)] truncate mt-0.5">{{ item.source }}</p>
                </div>
              </div>
              <div class="flex items-center justify-between gap-2">
                <span class="text-[10px] text-[var(--text-tertiary)]">{{ t('{count} installs', { count: item.installs }) }}</span>
                <div class="flex items-center gap-1.5">
                  <button v-if="item.installed" @click="openInstalledHubSkill(item)"
                    class="px-2.5 py-1 text-[11px] rounded-lg bg-emerald-50 dark:bg-emerald-900/20 text-emerald-600 dark:text-emerald-400">
                    {{ t('Installed') }}
                  </button>
                  <template v-else-if="item.installable && isAdmin">
                    <button @click="openPreview(item)"
                      class="px-2.5 py-1 text-[11px] rounded-lg border border-[var(--border-light)] hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors">
                      {{ t('Preview') }}
                    </button>
                    <button @click="openPreview(item)"
                      class="px-2.5 py-1 text-[11px] rounded-lg bg-violet-600 text-white hover:bg-violet-700 transition-colors">
                      {{ t('Install') }}
                    </button>
                  </template>
                  <span v-else class="text-[10px] px-2 py-0.5 rounded-full bg-gray-100 dark:bg-gray-800 text-[var(--text-tertiary)]">
                    {{ t('Unsupported source') }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>

    <!-- Delete Dialog -->
    <Teleport to="body">
      <Transition name="modal">
        <div v-if="deleteTarget" class="fixed inset-0 z-[9999] flex items-center justify-center">
          <div class="absolute inset-0 bg-black/50 backdrop-blur-sm" @click="cancelDelete"></div>
          <div class="relative bg-white dark:bg-[#2a2a2a] rounded-2xl shadow-2xl p-6 w-[380px] z-10">
            <div class="flex items-center gap-3 mb-4">
              <div class="size-10 rounded-xl bg-red-50 dark:bg-red-900/20 flex items-center justify-center">
                <Trash2 :size="20" class="text-red-500" />
              </div>
              <div><h3 class="text-sm font-semibold">{{ t('Delete Skill') }}</h3><p class="text-xs text-[var(--text-tertiary)]">{{ t('This action cannot be undone') }}</p></div>
            </div>
            <p class="text-sm text-[var(--text-secondary)] mb-5">{{ t('Are you sure you want to delete "{name}"?', { name: deleteTarget.name }) }}</p>
            <div class="flex justify-end gap-2">
              <button @click="cancelDelete" class="px-4 py-2 text-sm rounded-lg border border-[var(--border-light)] hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors">{{ t('Cancel') }}</button>
              <button @click="executeDelete" :disabled="deleting" class="px-4 py-2 text-sm rounded-lg bg-red-500 text-white hover:bg-red-600 disabled:opacity-50 transition-all">
                {{ deleting ? t('Deleting...') : t('Delete') }}
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <!-- Preview Dialog -->
    <Teleport to="body">
      <Transition name="modal">
        <div v-if="previewTarget" class="fixed inset-0 z-[9999] flex items-center justify-center p-4">
          <div class="absolute inset-0 bg-black/50 backdrop-blur-sm" @click="closePreview"></div>
          <div class="relative bg-white dark:bg-[#2a2a2a] rounded-2xl shadow-2xl w-full max-w-2xl z-10 overflow-hidden">
            <div class="px-6 py-4 border-b border-gray-100 dark:border-gray-800">
              <h3 class="text-sm font-semibold">{{ t('Skill preview') }}</h3>
              <p class="text-xs text-[var(--text-tertiary)] mt-1">{{ previewTarget.name }} · {{ previewTarget.source }}</p>
            </div>
            <div class="px-6 py-4 space-y-3">
              <p class="text-xs text-[var(--text-secondary)]">{{ t('Review SKILL.md before installing this skill') }}</p>
              <p v-if="previewLoading" class="text-sm text-[var(--text-tertiary)]">{{ t('Loading preview...') }}</p>
              <p v-else-if="previewError" class="text-sm text-red-500">{{ previewError }}</p>
              <pre v-else class="max-h-[50vh] overflow-auto rounded-xl bg-gray-50 dark:bg-[#1a1a1a] p-4 text-xs whitespace-pre-wrap break-words text-[var(--text-secondary)]">{{ previewData?.skill_md }}</pre>
              <p v-if="installError" class="text-sm text-red-500">{{ installError }}</p>
            </div>
            <div class="px-6 py-4 border-t border-gray-100 dark:border-gray-800 flex justify-end gap-2">
              <button @click="closePreview" class="px-4 py-2 text-sm rounded-lg border border-[var(--border-light)] hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors">{{ t('Cancel') }}</button>
              <button @click="executeInstall" :disabled="!canInstallPreview"
                class="px-4 py-2 text-sm rounded-lg bg-violet-600 text-white hover:bg-violet-700 disabled:opacity-50 transition-all">
                {{ installing ? t('Installing...') : t('Install') }}
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import { Search, Eye, EyeOff, Trash2, Box } from 'lucide-vue-next';
import { getSkills, blockSkill, deleteSkill as apiDeleteSkill, searchHubSkills, previewHubSkill, installHubSkill } from '../api/agent';
import { ExternalSkillItem, HubSkillItem, HubSkillPreview } from '../types/response';
import { useRouter } from 'vue-router';
import { useI18n } from 'vue-i18n';
import { useAuth } from '../composables/useAuth';

const { t } = useI18n();
const router = useRouter();
const { isAdmin } = useAuth();
const searchQuery = ref('');
const skills = ref<ExternalSkillItem[]>([]);
const loading = ref(false);
const hubResults = ref<HubSkillItem[]>([]);
const hubLoading = ref(false);
const hubError = ref('');
const previewTarget = ref<HubSkillItem | null>(null);
const previewData = ref<HubSkillPreview | null>(null);
const previewLoading = ref(false);
const previewError = ref('');
const installing = ref(false);
const installError = ref('');
const installSuccess = ref('');
let hubSearchTimer: ReturnType<typeof setTimeout> | null = null;
let hubSearchSeq = 0;

const gradientPalette = [
  'linear-gradient(135deg, #8b5cf6, #a855f7)',
  'linear-gradient(135deg, #6366f1, #8b5cf6)',
  'linear-gradient(135deg, #ec4899, #f43f5e)',
  'linear-gradient(135deg, #d946ef, #ec4899)',
  'linear-gradient(135deg, #7c3aed, #6366f1)',
  'linear-gradient(135deg, #f43f5e, #f97316)',
  'linear-gradient(135deg, #a855f7, #ec4899)',
  'linear-gradient(135deg, #6366f1, #3b82f6)',
];

const getSkillGradient = (name: string) => {
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
  return gradientPalette[Math.abs(hash) % gradientPalette.length];
};

const openSkill = (skill: ExternalSkillItem) => { router.push(`/chat/skills/${skill.name}`); };

const isSearching = computed(() => searchQuery.value.trim().length > 0);
const canSearchOnline = computed(() => searchQuery.value.trim().length >= 2);

const normalizeSkillQuery = (value: string) =>
  value.toLowerCase().replace(/[-_]+/g, ' ').replace(/\s+/g, ' ').trim();

const filteredSkills = computed(() => {
  const q = normalizeSkillQuery(searchQuery.value);
  if (!q) return skills.value;
  return skills.value.filter(s => normalizeSkillQuery(s.name).includes(q));
});

const localSkillNames = computed(() => {
  const names = new Set<string>();
  for (const skill of skills.value) names.add(skill.name.toLowerCase());
  return names;
});

const apiErrorMessage = (error: unknown, fallback: string) => {
  if (error && typeof error === 'object' && 'message' in error && typeof (error as { message: unknown }).message === 'string') {
    return (error as { message: string }).message || fallback;
  }
  return fallback;
};

const refreshSkills = async () => {
  skills.value = await getSkills();
};

const runHubSearch = async (query: string) => {
  const seq = ++hubSearchSeq;
  hubLoading.value = true;
  hubError.value = '';
  try {
    const data = await searchHubSkills(query);
    if (seq !== hubSearchSeq) return;
    hubResults.value = (data.results || []).map(item => ({
      ...item,
      installed: item.installed || localSkillNames.value.has(item.name.toLowerCase()) || localSkillNames.value.has(item.skill_id.toLowerCase()),
      installable: item.github && !(item.installed || localSkillNames.value.has(item.name.toLowerCase()) || localSkillNames.value.has(item.skill_id.toLowerCase())),
    }));
  } catch (e) {
    if (seq !== hubSearchSeq) return;
    hubResults.value = [];
    hubError.value = apiErrorMessage(e, t('Failed to search online skills'));
  } finally {
    if (seq === hubSearchSeq) hubLoading.value = false;
  }
};

watch(searchQuery, (value) => {
  installSuccess.value = '';
  if (hubSearchTimer) clearTimeout(hubSearchTimer);
  const query = value.trim();
  if (query.length < 2) {
    hubSearchSeq += 1;
    hubResults.value = [];
    hubError.value = '';
    hubLoading.value = false;
    return;
  }
  hubSearchTimer = setTimeout(() => { runHubSearch(query); }, 300);
});

onMounted(async () => {
  loading.value = true;
  try { skills.value = await getSkills(); } catch (e) { console.error(e); }
  finally { loading.value = false; }
});

const handleToggleBlock = async (skill: ExternalSkillItem) => {
  try { await blockSkill(skill.name, !skill.blocked); skill.blocked = !skill.blocked; } catch (e) { console.error(e); }
};
const deleteTarget = ref<ExternalSkillItem | null>(null);
const deleting = ref(false);
const confirmDeleteSkill = (skill: ExternalSkillItem) => { deleteTarget.value = skill; };
const cancelDelete = () => { if (!deleting.value) deleteTarget.value = null; };
const executeDelete = async () => {
  if (!deleteTarget.value) return; deleting.value = true;
  try { await apiDeleteSkill(deleteTarget.value.name); skills.value = skills.value.filter(s => s.name !== deleteTarget.value!.name); deleteTarget.value = null; }
  catch (e) { console.error(e); } finally { deleting.value = false; }
};

const openInstalledHubSkill = (item: HubSkillItem) => {
  const local = skills.value.find(s => s.name.toLowerCase() === item.name.toLowerCase() || s.name.toLowerCase() === item.skill_id.toLowerCase());
  if (local) openSkill(local);
};

const openPreview = async (item: HubSkillItem) => {
  previewTarget.value = item;
  previewData.value = null;
  previewError.value = '';
  installError.value = '';
  previewLoading.value = true;
  try {
    previewData.value = await previewHubSkill(item.source, item.skill_id);
  } catch (e) {
    previewError.value = apiErrorMessage(e, t('Failed to preview skill'));
  } finally {
    previewLoading.value = false;
  }
};

const closePreview = () => {
  if (installing.value) return;
  previewTarget.value = null;
  previewData.value = null;
  previewError.value = '';
  installError.value = '';
};

const canInstallPreview = computed(() => {
  return !!isAdmin.value && !!previewTarget.value?.installable && !!previewData.value && !previewLoading.value && !installing.value && !previewError.value;
});

const executeInstall = async () => {
  if (!previewTarget.value || !canInstallPreview.value) return;
  installing.value = true;
  installError.value = '';
  try {
    const result = await installHubSkill(previewTarget.value.source, previewTarget.value.skill_id);
    await refreshSkills();
    if (canSearchOnline.value) await runHubSearch(searchQuery.value.trim());
    installSuccess.value = t('Skill "{name}" installed successfully', { name: result.skill_name });
    previewTarget.value = null;
    previewData.value = null;
  } catch (e) {
    installError.value = apiErrorMessage(e, t('Failed to install skill'));
  } finally {
    installing.value = false;
  }
};
</script>

<style scoped>
.skill-card {
  animation: cardFadeIn 0.4s ease-out both;
  animation-delay: var(--delay, 0ms);
}
@keyframes cardFadeIn {
  from { opacity: 0; transform: translateY(12px) scale(0.97); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}
.skill-card:hover { transform: translateY(-2px); box-shadow: 0 12px 28px -8px rgba(0,0,0,0.08), 0 4px 12px -4px rgba(0,0,0,0.04); }

.modal-enter-active { transition: all 0.25s ease-out; }
.modal-leave-active { transition: all 0.2s ease-in; }
.modal-enter-from, .modal-leave-to { opacity: 0; }
.modal-enter-from > div:last-child { transform: scale(0.95) translateY(10px); }
.modal-leave-to > div:last-child { transform: scale(0.95) translateY(10px); }

::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #e0e0e0; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #ccc; }
</style>

<script setup lang="ts">
import { computed } from "vue";
import { ref } from "vue";
import LoginForm from "./LoginForm.vue";
import RegisterForm from "./RegisterForm.vue";
import ForgotPasswordModal from "./ForgotPasswordModal.vue";
import { useAuth } from "../../lib/useAuth";

const props = defineProps<{
  view: "login" | "register";
}>();

const emit = defineEmits<{
  (e: "update:view", v: "login" | "register"): void;
  (e: "shy", v: boolean): void;
}>();

const { user, logout } = useAuth();

const isAuthed = computed(() => !!user.value);

const showForgot = ref(false);
const forgotPrefillEmail = ref("");

function openForgot(emailPrefill: string) {
  forgotPrefillEmail.value = (emailPrefill || "").trim();
  showForgot.value = true;
}

function closeForgot() {
  showForgot.value = false;
}
</script>

<template>
  <div class="card" role="region" aria-label="认证卡片">
    <div class="tabs" role="tablist" aria-label="登录注册切换">
      <button
        class="tab"
        :class="{ active: view === 'login' }"
        role="tab"
        :aria-selected="view === 'login'"
        @click="emit('update:view', 'login')"
      >
        登录
      </button>
      <button
        class="tab"
        :class="{ active: view === 'register' }"
        role="tab"
        :aria-selected="view === 'register'"
        @click="emit('update:view', 'register')"
      >
        注册
      </button>

      <div class="spacer"></div>

      <button
        v-if="isAuthed"
        class="linkBtn"
        type="button"
        @click="logout()"
        aria-label="退出登录"
      >
        退出
      </button>
    </div>

    <div class="body">
      <LoginForm
        v-if="view === 'login'"
        @shy="emit('shy', $event)"
        @forgot="openForgot"
      />
      <RegisterForm
        v-else
        @shy="emit('shy', $event)"
      />
    </div>
  </div>

  <ForgotPasswordModal
    v-if="showForgot"
    :initial-email="forgotPrefillEmail"
    @close="closeForgot"
    @shy="emit('shy', $event)"
    @done="emit('update:view', 'login')"
  />
</template>

<style scoped>
.card{
  width:100%;
  background: var(--panel);
  border: 1px solid var(--panelBorder);
  box-shadow: var(--shadow);
  border-radius: calc(var(--radius) + 8px);
  overflow:hidden;
  backdrop-filter: blur(14px);
}
.tabs{
  display:flex;
  align-items:center;
  gap: 6px;
  padding: calc(10px * var(--uiScale, 1));
  border-bottom: 1px solid rgba(255,255,255,.10);
  background: rgba(0,0,0,.14);
}
.tab{
  height: calc(36px * var(--uiScale, 1));
  padding: 0 calc(14px * var(--uiScale, 1));
  border-radius: calc(10px * var(--uiScale, 1));
  border: 1px solid rgba(255,255,255,.10);
  background: transparent;
  color: rgba(255,255,255,.78);
  cursor:pointer;
  font-weight: 650;
  font-size: calc(14px * var(--uiScale, 1));
  letter-spacing:.01em;
  transition: background 140ms ease, border-color 140ms ease, color 140ms ease;
}
.tab:hover{
  border-color: rgba(56,189,248,.22);
  color: rgba(255,255,255,.88);
}
.tab.active{
  background: rgba(56,189,248,.12);
  border-color: rgba(56,189,248,.34);
  color: rgba(255,255,255,.92);
}
.spacer{ flex:1; }
.linkBtn{
  height: calc(36px * var(--uiScale, 1));
  padding: 0 calc(10px * var(--uiScale, 1));
  border-radius: calc(10px * var(--uiScale, 1));
  border: 1px solid rgba(255,255,255,.10);
  background: transparent;
  color: rgba(255,255,255,.70);
  cursor:pointer;
  font-size: calc(14px * var(--uiScale, 1));
}
.linkBtn:hover{
  border-color: rgba(248,113,113,.28);
  color: rgba(255,255,255,.86);
}
.body{
  padding:
    calc(22px * var(--uiScale, 1))
    calc(20px * var(--uiScale, 1))
    calc(18px * var(--uiScale, 1))
    calc(20px * var(--uiScale, 1));
}
</style>


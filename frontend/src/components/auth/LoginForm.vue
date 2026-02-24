<script setup lang="ts">
import { computed, ref } from "vue";
import PrimaryButton from "../ui/PrimaryButton.vue";
import TextField from "../ui/TextField.vue";
import { useAuth } from "../../lib/useAuth";

const emit = defineEmits<{
  (e: "shy", v: boolean): void;
  (e: "forgot", emailPrefill: string): void;
}>();

const { login, normalizeErrorMessage } = useAuth();

const email = ref("");
const password = ref("");
const remember = ref(true);

const loading = ref(false);
const formError = ref<string | null>(null);
const okMsg = ref<string | null>(null);

const emailError = computed(() => {
  if (!email.value.trim()) return "请输入邮箱";
  return null;
});

const passwordError = computed(() => {
  if (!password.value.trim()) return "请输入密码";
  return null;
});

const canSubmit = computed(() => !loading.value);

async function onSubmit() {
  formError.value = null;
  okMsg.value = null;

  const e = email.value.trim();
  const p = password.value.trim();

  if (!e || !p) {
    formError.value = "请补全邮箱与密码";
    return;
  }

  loading.value = true;
  try {
    await login({ email: e, password: p, remember: remember.value });
    okMsg.value = "登录成功";
  } catch (err) {
    formError.value = normalizeErrorMessage(err);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <form class="form" @submit.prevent="onSubmit" novalidate>
    <TextField
      id="login-email"
      name="email"
      v-model="email"
      label="邮箱"
      inputmode="email"
      autocomplete="username"
      placeholder="you@example.com"
      :error="null"
    />

    <TextField
      id="login-password"
      name="password"
      v-model="password"
      label="密码"
      type="password"
      autocomplete="current-password"
      placeholder="••••••••"
      :error="null"
      @focus="emit('shy', true)"
      @blur="emit('shy', false)"
    />

    <div class="row">
      <label class="checkbox">
        <input v-model="remember" type="checkbox" />
        记住我
      </label>
      <button
        class="linkBtn"
        type="button"
        aria-label="忘记密码"
        @click="emit('forgot', email.trim())"
      >
        忘记密码？
      </button>
    </div>

    <div class="msg" aria-live="polite">
      <span v-if="formError" class="err">{{ formError }}</span>
      <span v-else-if="okMsg" class="ok">{{ okMsg }}</span>
    </div>

    <PrimaryButton class="submit" type="submit" :loading="loading" :disabled="!canSubmit">
      登录
    </PrimaryButton>
  </form>
</template>

<style scoped>
.form{
  display:flex;
  flex-direction:column;
  gap: 12px;
}
.row{
  display:flex;
  justify-content:space-between;
  align-items:center;
  gap: 12px;
  margin-top: 2px;
}
.checkbox{
  display:flex;
  align-items:center;
  gap: 8px;
  font-size: calc(14px * var(--uiScale, 1));
  color: rgba(255,255,255,.72);
  user-select:none;
}
.checkbox input{
  width: calc(16px * var(--uiScale, 1));
  height: calc(16px * var(--uiScale, 1));
  accent-color: var(--focus);
}
.link{
  font-size: 12px;
  color: rgba(56,189,248,.95);
  text-decoration:none;
  border-radius: 8px;
  padding: 6px 8px;
  margin-right:-8px;
}
.link:hover{ background: rgba(56,189,248,.08); }
.link:focus{ outline: 2px solid rgba(56,189,248,.40); outline-offset:2px; }

.linkBtn{
  font-size: calc(14px * var(--uiScale, 1));
  color: rgba(56,189,248,.95);
  border: none;
  background: transparent;
  border-radius: 8px;
  padding: 6px 8px;
  margin-right:-8px;
  cursor:pointer;
}
.linkBtn:hover{ background: rgba(56,189,248,.08); }
.linkBtn:focus{ outline: 2px solid rgba(56,189,248,.40); outline-offset:2px; }

.msg{
  min-height: 18px;
  font-size: calc(14px * var(--uiScale, 1));
}
.err{ color: var(--danger); }
.ok{ color: var(--success); }

</style>


<script setup lang="ts">
import { computed, ref } from "vue";
import PrimaryButton from "../ui/PrimaryButton.vue";
import TextField from "../ui/TextField.vue";
import { useAuth } from "../../lib/useAuth";

const emit = defineEmits<{
  (e: "shy", v: boolean): void;
}>();

const { register, normalizeErrorMessage } = useAuth();

const companyName = ref("");
const email = ref("");
const password = ref("");
const password2 = ref("");

const loading = ref(false);
const formError = ref<string | null>(null);
const okMsg = ref<string | null>(null);

const emailValid = computed(() => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim()));

const canSubmit = computed(() => !loading.value);

async function onSubmit() {
  formError.value = null;
  okMsg.value = null;

  const e = email.value.trim();
  const p = password.value.trim();
  const p2 = password2.value.trim();

  if (!e || !p || !p2) {
    formError.value = "请补全必填项";
    return;
  }
  if (!emailValid.value) {
    formError.value = "邮箱格式不正确";
    return;
  }
  if (p.length < 8) {
    formError.value = "密码至少 8 位";
    return;
  }
  if (p !== p2) {
    formError.value = "两次输入的密码不一致";
    return;
  }

  loading.value = true;
  try {
    await register({
      email: e,
      password: p,
      company_name: companyName.value.trim() || undefined
    });
    okMsg.value = "注册成功（已登录）";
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
      id="reg-company"
      name="company_name"
      v-model="companyName"
      label="公司名称"
      autocomplete="organization"
      placeholder="XXX 公司"
      :error="null"
    />

    <TextField
      id="reg-email"
      name="email"
      v-model="email"
      label="邮箱"
      inputmode="email"
      autocomplete="username"
      placeholder="you@example.com"
      :error="null"
    />

    <TextField
      id="reg-password"
      name="password"
      v-model="password"
      label="密码"
      type="password"
      autocomplete="new-password"
      placeholder="至少 8 位"
      :error="null"
      @focus="emit('shy', true)"
      @blur="emit('shy', false)"
    />

    <TextField
      id="reg-password2"
      name="password_confirm"
      v-model="password2"
      label="确认密码"
      type="password"
      autocomplete="new-password"
      placeholder="再次输入密码"
      :error="null"
    />

    <div class="msg" aria-live="polite">
      <span v-if="formError" class="err">{{ formError }}</span>
      <span v-else-if="okMsg" class="ok">{{ okMsg }}</span>
    </div>

    <PrimaryButton type="submit" :loading="loading" :disabled="!canSubmit">
      创建账号
    </PrimaryButton>
  </form>
</template>

<style scoped>
.form{
  display:flex;
  flex-direction:column;
  gap: 12px;
}
.msg{
  min-height: 18px;
  font-size: calc(14px * var(--uiScale, 1));
}
.err{ color: var(--danger); }
.ok{ color: var(--success); }
</style>


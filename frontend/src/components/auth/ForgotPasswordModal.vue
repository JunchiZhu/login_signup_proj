<script setup lang="ts">
import axios from "axios";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import PrimaryButton from "../ui/PrimaryButton.vue";
import TextField from "../ui/TextField.vue";
import { useAuth } from "../../lib/useAuth";

const props = defineProps<{
  initialEmail?: string;
}>();

const emit = defineEmits<{
  (e: "close"): void;
  (e: "shy", v: boolean): void;
  (e: "done"): void;
}>();

const { requestPasswordReset, verifyPasswordResetCode, completePasswordReset, normalizeErrorMessage } =
  useAuth();

const step = ref<"request" | "verify" | "reset" | "done">("request");

const email = ref(props.initialEmail ?? "");
const code = ref("");
const resetToken = ref("");
const newPassword = ref("");
const newPassword2 = ref("");

const loading = ref(false);
const msgError = ref<string | null>(null);
const msgOk = ref<string | null>(null);

const cooldown = ref(0);
let timer: number | null = null;

const emailValid = computed(() => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim()));
const canSend = computed(() => emailValid.value && !loading.value && cooldown.value <= 0);
const canVerify = computed(() => !loading.value);
const canReset = computed(() => !loading.value);

function startCooldown(seconds = 60) {
  cooldown.value = seconds;
  if (timer) window.clearInterval(timer);
  timer = window.setInterval(() => {
    cooldown.value -= 1;
    if (cooldown.value <= 0 && timer) {
      window.clearInterval(timer);
      timer = null;
    }
  }, 1000);
}

async function onSendCode() {
  msgError.value = null;
  msgOk.value = null;

  const e = email.value.trim();
  if (!e) {
    msgError.value = "请输入邮箱";
    return;
  }
  if (!emailValid.value) {
    msgError.value = "邮箱格式不正确";
    return;
  }

  loading.value = true;
  try {
    await requestPasswordReset(e);
    msgOk.value = "验证码已发送，请检查邮箱";
    step.value = "verify";
    startCooldown(60);
  } catch (err) {
    if (axios.isAxiosError(err)) {
      const retry = (err.response?.data as any)?.data?.retry_after_sec;
      if (typeof retry === "number" && retry > 0) startCooldown(Math.min(180, retry));
    }
    msgError.value = normalizeErrorMessage(err);
  } finally {
    loading.value = false;
  }
}

async function onVerifyCode() {
  msgError.value = null;
  msgOk.value = null;

  const e = email.value.trim();
  const c = code.value.trim();

  if (!emailValid.value) {
    msgError.value = "邮箱格式不正确";
    return;
  }
  if (!c || c.length !== 6) {
    msgError.value = "请输入 6 位验证码";
    return;
  }

  loading.value = true;
  try {
    resetToken.value = await verifyPasswordResetCode({ email: e, code: c });
    msgOk.value = "验证码校验通过，请设置新密码";
    step.value = "reset";
  } catch (err) {
    msgError.value = normalizeErrorMessage(err);
  } finally {
    loading.value = false;
  }
}

async function onCompleteReset() {
  msgError.value = null;
  msgOk.value = null;

  const token = resetToken.value.trim();
  const p1 = newPassword.value.trim();
  const p2 = newPassword2.value.trim();

  if (!token) {
    msgError.value = "会话已失效，请重新校验验证码";
    step.value = "verify";
    return;
  }
  if (!p1 || p1.length < 8) {
    msgError.value = "新密码至少 8 位";
    return;
  }
  if (p1 !== p2) {
    msgError.value = "两次输入的密码不一致";
    return;
  }

  loading.value = true;
  try {
    await completePasswordReset({ reset_token: token, new_password: p1 });
    msgOk.value = "密码已更新，请使用新密码登录";
    step.value = "done";
    emit("done");
  } catch (err) {
    msgError.value = normalizeErrorMessage(err);
  } finally {
    loading.value = false;
    emit("shy", false);
  }
}

function onClose() {
  emit("shy", false);
  emit("close");
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === "Escape") onClose();
}

watch(
  () => props.initialEmail,
  (v) => {
    if (typeof v === "string" && v && !email.value) email.value = v;
  }
);

onMounted(() => {
  document.addEventListener("keydown", onKeydown);
});

onBeforeUnmount(() => {
  document.removeEventListener("keydown", onKeydown);
  if (timer) window.clearInterval(timer);
});
</script>

<template>
  <div class="overlay" role="dialog" aria-modal="true" aria-label="忘记密码">
    <div class="panel">
      <div class="top">
        <div>
          <div class="title">忘记密码</div>
          <div class="desc">
            通过邮箱验证码重置密码（企业通用流程）。
          </div>
        </div>
        <button class="close" type="button" @click="onClose" aria-label="关闭">×</button>
      </div>

      <div class="body">
        <TextField
          id="fp-email"
          name="email"
          v-model="email"
          label="邮箱"
          inputmode="email"
          autocomplete="username"
          placeholder="you@example.com"
          :error="null"
        />

        <template v-if="step === 'verify' || step === 'reset' || step === 'done'">
          <TextField
            id="fp-code"
            name="otp"
            v-model="code"
            label="验证码"
            inputmode="numeric"
            autocomplete="one-time-code"
            placeholder="6 位数字"
            :error="null"
          />
        </template>

        <template v-if="step === 'reset' || step === 'done'">
          <TextField
            id="fp-newpwd"
            name="new_password"
            v-model="newPassword"
            label="新密码"
            type="password"
            autocomplete="new-password"
            placeholder="至少 8 位"
            :error="null"
            @focus="emit('shy', true)"
            @blur="emit('shy', false)"
          />

          <TextField
            id="fp-newpwd2"
            name="new_password_confirm"
            v-model="newPassword2"
            label="确认新密码"
            type="password"
            autocomplete="new-password"
            placeholder="再次输入新密码"
            :error="null"
          />
        </template>

        <div class="msg" aria-live="polite">
          <span v-if="msgError" class="err">{{ msgError }}</span>
          <span v-else-if="msgOk" class="ok">{{ msgOk }}</span>
        </div>

        <div class="actions">
          <button class="ghost" type="button" @click="onClose">返回</button>

          <PrimaryButton
            v-if="step === 'request'"
            type="button"
            :loading="loading"
            :disabled="!canSend"
            @click="onSendCode"
          >
            {{ cooldown > 0 ? `重新发送（${cooldown}s）` : "发送验证码" }}
          </PrimaryButton>

          <PrimaryButton
            v-else-if="step === 'verify'"
            type="button"
            :loading="loading"
            :disabled="!canVerify"
            @click="onVerifyCode"
          >
            校验验证码
          </PrimaryButton>

          <PrimaryButton
            v-else-if="step === 'reset'"
            type="button"
            :loading="loading"
            :disabled="!canReset"
            @click="onCompleteReset"
          >
            更新密码
          </PrimaryButton>

          <PrimaryButton
            v-else
            type="button"
            :disabled="false"
            @click="onClose"
          >
            完成
          </PrimaryButton>
        </div>

        <div class="hint">
          没收到邮件？请检查垃圾箱；或稍后重试（系统有发送冷却时间）。
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.overlay{
  position:fixed;
  inset:0;
  --uiScale: 1.2;
  background: rgba(0,0,0,.55);
  backdrop-filter: blur(10px);
  display:flex;
  align-items:center;
  justify-content:center;
  padding: 18px;
  z-index: 50;
}
.panel{
  width: min(520px, 100%);
  background: rgba(10,12,18,.92);
  border: 1px solid rgba(255,255,255,.12);
  border-radius: calc(var(--radius) + 10px);
  box-shadow: 0 30px 90px rgba(0,0,0,.65);
  overflow:hidden;
}
.top{
  display:flex;
  align-items:flex-start;
  justify-content:space-between;
  gap: 12px;
  padding: 18px 20px 14px 20px;
  border-bottom: 1px solid rgba(255,255,255,.10);
  background: rgba(0,0,0,.22);
}
.title{
  font-weight: 750;
  letter-spacing:-.02em;
  font-size: 16px;
}
.desc{
  margin-top: 6px;
  color: rgba(255,255,255,.60);
  font-size: 13px;
  line-height: 1.5;
}
.close{
  width: 36px;
  height: 36px;
  border-radius: 10px;
  border: 1px solid rgba(255,255,255,.12);
  background: transparent;
  color: rgba(255,255,255,.80);
  cursor:pointer;
  font-size: 18px;
  line-height: 1;
}
.close:hover{
  border-color: rgba(56,189,248,.26);
}
.body{
  padding: 16px 20px 20px 20px;
  display:flex;
  flex-direction:column;
  gap: 12px;
}
.msg{
  min-height: 18px;
  font-size: 13px;
}
.err{ color: var(--danger); }
.ok{ color: var(--success); }
.actions{
  display:flex;
  justify-content:space-between;
  gap: 10px;
}
.ghost{
  height: 48px;
  border-radius: 12px;
  border: 1px solid rgba(255,255,255,.12);
  background: rgba(0,0,0,.18);
  cursor:pointer;
  color: rgba(255,255,255,.74);
  padding: 0 14px;
  font-size: 15px;
}
.ghost:hover{
  border-color: rgba(56,189,248,.22);
  color: rgba(255,255,255,.86);
}
.hint{
  color: rgba(255,255,255,.52);
  font-size: 13px;
  line-height: 1.5;
}
</style>


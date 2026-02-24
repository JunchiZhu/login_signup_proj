<script setup lang="ts">
defineProps<{
  loading?: boolean;
  disabled?: boolean;
  type?: "button" | "submit";
}>();
</script>

<template>
  <button class="btn" :disabled="disabled || loading" :type="type ?? 'button'">
    <span v-if="loading" class="spinner" aria-hidden="true"></span>
    <span class="label"><slot /></span>
  </button>
</template>

<style scoped>
.btn{
  height: calc(48px * var(--uiScale, 1));
  border-radius: calc(12px * var(--uiScale, 1));
  border: 1px solid rgba(255,255,255,.14);
  background: linear-gradient(180deg, rgba(255,255,255,.12), rgba(255,255,255,.06));
  color: rgba(255,255,255,.92);
  font-weight: 650;
  font-size: calc(16px * var(--uiScale, 1));
  letter-spacing: .01em;
  cursor:pointer;
  transition: transform 80ms ease, background 140ms ease, box-shadow 140ms ease, border-color 140ms ease;
  box-shadow: 0 18px 34px rgba(0,0,0,.46);
  display:flex;
  align-items:center;
  justify-content:center;
  gap: 10px;
}
.btn:hover{
  border-color: rgba(56,189,248,.28);
  box-shadow: 0 20px 40px rgba(0,0,0,.52);
}
.btn:active{
  transform: translateY(1px) scale(.99);
}
.btn:focus{
  outline: 3px solid rgba(56,189,248,.25);
  outline-offset: 2px;
}
.btn:disabled{
  opacity:.55;
  cursor:not-allowed;
}
.spinner{
  width: calc(14px * var(--uiScale, 1));
  height: calc(14px * var(--uiScale, 1));
  border-radius: 999px;
  border: 2px solid rgba(255,255,255,.35);
  border-top-color: rgba(56,189,248,.95);
  animation: spin .9s linear infinite;
}
@keyframes spin{ to{ transform: rotate(360deg);} }
</style>


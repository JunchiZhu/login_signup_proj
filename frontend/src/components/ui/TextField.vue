<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  id: string;
  name?: string;
  label: string;
  modelValue: string;
  type?: string;
  placeholder?: string;
  autocomplete?: string;
  inputmode?: "none" | "text" | "tel" | "url" | "email" | "numeric" | "decimal" | "search";
  error?: string | null;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", v: string): void;
  (e: "focus"): void;
  (e: "blur"): void;
}>();

const describedBy = computed(() => (props.error ? `${props.id}-error` : undefined));
</script>

<template>
  <div class="field">
    <label class="label" :for="id">{{ label }}</label>
    <input
      class="input"
      :id="id"
      :name="name ?? id"
      :type="type ?? 'text'"
      :value="modelValue"
      :placeholder="placeholder"
      :autocomplete="autocomplete"
      :inputmode="inputmode"
      :aria-invalid="!!error"
      :aria-describedby="describedBy"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
      @focus="emit('focus')"
      @blur="emit('blur')"
    />
    <div class="error" :id="`${id}-error`" aria-live="polite">
      {{ error ?? "" }}
    </div>
  </div>
</template>

<style scoped>
.field{
  display:flex;
  flex-direction:column;
  gap: 6px;
}
.label{
  font-size: calc(14px * var(--uiScale, 1));
  color: rgba(255,255,255,.78);
}
.input{
  height: calc(48px * var(--uiScale, 1));
  border-radius: calc(12px * var(--uiScale, 1));
  border: 1px solid rgba(255,255,255,.12);
  background: rgba(0,0,0,.22);
  padding: 0 calc(12px * var(--uiScale, 1));
  font-size: calc(16px * var(--uiScale, 1));
  outline:none;
  color: var(--text);
  transition: box-shadow 160ms ease, border-color 160ms ease, transform 80ms ease, background 160ms ease;
}
.input:focus{
  border-color: rgba(56,189,248,.55);
  box-shadow: 0 0 0 4px rgba(56,189,248,.16);
  background: rgba(0,0,0,.30);
}
.error{
  min-height: calc(16px * var(--uiScale, 1));
  font-size: 12px;
  color: var(--danger);
  margin-top: -2px;
}
</style>


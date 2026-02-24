<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import AuthCard from "./components/auth/AuthCard.vue";
import Stage from "./components/stage/Stage.vue";
import { useAuth } from "./lib/useAuth";

const view = ref<"login" | "register">("login");
const isShy = ref(false);

const { user, fetchMe } = useAuth();

const subtitle = computed(() => {
  if (user.value) return `已登录：${user.value.email}`;
  return view.value === "login" ? "登录到企业工作台" : "创建你的企业账号";
});

onMounted(() => {
  fetchMe();
});
</script>

<template>
  <main class="page" aria-label="登录注册页面">
    <section class="left" aria-label="动效展示区">
      <Stage :shy="isShy" />
    </section>

    <section class="right" aria-label="认证表单区">
      <div class="rightInner">
        <div class="head">
          <div class="brand" aria-hidden="true">
            <div class="logo"></div>
            <span>鸿观</span>
          </div>
          <h1>Secure Access</h1>
          <p class="sub">{{ subtitle }}</p>
        </div>

        <AuthCard
          v-model:view="view"
          @shy="isShy = $event"
        />
      </div>
    </section>
  </main>
</template>

<style scoped>
.page{
  min-height:100vh;
  display:grid;
  grid-template-columns: minmax(320px, 34vw) 1fr;
  align-items:stretch;
}

@media (max-width: 980px){
  .page{
    grid-template-columns: 1fr;
    grid-template-rows: auto auto;
  }
  .left{
    min-height: 52vh;
    border-right: none;
  }
}

.left{
  position:relative;
  min-height:100vh;
  border-right: 1px solid rgba(255,255,255,.06);
}

.right{
  --uiScale: 1.2;
  padding: clamp(18px, 4vw, 56px);
  display:flex;
  align-items:center;
  justify-content:center;
}

.rightInner{
  width:min(720px, 100%);
}

.head{
  margin-bottom: 14px;
}

.brand{
  display:flex;
  align-items:center;
  gap: 10px;
  margin-bottom: 10px;
  opacity:.92;
}
.logo{
  width: 34px;
  height: 34px;
  border-radius: 12px;
  background:
    radial-gradient(18px 18px at 30% 30%, rgba(255,255,255,.35), transparent 55%),
    linear-gradient(135deg, rgba(56,189,248,.95), rgba(99,102,241,.85));
  box-shadow: 0 14px 24px rgba(56,189,248,.10);
  border: 1px solid rgba(255,255,255,.10);
}
.brand span{
  font-weight: 650;
  letter-spacing:-.02em;
}

h1{
  margin: 8px 0 6px 0;
  font-size: calc(34px * var(--uiScale, 1));
  letter-spacing: -.03em;
}
.sub{
  margin: 0 0 18px 0;
  color: var(--muted);
  font-size: calc(15px * var(--uiScale, 1));
  line-height:1.5;
}

</style>


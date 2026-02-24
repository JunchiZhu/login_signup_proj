import { ref } from "vue";
import axios from "axios";
import { api, type ApiResponse } from "./api";
import type { User } from "./types";

const user = ref<User | null>(null);

function normalizeErrorMessage(err: unknown): string {
  if (typeof err === "string") return err;
  if (axios.isAxiosError(err)) {
    const status = err.response?.status;
    const data = err.response?.data as any;
    if (data && typeof data === "object" && typeof data.message === "string") {
      return data.message;
    }
    if (typeof status === "number") return `请求失败（HTTP ${status}）`;
    return "网络错误，请检查后端是否启动";
  }
  if (err && typeof err === "object" && "message" in err) {
    return String((err as any).message);
  }
  return "请求失败，请稍后重试";
}

export function useAuth() {
  async function fetchMe() {
    try {
      const res = await api.get<ApiResponse<{ user: User }>>("/auth/me");
      if (res.data.code === 0) user.value = res.data.data.user;
      else user.value = null;
    } catch {
      user.value = null;
    }
  }

  async function login(payload: { email: string; password: string; remember: boolean }) {
    const res = await api.post<ApiResponse<{ user: User }>>("/auth/login", payload);
    if (res.data.code !== 0) throw new Error(res.data.message);
    user.value = res.data.data.user;
    return user.value;
  }

  async function register(payload: {
    email: string;
    password: string;
    company_name?: string;
  }) {
    const res = await api.post<ApiResponse<{ user: User }>>("/auth/register", payload);
    if (res.data.code !== 0) throw new Error(res.data.message);
    user.value = res.data.data.user;
    return user.value;
  }

  async function logout() {
    try {
      await api.post<ApiResponse<{}>>("/auth/logout", {});
    } finally {
      user.value = null;
    }
  }

  async function requestPasswordReset(email: string) {
    const res = await api.post<ApiResponse<{}>>("/auth/password/reset/request", { email });
    if (res.data.code !== 0) throw new Error(res.data.message);
    return true;
  }

  async function verifyPasswordResetCode(payload: { email: string; code: string }) {
    const res = await api.post<ApiResponse<{ reset_token: string }>>(
      "/auth/password/reset/verify",
      payload
    );
    if (res.data.code !== 0) throw new Error(res.data.message);
    return res.data.data.reset_token;
  }

  async function completePasswordReset(payload: {
    reset_token: string;
    new_password: string;
  }) {
    const res = await api.post<ApiResponse<{}>>("/auth/password/reset/complete", payload);
    if (res.data.code !== 0) throw new Error(res.data.message);
    return true;
  }

  return {
    user,
    fetchMe,
    login,
    register,
    logout,
    requestPasswordReset,
    verifyPasswordResetCode,
    completePasswordReset,
    normalizeErrorMessage
  };
}


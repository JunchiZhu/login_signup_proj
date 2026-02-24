import axios from "axios";

export type ApiResponse<T> = {
  code: number;
  message: string;
  data: T;
};

export const api = axios.create({
  baseURL: "/api",
  withCredentials: true,
  headers: {
    "Content-Type": "application/json"
  }
});

let csrfToken: string | null = null;
let csrfInitPromise: Promise<void> | null = null;

async function ensureCsrf() {
  if (csrfToken) return;
  if (!csrfInitPromise) {
    csrfInitPromise = api
      .get<ApiResponse<{ csrf_token: string }>>("/csrf")
      .then((res) => {
        if (res.data.code === 0) csrfToken = res.data.data.csrf_token;
      })
      .finally(() => {
        // keep token cached; allow retry on failure
      });
  }
  await csrfInitPromise;
}

api.interceptors.request.use(async (config) => {
  const method = (config.method || "get").toLowerCase();
  if (!["get", "head", "options"].includes(method)) {
    await ensureCsrf();
    if (csrfToken) {
      config.headers = config.headers ?? {};
      (config.headers as any)["X-CSRF-Token"] = csrfToken;
    }
  }
  return config;
});


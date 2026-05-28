import axios from "axios";

const client = axios.create({
  baseURL: "/api/v1",
  timeout: 30000,
  withCredentials: true,
});

// Response interceptor: unwrap data, handle 401
client.interceptors.response.use(
  (response) => {
    const body = response.data;
    if (!body || typeof body !== "object") {
      return body;
    }
    if (body.code !== 0) {
      return Promise.reject(body);
    }
    return body.data;
  },
  (error) => {
    if (error.response?.status === 401) {
      const isAuthMe = error.config?.url?.endsWith("/auth/me");
      if (!isAuthMe && window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export default client;

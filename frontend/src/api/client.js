import axios from "axios";

const api = axios.create({
  baseURL: "/api/v1",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export function login(username, password) {
  const form = new URLSearchParams();
  form.append("username", username);
  form.append("password", password);
  return api.post("/auth/token", form, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
}

export function register(username, password) {
  return api.post("/auth/register", { username, password });
}

export function getMe() {
  return api.get("/auth/me");
}

export function getPRs(params = {}) {
  return api.get("/prs", { params });
}

export function getPR(id) {
  return api.get(`/prs/${id}`);
}

export function getNextPR() {
  return api.get("/prs/next");
}

export function importPRs(repo, prNumbers) {
  return api.post("/prs/import", { repo, pr_numbers: prNumbers });
}

export function deletePR(id) {
  return api.delete(`/prs/${id}`);
}

export function getReviews(prId) {
  return api.get(`/prs/${prId}/reviews`);
}

export function createAnnotation(data) {
  return api.post("/annotations", data);
}

export function getMyAnnotations() {
  return api.get("/annotations/mine");
}

export function getAnnotationStats() {
  return api.get("/annotations/stats");
}

export function exportDataset(params = {}) {
  return api.get("/dataset/export", {
    params,
    responseType: "blob",
  });
}

export function getDatasetStats() {
  return api.get("/dataset/stats");
}

export default api;

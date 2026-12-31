import axios from "axios";
import AsyncStorage from "@react-native-async-storage/async-storage";

const STORAGE_KEY = "panditji.backendBaseUrl";
const DEFAULT_URL = "http://192.168.1.5:4000";
let baseURL = DEFAULT_URL;
let client = axios.create({ baseURL, timeout: 20000 });

function normalizeUrl(value) {
  const clean = String(value || "").trim().replace(/\\/+$/, "");
  if (!/^https?:\\/\\//i.test(clean)) throw new Error("URL http:// ya https:// se shuru hona chahiye.");
  return clean;
}

async function init() {
  try {
    const saved = await AsyncStorage.getItem(STORAGE_KEY);
    if (saved) {
      baseURL = normalizeUrl(saved);
      client = axios.create({ baseURL, timeout: 20000 });
    }
  } catch (_) {}
  return baseURL;
}

async function setBaseUrl(value) {
  baseURL = normalizeUrl(value);
  await AsyncStorage.setItem(STORAGE_KEY, baseURL);
  client = axios.create({ baseURL, timeout: 20000 });
  return baseURL;
}

const request = async (method, path, config) => {
  await init();
  return client.request({ method, url: path, ...(config || {}) });
};

export const api = {
  init,
  getBaseUrl: () => baseURL,
  setBaseUrl,
  health: () => request("get", "/api/health"),
  companies: () => request("get", "/api/companies"),
  dayBook: (company, from, to) => request("get", "/api/reports/day-book", { params: { company, from, to } }),
  stockSummary: (company, from, to) => request("get", "/api/reports/stock-summary", { params: { company, from, to } }),
  profitLoss: (company, from, to) => request("get", "/api/reports/profit-loss", { params: { company, from, to } }),
  analyzeSalesPurchase: (vouchers, month, year) => request("post", "/api/analysis/sales-purchase", { data: { vouchers, month, year } }),
  analyzeStock: (stockItems) => request("post", "/api/analysis/stock", { data: { stockItems } }),
  gstPosition: (ledgers) => request("post", "/api/analysis/gst-position", { data: ledgers }),
  gstr9Applicability: (turnover) => request("get", "/api/analysis/gstr9-applicability", { params: { turnover } }),
  gstGuide: (form) => request("get", `/api/gst-guide/${form}`),
  chat: (question, companyDataContext, history) => request("post", "/api/chat", { data: { question, companyDataContext, history } }),
};

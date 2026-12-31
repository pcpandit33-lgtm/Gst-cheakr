import axios from "axios";
import AsyncStorage from "@react-native-async-storage/async-storage";
import * as SecureStore from "expo-secure-store";
const URL_KEY = "panditji.backendBaseUrl";
const API_KEY_STORAGE = "panditji.backendApiKey";
const DEFAULT_URL = "http://192.168.1.5:4000";
let baseURL = DEFAULT_URL;
let apiKey = "";
let client = axios.create({ baseURL, timeout: 20000 });
function normalizeUrl(value) {
  const clean = String(value || "").trim().replace(/\/+$/, "");
  if (!/^https?:\/\//i.test(clean)) throw new Error("URL http:// ya https:// se shuru hona chahiye.");
  return clean;
}
function rebuildClient() {
  client = axios.create({ baseURL, timeout: 20000, headers: apiKey ? { "x-panditji-key": apiKey } : {} });
}
async function init() {
  try {
    const [savedUrl, savedKey] = await Promise.all([AsyncStorage.getItem(URL_KEY), SecureStore.getItemAsync(API_KEY_STORAGE)]);
    if (savedUrl) baseURL = normalizeUrl(savedUrl);
    apiKey = savedKey || "";
    rebuildClient();
  } catch (_) {}
  return baseURL;
}
async function setBaseUrl(value) {
  baseURL = normalizeUrl(value);
  await AsyncStorage.setItem(URL_KEY, baseURL);
  rebuildClient();
  return baseURL;
}
async function setApiKey(value) {
  apiKey = String(value || "").trim();
  if (apiKey) await SecureStore.setItemAsync(API_KEY_STORAGE, apiKey);
  else await SecureStore.deleteItemAsync(API_KEY_STORAGE);
  rebuildClient();
  return apiKey;
}
const request = async (method, path, config) => { await init(); return client.request({ method, url: path, ...(config || {}) }); };
export const api = {
  init, getBaseUrl: () => baseURL, setBaseUrl, setApiKey, getApiKey: () => apiKey,
  health: () => request("get", "/api/health"),
  authCheck: () => request("get", "/api/auth/check"),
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

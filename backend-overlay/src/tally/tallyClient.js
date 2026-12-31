const axios = require("axios");
const { parseStringPromise } = require("xml2js");
const requests = require("./xmlRequests");

const TALLY_HOST = process.env.TALLY_HOST || "127.0.0.1";
const TALLY_PORT = process.env.TALLY_PORT || "9000";
const TALLY_URL = `http://${TALLY_HOST}:${TALLY_PORT}`;

async function sendToTally(xmlBody) {
  try {
    const response = await axios.post(TALLY_URL, xmlBody, {
      headers: { "Content-Type": "text/xml; charset=utf-8" },
      timeout: 15000,
    });
    const parsed = await parseStringPromise(response.data, {
      explicitArray: false,
      trim: true,
      attrkey: "$",
      charkey: "_",
    });
    return { ok: true, data: parsed };
  } catch (err) {
    const isConnectionError = ["ECONNREFUSED", "ECONNABORTED", "ETIMEDOUT", "EHOSTUNREACH"].includes(err.code);
    return {
      ok: false,
      error: isConnectionError
        ? "Tally se connection nahi hua. TallyPrime, Connectivity port aur PC network/IP check karein."
        : (err.response?.data ? "Tally ne request reject ki: " + String(err.response.data).slice(0, 300) : err.message),
    };
  }
}

function collectCompanyNames(node, found = []) {
  if (!node || typeof node !== "object") return found;
  if (Array.isArray(node)) {
    for (const item of node) collectCompanyNames(item, found);
    return found;
  }
  for (const [key, value] of Object.entries(node)) {
    if (key.toUpperCase() === "COMPANY") {
      const items = Array.isArray(value) ? value : [value];
      for (const item of items) {
        const name = item?.$?.NAME || item?.NAME || item?.name || (typeof item === "string" ? item : "");
        if (name && !found.includes(String(name).trim())) found.push(String(name).trim());
      }
    }
    if (value && typeof value === "object") collectCompanyNames(value, found);
  }
  return found;
}

async function getCompanies() {
  const result = await sendToTally(requests.listOfCompanies());
  if (!result.ok) return result;
  const companies = collectCompanyNames(result.data);
  return { ok: true, companies, raw: result.data };
}

async function getDayBook(companyName, fromDate, toDate) {
  return sendToTally(requests.dayBook({ companyName, fromDate, toDate }));
}
async function getStockSummary(companyName, fromDate, toDate) {
  return sendToTally(requests.stockSummary({ companyName, fromDate, toDate }));
}
async function getTrialBalance(companyName, fromDate, toDate) {
  return sendToTally(requests.trialBalance({ companyName, fromDate, toDate }));
}
async function getProfitAndLoss(companyName, fromDate, toDate) {
  return sendToTally(requests.profitAndLoss({ companyName, fromDate, toDate }));
}
async function getReceivables(companyName, fromDate, toDate) {
  return sendToTally(requests.outstandingReceivables({ companyName, fromDate, toDate }));
}
async function getPayables(companyName, fromDate, toDate) {
  return sendToTally(requests.outstandingPayables({ companyName, fromDate, toDate }));
}
async function getGstr1(companyName, fromDate, toDate) {
  return sendToTally(requests.gstr1({ companyName, fromDate, toDate }));
}
async function getGstr3b(companyName, fromDate, toDate) {
  return sendToTally(requests.gstr3b({ companyName, fromDate, toDate }));
}

module.exports = { TALLY_URL, getCompanies, getDayBook, getStockSummary, getTrialBalance, getProfitAndLoss, getReceivables, getPayables, getGstr1, getGstr3b };

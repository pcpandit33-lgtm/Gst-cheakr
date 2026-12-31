const numberOrZero = value => {
  const n = Number(String(value ?? 0).replace(/,/g, "").trim());
  return Number.isFinite(n) ? n : 0;
};

function summarizeSalesPurchase(vouchers, { month, year } = {}) {
  const monthNum = month ? Number(month) : null;
  const yearNum = year ? Number(year) : null;
  const filtered = vouchers.filter(v => {
    if (!monthNum && !yearNum) return true;
    const d = new Date(v.date);
    if (Number.isNaN(d.getTime())) return false;
    return (!monthNum || d.getMonth() + 1 === monthNum) && (!yearNum || d.getFullYear() === yearNum);
  });
  const sales = filtered.filter(v => v.type === "sale");
  const purchases = filtered.filter(v => v.type === "purchase");
  const totalSales = sales.reduce((sum, v) => sum + numberOrZero(v.amount), 0);
  const totalPurchases = purchases.reduce((sum, v) => sum + numberOrZero(v.amount), 0);
  const byParty = list => {
    const map = new Map();
    for (const v of list) {
      const party = String(v.party || "Unknown").trim() || "Unknown";
      if (!map.has(party)) map.set(party, { party, total: 0, entries: [] });
      const amount = numberOrZero(v.amount);
      const item = map.get(party);
      item.total += amount;
      item.entries.push({ date: v.date || null, amount });
    }
    return [...map.values()].sort((a, b) => b.total - a.total);
  };
  return {
    totalSales, totalPurchases, grossProfit: totalSales - totalPurchases,
    isProfit: totalSales - totalPurchases >= 0,
    salesByParty: byParty(sales), purchasesByParty: byParty(purchases),
    voucherCount: filtered.length,
  };
}

function analyzeStock(stockItems) {
  const withMovement = stockItems.map(item => {
    const openingQty = numberOrZero(item.openingQty);
    const inwardQty = numberOrZero(item.inwardQty);
    const outwardQty = numberOrZero(item.outwardQty);
    const closingQty = numberOrZero(item.closingQty);
    const netMovement = inwardQty - outwardQty;
    return {
      ...item, openingQty, inwardQty, outwardQty, closingQty,
      closingValue: numberOrZero(item.closingValue),
      netMovement,
      status: closingQty < 0 ? "minus (negative stock)" : netMovement >= 0 ? "plus" : "ghat raha hai (depleting)",
    };
  });
  const negativeStock = withMovement.filter(i => i.closingQty < 0);
  const increasing = withMovement.filter(i => i.netMovement > 0).sort((a, b) => b.netMovement - a.netMovement);
  const decreasing = withMovement.filter(i => i.netMovement < 0).sort((a, b) => a.netMovement - b.netMovement);
  return { totalItems: stockItems.length, negativeStock, topIncreasing: increasing.slice(0, 10), topDecreasing: decreasing.slice(0, 10), all: withMovement };
}

function gstPosition(gstLedgers = {}) {
  const netCgst = numberOrZero(gstLedgers.outputCgst) - numberOrZero(gstLedgers.inputCgst);
  const netSgst = numberOrZero(gstLedgers.outputSgst) - numberOrZero(gstLedgers.inputSgst);
  const netIgst = numberOrZero(gstLedgers.outputIgst) - numberOrZero(gstLedgers.inputIgst);
  return {
    netCgst, netSgst, netIgst,
    totalPayable: Math.max(netCgst, 0) + Math.max(netSgst, 0) + Math.max(netIgst, 0),
    totalCreditCarriedForward: Math.max(-netCgst, 0) + Math.max(-netSgst, 0) + Math.max(-netIgst, 0),
  };
}
module.exports = { summarizeSalesPurchase, analyzeStock, gstPosition };

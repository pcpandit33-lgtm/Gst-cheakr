function xmlEscape(value) {
  return String(value ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&apos;");
}

function envelope({ reportName, companyName, fromDate, toDate, staticVars = "" }) {
  return `<ENVELOPE>
  <HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER>
  <BODY><EXPORTDATA><REQUESTDESC>
    <REPORTNAME>${xmlEscape(reportName)}</REPORTNAME>
    <STATICVARIABLES>
      ${companyName ? `<SVCURRENTCOMPANY>${xmlEscape(companyName)}</SVCURRENTCOMPANY>` : ""}
      ${fromDate ? `<SVFROMDATE>${xmlEscape(fromDate)}</SVFROMDATE>` : ""}
      ${toDate ? `<SVTODATE>${xmlEscape(toDate)}</SVTODATE>` : ""}
      ${staticVars}
    </STATICVARIABLES>
  </REQUESTDESC></EXPORTDATA></BODY>
</ENVELOPE>`;
}

const listOfCompanies = () => `<ENVELOPE><HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER><BODY><EXPORTDATA><REQUESTDESC><REPORTNAME>List of Companies</REPORTNAME></REQUESTDESC></EXPORTDATA></BODY></ENVELOPE>`;
const dayBook = ({ companyName, fromDate, toDate }) => envelope({ reportName: "Day Book", companyName, fromDate, toDate });
const stockSummary = ({ companyName, fromDate, toDate }) => envelope({ reportName: "Stock Summary", companyName, fromDate, toDate });
const trialBalance = ({ companyName, fromDate, toDate }) => envelope({ reportName: "Trial Balance", companyName, fromDate, toDate });
const profitAndLoss = ({ companyName, fromDate, toDate }) => envelope({ reportName: "Profit and Loss A/c", companyName, fromDate, toDate });
const outstandingReceivables = ({ companyName, fromDate, toDate }) => envelope({ reportName: "Bills Receivable", companyName, fromDate, toDate });
const outstandingPayables = ({ companyName, fromDate, toDate }) => envelope({ reportName: "Bills Payable", companyName, fromDate, toDate });
const gstr1 = ({ companyName, fromDate, toDate }) => envelope({ reportName: "GSTR-1", companyName, fromDate, toDate });
const gstr3b = ({ companyName, fromDate, toDate }) => envelope({ reportName: "GSTR-3B", companyName, fromDate, toDate });

module.exports = { listOfCompanies, dayBook, stockSummary, trialBalance, profitAndLoss, outstandingReceivables, outstandingPayables, gstr1, gstr3b };

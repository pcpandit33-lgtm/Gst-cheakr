# Pandit Ji — setup notes

## PC par backend
1. TallyPrime PC par open rakhein aur XML/HTTP connectivity ka port enable karein (normally 9000).
2. Backend folder me `.env.example` ko copy karke `.env` banayein.
3. `API_KEY` ko ek lambi, private password value se replace karein.
4. `TALLY_HOST=127.0.0.1` rakhein jab backend aur Tally ek hi PC par hon.
5. `npm install` aur `npm start` chalayein.
6. Windows Firewall me backend port 4000 ko sirf Private network par allow karein.

## Phone par
1. Phone aur PC ek hi trusted Wi-Fi par hon.
2. App ke Connection tab me PC ka local IPv4 address aur wahi API_KEY daalein.
3. Save & Test Connection dabayein, phir Companies tab me Refresh karein.

## Security
- Tally port 9000 ko internet par expose na karein.
- API_KEY ke bina backend data endpoints request reject karte hain.
- Local HTTP traffic encrypted nahi hota. Public Wi-Fi par use na karein; remote access ke liye properly configured HTTPS/VPN chahiye.
- AI chat ke liye optional ANTHROPIC_API_KEY chahiye; company context third-party AI provider ko bheja jaata hai.

## Abhi ki limitations
Dashboard ke live sales/purchase/stock calculations aur GSTR-2B reconciliation ke liye real Tally export samples aur GST portal export mapping validate karni baaki hai. Voice input (speech-to-text) bhi abhi included nahi hai. App ko complete production tool tabhi maana jaaye jab ye flows real sample data par test ho jaayen.

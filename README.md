# HMT Radar
An independent men's-watch availability dashboard. React/Vite/Tailwind frontend, Python Playwright browser scanners and hourly GitHub Actions.

## Local preview
```sh
npm ci
npm run dev
```
Open http://localhost:5173. Refresh data reloads the JSON snapshot, not the shop. No API secrets are sent to the frontend.

## Scan locally
```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
python -m scrapers.tracker --dry-run
python -m unittest discover -s tests -v
```
The initial JSON is a partial browser-observed sample (not a full automated scan). On hmtwatches.in the men's catalogue uses #menu1 .bc_p_item and #loadMoreBtnData; an add_cart action plus positive prodqty is verified against the product detail Add to Cart control. Coming Soon/Notify Me is unavailable. The SmartBiz .store site has a For Him category with an In Stock filter, data-plp-sku product cards, Next pages and /product/<sku> URLs. A zero result is accepted only with the explicit In Stock filter. When stock appears, positive purchase controls are required; out-of-stock variants are not assumed available. The store adapter tracks currently available candidates rather than crawling all 191 grouped product cards. A partial or failed scan preserves prior data and labels it stale. The unfiltered catalogue isn't scraped hourly. No checkout or cart action is performed.

## GitHub deployment (only after approval)
1. Create a GitHub repository, preferably public for GitHub Pages on Free plans.
2. Commit the reviewed files and merge into default branch main; add remote and push.
3. Settings → Pages → Build and deployment → GitHub Actions.
4. Under Settings → Actions → General ensure workflow permissions allow read/write (if your org permits it).
5. Add repository Actions secrets below. Run the workflow manually first and check both source results. The workflow runs at minute 17 every hour UTC, persists stock data via a bot commit, builds the dashboard and deploys Pages directly. The URL will be https://USERNAME.github.io/REPOSITORY/.
GitHub scheduled jobs can be delayed, and inactive public repositories may have schedules disabled. No deployment is currently configured in this workspace.

## Notifications
Telegram is preferred (Bot API free for ordinary use). Create a bot via @BotFather, send it /start, and obtain your chat ID from getUpdates using the bot token. In GitHub Settings → Secrets and variables → Actions add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID. Never put these in source code or screenshots.
Optional personal WhatsApp alerts: follow https://www.callmebot.com/blog/free-api-whatsapp-messages/ to authorize CallMeBot and obtain your API key. Save WHATSAPP_PHONE (international format) and WHATSAPP_API_KEY as repository secrets. Third-party service, availability and free limits not guaranteed. If both providers are configured, both receive alerts.
Alerts trigger on a newly observed available product or confirmed transition from unavailable to available. An inconclusive scan does not reset last-known availability. Failed notification sends remain queued; a crash around delivery can still cause duplicate messages. The initial sample is a baseline; already available entries do not send on first run. No messages have been sent.

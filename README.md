# Airenza Instagram automation

- **Posts** (Mon, Wed, Fri, 1:07 pm IST): a branded image is designed, a caption is written by Gemini, hashtags are added, and it is published to @airenza_aircon automatically. A Telegram alert follows.
- **Reels** (Tue, Sat, 10:07 am IST): a 15 second reel is made and sent to Telegram with its caption and hashtags. Add a trending song in the Instagram app and post it.

Edit topics in `content/topics.json` and hashtags in `content/hashtags.json`.
Run it any time from the **Actions** tab: *Airenza Instagram* > *Run workflow* > choose `post` or `reel`.

Secrets (Settings > Secrets and variables > Actions): `IG_TOKEN`, `GEMINI_KEY`, `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`.

# Instagram setup (Instagram API with Instagram login)

Once the token is in GitHub, every video that uploads to YouTube is also posted as an
Instagram Reel. Until then that step is skipped. This setup uses **Instagram login**: no
Facebook Page token is needed. It takes about 15 minutes, once.

You need: your Instagram **Creator** or **Business** account, and access to the Meta app
`1789575079095597` at <https://developers.facebook.com/apps/1789575079095597>.
Meta renames buttons often; if a label differs slightly, pick the closest match.

## Step 1: Add Instagram to the app
1. Open the app dashboard → **Add use case** (or **Products**) → **Instagram** → **API setup with Instagram login** → **Set up**.
2. Under **Permissions**, make sure these two are there (add them if not):
   `instagram_business_basic` and `instagram_business_content_publish`.

## Step 2: Add your Instagram account and generate a token
1. In the same Instagram section, find **Generate access tokens** → **Add account**.
2. Log in to Instagram with the account that should post the Reels, and **Allow**.
3. Next to the account, click **Generate token**. Copy the long token shown.
   This is a **60-day Instagram User token**: your **IG_ACCESS_TOKEN**.
   - If Meta asks you to add yourself as an **Instagram Tester** first: App roles → Roles → Add people → Instagram Tester → your username. Then accept the invite in Instagram (Settings → Website permissions → Apps and websites → Tester invites).

You don't need App Review: the app only posts to your own account, and you are its admin.

## Step 3: Save it in GitHub
Terminal on your Mac. Paste the value when it asks (nothing shows on screen) and press Enter:
```bash
gh secret set IG_ACCESS_TOKEN --env youtube-production -R SAI-TARUN-REDDY-ATLA/contentpilot
```
**IG_USER_ID is optional:** the uploader looks it up from the token. If you want to set it
anyway, it's the number shown next to your account in step 2.

Then tell god (Michael) **"IG token set"**. Only that; never the token itself.

## Step 4 (recommended): automatic renewal
The token dies after 60 days unless it is refreshed. The **Instagram Token Refresh** workflow
renews it every Monday, but it needs permission to update the secret:
1. GitHub → your avatar → **Settings → Developer settings → Fine-grained tokens → Generate new token**.
2. Name `contentpilot-secrets`, expiration up to 1 year, **Only select repositories** → `contentpilot`.
3. Repository permissions: **Secrets: Read and write**, **Environments: Read and write**. → **Generate**, copy it.
4. Save it:
   ```bash
   gh secret set IG_SECRETS_PAT --env youtube-production -R SAI-TARUN-REDDY-ATLA/contentpilot
   ```
Without this, put a calendar reminder for day 55 and repeat step 2 + 3.

## Step 5: Check it
- In GitHub **Actions**, run **Instagram Token Refresh** once by hand (it also proves the token works).
- After the next video slot, the run's **Summary** shows `Instagram ✅ <link>`, or `⚠️` and the reason. An Instagram failure never stops the YouTube upload.
- Locally, `IG_ACCESS_TOKEN=… python3 -m src.instagram_upload --whoami` prints the account id and username.

## Limits and troubleshooting
- At most **50 API posts per 24 hours**. The uploader checks this before every post.
- Reels: 3s–15min, MP4/H.264. ContentPilot's 1080×1920 shorts fit.
- "Invalid OAuth access token" / "Session has expired": the token expired. Redo steps 2–3.
- "user_id missing": the token is not for a Creator/Business account. Switch the account type in Instagram and regenerate.
- Using a Facebook-Page token instead? Set the repo variable/env `IG_GRAPH_HOST=https://graph.facebook.com` and `IG_USER_ID`.

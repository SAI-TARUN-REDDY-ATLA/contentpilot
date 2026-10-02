# Instagram setup: cross-post every video as a Reel

Once two secrets exist in GitHub, every video that uploads to YouTube is also posted as an
Instagram Reel. Until then the step is skipped. This takes about 20 minutes, once.

You need: your Instagram **Creator** (or Business) account, a Facebook account, and a
Facebook **Page**. Meta renames buttons often; if a label differs slightly, pick the closest match.

---

## Step 1: Link Instagram to a Facebook Page
1. Instagram app → your profile → **Edit profile**.
2. Under *Public business information*, tap **Page** → **Connect** an existing Facebook Page, or **Create** a new one (any name, for example your channel name).
3. Confirm. Instagram now shows the Page on your profile settings.

## Step 2: Create a Meta app
1. Open <https://developers.facebook.com> and log in with the Facebook account that manages the Page. Click **Get started** if asked, to become a developer.
2. **My Apps** → **Create app**.
3. Use case: **Other** → Next. App type: **Business** → Next.
4. App name: `ContentPilot`. Contact email: yours. Business portfolio: pick yours, or "I don't want to connect a business portfolio yet". → **Create app**.
5. On the app dashboard, find **Instagram** (or **Instagram Graph API**) → **Set up**.

You don't need App Review: the app only posts to accounts you own, and you are its admin.

## Step 3: Get a token and your Instagram user ID
1. Open the **Graph API Explorer**: <https://developers.facebook.com/tools/explorer>.
2. Top right: **Meta App** = `ContentPilot`. **User or Page** = *Get User Access Token*.
3. Under **Permissions**, add all of:
   `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`, `business_management`.
4. Click **Generate Access Token**. In the pop-up, choose **your Page and your Instagram account**, and allow everything.
5. In the query box, paste this and press **Submit**:
   `me/accounts?fields=name,instagram_business_account`
6. In the result, find your Page. The number under `instagram_business_account` → `id` is your **IG_USER_ID**, usually 17 digits starting with `1784…`. Copy it.

## Step 4: Make the token last
The token from step 3 dies in about an hour. Pick **one** option:

**A. Never-expiring token (recommended)**
1. Open <https://business.facebook.com/settings> → **Users → System users** → **Add**. Name: `contentpilot-bot`. Role: **Admin**.
2. Select the new system user → **Assign assets**:
   - **Apps**: `ContentPilot`, Full control;
   - **Pages**: your Page, Full control;
   - **Instagram accounts**: yours, Full control.
3. Click **Generate new token** → app `ContentPilot` → Token expiration: **Never** → tick the five permissions from step 3 → **Generate**.
4. Copy the token. This is your **IG_ACCESS_TOKEN**.

**B. 60-day token (quicker, but must be renewed every two months)**
1. Open <https://developers.facebook.com/tools/debug/accesstoken>, paste the token from step 3 → **Debug** → **Extend Access Token** at the bottom.
2. Copy the new long token. This is your **IG_ACCESS_TOKEN**. Put a calendar reminder for 55 days from now.

## Step 5: Save the two values as GitHub secrets
Don't paste the token into chat, an issue or a file. Store it straight into GitHub.

**Easiest (Terminal on your Mac):** run each command, paste the value when it asks (nothing shows on screen), and press Enter:
```bash
gh secret set IG_USER_ID      --env youtube-production -R SAI-TARUN-REDDY-ATLA/contentpilot
gh secret set IG_ACCESS_TOKEN --env youtube-production -R SAI-TARUN-REDDY-ATLA/contentpilot
```
**Or in the browser:** GitHub → `contentpilot` → **Settings → Environments → youtube-production** → **Add environment secret** → add `IG_USER_ID`, then `IG_ACCESS_TOKEN`.

Then tell god (Michael) **"IG secrets set"**. Only the fact that they are set; never the values. He'll confirm with `gh secret list --env youtube-production`.

## Step 6: Check it
- The next scheduled run posts each published video to Instagram too.
- The run's **Summary** page shows an `Instagram ✅ <link>` row per video, or `⚠️` with the reason.
- An Instagram failure never stops the YouTube upload.

## Limits and troubleshooting
- Instagram allows **50 API posts per 24 hours** per account. The uploader checks this before every post.
- Reels must be 3s to 15 min, MP4/H.264. ContentPilot's 1080×1920 shorts already fit.
- "Invalid OAuth access token" / "Session has expired": the token expired or was revoked. Redo step 4.
- "The user is not an Instagram Business": in Instagram, switch to a Creator or Business account and re-link the Page (step 1).
- "Application does not have permission": a permission from step 3 is missing. Regenerate the token with all five.

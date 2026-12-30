# Auto poster, version 1

One run posts the next file to 1 Instagram account and 1 Facebook Page.

## 1. Accounts
1. Create an Instagram account and switch it to **Business**.
2. Create a Facebook Page and link the Instagram account to it.

## 2. Meta app and token
1. At developers.facebook.com create an app (business use).
2. Open Graph API Explorer, select your app and add these permissions:
   `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`,
   `publish_video`, `instagram_basic`, `instagram_content_publish`,
   `business_management` (only if your Page is in a business portfolio).
3. Generate a user token, then extend it in the Access Token Debugger (long-lived).
4. With the long-lived token, request:
   `me/accounts?fields=name,id,access_token,instagram_business_account`
5. Note the Page `id`, its `access_token`, and `instagram_business_account.id`.

Menu names on Meta's site change often; send me a screenshot (hide tokens) if stuck.

## 3. GitHub
1. Create a **public** repository (Instagram must be able to download images).
   Everything in it, including queued posts, is visible to anyone.
2. Upload these files, including the hidden `.github` folder.
3. Settings > Secrets and variables > Actions: add `PAGE_TOKEN`, `PAGE_ID`,
   `IG_USER_ID`. Never put the token in a file or a chat.

## 4. Post
1. Add files to `content/pair1/queue`: `.jpg` or `.mp4` (9:16 H.264/AAC for Reels).
2. Optional caption: same name with `.txt` (`001.jpg` + `001.txt`).
3. Actions > Post now > Run workflow. Leave "Preview only" ticked first,
   then untick it to post for real.

Files post in name order. If one platform fails, running again retries only that one.
If a run times out, check the account before retrying to avoid a duplicate.

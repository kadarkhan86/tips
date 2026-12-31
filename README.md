# Skill post bot (Excel / Mobile tricks / English)

Roz ek 4-slide carousel banata hai aur Instagram par post karta hai.

## Setup
1. Instagram account ko Professional (Creator/Business) banao.
2. developers.facebook.com par app banao, "Instagram API with Instagram Login" chuno,
   apna account jodo aur long-lived token lo (permissions: instagram_business_basic,
   instagram_business_content_publish). Wahin se Instagram user ID milega.
3. Naya **public** GitHub repo banao aur is folder ki saari files daalo (.github folder bhi).
   Public isliye ki Instagram ko images ka khula link chahiye.
4. Repo > Settings > Secrets and variables > Actions:
   - Secrets: GEMINI_KEY, IG_ACCESS_TOKEN, IG_USER_ID
   - Variable (optional): HANDLE (jaise @aapka_page)
5. Actions tab > "Instagram auto post" > Run workflow (publish OFF).
   Run khatam hone par "preview" download karke slides aur caption check karo.
6. Sab theek ho to dobara chalao, publish ON. Uske baad roz apne aap chalega.

## Dhyan rakho
- Token lagbhag 60 din chalta hai. Isse pehle refresh karke secret update karo:
  https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=TOKEN
  (ye link sirf apne browser mein kholo, kisi ko mat bhejo)
- AI galti kar sakta hai. Bot khud ek baar jaanch karta hai, phir bhi posts dekhte raho.
- Post par "AI info" label lagega.
- Fail hone par pehle Instagram check karo ki post gaya ya nahi, tab dobara chalao.
- Time badalna ho to post.yml mein cron badlo (UTC time mein).

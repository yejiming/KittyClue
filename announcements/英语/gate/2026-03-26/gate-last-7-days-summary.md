# Gate Latest Events Snapshot (Last 7 Days)

- 交易所: Gate
- 语言: 英语
- 抓取范围: 近 7 天活动
- 实际可稳定获取: 列表页快照 15 条，覆盖 2026-03-24 至 2026-03-26 UTC
- 来源页: https://www.gate.com/announcements/activity
- 结构化快照: meta/gate_activity_listing_2026-03-26.json
- 说明: Gate 在当前运行环境下会对直接 HTTP 抓取返回 403，且本地浏览器补救方案因未安装 Chromium 未能批量落地详情页。因此本次先保存稳定可得的活动列表快照，并补录 2 篇可访问详情的正文摘要。

## 近 7 天活动列表

1. 2026-03-26 | CandyDrop 151st: CandyDrop x Tether Gold (XAUT), Trade and Invite Friends to Share 53 XAUT
2. 2026-03-25 | Gate DEX BountyDrop: Join the PACT Airdrop and Share $15,000 PACT
3. 2026-03-25 | Gate Futures Points Airdrop Event #100: Claim 1,000 GUSD & 500 USDT for a Limited Time
4. 2026-03-25 | Gate DEX Global Partner Recruitment Program Now Live—Grow the On-Chain Ecosystem via Referrals
5. 2026-03-25 | Crazy Wednesday #30 Celebration: Register to Get $50, Trade $1 to Unlock Double Rewards Including He...
6. 2026-03-25 | Gold Rush Phase 2: Invite Friends to Trade $1 for a Chance to Win 1 oz of Gold With a 100% Win Rate
7. 2026-03-25 | Master Grid Bots in 1 Minute 4, Zero Cost, New Bot Users Only
8. 2026-03-25 | Gate Prediction Market Exclusive Rewards: Submit Your Prediction Event Proposal and Share a 1,000 GT Prize Pool
9. 2026-03-25 | New User Limited-Time Rewards: Complete Gate Perp DEX Trading Tasks to Earn Up to 30 USDT
10. 2026-03-25 | 5 Million USDT Market Volatility Subsidy: Earn 100 USDT Easily, Extra 50 USDT Bonus for New Users
11. 2026-03-25 | Gate DEX BountyDrop: Join the BINOX Airdrop and Share $10,000 BINOX
12. 2026-03-25 | Gold & Silver vs. BTC & ETH #2: Team Up for Glory, Win 68,000 USDT Prize Pool
13. 2026-03-25 | Treasure Grid Hunt: Trade $1 to Win a Xiaomi SU7 Max, New Users Get Double Rewards
14. 2026-03-24 | Everyone Earns Campaign: Invite Friends to Share a $500,000 Prize Pool and Keep Winning Cash Rewards
15. 2026-03-24 | Convert Lucky Draw Phase 10: Trade $1 to Win, Unlock XPIN and $200

## 详情补录 1

### Gate DEX BountyDrop: Join the PACT Airdrop and Share $15,000 PACT

- 详情页: https://www.gate.com/announcements/article/50398
- 发布时间: 2026-03-25 09:04:08 UTC
- 活动周期: 2026-03-25 至 2026-04-24
- 核心内容:
  Gate DEX 的 BountyDrop 上线 PACT 空投任务。
  奖池为 15,000 PACT，活动结束后从完成全部任务的 1,000 名参与者中随机发放。
  任务要求包括持有至少 10 USDT 资产、关注 Gate DEX 与 PACT 社媒、加入 Discord，并在 Pact Swap DEX 完成指定跨链资产兑换。

## 详情补录 2

### Everyone Earns Campaign: Invite Friends to Share a $500,000 Prize Pool and Keep Winning Cash Rewards

- 详情页: https://www.gate.com/announcements/article/50362
- 发布时间: 2026-03-24 04:00:02 UTC
- 活动周期: 2026-03-24 04:00 至 2026-03-31 04:00 UTC
- 核心内容:
  Gate 推出邀请拉新活动，总奖池 500,000 USDT。
  被邀请人完成 KYC、指定入金和交易任务后，邀请人与被邀请人都可领取奖励。
  奖励以 token vouchers 发放，需在到账后 14 天内激活使用。

## 阻塞说明

- `curl` 直抓 `https://www.gate.com/announcements/activity` 在当前环境返回 HTTP 403。
- 本地 `playwright-cli` 方案需要 Chromium，但当前环境未安装该浏览器。
- 因此这次结果是“稳定列表快照 + 可访问详情补录”，不是完整 HTML 批量归档。

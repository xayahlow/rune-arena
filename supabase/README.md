# 共享投稿与独立审批

当前数据库已连接，玩家无需账号即可提交符文组合。新投稿以 pending（待审核）展示；approved 为已通过，rejected 不公开。玩家页面没有管理员登录或审批入口。

## 维护者审核

1. 登录 [Supabase 项目控制台](https://supabase.com/dashboard/project/kbmmcuvycfotmfznhghj/editor)，进入 Table Editor，选择 **rune_recommendations**。
2. 筛选 `status = pending`，核对 title、description、rune_ids（对应 data.json 中的 id）。
3. 将 **status** 改为 `approved` 并保存，即通过；改为 `rejected` 即移除。可改回 `pending` 恢复。reviewed_at 自动记录状态变更时间。
4. 玩家刷新网页或点击“刷新推荐”即可看到结果。不要修改投稿的 game_version、created_at 或 id。

仅给实际维护者项目控制台权限，普通玩家不需要 Supabase 账号。

## 版本更新

GitHub Pages 发布工作流使用 GitHub 签发的短期 OIDC 令牌调用 sync-rune-catalog。服务端验证签名、有效期、audience、仓库、main 分支、工作流文件和事件类型，然后从此仓库指定提交读取版本和符文列表。PR、其他仓库、其他工作流和普通公开 key 均不能同步。

管理密钥仅由 Supabase Edge Runtime 提供，网页、仓库和 GitHub Secrets 均不需要保存它。网站只包含项目 URL 和公开 publishable key。同步失败会停止发布，保留现有网页。

进入 8.x 后，数据库策略和前端自动隐藏 7.x 推荐；历史记录留在数据库以便维护者查看，不删除。旧版本页面会被拒绝投稿，提示刷新。

## 权限与验证

- rune_catalog、rune_recommendations 均启用 RLS。匿名和普通账号仅可读取当前大版本待审核及已通过记录，无表写入、删除或审批权限。
- 投稿函数只接受标题、描述、符文 ID、预期版本。数据库决定 pending 状态、发布时间和实际版本。
- 特权实现放在非 API 暴露的 rune_private；public 函数使用 SECURITY INVOKER。sync_rune_catalog 只允许 service_role。
- 002_verify_permissions.sql 可在 SQL Editor 运行：验证匿名/普通账号不能越权、无效符文与过期版本被拒绝、移除记录与旧大版本不可见。测试事务最后回滚。
- 首次建表脚本 001 已在项目执行，不要再次执行。之后结构变更应新增迁移并运行安全/性能检查。

## 运维说明

匿名投稿尚未加入验证码或按 IP 限流；如出现垃圾投稿可在控制台将其设为 rejected。待审核内容公开，勿填写隐私信息。文本用 textContent 渲染，不解释 HTML。

源代码：supabase/functions/sync-rune-catalog/index.js。该函数的 Supabase JWT 网关关闭，是因为调用者使用 GitHub 发行的 JWT；函数内部严格验证 GitHub JWT，不能仅关闭验证后直接部署无鉴权函数。

参考：[Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)、[GitHub OIDC](https://docs.github.com/en/actions/reference/security/oidc)。

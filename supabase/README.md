# 共享投稿配置与独立审批

玩家页面不含管理员登录、审批按钮或管理密钥。公开读取当前大版本的 pending / approved 投稿；rejected 不向玩家提供。投稿只能调用专用函数，版本、时间和 pending 状态由数据库写入。匿名和普通登录用户均无修改、删除或直接插入表的权限。

## 首次配置

1. 在 Supabase 控制台创建组织和项目。SQL Editor 执行 `001_recommendations.sql`，仅执行一次。
2. 将项目 URL 和 publishable key（或旧版 anon key）填入仓库 `recommendation-config.js`。**禁止填入 secret / service_role key**。
3. GitHub 仓库 Settings → Secrets and variables → Actions：创建变量 `SUPABASE_URL` 和密钥 `SUPABASE_SERVICE_ROLE_KEY`。后者只保存在 Actions Secrets，绝不提交到仓库或发到聊天。
4. 提交后运行发布工作流；它会调用 `sync_rune_catalog`，同步当前网站版本和允许的符文 ID。同步失败会停止部署，避免网页与服务端版本不一致。数据库未配置时网页暂停投稿，保留图鉴访问。
5. 用公开 key 验证：可以读取当前大版本的待审核/已通过记录，不能直接 INSERT、UPDATE、DELETE，不能调用 `sync_rune_catalog`；经投稿函数写入的状态始终是 pending，旧网页版本不能提交。

## 维护者审批

进入 Supabase Dashboard → 项目 → Table Editor → rune_recommendations，将筛选条件设为 `status = pending`。核对标题、符文卡与描述，将 status 改为 `approved` 即通过，改为 `rejected` 即移除。可恢复为 pending。reviewed_at 自动记录最后一次状态变更时间。玩家点击“刷新推荐”或重新打开网页即可看到结果。

仅向实际维护者授予项目控制台权限。网页没有登录入口；知道数据库地址和公开 key 也无法审批。拒绝投稿保留在库中，方便恢复，不需要永久删除。

## 大版本更新

发布工作流在版本公告更新后同步 catalog。进入 8.x 后，数据库读取策略自动隐藏 7.x 投稿，前端也只显示当前大版本。历史数据仍保留在数据库，不会删除。

## 运维说明

匿名投稿目前不包含验证码或按 IP 限流，公开开放前需评估垃圾投稿量；不能把浏览器按钮限制视为防刷措施。待审核描述会公开展示，请维护者及时处理不当内容。标题和说明用 textContent 渲染，不解释 HTML。

更改数据库结构时应新增迁移文件，不要再次运行首次建表文件。本仓库测试覆盖接口请求、状态/版本筛选和无管理入口；连接后仍需执行真实数据库权限验证。

参考：[Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)、[数据库函数权限](https://supabase.com/docs/guides/database/functions)。

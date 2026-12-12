# 符文大乱斗图鉴 · GitHub Pages 上传包

本目录可作为GitHub仓库根目录。数据已核对至国服7.3h，含204张卡片、36个已填写解释和122条7.x记录。

## 首次发布

1. 创建GitHub公开仓库，主分支使用main。
2. 将upload文件夹里面的全部内容上传到仓库根目录，不要再套一层upload。务必包含 .github/workflows/pages.yml、.gitignore 和 .nojekyll。
3. 建议用GitHub Desktop添加此文件夹并发布仓库，能完整上传子目录和图片。GitHub网页上传时需分批上传全部文件；不要只上传ZIP文件。
4. 进入 Settings → Pages → Build and deployment → Source，选择 GitHub Actions。
5. 进入Actions，选择 Update official announcements and publish Pages，点击Run workflow。第一次可取消sync_announcements，直接发布现有数据。
6. 工作流成功后，网站地址会出现在Settings → Pages和部署记录中。项目地址通常为 https://你的用户名.github.io/仓库名/ 。
7. 若Actions被禁用，先按提示启用。若出现写入仓库权限错误，检查仓库Actions权限、组织策略及main分支保护是否允许工作流提交数据。

无需个人令牌、付费API密钥或自购服务器。工作流使用仓库自带GITHUB_TOKEN。

## 自动更新

- 默认每天北京时间13:23查询国服正式服公告，并重新发布。
- GitHub调度可能延迟；无需本地电脑开机。
- 可随时在Actions中手动Run workflow，并勾选sync_announcements。
- 推送到main会重新构建和发布；不会额外查询官网。
- 官网接口或网络失败时，保留已有数据发布，在Actions中显示警告。
- 无法匹配的系列、缺少完整效果等改动保存在update-report.json中，需核对后补全，不编造数值。
- 7.x只展示7.x记录；数据升为8.x后只展示8.x。旧记录留在仓库update-history.json中。
- 公开仓库长期不活动时，GitHub可能暂停定时工作流，可在Actions中重新启用。

## 本地维护

需要Python 3.10或以上；云端自动安装Python 3.12。本地支持系统Python或Codex附带Python。

- 更新游戏公告.cmd：查询官网。追加 --dry-run 可联网预演。
- 更新词条.cmd：导入词条补充.xlsx中的解释、备注。
- 重建网页数据.cmd：修改JSON后重建。
- python tools/validate_site.py：检查图片、链接、版本和数据。
- python tools/prepare_site.py：生成仅包含浏览器文件的_site。
- 本地修改后需提交并推送到GitHub，线上才会更新。收藏保存在各浏览器中。

## 文件说明

- index.html、CSS、JS：网页。
- assets/：图标与效果裁图；三个已修正图标为139、149、150。
- screenshots/：204张压缩后的完整截图，供网页核对。
- data.json：符文文本与精确颜色片段。
- glossary.json、词条补充.xlsx：已填写解释。
- site-meta.json：数据版本和核对时间。
- update-history.json、update-ledger.json、update-config.json：公告档案、去重、基线及系列配置。
- update_official.py、build.py、导入词条.py：维护脚本，仅需Python标准库。
- .github/workflows/pages.yml：定时查询与发布。
- tools/、tests/：发布打包与回归检查。

发布流程只把浏览器必需文件复制到_site；维护脚本、完整历史JSON、缓存和备份不进入网站产物。公开仓库中的源代码和数据仍可被查看。

不含本机OCR临时文件、识别工具、node_modules、账户凭据或旧备份。原始JPEG仍保留在上级本地目录；本包使用WebP，原图链接均为可跨平台的相对路径。

## 官方参考

- 发布来源：https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
- 自定义工作流：https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- 定时事件：https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule

目前只准备了文件，尚未创建仓库、上传或实际发布。首次云端运行需在GitHub上验证。

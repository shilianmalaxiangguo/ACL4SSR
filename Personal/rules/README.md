# 个人规则快照

Mihomo 从本仓库 `master` 上的五个固定地址读取 `classical` 文本。上游改名或停更时，维护者只需在 [同步脚本](../sync_rules.py) 更换并检查来源，客户端地址可以沿用。其余规则集由 [个人模板](../acl4-full-personal__v3.yaml) 直接引用。

## 来源和许可

各清单独立保留原许可。文件头列出原始下载地址，清单本身为可编辑的规则源码。自 2027-01-01 起，本目录对上游文本进行格式校验、域名小写化、注释替换、排序和去重。后续修改日期和内容见各文件的 Git 历史。

| 产物 | 原始数据及加工 | 授权和署名 |
| --- | --- | --- |
| [AI_Rules.list](AI_Rules.list) | [elianokk/ruleset · AI Intl](https://github.com/elianokk/ruleset/blob/main/Loon/AI%20Intl.lsr) 合并下列三个专项列表，排除 `apple-relay.cloudflare.com` 和 `apple-relay.fastly-edge.com`，交由通用规则匹配 | elianokk 原创整理及本汇总沿用 [GPL-3.0-only](licenses/GPL-3.0.txt)。[上游 NOTICE](https://github.com/elianokk/ruleset/blob/main/NOTICE.md) 中第三方数据各按原许可，包括 [V2Fly](https://github.com/v2fly/domain-list-community) 的 [MIT 署名](licenses/V2Fly-MIT.txt) |
| AI 汇总的补充项 | VPSDance/ai-proxy-rules 的 [Factory](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/loon/factory.list)、[Kiro](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/loon/kiro.list)、[Together AI](https://github.com/VPSDance/ai-proxy-rules/blob/main/rules/loon/together-ai.list) | © 2026 VPSDance，[MIT](licenses/VPSDance-MIT.txt) |
| [Twitter.list](Twitter.list) 和 [Claude.list](Claude.list) | blackmatrix7/ios_rule_script 的 [Twitter](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Clash/Twitter/Twitter.list) 和 [Claude](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Clash/Claude/Claude.list) 各自独立整理 | blackmatrix7，[GPL v2](licenses/GPL-2.0.txt) |
| [AI.list](AI.list) 和 [OpenAi.list](OpenAi.list) | ACL4SSR 的 [AI](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/AI.list) 和 [OpenAi](https://github.com/ACL4SSR/ACL4SSR/blob/master/Clash/Ruleset/OpenAi.list) 各自独立整理 | ACL4SSR，[CC BY-SA 4.0](../../LICENCE) |

## 同步和失败处理

[同步个人 AI 和 Twitter 规则](../../.github/workflows/sync-personal-rules.yml) 在本 fork 默认分支 `master` 上运行。计划时间为每天 UTC 04:37 和 12:37（北京时间 12:37 和 20:37）。两次都独立检查，第一轮延迟、漏跑或失败不影响第二轮。也可在 [Actions](https://github.com/shilianmalaxiangguo/ACL4SSR/actions/workflows/sync-personal-rules.yml) 选择 `master` 并点击 **Run workflow**。工作流只向该任务授权 `contents: write`，使用临时 `GITHUB_TOKEN`，不需要个人令牌或面板权限。

1. 检查 INI 构建出的模板与仓库版本一致。逐份下载八个上游，拒绝跳转、异常状态、截断、二进制、超过 512 KiB 或不符合预期的内容。短暂网络错误最多尝试三次。
2. 逐个来源检查格式、最低去重条数、关键域名及匹配类型。限制关键词、共享域名和 IP 范围。已发布快照中新增 IP 段、删除超出原条数的 1/5（至少容许 1 条）或新增超出 1/3（至少容许 3 条）时，暂停整批发布。
3. 同步时先校验原始来源，再按 [AI_REPLACEMENTS](../sync_rules.py) 收窄已知的宽泛规则。自 2027-01-02 起，AI 快照去掉 `claude`、`anthropic`、`antigravity`、`openai` 的任意子串匹配，Azure OpenAI 保留 `openai.azure.com` 后缀。`stripe.com` 和 `sentry.io` 的整站规则换成 [OpenAI 网络要求](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)列出的 `js.stripe.com`、`o207216.ingest.sentry.io`、`o33249.ingest.sentry.io`。访问同一主机的其他应用也会走 AI 组。Twitter 的既有关键词不变。过滤后再检查最低条数，未审核的新关键词仍拒绝发布。
4. 用候选清单检查核心域名、常用 AI 服务、Twitter 和其他服务的分流。工作流只做静态匹配回归，完整内核验证另行运行。任何步骤失败均不推送。内容无变化时跳过提交，有变化时仅提交五份清单中发生变化的文件。推送发生冲突时不强推。

失败时，Actions 摘要会标出失败阶段并链接到运行日志。GitHub 将[定时任务通知](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)发给最后修改计划表达式的用户，送达渠道取决于[个人通知设置](https://github.com/settings/notifications)中的 Actions 选项。每天北京时间 07:17 的[只读巡检](../../.github/workflows/check-rule-schedules.yml)还会检查两条任务在过去 30 小时内各有成功的 `schedule` 记录，手动运行无法掩盖漏跑。短暂故障可等待下一轮检查，或在 `master` 上重新运行。若原地址已失效，核对替代来源、授权及回归结果后修改 `SOURCES`。如遇大规模合法变动，可在独立目录生成一份待审结果，比较规则差异并检查新 IP 段，确认后再更新基线。不要直接清空已发布的清单。

在仓库根目录使用 Python 3.12，模板测试需要 PyYAML。`--check` 只报告变化，不写文件。

```sh
python -I -B Personal/sync_rules.py --check
python -I -B Personal/sync_rules.py
python -I -B -m unittest discover -s Personal -p 'test_*.py' -v
```

仅在需要独立复核大幅变动时，将脚本复制到新建的空目录中运行。脚本会在副本旁创建独立的 `rules` 目录，保留下载格式及关键域名校验。此时没有历史快照可供增删幅度对比，需人工检查差异。

若已发布版本异常，先暂停本工作流，恢复上个已验证提交中的受影响清单，修复对应来源并补充回归测试后再启用。客户端可手动刷新规则集，或等到下个更新周期。GitHub 对连续 60 天无仓库活动的公开仓库可能[停用计划任务](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)，可在 Actions 页面重新启用。

# ACL4SSR Full NoAuto 个人扩展

以 [ACL4SSR_Online_Full_NoAuto.ini](../Clash/config/ACL4SSR_Online_Full_NoAuto.ini) 为底稿，保留原有服务分类，增加刷帖、独立 Steam、TikTok、谷歌服务、Github、Twitter 与 AI 分流。日常使用 [妙妙屋 X / Mihomo YAML 模板](acl4-full-personal__v3.yaml)。ACL4SSR 原作及派生配置遵循 [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh)，五份第三方规则快照的[来源和许可](rules/README.md)单独列出。

本 fork 的初始基线为 `f7c4233`，图标扩展提交为 `0450624`。2026-10-13 同步上游 `802e3ab` 并接入 Twitter 和 Claude，2026-10-20 加入 AI 汇总并将 Github 默认出口改为美国，2026-10-28 将刷帖改为回落组。2027-01-01 替换三个已失效的规则链接，保留原有策略组及其默认选项。

## 使用哪个文件

| 文件 | 作用 |
| --- | --- |
| [ACL4SSR_Online_Full_Personal_NoAuto.ini](ACL4SSR_Online_Full_Personal_NoAuto.ini) | 分组、默认选项、规则顺序的维护源；属于 subconverter 外部配置语法 |
| [mihomo-base.yaml](mihomo-base.yaml) | Windows Fake-IP/DNS 基础配置 |
| [group-ui.yaml](group-ui.yaml) | 妙妙屋/Mihomo 代理组图标元数据；用 Emoji，避免远程图片依赖 |
| [acl4-full-personal__v3.yaml](acl4-full-personal__v3.yaml) | 生成的妙妙屋 X / Mihomo YAML 模板，节点由面板注入 |
| [acl4-full-personal.candidate.lcf](acl4-full-personal.candidate.lcf) | Loon 候选模板；尚未完成当前 X 后端和设备验证 |
| [build.py](build.py) | 从同一 INI 生成 YAML 与 Loon 候选，避免手动维护两套策略 |

所有文件均不含节点凭据。YAML 的 `proxies: null`、Loon 的空 `[Proxy]` 是待注入位置，不能直接当成带节点的订阅使用。不要把 INI 当成 YAML 上传。生成器只支持本目录使用的 `select`/`fallback`、单个节点筛选表达式、HTTPS 文本规则和明确列出的内联规则，并不等于通用 subconverter。`group-ui.yaml` 中的 `icon` 会被写入 YAML 的 `proxy-groups[].icon`；它不是 Surge 的 `icon-url`，也不是妙妙屋网站 Logo。

## 分组与默认值

Mihomo 模板有 30 个组（29 个手动选择组和 1 个刷帖回落组）、39 个远程规则源和 194 条匹配规则。Loon 候选模板额外引用一份中国 IP 列表。

- 香港、美国、日本：沿用上游已有地区组，调整名称匹配；仅保留现有三地。
- 节点选择：默认香港。
- 刷帖：回落组，成员顺序为香港 → 美国 → 日本 → 节点选择，按顺序取第一个健康检查通过的组；检测地址 `https://www.gstatic.com/generate_204`，每 120 秒检查一次，`lazy: false`、`timeout: 3000`、`max-failed-times: 2`。匹配 NodeSeek、V2EX、Linux.do 及子域名。“节点选择”作为最后一个回落出口，可通过其中的“手动切换”选择其他地区；它仍默认香港，未调整时可能与前面的香港出口重复。
- **AI 服务**默认美国，日本可选。模板内置 Claude 的模型 API、登录、OAuth、下载、MCP 和浏览器验证域名，也覆盖 OpenAI、Gemini、Copilot、Grok、Cursor、Windsurf、OpenRouter 和 Factory 等的核心入口。ChatGPT 的 Azure 异步连接使用单独的 `DOMAIN-REGEX`。其余域名由 [AI_Rules](rules/AI_Rules.list)、[Claude](rules/Claude.list)、[AI](rules/AI.list) 和 [OpenAi](rules/OpenAi.list) 补充。
- **共享验证服务**按目标主机分流。其他网站访问 `hcaptcha.com` 及其子域名、`challenges.cloudflare.com` 时也走 AI 组。域名规则只控制进入该 Mihomo 实例且能识别目标的连接。使用本地模型网关时，还需核对网关上游的实际出口。
- **共用域名**在 AI 汇总之前匹配。Google 搜索、Play、地图和字体等仍走谷歌服务，苹果的中继及定位域名跟随苹果服务，`qwen.ai` 和 `hunyuan.tencent.com` 等保留直连，三条 DoubleClick 主机仍由应用净化处理。国际 AI 端点（如 `dashscope-intl.aliyuncs.com`）由 AI 汇总匹配。
- **Twitter** 默认美国，日本、香港、节点选择可选。[Twitter.list](rules/Twitter.list) 保留原来的 6 个 IP 段、`twitter` 关键词及 26 条域名后缀。AI 汇总排在 Twitter、微软、谷歌和 Github 的通用列表前，`grok.x.com` 走 AI，`x.com` 走 Twitter。
- **币安国际站**的登录、网页、App、API 和静态资源使用 23 条内联域名后缀，直接指定 `🇯🇵 日本节点`。切换普通代理不会改变匹配结果，切换日本组内的节点会改变出口。使用前确认套餐有日本节点。币安美国站、其他交易所及第三方登录和共享验证服务沿用原策略。域名后缀匹配无法区分同一主机上的登录、行情和交易页面。
- TikTok：默认日本，美国和香港可选；分流不等于地区解锁。
- 游戏平台、独立 Steam：默认 DIRECT，香港等可选。SteamCN 仍优先全球直连；该上游列表包含 steamcontent.com、steamusercontent.com 等较宽的后缀，并非精确的中国 CDN 地理识别。
- **油管**默认美国，可选节点选择、香港、日本等。ACL4SSR 的 `YouTube.list` 排在谷歌通用列表之前，覆盖 `googlevideo.com`、`ytimg.com`、`youtu.be` 和 `youtubei.googleapis.com` 等。
- 奈飞、国外媒体、电报、谷歌服务：默认跟随节点选择。
- Github：默认美国，节点选择、香港、日本、DIRECT 可选；Github 与 GitLab 共用该组和两条 blackmatrix7 规则源，两者默认都走美国，不再跟随节点选择。
- 哔哩哔哩、国内媒体、苹果、微软、Bing、OneDrive、谷歌 FCM、网易音乐：默认直连。
- 广告拦截、应用净化：默认 REJECT，可手动切换 DIRECT。
- 全球直连和漏网之鱼：保留原版选择组。

上游的台湾、新加坡、韩国及按名字猜测的“奈飞节点”筛选组未生成，避免当前三条自建节点产生空组；巴哈姆特服务组仍保留，默认跟随节点选择，但当前没有台湾出口，不保证地区内容可用。地区默认值为新配置的第一选项；客户端保存过同名组选择时可能恢复旧选项，更新订阅后需检查 `🐱 Github` 和 `🤖 AI 服务` 是否选中 `🇺🇸 美国节点`。

回落组不等于即时切换：Mihomo 只在健康检查判定失败、或连续拨号失败达到 `max-failed-times` 后才会换下一个成员，`interval: 120` 意味着最坏情况要等一个检查周期；`lazy: false` 让它闲置时也保持检查。回落组的优先级就是成员顺序，配置里没有“默认成员”字段，面板/API 仍可临时钉住某个成员。妙妙屋是否会原样保留 `type: fallback` 以及 `url`/`interval`/`lazy`/`timeout`/`max-failed-times` 字段，需要实际预览确认。检测地址默认用 Mihomo 自带的 `generate_204`，因为 Mihomo 健康检查发的是 HTTP `HEAD`，本机无法验证论坛站点对 `HEAD` 的响应；想改成按站点可达性判定，把 INI 刷帖行末尾的地址换成 `https://www.nodeseek.com/` 即可。

## 日常维护

**个人规则**由 [GitHub Actions](../.github/workflows/sync-personal-rules.yml) 每天北京时间 12:37 和 20:37 各检查一次，也支持手动运行。八个上游汇成 [五份快照](rules/README.md)。只有内容变化且所有检查通过才推送，发生 404、异常增删或分流回归时保留上一版。其余 34 个 Mihomo 规则集继续直接引用各自的公开地址。

**模板只需在迁移或结构调整时更新**。先将工作流、快照和新版 YAML 一起发布到 `master`，确认五个 Raw 地址均可下载并与仓库内容一致，再备份并更新妙妙屋里保存的模板，预览订阅并刷新客户端。日后仅快照内容变化，无需重复导入模板。Mihomo 通过“节点选择”每 24 小时检查一次规则集，生效时间取决于客户端下次成功刷新。下载规则使用的代理与实际访问 AI 的策略组分开设置。

**分组、默认选项和优先级**由个人 INI 维护。增加论坛时可使用以下格式。

```ini
ruleset=📰 刷帖,[]DOMAIN-SUFFIX,example.org
```

将它放在现有三条刷帖规则旁。调整默认出口时，把对应 `custom_proxy_group` 的目标选项放到第一位；回落组则调整成员顺序，并在行末追加检测地址与检查间隔。Windows DNS 则编辑 `mihomo-base.yaml`。

构建和回归测试使用 Python 3.12。在仓库根目录运行以下命令。

```text
python -m pip install PyYAML==6.0.5
python -I -B Personal/build.py
python -I -B -m unittest discover -s Personal -p "test_*.py" -v
```

**本 fork 的 [通用 GFWList 任务](../.github/workflows/update.yml)** 每天北京时间 08:23 和 18:23 检查。任务先验证 AutoProxy 数据、核心域名和增删量，合并本地 UnBan 例外，再用锁定版本和 SHA-256 的 Mihomo 转换 MRS。每个目标只转换一次，同名时依次优先选用 `Clash/Ruleset` 的文本、`Clash/Providers/Ruleset` 和 `Clash/Providers` 的 YAML。发布前反读 GFWList 和 UnBan 的域名 MRS。历史规则中标签内的局部通配符无法用域名 MRS 表示，原始文本保留，新增这类规则或上游 IP 需要人工复核。升级 Mihomo 时同时核对官方资产摘要及反读结果。该任务不改个人模板与 `Clash/ProxyGFWlist.list`，模板中的两份 GFWList 仍来自官方仓库。

**运行与告警**。两个同步任务共用发布队列，轮到各自执行时取最新 `master`。没有变化就跳过提交。若前一次漏跑，下一次独立下载并校验。失败时在 [Actions](https://github.com/shilianmalaxiangguo/ACL4SSR/actions) 查看失败阶段和日志。每天北京时间 07:17 的[只读巡检](../.github/workflows/check-rule-schedules.yml) 逐项检查最近 30 小时的成功定时记录，手动运行不计入。查询失败或缺少成功记录都会报错。GitHub 可能延迟或漏发定时事件，也可能在公开仓库 60 天没有活动后暂停计划任务。巡检本身也依赖 GitHub 调度，全部停用时需在 Actions 中重新启用。

2027-01-01 检查时，`elianokk/Shunt_Rules` 的 AI、Twitter、Claude 三个旧地址均返回 HTTP 404。新链接保留 `AI_Rules`、`Twitter`、`Claude` 三个规则集标识。原作者新仓库的 `AI.lsr` 用于国内 AI，国际 AI 使用 `AI%20Intl.lsr`。两端都使用纯文本规则，Mihomo 按 `classical` 和 `text` 读取，Loon 按 `[Remote Rule]` 读取。

官方的 [通用列表](https://raw.githubusercontent.com/ACL4SSR/ACL4SSR/master/Clash/ProxyGFWlist.list) 和 [自动生成列表](https://raw.githubusercontent.com/ACL4SSR/ACL4SSR/master/Clash/Ruleset/ProxyGFWlist.list) 文件同名，内容不同。`ProxyGFWlist` 保留在原位置。`ProxyGFWlistAuto` 在 `ChinaDomain`、`ChinaCompanyIp` 和 `Download` 之后补充匹配，两份列表的缓存路径和 Loon 标签独立。这样可以跟进官方自动更新，同时保留 `c.mi.com`、`shortconn.im.qcloud.com` 等的直连优先级。

2026-11-27 曾将 `Keviin560/Shunt_Rules` 的三条规则链接更新为 `elianokk/Shunt_Rules`。两组旧链接均已停用。

2026-11-12 更新：为 `📰 刷帖` 补上“节点选择”作为第四个回落成员，保留前三项顺序和现有 AI 规则源；Loon 候选模板显式设置 `proxy-test-url = https://cp.cloudflare.com/generate_204`，全局测速超时仍为 5 秒。`mihomo-base.yaml`、`group-ui.yaml`、`proxies: null` 均保持原样。

新增规则时可用 `[]DOMAIN,example.org` 精确匹配主机，用 `[]DOMAIN-SUFFIX,example.org` 同时匹配子域名。`[]DOMAIN-REGEX,` 后的表达式需要限定匹配范围。生成器按远程文件名生成规则集标识，文件重名或需要保留原标识时，核对 `build.py` 中的 `PROVIDER_ALIASES`。

本目录发布在自己的 fork，可使用以下入口：

- [妙妙屋 YAML 的 Raw 地址](https://raw.githubusercontent.com/shilianmalaxiangguo/ACL4SSR/master/Personal/acl4-full-personal__v3.yaml)
- [个人 INI 的 Raw 地址](https://raw.githubusercontent.com/shilianmalaxiangguo/ACL4SSR/master/Personal/ACL4SSR_Online_Full_Personal_NoAuto.ini)，供支持该语法的转换器使用。

妙妙屋选择“使用模板”，导入生成的 YAML，选择港美日节点后预览生成结果。每次模板结构变化后需重新导入/保存。妙妙屋的“分类勾选”与“使用模板”是独立生成模式，模板已自带完整分类；首次使用先生成测试订阅，检查客户端是否恢复了旧的同名组选择。

2026-09-08 实测：新建模板选择 **Clash → 链接**，填写上方 YAML Raw 地址；文件已经是 V3 且自带 Fake-IP DNS，无需再执行 V2 转换。`📰 刷帖` 是策略组，三条 `DOMAIN-SUFFIX` 是把论坛流量送到该组的规则。GitHub 的 Sync fork、面板模板重新导入、客户端每 24 小时更新远程规则集，是三个独立动作。

如果新版模板在妙妙屋预览或订阅验证中出现问题，恢复迁移前备份的模板并重新生成订阅。只回退 GitHub 中的 YAML 不会改变面板已保存的内容。

历史记录（2026-09-08）：MMWX 0.5.3 会把显式 `DIRECT` 也按 `filter` 过滤；生成器已将明确列出的 DIRECT/REJECT 加入筛选表达式，保留网易音乐默认直连。港美两节点的实际套餐订阅通过 Mihomo 1.19.30 校验及两地 HTTPS 出口测试，刷帖、AI、GitHub、网易音乐分流通过；日本空组被面板移除，TikTok 此时首选美国。独立测试启用了本地 Fake-IP DNS、关闭 TUN；不代表系统级 DNS 无泄漏、流媒体地区解锁或手机客户端已验收。

## Loon 边界

Loon 使用独立 DNS 配置和文本远程规则。候选模板将 ACL4SSR `ChinaIp.list` 放在远程列表末尾，Mihomo 的最后一条中国 IP 规则使用 GEOIP。两端共用 AI、Twitter 和 Claude 等规则源。Loon 的本地规则和远程规则优先级、`DOMAIN-REGEX`、刷帖 `fallback` 参数、NameRegexFilter、节点注入及 REALITY/Vision 连接仍需在设备上验证。若客户端只显示 `Available`，或 AI 规则直接指向 `US`，请核对是否加载了另一份精简配置。

## AI 分流验证（2027-01-02）

相较 `3a8f01a`，内置 61 条 AI 规则，保留其余规则的顺序、分组、DNS、缓存地址和币安日本分流。更新客户端订阅才能取得新增的内联规则。另有两份自动快照[收窄了关键词及支付和错误上报域名](rules/README.md)，可随客户端规则刷新单独生效。

- 依据 [Claude Code](https://code.claude.com/docs/en/network-config#network-access-requirements)、[Claude Desktop](https://code.claude.com/docs/en/desktop#network-access-requirements) 和 [OpenAI](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) 的网络要求，补充实时预览、MCP 组件、语音和静态资源。共享的 GitHub、npm、Google 存储沿用原分流。共享的验证主机、Auth0、Intercom 仍可能被不同应用使用。
- 参照 [Cursor](https://docs.grok.com/build/agents-window/enterprise/network-configuration)、[Copilot](https://docs.github.com/en/copilot/reference/copilot-allowlist-reference) 与 [Kiro](https://kiro.dev/docs/privacy-and-security/firewalls/) 的网络清单，区分专用登录、文件、代码匹配和实时连接。S3 和 Azure Blob 只加入指定主机。
- [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/endpoints.html)、[Claude Platform on AWS](https://code.claude.com/docs/en/claude-platform-on-aws)、[Vertex AI](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/locations)、[Azure OpenAI](https://learn.microsoft.com/en-us/azure/foundry-classic/openai/how-to/switching-endpoints) 和 [Microsoft Foundry](https://code.claude.com/docs/en/microsoft-foundry) 使用专用后缀、主机或限定格式的区域域名。自定义网关实际访问的主机可能不同。
- 使用真实规则快照和回环模拟节点做对照。原版 101 个 AI 测试地址中 14 个未命中 AI 组，38 个对照中 11 个被误分。新版两类均全部通过。样本包含用于测试域名边界的模拟主机。
- Mihomo 1.19.29、1.19.36 分别通过 310 项正常匹配检查。模拟 39 个规则源全部返回 404 且无缓存时，美国、日本两次选择各通过 185 项检查，包含 111 个 AI 测试地址。测试只核对规则与策略组，未登录账号或测量真实节点出口。

## 历史验证（2027-01-01）

- 币安规则基于 `8ea2db1` 增补。原有规则顺序、策略组、DNS 和 39 个远程规则集均未改变。Mihomo 隔离实例通过 198 项检查，其中 36 项检查币安相关域名。切换普通代理和组内日本节点后，13 个币安主机在两次检查中均跟随日本组。模拟所有远程规则无缓存且返回 404 时，币安的 36 项仍命中日本组。未登录真实账户。

### 同日较早的 AI 规则更新

- 对照个人仓库 `a3a4786`，30 个策略组、组内顺序、健康检查参数及 DNS 配置保持一致，节点注入位置为空。两次构建的 YAML 和 Loon 候选文件逐字节一致，组引用无循环，缓存路径和 Loon 标签各自唯一。
- 八个上游及其余 34 个 Mihomo 规则地址、额外的 `ChinaIp.list` 均成功下载。五份个人规则使用本地候选快照测试，有效规则数为 AI_Rules 426、Twitter 33、Claude 3、AI 55、OpenAi 17。Mihomo 1.19.29 配置校验通过，隔离实例加载全部 39 个规则集。
- 162 项分流检查全部通过，覆盖 26 个实际被规则引用的策略组和 32 个 AI 请求。`grok.x.com`、Copilot、Gemini 和 ChatGPT 异步连接走 AI，`x.com` 和 Twitter IP 段走 Twitter，Google 搜索走谷歌服务，YouTube 走油管。`c.mi.com` 保留直连，`anntw.com` 命中自动更新列表。
- 在四个 AI 地址均返回 404 且没有缓存时，12 个 Claude 相关主机仍命中 AI，Google 搜索、GitHub API、Google Storage 和本地回环四个对照项保持原分流。工作流的离线测试还覆盖上游失效、异常增删、重复运行、五个固定地址与共享域名。
- 所有 39 个规则集均无缓存且返回 404 时，使用本机已有地理数据库启动。分别选择美国和日本，每轮 24 项全部通过。22 个 AI 请求跟随手选组，Google 搜索和 V2EX 仍按各自的内联规则分流。仅由远程列表覆盖的站点仍依赖成功下载或旧缓存。
- 既有 `ChinaMedia`、`ProxyMedia` 和 `Download` 列表分别有 1、1、7 条 `URL-REGEX` 被 Mihomo 跳过。本次新增的 `DOMAIN-REGEX` 已实际命中。
- 测试使用当次下载的规则缓存、回环地址上的模拟出口，并关闭测试实例的 TUN 和 DNS。结果只验证匹配与分组选择，未测试真实节点连通、地区解锁、妙妙屋渲染或 Loon 真机。

## 历史验证（2026-11-12）

- 重新构建后仍为 30 个分组、38 个远程规则源、43 条规则；两份生成文件重复构建字节一致，组引用无循环，Mihomo 1.19.29 配置检查通过。
- 38 个实时规则源全部下载并加载，Shunt_Rules `AI_Rules.lsr` 本次为 214 条。23 项运行时分流检查通过，覆盖三类论坛、ChatGPT/Claude/Gemini/Copilot/Grok/Cursor/Windsurf/Hugging Face/OpenRouter 等 AI 服务，以及 Twitter、YouTube、Google、Github 和漏网规则的回归项；AI 的 `DOMAIN-REGEX` 规则也验证命中 `🤖 AI 服务`。
- 隔离实例可将刷帖钉住“节点选择”，再经“手动切换”选到港美日之外的占位节点；解除钉住后恢复回落模式。验证使用本机占位 SOCKS5 出站并关闭 TUN/DNS，证明组引用、选择和规则匹配正确，不代表真实节点连接、自动故障切换时延或 Loon 设备验收。
- 既有 ACL4SSR 列表仍有 Mihomo 不支持的 `URL-REGEX` 行被跳过；本轮没有增加此类规则，AI_Rules 的 `DOMAIN-REGEX` 正常加载。

## 历史验证（2026-09-07）

- 原版 31 个 HTTP 规则源全部保留，扩展后 35 个；服务组完整保留，现有三条节点各自唯一命中一个地区组。
- 注入实际节点的完整 YAML 通过 Mihomo 1.19.30 内核校验，35 个规则集加载成功。
- 香港、日本 HTTPS 出口正常；12 个实际连接分别命中刷帖、油管、谷歌、Github、Steam、游戏平台、哔哩哔哩、TikTok 及 SteamCN 例外的预期策略。
- 美国节点在本轮探测时发生 443 连接拒绝及超时，AI 美国出口的 6 项连接检查明确跳过；默认美国和 AI 优先级已通过结构检查。整体连接验证为部分完成，不宣称美国或 AI 已通过。
- 上游若干列表仍包含旧 `URL-REGEX` 行，Mihomo 不支持并跳过，其他有效规则正常加载；不能把保留源 URL 理解为所有原始行均生效。没有引入 MITM。
- 测试使用独立实例，绑定物理网卡并关闭测试实例 TUN/DNS；不代表日常 TUN DNS、流媒体/AI 地区解锁、速度或妙妙屋实际渲染已经验收。

## 历史验证（2026-10-13）

- 同步上游后 fork 与上游差距为 0（`upstream/master...origin/master` 计数 `0 4`），上游 `802e3ab` 已在 fork 历史中；个人改动仍只落在 `Personal/`。
- 生成结果为 30 个分组、37 个规则源、42 条规则。Mihomo 缓存的 Twitter 规则集为 33 条（6 条 `IP-CIDR`、1 条 `DOMAIN-KEYWORD`、26 条 `DOMAIN-SUFFIX`），Claude 规则集为 3 条，注释行被跳过。
- Mihomo 1.19.29 独立实例的连接链：`twitter.com`、`x.com`、`api.twitter.com`、`abs.twimg.com`、`video.twimg.com`、`t.co`、`twitterstat.us` 命中 `RuleSet Twitter`，`192.133.76.5` 与 `209.237.192.5` 命中同一规则集的 `IP-CIDR`，出口链都是 `🇺🇸 美国 01 → 🇺🇸 美国节点 → 🐦 Twitter`；`claude.ai`、`api.anthropic.com`、`console.anthropic.com`、`cdn.usefathom.com` 命中 `RuleSet Claude`，出口链为 `🇺🇸 美国 01 → 🇺🇸 美国节点 → 🤖 AI 服务`。两个分组的默认选项均为 `🇺🇸 美国节点`。
- 对照项未受影响：`nodeseek.com` → 📰 刷帖（香港）、`www.google.com` → 🔍 谷歌服务、`github.com` → 🐱 Github、`www.baidu.com` → 🎯 全球直连（DIRECT）、未收录域名与 `1.1.1.1` → 🐟 漏网之鱼。
- 油管默认改为美国后复验：`www.youtube.com`、`music.youtube.com`、`youtu.be`、`i.ytimg.com`、`rr1---sn-abc.googlevideo.com`、`youtubei.googleapis.com` 全部命中 `RuleSet YouTube`，出口链为 `🇺🇸 美国 01 → 🇺🇸 美国节点 → 📹 油管视频`，分组默认值为 `🇺🇸 美国节点`；`www.google.com` 仍命中 🔍 谷歌服务（跟随节点选择）。
- 该轮测试注入的是本机占位 SOCKS5 节点而非真实套餐，规则集下载被临时改为 DIRECT；验证的是规则文本、规则顺序与策略组归属，不代表美国出口真实连通、延迟、流媒体/AI 地区解锁或妙妙屋渲染。面板需重新导入模板才会带上 `🐦 Twitter` 分组；`📹 油管视频` 只是默认值变化，同样要重新导入，且客户端保留过同名组旧选择时需手动切回 `🇺🇸 美国节点`。

## 远程服务器验证（既有结果，2026-10-20 记录）

- 以下为远程服务器的既有测试结果，不是本机测试，也不是 Loon 设备验收。测试在远程测试机上使用占位 SOCKS5 出站，只验证规则加载、匹配和策略归属。
- Mihomo 1.19.30 隔离测试通过；AI_Rules 当时成功加载 191 条（163 条 `DOMAIN-SUFFIX`、27 条 `DOMAIN`、1 条 `DOMAIN-REGEX`），29 项分流检查通过。
- 检查覆盖 GitHub/GitLab、ChatGPT、Claude、Gemini、Copilot、Grok、Cursor、Windsurf、Hugging Face、OpenRouter，以及 Twitter、Google、YouTube、刷帖的回归项；Google、刷帖等仍保持原策略，没有改成美国。
- 191 是当时的规则条数，上游列表后续可能增减，不是今后更新必须满足的固定值；配置继续引用远程 URL 自动更新，不复制或固定域名。
- 该结果不代表真实美国节点连通、AI 地区解锁、DNS 无泄漏或 Loon 设备通过。

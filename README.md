# suya-memory-manager

A read-only local memory auditor for Hermes Agent. Community project, MIT.
面向 Linux 的社区版记忆审计工具。保留原技能名称及入口。独立使用，无需安装其他专业技能。

## 适用范围

默认读取当前 HERMES_HOME（缺省 ~/.hermes）下的 memories/USER.md 与 memories/MEMORY.md。
可选读取 SOUL.md。不会读取专业档案、调用网络、写入记忆、创建定时任务或执行删除。
脚本只输出 JSON 元数据。使用智能体时，报告仍可能进入模型上下文或会话日志。敏感场景请直接在本地终端运行。

## 快速开始

### 交给智能体安装

可以把下面的提示词发给任何有权访问目标主机、执行终端命令和写入技能目录的智能体。
使用本地源码包时无需联网下载。只有聊天权限的智能体可以给出命令，但无法代为安装。

**先确认安装目标。** 本项目的安装脚本面向 Linux 上的 Hermes Agent。其他智能体可以代为执行。
如果要在另一个平台使用，请先核对该平台的技能格式、工具权限和数据目录。未确认兼容时，可以在源码目录单独运行 Python 工具。

```text
请帮我安装 suya-memory-manager。优先使用我提供的源码包，否则从以下仓库获取源码。
https://github.com/chenji1506/suya-memory-manager

确认目标主机、运行账户及智能体平台。目标不明确时先询问，不要默认安装到你自己的沙箱。
若目标是 Hermes，请确认实际 HERMES_HOME。若是其他平台，请按其官方机制评估兼容性，
不要运行面向 Hermes 的安装器或创建 .hermes。无法原生加载时说明限制并提供命令行用法。

在独立目录检查源码来源、版本、README.md、SKILL.md、install.sh 和依赖。
已有安装时先报告版本与本地改动，不要直接覆盖。首次安装到 Hermes 时按以下步骤操作。
1. 在仓库根目录预检，运行 python3 -B -m unittest discover -s tests -v。失败则停止。
2. 确认没有重复安装后执行 bash install.sh。
3. 进入目标主目录下的 skills/maintenance/suya-memory-manager，核对 SKILL.md 版本。
4. 在已安装目录运行 python3 -B scripts/audit.py --help。
不要修改记忆、私人规则或配置。安装验证无需读取真实记忆。
不要上传私人文件、修改其他技能或重启服务。报告实际路径、版本和测试结果。
区分脚本运行成功与平台已加载技能。无法验证的项目请标为未验证。
```

### 交给智能体升级

```text
请检查 suya-memory-manager 是否有适用的稳定更新。
优先使用我指定的版本或源码包，否则核对 https://github.com/chenji1506/suya-memory-manager 的发行记录。
确认来源、目标平台、实际安装位置和本地修改。已是目标版本时跳过。不要降级或直接覆盖定制内容。
若目标不是 Linux 上的 Hermes，只使用已验证的对应平台升级方式，跳过以下 Hermes 安装命令。
旧版定制脚本不会自动合并，存在本地改动时先给出差异摘要。
同名升级时，在新版源码目录执行 python3 -B -m unittest discover -s tests -v。
预检通过且没有未处理的定制冲突时，使用 bash install.sh --upgrade，记录旧版备份位置和恢复方法。
不要修改记忆、私人规则或配置。安装验证无需读取真实记忆。
在安装目录运行 python3 -B scripts/audit.py --help，检查版本并报告结果。
失败时保留备份，不删除个人数据。需要回滚时先核对是否有后续变更。
```

### 在其他智能体中试用命令行

将以下命令交给具备终端权限的智能体，在解压后的仓库根目录运行。此示例不读取私人档案，也不注册技能。

```bash
python3 -B scripts/audit.py --help
```

审计工具只识别本项目约定的文件布局。若要试审其他平台的记忆，请使用独立目录中的脱敏副本，显式指定 HERMES_HOME，加上 --no-config。

## 手动安装到 Hermes Agent

在解压后的仓库根目录执行。Linux、Bash、GNU coreutils、Python 3.10+。
可选 PyYAML 用于解析 config.yaml，完整测试需要安装。使用当前 Hermes 对应的 Python 环境。
缺少依赖时可在单独虚拟环境运行 pip install -r requirements.txt。

```bash
python3 -B -m unittest discover -s tests -v
python3 scripts/audit.py --with-soul
```

上述测试只使用临时数据。第二行读取当前环境的三份文件。仅检查记忆时省略 --with-soul。
用 --no-config 跳过整个配置文件的读取。可用 --memory-limit 2200 --user-limit 1375 显式传入正整数。
优先使用命令行、其次是 config.yaml 的 memory.memory_char_limit 和 memory.user_char_limit，最后采用参考值 2200 和 1375。
配置解析使用 safe_load，会在进程内读取整个配置，不输出原文。

首次安装执行 bash install.sh。已有同名技能时在暂停其他安装操作后执行 bash install.sh --upgrade。
目标为当前 Hermes 主目录的 skills/maintenance/suya-memory-manager。升级将整个旧技能移至 backups 下的唯一子目录，
保留终端显示的旧目录路径。旧版的自定义脚本不会自动合并。安装器不修改记忆、SOUL、依赖或服务。
检查其他分类下是否存在同名技能，避免重复安装。安装后在新会话要求检查三份文件，核对终端调用。

回滚时在同一 Bash 会话中执行以下命令，按提示粘贴升级打印的完整旧目录路径。当前版本也会保留。

```bash
(
set -eu
h=${HERMES_HOME:-"$HOME/.hermes"}
t="$h/skills/maintenance/suya-memory-manager"
read -r -p 'Previous version path: ' old
[[ "$old" == "$h"/backups/skill.*/suya-memory-manager && -f "$old/SKILL.md" && -d "$t" ]]
d=$(mktemp -d "$h/backups/rollback.XXXXXXXX")
mv -T "$t" "$d/current"
mv -T "$old" "$t" || { mv -T "$d/current" "$t"; exit 1; }
)
```

## 私有规则

在仓库外创建 $HERMES_HOME/memory-manager/rules.json，示例见 examples/rules.example.json。
每条规则指定 file（USER、MEMORY 或 SOUL）和 contains（忽略大小写的字面子串）。
该文件命中指定短语时提示人工复核。最多 64 条，每条至多 128 字符。只使用非敏感关键词。
加 --local-rules 显式加载。SOUL 规则还需要 --with-soul。规则编号从 1 开始，不返回关键词。

## 阅读报告

- ok 表示所选输入可读。退出码 2 表示参数或输入问题。config 与 basis 单独表示配置状态及容量依据。reference 为估算。
- chars 按解码并规范 CRLF 后的字符计，包含分隔符。remaining 负值表示超额。SOUL 不套用记忆限额。
- level 在 60%、75%、85%、95% 依次切换为 watch、notice、warning、critical，这是项目策略。
- entries 按独占一行的 § 分段。duplicates 为同一文件完全相同条目的序号对。
- overlaps 为跨文件相同行的物理行号，忽略项目符号、大小写和部分格式，忽略短于 8 字符的行、Markdown 标题及疑似凭据行。
  最多列出 100 组，每文件每组最多 10 个行号。重复出现可能合理，不能据此直接删除。
- review_metrics、review_secrets 和 flags 使用条目序号。flags 最多列出 100 项。family 和 historical_hint 仅是中英文关键词提示。
  所有位置从 1 开始。并非医学、过期、凭据或语义冲突的确认。可能漏报或误报。
- 输入限制为当前用户所有、单硬链接、至多 1 MiB 的普通 UTF-8 文件。拒绝直接符号链接和符号链接父目录。请使用可信本地目录。

## 发布与反馈

仅提交本仓库源码。不要上传真实配置、记忆、报告、备份或终端截图。问题反馈使用虚构示例。
本版沿用 MIT 授权的 Hermes Community Skills memory-auditor 的文件读取逻辑，保留原许可。
参考 https://hermesagent.com/docs/user-guide/features/memory

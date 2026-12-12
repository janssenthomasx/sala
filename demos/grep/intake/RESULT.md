# sagrep 六端收件与对照工具预检

2026-12-12，云端 Linux x86-64，glibc 2.41，Python 3.12.16。**六端可归档交付包 0/6。尚无真实候选、无八格计时、无胜负结论。** 本目录是独立收件检查，不是六端实现，也没有修改编译器或共享后端。

## 一、查到什么，缺什么

起点为 [janssenthomasx/sala 5e0eb90e](https://github.com/janssenthomasx/sala/commit/5e0eb90e5834bb2289cb4161d1584bad6dea81e4)。下表按 layola13 和 janssenthomasx 排列。两个命名空间共 12 个项目，461 个远端分支头。2026-12-12 02:35 UTC 开始读取 `git ls-remote --heads`，再从单独的只读来源快照确认每个分支头 SHA 一致。此表不代表日后远端仍停在同一提交。

| 端 | 仓库 | main 短 SHA（上游 / fork） | 分支头数 | 需提交的材料，均未取得 |
|---|---|---|---:|---|
| ASM | sci | ca28dc0f / f28c8085 | 62 + 1 | 独立 ASM 搜索程序、无预处理的构建方法，及其正确性与八格原始记录；还需可读取的工具链修复提交 |
| TSA | tsgosa | b93e32a3 / b1b6cce0 | 134 + 39 | 完整 TSA 搜索程序、主机 I/O 接线版本、构建与 verify 记录 |
| PSA | sapy | 47e89ea9 / f3ca1fa8 | 1 + 51 | PSA 程序与文本构建链、GNU 对照记录、退出码与递归边界 |
| ESA | esa | e222faad / 0d59ef5c | 1 + 50 | ESA 搜索代码、可读 I/O 分支、入口构建与已测/未测记录 |
| RSA | sarust | b291d1a9 / 897999a2 | 31 + 43 | sagrep.rsa、实用 I/O 提交、构建命令和输出证据 |
| GSA | gosa | 081ee649 / cdd4287a | 3 + 45 | GSA 搜索代码、发射器 I/O 接线版本、构建及已知缺口 |

[refs.json](refs.json) 按项目记录 main、树、文件数和分支清单摘要。对所有分支的已跟踪路径检查包含 sagrep、bgrep 或独立 grep 路径段、grep 加常见分隔符的文件；另外在 12 个 main 的常见源代码、脚本与 Markdown 中按不区分大小写的 sagrep/bgrep 检查，均未命中。不代表已经检查未推送工作树、所有历史、所有重命名实现或其他账户。具体查法：对 main 做完整 git ls-tree -rz；独立分支与 main 逐个比对增加、修改、类型变化的路径，禁用重命名归并；清单 SHA-256 取原始 git ls-remote --heads 输出。说明文档和别人的成绩不能代替源码或原始数据。

- 两边均未查到 sci 的 `xiaohuoji/asm-expand-49029`、sarust 的 `rust2asm-argv-fs-stdin`。这些仓库的提交查询 6d01de4d、a39edff，以及 esa 的 4761db5 在对应上游与 fork 均返回 422 未找到；66788a2e（sci）、7b4559d（esa）能解析，但不是交付包。
- [sala 规范 fb058a32](https://github.com/layola13/sala/tree/fb058a32d577b00ed0da4468dae0a2191d05ecfb/demos/grep) 和 [独立参考 42cc1f65](https://github.com/layola13/sala/tree/42cc1f6587e19f0ee05a459b99c7bcb2fbc72a6d/demos/grep) 的入口均为 sagrep.sla，使用 C 平台层。前者的构建脚本在 asm 路径使用 asm-prepare.py。这里未运行该路径，未将它等同于缺失的 ASM 交付，也未把参考分支历史读数计为本次结果。

每端可通过可读的 Git 引用或筛过的单独归档交接：源文件、构建脚本及依赖版本、verify/bench 原始记录、未测或失败项。没有结果也要标明「未跑」和首个阻塞点。不需要个人目录、缓存、凭据、私有语料或来历不明的二进制。

## 二、两个独立的对照预检

先阅读[官方获取脚本](https://blood-lang.org/install-bgrep.sh)，没有直接执行。分别取官方 Linux x86-64 归档，对照各自版本目录 SHA256SUMS.txt，验证一致后仅读取归档中名为 bgrep 的常规文件，核对架构和 SHA-256，再隔离执行 --version。校验清单和文件同站，非独立签名。版本、完整 SHA-256、HTTPS 链接见 [blood.json](blood.json)。[官方 latest](https://blood-lang.org/releases/bgrep/latest) 本次返回 0.1.7；0.1.5 单列，不跨版本合并。

| 版本 | 预检 | 原始失败名 | 文件 |
|---|---|---|---|
| 0.1.5 | 13 项 | 空 | [mini-0.1.5.json](mini-0.1.5.json) |
| 0.1.7 | 13 项 | 空 | [mini-0.1.7.json](mini-0.1.7.json) |

每组 28 个临时合成文件。逐项 ID：low、high、count、insensitive、recursive、small、list、files、stdin、literal、option_barrier、no_match、empty_file。前八个只是缩小的功能形状，非 100 MB、SCI 或 5,000 文件正式语料。未在这一步检验二进制输入、全套报错文案或六端自己的 CLI。

每组 38 次搜索进程：GNU grep 3.11 -F 作为 12 项对照，rg 15.2.0 和该版 bgrep 各执行 13 项。GNU grep 不支持 --files，该项由生成的路径清单裁判。空文件及未命中均应退出 1，余项 0；所有 stderr 均为空。原始退出码、stdout 和 stderr 长度及 SHA-256、参数、相对执行目录、stdin 摘要均在记录中。递归/列表比较按行排序、仅允许去掉一层 ./；保留重复行和终止换行要求。实跑两组内各工具原始 stdout 摘要也逐项相等；这不是对默认行为的泛化：LC_ALL=C，固定文本搜索，显式禁用配置、颜色及 Unicode 匹配，目录查找包含隐藏项、忽略过滤关闭、单查找线程。无计时、无胜率。

## 三、离线复核

在本目录运行。正常测试不联网，复跑需明确提供已独立校验的两份二进制文件，并在 PATH 中备有 GNU grep 与 rg。--raw 目录须不存在。错版本及将某一对照程序冒充候选的试验均在启动前退出 2。

```sh
python3 -I -B test_preflight.py -v
python3 -I -B preflight.py --version 0.1.5 --bgrep "$BGREP_015" --raw traces-015 > replay-015.json
python3 -I -B preflight.py --version 0.1.7 --bgrep "$BGREP_017" --raw traces-017 > replay-017.json
```

下一道门：收齐可核验的六端源码后先审计、固定构建链、在单一分支留档，再对真实候选运行完整 sala verify 并列出每个失败名。ASM 不接受预处理绕过。后续每个性能窗口只认同一版本和二进制、同机同语料、每格 15 次、输出全部被消费且逐格正确。记录线程、负载、原始样本及中位数比值；每格候选/对照不高于 0.98，并在第二台机器完整重验，才可讨论达标。

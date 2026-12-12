# sagrep · 六端原始接收快照

2026-12-12 02:55 UTC 重新按指定分支核对。**六端源码包 6/6 已定位，不等于六个可用 CLI。未复测性能。** 本快照取代 `intake/RESULT.md` 早期 0/6 的收件状态；旧记录留作时间点证据。未把历史数字、语言裁判或仅有核心的程序计入可运行目标。

## 来源及转存范围

[HANDOFF.json](records/HANDOFF.json) 包含 12 组来源仓库、引用、完整提交、树、子路径和入选文件 Git blob、SHA-256。按指定头逐一做 ls-remote、取对象、核对提交和内容；各行两个仓库的公共文件均相同，共 133 项。sala 另有 TSA 一份历史计时日志、ESA 一份说明。这里只转存必需源文件及精选原始文本证据；未收录执行文件、语料库、个人路径、旧预处理工具、修改源树的脚本或未经审核的探针。各端 historical/ 为提交者记录，不是这次复测。

| 端 | 代码仓库与提交 | layola13/sala 提交 | 此快照的证据和边界 |
|---|---|---|---|
| ASM | sci a09b0e8e | 68746271 | [源](asm/sagrep.sla)、原始 SA 和 C 平台层。C 语法检查通过；历史记录依赖预处理，未执行，不能作为合格无预处理构建。 |
| TSA | tsgosa bd987169 | b2aa645b | [源](tsa/sagrep.ts)及宿主 I/O 的原始差分。已新建真实 SA 目标。微型 13/13，另两套 CLI 检查分别 12/13、8/13，列表模式有误。 |
| PSA | sapy 18af5dc | 7c23e85 | [源](psa/work/sagrep.psa)与历史对照。退出状态和递归未完备；旧工程机器路径、危险错误路径未引入或复跑。 |
| ESA | esa 513b63f8 | 76b9362 | [搜索核心](esa/core2.esa)，父提交 4761db5。无 CLI，未测真实文件/参数和计时。 |
| RSA | sarust db4baf0e | 8e81eaa5 | [源](rsa/sagrep.rsa)、发射稿及独立核心；已有成功输出属核心，不算 CLI。 |
| GSA | gosa 2356bebc | 009abc13 | [源](gsa/main.go)。标准 Go 复现问题，两个新编 gosla 都在比较读取错误值时定位拒绝，未产生 SLA。 |

各份源码取自相应 layola13 公开提交的同项目交付包，未另行授予许可证。ASM 的 SA (safe asm, 安全汇编) 原作者 zhanhaiyang，见 [LICENSE](asm/LICENSE)、[NOTICE](asm/NOTICE)。TSA 见 [LICENSE](tsa/LICENSE)、[NOTICE.txt](tsa/NOTICE.txt)。许可与通知仅统一行末空白，原始与转存 SHA 均有记录。原始程序保留字节（含四份生成文本末尾空行）。TSA 不复制整个编译器，保存原始零上下文 [增量](tsa/host-io.patch)；只对清单指定的父版本作过重建比对，恢复 blob 79bc453ad670d74b8d603faf90c2a46913cc4796，与提交的 translate.mjs 完全相同。构建时直接用该提交，不自动打补丁。

## 实际验证，Linux x86-64

- TSA：严格 TypeScript 6.0.3 无发射，Node v24.22.3 执行精确提交中的 translate.mjs，接 SA check 及 build-exe --no-incremental，各阶段退出 0；主函数有非阻断的 3156 指令体量告警。桥接编译依赖哈希和编译工具见 [工具记录](records/TOOLS.json)。没有沿用任何 sagrep 可执行文件。
- GSA：标准 Go 1.24.13 的独立源程序是语言裁判，不是 GSA。微型测试 0/13，基组 8/13，参数组 1/13。两个 gosla 分别来自交接版与 fork P45；真实发射均失败，首个位置为 main.go:80:6 的 err != nil，未降级到 Go 执行。
- ASM：只用 GCC 14.2.0 做 platform.c 的 -fsyntax-only -DSAGREP_ASM。未运行已知问题路径或通过预处理绕过。不将参考 SLA 或历史二进制作为这次的 ASM。
- [原版 sala 规则](https://github.com/layola13/sala/blob/fb058a32d577b00ed0da4468dae0a2191d05ecfb/demos/grep/verify.py#L74-L80)：GNU grep -F 的空模式合法并选中所有行，sala 第 75 行另规定空模式拒绝、退出 2 且 stderr 含 empty pattern。无模式有独立 usage 检查，普通无匹配或空文件为 1。两种口径分别保留。-q 在 GNU 是合法静默模式，在 sala 是不支持项。
- [微型组](intake/preflight.py)与 [CLI 组](checks/cli.py) 不可合并计分。records/mini-ts.json 是 TSA 原生，mini-golang.json 是 Go 语言裁判。各端另有 *-original.json 基组及 *-original-argv.json 参数组；逐案保存 argv、stdout/stderr 长度与哈希、退出状态、失败名。小样本不等于完整 sala verify，更不是 15 次八格或双机结论。

## 可复跑入口

仅针对自行构建并核对过来源与哈希的程序。缺工具、错误哈希、子进程异常或不一致不会成功退出。输出目录须为新目录。以下两个例子中的变量须明确指定；Go 源程序使用 --role source-oracle，不要标成 sa-native。

```sh
python3 -I -B checks/cli.py --binary "$PROGRAM" --sha256 "$SHA256" --role sa-native --group base --raw out-base
python3 -I -B checks/cli.py --binary "$PROGRAM" --sha256 "$SHA256" --role sa-native --group argv --raw out-argv
```

各端入口：TSA 为 Node 执行上述固定编译器及 sagrep.ts，显式配置 TSSLA_TOOLS 与配套 bridge 后生成 .sa，再使用 SA_STD_DIR 配套的 sa check 和 sa build-exe。GSA 为 gosla emit main.go -o main.sla，再经 Zig SLA、SA；PSA 同样以 psa emit 输出文本 SLA；RSA 为 rust2asm 前端，完整应用与核心分开处理。ESA 暂无应用入口。上述后三端在此快照均未现场构建。未满足真实目标前不得把这些入口说明写成通过。

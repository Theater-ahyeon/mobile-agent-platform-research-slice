# 源码证据表

完整结构化证据保存在 data/raw/source_evidence.json。下面的表格只保留影响架构选择的事实，commit 和源码路径已经固定。

| 项目 | 真实入口 | 设备控制和观察 | 动作协议与后置核验 | 权限和人工接管 | 记录与测试 | 可复用部分 | 许可证边界 | 需要重做 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepfall | src/index.ts 的 apply(ctx) | macOS DSH CUA 和 panel context，不是 Android runtime | submit/status/start/stop/pause/redirect/takeover/resume/disable。没有 Android postcondition envelope | blocklist、first-use、approval，具备 pause/takeover/resume 语义 | exp-log、session 状态。没有 Android 测试 | 控制生命周期、停止和接管语义、审批 seam | checkout 没有 root LICENSE。third-party/LICENSE.DSH 和 LICENSE.Cua 是 MIT | Android runtime、观察帧、动作协议、设备策略 |
| dsh-go | runtime/agent-host 和 Android app | Android Accessibility/Shizuku 是产品能力描述。host gateway 负责 Noise IK、HTTP/WebSocket 和 agent sessions | gateway wire/handoff 事件，不是 Android action schema | per-seat permissions、pairing、firewall、approval。handoff 是会话投影，不是手机接管 | retained session log、handoff provenance。未运行 Android phone-control | gateway/pairing、事件来源和 handoff 结构 | 核心 AGPL-3.0。sdk/examples MIT，品牌和 assets 另有边界 | Android 执行 seam、observation_id、后置核验、本地安全策略 |
| uiautomator2 | uiautomator2.connect()、Device、core.py | adbutils，设备端 u2.apk，app_process，HTTP JSON-RPC 9008。截图和 hierarchy dump 已实测 | selector、XPath、click、send_keys、swipe、watcher、wait。没有 observation_id 和通用 postcondition envelope | ADB 安装和 UIAutomator server，输入 IME。没有本地风险策略和 takeover state | Python、Java 和 e2e 测试。补建 u2.apk 后真实探针通过 | 最适合作为执行器 adapter | MIT，server 和第三方 notices 仍要保留 | 本地策略、观察绑定、未知结果、接管、轨迹 |
| Maestro | CLI/client，Android instrumentation MaestroDriverService.kt | UiDevice/UiAutomation、gRPC、viewHierarchy、screenshot service | typed Kotlin orchestra commands、selectors、wait-to-settle、assertions。没有 observation_id 合约 | instrumentation 权限。未找到通用 human takeover | 大量 Kotlin/JVM 和 Android tests。未在本轮构建 | typed command、selector、artifact collector、driver seam | Apache-2.0 | Agent envelope、本地策略、stale guard、unknown handling |
| android_world | AsyncAndroidEnv、AndroidWorldController、episode_runner.py | AndroidEnv、ADB、AccessibilityForwarder，State 同时有 pixels、forest、UI elements | JSONAction 覆盖 click/input/scroll/back/open_app/wait。task validators 和 checkpointer 做 benchmark 级核验 | device setup 和 accessibility app。ask_question 是环境交互 seam | 大量 evaluator 和单元测试。依赖未安装，未执行 | State、JSONAction、任务评测、AccessibilityForwarder 设计 | Apache-2.0 | 生产安全策略、网关、观察版本、开发者工具 |
| Open-AutoGLM | main.py、phone_agent.agent.Agent、ActionHandler | ADB/HDC/XCTest adapter，主要是 screenshot-centric | 模型动作字符串到 tap/input/swipe/back/finish。后续截图反思，没有强制 postcondition/stale guard | ADB Keyboard 和设备配置。没有完整本地风险策略 | context、打印结果和 examples。未运行模型任务 | multi-device adapter、input/screenshot helpers、handler 分层 | Apache-2.0，模型和资源条款要另审 | accessibility tree、策略、后置核验、trace/replay |
| AppAgent | scripts/task_executor.py、and_controller.py、step_recorder.py | ADB、screenshot、UI XML，human demonstration 也用同一 controller | tap/text/long_press/swipe，record.txt 用 index 和 uid。反思截图不是严格 postcondition | ADB device selection。step recorder 是录制模式，不是接管状态机 | raw screenshots、XML、labeled screenshots、task logs。没有自动化 fixture test | UI traversal、human recording artifacts、before/after screenshot | MIT | machine-checkable envelope、policy、stale guard、unknown、gateway |
| MobileAgent | v1/v2/v3 run scripts 和 cookbook utilities | ADB、screenshots、OCR/visual grounding，部分路径接 AndroidWorld | coordinate/model action names，带 planning/reflection/memory。没有强制 postcondition/stale guard | ADB debugging、ADB Keyboard。没有完整 takeover executor | action history、memory、screenshots、evaluation output | visual grounding、planning/reflection/memory、AndroidWorld integration | MIT，模型/checkpoint/API 条款另审 | 稳定协议、安全策略、后置核验、网关、回放 |

源码链接按仓库 commit 固定。

- [deepfall](https://github.com/kingcharleslzy-ai/deepfall/tree/29325bf1111c85b1ede8a2665f54f6626bf69aa2)
- [dsh-go](https://github.com/ccch1mneyyy/dsh-go/tree/f5fd6e51f97ff2f5865395aa455e6e4f0d0717c0)
- [uiautomator2](https://github.com/openatx/uiautomator2/tree/e197346cc6b936b142c688c46e74bb0f860e3a9a)
- [maestro](https://github.com/mobile-dev-inc/maestro/tree/7c7f4bc7affc80020b6fa14389fe23415c7530da)
- [android_world](https://github.com/google-research/android_world/tree/55ddaf5edc6f6c25673aed343907d5b9dca66f84)
- [Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM/tree/86f55382982fb054e8fc98ca80609dff8a2cdc3c)
- [AppAgent](https://github.com/TencentQQGYLab/AppAgent/tree/2c1900422caf6f9e94e96d5dd984b530e5a5fbf8)
- [MobileAgent](https://github.com/X-PLUG/MobileAgent/tree/89f32f36745ec3cb2d5b9ad85d617060d4343c41)

# 架构决策记录

## 最终推荐

推荐采用 Toolkit-first 产品形态，底层复用成熟 Android 执行器，并把 verifier、local safety policy、observation/action protocol 和 trace recorder 做成平台的核心模块。第一阶段使用 uiautomator2 作为 Android executor adapter，同时保留一个独立 AccessibilityService adapter seam。当前仓库的直接 ADB adapter 作为最小 reference adapter，用于协议和测试。

推荐链路如下。

1. Model 或 Agent client 通过 Gateway adapter 提交任务和动作候选。
2. Kernel 只接受带 observation_id、precondition、postcondition、risk_level 和 timeout 的动作。
3. Local Safety Policy 在设备操作前拦截 stop、takeover、blocked action 和高风险确认。
4. Executor adapter 读取当前设备状态并执行绑定到当前观察帧的动作。
5. Runtime 重新读取屏幕和层级树，由 verifier 计算 passed、failed 或 unknown。
6. Trace recorder 保存设备事实、动作事实、截图、XML、时间戳和核验结果。
7. Toolkit 和 Workbench 读取同一种 observation/trace 格式。

## 实验裁决

| 选择 | 结果 | 依据 |
| --- | --- | --- |
| 是否第一天自研完整 Android Runtime | 延后完整实现 | Kotlin AccessibilityService probe 在 API 35 可行，但只验证了树摘要和一次节点点击。完整 MediaProjection、截图、协议、策略、回放和兼容性还没有证据 |
| 是否复用成熟设备执行器 | 复用 | uiautomator2 server 构建后在 API 35 真实模拟器通过截图、hierarchy、resource ID、输入和搜索任务。源码有成熟的 selector、JSON-RPC、server 和测试 seam |
| 是否先做 Agent-Ready Toolkit | 采用 | toolkit suite 在 5 个页面状态上通过 stable ID、输入框、scrollable 容器和目标文本检查。它直接服务开发者，并且可以复用同一 observation 格式 |
| 是否把模型输出视为执行事实 | 否 | 直接 ADB trace 把 execution_result 和 verification_result 分开。故意失败和 unknown 路径均被记录 |
| 是否允许旧 observation 的坐标或控件号继续执行 | 否 | 旧 action 1/1 被 reference runtime 拒绝。uiautomator2 原生执行器 2/2 放行旧坐标，证明 guard 必须在平台层 |
| 是否现在加入 Gateway、MCP、Skill Registry、Replay 和 Workbench | 已加入平台基线 | 它们现在都复用同一 Runtime、trace 和 local policy。MediaProjection、OCR、Shizuku 仍等待设备级实验 |

## 为什么 B 和 C 胜出

独立 AccessibilityService 的首个点击 probe 延迟最低，说明平台可以拥有自己的 Android runtime seam。它没有证明独立 runtime 在跨应用、截图、WebView、权限、厂商系统和失败恢复上的维护成本。相反，uiautomator2 已经提供可运行的设备侧 server、截图、层级树、selector、输入和手势实现。18 次固定任务中 12 次基础任务成功，另外 6 次因缺少 takeover、stale-observation 或 stop-control 协议而按要求失败，这正是 verifier 层需要补齐的部分。

Toolkit-first 在开发者交付面上更直接。它可以检查稳定 ID、输入、scrollable 容器和状态变化，并输出报告。它没有解决 stale action 和本地安全策略，因此必须和 verifier/kernel 一起交付。C 不是另一个设备执行器，它是 B 的执行器加上面向 Android 开发者的检查和报告。

## 被淘汰的方案

完整的独立 Runtime-first 作为首发方案被淘汰，保留为后续 adapter。原因是本轮只证明了 AccessibilityService 的最小通道，没有证明它能在同等工作量下覆盖 uiautomator2 已有的设备能力。

只把模型、AppAgent、Open-AutoGLM 或 MobileAgent 接到 ADB 上的方案被淘汰。源码中普遍存在坐标或模型动作循环、截图反思和 action history，但没有平台级 observation_id、local policy、严格 postcondition 和 unknown 处理。

只做 Gateway 或 Skill Registry 的方案被淘汰。它们不能先于设备事实和可核验执行建立信任。

## 需要复用的能力

- uiautomator2 的 ADB 设备连接、设备端 UIAutomator server、截图、层级树、selector、输入和滚动。
- Maestro 的 typed command、selector、wait-to-settle、artifact collector 和 driver seam，等其具体集成实验完成后再选择性复用。
- android_world 的 State、JSONAction、task evaluator 和 AccessibilityForwarder 设计。
- AppAgent 的 XML traversal、human recording 目录结构、before/after screenshot 和 labeled artifact 习惯。
- MobileAgent 的 visual grounding、OCR adapter、planning/reflection/memory 分层。
- deepfall 的 stop、pause、takeover、resume 生命周期语义。
- dsh-go 的 gateway pairing、事件来源、handoff projection 和审批设计，但 AGPL、品牌和资产边界必须单独处理。

## 必须自研的能力

- observation_id 和 content_hash 的版本模型。
- action envelope、目标解析、precondition、postcondition 和 passed/failed/unknown 结果分类。
- 旧观察帧拒绝、坐标绑定当前观察、超时、停止和人工接管状态机。
- 设备本地安全策略。策略必须在执行器前运行，不能依赖模型提示词。
- 设备事实轨迹、截图、XML、动作、用户动作和恢复路径记录。
- Toolkit 的稳定 ID、语义标签、输入框、列表、滚动、状态变化和任务兼容性规则。

## 已实现的终态基线

- Gateway 的 HTTP、WebSocket、MCP stdio 和 CLI 入口
- Kernel 的 model router、planning model seam、step limit 和用户等待状态
- Skill Registry 的 manifest、权限、版本、条件和本地签名导入
- Trace dry-run、观察帧差异和静态 HTML Workbench
- Toolkit JSON/Markdown 报告、Gradle task plugin 源码和 GitHub Actions

## 仍需设备级扩展

- MediaProjection 和后台屏通道
- OCR 质量层和视觉 fallback
- Workbench 的实时屏幕流和交互式远程控制
- Gradle Lint API 的 Android Studio 集成验证
- Skill Registry 的远程社区发布和公钥签名基础设施
- Shizuku、ADB 增强通道和厂商特有后台能力

## 被实验否定的假设

- 仅用现有执行器就能安全拒绝 stale action。uiautomator2 的真实任务实验放行了 2/2 旧坐标动作。
- 动作调用成功就代表任务成功。故意失败动作显示执行调用、后置核验和用户请求必须分别记录。
- 相同 XML/PNG 内容哈希可以直接作为观察帧 ID。重复画面会得到相同哈希，不能代表新的计划版本。
- 先做全套 Gateway、Skill Registry 和 Workbench 可以替代设备事实层。本轮证据不支持这个方向。

## 实验无法证明的选择

- 独立 AccessibilityService 在真实厂商手机、WebView、自绘控件和后台场景下的覆盖率。
- uiautomator2、Maestro 和自研 Accessibility adapter 在大型真实应用集合上的稳定性差异。
- OCR 和视觉 grounding 对无语义控件的提升幅度。
- MediaProjection 对截图延迟、黑屏和权限体验的真实影响。
- MCP、HTTP、WebSocket、CLI 的最终 Gateway 组合。
- 许可证组合在最终发行形态下的全部义务。dsh-go 的 AGPL、第三方 notices、模型和品牌资产需要发布前法律审查。

## 仍属于产品偏好的事项

- 最终项目名称、品牌和视觉风格
- 商业模式和是否提供托管服务
- 首发社区
- 是否优先支持 iOS
- 是否采用某个模型供应商
- 是否开放技能市场
- 目标用户偏向普通用户还是开发者

## 我认为原方向走弯路的地方

原方向把 Runtime、Kernel、Gateway、Toolkit、Workbench 和 Skill Registry 一次性列为候选终态，并且隐含地把它们视为同等优先级。源码和实验显示，最先决定产品可信度的是 observation/action/verifier/trace seam 和本地安全策略。Gateway、技能市场、Workbench 和 OCR 都建立在这条 seam 上，先做它们会把模型输出和执行事实混在一起，也会掩盖旧观察帧误操作的问题。

另一个弯路是把 AccessibilityService 作为默认终态实现，而没有先用成熟 executor 验证协议和评测。独立 AccessibilityService 值得保留，却应当先作为可替换 adapter 和 API 35 probe，而不是承担全部设备兼容性工作。

证据索引见 SOURCE_EVIDENCE.md、EXPERIMENTS.md、data/raw/architecture_comparison.json 和终态模块的自动化测试。源码链接也收录在 SOURCE_EVIDENCE.md。

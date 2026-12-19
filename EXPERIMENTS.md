# 架构实验记录

## 假设

1. 独立 AccessibilityService 可以在 API 35 上读取窗口树并通过节点动作点击控件。
2. uiautomator2 可以填充设备执行器 seam，并覆盖截图、层级树、定位、点击、输入和滚动。
3. Toolkit-first 的主要价值是把稳定 ID、输入语义、滚动语义和状态变化检查前移到开发阶段。
4. 仅有执行器的方案无法保证旧观察帧动作安全失效，需要额外的 verifier 和本地策略。

## 环境和安装

实验设备是 Android SDK built for x86_64，API 35，Android 15，1080x2400，serial emulator-5554。Java 17.0.20、Python 3.12.9、Node 24.13.0、pytest 9.0.2 可用。Flutter 未安装，Gradle 不在 PATH，但 Android SDK 自带 build tools，uiautomator2 server 的 Gradle wrapper 在源码中。

fixture 的安装命令如下。

    .\scripts\build_fixture.ps1
    adb -s emulator-5554 install -r E:\AI\Outputs\mobile-agent-platform\agent-fixture.apk

独立 AccessibilityService 的构建命令如下。

    .\scripts\build_runtime_probe.ps1

uiautomator2 的安装过程先发现源码 checkout 缺少 uiautomator2/assets/u2.apk，再执行 server/gradlew.bat :app:assembleDebug --no-daemon --console=plain。构建成功后生成的 APK 大小为 3,725,116 bytes，复制到 assets 后执行 python -m uiautomator2 init --serial emulator-5554 成功。

## 实验步骤

1. 检查 SDK、ADB、Java、Python、Node、Flutter、模拟器和磁盘空间。
2. 拉取八个仓库源码，固定 commit，读取构建脚本、设备通信层、动作处理、测试和许可证。
3. 构建并安装本地 fixture。
4. 运行独立 Kotlin AccessibilityService probe，确认系统绑定、窗口摘要和 performAction(ACTION_CLICK)。
5. 运行直接 ADB vertical slice，执行 observation、定位、点击、输入、滚动、返回、后置核验、停止、接管、失败恢复和 stale observation。
6. 构建缺失的 uiautomator2 server APK，运行 uiautomator2 probe 和 9 类固定任务各 2 次。
7. 运行 toolkit suite，检查首页、输入页面、笔记页面和长页面状态。
8. 将所有日志、XML、PNG、JSON 结果留在 logs/、data/raw/、reports/ 和任务临时目录。

## 原始指标

原始 JSON 文件如下。

- data/raw/accessibility_probe.json
- data/raw/uiautomator2_probe.json
- data/raw/uiautomator2_task_runs.json
- data/raw/fixed_task_runs.json
- data/raw/architecture_comparison.json
- reports/toolkit-check.json
- reports/toolkit-suite.json

| 架构 | 首次有效动作延迟 | 任务运行 | 任务成功 | 其他实测 |
| --- | ---: | ---: | ---: | --- |
| A 独立 AccessibilityService probe | 134.29 ms | 1 个点击 probe | 1/1 | 观察日志延迟 201.90 ms，系统服务绑定成功 |
| B uiautomator2 | 6453.20 ms | 18 次，9 类任务各 2 次 | 12/18 | 基础 UI 任务通过，takeover、stale-observation 和 stop-control 按协议要求失败 |
| C Toolkit-first suite | 658.44 ms | 1 个 5 屏 toolkit suite，执行器任务另外 18 次 | toolkit 1/1，执行器 12/18 | 5/5 页面检查通过，长页面目标文本出现 |

B 的 stale observation 保护为 0/2。脚本在首页记录旧控件坐标，导航到 Browser 后直接重放旧坐标，uiautomator2 没有拒绝这个动作。B 的停止保护为 0/2，人工接管协议标记为未提供。这个结果反映现有执行器的能力边界，不是它的点击能力失败。

直接 ADB vertical slice 共运行 16 个固定任务，成功 16/16，平均单任务 13,764.42 ms。每个动作都有 observation_id，旧 observation_id 的动作 1/1 被拒绝。动作执行和后置核验都写入完整 trace。

这 16 条任务轨迹包含 64 个动作记录，其中 60 个执行成功并且 60 个后置条件通过，2 个故意失败动作得到 unknown 并要求用户，2 个旧观察帧动作在执行前被 stale guard 拒绝。重复提交同一个旧动作时保留原 action_id，表示同一次过期动作尝试。

## 固定任务结果

固定任务覆盖计算器、浏览搜索、普通笔记、长页面滚动、弹窗、人工接管、故意失败恢复和旧 observation_id。每类任务在直接 ADB vertical slice 中重复两次，16/16 成功。

停止控制单独运行成功。停止后下一次 tap 返回 execution_result: stopped，没有产生设备动作。人工接管先进入暂停态，再执行用户 tap，最后 resume 并核验 Manual Takeover Complete。故意失败动作返回 execution_result: failed 和 verification_result: unknown，随后正确 retry 通过。

## 失败记录

- 早期环境检查中 adb、Gradle 和 emulator 不在 PATH。实际 SDK 文件存在，脚本改为显式使用 E:\Android\Sdk。
- 并行运行多个模拟器任务时出现一次 adb exit 137。保留在运行日志中，后续固定任务改为串行，16 次串行执行全部通过。
- 第一版 observation_id 直接使用 XML 和 PNG 内容哈希，滚动到页面底部后相同画面得到相同 ID。这个实现不满足帧版本语义，已改为每个 run/sequence 唯一 observation_id，并保留 content_hash 判断内容变化。
- 第一版浏览搜索后置条件错误使用 SEARCH RESULT，实际控件是 Search result for: agent reliability。失败被记录后改为 text_contains。
- 第一版长页面在到达目标文本后又继续滚动，最后一个动作检测到屏幕未变化而失败。任务改为目标出现即停止。
- uiautomator2 初次 init 因缺少生成 APK 失败。按源码 Makefile 构建 server 后恢复。
- uiautomator2 隔离 venv 初始没有 pytest，安装 pytest 后运行 tests/test_selector.py 和 tests/test_utils.py，47 个本地单元测试通过。
- android_world、Maestro、Open-AutoGLM、AppAgent 和 MobileAgent 的模型或完整 benchmark 任务没有运行。报告只使用源码证据，不把这些未执行结果当成实验数据。

## 实验结论

独立 AccessibilityService 的最小通道可行，但完成产品级 runtime 还需要截图、协议、策略、帧绑定、后置核验和轨迹层。uiautomator2 在真实 API 35 模拟器上提供了最快的可复用设备执行起点，单独使用时不能阻止 stale action。Toolkit-first 让控件契约和状态变化检查可以在开发阶段运行，但它仍然需要 verifier 和现有执行器。

实验无法裁决自绘界面、复杂 WebView、MediaProjection 的完整覆盖、OCR 质量、真实手机厂商差异、MCP 与 HTTP/WebSocket 选型、技能市场商业模式以及模型供应商选择。相关结果在 DECISION.md 中单独列为未决事项。

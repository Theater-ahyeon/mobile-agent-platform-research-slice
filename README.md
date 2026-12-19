# Mobile Agent Platform Research Slice

这个仓库是一次源码证据、架构实验和可运行垂直切片。它把设备事实、模型输出和后置核验分开记录，当前实验设备是 Android API 35 模拟器。

## 当前交付

- agent_runtime/ 提供观察、目标定位、动作执行、本地安全策略、后置条件和完整轨迹记录。
- fixtures/agent-fixture/ 是本地无敏感信息任务应用，覆盖计算器、搜索、笔记、长页面、弹窗、人工接管和故意失败。
- experiments/runtime_probe/ 是独立 Kotlin AccessibilityService 的最小可运行探针。
- scripts/run_uiautomator2_probe.py 和 scripts/run_uiautomator2_tasks.py 运行现有 uiautomator2 执行器。
- scripts/run_toolkit_suite.py 运行 Agent-Ready Toolkit 的观察检查。
- protocol.schema.json 和 docs/protocol.md 描述观察和动作协议。
- DECISION.md 和 EXPERIMENTS.md 记录源码证据、原始指标、失败和架构选择。

## 环境

已使用的工具版本如下。

- Windows PowerShell
- Java 17.0.20
- Python 3.12.9
- Node.js 24.13.0
- Android SDK E:\Android\Sdk
- Android platform 35
- Android build-tools 35.0.0
- Android API 35 AVD medium_phone
- 在线模拟器 serial emulator-5554
- pytest 9.0.2

adb 不要求加入 PATH。脚本会从 ANDROID_SDK_ROOT 或 ANDROID_HOME 下查找 platform-tools/adb.exe。

## 从零运行

在 PowerShell 中执行以下步骤。

    $env:ANDROID_SDK_ROOT = "E:\Android\Sdk"
    $env:PYTHONPATH = (Get-Location).Path
    & "E:\Android\Sdk\emulator\emulator.exe" -list-avds
    & "E:\Android\Sdk\platform-tools\adb.exe" devices -l

启动模拟器后构建并安装 fixture。

    .\scripts\build_fixture.ps1
    & "E:\Android\Sdk\platform-tools\adb.exe" -s emulator-5554 install -r "E:\AI\Outputs\mobile-agent-platform\agent-fixture.apk"

运行自动化测试。

    python -m pytest -q

运行垂直切片中的一个任务。

    python .\scripts\run_task.py calculator --output-root .\logs
    python .\scripts\run_task.py browser_search --output-root .\logs
    python .\scripts\run_task.py notes --output-root .\logs
    python .\scripts\run_task.py long_page --output-root .\logs
    python .\scripts\run_task.py dialog --output-root .\logs
    python .\scripts\run_task.py takeover --output-root .\logs
    python .\scripts\run_task.py failure_recovery --output-root .\logs
    python .\scripts\run_task.py stale_observation --output-root .\logs
    python .\scripts\run_task.py stop --output-root .\logs

每个任务可以由固定任务脚本重复运行。

    python .\scripts\run_fixed_tasks.py --repetitions 2 --output .\data\raw\fixed_task_runs.json --output-root .\logs
    python .\scripts\run_task.py stop --output-root .\logs

运行 toolkit 检查。

    python .\scripts\run_toolkit_suite.py --output .\reports\toolkit-suite.json

## 运行 uiautomator2 实验

仓库源码不包含生成后的 uiautomator2/assets/u2.apk。先用仓库自己的 Gradle wrapper 构建 server，再安装 Python 包到 E 盘隔离虚拟环境。

源码获取命令如下。

    git clone --depth 1 https://github.com/openatx/uiautomator2 E:\AI\Workspaces\mobile-agent-platform\sources\uiautomator2

    $env:GRADLE_USER_HOME = "E:\AI\Cache\mobile-agent-platform\gradle"
    .\gradlew.bat :app:assembleDebug --no-daemon --console=plain

将 server/app/build/outputs/apk/debug/app-debug.apk 复制为 uiautomator2/assets/u2.apk 后执行。

    $venv = "E:\AI\Cache\mobile-agent-platform\u2-venv"
    python -m venv $venv
    & "$venv\Scripts\python.exe" -m pip install -e "E:\AI\Workspaces\mobile-agent-platform\sources\uiautomator2"
    & "$venv\Scripts\python.exe" -m uiautomator2 init --serial emulator-5554
    & "$venv\Scripts\python.exe" .\scripts\run_uiautomator2_probe.py
    & "$venv\Scripts\python.exe" .\scripts\run_uiautomator2_tasks.py

## 运行 AccessibilityService 探针

    .\scripts\build_runtime_probe.ps1
    & "E:\Android\Sdk\platform-tools\adb.exe" -s emulator-5554 install -r "E:\AI\Outputs\mobile-agent-platform\runtime-probe.apk"
    & "E:\Android\Sdk\platform-tools\adb.exe" -s emulator-5554 shell settings put secure enabled_accessibility_services com.example.runtimeprobe/.AgentAccessibilityService
    & "E:\Android\Sdk\platform-tools\adb.exe" -s emulator-5554 shell settings put secure accessibility_enabled 1

探针通过广播读取当前窗口摘要并点击一个文本控件。真实运行结果保存在 data/raw/accessibility_probe.json，系统服务绑定状态可以通过 adb shell dumpsys accessibility 查看。

探针广播会限制发送者为 adb shell 或探针自身，并要求点击命令带有目标包名。

    adb -s emulator-5554 shell am broadcast -n com.example.runtimeprobe/.RuntimeCommandReceiver -a com.example.agent.RUNTIME_OBSERVE
    adb -s emulator-5554 shell am broadcast -n com.example.runtimeprobe/.RuntimeCommandReceiver -a com.example.agent.RUNTIME_TAP --es package com.example.agentfixture --es text "OPEN NOTES"

## 轨迹内容

每个 logs/<run-id>/ 目录包含 trace.json、events.jsonl、observations.jsonl、每个观察帧的 XML 和 PNG。动作记录包含 action_id、observation_id、动作类型、目标、前置条件、后置条件、风险等级、超时、执行结果和核验结果。

## 事实边界

当前垂直切片的生产适配器是直接 ADB。uiautomator2 已通过真实模拟器实验并可以替换设备操作适配器。AccessibilityService 只完成了最小 Kotlin 观察和点击探针。MediaProjection、OCR、MCP、HTTP、WebSocket、CLI、Workbench、Skill Registry、Gradle Lint 和 GitHub Actions 还没有被实现，也没有在本次实验中被宣称已验证。

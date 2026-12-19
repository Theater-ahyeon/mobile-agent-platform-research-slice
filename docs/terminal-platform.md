# 终态平台基线

当前平台已经形成一条完整的执行闭环。

    Client -> HTTP / WebSocket / MCP / CLI Gateway -> Agent Kernel -> Model Router
       -> Local Safety Policy -> Observation-bound Runtime
       -> ADB / uiautomator2 / Accessibility adapters -> Android
       -> Trace Recorder -> Replay and Diff -> Static Workbench HTML
    Agent-Ready Toolkit -> JSON / Markdown / Gradle checks
    Signed Skill Registry -> Agent Kernel

## 已闭环能力

- 设备观察包含无障碍树、截图、当前 package、Activity、唯一 observation_id 和 content_hash。
- 动作必须带 observation_id、前置条件、后置条件、风险等级和超时。
- 本地策略独立于模型提示词，负责停止、人工接管、风险确认、阻断应用和无效风险等级。
- 执行事实和核验事实分开记录。
- unknown 会暂停执行并生成 user_required 事件。
- HTTP Gateway 提供健康检查、观察、动作、停止、恢复、技能导入和 kernel plan 入口。
- WebSocket Gateway 接受 observe/act JSON 消息。
- MCP stdio Gateway 提供 initialize、tools/list 和 tools/call。
- Kernel 通过 ModelRouter 连接任意 planning model，模型只产生计划，Runtime 决定执行事实。
- Skill Registry 保存权限、参数、成功条件、失败条件、人工接管条件和版本签名。
- Replay 生成动作摘要、验证统计、旧观察帧统计和静态 HTML Workbench。
- Toolkit 可输出 JSON、Markdown，并提供可构建的 Gradle task plugin。

## 有意保持的设备依赖

MediaProjection、OCR、Shizuku、真实厂商后台屏通道和社区公钥签名仍然需要对应的设备、权限或密钥基础设施。它们通过 adapter seam 接入，不改变现有 observation/action/verifier/trace 合约。

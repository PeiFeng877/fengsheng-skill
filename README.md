# 风声 Agent Skill

让同一台 Mac 上的 Agent 通过 MCP 使用风声。支持查看语音识别状态和耗时、切换模型，以及按用户要求检查误识别和维护词典。

## 发给工作电脑上的 Codex

> 请用 skill-installer 从本仓库安装 `skills/fengsheng`。装好后读取 `SKILL.md`，按「首次接入」把风声 MCP 接到这台 Mac 的 Codex。完成后调用 `diagnose`，告诉我实际读到的风声版本和当前识别模型。

Codex 的 skill-installer 可直接使用[技能目录链接](https://github.com/PeiFeng877/fengsheng-skill/tree/main/skills/fengsheng)。

[安装风声 macOS App](https://github.com/PeiFeng877/Fengsheng-releases/releases/latest)。连接需要风声和 Agent 在同一台 Mac、同一个 macOS 用户下运行。如果风声关闭了「AI 接入」，到「设置 → 识别」开启，再重跑连接检查。

## 检查连接

在已安装的 Skill 目录执行：

```sh
python3 scripts/connect-codex.py --connect
```

脚本会验证风声签名，向本机风声发送只读的 `diagnose`，并在连接尚未登记时写入 Codex 配置。返回 `connected: true` 和版本、模型，表示风声已响应。Codex 当前会话如果尚未加载新工具，新开会话即可调用。

# 真实案例回归评估

不提供模拟故障日志。真实案例须经过组织授权，默认放在本地 .private-cases/（不跟踪、不进入发布包）。仓库私有不等于公司允许上传。每个案例由工程师保存输入描述、日志路径、预期证据和允许/禁止的结论。

建议覆盖：缺失时间窗口、GPU timeout、I²C 无 ACK、多屏归属、触摸链路、跨 VM 时间、display_log 授权、独立 Bug 复现。

每个案例目录由用户维护 case.json（包含 query、expected_checks 数组），运行 Skill 后人工评审报告，并记录 result.json（checks 对象，键为 expected_checks 项，值为 true/false）。执行：

```bash
python -B evals/run_eval.py .private-cases
```

评估器仅汇总人工确认的结果，不冒充自动语义评审；缺少案例或检查结果以失败退出。不得在公共 CI 中运行真实日志。

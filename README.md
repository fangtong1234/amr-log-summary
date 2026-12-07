# AMR Log Summary

A small, dependency-free command-line tool that turns robot state-change CSV logs into time spent online, offline, charging, and in error. The example data is synthetic. The tool runs locally and does not access the network.

## Run

```sh
python3 amr_summary.py example.csv --end 2026-12-01T09:30:00Z
python3 amr_summary.py example.csv --status charging,error
python3 -m unittest -v
```

Input columns: `timestamp,robot_id,status`. Use ISO 8601 timestamps with time zones. The tool sorts events per robot, ignores exact duplicates, and rejects conflicting same-time events. Each state lasts until the next event for that robot. The final interval is counted only if you supply `--end`; time before the first event is never counted. Output is CSV with durations in seconds. Use `--status charging,error` to keep only robots whose final state is charging or error without changing how durations are counted. The status-filter parser was built with help from GitHub Copilot and verified with unit and CLI tests.

## 中文

把机器人状态日志按设备汇总，检查掉线、充电和故障持续时间。附带的日志为模拟数据，不包含公司或客户信息。

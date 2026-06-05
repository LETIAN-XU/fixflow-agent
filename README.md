# FixFlow Agent：物业报修工单智能分派系统

FixFlow Agent 是一个面向物业、园区、公寓和写字楼运维场景的 AI 智能体应用。用户输入报修描述后，系统会自动完成问题分类、紧急程度判断、责任组推荐、处理建议生成、飞书通知文本生成和工单分析报告输出。

## 适用场景

- 小区物业客服接收业主报修
- 写字楼前台登记设备故障
- 园区运维团队处理公共设施问题
- 公寓管家汇总租户维修需求

## 核心功能

- 报修文本智能分类：电梯、水务、供电、门禁、保洁、空调、网络、安全隐患等
- 紧急程度判断：低、中、高
- 自动推荐责任组：电梯维保组、水电维修组、安防运维组等
- 生成结构化工单 CSV
- 生成可复制到飞书群的通知文本
- 生成 Markdown 工单分析报告
- 提供 CLI 和本地 Web 面板两种使用方式
- 使用 `unittest` 提供关键逻辑测试

## 项目结构

```text
.
├── app.py                    # 本地 Web 工单面板
├── main.py                   # CLI 入口
├── data/
│   └── sample_tickets.csv    # 示例报修数据
├── reports/                  # 报告输出目录
├── src/
│   ├── analyzer.py           # 工单分类、紧急度、建议生成
│   ├── feishu.py             # 飞书机器人 Webhook 封装
│   ├── report.py             # Markdown 报告生成
│   └── storage.py            # CSV 读写
├── tests/
│   └── test_analyzer.py
└── requirements.txt
```

## 快速运行

本项目当前只使用 Python 标准库，建议使用 Python 3.10 或以上版本。

### 1. 分析单条报修

```bash
python3 main.py analyze --text "3栋2单元电梯运行有异响，早上卡顿过一次，很多住户在用。" --contact 13800000000 --save
```

### 2. 批量导入示例数据

```bash
python3 main.py import --csv data/sample_tickets.csv --replace
```

### 3. 生成分析报告

```bash
python3 main.py report --input data/workorders.csv --output reports/workorder_report.md
```

### 4. 启动本地 Web 面板

```bash
python3 app.py --port 8000
```

浏览器访问：

```text
http://127.0.0.1:8000
```

## 飞书集成

系统会为每条工单生成飞书通知文本，也可以通过机器人 Webhook 真实发送到指定飞书群。

### 1. 在飞书群添加机器人

在目标群聊中打开“设置 → 群机器人 → 添加机器人 → 自定义机器人”，复制机器人 Webhook。建议至少开启“自定义关键词”或“签名校验”安全设置。

### 2. 配置本机密钥

复制示例文件：

```bash
cp .env.example .env
```

编辑 `.env`：

```dotenv
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/你的真实地址
FEISHU_SIGNING_SECRET=机器人签名密钥
```

如果没有开启签名校验，`FEISHU_SIGNING_SECRET` 可以留空。

### 3. 发送真实消息

```bash
python3 main.py send-feishu --text "【FixFlow测试】飞书机器人连接成功"
```

`.env` 已被 `.gitignore` 排除，不会上传到 GitHub。仓库只提交不含真实密钥的 `.env.example`。如果 Webhook 曾经被误提交，请立即在飞书机器人设置中重置或删除机器人，不要只删除 Git 历史中的文件。

## 智能体工作流

```text
用户输入报修描述
→ 清洗文本和提取位置
→ 匹配领域关键词并判断问题类型
→ 计算紧急程度分数
→ 检查缺失信息
→ 推荐责任组和处理动作
→ 生成飞书通知文本
→ 保存工单并生成统计报告
```

## 作业要求对应关系

| 作业要求 | 本项目体现 |
|---|---|
| 真实场景 | 物业报修、楼宇运维、园区服务 |
| 智能体工作流 | 分类、紧急度判断、分派、建议、通知、报告 |
| 应用界面 | `app.py` 本地 Web 面板 |
| 辅助脚本 | `main.py` CLI |
| 数据处理 | CSV 导入、工单统计、报告生成 |
| 飞书结合 | 飞书通知文本和 Webhook 发送模块 |
| CLI 使用 | 分析、导入、报告、推送 |
| 测试迭代 | `tests/test_analyzer.py` |
| 项目文档 | 本 README |

## 后续可扩展方向

- 接入大模型 API，把规则分类升级为自然语言理解智能体
- 增加工单状态流转：待处理、处理中、已完成、已回访
- 增加维修人员排班和负载均衡
- 对历史工单做高频故障点分析
- 接入飞书表格，实现工单自动同步

# 简秘开放集成 · jianmi-integrations

[快速入门](#快速入门) · [五仓架构](#五仓架构) · [本仓目录](#本仓目录)

面向准备为简秘开发 MCP 工具、Skill 或即时通讯应用的团队。首个示例回答一个问题「我还有多少条待办？」员工可以在获准的私聊中查看本人待审核和待补交数量，具体事项回到简秘处理。

**当前提供可运行的 [MCP 标准输入输出适配器](mcp/jianmi-mcp-server/README.md)、[接口说明](openapi/task-counts.json)、合成用例和 Skill 示例。** 查询真实待办需要已开通的企业接口和个人工具令牌。以下演练完全离线，无需企业账号。

## 五仓架构

![简秘私有化部署架构与五个仓库的职责](docs/architecture.svg)

[打开架构图](docs/architecture.svg) · 五个仓库可放在同一工作目录下，按需单独获取。下表第一列是仓库文件夹，最后一列的路径相对于各自仓库根目录。

| 仓库文件夹 | 可见性 | 职责 | 从哪里开始 |
| --- | --- | --- | --- |
| `jianmi-core/` | 私有 | 企业端与统一工作台 | 手机和电脑打开企业工作台，按岗位展示资料与操作 |
| `jianmi-platform/` | 私有 | 运营、交付与授权 | 服务商管理客户开通和授权签发 |
| [`jianmi-deploy/`](https://github.com/muchen-ai/jianmi-deploy) | 公开 | 私有化部署 | `scripts/install.sh` 安装签名发行包，`docs/recovery.md` 说明备份、恢复与升级 |
| [`jianmi-connect/`](https://github.com/muchen-ai/jianmi-connect) | 公开 | 企业自建连接 | `agent/` 配置企业 HTTPS 网关，`relay/` 提供可选自建中继，`tests/` 验证断连行为 |
| **[`jianmi-integrations/`](#本仓目录)** | 公开 | 开放工具集成 | `mcp/jianmi-mcp-server/` 提供本人待办数量工具，`skills/` 提供离线示例 |

## 快速入门

1. 打开[合成用例](examples/list_my_tasks.json)，将第一条用例和[示例 Skill](skills/jianmi-my-tasks/SKILL.md)交给本地助手，明确要求「仅用此样例演练，告诉我还要处理多少条待办」。
2. 预期回复为「演示数据，待审核 2 条，待补交 1 条」。换成第三条用例后，助手只应提示打开简秘查看，不推测数量。
3. 在已安装 Python 3 和 `jsonschema` 4.x 的环境中，从仓库根目录运行以下命令，验证合成用例是否符合预期。

```sh
python3 tests/test_contract.py
```

上述测试只校验数据格式和字段限制。可继续按 [MCP 适配器说明](mcp/jianmi-mcp-server/README.md) 做本机协议联调。即时通讯机器人尚未交付。

## 本人待办契约

接入前请阅读 [V1 本人待办接入设计](docs/本人待办接入设计.md)，确认身份绑定、外发许可和撤权场景。

`list_my_tasks` 只接收空对象 `{}`。企业服务从已验证的会话取得企业和成员身份，每次查询先核对应用授权、项目成员关系、单据范围与当前操作权，再分别统计本人可审核的事项和本人需补交的退回事项。调用方不能指定其他人或改变查询范围。

| 返回状态 | 处理方式 |
| --- | --- |
| `ok` | 只附带 `pendingReview` 和 `pendingResubmission` 两个非负整数。只有明确返回两个零才表示暂无这两类待办 |
| `open_app` | 当前渠道仅允许入口提示，回复「请打开简秘查看」 |
| `unavailable` | 身份未绑定、授权不足或查询失败。禁止展示计数和历史结果 |

企业服务及连接器须在结果离开企业前执行外发策略。未批准的外部模型不得接收结果，群聊不调用此工具。禁止通过错误信息、日志或其他回复附带人员、项目名、金额、原件和审批意见。请仅用合成数据提交问题和测试样本。

## 本仓目录

### 开放集成工程

以下模块按工具、语言和渠道组织。首个工具是[本人待办](#本人待办契约)，其他通道和业务技能只提供规划说明。

- [`mcp/`](mcp/)　MCP 服务
  - [`jianmi-mcp-server/`](mcp/jianmi-mcp-server/)　简秘 MCP 服务端
- [`skills/`](skills/)　业务技能
  - [`project-query/`](skills/project-query/)　项目查询
  - [`finance-report/`](skills/finance-report/)　财务报表
  - [`contract-review/`](skills/contract-review/)　合同审阅
  - [`weekly-report/`](skills/weekly-report/)　经营周报
- [`sdk/`](sdk/)　开发工具包
  - [`typescript/`](sdk/typescript/)　TypeScript SDK
  - [`python/`](sdk/python/)　Python SDK
- [`connectors/`](connectors/)　第三方连接器
  - [`feishu/`](connectors/feishu/)　飞书
  - [`dingtalk/`](connectors/dingtalk/)　钉钉
  - [`wecom/`](connectors/wecom/)　企业微信
  - [`workbuddy/`](connectors/workbuddy/)　WorkBuddy
- [`openapi/`](openapi/)　开放接口规范
- [`examples/`](examples/)　合成用例与集成示例
- [`docs/`](docs/)　集成说明与架构图

### 现有契约、示例与测试

| 路径（相对仓库根目录） | 用途 |
| --- | --- |
| [`docs/`](docs/) | [架构图](docs/architecture.svg) 标明工具与企业服务的关系。 |
| [`contracts/`](contracts/) | [本人待办契约](contracts/list_my_tasks.json) 定义工具名、输入与输出字段。 |
| [`examples/`](examples/) | [合成用例](examples/list_my_tasks.json) 包括有效响应和拒绝场景，`valid` 表示数据是否应通过校验。 |
| [`skills/`](skills/) | 按工具分目录存放 Skill 示例。 |
| [`skills/jianmi-my-tasks/`](skills/jianmi-my-tasks/) | [SKILL.md](skills/jianmi-my-tasks/SKILL.md) 约定私聊回复、演练和失败处理。 |
| [`tests/`](tests/) | [test_contract.py](tests/test_contract.py) 验证契约与样例，[test_mcp.py](tests/test_mcp.py) 使用真实本机 MCP 客户端和合成服务。 |

本仓库采用 [Apache License 2.0](LICENSE)。

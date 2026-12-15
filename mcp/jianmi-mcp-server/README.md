# 本机 MCP 本人待办适配器

一个成员和一个企业共用一个独立的 stdio 进程。只注册 [list_my_tasks](../../contracts/list_my_tasks.json)，无监听端口、无共享缓存、无业务写入。每次调用都从 [企业 API](../../openapi/task-counts.json) 获取最新结果。

## 本机验证

使用 Python 3.13，在仓库根目录运行以下命令。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r mcp/jianmi-mcp-server/requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

安装后测试使用本机合成 HTTP 服务和 MCP 客户端，通过标准输入输出实际调用工具，不连接企业。隔离环境可使用企业已审核的离线 Python 依赖包。

## 接入个人助手

将宿主的 MCP 传输设为标准输入输出。命令使用虚拟环境 Python 的绝对路径，参数为本目录 `server.py` 的绝对路径。保持适配器与仓库契约的相对位置。请在受信任宿主的密钥配置中按用户注入下列环境变量。

| 名称 | 设置 |
| --- | --- |
| `JIANMI_ORIGIN` | 例如 `https://jianmi.example.invalid`，仅填写企业 HTTPS 源地址，不带接口路径。测试允许 HTTP 回环 IP。确保 Python 信任企业证书链。 |
| `JIANMI_TOOL_TOKEN` | 企业发给当前成员、允许查询本人待办的个人工具令牌。不能使用管理员密码、浏览器 Cookie 或企业激活码。 |

仅在本人获准的私聊上下文调用 `list_my_tasks({})`。宿主负责区分渠道与身份，禁止群聊、跨账号共享和未经同意的外发。更换企业或账号后退出旧进程，重新注入相应配置。返回值不随跳转，不复用缓存，非预期响应一律退回 `unavailable`。使用前请完成[接入验收](../../docs/本人待办接入设计.md)。

依赖 [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk) 和 [jsonschema](https://github.com/python-jsonschema/jsonschema)。打包分发时一并核对锁定版本及其依赖的许可声明。

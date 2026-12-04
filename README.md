# Port-forwarding-software

把本机一个端口转发到另一台机器端口的 Windows 小工具 GUI 用 C# WinForms 内核有六种语言版本任选

> **免责声明** 这玩意是自己用着顺手写的 不保证安全性与稳定性 转发后的端口会暴露在网络上 用之前先想清楚谁能连进来 后果自负

最早就是自己临时要用 随手写的 能用就行 现在多留几份不同语言的内核当练习

# 第一部分 普通使用者

## 能干什么

假设你有台机器上的服务只能内网访问 想在别处连它 又不想改防火墙

用这个工具在本机开一个端口 所有连到这个端口的数据都会被转到目标地址

```
外部用户 ──→ 本机 8080 ──→ 内网 192.168.1.100:80
```

## 快速上手

1 先装好 .NET 8 然后构建 GUI

```
dotnet build gui/PortForwarder.csproj -c Release
dotnet run --project gui -c Release
```

2 准备至少一个内核 见下面的「内核部署」 最省事的是 C++ 内核 编出来就一个 exe 不依赖运行时

3 打开界面填四个框 选内核 点「启动转发」

4 也可以点「生成 .bat」把启动命令写到桌面 以后双击就能跑

## 界面四个框怎么填

| 字段 | 填什么 | 例子 |
|---|---|---|
| 本机监听地址 | 别人连你哪块网卡 想让所有网卡都能连就填 0.0.0.0 只给本机用填 127.0.0.1 | 0.0.0.0 |
| 本机监听端口 | 转发入口端口 也就是别人访问你时用的端口 | 8080 |
| 目标服务器地址 | 最终要把数据交给谁 | 192.168.1.100 |
| 目标服务器端口 | 目标服务原来的端口 | 80 |

地址只允许字母 数字 点 横线 端口只允许 1 到 65535

## 内核部署

GUI 启动时会把嵌进 exe 的内核解压到 `%TEMP%\PortForwardTool` 这一步是可选的 不部署也能开界面 只是启动对应内核时会提示文件不存在

1 在 `gui/Resources/` 下放这些文件 目录不存在就新建 该目录已加进 .gitignore
   - `node.exe` 从 https://nodejs.org/downloads 下载 win-x64 版 仓库没锁死 Node 版本 选当前 LTS 就行
   - `middle.js` 从 `kernel/middle.js` 复制
   - `forward_kernel.exe` C++ 内核构建产物
   - `python_forward.exe` `go_forward.exe` `rust_forward.exe` `java_forward.exe` 各自构建产物
2 执行 `dotnet publish gui/PortForwarder.csproj -c Release -r win-x64` 会把它们全部嵌进单个 exe

同名的内核文件内容变了 GUI 会自动覆盖旧副本 所以重新构建内核之后不需要手动清 `%TEMP%`

## 命令行模式

```
dotnet run --project gui -c Release -- --kernel node --listen-port 8080 --target-host 127.0.0.1 --target-port 80
```

支持 `--kernel <node|cpp|python|go|rust|java>` 和四个参数选项 未知参数会报错并打印用法 退出码与内核一致

## 常见问题

**启动后马上报退出码 1** 多半是端口被占了 换个监听端口试试 也可能是内核文件没部署

**点了启动没反应 端口也不通** 查一下目标地址和端口对不对 目标机器能不能连

**关掉界面端口还占着** 正常关闭窗口会把 GUI 启动的内核一起结束 用桌面 .bat 手动起的要去关那个控制台窗口

## 许可证

MIT 或 GPL-2.0 任选其一

两份全文分别在 `LICENSE-MIT` 和 `LICENSE` 想用哪份就用哪份 不需要同时遵守

---

想改代码或者自己编内核 看 [DEVELOPER.md](DEVELOPER.md)

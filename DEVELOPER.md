# 第二部分 开发者

只写给改代码的人 普通使用者看 [README.md](README.md)

## 目录结构

```
gui/      C# WinForms 界面 + 命令行模式 生成 .bat 或直接启动内核
kernel/   Node.js 转发内核 middle.js
src/      其余五种语言的转发内核 同一逻辑的独立实现
tests/    冒烟测试
```

## 构建各内核

在仓库根目录执行

| 内核 | 命令 | 产物 |
|---|---|---|
| C++ | `cmake -B build && cmake --build build --config Release` | `build/forward_kernel.exe` |
| Go | `cd src && go build -o go_forward.exe forward.go` | `src/go_forward.exe` |
| Rust | `cd src && cargo build --release` | `src/target/release/rust_forward.exe` |
| Java | `cd src && javac Forward.java && jar cfe java_forward.jar Forward Forward*.class` | `src/java_forward.jar` |
| Python | 无需构建 直接使用 `src/forward.py` | `src/forward.py` |
| Node.js | 无需构建 直接使用 `kernel/middle.js` | `kernel/middle.js` |

GUI 按 `.exe` 名称查找内核 Python 和 Java 内核是脚本或 jar 要嵌进 GUI 得自己打包成 exe 比如 pyinstaller 或 launch4j 或者直接用 C++ Go Rust Node 内核

C++ 依赖 winsock2 只能在 Windows 上构建 其它内核跨平台

## 参数契约

所有内核接受同一套参数 GUI 与 middle.js 都按此调用

- 四参数模式 `<内核> <监听地址> <监听端口> <目标地址> <目标端口>`
- middle.js 额外支持 `--kernel node|cpp --listen-host <地址> --listen-port <端口> --target-host <地址> --target-port <端口>`
- 地址 主机名或 IPv4 C++ 内核只认 IPv4 字面量
- 端口 1-65535
- 出错时内核向 stderr 输出原因并返回非 0 退出码
- C++ Rust Java 内核 accept 连续失败 5 次打印错误后退出 避免监听套接字失效时空转

## 测试与 CI

CI 在 `.github/workflows/ci.yml` 六个 job 分别编译 C# C++ Go Rust Java 与脚本语言 版本号没在仓库里声明的用注释标了 除 C# 外的五个内核每次都跑一次真实转发冒烟

冒烟测试起一个本地回显目标 让内核转发两条连接 双向各约 256 KB 断言字节完全一致 目标先发一行再回显 两个方向都覆盖

```
# 单个可执行文件 监听四元组追加在后面
python tests/smoke.py build/Release/forward_kernel.exe
python tests/smoke.py src/target/release/rust_forward

# 任意启动命令 用 -- 分隔 四元组还是追加在后面
python tests/smoke.py -- python src/forward.py
python tests/smoke.py -- java -cp build/java Forward

# 只认 --flag 的内核 用占位符代替追加
python tests/smoke.py -- node kernel/middle.js --kernel node \
  --listen-host '{listen_host}' --listen-port '{listen_port}' \
  --target-host '{target_host}' --target-port '{target_port}'
```

没给 `--port-base` 时自动挑空闲端口 并行跑不会互相抢端口

## 实现上的取舍

- 六份内核都保留 不做合并 同一逻辑各自独立实现 方便对比不同语言写法
- 默认值与地址校验收敛在 `gui/KernelMap.cs` 与 `kernel/middle.js` 两边规则保持一致
- 内嵌内核解压到 `%TEMP%\PortForwardTool` 内容与目标文件长度或哈希不一致才覆盖 避免升级后还在用旧副本
- 界面启动内核后会等 200ms 检查进程是否秒退 关窗时把内核 Kill 掉 不留端口

## 许可证

MIT 全文见 `LICENSE`

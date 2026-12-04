use std::net::{TcpListener, TcpStream};
use std::thread;
use std::env;

fn forward(mut src: TcpStream, mut dst: TcpStream) {
    let _ = std::io::copy(&mut src, &mut dst);
    // 单向读完就关写端 让对端收到 EOF 而不是一直等
    let _ = dst.shutdown(std::net::Shutdown::Write);
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() != 5 {
        eprintln!("Usage: {} <listen_host> <listen_port> <target_host> <target_port>", args[0]);
        std::process::exit(1);
    }
    let listen_addr = format!("{}:{}", args[1], args[2]);
    let target_addr = format!("{}:{}", args[3], args[4]);

    let listener = match TcpListener::bind(&listen_addr) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("listen {} failed (port already in use?): {}", listen_addr, e);
            std::process::exit(1);
        }
    };
    println!("Rust kernel forwarding: {} -> {}", listen_addr, target_addr);
    let mut accept_failures = 0;
    for stream in listener.incoming() {
        let client = match stream {
            Ok(c) => {
                accept_failures = 0;
                c
            }
            Err(e) => {
                // 监听套接字失效时 incoming 会立刻返回错误 不退出就是 100% CPU 空转
                accept_failures += 1;
                eprintln!("accept failed ({} in a row): {}", accept_failures, e);
                if accept_failures >= 5 {
                    std::process::exit(1);
                }
                continue;
            }
        };
        let addr = target_addr.clone();
        thread::spawn(move || {
            if let Ok(target) = TcpStream::connect(&addr) {
                let c = match client.try_clone() {
                    Ok(c) => c,
                    Err(_) => return,
                };
                let t = match target.try_clone() {
                    Ok(t) => t,
                    Err(_) => return,
                };
                thread::spawn(move || forward(c, t)); // 客户端 -> 目标
                forward(target, client); // 目标 -> 客户端
            }
        });
    }
}

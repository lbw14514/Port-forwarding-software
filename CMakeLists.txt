cmake_minimum_required(VERSION 3.15)
project(PortForwarderKernels CXX)

# 产物名 forward_kernel.exe 要与 GUI 和 middle.js 对上
add_executable(forward_kernel src/forward_kernel_win.cpp)

target_link_libraries(forward_kernel PRIVATE ws2_32)

set_target_properties(forward_kernel PROPERTIES
    CXX_STANDARD 11
    CXX_STANDARD_REQUIRED ON
    CXX_EXTENSIONS OFF)

if(MSVC)
    target_compile_options(forward_kernel PRIVATE /W4)
else()
    # -static 让 exe 能直接丢进 gui/Resources 不依赖 MinGW 运行库
    target_compile_options(forward_kernel PRIVATE -static -Wall -Wextra)
    target_link_options(forward_kernel PRIVATE -static)
endif()

cmake_minimum_required(VERSION 3.28)
project(app LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# 默认 Debug：带 -g 调试符号，Termdebug / gdb 才能按源码行下断点
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Debug CACHE STRING "Build type" FORCE)
endif()

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# 开启 CMake 实验性 std 模块支持 (Clang + libstdc++)
set(CMAKE_EXPERIMENTAL_CXX_IMPORT_STD "0eabda66-ee2c-4014-a488-8b7c75dafb91")
set(CMAKE_CXX_SCAN_FOR_MODULES ON)

add_executable(app
    src/main.cpp
    modules/hello_impl.cpp
)

# 模块接口单元必须放进 CXX_MODULES FILE_SET，CMake 才会扫描/编译模块
target_sources(app PRIVATE
    FILE_SET CXX_MODULES
    BASE_DIRS modules
    FILES modules/hello.cppm
)

target_include_directories(app PRIVATE include)
target_compile_options(app PRIVATE -Wall -Wextra -Wpedantic)

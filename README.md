# 运维Agent

智能后端项目构建打包工具

## 功能

- 自动识别项目类型（Java Maven/Node.js/Python/Go等）
- LLM智能分析项目架构
- 自动安装所需工具（JDK/Maven/Node.js等）
- 自动构建打包
- 日志记录

## 环境准备

1. 安装 Python 3.x
2. 配置 API Key:
   ```
   复制 key.properties.example 为 key.properties
   在 key.properties 中填入你的 MiniMax API Key
   ```

## 使用方法

```cmd
# 方式1: 一键启动（自动安装Python）
双击 install-and-build.bat

# 方式2: 直接运行
python build.py
```

输入后端项目路径后，工具会自动完成：
1. 检查项目
2. LLM分析架构
3. 安装工具
4. 构建打包

## 日志

构建日志保存在 `build.log`

## 输出

构建产物在项目的 `target/` 目录

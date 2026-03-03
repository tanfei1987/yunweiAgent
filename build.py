#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
运维Agent - 智能构建打包工具
功能：
1. 用户输入项目路径
2. LLM分析项目架构
3. 自动安装所需工具
4. 执行构建并返回结果
"""

import os
import sys
import subprocess
import re
import shutil
import tempfile
import json
import requests
from datetime import datetime
from pathlib import Path

CONFIG_FILE = "config.properties"
LOG_FILE = "build.log"

MINIMAX_API_KEY = None
MINIMAX_BASE_URL = "https://api.minimax.chat/v1"

def load_api_key():
    """从密钥文件加载API Key"""
    global MINIMAX_API_KEY
    
    key_file = "key.properties"
    if os.path.exists(key_file):
        with open(key_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith('MINIMAX_API_KEY='):
                    MINIMAX_API_KEY = line.split('=', 1)[1].strip()
                    if MINIMAX_API_KEY and MINIMAX_API_KEY != "你的API密钥":
                        return True
    
    return False

def check_api_key():
    """检查API Key是否存在"""
    global MINIMAX_API_KEY
    
    if MINIMAX_API_KEY:
        return True
    
    if load_api_key():
        return True
    
    print("[错误] 未配置 MiniMax API Key")
    print("请创建 key.properties 文件，填写:")
    print("  MINIMAX_API_KEY=你的API密钥")
    sys.exit(1)

def log(message):
    """同时输出到控制台和日志文件"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {message}"
    print(message)
    
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_line + "\n")

def log_section(title):
    """输出分隔标题"""
    log("")
    log("=" * 60)
    log(title)
    log("=" * 60)

def call_llm(prompt, system_prompt="你是一个专业的运维助手，负责分析项目架构。"):
    """调用MiniMax LLM分析项目"""
    log("[INFO] 调用MiniMax LLM分析项目...")
    
    url = f"{MINIMAX_BASE_URL}/text/chatcompletion_v2"
    
    headers = {
        "Authorization": f"Bearer {MINIMAX_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "MiniMax-M2.5",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        result = response.json()
        
        if "choices" in result and len(result["choices"]) > 0:
            log("[OK] LLM调用成功")
            return result["choices"][0]["message"]["content"]
        else:
            log(f"[警告] LLM返回异常: {result}")
            return None
    except Exception as e:
        log(f"[错误] LLM调用失败: {e}")
        return None

def analyze_with_llm(project_path):
    """使用LLM深度分析项目架构"""
    log("[INFO] 正在使用LLM分析项目架构...")
    
    pom_path = os.path.join(project_path, 'pom.xml')
    package_json = os.path.join(project_path, 'package.json')
    
    project_files = []
    
    if os.path.exists(pom_path):
        with open(pom_path, 'r', encoding='utf-8') as f:
            content = f.read()[:8000]
        project_files.append(f"pom.xml内容:\n{content}")
        log("[INFO] 读取 pom.xml")
    
    if os.path.exists(package_json):
        with open(package_json, 'r', encoding='utf-8') as f:
            content = f.read()[:5000]
        project_files.append(f"package.json内容:\n{content}")
        log("[INFO] 读取 package.json")
    
    if not project_files:
        log("[警告] 未找到项目配置文件")
        return None
    
    files_info = "\n\n".join(project_files)
    
    prompt = f"""请分析以下项目代码，告诉我：
1. 项目类型（Java Maven/Node.js/Python/Go等）
2. 使用的框架（Spring Boot/Django/Express等）
3. 需要的构建工具和版本
4. 需要的运行环境（JDK版本等）
5. 依赖的主要技术栈

项目文件内容：
{files_info}

请用JSON格式返回分析结果：
{{
    "project_type": "项目类型",
    "framework": "框架名称和版本",
    "build_tool": "构建工具",
    "java_version": "需要的JDK版本",
    "dependencies": ["主要依赖1", "主要依赖2"]
}}"""

    result = call_llm(prompt)
    
    if result:
        try:
            json_match = re.search(r'\{.*\}', result, re.DOTALL)
            if json_match:
                project_info = json.loads(json_match.group())
                log("[OK] LLM分析完成")
                return project_info
        except json.JSONDecodeError:
            log(f"[警告] LLM返回格式异常，尝试解析...")
            log(result)
    
    return None

JAVA_VERSION_MAP = {
    "1.8": "8",
    "8": "8",
    "11": "11",
    "17": "17",
    "21": "21",
}

TOOL_VERSIONS = {
    "jdk": {
        "17": "https://download.oracle.com/java/17/archive/jdk-17.0.12_windows-x64_bin.exe",
        "21": "https://download.oracle.com/java/21/archive/jdk-21.0.2_windows-x64_bin.exe",
    },
    "maven": "https://dlcdn.apache.org/maven/maven-3/3.9.9/binaries/apache-maven-3.9.9-bin.zip",
    "python": "https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe",
}

def print_header():
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write("")
    
    log("=" * 60)
    log("         运维Agent - 智能构建打包工具")
    log("=" * 60)
    log("")

def check_command(cmd):
    """检查命令是否存在"""
    result = subprocess.run(f"where {cmd}", shell=True, capture_output=True)
    return result.returncode == 0

def get_installed_version(cmd):
    """获取已安装工具版本"""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if "java" in cmd.lower():
            match = re.search(r'(\d+\.\d+\.\d+)', result.stdout + result.stderr)
            if match:
                return match.group(1)
        return result.stdout.split('\n')[0] if result.stdout else None
    except:
        return None

def install_jdk(version):
    """安装JDK"""
    log(f"[INFO] 正在安装 JDK {version}...")
    
    url = TOOL_VERSIONS["jdk"].get(str(version))
    if not url:
        log(f"[错误] 不支持 JDK {version}")
        return False
    
    installer = os.path.join(tempfile.gettempdir(), f"jdk-{version}.exe")
    
    try:
        log(f"[INFO] 下载 JDK {version}...")
        subprocess.run(f'powershell -Command "Invoke-WebRequest -Uri \'{url}\' -OutFile \'{installer}\'"', 
                      shell=True, check=True)
        
        log(f"[INFO] 安装 JDK (请等待)...")
        subprocess.run(f'"{installer}" /s ADDLOCAL="ToolsFeature,SourceFeature,PublicjreFeature"', 
                      shell=True, check=True)
        
        os.remove(installer)
        log(f"[OK] JDK {version} 安装完成")
        return True
    except Exception as e:
        log(f"[错误] JDK安装失败: {e}")
        return False

def install_maven():
    """安装Maven"""
    log("[INFO] 正在安装 Maven 3.9.9...")
    
    zip_file = os.path.join(tempfile.gettempdir(), "maven.zip")
    install_dir = r"C:\Program Files\apache-maven-3.9.9"
    
    try:
        log("[INFO] 下载 Maven...")
        subprocess.run(f'powershell -Command "Invoke-WebRequest -Uri \'{TOOL_VERSIONS["maven"]}\' -OutFile \'{zip_file}\'"', 
                      shell=True, check=True)
        
        log("[INFO] 解压 Maven...")
        subprocess.run(f'powershell -Command "Expand-Archive -Path \'{zip_file}\' -DestinationPath \'C:\\Program Files\' -Force"', 
                      shell=True, check=True)
        
        os.remove(zip_file)
        log(f"[OK] Maven 安装完成: {install_dir}")
        return True
    except Exception as e:
        log(f"[错误] Maven安装失败: {e}")
        return False

def install_python():
    """安装Python"""
    log("[INFO] 正在安装 Python 3.12...")
    
    installer = os.path.join(tempfile.gettempdir(), "python-installer.exe")
    
    try:
        log("[INFO] 下载 Python...")
        subprocess.run(f'powershell -Command "Invoke-WebRequest -Uri \'{TOOL_VERSIONS["python"]}\' -OutFile \'{installer}\'"', 
                      shell=True, check=True)
        
        log("[INFO] 安装 Python...")
        subprocess.run(f'"{installer}" /quiet InstallAllUsers=1 PrependPath=1', 
                      shell=True, check=True)
        
        os.remove(installer)
        log("[OK] Python 安装完成")
        return True
    except Exception as e:
        log(f"[错误] Python安装失败: {e}")
        return False

def analyze_project_with_llm(project_path):
    """使用LLM分析项目架构"""
    log("[INFO] 正在分析项目架构...")
    
    llm_result = analyze_with_llm(project_path)
    
    if llm_result:
        log("[OK] LLM分析完成")
        return llm_result
    
    log("[INFO] LLM分析失败，回退到本地解析...")
    
    pom_path = os.path.join(project_path, 'pom.xml')
    package_json = os.path.join(project_path, 'package.json')
    build_gradle = os.path.join(project_path, 'build.gradle')
    go_mod = os.path.join(project_path, 'go.mod')
    
    project_info = {
        "type": "unknown",
        "build_tool": None,
        "java_version": "8",
        "dependencies": [],
    }
    
    # 读取pom.xml
    if os.path.exists(pom_path):
        with open(pom_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        artifact_ids = re.findall(r'<artifactId>(.*?)</artifactId>', content)
        versions = re.findall(r'<version>(.*?)</version>', content)
        
        spring_boot_version = re.search(r'<spring-boot\.version>(.*?)</spring-boot\.version>', content)
        java_version = re.search(r'<java\.version>(.*?)</java\.version>', content)
        
        project_info["type"] = "Java Maven"
        project_info["build_tool"] = "maven"
        project_info["artifact_id"] = artifact_ids[1] if len(artifact_ids) > 1 else (artifact_ids[0] if artifact_ids else "app")
        project_info["version"] = versions[1] if len(versions) > 1 else (versions[0] if versions else "1.0.0")
        project_info["java_version"] = java_version.group(1) if java_version else "8"
        
        if spring_boot_version:
            project_info["spring_boot_version"] = spring_boot_version.group(1)
        
        return project_info
    
    # 读取package.json
    if os.path.exists(package_json):
        import json
        with open(package_json, 'r', encoding='utf-8') as f:
            pkg = json.load(f)
        
        project_info["type"] = "Node.js"
        project_info["build_tool"] = "npm"
        project_info["artifact_id"] = pkg.get("name", "app")
        project_info["version"] = pkg.get("version", "1.0.0")
        return project_info
    
    # Gradle
    if os.path.exists(build_gradle):
        project_info["type"] = "Java Gradle"
        project_info["build_tool"] = "gradle"
        return project_info
    
    # Go
    if os.path.exists(go_mod):
        project_info["type"] = "Go"
        project_info["build_tool"] = "go"
        return project_info
    
    return project_info

def check_and_install_tools(project_info):
    """检查并安装所需工具"""
    project_type = project_info.get("project_type", project_info.get("type", ""))
    
    log("")
    log_section("[INFO] 检查环境工具...")
    
    tools_needed = []
    
    if "Java" in project_type:
        java_ver = project_info.get("java_version", "8")
        
        if not check_command("java"):
            log("[INFO] 需要安装 JDK")
            tools_needed.append(("jdk", java_ver))
        else:
            log("[OK] Java 已安装")
        
        if not check_command("mvn"):
            log("[INFO] 需要安装 Maven")
            tools_needed.append(("maven", None))
        else:
            log("[OK] Maven 已安装")
    
    if "Node.js" in project_type:
        if not check_command("node"):
            tools_needed.append(("node", None))
        if not check_command("npm"):
            tools_needed.append(("npm", None))
    
    if project_type == "Python":
        if not check_command("python"):
            tools_needed.append(("python", None))
    
    if not tools_needed:
        log("[OK] 所有工具已安装")
        return True
    
    log(f"[INFO] 需要安装: {[t[0] for t in tools_needed]}")
    
    for tool, version in tools_needed:
        if tool == "jdk":
            install_jdk(version)
        elif tool == "maven":
            install_maven()
        elif tool == "python":
            install_python()
    
    return True

def build_project(project_path, project_info):
    """执行项目构建"""
    log("")
    log_section("[INFO] 开始构建项目...")
    
    os.chdir(project_path)
    
    build_tool = project_info.get("build_tool", "").lower()
    
    if "maven" in build_tool:
        cmd = "mvn clean package -DskipTests"
    elif build_tool == "gradle":
        cmd = "gradle clean build -x test"
    elif build_tool == "npm":
        cmd = "npm run build"
    elif build_tool == "go":
        cmd = "go build -o app"
    else:
        log("[错误] 未知的构建工具")
        return False
    
    log(f"[INFO] 执行命令: {cmd}")
    
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    log(result.stdout)
    if result.stderr:
        log(f"警告: {result.stderr}")
    
    return result.returncode == 0

def find_output_file(project_path, project_info):
    """查找构建产物"""
    artifact_id = project_info.get("artifact_id", "app")
    version = project_info.get("version", "1.0.0")
    
    target_dir = os.path.join(project_path, "target")
    if os.path.exists(target_dir):
        for file in os.listdir(target_dir):
            if file.startswith(artifact_id) and file.endswith(".jar"):
                if "-sources" not in file and "-javadoc" not in file:
                    return os.path.join(target_dir, file), file
    
    return None, None

def main():
    check_api_key()
    
    print_header()
    
    if len(sys.argv) > 1:
        project_path = sys.argv[1].strip().strip('"')
    else:
        project_path = input("请输入后端项目路径: ").strip().strip('"')
    
    if not project_path:
        log("[错误] 项目路径不能为空")
        sys.exit(1)
    
    log(f"\n[INFO] 检查项目: {project_path}")
    
    if not os.path.exists(project_path):
        log(f"[错误] 项目路径不存在: {project_path}")
        sys.exit(1)
    
    pom_path = os.path.join(project_path, 'pom.xml')
    package_json = os.path.join(project_path, 'package.json')
    
    if not os.path.exists(pom_path) and not os.path.exists(package_json):
        log(f"[错误] 不是有效的项目目录 (未找到pom.xml或package.json)")
        sys.exit(1)
    
    log("[OK] 项目存在")
    
    project_info = analyze_project_with_llm(project_path)
    
    log("")
    log_section("[项目架构分析结果]")
    log(f"项目类型: {project_info.get('project_type', project_info.get('type', 'Unknown'))}")
    log(f"构建工具: {project_info.get('build_tool', 'N/A')}")
    log(f"框架:     {project_info.get('framework', project_info.get('spring_boot_version', 'N/A'))}")
    log(f"项目名称: {project_info.get('artifact_id', 'N/A')}")
    log(f"版本号:   {project_info.get('version', 'N/A')}")
    if "java_version" in project_info:
        log(f"Java版本: {project_info['java_version']}")
    if "dependencies" in project_info:
        deps = project_info.get('dependencies', [])
        if deps:
            log(f"主要依赖: {', '.join(deps[:3])}")
    log("")
    
    check_and_install_tools(project_info)
    
    success = build_project(project_path, project_info)
    
    if success:
        log("")
        log_section("[构建成功!]")
        
        output_file, output_name = find_output_file(project_path, project_info)
        if output_file:
            size = os.path.getsize(output_file) / 1024 / 1024
            log(f"输出文件: {output_file}")
            log(f"文件大小: {size:.2f} MB")
        
        log("")
        log("日志已保存到: build.log")
    else:
        log("\n[错误] 构建失败!")
        sys.exit(1)

if __name__ == "__main__":
    main()

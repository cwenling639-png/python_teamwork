"""双击启动脚本的入口：准备独立环境，再运行 Streamlit。"""
import os
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parent
    os.chdir(root)
    if sys.version_info < (3, 10):
        print("需要 Python 3.10 或更新版本。")
        return 1
    executable = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    try:
        if not executable.exists():
            print("首次运行：正在创建独立的 Python 环境……", flush=True)
            subprocess.run([sys.executable, "-m", "venv", str(root / ".venv")], check=True)
        check = subprocess.run([str(executable), "-c",
            "import streamlit; assert tuple(map(int, streamlit.__version__.split('.')[:2])) >= (1, 50)"], capture_output=True)
        if check.returncode:
            print("首次运行：正在安装页面运行依赖，请保持联网……", flush=True)
            subprocess.run([str(executable), "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        print("系统正在启动。请保留这个窗口，关闭它即可停止服务。", flush=True)
        return subprocess.call([str(executable), "-m", "streamlit", "run", "main.py",
                                "--server.address=127.0.0.1", "--browser.gatherUsageStats=false"])
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"启动没有成功：{exc}\n请检查 Python 是否安装、网络是否正常，再重试。")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

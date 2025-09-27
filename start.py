#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键启动脚本
"""

import os
import sys
import subprocess
from pathlib import Path

def check_requirements():
    """检查依赖是否安装"""
    try:
        import pybaiduphoto
        import browser_cookie3
        import tqdm
        return True
    except ImportError:
        return False

def install_requirements():
    """安装依赖"""
    print("正在安装依赖包...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        return True
    except subprocess.CalledProcessError:
        return False

def main():
    """主函数"""
    print("🚀 百度网盘照片同步程序启动器")
    print("=" * 50)
    
    # 检查依赖
    if not check_requirements():
        print("❌ 依赖包未安装")
        if input("是否自动安装依赖? (y/n): ").lower() == 'y':
            if install_requirements():
                print("✅ 依赖安装成功")
            else:
                print("❌ 依赖安装失败，请手动运行: pip install -r requirements.txt")
                return
        else:
            print("请手动运行: pip install -r requirements.txt")
            return
    
    # 创建必要目录
    Path("photo").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    
    # 选择运行模式
    print("\n请选择运行模式:")
    print("1. 完整模式 (推荐)")
    print("2. 简化模式")
    print("3. 查看帮助")
    
    choice = input("请输入选择 (1/2/3): ").strip()
    
    if choice == "1":
        print("\n启动完整模式...")
        os.system("python photo_sync.py")
    elif choice == "2":
        print("\n启动简化模式...")
        os.system("python simple_sync.py")
    elif choice == "3":
        print("\n帮助信息:")
        with open("README.md", "r", encoding="utf-8") as f:
            content = f.read()
            # 显示部分帮助信息
            lines = content.split('\n')
            for line in lines[:30]:  # 显示前30行
                print(line)
    else:
        print("无效选择")

if __name__ == "__main__":
    main()
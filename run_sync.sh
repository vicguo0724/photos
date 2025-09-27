#!/bin/bash
echo "启动百度网盘照片同步程序..."

# 激活虚拟环境（如果存在）
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 运行同步程序
python photo_sync.py

# 等待用户输入
read -p "按任意键继续..."
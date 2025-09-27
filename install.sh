#!/bin/bash
echo "正在安装百度网盘照片同步程序..."

# 创建虚拟环境（可选）
echo "创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 安装依赖
echo "安装依赖包..."
pip install -r requirements.txt

# 创建必要的目录
echo "创建目录结构..."
mkdir -p photo logs

echo "安装完成！"
echo "使用方法："
echo "1. 确保已登录百度网盘网页版"
echo "2. 运行: python photo_sync.py"
echo "3. 或者运行: ./run_sync.sh"
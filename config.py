#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置文件
"""

# 下载设置
DOWNLOAD_CONFIG = {
    # 下载目录
    'download_dir': 'photo',
    
    # 日志目录
    'log_dir': 'logs',
    
    # 最大下载数量 (-1表示全部)
    'max_items': -1,
    
    # 是否重试失败的下载
    'retry_failed': True,
    
    # 下载超时时间（秒）
    'download_timeout': 300,
    
    # 并发下载线程数量（默认为5）
    'max_workers': 5,
    
    # 自动清理失败记录的间隔（天）
    'cleanup_interval_days': 30,
}

# 日志设置
LOGGING_CONFIG = {
    'level': 'INFO',  # DEBUG, INFO, WARNING, ERROR
    'format': '%(asctime)s - %(levelname)s - %(message)s',
    'date_format': '%Y-%m-%d %H:%M:%S'
}

# API设置
API_CONFIG = {
    # 浏览器类型：chrome, firefox, edge, safari
    'browser': 'chrome',
    
    # 代理设置（如果需要）
    'proxies': None,  # 例如: {"https": "socks5://127.0.0.1:1080"}
    
    # 请求重试次数
    'max_retries': 3,
    
    # 重试间隔（秒）
    'retry_delay': 5,
}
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
    
    # 单个文件下载的并发线程数量（默认为5）
    'max_workers': 5,
    
    # ZIP批量下载的并发线程数量（默认为3，避免过多并发导致服务器限制）
    'zip_max_workers': 3,
    
    # 是否使用待下载缓存
    'use_cache': True,
    
    # 是否使用ZIP批量下载
    'use_zip': True,
    
    # ZIP批量下载的批次大小
    'zip_batch_size': 50,
    
    # 自动清理失败记录的间隔（天）
    'cleanup_interval_days': 30,
    
    # 自动清理隐藏文件
    'cleanup_hidden_files': True,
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
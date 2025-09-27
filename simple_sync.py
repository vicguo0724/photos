#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版照片同步程序
"""

import os
import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from photo_sync import PhotoSync
    import config
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("请先运行: pip install -r requirements.txt")
    sys.exit(1)

def simple_sync():
    """简化版同步程序"""
    try:
        # 导入配置
        from config import DOWNLOAD_CONFIG
        
        # 创建同步器实例
        sync = PhotoSync(
            download_dir=DOWNLOAD_CONFIG['download_dir'],
            log_dir=DOWNLOAD_CONFIG['log_dir'],
            max_workers=DOWNLOAD_CONFIG['max_workers'],
            zip_max_workers=DOWNLOAD_CONFIG.get('zip_max_workers', 3)
        )
        
        # 开始同步
        sync.sync_photos(
            max_items=DOWNLOAD_CONFIG['max_items'],
            retry_failed=DOWNLOAD_CONFIG['retry_failed'],
            use_cache=DOWNLOAD_CONFIG['use_cache'],
            use_zip=DOWNLOAD_CONFIG['use_zip'],
            zip_batch_size=DOWNLOAD_CONFIG['zip_batch_size']
        )
        
    except Exception as e:
        print(f"同步失败: {e}")

if __name__ == "__main__":
    simple_sync()
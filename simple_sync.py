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

def main():
    """简化版主函数"""
    print("=" * 50)
    print("百度网盘照片同步程序")
    print("=" * 50)
    
    try:
        # 创建同步器（使用配置中的线程数）
        sync = PhotoSync(
            download_dir=config.DOWNLOAD_CONFIG['download_dir'],
            log_dir=config.DOWNLOAD_CONFIG['log_dir'],
            max_workers=config.DOWNLOAD_CONFIG['max_workers']
        )
        
        # 显示状态
        status = sync.get_sync_status()
        print("\n📊 当前状态:")
        for key, value in status.items():
            if value:
                print(f"   {key}: {value}")
        
        # 确认开始
        print(f"\n🚀 准备开始同步（使用 {config.DOWNLOAD_CONFIG['max_workers']} 个线程）...")
        input("按回车键开始同步 (Ctrl+C 取消): ")
        
        # 开始同步
        print("\n⏳ 正在同步照片...")
        sync.sync_photos(
            max_items=config.DOWNLOAD_CONFIG['max_items'],
            retry_failed=config.DOWNLOAD_CONFIG['retry_failed']
        )
        
        # 显示结果
        final_status = sync.get_sync_status()
        print("\n✅ 同步完成!")
        print("📈 最终状态:")
        for key, value in final_status.items():
            if value:
                print(f"   {key}: {value}")
                
    except KeyboardInterrupt:
        print("\n❌ 用户取消操作")
    except Exception as e:
        print(f"\n💥 发生错误: {e}")
        print("请检查网络连接和浏览器登录状态")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
百度网盘照片批量下载同步程序
支持增量下载、进度显示、失败重试、多线程下载、ZIP批量下载等功能
"""

import os
import json
import time
import logging
import threading
import zipfile
import requests
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import browser_cookie3
from pybaiduphoto import API,OnlineItem

class PhotoSync:
    def __init__(self, download_dir="photo", log_dir="logs", max_workers=5, zip_max_workers=3):
        """
        初始化同步程序
        
        Args:
            download_dir: 下载目录
            log_dir: 日志目录
            max_workers: 单个文件下载的最大线程数
            zip_max_workers: ZIP批量下载的最大线程数
        """
        self.download_dir = Path(download_dir)
        self.log_dir = Path(log_dir)
        self.max_workers = max_workers
        self.zip_max_workers = zip_max_workers
        
        # 创建目录
        self.download_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)
        
        # 设置日志
        self._setup_logging()
        
        # 状态文件路径
        self.status_file = self.log_dir / "sync_status.json"
        self.failed_file = self.log_dir / "failed_items.json"
        
        # 线程锁，用于保护状态文件的并发写入
        self.status_lock = threading.Lock()
        self.failed_lock = threading.Lock()
        
        # 加载状态
        self.sync_status = self._load_status()
        
        # 初始化API
        self.api = self._init_api()
        
    def _setup_logging(self):
        """设置日志系统"""
        log_file = self.log_dir / f"photo_sync_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def _init_api(self):
        """初始化百度相册API"""
        try:
            # 从浏览器获取cookies
            cookies = browser_cookie3.chrome()
            api = API(cookies=cookies)
            self.logger.info("API初始化成功")
            return api
        except Exception as e:
            self.logger.error(f"API初始化失败: {e}")
            raise
    
    def _load_status(self):
        """加载同步状态"""
        if self.status_file.exists():
            try:
                with open(self.status_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.warning(f"加载状态文件失败: {e}")
        
        # 默认状态
        return {
            "last_sync_time": None,
            "downloaded_items": {},
            "total_downloaded": 0,
            "last_successful_sync": None,
            "pending_items": {}  # 新增：待下载项目缓存
        }
    
    def _save_status(self):
        """保存同步状态（线程安全）"""
        with self.status_lock:
            try:
                # 创建临时文件，避免写入过程中程序崩溃导致文件损坏
                temp_file = self.status_file.with_suffix('.tmp')
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(self.sync_status, f, indent=2, ensure_ascii=False)
                # 原子性替换文件
                temp_file.replace(self.status_file)
            except Exception as e:
                self.logger.error(f"保存状态文件失败: {e}")

    
    def _load_failed_items(self):
        """加载失败的项目"""
        if self.failed_file.exists():
            try:
                with open(self.failed_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.warning(f"加载失败记录文件失败: {e}")
        return {}
    
    def _save_failed_items(self, failed_items):
        """保存失败的项目（线程安全）"""
        with self.failed_lock:
            try:
                # 创建临时文件，避免写入过程中程序崩溃导致文件损坏
                temp_file = self.failed_file.with_suffix('.tmp')
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(failed_items, f, indent=2, ensure_ascii=False)
                # 原子性替换文件
                temp_file.replace(self.failed_file)
            except Exception as e:
                self.logger.error(f"保存失败记录文件失败: {e}")
    
    def get_all_photos(self, max_items=-1, use_cache=True):
        """获取所有照片和视频（分页获取，显示进度）"""
        # 如果使用缓存且缓存存在，直接返回缓存
        if use_cache and 'pending_items' in self.sync_status and self.sync_status['pending_items']:
            self.logger.info("使用缓存中的待下载照片列表")
            # 将缓存中的项目信息转换为实际的项目对象
            cached_items = []
            for item_id, item_info in self.sync_status['pending_items'].items():
                # 创建一个简单的对象来模拟项目对象
                cached_items.append(OnlineItem(item_info,self.api.req))
            
            self.logger.info(f"从缓存中加载了 {len(cached_items)} 个待下载项目")
            return cached_items
        
        self.logger.info("开始获取照片列表...")
        
        all_items = []
        cursor = None
        page = 1
        total_items = 0
        
        with tqdm(desc="获取照片列表", unit="页") as pbar:
            while True:
                try:
                    # 获取当前页数据
                    if cursor:
                        page_data = self.api.get_self_1page(typeName='Item', cursor=cursor)
                    else:
                        page_data = self.api.get_self_1page(typeName='Item')
                    
                    items = page_data.get('items', [])
                    total_items += len(items)
                    
                    # 显示当前页信息
                    self.logger.info(f"第 {page} 页获取到 {len(items)} 个项目，累计 {total_items} 个")
                    pbar.set_postfix({
                        '当前页': page,
                        '本页项目': len(items),
                        '累计项目': total_items
                    })
                    
                    # 添加到总列表
                    all_items.extend(items)
                    
                    # 检查是否还有下一页
                    if not page_data.get('has_more', False):
                        self.logger.info(f"照片列表获取完成，共 {page} 页，{total_items} 个项目")
                        break
                    
                    # 获取下一页游标
                    cursor = page_data.get('cursor')
                    page += 1
                    pbar.update(1)
                    
                    # 检查是否达到最大数量限制
                    if max_items > 0 and total_items >= max_items:
                        self.logger.info(f"达到最大数量限制 {max_items}，停止获取")
                        all_items = all_items[:max_items]
                        break
                        
                except Exception as e:
                    self.logger.error(f"获取第 {page} 页照片列表失败: {e}")
                    break
        
        self.logger.info(f"成功获取 {len(all_items)} 个媒体文件")
        return all_items
    
    def get_item_info(self, item):
        """获取项目信息"""
        try:
            info = item.info
            return {
                'fsid': info.get('fsid'),
                'path': info.get('path'),
                'md5': info.get('md5'),
                'filename': os.path.basename(info.get('path', '')),
                'size': info.get('size', 0),
                'create_time': info.get('ctime'),
                'modify_time': info.get('mtime')
            }
        except Exception as e:
            self.logger.warning(f"获取项目信息失败: {e}")
            return None
    
    def should_download(self, item_info):
        """判断是否需要下载"""
        if not item_info:
            return False
        
        item_id = item_info['fsid']
        # 检查是否已经成功下载
        if str(item_id) in self.sync_status['downloaded_items']:
            return False
        
        return True
    
    def download_item(self, item, item_info, failed_items):
        """下载单个项目（线程安全）"""
        try:
            # 创建下载目录
            self.download_dir.mkdir(exist_ok=True)
            
            # 下载文件
            item.download(DirPath=str(self.download_dir))
            
            # 验证文件
            file_path = self.download_dir / item_info['filename']
            if file_path.exists() and file_path.stat().st_size == item_info['size']:
                # 记录成功下载（实时保存）
                with self.status_lock:
                    self.sync_status['downloaded_items'][item_info['fsid']] = {
                        'filename': item_info['filename'],
                        'size': item_info['size'],
                        'download_time': datetime.now().isoformat(),
                        'path': item_info['path']
                    }
                    self.sync_status['total_downloaded'] += 1
                
                # 实时保存状态
                self._save_status()
                
                # 从失败记录中移除
                if item_info['fsid'] in failed_items:
                    with self.failed_lock:
                        if item_info['fsid'] in failed_items:
                            del failed_items[item_info['fsid']]
                            self._save_failed_items(failed_items)
                
                # 从待下载缓存中移除
                if 'pending_items' in self.sync_status and item_info['fsid'] in self.sync_status['pending_items']:
                    with self.status_lock:
                        if item_info['fsid'] in self.sync_status['pending_items']:
                            del self.sync_status['pending_items'][item_info['fsid']]
                            self._save_status()
                
                return True, item_info['filename']
            else:
                raise Exception("文件下载不完整")
                
        except Exception as e:
            self.logger.error(f"下载失败 {item_info['filename']}: {e}")
            
            # 记录失败（实时保存）
            with self.failed_lock:
                failed_items[item_info['fsid']] = {
                    'filename': item_info['filename'],
                    'error_time': datetime.now().isoformat(),
                    'path': item_info['path'],
                    'error': str(e)
                }
                self._save_failed_items(failed_items)
            
            return False, item_info['filename']
    
    def download_zip_batch(self, items, batch_size=50):
        """使用ZIP批量下载（多线程版本）"""
        self.logger.info(f"开始ZIP批量下载，每组 {batch_size} 个文件，使用 {self.zip_max_workers} 个线程")
        
        # 分批处理
        batches = []
        for i in range(0, len(items), batch_size):
            batch_items = items[i:i + batch_size]
            batches.append(batch_items)
        
        success_count = 0
        failed_count = 0
        
        # 使用多线程处理每个批次
        with ThreadPoolExecutor(max_workers=self.zip_max_workers) as executor:
            # 提交所有批次下载任务
            future_to_batch = {
                executor.submit(self._download_single_zip_batch, batch_items, batch_number): (batch_items, batch_number)
                for batch_number, batch_items in enumerate(batches, 1)
            }
            
            # 使用进度条显示下载进度
            with tqdm(total=len(batches), desc="ZIP批次下载进度") as pbar:
                for future in as_completed(future_to_batch):
                    batch_items, batch_number = future_to_batch[future]
                    try:
                        batch_success, batch_failed = future.result()
                        success_count += batch_success
                        failed_count += batch_failed
                        pbar.set_postfix({
                            '成功': success_count,
                            '失败': failed_count,
                            '当前批次': batch_number
                        })
                    except Exception as e:
                        failed_count += len(batch_items)
                        self.logger.error(f"批次 {batch_number} 下载异常: {e}")
                    
                    pbar.update(1)
        
        return success_count, failed_count
    
    def _download_single_zip_batch(self, batch_items, batch_number):
        """下载单个ZIP批次（线程安全）"""
        success_count = 0
        failed_count = 0
        
        try:
            # 获取批量下载链接
            zip_name = f"batch_{batch_number}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
            download_url = self.api.get_batchDownloadLink(batch_items, zipname=zip_name)
            
            if not download_url:
                raise Exception("获取下载链接失败")
            
            self.logger.info(f"下载批次 {batch_number} 的ZIP文件: {download_url}")
            
            # 下载ZIP文件
            response = requests.get(download_url, stream=True)
            response.raise_for_status()
            
            zip_path = self.download_dir / zip_name
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            # 解压ZIP文件
            self.logger.info(f"解压批次 {batch_number} 的ZIP文件: {zip_path}")

            batch_temp_dir = self.download_dir / f"batch_zip_temp_{batch_number}"
            batch_temp_dir.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(batch_temp_dir)
            
            # 从临时目录移动文件到目标目录，不要文件夹结构，只要文件
            for file in batch_temp_dir.rglob('*'):
                if file.is_file():
                    target_path = self.download_dir / file.name
                    # 如果文件已存在，先删除
                    if target_path.exists():
                        target_path.unlink()
                    file.rename(target_path)
            
            # 删除临时目录
            import shutil
            shutil.rmtree(batch_temp_dir, ignore_errors=True)
            
            # 验证解压的文件
            extracted_files = []
            for item in batch_items:
                item_info = self.get_item_info(item)
                if item_info:
                    file_path = self.download_dir / item_info['filename']
                    if file_path.exists():
                        extracted_files.append(item_info['filename'])
                        # 记录成功下载（线程安全）
                        with self.status_lock:
                            self.sync_status['downloaded_items'][item_info['fsid']] = {
                                'filename': item_info['filename'],
                                'size': item_info['size'],
                                'download_time': datetime.now().isoformat(),
                                'path': item_info['path']
                            }
                            self.sync_status['total_downloaded'] += 1
            
            # 删除ZIP文件
            zip_path.unlink()
            
            success_count = len(extracted_files)
            failed_count = len(batch_items) - success_count
            
            self.logger.info(f"批次 {batch_number} 完成，成功解压 {success_count} 个文件，失败 {failed_count} 个")
            
            # 实时保存状态
            self._save_status()
            
        except Exception as e:
            failed_count = len(batch_items)
            self.logger.error(f"批次 {batch_number} ZIP下载失败: {e}")
        
        return success_count, failed_count
    
    def cleanup_hidden_files(self):
        """清理隐藏文件（以.开头的文件）"""
        self.logger.info("开始清理隐藏文件...")
        hidden_files = list(self.download_dir.glob('.*'))
        hidden_files.extend(list(self.download_dir.glob('._*')))
        
        cleaned_count = 0
        for hidden_file in hidden_files:
            try:
                if hidden_file.is_file():
                    hidden_file.unlink()
                    cleaned_count += 1
                    self.logger.debug(f"清理隐藏文件: {hidden_file.name}")
            except Exception as e:
                self.logger.warning(f"清理隐藏文件失败 {hidden_file.name}: {e}")
        
        self.logger.info(f"清理完成，共清理 {cleaned_count} 个隐藏文件")
        return cleaned_count
    
    def sync_photos(self, max_items=-1, retry_failed=True, use_cache=True, use_zip=False, zip_batch_size=50):
        """
        同步照片（多线程下载或ZIP批量下载）
        
        Args:
            max_items: 最大下载数量，-1表示全部
            retry_failed: 是否重试失败的下载
            use_cache: 是否使用待下载缓存
            use_zip: 是否使用ZIP批量下载
            zip_batch_size: ZIP批量下载的批次大小
        """
        self.cleanup_hidden_files()
        self.logger.info("开始照片同步...")
        
        # 获取所有照片
        items = self.get_all_photos(max_items, use_cache=use_cache)
        if not items:
            self.logger.error("没有获取到照片列表")
            return
        
        # 准备下载列表
        to_download = []
        failed_items = self._load_failed_items() if retry_failed else {}
        
        # 筛选需要下载的项目
        for item in items:
            item_info = self.get_item_info(item)
            if item_info and self.should_download(item_info):
                to_download.append((item, item_info))
        
        # 保存待下载项目到缓存
        if to_download:
            self.sync_status['pending_items'] = {}
            for item, item_info in to_download:
                self.sync_status['pending_items'][item_info['fsid']] = item_info
            self._save_status()
            self.logger.info(f"已保存 {len(to_download)} 个待下载项目到缓存")
        
        self.logger.info(f"需要下载 {len(to_download)} 个文件")
        
        if not to_download:
            self.logger.info("没有需要下载的新文件")
            # 清理隐藏文件
            self.cleanup_hidden_files()
            return
        
        success_count = 0
        failed_count = 0
        
        if use_zip:
            # 使用ZIP批量下载
            success_count, failed_count = self.download_zip_batch([item for item, _ in to_download], zip_batch_size)
        else:
            # 多线程单个文件下载
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # 提交所有下载任务
                future_to_item = {
                    executor.submit(self.download_item, item, item_info, failed_items): (item, item_info)
                    for item, item_info in to_download
                }
                
                # 使用进度条显示下载进度
                with tqdm(total=len(to_download), desc="下载进度") as pbar:
                    for future in as_completed(future_to_item):
                        item, item_info = future_to_item[future]
                        try:
                            success, filename = future.result()
                            if success:
                                success_count += 1
                                pbar.set_postfix({
                                    '成功': success_count,
                                    '失败': failed_count,
                                    '当前文件': filename[:30] + '...' if len(filename) > 30 else filename
                                })
                            else:
                                failed_count += 1
                                pbar.set_postfix({
                                    '成功': success_count,
                                    '失败': failed_count,
                                    '当前文件': filename[:30] + '...' if len(filename) > 30 else filename
                                })
                        except Exception as e:
                            failed_count += 1
                            self.logger.error(f"下载任务异常: {e}")
                        
                        pbar.update(1)
        
        # 清理隐藏文件
        self.cleanup_hidden_files()
        
        # 更新最终状态
        self.sync_status['last_sync_time'] = datetime.now().isoformat()
        if success_count > 0:
            self.sync_status['last_successful_sync'] = datetime.now().isoformat()
        
        # 保存最终状态
        self._save_status()
        
        # 输出结果
        download_method = "ZIP批量" if use_zip else "多线程"
        self.logger.info(f"{download_method}同步完成! 成功: {success_count}, 失败: {failed_count}")
        if failed_count > 0:
            self.logger.warning(f"失败文件列表已保存到: {self.failed_file}")
    
    def get_sync_status(self):
        """获取同步状态"""
        pending_count = len(self.sync_status.get('pending_items', {}))
        return {
            '总下载文件数': self.sync_status['total_downloaded'],
            '最后同步时间': self.sync_status['last_sync_time'],
            '最后成功同步': self.sync_status['last_successful_sync'],
            '已下载文件数': len(self.sync_status['downloaded_items']),
            '待下载文件数': pending_count,
            '单个文件下载线程数': self.max_workers,
            'ZIP批量下载线程数': self.zip_max_workers
        }
    
    def cleanup_failed_records(self, older_than_days=30):
        """清理旧的失败记录"""
        failed_items = self._load_failed_items()
        if not failed_items:
            return
        
        cutoff_time = datetime.now().timestamp() - (older_than_days * 24 * 3600)
        cleaned_count = 0
        
        for item_id in list(failed_items.keys()):
            failed_time = failed_items[item_id].get('error_time')
            if failed_time:
                try:
                    failed_timestamp = datetime.fromisoformat(failed_time).timestamp()
                    if failed_timestamp < cutoff_time:
                        del failed_items[item_id]
                        cleaned_count += 1
                except:
                    pass
        
        if cleaned_count > 0:
            self._save_failed_items(failed_items)
            self.logger.info(f"清理了 {cleaned_count} 条旧的失败记录")

def main():
    """主函数"""
    print("百度网盘照片同步程序启动...")
    
    try:
        # 导入配置
        from config import DOWNLOAD_CONFIG
        
        # 创建同步器实例
        sync = PhotoSync(
            download_dir=DOWNLOAD_CONFIG['download_dir'],
            log_dir=DOWNLOAD_CONFIG['log_dir'],
            max_workers=DOWNLOAD_CONFIG['max_workers'],
            zip_max_workers=DOWNLOAD_CONFIG.get('zip_max_workers', 3)  # 默认3个线程
        )
        
        # 显示当前状态
        status = sync.get_sync_status()
        print("\n当前同步状态:")
        for key, value in status.items():
            print(f"  {key}: {value}")
        
        # 显示线程配置
        print(f"\n线程配置:")
        print(f"  单个文件下载线程数: {DOWNLOAD_CONFIG['max_workers']}")
        print(f"  ZIP批量下载线程数: {DOWNLOAD_CONFIG.get('zip_max_workers', 3)}")
        
        # 询问是否使用缓存
        use_cache = input("\n是否使用待下载缓存? (y/n, 默认y): ").strip().lower() != 'n'
        
        # 询问是否使用ZIP下载
        use_zip = input("是否使用ZIP批量下载? (y/n, 默认n): ").strip().lower() == 'y'
        
        # 开始同步
        print("\n开始同步照片...")
        sync.sync_photos(
            max_items=DOWNLOAD_CONFIG['max_items'], 
            retry_failed=DOWNLOAD_CONFIG['retry_failed'], 
            use_cache=use_cache,
            use_zip=use_zip,
            zip_batch_size=DOWNLOAD_CONFIG['zip_batch_size']
        )
        
        # 显示最终状态
        final_status = sync.get_sync_status()
        print("\n同步完成! 最终状态:")
        for key, value in final_status.items():
            print(f"  {key}: {value}")
            
    except Exception as e:
        print(f"程序执行出错: {e}")
        logging.error(f"程序执行出错: {e}")

if __name__ == "__main__":
    main()
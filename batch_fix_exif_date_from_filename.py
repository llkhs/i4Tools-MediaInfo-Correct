import os
import re
import datetime
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# 配置目录
DIR = r"F:\i4Tools-output\" 
# 最大线程数（建议设置为 CPU 核心数的 1-2 倍，或者根据磁盘性能调整，一般 4-8 比较稳妥）
MAX_WORKERS = 8

FILENAME_PATTERN = re.compile(r"(\d{4})_(\d{2})_(\d{2})_(\d{2})_(\d{2})_(\d{2})")

def parse_datetime_from_filename(filename):
    match = FILENAME_PATTERN.search(filename)
    if not match: return None
    try:
        return datetime.datetime(*map(int, match.groups()))
    except ValueError: return None

def set_file_times(file_path, dt):
    mod_time = dt.timestamp()
    os.utime(file_path, (mod_time, mod_time))

def set_exif_time(file_path, dt):
    dt_str = dt.strftime("%Y:%m:%d %H:%M:%S")
    
    cmd = [
        "exiftool",
        # --- 强力防御参数开始 ---
        "-m",                   # 忽略所有次要错误 (Minor errors)，强制执行写入
        "-api", "MakerNotes=Fixed",  # 尝试修复损坏的苹果/厂商私有数据块
        "-api", "QuickTimeUTC=1",    # 针对视频文件，确保写入的是 UTC 时间，防止时区偏移
        "-IPTCDigest=new",      # 重新计算 IPTC 指纹，修复 XMP 和 IPTC 的同步警告
        # --- 强力防御参数结束 ---
        
        f"-AllDates={dt_str}",
        f"-CreateDate={dt_str}",
        f"-MediaCreateDate={dt_str}",
        f"-ModifyDate={dt_str}",
        f"-DateTimeOriginal={dt_str}",
        
        # 如果是视频文件，还需要额外处理这几个标签
        f"-TrackCreateDate={dt_str}",
        f"-TrackModifyDate={dt_str}",
        f"-MediaModifyDate={dt_str}",
        
        "-overwrite_original",
        str(file_path)
    ]
    
    # 建议使用 check=True 或更详细的错误处理
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        error_msg = result.stderr.strip()
        # 注意：即便 returncode 是 0，stderr 里也可能有 Warning，但通常可以忽略
        raise Exception(f"ExifTool 处理失败: {error_msg}")

def process_single_file(file_path):
    """处理单个文件的核心逻辑，返回处理结果状态"""
    dt = parse_datetime_from_filename(file_path.name)
    if not dt:
        return "skipped", file_path.name, "无法解析时间"

    try:
        set_file_times(file_path, dt)
        set_exif_time(file_path, dt)
        return "success", file_path.name, None
    except Exception as e:
        return "failed", file_path.name, str(e)

def main():
    valid_extensions = [".heic", ".jpg", ".jpeg", ".mov", ".png", ".webp", ".mp4"]
    path_obj = Path(DIR)
    
    if not path_obj.exists():
        print(f"错误：目录 {DIR} 不存在。")
        return

    files_to_process = [
        f for f in path_obj.iterdir() 
        if f.is_file() and f.suffix.lower() in valid_extensions
    ]

    total_files = len(files_to_process)
    print(f"开始并行处理目录: {DIR} (共 {total_files} 个文件)")
    print(f"使用线程数: {MAX_WORKERS}")
    print("-" * 40)

    success_count = 0
    skipped_count = 0
    failed_count = 0

    # 使用线程池执行任务
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # 提交所有任务
        future_to_file = {executor.submit(process_single_file, f): f for f in files_to_process}
        
        for future in as_completed(future_to_file):
            status, filename, msg = future.result()
            if status == "success":
                success_count += 1
                print(f"[+] 成功: {filename}")
            elif status == "skipped":
                skipped_count += 1
                print(f"[-] 跳过: {filename} ({msg})")
            else:
                failed_count += 1
                print(f"[!] 失败: {filename}，原因: {msg}")

    print("\n" + "=" * 40)
    print("修复任务执行总结：")
    print(f" - 成功修改: {success_count} 个文件")
    print(f" - 跳过文件: {skipped_count} 个")
    print(f" - 失败文件: {failed_count} 个")
    print("=" * 40)

if __name__ == "__main__":
    main()
    input("\n处理完成，按回车键退出...")

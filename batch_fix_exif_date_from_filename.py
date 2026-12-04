"""
批量修复媒体文件拍摄时间脚本 (batch_fix_exif_date_from_filename.py)

用途说明：
    扫描目标目录（默认为脚本当前运行目录）下的图片和视频文件，
    从文件名中解析出日期时间（格式：YYYY_MM_DD_HH_MM_SS，例如 IMG_2026_05_01_12_30_00.jpg），
    并批量完成以下两项修复：
    1. 使用 ExifTool 写入拍摄时间、创建时间、修改时间等 EXIF / QuickTime 元数据标签；
    2. 同步修改文件系统中的文件修改时间（mtime）和访问时间（atime）。

支持格式：
    图片：.heic, .jpg, .jpeg, .png, .webp
    视频：.mov, .mp4

前置依赖：
    需要安装 ExifTool（Windows 下需为 exiftool.exe，注意不要保留默认的 exiftool(-k).exe）。
    脚本启动时会自动按以下顺序检测依赖：
    当前运行目录 -> 脚本所在目录 -> 目标目录 -> 系统环境变量 PATH。

使用方式：
    - 直接在目标文件夹中运行本脚本（默认处理当前运行目录）；
    - 或通过命令行指定目标目录：python batch_fix_exif_date_from_filename.py "D:\\path\\to\\dir"
    - 处理结果会同步追加写入目标目录下的 1alog-batch_fix_exif_date_from_filename.txt 日志文件。
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# 配置目录（默认为脚本当前运行位置，也可直接修改为指定路径，如 r"F:\media-fix"）
DIR = Path.cwd()
# 最大线程数（建议设置为 CPU 核心数的 1-2 倍，或根据磁盘性能调整，一般 4-8 比较稳妥）
MAX_WORKERS = 8
# 日志文件名（输出到目标处理目录下）
LOG_FILENAME = "1alog-batch_fix_exif_date_from_filename.txt"

# 支持处理的媒体文件扩展名（小写）
VALID_EXTENSIONS = {".heic", ".jpg", ".jpeg", ".mov", ".png", ".webp", ".mp4"}
# 匹配文件名中的日期时间：YYYY_MM_DD_HH_MM_SS
FILENAME_PATTERN = re.compile(r"(\d{4})_(\d{2})_(\d{2})_(\d{2})_(\d{2})_(\d{2})")


def parse_datetime_from_filename(filename: str) -> datetime.datetime | None:
    """从文件名中解析 YYYY_MM_DD_HH_MM_SS 格式的日期时间。"""
    match = FILENAME_PATTERN.search(filename)
    if not match:
        return None
    try:
        return datetime.datetime(*map(int, match.groups()))
    except ValueError:
        return None


def set_file_times(file_path: Path, dt: datetime.datetime) -> None:
    """修改文件系统的访问时间与修改时间。"""
    mod_time = dt.timestamp()
    os.utime(file_path, (mod_time, mod_time))


def find_exiftool(target_dir: Path | None = None) -> tuple[str | None, str | None]:
    """查找并验证 ExifTool，返回 (可执行文件路径, 版本号)。

    查找顺序：当前运行目录 -> 脚本所在目录 -> 目标目录 -> 系统环境变量 PATH。
    """
    names = ("exiftool.exe",) if os.name == "nt" else ("exiftool",)
    candidate_dirs: list[Path] = []
    for d in (Path.cwd().resolve(), Path(__file__).resolve().parent, target_dir):
        if d is not None and d not in candidate_dirs:
            candidate_dirs.append(d)

    candidates: list[str] = []
    for directory in candidate_dirs:
        for name in names:
            exe = directory / name
            if exe.is_file():
                candidates.append(str(exe))

    which_path = shutil.which("exiftool")
    if which_path and which_path not in candidates:
        candidates.append(which_path)

    for exe_path in candidates:
        try:
            res = subprocess.run(
                [exe_path, "-ver"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )
            if res.returncode == 0:
                return exe_path, res.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            continue

    return None, None


def set_exif_time(file_path: Path, dt: datetime.datetime, exiftool_path: str) -> None:
    """调用 ExifTool 写入图片/视频的拍摄与媒体时间元数据。"""
    dt_str = dt.strftime("%Y:%m:%d %H:%M:%S")

    cmd = [
        exiftool_path,
        # --- 强力防御参数开始 ---
        "-m",                        # 忽略所有次要错误 (Minor errors)，强制执行写入
        "-api", "MakerNotes=Fixed",  # 尝试修复损坏的苹果/厂商私有数据块
        "-api", "QuickTimeUTC=1",    # 针对视频文件，确保写入的是 UTC 时间，防止时区偏移
        "-IPTCDigest=new",           # 重新计算 IPTC 指纹，修复 XMP 和 IPTC 的同步警告
        # --- 强力防御参数结束 ---
        f"-AllDates={dt_str}",
        f"-CreateDate={dt_str}",
        f"-MediaCreateDate={dt_str}",
        f"-ModifyDate={dt_str}",
        f"-DateTimeOriginal={dt_str}",
        # 视频文件额外处理的轨道/媒体标签
        f"-TrackCreateDate={dt_str}",
        f"-TrackModifyDate={dt_str}",
        f"-MediaModifyDate={dt_str}",
        "-overwrite_original",
        str(file_path),
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0:
        error_msg = result.stderr.strip() or result.stdout.strip() or f"退出码 {result.returncode}"
        raise RuntimeError(f"ExifTool 处理失败: {error_msg}")


def process_single_file(file_path: Path, exiftool_path: str) -> tuple[str, str, str | None]:
    """处理单个文件的核心逻辑，返回 (状态, 文件名, 附加信息)。"""
    dt = parse_datetime_from_filename(file_path.name)
    if not dt:
        return "skipped", file_path.name, "无法解析时间"

    try:
        # 先写 EXIF（-overwrite_original 会重写文件并刷新文件修改时间），再设置文件系统时间
        set_exif_time(file_path, dt, exiftool_path)
        set_file_times(file_path, dt)
        return "success", file_path.name, dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        return "failed", file_path.name, str(e)


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="根据文件名中的时间批量修复图片/视频的 EXIF 元数据与文件修改时间。"
    )
    parser.add_argument(
        "dir",
        nargs="?",
        default=DIR,
        help="要处理的目录路径（默认使用脚本配置的当前运行目录）",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    path_obj = Path(args.dir).resolve()

    if not path_obj.is_dir():
        print(f"错误：目录 {path_obj} 不存在或不是有效文件夹。")
        return

    log_path = path_obj / LOG_FILENAME
    log_file = None
    try:
        log_file = log_path.open("a", encoding="utf-8")
    except OSError as e:
        print(f"警告：无法创建或写入日志文件 {log_path}（{e}），将仅在控制台输出。")

    def log(message: str = "") -> None:
        print(message)
        if log_file is not None:
            log_file.write(message + "\n")
            log_file.flush()

    try:
        run_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log(f"========== 运行时间: {run_time} ==========")

        exiftool_path, exiftool_ver = find_exiftool(path_obj)
        if not exiftool_path:
            log("错误：未检测到可用的 ExifTool 依赖！")
            log("请安装 ExifTool 并加入系统环境变量 PATH，")
            log(
                f"或将 exiftool.exe 放置到当前运行目录 ({Path.cwd().resolve()}) "
                f"/ 脚本所在目录 ({Path(__file__).resolve().parent})。"
            )
            log("提示：若下载的是 Windows 独立版，请将 exiftool(-k).exe 重命名为 exiftool.exe。")
            return

        files_to_process = sorted(
            f for f in path_obj.iterdir()
            if f.is_file() and f.suffix.lower() in VALID_EXTENSIONS
        )

        total_files = len(files_to_process)
        log(f"目标目录: {path_obj}")
        log(f"使用 ExifTool: {exiftool_path} (v{exiftool_ver})")
        if total_files == 0:
            log("未找到需要处理的媒体文件。")
            return

        workers = min(MAX_WORKERS, total_files)
        log(f"开始并行处理 (共 {total_files} 个文件，使用线程数: {workers})")
        log("-" * 40)

        success_count = 0
        skipped_count = 0
        failed_count = 0

        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_file = {
                executor.submit(process_single_file, f, exiftool_path): f for f in files_to_process
            }

            for idx, future in enumerate(as_completed(future_to_file), start=1):
                status, filename, msg = future.result()
                prefix = f"[{idx}/{total_files}]"
                if status == "success":
                    success_count += 1
                    log(f"{prefix} [+] 成功: {filename} -> {msg}")
                elif status == "skipped":
                    skipped_count += 1
                    log(f"{prefix} [-] 跳过: {filename} ({msg})")
                else:
                    failed_count += 1
                    log(f"{prefix} [!] 失败: {filename}，原因: {msg}")

        log("\n" + "=" * 40)
        log("修复任务执行总结：")
        log(f" - 成功修改: {success_count} 个文件")
        log(f" - 跳过文件: {skipped_count} 个")
        log(f" - 失败文件: {failed_count} 个")
        if log_file is not None:
            log(f" - 日志文件: {log_path}")
        log("=" * 40 + "\n")
    finally:
        if log_file is not None:
            log_file.close()


if __name__ == "__main__":
    main()
    try:
        input("\n处理完成，按回车键退出...")
    except (EOFError, KeyboardInterrupt):
        pass

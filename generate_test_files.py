"""
脚本名称: generate_test_files.py
主要用途:
    在当前目录下生成可同时供三个脚本使用的测试文件：
      1. batch_fix_ext_by_header.py      - 按文件头魔数修正扩展名
      2. pick_media_by_log.py            - 按日志关键词筛选并复制同名媒体文件
      3. batch_fix_exif_date_from_filename.py - 按文件名时间戳修复 EXIF

目录结构:
    .\source\          所有测试媒体文件（三个脚本共用的源目录）
    .\output\          生成的日志文件（供 pick_media_by_log.py 使用）及运行日志

设计说明:
    - 文件名统一包含 YYYY_MM_DD_HH_MM_SS 时间戳，供 batch_fix_exif_date_from_filename.py 解析
    - 包含同名不同后缀的媒体文件对（如 .HEIC + .MOV Live Photo 对），供 pick_media_by_log.py 复制测试
    - 包含魔数与后缀不匹配的文件，供 batch_fix_ext_by_header.py 重命名测试
    - 在 .\output\ 生成 test_log_for_pick_media.log，模拟 ExifTool 工具输出日志
"""

from __future__ import annotations

import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE_DIR = os.path.join(BASE_DIR, "source")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# 魔数定义
JPG_HEADER = b"\xFF\xD8\xFF"
PNG_HEADER = b"\x89PNG\r\n\x1a\n"
HEIC_HEADER = b"\x00\x00\x00\x18ftypheic"   # ftyp + heic brand
MOV_HEADER = b"\x00\x00\x00\x18ftypqt  "     # QuickTime ftyp (简化)
MP4_HEADER = b"\x00\x00\x00\x18ftypisom"    # ISO MP4 ftyp
WEBP_HEADER = b"RIFF\x00\x00\x00\x00WEBP"   # RIFF + WEBP

# 各种文件填充内容
PADDING_100 = b"\x00" * 100


def write_file(path: str, header: bytes, padding: bytes) -> int:
    """写入测试文件，返回文件大小。"""
    with open(path, "wb") as f:
        f.write(header)
        f.write(padding)
    return os.path.getsize(path)


def make_log_line(filename: str, keyword: str, detail: str = "") -> str:
    """模拟 ExifTool 日志行：./FILENAME.EXT ... 关键词 ..."""
    return f"./{filename} {detail} [{keyword}]"


def main() -> None:
    os.makedirs(SOURCE_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    log_lines: list[str] = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_lines.append(f"测试文件生成时间: {now_str}")
    log_lines.append(f"源目录: {SOURCE_DIR}")
    log_lines.append(f"输出目录: {OUTPUT_DIR}")
    log_lines.append("=" * 70)

    generated_count = 0

    # -----------------------------------------------------------
    # 组1：带时间戳的正常媒体文件
    #   适用: batch_fix_exif_date_from_filename.py (解析文件名时间)
    #   适用: pick_media_by_log.py (作为源文件池)
    #   适用: batch_fix_ext_by_header.py (后缀正确，应跳过)
    # -----------------------------------------------------------
    normal_files = [
        ("IMG_2026_05_01_12_30_00.jpg",   JPG_HEADER,   PADDING_100),
        ("IMG_2026_05_01_12_30_01.heic",  HEIC_HEADER,  PADDING_100),
        ("IMG_2026_05_01_12_30_02.mov",   MOV_HEADER,   PADDING_100),
        ("IMG_2026_05_01_12_30_03.png",   PNG_HEADER,   PADDING_100),
        ("IMG_2026_05_01_12_30_04.webp",  WEBP_HEADER,  PADDING_100),
        ("IMG_2026_05_01_12_30_05.mp4",   MP4_HEADER,   PADDING_100),
        ("IMG_2026_05_01_12_30_06.jpeg",  JPG_HEADER,   PADDING_100),
    ]
    log_lines.append("\n[组1] 带时间戳的正常媒体文件 (期望: 三脚本均能正确识别/跳过)")
    for filename, header, padding in normal_files:
        path = os.path.join(SOURCE_DIR, filename)
        size = write_file(path, header, padding)
        log_lines.append(f"  [生成] {filename:<38} {size:>5} 字节 | 魔数匹配后缀")
        generated_count += 1

    # -----------------------------------------------------------
    # 组2：同名不同后缀的媒体文件对（Live Photo 等）
    #   适用: pick_media_by_log.py (日志中命中其中一个，应复制所有同名文件)
    #   适用: batch_fix_exif_date_from_filename.py (文件名带时间戳)
    # -----------------------------------------------------------
    pair_files = [
        ("EVENT_2026_06_01_10_00_00.HEIC", HEIC_HEADER, PADDING_100),
        ("EVENT_2026_06_01_10_00_00.MOV",   MOV_HEADER,   PADDING_100),
        ("EVENT_2026_06_01_10_00_01.JPG",   JPG_HEADER,   PADDING_100),
        ("EVENT_2026_06_01_10_00_01.MP4",   MP4_HEADER,   PADDING_100),
    ]
    log_lines.append("\n[组2] 同名不同后缀媒体文件对 (期望: pick_media 复制全部同名文件)")
    for filename, header, padding in pair_files:
        path = os.path.join(SOURCE_DIR, filename)
        size = write_file(path, header, padding)
        log_lines.append(f"  [生成] {filename:<38} {size:>5} 字节 | 同名对")
        generated_count += 1

    # -----------------------------------------------------------
    # 组3：魔数与后缀不匹配的文件（核心测试场景）
    #   适用: batch_fix_ext_by_header.py (应重命名为正确后缀)
    # -----------------------------------------------------------
    mismatch_files = [
        # 核心场景：后缀 .heic/.HEIC，但文件头是 JPG
        ("fake_heic_is_jpg.heic",   JPG_HEADER,   PADDING_100, "-> .JPG"),
        ("fake_heic_is_jpg2.HEIC",  JPG_HEADER,   PADDING_100, "-> .JPG"),
        # 其他不匹配组合
        ("dat_is_jpg.dat",          JPG_HEADER,   PADDING_100, "-> .JPG"),
        ("jpg_header_but_png_ext.jpg", PNG_HEADER, PADDING_100, "-> .PNG"),
        ("png_header_but_jpg_ext.png", JPG_HEADER, PADDING_100, "-> .JPG"),
        ("bin_is_png.bin",          WEBP_HEADER,  PADDING_100, "-> .WEBP"),
        ("txt_is_jpg.txt",          JPG_HEADER,   PADDING_100, "-> .JPG"),
    ]
    log_lines.append("\n[组3] 魔数与后缀不匹配文件 (期望: batch_fix_ext_by_header 重命名)")
    for filename, header, padding, expected in mismatch_files:
        path = os.path.join(SOURCE_DIR, filename)
        size = write_file(path, header, padding)
        log_lines.append(f"  [生成] {filename:<38} {size:>5} 字节 | 期望 {expected}")
        generated_count += 1

    # -----------------------------------------------------------
    # 组4：边界/无效文件
    #   适用: 三脚本均应安全跳过
    # -----------------------------------------------------------
    edge_files = [
        ("readme.txt",              b"Hello, this is a readme file.\n", b"", "非媒体文件"),
        ("empty_file.jpg",          b"",                                b"", "空文件"),
        ("broken_header.jpg",       b"\xFF\xD8",                        b"\x00" * 50, "JPG头不完整"),
        ("no_date_image.jpg",       JPG_HEADER,                         PADDING_100, "文件名无时间戳"),
    ]
    log_lines.append("\n[组4] 边界/无效文件 (期望: 三脚本均安全跳过)")
    for filename, header, padding, reason in edge_files:
        path = os.path.join(SOURCE_DIR, filename)
        size = write_file(path, header, padding)
        log_lines.append(f"  [生成] {filename:<38} {size:>5} 字节 | {reason}")
        generated_count += 1

    # -----------------------------------------------------------
    # 组5：为 pick_media_by_log.py 生成测试日志文件（放在 output\）
    #   日志行格式: ./FILENAME.EXT ... [关键词]
    #   命中其中一个文件名后，pick_media 会复制所有同名文件
    # -----------------------------------------------------------
    log_lines.append("\n[组5] pick_media_by_log 测试日志文件 (output\\)")

    # 匹配特征关键词
    KEYWORD = "Invalid XMP"

    # 日志中引用的文件（这些文件都在 source\ 中）
    log_referenced_files = [
        "EVENT_2026_06_01_10_00_00.HEIC",   # 命中 -> 应复制 .HEIC 和 .MOV 两个同名文件
        "EVENT_2026_06_01_10_00_01.JPG",     # 命中 -> 应复制 .JPG 和 .MP4 两个同名文件
        "IMG_2026_05_01_12_30_00.jpg",       # 命中 -> 仅 .jpg
        "nonexistent_file.ARW",              # 日志中有但 source 中无 -> 应被忽略
    ]

    log_path = os.path.join(OUTPUT_DIR, "test_log_for_pick_media.log")
    log_entries = []
    log_entries.append("ExifTool 测试日志 (模拟)")
    log_entries.append("=" * 50)

    # 命中关键词的行（包含文件名引用）
    for ref in log_referenced_files:
        log_entries.append(make_log_line(ref, KEYWORD, "warning:"))
        log_entries.append(make_log_line(ref, KEYWORD, "error:"))

    # 干扰行：包含关键词但没有可提取的文件名
    log_entries.append("处理过程中出现 Invalid XMP 警告，但未关联具体文件")
    log_entries.append("Invalid XMP 出现在未知来源")

    # 正常行（不包含关键词，应被忽略）
    log_entries.append("./IMG_2026_05_01_12_30_01.heic processed successfully")
    log_entries.append("./IMG_2026_05_01_12_30_03.png processed successfully")

    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(log_entries) + "\n")

    log_lines.append(f"  [生成] test_log_for_pick_media.log")
    log_lines.append(f"       匹配关键词: {KEYWORD}")
    log_lines.append(f"       引用文件: {len(log_referenced_files)} 个")
    log_lines.append(f"       日志路径: {log_path}")
    generated_count += 1

    log_lines.append("\n" + "=" * 70)
    log_lines.append(f"共生成 {generated_count} 个文件/条目")
    log_lines.append("")
    log_lines.append("使用建议:")
    log_lines.append("  1. batch_fix_ext_by_header.py:")
    log_lines.append("     输入源目录: .\\source")
    log_lines.append("     预期: 组3文件被重命名，组1/2/4文件跳过")
    log_lines.append("  2. pick_media_by_log.py:")
    log_lines.append("     日志文件: .\\output\\test_log_for_pick_media.log")
    log_lines.append("     源目录: .\\source")
    log_lines.append("     匹配特征: Invalid XMP")
    log_lines.append("     预期: 复制 EVENT_* 和 IMG_* 的全部同名后缀文件")
    log_lines.append("  3. batch_fix_exif_date_from_filename.py:")
    log_lines.append("     目标目录: .\\source")
    log_lines.append("     预期: 组1和组2文件解析到时间戳并处理（需 ExifTool）")

    gen_log_path = os.path.join(OUTPUT_DIR, "generate_test_files_log.txt")
    with open(gen_log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")

    print("\n".join(log_lines))
    print(f"\n生成脚本日志已保存至: {gen_log_path}")


if __name__ == "__main__":
    main()

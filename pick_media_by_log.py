"""
脚本名称: pick_media_by_log.py
脚本作用:
    配合 ExifTool 等元数据修复工具生成的日志文件使用，根据日志中的“匹配特征”
    筛选出有特定问题（如报错或警告）的媒体文件，并从源目录中找出所有同名文件
    （不限后缀，例如 Live Photo 的 .HEIC 与 .MOV、RAW 与 JPG、或同名附属文件），
    批量复制到目标目录中以便单独排查或修复。

什么是“匹配特征” (keyword):
    日志文件中通常混杂着正常记录与各种不同原因的警告/报错（例如 'Invalid XMP'、
    'Warning'、'Error' 等）。“匹配特征”就是日志的筛选关键词：脚本会逐行检查日志
    （不区分大小写），仅提取包含该特征字符串的日志行中的文件名，避免把无关文件
    一并复制出来。

举个例子：
    如果你输入 Invalid XMP，脚本就只会把日志里报错为 Invalid XMP 的那些照片
    及其同名文件（如对应的 .MOV）挑出来复制，方便你单独针对 XMP 问题做修复，
    而不会把其他无关文件也混进来。
    
"""

import re
import os
import shutil
import sys


def prompt_path(prompt_text):
    """提示用户输入路径，并自动去除首尾空白与引号。"""
    return input(f"{prompt_text}: ").strip().strip('"').strip("'")


def main():
    try:
        # 1. 询问用户输入路径与匹配特征
        print("=== 请输入运行参数 ===")
        LOG_FILE = prompt_path("请输入日志文件路径")
        if not LOG_FILE:
            print("错误：日志文件路径不能为空。")
            return

        SOURCE_BASE = prompt_path("请输入源文件目录")
        if not SOURCE_BASE:
            print("错误：源文件目录不能为空。")
            return

        OUTPUT_BASE = prompt_path("请输入目标保存目录")
        if not OUTPUT_BASE:
            print("错误：目标保存目录不能为空。")
            return

        keyword = input("请输入要匹配的日志特征字符串 (如 'Invalid XMP'): ").strip()
        if not keyword:
            print("错误：匹配特征不能为空。")
            return

        # 询问处理方式：1 = 复制，2 = 移动
        mode_input = input("请选择处理方式 (输入 1=复制, 2=移动): ").strip()
        if mode_input == '1':
            MODE = 'copy'
            MODE_NAME = '复制'
        elif mode_input == '2':
            MODE = 'move'
            MODE_NAME = '移动'
        else:
            print("错误：只能输入 1（复制）或 2（移动）。")
            return

        # 2. 列出参数，等待用户输入 yes 确认后正式工作
        print("\n" + "-" * 40)
        print("请确认以下运行参数：")
        print(f"  日志文件路径 : {LOG_FILE}")
        print(f"  源文件目录   : {SOURCE_BASE}")
        print(f"  目标保存目录 : {OUTPUT_BASE}")
        print(f"  日志匹配特征 : {keyword}")
        print(f"  处理方式     : {MODE_NAME}")
        print("-" * 40)

        start_confirm = input("确认参数无误并开始正式工作？(输入 yes 确认，其他任意输入取消): ").strip().lower()
        if start_confirm != "yes":
            print("操作已取消。")
            return

        if not os.path.exists(LOG_FILE):
            print(f"错误：找不到日志文件 '{LOG_FILE}'")
            return

        # 稳健的文件名提取正则，支持 PNG, WEBP 等
        # 兼容两种日志写法：
        #   1) ExifTool 风格: ./IMG_1038.HEIC
        #   2) 批量修复日志风格: 成功: IMG_1038.jpeg -> F:\...\IMG_1038.JPG
        # 反斜杠与斜杠、空白均视为路径分隔，避免把整条输出路径当成文件名。
        filename_regex = re.compile(r'([^/\\\s]+\.(?:HEIC|JPG|JPEG|PNG|MOV|MP4|ARW|CR2|WEBP))', re.IGNORECASE)
        
        # 使用集合去重文件名主体（不含后缀）
        matched_stems = set()

        # 3. 识别阶段
        print(f"\n正在扫描日志...")
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                # 检查行内是否包含用户输入的特征
                if keyword.lower() in line.lower():
                    match = filename_regex.search(line)
                    if match:
                        full_name = match.group(1)
                        # 提取文件名主体 (例如从 "IMG_1038.HEIC" 提取 "IMG_1038")
                        stem = os.path.splitext(full_name)[0]
                        matched_stems.add(stem)

        if not matched_stems:
            print(f"未找到包含特征 '{keyword}' 的文件名。")
            return

        print("-" * 30)
        print(f"识别到 {len(matched_stems)} 个文件名主体。")
        
        # 4. 预检：在源目录中查找所有同名但不同后缀的文件
        if not os.path.exists(SOURCE_BASE):
            print(f"错误：源目录 {SOURCE_BASE} 不存在。")
            return

        all_source_files = os.listdir(SOURCE_BASE)
        matched_stems_lower = {stem.lower() for stem in matched_stems}
        files_to_copy = sorted(
            f for f in all_source_files
            if os.path.splitext(f)[0].lower() in matched_stems_lower
        )

        print(f"待{MODE_NAME}的文件总数 (含所有格式后缀): {len(files_to_copy)}")
        print("-" * 30)
        
        if not files_to_copy:
            print("在源目录中未找到对应的物理文件。")
            return

        # 列出待处理文件列表供用户核对
        print(f"待{MODE_NAME}文件列表：")
        for idx, file_name in enumerate(files_to_copy, 1):
            print(f"  {idx}. {file_name}")
        print("-" * 30)

        # 5. 确认复制阶段
        confirm = input(f"\n确认{MODE_NAME}以上 {len(files_to_copy)} 个文件到 '{OUTPUT_BASE}'? (输入 yes 确认，其他任意输入取消): ").strip().lower()

        if confirm == 'yes':
            if not os.path.exists(OUTPUT_BASE):
                os.makedirs(OUTPUT_BASE)

            success = 0
            for file_name in files_to_copy:
                src = os.path.join(SOURCE_BASE, file_name)
                dst = os.path.join(OUTPUT_BASE, file_name)
                try:
                    if MODE == 'move':
                        shutil.move(src, dst)
                    else:
                        shutil.copy2(src, dst)
                    success += 1
                except Exception as e:
                    print(f"{MODE_NAME}失败 {file_name}: {e}")

            print(f"\n任务完成！成功{MODE_NAME}: {success} 个文件。")
        else:
            print("操作已取消。")

    except Exception as e:
        print(f"\n程序运行中发生异常: {e}")
    finally:
        # 保持窗口开启以便查看结果[cite: 1, 2]
        print("\n" + "="*30)
        input("按回车键(Enter)退出程序...")

if __name__ == "__main__":
    main()

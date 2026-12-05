"""
脚本名称: batch_fix_ext_by_header.py
主要用途:
    根据文件头魔数 (Magic Number) 识别指定目录下图片文件的真实格式，
    自动修正错误或缺失的文件扩展名（当前支持: .JPG、.PNG、.HEIC）。

功能特性:
    1. 支持手动输入目标目录路径（支持拖拽文件夹），直接回车默认使用脚本当前运行目录。
    2. 忽略扩展名大小写比对，仅在真实格式与当前后缀不匹配时执行重命名。
    3. 自动跳过子目录、Python 脚本及日志文件，遇到同名文件冲突时安全跳过。
    4. 处理过程及结果会同步输出到控制台和目标目录下的 1alog.txt 日志文件中。
"""

import logging
import os
import shutil

LOG_FILENAME = "1alog-batch_fix_ext_by_header.txt"
# HEIF/HEIC 常见 ISO BMFF 品牌标识 (位于文件第 8~12 字节)
HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1"}


def setup_logging(log_dir: str) -> str:
    """配置日志系统：同时输出到控制台和目标目录下的日志文件。"""
    log_path = os.path.join(log_dir, LOG_FILENAME)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s - %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return log_path


def get_target_folder() -> str:
    """提示用户输入要处理的目录，直接回车返回脚本当前运行目录。"""
    default_dir = os.getcwd()
    while True:
        user_input = input(
            f"请输入要处理的目录路径（直接回车默认当前运行目录: {default_dir}）:\n> "
        ).strip()

        # 兼容直接拖拽文件夹到终端时自动带入的首尾引号
        if user_input:
            target_dir = user_input.strip("\"'").strip()
        else:
            target_dir = default_dir

        target_dir = os.path.abspath(target_dir)
        if os.path.isdir(target_dir):
            return target_dir

        print(f"错误: 目录不存在或不可访问 -> {target_dir}，请重新输入。\n")


def get_output_folder() -> str | None:
    """提示用户输入修改后文件的导出目录，直接回车表示在原目录直接修改。"""
    user_input = input(
        "请输入修改后文件的导出目录（直接回车表示在原目录直接修改，无备份，原文件名将丢失）:\n> "
    ).strip()

    if user_input:
        output_dir = user_input.strip("\"'").strip()
        output_dir = os.path.abspath(output_dir)
        return output_dir
    return None


def confirm_inplace_rename() -> bool:
    """询问用户是否确定直接在原目录修改文件。"""
    confirm = input(
        "警告：您选择在原目录直接修改文件，没有备份，原文件名将丢失。\n"
        "确认要继续吗？(输入 yes 确认，其他任意输入取消): "
    ).strip().lower()
    return confirm == "yes"


def get_real_ext(file_path: str) -> str | None:
    """读取文件头魔数，返回图片真实扩展名；非支持格式返回 None。"""
    try:
        if not os.path.isfile(file_path):
            return None

        with open(file_path, "rb") as f:
            header = f.read(12)

        if len(header) < 3:
            return None
        if header.startswith(b"\xFF\xD8\xFF"):
            return ".JPG"
        if header.startswith(b"\x89PNG\r\n\x1a\n"):
            return ".PNG"
        if len(header) >= 12 and header[4:8] == b"ftyp" and header[8:12] in HEIC_BRANDS:
            return ".HEIC"
    except Exception as e:
        logging.error(f"无法读取文件 {file_path}: {e}")
    return None


def main() -> None:
    folder = get_target_folder()
    output_folder = get_output_folder()

    inplace = output_folder is None
    if inplace:
        if not confirm_inplace_rename():
            print("操作已取消。")
            return
        logging.info("模式：在原目录直接修改（无备份，原文件名将丢失）")
    else:
        try:
            os.makedirs(output_folder, exist_ok=True)
        except Exception as e:
            print(f"错误: 无法创建导出目录 -> {output_folder}: {e}")
            return
        logging.info(f"模式：将修改后的文件导出至 -> {output_folder}")

    log_path = setup_logging(folder)
    script_path = os.path.abspath(__file__)

    renamed_count = 0
    copied_count = 0
    skipped_conflict = 0
    skipped_nochange = 0

    logging.info("--- 开始处理文件 ---")
    logging.info(f"源目录: {folder}")
    if output_folder:
        logging.info(f"导出目录: {output_folder}")

    for filename in sorted(os.listdir(folder)):
        path = os.path.join(folder, filename)

        # 跳过脚本自身、脚本文件、日志文件及子目录
        if (
            os.path.abspath(path) == script_path
            or filename == LOG_FILENAME
            or filename.lower().endswith(".py")
            or not os.path.isfile(path)
        ):
            continue

        real_ext = get_real_ext(path)
        if not real_ext:
            continue

        # 忽略大小写检查后缀是否已匹配
        if filename.upper().endswith(real_ext):
            skipped_nochange += 1
            continue

        stem, _ = os.path.splitext(path)
        new_name = os.path.basename(stem) + real_ext

        if inplace:
            # 原地重命名模式：直接修改源文件，无备份
            new_path = stem + real_ext

            # 处理重名冲突（排除仅大小写不同的情况，此处因上面已忽略大小写判断，只会出现不同原后缀冲突）
            if os.path.exists(new_path):
                logging.warning(f"跳过（目标文件已存在）: {filename} -> {new_name}")
                skipped_conflict += 1
                continue

            try:
                os.rename(path, new_path)
                logging.info(f"成功: {filename} -> {new_name}")
                renamed_count += 1
            except Exception as e:
                logging.error(f"重命名失败 {filename}: {e}")
        else:
            # 导出模式：复制到输出目录并重命名，保留原文件
            dst_path = os.path.join(output_folder, new_name)

            if os.path.exists(dst_path):
                logging.warning(f"跳过（导出目标文件已存在）: {filename} -> {new_name}")
                skipped_conflict += 1
                continue

            try:
                shutil.copy2(path, dst_path)
                logging.info(f"成功: {filename} -> {os.path.join(output_folder, new_name)}")
                copied_count += 1
            except Exception as e:
                logging.error(f"复制失败 {filename}: {e}")

    logging.info("--- 处理完成 ---")
    if inplace:
        logging.info(
            f"共重命名 {renamed_count} 个文件，冲突跳过 {skipped_conflict} 个，无需修改 {skipped_nochange} 个"
        )
    else:
        logging.info(
            f"共复制 {copied_count} 个文件，冲突跳过 {skipped_conflict} 个，无需修改 {skipped_nochange} 个"
        )
    logging.info(f"日志文件已保存至: {log_path}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已取消操作。")
    finally:
        # 防止双击运行时脚本执行完立即关闭窗口
        print("\n" + "=" * 30)
        input("按回车键(Enter)退出程序...")


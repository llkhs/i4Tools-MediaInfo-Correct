import os
import logging

# 1. 配置日志系统：同时输出到控制台和文件
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler("1alog-ReEndName.txt", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def get_real_ext(file_path):
    try:
        # 排除目录，只处理文件
        if not os.path.isfile(file_path):
            return None
            
        with open(file_path, 'rb') as f:
            header = f.read(12)
            if header.startswith(b'\xFF\xD8\xFF'):
                return '.JPG'
            elif header.startswith(b'\x89PNG\r\n\x1a\n'):
                return '.PNG'
            if b'ftyp' in header and b'he' in header:
                return '.HEIC'
    except Exception as e:
        logging.error(f"无法读取文件 {file_path}: {e}")
    return None

def main():
    folder = r"./"
    count = 0
    
    logging.info("--- 开始处理文件 ---")
    
    for f in os.listdir(folder):
        path = os.path.join(folder, f)
        
        # 跳过脚本自身和日志文件，避免错误
        if f == "log.txt" or f.endswith(".py"):
            continue
            
        ext = get_real_ext(path)
        
        if ext:
            # 检查当前后缀是否不匹配（忽略大小写）
            if not f.upper().endswith(ext):
                new_path = os.path.splitext(path)[0] + ext
                
                # 处理重名冲突
                if os.path.exists(new_path):
                    logging.warning(f"跳过: {os.path.basename(new_path)} 已存在")
                    continue
                
                try:
                    os.rename(path, new_path)
                    logging.info(f"成功: {f} -> {os.path.basename(new_path)}")
                    count += 1
                except Exception as e:
                    logging.error(f"重命名失败 {f}: {e}")

    logging.info(f"--- 处理完成，共重命名 {count} 个文件 ---")

if __name__ == "__main__":
    main()
    # 2. 防止脚本执行完立即关闭窗口
    print("\n" + "="*30)
    input("按回车键(Enter)退出程序...")

# i4Tools-MediaInfo/Exif-Correct
## Correcting and repairing media data exported by i4tools.

It primarily relies on the file header magic numbers to correct the filename extension and to fix the actual time stored in the EXIF data. The media files exported by i4tools have names that reflect the date they were saved in the album; this script can be used to recover that original date from the filename. The ideal outcome is that when the files are imported back into the phone’s album using i4tools, their correct timestamps can be identified, allowing them to be displayed and sorted properly.

它主要通过文件头中的特殊标识符来修正文件名后缀，并调整EXIF数据中记录的实际时间。"爱思助手"生成的媒体文件名反映了这些文件在相册中被保存的时间，而该脚本则可用于从文件名中获取这一时间信息。理想情况下，当这些经过修正的媒体文件通过i4tools重新导入到手机相册中时，其正确的时间戳就能被识别出来，从而实现正确的日期显示与相册排序。

---
## 🔴警告：请使用副本去操作修正，本项目无法保证100%正确修正文件，若出现文件丢失，本项目概不负责！
## 🔴Warning: Please use a copy to make the corrections; this service does not guarantee 100% accurate correction of the files. In the event that the files are lost, this service will not be held responsible!


## 脚本的测试结果

### 生成测试文件：[`generate_test_files.py`](https://github.com/llkhs/i4Tools-MediaInfo-Correct/blob/master/generate_test_files.py)

运行脚本后在当前目录下创建：

```
F:\abc\
├── generate_test_files.py          # 测试文件生成脚本
├── source\                         # 三个脚本共用的测试源目录
│   ├── IMG_2026_05_01_12_30_00.jpg    ← 带时间戳，适用 exif_date 脚本
│   ├── IMG_2026_05_01_12_30_01.heic
│   ├── IMG_2026_05_01_12_30_02.mov
│   ├── IMG_2026_05_01_12_30_03.png
│   ├── IMG_2026_05_01_12_30_04.webp
│   ├── IMG_2026_05_01_12_30_05.mp4
│   ├── IMG_2026_05_01_12_30_06.jpeg
│   ├── EVENT_2026_06_01_10_00_00.HEIC  ← 同名对，适用 pick_media 脚本
│   ├── EVENT_2026_06_01_10_00_00.MOV   ← 同名对
│   ├── EVENT_2026_06_01_10_00_01.JPG   ← 同名对
│   ├── EVENT_2026_06_01_10_00_01.MP4   ← 同名对
│   ├── fake_heic_is_jpg.heic          ← 核心场景：.heic 后缀但 JPG 头，适用 ext_by_header
│   ├── fake_heic_is_jpg2.HEIC
│   ├── dat_is_jpg.dat
│   ├── jpg_header_but_png_ext.jpg
│   ├── png_header_but_jpg_ext.png
│   ├── bin_is_png.bin
│   ├── txt_is_jpg.txt
│   ├── readme.txt                     ← 边界文件，三脚本均跳过
│   ├── empty_file.jpg
│   ├── broken_header.jpg
│   └── no_date_image.jpg
└── output\                          # 输出目录
    ├── test_log_for_pick_media.log   ← 供 pick_media_by_log.py 使用（关键词：Invalid XMP）
    └── generate_test_files_log.txt   ← 生成脚本自己的运行日志
```

## 三个脚本对于测试文件的执行结果：

### [`batch_fix_ext_by_header.py`](https://github.com/llkhs/i4Tools-MediaInfo-Correct/blob/master/batch_fix_ext_by_header.py)：自动修正错误或缺失的文件扩展名

| 文件（测试前） | 文件头 | 测试后结果 | 说明 |
|---|---|---|---|
| `fake_heic_is_jpg.heic` | `FF D8 FF` (JPG) | ✅ `fake_heic_jpg.JPG` | 你的核心场景：`.heic` 后缀但实为 JPG，被正确修正 |
| `fake_heic_is_jpg2.HEIC` | `FF D8 FF` (JPG) | ✅ `fake_heic_jpg2.JPG` | 大写 `.HEIC`，同理被修正 |
| `unknown.dat` | `FF D8 FF` (JPG) | ✅ `unknown.JPG` | 非图片后缀但实为 JPG，也被修正 |
| `real_photo.jpg` | `FF D8 FF` (JPG) | 不变（跳过） | 后缀已正确 |
| `real_image.png` | `89PNG...` (PNG) | 不变（跳过） | 后缀已正确 |
| `real_heic.heic` | `ftyp...heic` (真 HEIC) | 不变（跳过） | 真正的 HEIC，后缀正确 |
| `not_image.txt` | 文本内容 | 不变（跳过） | 非支持格式 |

| 脚本 | 测试重点 | 结果 |
|-------|----------|---------|
| [`batch_fix_exif_date_from_filename.py`](https://github.com/llkhs/i4Tools-MediaInfo-Correct/blob/master/batch_fix_exif_date_from_filename.py) | 文件名 `YYYY_MM_DD_HH_MM_SS` 时间戳被正确解析，6 个真实媒体格式文件成功处理 | ✅ 通过 |
| [`pick_media_by_log.py`](https://github.com/llkhs/i4Tools-MediaInfo-Correct/blob/master/pick_media_by_log.py) | 日志关键词 `Invalid XMP` 命中 → 复制 `EVENT_*` 和 `IMG_*` 的全部同名后缀文件（5 个） | ✅ 通过 |


---
## 🔴警告：请使用副本去操作修正，本项目无法保证100%正确修正文件，若出现文件丢失，本项目概不负责！
## 🔴Warning: Please use a copy to make the corrections; this service does not guarantee 100% accurate correction of the files. In the event that the files are lost, this service will not be held responsible!
---
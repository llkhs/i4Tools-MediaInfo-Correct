# i4Tools-MediaInfo/Exif-Correct
Correcting and repairing media data exported by i4tools.

It primarily relies on the file header magic numbers to correct the filename extension and to fix the actual time stored in the EXIF data. The media files exported by i4tools have names that reflect the date they were saved in the album; this script can be used to recover that original date from the filename. The ideal outcome is that when the files are imported back into the phone’s album using i4tools, their correct timestamps can be identified, allowing them to be displayed and sorted properly.
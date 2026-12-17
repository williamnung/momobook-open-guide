#!/system/bin/sh
(
sleep 2
if [ -e /sys/block/zram0/disksize ] && ! /system/bin/grep -q zram0 /proc/swaps; then
/system/bin/swapoff /dev/block/zram0 2>/dev/null
echo 1 > /sys/block/zram0/reset
echo lz4 > /sys/block/zram0/comp_algorithm
echo 1610612736 > /sys/block/zram0/disksize
/system/bin/mkswap /dev/block/zram0
/system/bin/swapon -p 32767 /dev/block/zram0
fi
/system/bin/cat /proc/swaps > /cache/momobook_zram.log 2>&1
) &

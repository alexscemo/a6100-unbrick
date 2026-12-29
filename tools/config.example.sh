# Copy to config.sh (ignored by git) and fill in with values from YOUR camera.
# Never reuse hashes, sizes or images from someone else's body.

TK=$HOME/zv-e10-toolkit/fastboot        # clone of github.com/dino2048/zv-e10-toolkit, with its .venv
BENCH=$HOME/a6100-bench                 # dumps land here
BACKUP_DIR=/mnt/c/path/to/backups       # second copy, ideally on another disk

# Fill in after the read-only dump (gate 2):
TARGET=                                 # damaged file, path inside the /usr image, e.g. /lib/example.so
BROKEN_SIZE=                            # its size in bytes in the dump
STOCK_FILE=                             # full path to your own known-good copy of that file
STOCK_MD5=                              # md5 of STOCK_FILE

# Fill in just before the write (gate 3):
DUMP=                                   # gate 2 folder holding usr_broken.img and usr_fixed.img
PART_SIZE=                              # nflasha15 size in bytes, as gate 2 printed it
BROKEN_MD5=                             # md5 of usr_broken.img
FIXED_MD5=                              # md5 of usr_fixed.img
WBI_MD5=                                # md5 of wbi_before.img (nflasha5)
I_ACCEPT_THE_RISK=no                    # gate 3 refuses to run until this is yes

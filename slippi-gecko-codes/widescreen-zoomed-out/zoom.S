# Injected at 8002A74C, the shared end of the game's 8002A4AC, which the match
# camera's draw callback runs to copy the camera the game worked out into the
# CObj it draws with, FOV included. Every camera type sets the FOV first, so
# this never compounds. r30 is that CObj, and ZOOM (from the build script)
# scales its FOV.
#
# The camera's own state (80452C68), which the game's logic uses, is untouched:
# changing the FOV there would also make the camera move in to compensate.
    .globl _start
_start:
    bl      1f
    .float  ZOOM
1:  mflr    r3                  # LR is restored from the stack right after.
    lfs     f0, 0(r3)
    lfs     f1, 0x40(r30)       # CObj perspective FOV
    fmuls   f1, f1, f0
    stfs    f1, 0x40(r30)
    lwz     r0, 60(r1)          # Replaced instruction

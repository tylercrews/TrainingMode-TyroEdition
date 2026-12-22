# Injected at 80030828, in 800307D0, which works out how far left and right the
# camera sees from the CObj's aspect (f30) and FOV (f1).
#
# Onett's cars run this in the game's logic, not while drawing, and roll the
# game's RNG when one passes the edge of the view, so a wider view on one side
# could desync there. On Onett, use what an unmodified game would: the camera's
# own FOV and the aspect the CObj has without Widescreen. The other callers
# (Dream Land's background and sound panning) only place things, so they keep
# the real view.
    .globl _start
_start:
    lis     r5, 0x804A
    lwz     r5, -0x18B0(r5)     # 8049E750, the stage (stc_stage + 0x88)
    cmpwi   r5, 20              # GRKIND_ONETT
    bne     1f
    lis     r5, 0x8045
    lfs     f1, 0x2CAC(r5)      # 80452CAC, the camera's FOV
    lfs     f30, -32148(r2)     # 1.2173333, vanilla's aspect
1:  fmuls   f1, f2, f1          # Replaced instruction

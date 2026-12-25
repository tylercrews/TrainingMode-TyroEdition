# To be inserted at 8014e5f8

.include "Common.s"

# r5 = which of the 5 sausages is thrown, 0-indexed
# r3 contains the ones it can be this time, without the last two
# r4 contains the offset of the random one of those

CharRng_FetchSetting r6, CharRng_Setting_GnW_Chef, RandomSausage

cmpwi r6, 0 # 0 = default setting
beq+ RandomSausage
subi r5, r6, 1 # 1-5 gotta be 0-indexed
b Exit

RandomSausage:
  # original line
  lwzx r5, r3, r4

Exit:

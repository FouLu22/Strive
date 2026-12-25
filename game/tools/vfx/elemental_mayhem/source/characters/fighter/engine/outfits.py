"""What she wears. Every outfit has its own cut (jacket, sleeves, skirt, trousers, shoes) and its own colours; the body, the moves, the face and the hair stay the same."""
from options import OUTFIT

WHITE = '3a2c44', '66597c 7f7294 9a8eac b3a8c0 cac1d1 ddd6df ece7ea f8f5f2'
CREAM = '43302e', '7a6660 94807a ad9b91 c4b4a8 d8cbbd e8ddcf f3ebdf fbf6ee'
WHITE5 = '3a2c44', '7f7294 aa9fba cac1d1 e4dee5 f8f5f2'
RED = '2c0c18', '430f1e 5a1423 701928 861e2c 9b2430 ae2b35 c0353b d04543'
RED5 = '2c0c18', '4a1120 6a1726 8e1f2c b02c36 ca3b3e'
WINE = '1e0c16', '2c1220 3c1828 4e1e30 602539 722d43 84374e'
BLACK = '0e0c16', '16141f 1e1c2a 272535 312f42 3b3a50 48475f 56566f 66667f'
BLACK5 = '0e0c16', '1a1824 262433 343245 454459 5a5971'
GOLD5 = '37231a', '8a5a22 b27a2c d09a3c e4b850 f4d678'
SHOE = '0e0c16', '16141f 1f1d2b 292738 343246 414056'
ROSE = '3c1a26', '8c4450 a85a62 c47876 d8948c e6aea2 f0c4b8'
BLUE = '141a30', '1c2748 24345e 2d4274 38528a 4263a0 4f74b2 6489c2 7c9ed0'
BLUE5 = '141a30', '22315a 304678 41609a 5a7eb8 7ea0d0'
# skirt: opening angle | lengths round her (0 front .. 180 back) | flare | hem, inside
FULL = dict(neck='scarf', sun=True, sleeve='short', guard='guard', leg='baggy', shoe='boot', skirt='coat', tails='scarf', belt='gold', ramp={})
OUT = {
 'now': FULL,
 'kungfu': dict(neck='mandarin', sun=False, sleeve='cap', guard='wrap', leg='slim', shoe='slipper', skirt='panels', tails='belt', belt='sash', chest='qipao',
    ramp=dict(coat=RED, trim=GOLD5, sash=GOLD5, vio=WINE, plum=BLACK, guard=WHITE5, wrap=WHITE5, boot=SHOE, leather=WHITE5, red=RED)),
 'karate': dict(neck='gi', sun=False, sleeve='gi', guard=None, leg='straight', shoe='bare', skirt='short', tails=None, belt='sash', chest='gi',
    ramp=dict(coat=WHITE, trim=('3a2c44', '66597c 8d80a0 a99eb9 bdb3c8 cfc6d6'), sash=RED5, vio=WHITE, plum=WHITE, wrap=RED5, under=RED5)),
 'shrine': dict(neck='gi', sun=False, sleeve='wide', guard=None, leg='baggy', shoe='tabi', skirt='hakama', tails=None, belt='sash', chest='gi',
    ramp=dict(coat=WHITE, trim=RED5, sash=GOLD5, vio=RED, plum=RED, skirt=RED, boot=WHITE5, leather=WHITE5, under=WHITE5)),
 'ninja': dict(neck='scarf', sun=False, sleeve='none', guard='long', leg='slim', shoe='shin', skirt='flaps', tails='scarf', belt='sash', chest='gi',
    ramp=dict(coat=BLACK, trim=RED5, sash=RED5, vio=RED, plum=('0e0c16', '14121c 1b1925 23212f 2c2a3a 363445 424052'), guard=BLACK5, wrap=BLACK5, boot=SHOE, leather=BLACK5, under=BLACK5)),
 'wuxia': dict(neck='gi', sun=True, sleeve='wide', guard=None, leg='slim', shoe='high', skirt='robe', tails='belt', belt='sash', chest='gi',
    ramp=dict(coat=WHITE, trim=BLUE5, sash=BLUE5, vio=BLUE, plum=BLUE, boot=WHITE5, leather=WHITE5, under=BLUE5, red=BLUE)),
}
HAIR_WHITE = '463c60', '564e72 726a8e 9088aa aea8c4 c8c4d8 dcdae8 ecebf4 fbfbff'
HAIR_RED = '26080f', '430d15 60131b 801b20 a22526 c0312a d64532 e8603f f5855a'
STREAK = '4a4260', '9d96b4 c3bed4 e2dfea f6f5fa ffffff'
SHRINE = dict(neck='gi', sun='belt', sleeve='wide', guard=None, leg='baggy', shoe='tabi', skirt='hakama', tails='belt', belt='obi', chest='shrine', rich=True)
CLOTH = dict(coat=WHITE, trim=RED5, sash=GOLD5, vio=RED, plum=RED, skirt=RED, boot=WHITE5, leather=WHITE5, under=WHITE5, red=RED, petal=('8c4450', 'd9a9b4 f3e3e8 ffffff'), rose=('5a1423', '9b2430 c63a42 e0555a'))
OUT['shrine_white'] = dict(SHRINE, hair=HAIR_WHITE, streak=STREAK, ramp=dict(CLOTH, hair=HAIR_WHITE, streak=STREAK, bow=RED5))
OUT['shrine_red'] = dict(SHRINE, hair=HAIR_RED, streak=STREAK, ramp=dict(CLOTH, hair=HAIR_RED, streak=STREAK, bow=WHITE5))
# the simple first design, white hair, one red strand in the fringe, nothing beside her face
RED_LOCK = '3c0a16', '74141f a01f2b c42b33 da3a38 ea5442'
OUT['shrine_simple'] = dict(OUT['shrine'], hair=HAIR_WHITE, streak=RED_LOCK, tailstreak=False, sidelocks=False, ramp=dict(OUT['shrine']['ramp'], hair=HAIR_WHITE, streak=RED_LOCK))
if OUTFIT not in OUT: raise SystemExit(f'No outfit {OUTFIT}. There are: ' + ', '.join(OUT))
O = OUT[OUTFIT]

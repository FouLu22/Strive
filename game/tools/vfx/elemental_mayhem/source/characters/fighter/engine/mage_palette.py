"""The mage's colours. Each has a place in one ramp, dark to light.
POSTED: as in the first picture of her (seen through a dimmed viewer). GAME: the same colours in the game."""
_T = '''
ink0 0d0b11 0f0b13
ink1 15141a 15141a
ink2 191828 19182a
ink3 1f222c 1c222e
ink4 161020 190f22
inkv 221c2b 261b2d
inkr 241918 2b1718
inkm 241215 2f0d15
slate 313338 2f3339
navy1 272433 282435
navy2 292843 292847
navy3 343450 323454
navy4 3b3b5f 383b65
navy5 414268 3c436e
navy6 45446c 434472
navyv 423d66 433d6c
navy7 54507e 545084
plum1 433d4f 463c52
plum2 4c444d 51424f
plum3 63595e 6a575e
vio0 311f40 3a1b44
vio1 402b4f 4c2653
vio2 4e335d 5e2c63
vio3 5c3c70 6c3577
vio4 65427d 773a85
vio5 6d4589 823b91
eye 836295 965b9d
red1 412222 511922
red2 3d201c 4d161a
red3 582c27 701b25
red4 5a312a 712427
red5 69322b 861d27
red6 71392f 8e252a
red7 874435 aa2b2d
red8 8f4c38 b33430
red9 a45640 cd3a36
reda a95d43 d24238
bro1 30251c 37231a
bro2 3f2d2a 4a292a
bro3 3f2c1c 4b2717
bro4 473834 513532
bro5 4f3420 612d19
bro6 584034 683a30
bro7 5f4a38 6e4532
bro8 604c46 6e4744
org1 75452d 903623
org2 b67943 db692a
gol1 624f2f 704a24
gol2 795e39 8d572c
gol3 886336 a15923
gol4 9b7e44 b0772c
gol5 b3904c cd882d
gol6 bd9c53 d69434
gol7 cda252 ec982b
gol8 d2af5b eea735
gol9 e4cb74 f9c653
ski1 755238 8c4830
ski2 8a6d55 9f664f
ski3 a48c66 b6875b
ski4 ae815d cc7652
ski5 c6a26e e09a5d
ski6 e1c095 fab989
ski7 e6c99c fdc290
skir c8aa99 dea395
whit e5cfb4 f7caae
pale e5dedd ebdcdd
grey a998a3 b595a5
blus dba683 f7a57c
lipp c08a68 e3795c
ski8 a87654 c86949
golx a68b4b bb8431
teal 3d4250 364452
'''
POSTED, GAME = {}, {}
for _l in _T.split('\n'):
    if _l:
        n, a, b = _l.split()
        POSTED[n], GAME[n] = a, b
INKS = ['ink0', 'ink1', 'ink2', 'ink3', 'inkv', 'inkr', 'inkm', 'navy1']

# Two-letter codes for hand-placed pixels (Canvas.put): '..' leaves a pixel, '__' clears it.
CODE = {'i0': 'ink0', 'i1': 'ink1', 'i2': 'ink2', 'i3': 'ink3', 'i4': 'ink4', 'iv': 'inkv', 'ir': 'inkr', 'im': 'inkm', 'sl': 'slate',
        'nv': 'navyv', 'p1': 'plum1', 'p2': 'plum2', 'p3': 'plum3', 'EY': 'eye', 'ra': 'reda', 'gx': 'golx', 'Sr': 'skir',
        'WH': 'whit', 'PA': 'pale', 'GR': 'grey', 'tl': 'teal'}
CODE |= {f'n{i}': f'navy{i}' for i in range(1, 8)} | {f'v{i}': f'vio{i}' for i in range(6)} | {f'r{i}': f'red{i}' for i in range(1, 10)}
CODE |= {f'b{i}': f'bro{i}' for i in range(1, 9)} | {f'o{i}': f'org{i}' for i in (1, 2)} | {f'g{i}': f'gol{i}' for i in range(1, 10)}
CODE |= {'BL': 'blus', 'LP': 'lipp'}
CODE |= {f'S{i}': f'ski{i}' for i in range(1, 9)}

# One step darker, per material: used for the shadow one form throws on another.
RAMPS = ['ink0 ink2 navy1 navy2 navy3 navy4 navy5 navy6 navy7', 'ink1 inkv plum1 plum2 plum3', 'red1 red3 red4 red5 red6 red7 red8 red9 reda',
         'bro3 bro5 gol1 gol2 gol3 gol4 gol5 gol6 gol7 gol8 gol9', 'bro2 bro4 bro6 ski1 ski2 ski4 ski5 ski6 ski7', 'vio0 vio1 vio2 vio3 vio4 vio5',
         'inkr bro2 bro4 bro7 bro8']
DARKER = {}
for _r in RAMPS:
    _r = _r.split()
    for _a, _b in zip(_r, _r[1:]):
        DARKER.setdefault(_b, _a)
DARKER |= {'navyv': 'navy4', 'org2': 'gol3', 'org1': 'bro5', 'golx': 'gol3', 'ski3': 'ski1'}

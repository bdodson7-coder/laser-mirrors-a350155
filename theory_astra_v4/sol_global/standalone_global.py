"""Exact A350155 certificate with a telescoping beam potential.
Run with Python 3.9+ and assertions enabled. The default uses the standard
library. --fast uses g++ (C++17) for the exhaustive local-window checks.
Window verifier and integer tables adapted from theory_astra_v3/standalone.py.
"""
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import ctypes, json, os, subprocess, sys, tempfile

if not __debug__:
    raise RuntimeError('Enable assertions')
if os.name=='nt':
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),64)
here=Path(__file__).resolve().parent
D=[(-1,0),(0,-1),(1,0),(0,1)]
offsets=[(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)]
flip=(0,2,1)
embedded = {'small.json': '[["B"], ["BB", "BS"], ["BBB", "SBS", "B.S"], ["BBBB", "BBS.", "BSSS", "BBSS"], ["BBB.B", "SBBBB", "S.SBB", "BSBSS", "BBS.S"], ["BBBSBB", "BB..BB", "SBSSBS", ".SSBB.", "BBBBSS", "B.BS.S"], ["B.BSB.B", "SSBBBBB", ".SSBBB.", "SB.S.BS", ".SSBSS.", "BBBSSSS", "B.BSS.S"]]', 'primary.json': '["2.31259761", ["1110", "1111", "1111", "0111"], true, [[[0, 0, -1, -1, -1, 0, 0, -1], -2347474070], [[0, 0, 0, 0, 0, 0, 0, -1], -7736265795], [[0, 0, 0, 0, 1, 0, 0, -1], -6939052143], [[0, 0, 0, 0, 2, 0, 0, -1], 4229269447], [[0, 0, 0, 1, 0, 0, 0, -1], -12431213870], [[0, 0, 0, 1, 1, 0, 2, 0], 1467008438], [[0, 0, 0, 1, 1, 0, 2, 1], 0], [[0, 0, 0, 1, 1, 1, 0, 0], 7395506751], [[0, 0, 0, 1, 1, 1, 0, 1], -7931574330], [[0, 0, 0, 1, 1, 1, 1, 0], 5238993980], [[0, 0, 0, 1, 2, 0, 0, -1], -8643157760], [[0, 0, 0, 1, 2, 0, 2, 0], -1035849548], [[0, 0, 0, 1, 2, 0, 2, 1], -1], [[0, 0, 0, 1, 2, 1, 1, 0], 4905320642], [[0, 0, 0, 2, 0, 0, 0, -1], -3041317719], [[0, 0, 0, 2, 1, 0, 2, 0], 4571436793], [[0, 0, 0, 2, 1, 0, 2, 1], -1], [[0, 0, 0, 2, 1, 1, 0, 0], 0], [[0, 0, 0, 2, 1, 1, 0, 1], 0], [[0, 0, 0, 2, 1, 1, 1, 1], -6815540861], [[0, 0, 0, 2, 2, 0, 2, 0], -1324040181], [[0, 0, 0, 2, 2, 0, 2, 1], -1], [[0, 0, 0, 2, 2, 1, 1, 0], 2699571658], [[0, 0, 0, 2, 2, 1, 1, 1], 0], [[0, 0, 1, 0, 0, 0, 0, -1], -10412775576], [[0, 0, 1, 0, 1, 0, 0, -1], -4067130556], [[0, 0, 1, 1, 0, 0, 0, -1], -7404730771], [[0, 0, 1, 1, 1, 0, -1, 0], 3008044804], [[0, 0, 1, 1, 1, 0, -1, 1], 0], [[0, 0, 1, 1, 1, 0, 0, -1], -1626770377], [[0, 0, 1, 1, 1, 1, 0, 0], 2710013425], [[0, 0, 1, 1, 1, 1, 0, 1], -1365867168], [[0, 0, 1, 1, 1, 1, 1, 1], 918174500], [[0, 0, 1, 1, 2, 0, -1, 0], 3008044804], [[0, 0, 1, 1, 2, 0, -1, 1], 0], [[0, 0, 1, 1, 2, 1, 1, 0], 5202337934], [[0, 0, 1, 2, 1, 0, -1, 0], -3008044805], [[0, 0, 1, 2, 1, 0, -1, 1], -1], [[0, 0, 1, 2, 1, 0, 0, -1], -2744848622], [[0, 0, 1, 2, 1, 1, 0, 1], -1], [[0, 0, 1, 2, 1, 1, 1, 1], -8397976961], [[0, 0, 1, 2, 2, 0, -1, 0], -3008044805], [[0, 0, 1, 2, 2, 0, 0, -1], 3483945595], [[0, 0, 1, 2, 2, 1, 0, 1], -1], [[0, 0, 1, 2, 2, 1, 1, 0], 5365861427], [[0, 0, 2, -1, -1, 0, 0, -1], -32], [[0, 1, -1, -1, -1, 0, 0, -1], -940897737], [[0, 1, 0, 0, 0, 0, 0, -1], -14954486330], [[0, 1, 0, 0, 1, 0, 0, -1], -3243047596], [[0, 1, 0, 1, 0, 0, 0, -1], -11361730323], [[0, 1, 0, 1, 1, -1, 0, 1], -1], [[0, 1, 0, 1, 1, -1, 1, 0], -1], [[0, 1, 0, 1, 1, -1, 1, 1], -1], [[0, 1, 0, 1, 1, 0, 2, 0], -1], [[0, 1, 0, 1, 1, 0, 2, 1], 0], [[0, 1, 0, 1, 2, -1, 0, 0], -1], [[0, 1, 0, 1, 2, -1, 1, 0], 5259504012], [[0, 1, 0, 1, 2, -1, 1, 1], 9743382264], [[0, 1, 0, 1, 2, 0, 0, -1], -9824948136], [[0, 1, 0, 1, 2, 0, 2, 0], -5039558996], [[0, 1, 0, 2, 0, 0, 0, -1], -10553321655], [[0, 1, 0, 2, 1, -1, 1, 0], -1], [[0, 1, 0, 2, 1, -1, 1, 1], -1], [[0, 1, 0, 2, 1, 0, 2, 0], -1], [[0, 1, 0, 2, 1, 0, 2, 1], -1], [[0, 1, 0, 2, 1, 1, 0, 0], -1], [[0, 1, 0, 2, 1, 1, 0, 1], -1], [[0, 1, 0, 2, 1, 1, 1, 0], 2236791820], [[0, 1, 0, 2, 2, -1, 0, 0], 6815540860], [[0, 1, 0, 2, 2, -1, 0, 1], -5537074379], [[0, 1, 0, 2, 2, 0, 2, 0], -1669259975], [[0, 1, 0, 2, 2, 0, 2, 1], -3894688342], [[0, 1, 0, 2, 2, 1, 0, 1], -1], [[0, 1, 0, 2, 2, 1, 1, 0], 0], [[0, 1, 1, 0, 0, 0, 0, -1], -2823976455], [[0, 1, 1, 0, 2, 0, 0, -1], -1255145399], [[0, 1, 1, 1, 0, 0, 0, -1], -4759026494], [[0, 1, 1, 1, 1, -1, 0, 0], 0], [[0, 1, 1, 1, 1, 0, 2, 0], -2248914480], [[0, 1, 1, 1, 1, 0, 2, 1], 0], [[0, 1, 1, 1, 1, 1, 0, 0], -3522042093], [[0, 1, 1, 1, 1, 1, 0, 1], -327092082], [[0, 1, 1, 1, 1, 1, 1, 0], 928053317], [[0, 1, 1, 1, 2, -1, 0, 0], 1726653684], [[0, 1, 1, 1, 2, 0, -1, 1], -1], [[0, 1, 1, 1, 2, 0, 2, 0], 1512801977], [[0, 1, 1, 1, 2, 0, 2, 1], -1], [[0, 1, 1, 2, 1, -1, 0, 0], -4161683175], [[0, 1, 1, 2, 1, -1, 1, 0], 0], [[0, 1, 1, 2, 1, -1, 1, 1], 0], [[0, 1, 1, 2, 1, 0, -1, 0], 0], [[0, 1, 1, 2, 1, 0, -1, 1], 0], [[0, 1, 1, 2, 1, 0, 0, -1], -8637825529], [[0, 1, 1, 2, 1, 0, 2, 0], -10066081913], [[0, 1, 1, 2, 1, 0, 2, 1], 0], [[0, 1, 1, 2, 1, 1, 0, 0], 5039558995], [[0, 1, 1, 2, 1, 1, 0, 1], -1], [[0, 1, 1, 2, 1, 1, 1, 0], -5292569305], [[0, 1, 1, 2, 2, -1, 0, 1], -14475012103], [[0, 1, 1, 2, 2, -1, 1, 0], -1475901131], [[0, 1, 1, 2, 2, -1, 1, 1], -10493716976], [[0, 1, 1, 2, 2, 0, -1, 0], -6836893404], [[0, 1, 1, 2, 2, 0, -1, 1], -1], [[0, 1, 1, 2, 2, 0, 2, 0], 6147478619], [[0, 1, 1, 2, 2, 1, 0, 0], 4736313269], [[0, 1, 1, 2, 2, 1, 1, 0], -2752510802], [[0, 1, 1, 2, 2, 1, 1, 1], 0], [[0, 1, 2, 0, 0, 0, 0, -1], -7241864236], [[0, 1, 2, 0, 1, 0, 0, -1], -9322262600], [[0, 1, 2, 0, 2, 0, 0, -1], 922348489], [[0, 1, 2, 1, 0, 0, 0, -1], -1143938205], [[0, 1, 2, 1, 1, -1, 0, 0], -1], [[0, 1, 2, 1, 1, 1, 1, 0], -4087536941], [[0, 1, 2, 1, 2, -1, 0, 0], 767759416], [[0, 1, 2, 1, 2, -1, 0, 1], 0], [[0, 1, 2, 1, 2, 0, -1, 0], -801468733], [[0, 1, 2, 1, 2, 1, 0, 1], -1234740024], [[0, 1, 2, 1, 2, 1, 1, 0], 6670176342], [[0, 1, 2, 1, 2, 1, 1, 1], 14067694759], [[0, 1, 2, 2, 1, 0, 0, -1], -5641420479], [[0, 1, 2, 2, 1, 1, 0, 0], 1537565000], [[0, 1, 2, 2, 2, -1, 0, 0], 10361802204], [[0, 1, 2, 2, 2, -1, 0, 1], 10361802204], [[0, 1, 2, 2, 2, 1, 0, 1], 0], [[0, 1, 2, 2, 2, 1, 1, 0], -937111632], [[0, 1, 3, -1, -1, 0, 0, -1], -184553037], [[0, 2, -1, -1, -1, 0, 0, -1], -5206387820], [[0, 2, 0, 0, 1, 0, 0, -1], -1323055112], [[0, 2, 0, 1, 1, -1, 1, 1], -1], [[0, 2, 0, 1, 1, 0, 0, -1], -1323055112], [[0, 2, 0, 1, 1, 0, 2, 0], -1], [[0, 2, 0, 1, 1, 1, 1, 1], -1], [[0, 2, 0, 1, 2, -1, 1, 1], 5338071028], [[0, 2, 0, 1, 2, 0, 0, -1], -18914088], [[0, 2, 0, 1, 2, 0, 2, 0], -2515474051], [[0, 2, 0, 1, 2, 0, 2, 1], -1], [[0, 2, 0, 1, 2, 1, 1, 0], -8289952289], [[0, 2, 0, 2, 0, 0, 0, -1], -4875607423], [[0, 2, 0, 2, 1, -1, 1, 0], 0], [[0, 2, 0, 2, 1, -1, 1, 1], -1], [[0, 2, 0, 2, 1, 0, 0, -1], -12624994145], [[0, 2, 0, 2, 1, 0, 2, 0], 4905320642], [[0, 2, 0, 2, 1, 1, 1, 0], 9587841714], [[0, 2, 0, 2, 1, 1, 1, 1], 10134713202], [[0, 2, 0, 2, 2, -1, 0, 0], 6671323276], [[0, 2, 0, 2, 2, -1, 0, 1], -1463073132], [[0, 2, 0, 2, 2, 0, 2, 0], -539647253], [[0, 2, 0, 2, 2, 0, 2, 1], -3458980309], [[0, 2, 0, 2, 2, 1, 1, 1], -1], [[0, 2, 1, 0, 0, 0, 0, -1], -6686751601], [[0, 2, 1, 1, 0, 0, 0, -1], -11092686293], [[0, 2, 1, 1, 1, -1, 0, 0], -1], [[0, 2, 1, 1, 1, 1, 0, 0], 549127513], [[0, 2, 1, 1, 1, 1, 0, 1], 3540638352], [[0, 2, 1, 1, 1, 1, 1, 0], 142743600], [[0, 2, 1, 1, 2, -1, 0, 0], 1706822281], [[0, 2, 1, 1, 2, -1, 0, 1], 985883909], [[0, 2, 1, 1, 2, -1, 1, 0], 2426166318], [[0, 2, 1, 1, 2, 0, -1, 0], 714584073], [[0, 2, 1, 1, 2, 0, -1, 1], -1], [[0, 2, 1, 1, 2, 0, 0, -1], -8064264943], [[0, 2, 1, 1, 2, 0, 2, 0], 5636065970], [[0, 2, 1, 1, 2, 0, 2, 1], 0], [[0, 2, 1, 1, 2, 1, 0, 0], -9027012920], [[0, 2, 1, 1, 2, 1, 1, 1], -2239373690], [[0, 2, 1, 2, 1, -1, 0, 0], -4087804581], [[0, 2, 1, 2, 1, -1, 1, 0], 2694371906], [[0, 2, 1, 2, 1, -1, 1, 1], -1], [[0, 2, 1, 2, 1, 0, -1, 0], 0], [[0, 2, 1, 2, 1, 0, 2, 0], 184967272], [[0, 2, 1, 2, 1, 0, 2, 1], -1], [[0, 2, 1, 2, 1, 1, 0, 0], 2896493931], [[0, 2, 1, 2, 1, 1, 0, 1], -1], [[0, 2, 1, 2, 2, -1, 0, 0], 1706327812], [[0, 2, 1, 2, 2, -1, 0, 1], -647389897], [[0, 2, 1, 2, 2, 0, -1, 0], -2237526622], [[0, 2, 1, 2, 2, 0, -1, 1], -1], [[0, 2, 1, 2, 2, 0, 2, 1], 1459529675], [[0, 2, 1, 2, 2, 1, 0, 1], -1], [[0, 2, 1, 2, 2, 1, 1, 0], 2955243345], [[0, 2, 1, 2, 2, 1, 1, 1], -1], [[0, 2, 2, 0, 1, 0, 0, -1], -2015111607], [[0, 2, 2, 0, 2, 0, 0, -1], -2473785911], [[0, 2, 2, 1, 0, 0, 0, -1], -254572538], [[0, 2, 2, 1, 1, -1, 0, 0], 0], [[0, 2, 2, 1, 1, 0, -1, 0], 610657623], [[0, 2, 2, 1, 1, 0, 0, -1], -6747209788], [[0, 2, 2, 1, 1, 1, 0, 0], -56463867], [[0, 2, 2, 1, 1, 1, 0, 1], -1082126083], [[0, 2, 2, 1, 1, 1, 1, 0], 1348979179], [[0, 2, 2, 1, 1, 1, 1, 1], -74199048], [[0, 2, 2, 1, 2, -1, 0, 1], 4217979663], [[0, 2, 2, 1, 2, -1, 1, 0], 614502537], [[0, 2, 2, 1, 2, 0, -1, 0], 1002328836], [[0, 2, 2, 1, 2, 0, -1, 1], 0], [[0, 2, 2, 1, 2, 0, 0, -1], 658328467], [[0, 2, 2, 1, 2, 1, 0, 0], 3902729320], [[0, 2, 2, 1, 2, 1, 0, 1], 533826209], [[0, 2, 2, 1, 2, 1, 1, 0], -1926034826], [[0, 2, 2, 1, 2, 1, 1, 1], -5113843957], [[0, 2, 2, 2, 0, 0, 0, -1], 662161941], [[0, 2, 2, 2, 1, -1, 0, 0], -2286971812], [[0, 2, 2, 2, 1, -1, 1, 0], 0], [[0, 2, 2, 2, 1, -1, 1, 1], 0], [[0, 2, 2, 2, 1, 0, -1, 0], -610657624], [[0, 2, 2, 2, 1, 1, 0, 0], -2858995502], [[0, 2, 2, 2, 1, 1, 0, 1], 0], [[0, 2, 2, 2, 1, 1, 1, 0], -983617783], [[0, 2, 2, 2, 1, 1, 1, 1], -977575829], [[0, 2, 2, 2, 2, -1, 0, 0], 2921544749], [[0, 2, 2, 2, 2, -1, 0, 1], -3123518401], [[0, 2, 2, 2, 2, -1, 1, 0], 4275989966], [[0, 2, 2, 2, 2, 0, -1, 0], 4428901372], [[0, 2, 2, 2, 2, 0, -1, 1], -1], [[0, 2, 2, 2, 2, 1, 0, 0], -885297330], [[0, 2, 2, 2, 2, 1, 0, 1], 0], [[0, 2, 2, 2, 2, 1, 1, 0], -885966728], [[0, 2, 2, 2, 2, 1, 1, 1], 0], [[0, 2, 3, -1, -1, 0, 0, -1], -32], [[0, 3, 0, -1, -1, 0, 0, -1], -4082106395], [[0, 3, 1, 0, 0, 0, 0, -1], -369106010], [[0, 3, 1, 1, 1, 0, 2, 0], 369106009], [[0, 3, 1, 1, 2, -1, 0, 0], 4609650876], [[0, 3, 1, 1, 2, -1, 0, 1], -3184336804], [[0, 3, 1, 1, 2, -1, 1, 0], 3186436319], [[0, 3, 1, 1, 2, 0, 2, 0], -1805829715], [[0, 3, 1, 1, 2, 0, 2, 1], 0], [[0, 3, 1, 2, 0, 0, 0, -1], -2000526417], [[0, 3, 1, 2, 1, -1, 0, 0], -828357612], [[0, 3, 1, 2, 1, -1, 0, 1], 369796493], [[0, 3, 1, 2, 1, -1, 1, 0], -2600979786], [[0, 3, 1, 2, 1, -1, 1, 1], -1], [[0, 3, 1, 2, 1, 0, 2, 0], 724948658], [[0, 3, 1, 2, 1, 0, 2, 1], 0], [[0, 3, 1, 2, 2, -1, 0, 0], 8055000132], [[0, 3, 1, 2, 2, 0, 0, -1], -2598880270], [[0, 3, 1, 2, 2, 0, 2, 0], -867044216], [[0, 3, 1, 2, 2, 0, 2, 1], 330266147], [[0, 3, 2, 0, 0, 0, 0, -1], 3994420147], [[0, 3, 2, 0, 1, 0, 0, -1], 3080835700], [[0, 3, 2, 0, 2, 0, 0, -1], 934658315], [[0, 3, 2, 1, 0, 0, 0, -1], 3625314138], [[0, 3, 2, 1, 1, 0, -1, 0], -369106010], [[0, 3, 2, 1, 1, 0, 0, -1], 3080835700], [[0, 3, 2, 1, 2, -1, 0, 0], -2595006406], [[0, 3, 2, 1, 2, -1, 0, 1], -631162507], [[0, 3, 2, 1, 2, -1, 1, 0], -2280541897], [[0, 3, 2, 1, 2, -1, 1, 1], -771791303], [[0, 3, 2, 1, 2, 0, -1, 0], -522200515], [[0, 3, 2, 1, 2, 0, -1, 1], 0], [[0, 3, 2, 1, 2, 0, 0, -1], 1698074227], [[0, 3, 2, 2, 0, 0, 0, -1], 1387282873], [[0, 3, 2, 2, 1, -1, 0, 0], 2447270121], [[0, 3, 2, 2, 1, -1, 0, 1], -159877430], [[0, 3, 2, 2, 1, -1, 1, 0], 620881044], [[0, 3, 2, 2, 1, 0, -1, 0], 369106009], [[0, 3, 2, 2, 1, 0, 0, -1], 2868656711], [[0, 3, 2, 2, 2, -1, 0, 0], -7778566850], [[0, 3, 2, 2, 2, -1, 0, 1], 1016064582], [[0, 3, 2, 2, 2, -1, 1, 0], -1729407263], [[0, 3, 2, 2, 2, -1, 1, 1], 848012879], [[0, 3, 2, 2, 2, 0, -1, 0], -838960430], [[0, 3, 2, 2, 2, 0, -1, 1], 0], [[0, 3, 2, 2, 2, 0, 0, -1], 1001875245], [[0, 3, 3, -1, -1, 0, 0, -1], 456792191]]]', 'correction.json': '["2.0", ["1110", "1111", "1111", "0111"], true, [[[0, 0, -1, -1, -1, 0, 0, -1], -34049574704],\n [[0, 0, 0, 0, 1, 0, 0, -1], 4629247155],\n [[0, 0, 0, 1, 0, 0, 0, -1], -862914572],\n [[0, 0, 0, 1, 1, 0, 0, -1], 3636724968],\n [[0, 0, 0, 1, 1, 0, 2, 2], 0],\n [[0, 0, 0, 1, 1, 1, 1, 0], 293247655],\n [[0, 0, 0, 1, 2, 0, 0, -1], 2925141538],\n [[0, 0, 0, 1, 2, 1, 0, 2], -1],\n [[0, 0, 0, 2, 0, 0, 0, -1], 2688045982],\n [[0, 0, 0, 2, 1, 0, 2, 1], 0],\n [[0, 0, 0, 2, 2, 0, 0, -1], 12128226008],\n [[0, 0, 0, 2, 2, 1, 1, 0], 563632928],\n [[0, 0, 1, 0, 1, 0, 0, -1], 6823720742],\n [[0, 0, 1, 1, 0, 0, 0, -1], -2292077459],\n [[0, 0, 1, 1, 1, 0, -1, 0], 274252685],\n [[0, 0, 1, 1, 1, 0, -1, 2], -1],\n [[0, 0, 1, 1, 2, 0, -1, 0], 357050156],\n [[0, 0, 1, 1, 2, 1, 1, 0], 1594346975],\n [[0, 0, 1, 1, 2, 1, 1, 1], 185743881],\n [[0, 0, 1, 1, 2, 1, 1, 2], -249807013],\n [[0, 0, 1, 2, 0, 0, 0, -1], 147728331],\n [[0, 0, 1, 2, 1, 0, -1, 0], -274252686],\n [[0, 0, 1, 2, 1, 0, -1, 2], -1],\n [[0, 0, 1, 2, 1, 0, 0, -1], -1977339586],\n [[0, 0, 1, 2, 1, 1, 0, 2], 0],\n [[0, 0, 1, 2, 2, 0, -1, 0], -274252686],\n [[0, 0, 1, 2, 2, 0, -1, 1], -1],\n [[0, 0, 1, 2, 2, 1, 1, 0], 472824165],\n [[0, 0, 1, 2, 2, 1, 1, 2], -1],\n [[0, 0, 2, -1, -1, 0, 0, -1], -32],\n [[0, 1, -1, -1, -1, 0, 0, -1], -2064857173],\n [[0, 1, 0, 0, 1, 0, 0, -1], -321655659],\n [[0, 1, 0, 1, 0, 0, 0, -1], -2662140400],\n [[0, 1, 0, 1, 1, -1, 0, 0], 0],\n [[0, 1, 0, 1, 1, -1, 0, 2], -1],\n [[0, 1, 0, 1, 1, -1, 1, 0], -1],\n [[0, 1, 0, 1, 1, -1, 1, 2], 0],\n [[0, 1, 0, 1, 2, -1, 0, 0], 2252802711],\n [[0, 1, 0, 1, 2, -1, 1, 1], 819248709],\n [[0, 1, 0, 1, 2, 0, 2, 0], 7871894],\n [[0, 1, 0, 1, 2, 1, 1, 2], 63540953],\n [[0, 1, 0, 2, 0, 0, 0, -1], 6030661047],\n [[0, 1, 0, 2, 1, 0, 0, -1], 4289344337],\n [[0, 1, 0, 2, 1, 1, 0, 0], 0],\n [[0, 1, 0, 2, 1, 1, 1, 0], 361720281],\n [[0, 1, 0, 2, 2, -1, 0, 0], 12352615238],\n [[0, 1, 0, 2, 2, 0, 0, -1], 6756784430],\n [[0, 1, 0, 2, 2, 0, 2, 0], 1444963307],\n [[0, 1, 0, 2, 2, 1, 1, 0], 1592932520],\n [[0, 1, 1, 1, 0, 0, 0, -1], -1185150629],\n [[0, 1, 1, 1, 1, -1, 0, 1], -1],\n [[0, 1, 1, 1, 1, -1, 0, 2], -1],\n [[0, 1, 1, 1, 1, -1, 1, 0], 0],\n [[0, 1, 1, 1, 1, -1, 1, 1], 0],\n [[0, 1, 1, 1, 1, 0, -1, 1], 5166950],\n [[0, 1, 1, 1, 1, 0, -1, 2], 5166950],\n [[0, 1, 1, 1, 1, 0, 0, -1], 723982817],\n [[0, 1, 1, 1, 1, 0, 2, 1], 106394581],\n [[0, 1, 1, 1, 1, 0, 2, 2], 106394581],\n [[0, 1, 1, 1, 1, 1, 0, 2], 20366175],\n [[0, 1, 1, 1, 2, -1, 0, 0], 13701729],\n [[0, 1, 1, 1, 2, 0, -1, 0], -1],\n [[0, 1, 1, 1, 2, 0, 0, -1], 783288674],\n [[0, 1, 1, 1, 2, 0, 2, 1], 0],\n [[0, 1, 1, 2, 0, 0, 0, -1], 52059680],\n [[0, 1, 1, 2, 1, -1, 0, 0], -1817526519],\n [[0, 1, 1, 2, 1, -1, 0, 2], 408183057],\n [[0, 1, 1, 2, 1, -1, 1, 1], -1],\n [[0, 1, 1, 2, 1, 0, -1, 0], 5166950],\n [[0, 1, 1, 2, 1, 0, -1, 2], -1],\n [[0, 1, 1, 2, 1, 0, 2, 1], -1],\n [[0, 1, 1, 2, 1, 0, 2, 2], -1],\n [[0, 1, 1, 2, 1, 1, 1, 1], 56202757],\n [[0, 1, 1, 2, 2, 0, -1, 2], -1],\n [[0, 1, 1, 2, 2, 0, 2, 0], 304896944],\n [[0, 1, 2, 0, 2, 0, 0, -1], 85673619],\n [[0, 1, 2, 1, 0, 0, 0, -1], -496267173],\n [[0, 1, 2, 1, 1, -1, 0, 1], 0],\n [[0, 1, 2, 1, 1, 0, -1, 1], -1],\n [[0, 1, 2, 1, 1, 0, 0, -1], 218626612],\n [[0, 1, 2, 1, 1, 1, 1, 1], 124824986],\n [[0, 1, 2, 1, 2, -1, 0, 0], 0],\n [[0, 1, 2, 1, 2, -1, 0, 1], -1],\n [[0, 1, 2, 1, 2, 0, -1, 0], -1],\n [[0, 1, 2, 1, 2, 1, 1, 0], 331220123],\n [[0, 1, 2, 1, 2, 1, 1, 1], 690947284],\n [[0, 1, 2, 1, 2, 1, 1, 2], -310748592],\n [[0, 1, 2, 2, 0, 0, 0, -1], 251682208],\n [[0, 1, 2, 2, 1, -1, 0, 1], -1],\n [[0, 1, 2, 2, 1, 0, -1, 1], -1],\n [[0, 1, 2, 2, 1, 0, -1, 2], -1],\n [[0, 1, 2, 2, 1, 0, 0, -1], -167453196],\n [[0, 1, 2, 2, 1, 1, 0, 1], -1],\n [[0, 1, 2, 2, 2, 0, -1, 1], 0],\n [[0, 1, 2, 2, 2, 0, -1, 2], 0],\n [[0, 1, 2, 2, 2, 1, 0, 0], 52318553],\n [[0, 1, 2, 2, 2, 1, 0, 1], -1],\n [[0, 1, 2, 2, 2, 1, 1, 0], -54859685],\n [[0, 1, 2, 2, 2, 1, 1, 2], -1],\n [[0, 1, 3, -1, -1, 0, 0, -1], -86873954],\n [[0, 2, -1, -1, -1, 0, 0, -1], -632511572],\n [[0, 2, 0, 1, 0, 0, 0, -1], -1],\n [[0, 2, 0, 1, 1, -1, 0, 2], 0],\n [[0, 2, 0, 1, 1, -1, 1, 1], -1],\n [[0, 2, 0, 1, 1, -1, 1, 2], -1],\n [[0, 2, 0, 1, 1, 0, 2, 2], 0],\n [[0, 2, 0, 1, 2, 0, 2, 0], 29044299],\n [[0, 2, 0, 1, 2, 0, 2, 1], -1],\n [[0, 2, 0, 1, 2, 1, 1, 2], 311623382],\n [[0, 2, 0, 2, 1, -1, 1, 0], 1243553466],\n [[0, 2, 0, 2, 1, -1, 1, 2], -1],\n [[0, 2, 0, 2, 1, 0, 2, 1], 0],\n [[0, 2, 0, 2, 1, 1, 1, 2], -297778309],\n [[0, 2, 0, 2, 2, -1, 0, 0], 1200085628],\n [[0, 2, 0, 2, 2, -1, 1, 2], 9080897],\n [[0, 2, 0, 2, 2, 0, 0, -1], 92585253],\n [[0, 2, 0, 2, 2, 0, 2, 2], 92889130],\n [[0, 2, 1, 0, 0, 0, 0, -1], -24026311],\n [[0, 2, 1, 0, 2, 0, 0, -1], 663524751],\n [[0, 2, 1, 1, 0, 0, 0, -1], -378845565],\n [[0, 2, 1, 1, 1, -1, 0, 1], 0],\n [[0, 2, 1, 1, 1, -1, 0, 2], 0],\n [[0, 2, 1, 1, 1, -1, 1, 2], -1],\n [[0, 2, 1, 1, 1, 0, 2, 0], -169575551],\n [[0, 2, 1, 1, 1, 0, 2, 1], 16882147],\n [[0, 2, 1, 1, 1, 0, 2, 2], 16882147],\n [[0, 2, 1, 1, 1, 1, 1, 0], 39320609],\n [[0, 2, 1, 1, 2, 0, -1, 0], -1],\n [[0, 2, 1, 1, 2, 0, -1, 1], 0],\n [[0, 2, 1, 1, 2, 0, 2, 0], -1],\n [[0, 2, 1, 1, 2, 1, 0, 0], -129597054],\n [[0, 2, 1, 1, 2, 1, 0, 2], -1],\n [[0, 2, 1, 1, 2, 1, 1, 2], 119482291],\n [[0, 2, 1, 2, 1, -1, 1, 2], 0],\n [[0, 2, 1, 2, 1, 0, -1, 1], 0],\n [[0, 2, 1, 2, 1, 0, -1, 2], 0],\n [[0, 2, 1, 2, 1, 0, 2, 1], -1],\n [[0, 2, 1, 2, 1, 1, 0, 0], 174343140],\n [[0, 2, 1, 2, 1, 1, 0, 2], 0],\n [[0, 2, 1, 2, 2, -1, 0, 0], 1192396313],\n [[0, 2, 1, 2, 2, -1, 1, 1], -48300214],\n [[0, 2, 1, 2, 2, 0, -1, 0], -1],\n [[0, 2, 1, 2, 2, 0, -1, 1], -1],\n [[0, 2, 1, 2, 2, 0, 2, 0], 225778307],\n [[0, 2, 1, 2, 2, 1, 1, 1], -1],\n [[0, 2, 2, 0, 1, 0, 0, -1], -168451062],\n [[0, 2, 2, 0, 2, 0, 0, -1], 663993723],\n [[0, 2, 2, 1, 0, 0, 0, -1], -776300214],\n [[0, 2, 2, 1, 1, -1, 0, 0], 0],\n [[0, 2, 2, 1, 1, -1, 0, 1], 0],\n [[0, 2, 2, 1, 1, -1, 1, 2], 0],\n [[0, 2, 2, 1, 1, 0, -1, 1], 0],\n [[0, 2, 2, 1, 1, 0, -1, 2], -1],\n [[0, 2, 2, 1, 1, 0, 0, -1], 236828580],\n [[0, 2, 2, 1, 1, 1, 0, 0], 143651761],\n [[0, 2, 2, 1, 1, 1, 0, 1], -54945175],\n [[0, 2, 2, 1, 1, 1, 1, 1], 80115592],\n [[0, 2, 2, 1, 1, 1, 1, 2], 101955320],\n [[0, 2, 2, 1, 2, -1, 0, 1], 5171947],\n [[0, 2, 2, 1, 2, -1, 1, 1], 76266160],\n [[0, 2, 2, 1, 2, 0, -1, 0], 0],\n [[0, 2, 2, 1, 2, 0, -1, 2], 0],\n [[0, 2, 2, 1, 2, 1, 0, 0], -46406922],\n [[0, 2, 2, 1, 2, 1, 0, 2], 83543801],\n [[0, 2, 2, 1, 2, 1, 1, 0], -112473939],\n [[0, 2, 2, 1, 2, 1, 1, 1], 390614390],\n [[0, 2, 2, 2, 0, 0, 0, -1], 708451829],\n [[0, 2, 2, 2, 1, -1, 0, 0], -412878903],\n [[0, 2, 2, 2, 1, -1, 1, 1], 0],\n [[0, 2, 2, 2, 1, 1, 0, 0], 530752142],\n [[0, 2, 2, 2, 1, 1, 0, 1], 0],\n [[0, 2, 2, 2, 1, 1, 1, 0], 68525324],\n [[0, 2, 2, 2, 1, 1, 1, 1], -189725579],\n [[0, 2, 2, 2, 1, 1, 1, 2], -181614361],\n [[0, 2, 2, 2, 2, -1, 0, 0], 202887930],\n [[0, 2, 2, 2, 2, -1, 1, 0], 7237907],\n [[0, 2, 2, 2, 2, 0, -1, 0], 0],\n [[0, 2, 2, 2, 2, 0, -1, 2], 0],\n [[0, 2, 2, 2, 2, 1, 0, 0], 272621711],\n [[0, 2, 2, 2, 2, 1, 1, 0], -26584885],\n [[0, 2, 2, 2, 2, 1, 1, 2], -1],\n [[0, 2, 3, -1, -1, 0, 0, -1], -206873814],\n [[0, 3, 0, -1, -1, 0, 0, -1], -32],\n [[0, 3, 1, 0, 0, 0, 0, -1], -173747843],\n [[0, 3, 1, 0, 1, 0, 0, -1], -281478522],\n [[0, 3, 1, 0, 2, 0, 0, -1], 68117090],\n [[0, 3, 1, 1, 1, -1, 0, 1], -1],\n [[0, 3, 1, 1, 1, -1, 1, 0], 0],\n [[0, 3, 1, 1, 1, -1, 1, 2], 0],\n [[0, 3, 1, 1, 1, 0, 2, 0], 18392910],\n [[0, 3, 1, 1, 1, 0, 2, 1], -1],\n [[0, 3, 1, 1, 2, -1, 0, 0], 124106976],\n [[0, 3, 1, 1, 2, -1, 0, 1], -22811916],\n [[0, 3, 1, 1, 2, 0, 2, 0], 123345316],\n [[0, 3, 1, 1, 2, 0, 2, 2], -1],\n [[0, 3, 1, 2, 0, 0, 0, -1], -234902176],\n [[0, 3, 1, 2, 1, -1, 0, 2], -113878864],\n [[0, 3, 1, 2, 1, -1, 1, 2], -1],\n [[0, 3, 1, 2, 1, 0, 2, 0], -187043223],\n [[0, 3, 1, 2, 2, -1, 0, 0], 615048822],\n [[0, 3, 1, 2, 2, -1, 1, 1], -401405815],\n [[0, 3, 1, 2, 2, -1, 1, 2], 192061691],\n [[0, 3, 1, 2, 2, 0, 2, 1], -248072461],\n [[0, 3, 1, 2, 2, 0, 2, 2], 20255391],\n [[0, 3, 2, 0, 0, 0, 0, -1], -26959033],\n [[0, 3, 2, 0, 1, 0, 0, -1], -428372785],\n [[0, 3, 2, 0, 2, 0, 0, -1], 344373599],\n [[0, 3, 2, 1, 0, 0, 0, -1], 368395619],\n [[0, 3, 2, 1, 1, -1, 0, 1], 0],\n [[0, 3, 2, 1, 1, -1, 0, 2], 0],\n [[0, 3, 2, 1, 1, -1, 1, 1], 0],\n [[0, 3, 2, 1, 1, -1, 1, 2], 0],\n [[0, 3, 2, 1, 1, 0, -1, 0], 93105457],\n [[0, 3, 2, 1, 1, 0, -1, 1], -14625221],\n [[0, 3, 2, 1, 1, 0, -1, 2], -14625221],\n [[0, 3, 2, 1, 2, -1, 0, 0], 339729794],\n [[0, 3, 2, 1, 2, -1, 0, 1], 140949884],\n [[0, 3, 2, 1, 2, -1, 1, 0], 140095268],\n [[0, 3, 2, 1, 2, 0, -1, 0], 122929904],\n [[0, 3, 2, 1, 2, 0, 0, -1], 323259112],\n [[0, 3, 2, 2, 0, 0, 0, -1], -428223066],\n [[0, 3, 2, 2, 1, -1, 0, 0], -243946684],\n [[0, 3, 2, 2, 1, -1, 0, 2], -19104269],\n [[0, 3, 2, 2, 1, -1, 1, 0], -161460056],\n [[0, 3, 2, 2, 1, -1, 1, 1], -1],\n [[0, 3, 2, 2, 1, 0, -1, 0], -107730679],\n [[0, 3, 2, 2, 1, 0, -1, 2], 0],\n [[0, 3, 2, 2, 1, 0, 0, -1], -326585997],\n [[0, 3, 2, 2, 2, -1, 0, 0], 357508198],\n [[0, 3, 2, 2, 2, -1, 0, 1], -455419344],\n [[0, 3, 2, 2, 2, -1, 1, 0], 317647083],\n [[0, 3, 2, 2, 2, -1, 1, 1], -36557203],\n [[0, 3, 2, 2, 2, 0, -1, 0], -107730679],\n [[0, 3, 2, 2, 2, 0, -1, 1], 0],\n [[0, 3, 3, -1, -1, 0, 0, -1], 200706843]]]', 'four.cpp': '// Optional fast path of verify.py. All charge arithmetic is signed integer.\n// Compiled with assertions enabled. The input keys are checked by Python first.\n#include <algorithm>\n#include <cassert>\n#include <iostream>\n#include <string>\n#include <vector>\n#ifdef NDEBUG\n#error Assertions are required\n#endif\nusing namespace std;\nusing Z=long long;\nconstexpr Z B=100000000000000LL;\nstruct Rule{\n    Z boundary, pair[3][3], third[3][3][6][3];\n    int sample[6];\n};\nRule table[2][17][18]; // second coordinate shifted right by one\nint R[16],C[16],id[17][17],H,W,m;\nint at(int r,int c){return r>=0&&r<H&&c>=0&&c<W?id[r][c]-1:-1;}\nint dr[]={-1,0,1,0},dc[]={0,-1,0,1};\nint du[]={-1,-1,1,1,0,0},dv[]={0,1,0,1,-1,2};\nstruct Step{Rule* rule; int next, samples[6];} stepinfo[16][4];\nstruct Visit{\n    int s,t;\n    Z g,x,y;\n    bool in,out;\n};\nint main(){\n    bool sym;\n    cin>>H>>W>>sym;assert(H>0&&W>0&&H<=16&&W<=16);\n    for(int i=0;i<H;i++){\n        string row;cin>>row;\n        for(int j=0;j<W;j++)if(row[j]==\'1\'){\n            assert(m<16);R[m]=i;C[m]=j;id[i][j]=++m;\n        }\n    }\n    int nrow;cin>>nrow;\n    for(int k=0;k<nrow;k++){\n        int o,i,j,p,q,di,dj,z;Z v;\n        cin>>o>>i>>j>>p>>q>>di>>dj>>z>>v;\n        assert(cin && -B<=v && v<=B);\n        Rule &a=table[o][i][j+1];\n        if(p<0)a.boundary=v;\n        else if(z<0)a.pair[p][q]=v;\n        else for(int l=0;l<6;l++)if(di==du[l]&&dj==dv[l]){\n            a.third[p][q][l][z]=v;a.sample[l]=1;\n        }\n    }\n    vector<pair<int,int>> ports;\n    for(int a=0;a<m;a++)for(int d=0;d<4;d++){\n        int r=R[a],c=C[a];\n        bool vert=dr[d]!=0;\n        int i=vert?c:r,j=(vert?r:c)-(d<2);\n        Step &s=stepinfo[a][d];\n        s.rule=&table[vert&&!sym][i][j+1];\n        s.next=at(r+dr[d],c+dc[d]);\n\n        for(int l=0;l<6;l++)if(s.rule->sample[l]){\n            int y=i+du[l],x=j+dv[l];\n            s.samples[l]=at(vert?x:y,vert?y:x);\n            assert(s.samples[l]>=0);\n        }\n    }\n    Z count=0,cap[4][16][16]={};\n\n    // Intersect the shape with each possible clipping rectangle.\n    for(int top=0;top<H;top++)for(int left=0;left<W;left++)\n    for(int bottom=top;bottom<H;bottom++)for(int right=left;right<W;right++){\n        int active=0;\n        for(int a=0;a<m;a++)if(top<=R[a]&&R[a]<=bottom&&left<=C[a]&&C[a]<=right)\n            active|=1<<a;\n        if(!active)continue;\n        auto has=[&](int a){return a>=0 && (active>>a&1);};\n        auto ordinary=[&](int a,int d){\n            int r=R[a]+dr[d],c=C[a]+dc[d];\n            // Only an edge to a nominal hole or outside the nominal box\n            // can also be a crossing between two board cells.\n            return r<0||r>=H||c<0||c>=W||\n                   (top<=r&&r<=bottom&&left<=c&&c<=right);\n        };\n        ports.clear();\n        for(int a=0;a<m;a++)if(has(a))for(int d=0;d<4;d++)\n            if(!has(stepinfo[a][d].next))ports.emplace_back(a,d);\n        for(int mask=active;;mask=(mask-1)&active){\n            Z E=0; int bit[16]={},n=1;\n            for(int a=0;a<m;a++)if(mask>>a&1){bit[a]=n;n*=2;}\n            vector<Z> f(n);\n            vector<Visit> graph;\n            graph.reserve(n*ports.size());\n            for(int s=0;s<n;s++)for(auto entry:ports){\n                int a=entry.first,d=entry.second,t=s;\n                bool in=ordinary(a,d);\n                Z x=stepinfo[a][d].rule->boundary,g=0;\n                d^=2;\n                for(int length=1;;length++){\n                    assert(length<=4*m*n);\n                    if(bit[a]){\n                        d^=(t&bit[a])?3:1;\n                        t^=bit[a];\n                    }\n                    const Step &step=stepinfo[a][d];\n                    const Rule &rule=*step.rule;\n                    int b=step.next;\n                    if(!has(b)){\n                        bool out=ordinary(a,d);\n                        Z y=rule.boundary;\n                        if(out)f[t]=max(f[t],g+y);\n                        E=max(E,g);\n                        graph.push_back({s,t,g,x,y,in,out});\n                        break;\n                    }\n                    auto code=[&](int j){return bit[j]?1+int(bool(t&bit[j])!=(d<2)):0;};\n                    int p=code(d<2?b:a),q=code(d<2?a:b);\n                    g+=rule.pair[p][q];\n                    for(int l=0;l<6;l++)if(rule.sample[l])\n                        g+=rule.third[p][q][l][code(step.samples[l])];\n                    assert(g>=-1000*B&&g<=1000*B);\n                    a=b;\n                }\n            }\n            assert(graph.size()==n*ports.size());\n            count+=graph.size();\n            auto relax=[&](vector<Z>& f){\n            for(int it=0;;it++){\n                assert(it<n);\n                bool changed=false;\n                for(auto &v:graph)if(v.in && v.out){\n                    Z value=f[v.s]+v.x+v.g+v.y;\n                    if(value>f[v.t]){\n                        assert(value<=10000*B);\n                        f[v.t]=value;changed=true;\n                    }\n                }\n                if(!changed)break;\n            }\n            };\n            vector<Z> whole(n);\n            relax(whole);\n            relax(f);\n            Z complete=*max_element(whole.begin(),whole.end());\n            Z start=*max_element(f.begin(),f.end());\n            Z finish=complete;\n            E=max(E,start);\n            for(auto &v:graph){\n                if(v.in && v.out)assert(whole[v.t]>=whole[v.s]+v.x+v.g+v.y);\n                if(v.in)finish=max(finish,whole[v.s]+v.x+v.g);\n                if(v.out)assert(f[v.t]>=v.g+v.y);\n                if(v.in && v.out)assert(f[v.t]>=f[v.s]+v.x+v.g+v.y);\n                if(v.in)E=max(E,f[v.s]+v.x+v.g);\n                assert(E>=v.g);\n            }\n            Z bounds[4]={complete,start,finish,E};\n            for(int k=0;k<4;k++) cap[k][top][left]=max(cap[k][top][left],bounds[k]);\n            if(!mask)break;\n        }\n    }\n    cout<<count;\n    for(int k=0;k<4;k++)for(int r=0;r<H;r++)for(int c=0;c<W;c++)cout<<" "<<cap[k][r][c];\n    cout<<"\\n";\n}\n\n'}
small=json.loads(embedded['small.json'])
hits=[1,6,18,49,120,233,472,810,1768,3302,7140,13282,28640,53214]

# Potential in units of the embedded integer ledger.
# Rows use incoming signs +, -, columns use codes empty, backslash, slash.
H_TOKEN=((-8988302,-114358766,87570603),(8986764,63242305,-769))
TOKEN_SPREAD=max(0,*H_TOKEN[0],*H_TOKEN[1])-min(0,*H_TOKEN[0],*H_TOKEN[1])

def prepare(path,aux=False):
    global cells,ports,shape,sym,charges,edges,idx,b,delta
    bstr,shape,sym,items=json.loads(embedded[path.name])
    assert type(bstr)==str and type(sym)==bool
    b=Q(bstr)
    assert 1<b<Q('2.3463')
    H,W=len(shape),len(shape[0])
    assert all(len(row)==W and set(row)<=set('01') for row in shape)
    cells=[(r,c) for r in range(H) for c in range(W) if shape[r][c]=='1']
    idx={rc:i for i,rc in enumerate(cells)}
    assert 0<len(cells)<=16 and 1<=H<=16 and 1<=W<=16
    if sym: assert H==W and all((c,r) in idx for r,c in cells)
    ports=[(a,d) for a,(r,c) in enumerate(cells) for d,(u,v) in enumerate(D)
           if (r+u,c+v) not in idx]
    charges={}
    tilted=Counter()
    edges=[]
    for o in range(1 if sym else 2):
        inside=lambda i,j: ((j,i) if o else (i,j)) in idx
        for i in range(W if o else H):
            for j in range(-1,H if o else W):
                if inside(i,j) or inside(i,j+1):
                    edges.append((o,i,j,inside(i,j) and inside(i,j+1)))
    for key,value in items:
        assert all(type(t)==int for t in key+[value]) and tuple(key) not in charges
        o,i,j,p,q,di,dj,z=key
        if p==-1:
            assert key[3:]==[-1,-1,0,0,-1] and (o,i,j,False) in edges
        else:
            assert (o,i,j,True) in edges and p in range(3) and q in range(3)
            if z==-1: assert di==dj==0
            else:
                assert (di,dj) in offsets and z in range(3)
                assert ((j+dj,i+di) if o else (i+di,j+dj)) in idx
        charges[tuple(key)]=value
        tilted[tuple(key[3:])]+=b**(i+j)*value
    lower={(p,q):tilted[-1,-1,0,0,-1]+tilted[p,q,0,0,-1]+sum(
        min(tilted[p,q,di,dj,z] for z in range(3)) for di,dj in offsets)
        for p,q in product(range(3),repeat=2)}
    margins=[]
    for j in (1,-1):
        for (p,q),cost in lower.items():
            old,dest=(flip[p],q) if j==1 else (q,flip[p])
            i=-j if old==2 else j
            margins.append(b**max(0,-j)*cost + b**(-j)*H_TOKEN[j<0][dest]
                           - H_TOKEN[i<0][old])
    delta=min(lower.values()) if aux else min(margins)
    if not aux: assert delta>1500
    print('base',b,'shape',shape,'rows',len(items),'delta',delta,flush=True)

def port(a,d):
    r,c=cells[a]
    i,j=(r,c) if d%2 else (c,r)
    return charges.get((int(not sym and d%2==0),i,j-int(d<2),-1,-1,0,0,-1),0)

def inside_cost(o,i,j,p,q,code):
    v=charges.get((o,i,j,p,q,0,0,-1),0)
    for di,dj in offsets:
        v+=charges.get((o,i,j,p,q,di,dj,code(di,dj)),0)
    return v

def rectangles():
    h=len(shape)
    for top,left in product(range(h),repeat=2):
        for bottom,right in product(range(top,h),range(left,h)):
            def within(r,c):
                return top<=r<=bottom and left<=c<=right
            active=[a for a,(r,c) in enumerate(cells) if within(r,c)]
            if not active:continue
            boundary=[]
            for a in active:
                r,c=cells[a]
                for d,(u,v) in enumerate(D):
                    y,x=r+u,c+v
                    if idx.get((y,x)) in active:continue
                    ordinary=within(y,x) or not (0<=y<h and 0<=x<h)
                    boundary.append((a,d,port(a,d) if ordinary else None))
            yield top,left,active,boundary

def visits(occupied,active,boundary):
    exits={(a,d):x for a,d,x in boundary}
    for state in range(1<<len(occupied)):
        g=[0]*len(cells)
        for k,a in enumerate(occupied):g[a]=1+(state>>k&1)
        for a,d,x in boundary:
            grid=g[:]
            d^=2
            cost=0
            for step in range(4*len(active)*(1<<len(occupied))):
                r,c=cells[a]
                if grid[a]:
                    d^=1 if grid[a]==1 else 3
                    grid[a]=flip[grid[a]]
                if (a,d) in exits:break
                dr,dc=D[d]
                i,j=(c,min(r,r+dr)) if dr else (r,min(c,c+dc))
                def code(di,dj):
                    rc=(j+dj,i+di) if dr else (i+di,j+dj)
                    t=grid[idx[rc]] if rc in idx else 0
                    return t if d>=2 else flip[t]
                cost+=inside_cost(0,i,j,code(0,0),code(0,1),code)
                a=idx[r+dr,c+dc]
            else:raise RuntimeError('visit did not exit')
            t=sum((grid[u]-1)<<k for k,u in enumerate(occupied))
            yield state,t,cost,x,exits[a,d]

def standard(max_cells=16):
    count=0
    caps=[[0]*(len(shape)**2) for _ in range(4)]
    for i,j,active,boundary in rectangles():
        if len(active)>max_cells:continue
        for mask in range(1<<len(active)):
            occupied=[a for k,a in enumerate(active) if mask>>k&1]
            n=1<<len(occupied)
            graph=list(visits(occupied,active,boundary))
            assert len(graph)==n*len(boundary)
            count+=len(graph)
            f=[0]*n
            for s,t,g,x,y in graph:
                if y is not None:f[t]=max(f[t],g+y)
            bounds=[]
            for potential in ([0]*n,f):
                for it in range(n):
                    changed=False
                    for s,t,g,x,y in graph:
                        if x is not None and y is not None and potential[s]+x+g+y>potential[t]:
                            potential[t]=potential[s]+x+g+y
                            changed=True
                    if not changed:break
                else:raise ArithmeticError(('positive cycle',i,j,mask))
                ordinary=max(potential)
                last=ordinary
                for s,t,g,x,y in graph:
                    if y is not None:
                        if potential is f:assert f[t]>=g+y
                        if x is not None:assert potential[t]>=potential[s]+x+g+y
                    if potential is f:last=max(last,g)
                    if x is not None:last=max(last,potential[s]+x+g)
                bounds.append((ordinary,last))
            for k in range(4):
                pos=i*len(shape)+j
                caps[k][pos]=max(caps[k][pos],bounds[k%2][k//2])
    return [count]+sum(caps,[])

def fast(source='four.cpp'):
    data=[len(shape),len(shape[0]),int(sym),*shape,len(charges)]
    for key,x in charges.items():data.extend([*key,x])
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        (Path(tmp)/source).write_text(embedded[source],encoding='utf-8')
        exe=Path(tmp)/'local.exe'
        env=dict(os.environ,TMP=tmp,TEMP=tmp,TMPDIR=tmp)
        subprocess.run(['g++','-O3','-std=c++17','-static',str(Path(tmp)/source),'-o',str(exe)],check=True,env=env)
        result=subprocess.check_output([str(exe)],input=' '.join(map(str,data)),text=True)
    return map(int,result.split())

def witness(n):
    if n<=7:return small[n-1]
    g=['BBB','S.B','BBS'] if n%2 else ['BBBB','S..B','.BB.','BBSS']
    while len(g)<n:
        gap='.'*(len(g)-2)
        g=['BB'+gap+'BB']+['.'+row+'.' for row in g]+['BB'+gap+'SS']
    return g

def replay(n,rot,E,aux):
    grid=[list(row) for row in witness(n)]
    assert len(grid)==n and all(len(row)==n for row in grid)
    r=c=0
    dr,dc=1,0
    for _ in range(rot):
        grid=[['.SB'['.BS'.index(x)] for x in row] for row in zip(*grid[::-1])]
        r,c=c,n-1-r
        dr,dc=dc,-dr
    start=r,c
    v=h=0
    hist=Counter()
    sources=Counter()
    while 0<=r<n and 0<=c<n:
        v+=1
        assert v<=(hits[n-1]+1)*(n+1)
        x=grid[r][c]
        token=b**(-r-c)*H_TOKEN[dr+dc<0]['.BS'.index(x)]
        if v==1: initial_token=token
        if x!='.':
            assert x in 'BS'
            h+=1
            sign=1 if x=='B' else -1
            dr,dc=dc*sign,dr*sign
            grid[r][c]='S' if x=='B' else 'B'
        finish=r,c
        R,C=r+dr,c+dc
        if 0<=R<n and 0<=C<n:
            y,z=min(r,R),min(c,C)
            pat=[]
            for u,w in [(0,0),(0,1)]+offsets:
                Y,Z=(y+w,z+u) if dr else (y+u,z+w)
                a=grid[Y][Z] if 0<=Y<n and 0<=Z<n else '.'
                pat.append(('.BS' if dr+dc>0 else '.SB').index(a))
            hist[y,z,bool(dr),tuple(pat)]+=1
            sources[r+c]+=1
        r,c=R,C
    assert h==hits[n-1] and sum(hist.values())==v-1
    ledger=Counter()
    depths=Counter()
    for (r,c,vert,pat),freq in hist.items():
        depths[r+c]+=freq
        code=dict(zip(offsets,pat[2:]))
        for o,i,j,both in edges:
            cost=(inside_cost(o,i,j,pat[0],pat[1],lambda u,w:code[u,w]) if both
                  else charges.get((o,i,j,-1,-1,0,0,-1),0))
            anchor=(r-j,c-i) if vert else (r-i,c-j)
            ledger[anchor]+=freq*cost
    total=0
    for (r,c),x in ledger.items():
        assert 1-len(shape)<=r<n and 1-len(shape)<=c<n
        def contains(rc):
            return (rc[0]-r,rc[1]-c) in idx
        category=int(contains(start))+2*int(contains(finish))
        assert x<=E[category][len(shape)*max(0,-r)+max(0,-c)]
        total+=x*b**(-r-c)
    mass=sum(k*b**(-s) for s,k in sources.items())
    correction=token-initial_token
    assert -TOKEN_SPREAD<=correction<=TOKEN_SPREAD
    if not aux: assert mass*delta<=total+correction
    return v,correction,ledger



def certify(path,aux=False):
    prepare(path,aux)
    assert sym  # This final proof uses one template invariant under transpose.
    sizes=[3**len(a)*len(p) for _,_,a,p in rectangles()]
    count,*flat=fast() if '--fast' in sys.argv else standard()
    h=len(shape)
    assert count==sum(sizes) and len(flat)==4*h*h
    print('nonempty clips',len(sizes))
    caps=[flat[i:i+h*h] for i in range(0,len(flat),h*h)]
    assert all(x>=0 for x in flat)
    print('transitions',count,'caps',caps,flush=True)
    logs={(n,r):replay(n,r,caps,aux) for n in range(1,15) for r in range(4)}
    return b,delta,shape,Counter(charges),caps,logs

def partial(diff,q,z):
    t=Counter()
    for (o,i,j,*key),x in diff.items():
        if i+j>=z:
            t[tuple(key)]+=x*q**(i+j)
    return t[-1,-1,0,0,-1]+min(t[p,r,0,0,-1]+sum(
        min(t[p,r,u,w,k] for k in range(3)) for u,w in offsets)
        for p,r in product(range(3),repeat=2))

def four_bound(B,q,J,A,F,n,tail):
    """Bound all four weighted histories. Tail mode covers every size >= n."""
    h=len(shape)
    T=n-2
    def matrix(pos):
        return [max(x[pos],y[pos]) for x,y in zip(A,F)]
    def cap(r,c):
        pos=h*max(0,-r)+max(0,-c)
        t=r+c
        if tail:
            a=matrix(pos)
        else:
            lam=(q/B)**(T-t) if t<=T else 0
            a=[(1-lam)*x[pos]+lam*y[pos] for x,y in zip(A,F)]
        return [B**(-t)*x for x in a]
    if tail:
        assert n>=2*h-1
        w=[B/(B-1)]+[B**i for i in range(1,h)]
        M=sum(w[i]*w[j]*matrix(h*i+j)[0] for i,j in product(range(h),repeat=2))
    else:
        M=sum(cap(r,c)[0] for r,c in product(range(1-h,n),repeat=2))
    def penalty(r,c,first):
        result=0
        for i,j in cells:
            o,s,f,a=cap(r-i,c-j)
            result+=max(0,s-o,a-f) if first else max(0,f-o)
        return result
    def orbit(first):
        return max(sum(penalty(r,c,first) for r,c in
                      [(0,j),(j,n-1),(n-1,n-1-j),(n-1-j,0)]) for j in range(n))
    X,Y=orbit(True),orbit(False)
    upper=4*M+X+Y+4*TOKEN_SPREAD
    coefficient=upper/(2*J*B)+B**(-n)
    print('n>= ' if tail else 'n = ',n,'ceil(M,X,Y)',
          [-(-x//1) for x in (M,X,Y)],'factor rounded up in thousandths',-(-1000*coefficient//1))
    return upper,coefficient

def verify(main,aux):
    B,d,S,W,A,L=certify(main)
    q,_,shape2,U,F,R=certify(aux,True)
    assert shape2==S and 1<q<B
    h=len(S)
    diff=U.copy()
    diff.subtract(W)
    # T=n-2. With z=s-T the opposite depth becomes 1-z.
    last=2*h-1
    D={z:partial(diff,q,z) for z in range(-1,last+1)}
    assert D[-1]>0 and D[last]==0
    print('D floors',[x//1 for x in D.values()])
    def term(z):
        return q**(-z)*D[max(-1,z)]
    pairs=[term(z)+term(1-z) for z in range(1,last+1)]
    assert min(pairs)>0
    print('pair floors',[x//1 for x in pairs])
    J=2*d+B*min(pairs)
    print('J',J,'floor',J//1)
    tail=2*h-1
    estimates=[four_bound(B,q,J,A,F,n,n==tail) for n in range(1,tail+1)]
    worst=max(x[1] for x in estimates)
    factor=Q(-(-1000*worst//1),1000)
    print('uniform factor',factor)
    print('n hits visits floor(factor*B^n)')
    for n,hit in enumerate(hits,1):
        total=0
        T=n-2
        for rot in range(4):
            v,token,ledger=L[n,rot]
            total+=token
            u,_,second=R[n,rot]
            assert v==u==L[n,0][0] and ledger.keys()==second.keys()
            for key,x in ledger.items():
                t=sum(key)
                total+=x*B**(-t)
                if t<=T:
                    total+=(second[key]-x)*q**(T-t)*B**(-T)
        upper=estimates[min(n,tail)-1][0]
        assert 2*(v-1)*J*B**(1-n)<=total<=upper
        assert hit<=v<=1+upper*B**(n-1)/(2*J)<=factor*B**n
        print(n,hit,v,(factor*B**n)//1)
    return B,q,factor

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--fast'])
    base,ratio,factor=verify(here/'primary.json',here/'correction.json')
    assert base==Q('2.31259761') and ratio==2 and factor<=Q('23.5')
    print('PASS',flush=True)

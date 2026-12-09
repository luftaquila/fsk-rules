import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Fig  # noqa: E402
import _percy  # noqa: E402

ID = "percy-placement"
CAPTION = "측정도구 배치"
CLAUSE = "T 4.3.2~T 4.3.4"

HIP_D = 200            # T 4.3.2: two 200 mm circles (hips and buttocks, shoulders)
HEAD_D = 300           # T 4.3.2: 300 mm circle (head with helmet)
TORSO = 490            # T 4.3.3: line between the two 200 mm circles
NECK = 280             # T 4.3.3: line between the 300 mm circle and the upper 200 mm circle
PEDAL_MIN = 915        # T 4.3.4: lower circle centre to the pedal, minimum
HEADREST_MAX = 25      # T 4.3.4: upper circle up to 25 mm from the head restraint


def build() -> Fig:
    f = Fig(1000, 500)
    _percy.draw(f, hip_d=HIP_D, head_d=HEAD_D, torso=TORSO, neck=NECK, pedal=PEDAL_MIN,
                gap=HEADREST_MAX, year=2027)
    return f

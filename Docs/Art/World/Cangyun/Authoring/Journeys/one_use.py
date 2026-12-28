"""From a short night walk to the small screen on the desk.
The monitor is a mesh in the world throughout the take.
"""

from inspections import examine
from leave_game import leave
from movement import clip
from night_desk import END, PANEL, X, Y
from replay_camera import dolly, moves
from roof_study import night


def screen(x, y, h, angle):
    eye = (X + x, Y + y, PANEL + h)
    axis = (X - 0.8 * x, Y - 0.8 * y, PANEL - 0.8 * h)
    return eye, axis, angle


def one_use(p, rng):
    clip(END, (4.81, 6.137, 14.171), 5.41, still=3)
    night(p)
    leave()
    page = screen(-0.021, 0.241, 0.481, 22.731)
    close = screen(-0.019, 0.251, 0.513, 22.917)
    offer = screen(-0.021, 0.261, 0.531, 21.413)
    examine("reward", *page)
    examine("think", (4.371, 5.941, 14.271), (4.713, 6.411, 14.59), 28.717)
    examine("exit", *close)
    examine("offer", *offer)
    dolly(
        "exit",
        moves(
            (0, (6.813, 5.317, 14.877), (4.817, 6.373, 14.247), 43.37),
            (0.761, (5.631, 6.067, 14.797), (4.817, 6.187, 14.247), 41.313),
            (1.437, *page),
            (1.673, *page),
            (2.387, (5.473, 6.217, 14.671), (4.791, 6.221, 14.291), 42.817),
            (3.293, (5.071, 5.893, 14.317), (4.713, 6.437, 14.593), 24.771),
            (3.873, (4.871, 5.871, 14.317), (4.691, 6.393, 14.59), 22.713),
            (4.997, (4.761, 5.347, 14.337), (4.773, 6.471, 14.327), 41.717),
            (6.213, (4.027, 6.517, 14.317), (4.817, 6.171, 14.171), 28.137),
            (6.717, (4.113, 6.437, 14.351), (4.817, 6.171, 14.123), 24.313),
            (7.97, *offer),
            (9.83, *close),
            (11.391, *offer),
            (13.37, *page),
            (14.137, (5.431, 6.207, 14.711), (4.777, 6.271, 14.327), 43.137),
            (14.903, (5.131, 5.811, 14.473), (4.713, 6.447, 14.573), 31.713),
            (END, (6.71, 5.171, 14.77), (4.811, 6.273, 14.277), 44.731),
            turn=True,
        ),
    )

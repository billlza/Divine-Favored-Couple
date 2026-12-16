"""Shared timing of the original riverside cue, in seconds and MIDI notes.

The fourth column is the opening grace offset used by the bamboo synthesizer.
This module deliberately has no audio or Blender dependencies.
"""

LOOP_SECONDS = 24
FLUTE_NOTES = (
    (1.12, 69, .64, -1), (1.81, 71, .55, 0), (2.43, 74, 1.46, -2), (4.02, 73, .48, 1),
    (4.57, 69, 1.53, 0), (7.02, 66, .77, 0), (7.88, 69, .78, -2), (8.75, 71, 1.73, 0),
    (11.16, 74, 1.06, -1), (12.27, 76, .67, 0), (12.99, 74, 2.06, 1),
    (16.05, 71, .75, 0), (16.87, 69, 1.00, -1), (17.98, 66, 2.43, 0),
)

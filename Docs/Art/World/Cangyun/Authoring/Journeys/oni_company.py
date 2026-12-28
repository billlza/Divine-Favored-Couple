"""A single model with different postures, wear and fire in each scene."""

from oni_armour import carapace, legs
from oni_arms import limb
from oni_fire import fire, flake_cloud
from oni_mask import face
from oni_rig import Cast


def visitor(person):
    rig = Cast(person)
    legs(rig)
    torso = carapace(rig)
    face(rig, torso)
    left = limb(rig, torso, -1)
    limb(rig, torso, 1)
    if rig.avatar:
        fire(rig, left)
        flake_cloud(person)
    return rig

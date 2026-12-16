"""The rental room shared by the Blender review and the live handset. Export via build_wanqing.py."""

from handset import make_phone
from stage_props import tablet_strip
from wanqing_lamp import AXIS, SOCKET, cup, lamp
from wanqing_paper import notification
from wanqing_receiver import receiver, remote
from wanqing_room import LEVEL, contact_shadows, flat
from wanqing_room import palette as furniture
from wanqing_sill import plant
from wanqing_wetland import park
from wanqing_window import window
from workshop import camera, light, palette, start


def rental_set():
    start()
    palette()
    furniture()
    setroot = flat()
    receiver()
    plant()
    remote()
    cup()
    notification()
    tablet_strip()
    lamp()
    make_phone(setroot, LEVEL)
    contact_shadows()
    park()
    window()
    main = camera("Desk", (.55, -1.53, 1.409), (-.088, .47, 1.11), 32)
    camera("Held", (.193, -.619, 1.377), (.19, -.38, 1.24), 43)
    camera("Portrait", (.191, -.740, 1.424), (.19, -.38, 1.244), 42)
    camera("Paper", (-.18, -.12, 1.065), (-.28, .245, .79), 44)
    light("Lamp", SOCKET - AXIS * .036, SOCKET - AXIS * .655, 16, (1, .532, .241), .16)
    soft = light("Window softbox", (-.46, 2.22, 2.13), (0, .26, .82), 42, (.47, .649, 1), 1.55)
    # This is an area approximation of the diffuse skylight. The actual sky is visible in the glass.
    soft.visible_camera = soft.visible_transmission = soft.visible_glossy = False
    light("Room bounce", (0, -1.16, 2.14), (0, .48, .83), 18, (.95, .81, .668), 1.9)
    return main

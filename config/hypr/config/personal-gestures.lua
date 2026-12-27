hl.config({
    input = {
        follow_mouse = 1,
        mouse_refocus = true,
        numlock_by_default = true,
        touchpad = {
            natural_scroll = true,
            drag_3fg = 0,
            tap_to_click = true,
        },
    },
})

hl.gesture({
    fingers = 3,
    direction = "horizontal",
    action = "workspace",
})

hl.gesture({
    fingers = 4,
    direction = "swipe",
    action = "resize",
})

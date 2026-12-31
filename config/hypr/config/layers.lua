hl.layer_rule({
    name = "personal-layer-blur",
    match = {
        namespace = "^(rofi|notifications|swaync-(notification-window|control-center)|waybar|logout_dialog)$",
    },
    blur = true,
})

hl.layer_rule({
    name = "personal-layer-alpha",
    match = {
        namespace = "^(rofi|notifications|swaync-(notification-window|control-center)|waybar|selection)$",
    },
    ignore_alpha = 0,
})

hl.layer_rule({
    name = "personal-selection",
    match = {
        namespace = "^selection$",
    },
    no_anim = true,
})

-- The screenshot selector shows a frozen picture, so it must appear at once.
hl.layer_rule({
    name = "personal-snap-select",
    match = {
        namespace = "^personal-snap-select$",
    },
    no_anim = true,
})

-- Zone picker, ruler and pointer rings: they must appear at once.
hl.layer_rule({
    name = "personal-overlay",
    match = {
        namespace = "^personal-overlay$",
    },
    no_anim = true,
})

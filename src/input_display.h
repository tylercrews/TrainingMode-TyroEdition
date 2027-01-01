#ifndef TM_INPUT_DISPLAY_H
#define TM_INPUT_DISPLAY_H
/* Training Lab's Input Display: a controller on the HUD with a fighter's inputs, for any event
 * whose .dat is built on dats/lab.dat, where the model is ("lab"). */

typedef struct Arch_LabData
{
    JOBJDesc *stick;
    JOBJDesc *cstick;
    void *save_icon;
    void *save_banner;
    JOBJDesc *controller;
    JOBJDesc *export_menu;
    JOBJDesc *export_popup;
} Arch_LabData;

typedef struct ButtonLookup
{
    u8 jobj;
    u8 dobj;
} ButtonLookup;
enum buttons_enum
{
    BTN_A,
    BTN_B,
    BTN_X,
    BTN_Y,
    BTN_START,
    BTN_DPADUP,
    BTN_DPADRIGHT,
    BTN_DPADLEFT,
    BTN_DPADDOWN,
    BTN_L,
    BTN_R,
    BTN_Z,
    BTN_NUM,
};
static ButtonLookup button_lookup[] = {
    {1, 0},  // A
    {2, 0},  // B
    {3, 0},  // X
    {4, 0},  // Y
    {5, 0},  // Start
    {6, 1},  // Dpad Up
    {6, 2},  // Dpad Right
    {6, 3},  // Dpad Left
    {6, 4},  // Dpad Down
    {11, 0}, // L
    {12, 0}, // R
    {13, 0}, // Z
};
static GXColor button_colors[] = {
    {50, 180, 50, 255},   // A
    {255, 50, 50, 255},   // B
    {127, 127, 127, 255}, // X
    {127, 127, 127, 255}, // Y
    {192, 192, 192, 255}, // Start
    {192, 192, 192, 255}, // Dpad Up
    {192, 192, 192, 255}, // Dpad Right
    {192, 192, 192, 255}, // Dpad Left
    {192, 192, 192, 255}, // Dpad Down
    {127, 127, 127, 255}, // L
    {127, 127, 127, 255}, // R
    {0, 0, 255, 255},     // Z
};
static int button_bits[] = {
    HSD_BUTTON_A,          // A
    HSD_BUTTON_B,          // B
    HSD_BUTTON_X,          // X
    HSD_BUTTON_Y,          // Y
    HSD_BUTTON_START,      // Start
    HSD_BUTTON_DPAD_UP,    // Dpad Up
    HSD_BUTTON_DPAD_RIGHT, // Dpad Right
    HSD_BUTTON_DPAD_LEFT,  // Dpad Left
    HSD_BUTTON_DPAD_DOWN,  // Dpad Down
    HSD_TRIGGER_L,         // L
    HSD_TRIGGER_R,         // R
    HSD_TRIGGER_Z,         // Z
};
// GX
#define INPUT_GXLINK 12
#define INPUT_GXPRI 80
// params
#define INPUT_SHELL_JOBJ 14
#define INPUT_SHELL_DOBJ 0
#define INPUT_COLOR_PRESSED { 255, 255, 255, 255 }

typedef struct Controller
{
    JOBJ *jobj;
    Vec2 ltrig_origin;
    Vec2 rtrig_origin;
} Controller;

static DOBJ *JOBJ_GetDObjChild(JOBJ *joint, int dobj_index)
{

    int count = 0;
    DOBJ *dobj = joint->dobj;

    while (count < dobj_index)
    {
        if (dobj->next == 0)
            assert("dobj not found!");

        else
            dobj = dobj->next;

        count++;
    }

    return dobj;
}

static JOBJ *InputDisplay_Root(void)
{
    JOBJDesc *root_desc = calloc(sizeof(JOBJDesc));
    root_desc->flags = JOBJ_ROOT_XLU | JOBJ_ROOT_TEXEDGE;
    root_desc->scale.X = 1;
    root_desc->scale.Y = 1;
    root_desc->scale.Z = 1;
    return JOBJ_LoadJoint(root_desc);
}

static void InputDisplay_Load(Controller *controller, JOBJDesc *model, JOBJ *root, Vec2 pos)
{
    JOBJ *controller_jobj = JOBJ_LoadJoint(model);
    controller->jobj = controller_jobj;
    controller_jobj->trans.X = pos.X;
    controller_jobj->trans.Y = pos.Y;
    JOBJ_AddChild(root, controller_jobj);

    // save trigger origins
    JOBJ *ltrig_jobj, *rtrig_jobj;
    JOBJ_GetChild(controller_jobj, &ltrig_jobj, button_lookup[BTN_L].jobj, -1);
    JOBJ_GetChild(controller_jobj, &rtrig_jobj, button_lookup[BTN_R].jobj, -1);
    controller->ltrig_origin.X = ltrig_jobj->trans.X;
    controller->ltrig_origin.Y = ltrig_jobj->trans.Z;
    controller->rtrig_origin.X = rtrig_jobj->trans.X;
    controller->rtrig_origin.Y = rtrig_jobj->trans.Z;
}

// A controller there on the HUD, for an event to update from `think`: its GObj's userdata is the Controller.
static inline void InputDisplay_Create(HSD_Archive *archive, Vec2 pos, void (*think)(GOBJ *))
{
    Arch_LabData *assets = Archive_GetPublicAddress(archive, "lab");
    if (!assets) return;
    GOBJ *gobj = GObj_Create(0, 0, 0);
    Controller *controller = calloc(sizeof(Controller));
    GObj_AddUserData(gobj, 4, HSD_Free, controller);
    GObj_AddProc(gobj, think, 4); // After an event's own think, at 3.
    JOBJ *root = InputDisplay_Root();
    InputDisplay_Load(controller, assets->controller, root, pos);
    GObj_AddObject(gobj, 3, root);
    GObj_AddGXLink(gobj, GXLink_Common, INPUT_GXLINK, INPUT_GXPRI);
}

// Shows this fighter's inputs, a CPU's or a player's, or hides it for 0.
static void InputDisplay_Update(Controller *controller, FighterData *ft_data)
{
    JOBJ *controller_jobj = controller->jobj;

    if (!controller_jobj) return;
    if (!ft_data) {
        // Aitch: I would LOVE to set the hidden flag instead of abusing the Z axis.
        // But for some reason it doesn't work! Lmk if you have a better idea.

        controller_jobj->trans.Z = -99999.0;
        //JOBJ_SetFlags(controller_jobj, JOBJ_HIDDEN);

        JOBJ_SetMtxDirtySub(controller_jobj);
        return;
    }

    controller_jobj->trans.Z = 0.0;

    // get controller data
    HSD_Pad *pad = PadGetEngine(ft_data->pad_index);

    float stickX, stickY, substickX, substickY, triggerR, triggerL;
    int held;

    if (Fighter_GetSlotType(ft_data->ply) == 0) {
        // show controller inputs
        stickX = pad->fstickX;
        stickY = pad->fstickY;
        substickX = pad->fsubstickX;
        substickY = pad->fsubstickY;
        triggerR = pad->ftriggerRight;
        triggerL = pad->ftriggerLeft;
        held = pad->held;
    } else {
        // show CPU inputs
        stickX = (float)ft_data->cpu.lstickX / 127.f;
        stickY = (float)ft_data->cpu.lstickY / 127.f;
        substickX = (float)ft_data->cpu.cstickX / 127.f;
        substickY = (float)ft_data->cpu.cstickY / 127.f;
        triggerR = (float)pad->ftriggerRight / 255.f;
        triggerL = (float)pad->ftriggerLeft / 255.f;
        held = ft_data->cpu.held;
    }

    // move lstick
    JOBJ *lstick_joint;
    JOBJ_GetChild(controller_jobj, &lstick_joint, 10, -1);
    lstick_joint->trans.X = stickX * 2.3;
    lstick_joint->trans.Y = stickY * 2.3;

    // move lstick
    JOBJ *rstick_joint;
    JOBJ_GetChild(controller_jobj, &rstick_joint, 8, -1);
    rstick_joint->trans.X = substickX * 2.3;
    rstick_joint->trans.Y = substickY * 2.3;

    // move ltrigger
    JOBJ *ltrig_joint;
    JOBJ_GetChild(controller_jobj, &ltrig_joint, button_lookup[BTN_L].jobj, -1);
    ltrig_joint->trans.X = triggerL * 0.5 + controller->ltrig_origin.X;
    ltrig_joint->trans.Z = triggerL * 1.5 + controller->ltrig_origin.Y;

    // move rtrigger
    JOBJ *rtrig_joint;
    JOBJ_GetChild(controller_jobj, &rtrig_joint, button_lookup[BTN_R].jobj, -1);
    rtrig_joint->trans.X = triggerR * -0.5 + controller->rtrig_origin.X;
    rtrig_joint->trans.Z = triggerR *  1.5 + controller->rtrig_origin.Y;

    // update button colors
    for (int i = 0; i < BTN_NUM; i++)
    {
        // Get buttons jobj and dobj from the lookup table
        JOBJ *button_jobj;
        JOBJ_GetChild(controller_jobj, &button_jobj, button_lookup[i].jobj, -1);
        DOBJ *button_dobj = JOBJ_GetDObjChild(button_jobj, button_lookup[i].dobj);

        // check if button is pressed
        if (held & button_bits[i])
        {
            // make white i guess for now
            GXColor color_pressed = INPUT_COLOR_PRESSED;
            button_dobj->mobj->mat->diffuse = color_pressed;
        }
        // not pressed, make the default color
        else
        {
            GXColor *color_released = &button_colors[i];
            button_dobj->mobj->mat->diffuse = *color_released;
        }
    }

    JOBJ_SetMtxDirtySub(controller_jobj);
}
#endif

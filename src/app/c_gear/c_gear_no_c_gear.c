// The ROM names this file no_gear.c.
#include "types.h"
#include "app/c_gear/c_gear_no_c_gear.h"
#include "constants/arc.h"
#include "gfl/archive/archive_arc_tool.h"
#include "gfl/archive/archive_arc_util.h"
#include "gfl/graphics/graphics_bg_system.h"
#include "gfl/graphics/graphics_gx_layers.h"
#include "gfl/heap/heap.h"
#include "gfl/net/net_gfl_net.h"
#include "nitro/gx.h"
#include "nitro/os.h"
#include "system/game/game_data.h"
#include "system/game/game_system.h"
#include "system/player/player_my_status.h"

typedef void (*NoGearFunction)(NoGearWork *work);

struct NoGearWork {
    // Called each frame, once set
    NoGearFunction func;
    u32 unk_04;
    u16 heapId;
    u32 unk_0c;
    u32 unk_10;
    // The characters of BG 6, as GFL_BGSystemLoadArcNCGRDynamic returns them
    u32 chars;
    GameSystem *gsys;
    u32 unk_1c;
    // Endless Emerald: the animated colors of the bottom screen (NoGear_Idle)
    u16 colors[16];
};

static void NoGear_SetFunctionCore(NoGearWork *work, NoGearFunction func, int line);
static void NoGear_SetFunction(NoGearWork *work, NoGearFunction func, int line);
static void NoGear_LoadGraphics(NoGearWork *work);
static void NoGear_SetupBGs(void);
static void NoGear_Init(NoGearWork *work);
static void NoGear_Release(NoGearWork *work);
static void NoGear_Idle(NoGearWork *work);

// The palette, by the player's gender
static const u32 sPaletteFileIds[2] = { 0, 1 };

static const BGSetup sBG6Setup = {
    0,
    0,
    0x800,
    0,
    BGRES_256x256,
    GX_BG_COLORMODE_16,
    GX_BG_SCRBASE(0x7000),
    GX_BG_CHARBASE(0x00000),
    0x6000,
    GX_BG_EXTPLTT_01,
    0,
    GX_BG_AREAOVER_XLU,
    FALSE,
};

static const BGSetup sBG5Setup = {
    0,
    0,
    0x800,
    0,
    BGRES_256x256,
    GX_BG_COLORMODE_16,
    GX_BG_SCRBASE(0x7800),
    GX_BG_CHARBASE(0x00000),
    0x6000,
    GX_BG_EXTPLTT_01,
    0,
    GX_BG_AREAOVER_XLU,
    FALSE,
};

static const BGSetup sBG4Setup = {
    0,
    0,
    0x800,
    0,
    BGRES_256x256,
    GX_BG_COLORMODE_16,
    GX_BG_SCRBASE(0x6800),
    GX_BG_CHARBASE(0x00000),
    0x6000,
    GX_BG_EXTPLTT_01,
    0,
    GX_BG_AREAOVER_XLU,
    FALSE,
};

// The line is unused
static void NoGear_SetFunctionCore(NoGearWork *work, NoGearFunction func, int line) {
    work->func = func;
}

static void NoGear_SetFunction(NoGearWork *work, NoGearFunction func, int line) {
    NoGear_SetFunctionCore(work, func, line);
}

static void NoGear_LoadGraphics(NoGearWork *work) {
    ArcTool *arc = GFL_ArcSystemCreateFileHandle(ARCID_C_GEAR, work->heapId);
    u32 gender = getTrainerGender(GetGameDataPlayerInfo(GSYS_GetGameData(work->gsys)));

    GFL_G2DIOLoadArcNCLRDefault(arc, sPaletteFileIds[gender], PALTYPE_SUB_BG, 0, 0, work->heapId);
    work->chars = GFL_BGSystemLoadArcNCGRDynamic(arc, 2, 6, 0, FALSE, work->heapId);
    GFL_G2DIOLoadNSCRSync(arc, 3, 6, 0, (u16)work->chars, 0, FALSE, work->heapId);
    GFL_ArcToolFree(arc);
    GFL_NetSetIconScreen(FALSE, work->heapId);
    GFL_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, TRUE);
}

static void NoGear_SetupBGs(void) {
    int bg;

    for (bg = 4; bg <= 7; bg++) {
        GFL_BGSystemSetBGEnabled(bg, FALSE);
    }

    {
        BGSetup setup = sBG6Setup;

        GFL_BGSystemCreateBG(6, &setup, BGMODE_TEXT);
        GFL_BGSystemSetBGEnabled(6, TRUE);
        GFL_BGSystemSetBGPriority(6, 3);
        GFL_BGSystemFillScriptArea(6, 0, 0, 0, 32, 32, BGSYS_FILL_TILE_PALETTE);
        GFL_BGSystemLoadScript(6);
    }
    {
        BGSetup setup = sBG5Setup;

        GFL_BGSystemCreateBG(5, &setup, BGMODE_TEXT);
        GFL_BGSystemSetBGEnabled(5, TRUE);
        GFL_BGSystemSetBGPriority(5, 1);
        GFL_BGSystemFillScriptArea(5, 0, 0, 0, 32, 32, BGSYS_FILL_TILE_PALETTE);
        GFL_BGSystemLoadScript(5);
    }
    {
        BGSetup setup = sBG4Setup;

        GFL_BGSystemCreateBG(4, &setup, BGMODE_TEXT);
        GFL_BGSystemSetBGEnabled(4, TRUE);
        GFL_BGSystemSetBGPriority(4, 2);
        GFL_BGSystemFillScriptArea(4, 0, 0, 0, 32, 32, BGSYS_FILL_TILE_PALETTE);
        GFL_BGSystemLoadScript(4);
    }
}

static void NoGear_Init(NoGearWork *work) {
    NoGear_SetupBGs();
    NoGear_LoadGraphics(work);
    NoGear_SetFunction(work, NoGear_Idle, 327);
}

static void NoGear_Release(NoGearWork *work) {
    GFL_BGSystemFreeCharMemory(6, (u16)work->chars, (u16)(work->chars >> 16));
    GFL_BGSystemReleaseBG(4);
    GFL_BGSystemReleaseBG(5);
    GFL_BGSystemReleaseBG(6);
    GFL_BGSystemSetBGEnabled(4, FALSE);
    GFL_BGSystemSetBGEnabled(5, FALSE);
    GFL_BGSystemSetBGEnabled(6, FALSE);
    GFL_BGSystemSetBGEnabledB(GX_PLANEMASK_OBJ, FALSE);
}

// Endless Emerald: the Hoenn bottom screen (tools/endless/ui_subscreen.py) is animated by its palette: the sea's
// bands brighten in a wave that runs down them, the crests' two sets of runs swap their light so that it seems to
// run along the waves, and two sets of sparkles twinkle in turn
#define RGB5(r, g, b) ((u16)(((r) >> 3) | (((g) >> 3) << 5) | (((b) >> 3) << 10)))

static const u8 sSeaColors[5][3] = {
    { 92, 178, 184 }, { 66, 156, 172 }, { 46, 132, 156 }, { 32, 108, 136 }, { 22, 86, 114 },
};

// A sine table, 0 to 64 for a turn of 32 steps
static const u8 sWave[32] = {
    32, 38, 44, 50, 55, 59, 62, 63, 64, 63, 62, 59, 55, 50, 44, 38,
    32, 26, 20, 14, 9, 5, 2, 1, 0, 1, 2, 5, 9, 14, 20, 26,
};

static u16 NoGear_Mix(const u8 *from, int r, int g, int b, int amount) {
    // amount 0 to 64: from the color toward (r, g, b)
    return RGB5(from[0] + (r - from[0]) * amount / 64, from[1] + (g - from[1]) * amount / 64,
                from[2] + (b - from[2]) * amount / 64);
}

static void NoGear_Idle(NoGearWork *work) {
    static const u8 sFoam[3] = { 120, 196, 194 };
    u32 t = work->unk_04++;
    int i;

    if (t % 4 != 0) {
        return;
    }
    t /= 4;
    for (i = 0; i < 5; i++) {
        work->colors[6 + i] = NoGear_Mix(sSeaColors[i], 255, 255, 255, sWave[(t + 32 - i * 4) % 32] / 8);
    }
    work->colors[11] = NoGear_Mix(sFoam, 250, 252, 250, 24 + sWave[t % 32] * 5 / 8);
    work->colors[15] = NoGear_Mix(sFoam, 250, 252, 250, 24 + sWave[(t + 16) % 32] * 5 / 8);
    work->colors[12] = RGB5(188, 232, 220);
    work->colors[13] = sWave[(t * 2) % 32] > 52 ? RGB5(255, 255, 255) : RGB5(92, 178, 184);
    work->colors[14] = sWave[(t * 2 + 13) % 32] > 52 ? RGB5(255, 255, 255) : RGB5(66, 156, 172);
    DC_FlushRange(work->colors, sizeof(work->colors));
    GXS_LoadBGPltt(&work->colors[6], 6 * 2, 10 * 2);
}

NoGearWork *NoGear_Create(CGearSettings *saveData, FieldSubscreen *subscreen, GameSystem *gsys) {
    NoGearWork *work = GFL_HeapAllocate(HEAPID_FIELD_MAP, sizeof(NoGearWork), TRUE, "no_gear.c", 376);

    work->heapId = HEAPID_FIELD_MAP;
    work->gsys = gsys;
    NoGear_Init(work);
    return work;
}

void NoGear_Update(NoGearWork *work) {
    if (work->func != NULL) {
        work->func(work);
    }
    // The connection state is fetched but not used
    WirelessScanDwc_GetStatus(GameData_GetWifiList(GSYS_GetGameData(work->gsys)));
}

void NoGear_Draw(NoGearWork *work) {
}

void NoGear_Free(NoGearWork *work) {
    NoGear_Release(work);
    G2S_BlendNone();
    GFL_HeapFree(work);
}

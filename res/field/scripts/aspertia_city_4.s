#include "asm/field_script.inc"
#include "text/script/aspertia_city_4.h"

    ScriptEntry AspertiaCity4_Init_Setup
    ScriptEntry AspertiaCity4_Npc_TwinsLiepard
    ScriptEntry AspertiaCity4_Npc_PokemonCryPreoooww
    ScriptEntry AspertiaCity4_Bg_RegionMap
    ScriptEntry AspertiaCity4_Event_TruckRide
    ScriptEntry AspertiaCity4_Trigger_LeaveTruck
    ScriptEntriesEnd
    WorkSetConst 0x8020, 0

AspertiaCity4_Init_Setup:
    VMStackPush EVENT_WORK_FLOCCESY_RANCH_2_RIVAL_HERDIER_STATE
    VMStackPushConst 0
    VMStackCmp CMP_EQ
    VMStackPush EVENT_WORK_ASPERTIA_CITY_BIANCA_INTRO_STATE
    VMStackPushConst 7
    VMStackCmp CMP_EQ
    VMStackCmp CMP_AND
    VMJumpIf CMP_STACK, L_0045
    FlagSet EVENT_FLAG_ASPERTIA_CITY_4_HIDE_LIEPARD_TWINS
    VMJump L_0049

L_0045:
    FlagReset EVENT_FLAG_ASPERTIA_CITY_4_HIDE_LIEPARD_TWINS

L_0049:
    VMStackPushFlag EVENT_FLAG_ASPERTIA_CITY_4_HIDE_POKEMON_CRY
    VMStackPushConst 1
    VMStackCmp CMP_EQ
    VMJumpIf CMP_STACK, L_0083
    VMStackPushFlag EVENT_FLAG_0x01e3
    VMStackPushConst 1
    VMStackCmp CMP_EQ
    VMStackPushFlag EVENT_FLAG_ASPERTIA_CITY_4_TALKED_TO_LIEPARD_TWINS
    VMStackPushConst 1
    VMStackCmp CMP_EQ
    VMStackCmp CMP_AND
    VMJumpIf CMP_STACK, L_0083
    FlagReset EVENT_FLAG_ASPERTIA_CITY_4_HIDE_POKEMON_CRY

L_0083:
    VMHalt

AspertiaCity4_Npc_TwinsLiepard:
    ActorsPauseAll
    WordSetPlayerName 0
    RecordGet 71, EVENT_WORK_LOCAL_0F
    VMStackPush EVENT_WORK_ASPERTIA_CITY_BIANCA_INTRO_STATE
    VMStackPushConst 1
    VMStackCmp CMP_EQ
    VMJumpIf CMP_STACK, L_00BD
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    // "[f000]Ā\u0001\u0000, did you find\nthat lady called Bianca?[f000]븁\u0000\nI hope you get a Pokémon soon!"
    ParentActorMessage MSGFILE_SCRIPT, AspertiaCity4_Text_DidFindLadyCalled, 0, 0
    LastKeyWait
    ActorMessageClose
    VMJump L_01E1

L_00BD:
    VMStackPush EVENT_WORK_FLOCCESY_RANCH_2_RIVAL_HERDIER_STATE
    VMStackPushConst 0
    VMStackCmp CMP_EQ
    VMStackPush EVENT_WORK_ASPERTIA_CITY_BIANCA_INTRO_STATE
    VMStackPushConst 8
    VMStackCmp CMP_EQ
    VMStackCmp CMP_AND
    VMJumpIf CMP_STACK, L_0100
    VMCall L_01E7
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    // "I wish...[f000]븁\u0000\nI wish my big brother could go on a\njourney for his Pokémon, not for me."
    ParentActorMessage MSGFILE_SCRIPT, AspertiaCity4_Text_WishWishBigBrother, 0, 0
    LastKeyWait
    ActorMessageClose
    VMJump L_01E1

L_0100:
    VMStackPush EVENT_WORK_FLOCCESY_RANCH_2_RIVAL_HERDIER_STATE
    VMStackPushConst 1
    VMStackCmp CMP_GE
    VMStackPush EVENT_WORK_ASPERTIA_CITY_BIANCA_CHEREN_REUNION_STATE
    VMStackPushConst 2
    VMStackCmp CMP_LE
    VMStackCmp CMP_AND
    VMJumpIf CMP_STACK, L_0143
    VMCall L_01E7
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    // "Oh, [f000]Ā\u0001\u0000!\nTake care of [f000]ā\u0001\u0001![f000]븁\u0000\nOnly Trainers can protect\ntheir own Pokémon!"
    ParentActorMessage MSGFILE_SCRIPT, AspertiaCity4_Text_OhTakeCareOnly, 0, 0
    LastKeyWait
    ActorMessageClose
    VMJump L_01E1

L_0143:
    VMStackPush EVENT_WORK_VICTORY_ROAD_16_RIVAL_BATTLE_STATE
    VMStackPushConst 1
    VMStackCmp CMP_EQ
    VMJumpIf CMP_STACK, L_01C7
    VMCall L_01E7
    VMStackPushFlag EVENT_FLAG_0x01e3
    VMStackPushConst 1
    VMStackCmp CMP_EQ
    VMStackPushFlag EVENT_FLAG_ASPERTIA_CITY_4_TALKED_TO_LIEPARD_TWINS
    VMStackPushConst 1
    VMStackCmp CMP_EQ
    VMStackPushFlag EVENT_FLAG_ASPERTIA_CITY_4_HIDE_POKEMON_CRY
    VMStackPushConst 0
    VMStackCmp CMP_EQ
    VMStackCmp CMP_AND
    VMStackCmp CMP_AND
    VMJumpIf CMP_STACK, L_01A9
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    // "[f000]Ā\u0001\u0000![f000]븁\u0000\nLook![f000]븁\u0000\nLiepard looks so happy\nwhen I pet its head!"
    ParentActorMessage MSGFILE_SCRIPT, AspertiaCity4_Text_LookLiepardLooksHappy, 0, 0
    LastKeyWait
    ActorMessageClose
    VMJump L_01C1

L_01A9:
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    // "Know what?\nMy big brother told me something.[f000]븁\u0000\nHe said to talk to the Liepard\ninside the Poké Ball lots and lots,[f000]븀\u0000\nlike I'm doing, until it remembers me![f000]븁\u0000\nAnd to pet it, even if it's just on\nthe outside of the Poké Ball!"
    ParentActorMessage MSGFILE_SCRIPT, AspertiaCity4_Text_KnowWhatBigBrother, 0, 0
    LastKeyWait
    ActorMessageClose
    FlagSet EVENT_FLAG_ASPERTIA_CITY_4_TALKED_TO_LIEPARD_TWINS

L_01C1:
    VMJump L_01E1

L_01C7:
    VMCall L_01E7
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    // "Hi, [f000]Ā\u0001\u0000![f000]븁\u0000\nWow! It's [f000]ā\u0001\u0001![f000]븁\u0000\nYou know lots of other Pokémon, right?\nCool!"
    ParentActorMessage MSGFILE_SCRIPT, AspertiaCity4_Text_HiWowItsKnow, 0, 0
    LastKeyWait
    ActorMessageClose

L_01E1:
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

L_01E7:
    PokemonPartyGetMemberByType 0x8020, 2
    WordSetPartyPokemonSpecies 1, 0x8020
    VMReturn

AspertiaCity4_Npc_PokemonCryPreoooww:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    PVPlay 510, 0
    // "Preoooww... ♪"
    ParentActorMessage MSGFILE_SCRIPT, AspertiaCity4_Text_Preoooww, 0, 0
    PVWait
    LastKeyWait
    ActorMessageClose
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

AspertiaCity4_Bg_RegionMap:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    InfoMessage AspertiaCity4_Text_TruckBox, 2
    LastKeyWait
    InfoMessageClose
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt
    .balign 4, 0

// Endless Emerald: the moving truck where the game starts (Emerald's InsideOfTruck). After the fade in, it rocks on
// the road for a few seconds, brakes and stops; then the player is free to walk out by the open back door
AspertiaCity4_Event_TruckRide:
    ActorsPauseAll
    EvCameraShake 0, 1, 8, 24, 0, 0, 0, 0
    EvCameraShake 0, 2, 5, 2, 0, 0, 0, 0
    SEPlay SEQ_SE_DANSA
    EvCameraShake 1, 1, 4, 2, 0, 0, 0, 0
    VMSleep 20
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

// Stepping out of the back door: Littleroot, by the truck, where Mom comes out to welcome the player
// (AspertiaCity_Event_AureaSeasons)
AspertiaCity4_Trigger_LeaveTruck:
    ActorsPauseAll
    RTReserveScript SCRIPT_ID(AspertiaCity_Event_AureaSeasons)
    MapChangeWarp ZONE_ASPERTIA_CITY, 41, 721, 0
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

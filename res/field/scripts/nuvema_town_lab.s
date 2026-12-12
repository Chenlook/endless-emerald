#include "asm/field_script.inc"
#include "text/script/nuvema_town_lab.h"

    ScriptEntry NuvemaTownLab_Bg_Photo
    ScriptEntry NuvemaTownLab_Bg_AdventureRule1
    ScriptEntry NuvemaTownLab_Bg_AdventureRule2
    ScriptEntry NuvemaTownLab_Bg_Books
    ScriptEntry NuvemaTownLab_Bg_ResearchMaterials
    ScriptEntry NuvemaTownLab_Npc_JuniperPermit
    ScriptEntry NuvemaTownLab_Npc_CedricSuperRod
    ScriptEntry NuvemaTownLab_Npc_PokemonCry
    ScriptEntry NuvemaTownLab_Npc_PokemonCry_2
    ScriptEntry NuvemaTownLab_Init_Setup
    ScriptEntry NuvemaTownLab_Event_BirchThanks
    ScriptEntriesEnd

NuvemaTownLab_Init_Setup:
    HollowRivalSetValue 0, 0
    VMHalt

NuvemaTownLab_Bg_Photo:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    // "Father and daughter...[f000]븁\u0000\nIt's a picture of the two\nProfessor Junipers."
    InfoMessage NuvemaTownLab_Text_FatherDaughterItsPicture, 2
    LastKeyWait
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Bg_AdventureRule1:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    // "Adventure Rule No. 1\nThe X Button opens the menu."
    InfoMessage NuvemaTownLab_Text_AdventureRuleNo1, 2
    LastKeyWait
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Bg_AdventureRule2:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    // "Adventure Rule No. 2\nRecord your progress with SAVE."
    InfoMessage NuvemaTownLab_Text_AdventureRuleNo2, 2
    LastKeyWait
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Bg_Books:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    // "There are lots of books about Pokémon!"
    InfoMessage NuvemaTownLab_Text_ThereLotsBooksAbout, 2
    LastKeyWait
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Bg_ResearchMaterials:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    // "There are lots of materials and\nresearch reports about Pokémon!"
    InfoMessage NuvemaTownLab_Text_ThereLotsMaterialsResearch, 2
    LastKeyWait
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Npc_JuniperPermit:
    // Endless Emerald: Juniper's lab is Professor Birch's lab of Littleroot
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    ActorMessageGendered 1024, NuvemaTownLab_Text_BirchSeeMay, NuvemaTownLab_Text_BirchSeeBrendan, 1, 0, 0
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

// Endless Emerald: reserved by Route 101's rescue (Route19_Npc_BirchsBag) for the arrival in the lab
NuvemaTownLab_Event_BirchThanks:
    ActorsPauseAll
    FadeInBlackQ
    FadeWait
    WordSetPlayerName 0
    ActorMessage MSGFILE_SCRIPT, NuvemaTownLab_Text_BirchYoureNormansChild, 1, 0, 0
    MessageWindowCloseAll
    ActorMessageGendered 1024, NuvemaTownLab_Text_BirchMayRoute103, NuvemaTownLab_Text_BirchBrendanRoute103, 1, 0, 0
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Npc_CedricSuperRod:
    // Endless Emerald: Cedric Juniper is Birch's aide
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    ParentActorMessage MSGFILE_SCRIPT, NuvemaTownLab_Text_AideFieldwork, 0, 0
    LastKeyWait
    MessageWindowCloseAll
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Npc_PokemonCry:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    PVPlay 505, 0
    // "Skreet! Skreet!"
    ParentActorMessage MSGFILE_SCRIPT, NuvemaTownLab_Text_SkreetSkreet, 0, 0
    PVWait
    LastKeyWait
    ActorMessageClose
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt

NuvemaTownLab_Npc_PokemonCry_2:
    ActorsPauseAll
    SEPlay SEQ_SE_MESSAGE
    ActorSetEyeToEye
    PVPlay 573, 0
    // "Pfoooh!"
    ParentActorMessage MSGFILE_SCRIPT, NuvemaTownLab_Text_Pfoooh, 0, 0
    PVWait
    LastKeyWait
    ActorMessageClose
    FinishAllEvents
    ActorsUnpauseAll
    VMHalt
    .balign 4, 0

NuvemaTownLab_Movement_JuniperPermit_Npc1:
    Move MOVEMENT_WALK_DOWN_6F, 1
    MoveEnd

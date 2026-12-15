# Endless Emerald

Hoenn (Pokémon Émeraude) reconstruit sur le moteur 3D de Pokémon Noir 2, à partir du décomp
[pokebw2](https://github.com/fuddlesworth/pokebw2) (GPL-3.0, voir README.md). Objectif : un jeu .nds aussi abouti que
Boundless Black 2, en français.

Ce fichier est la référence du projet. **Toute nouvelle conversation commence par le lire**, et toute session se
termine en mettant à jour « État actuel » et « Prochaine étape ».

## Vision

- Hoenn en 3D style Noir 2, maps générées par script depuis les données du décomp pokeemerald (aucune modélisation
  manuelle : sol, reliefs, eau à partir des tiles GBA, arbres et bâtiments = objets 3D de Noir 2).
- Jeu en français.
- Plus tard : level cap par badge, NaviDex, région équilibrée, plus de 8 badges, éventuellement Kanto en post-game,
  Pokémon au-delà de la Gen 5 (le plus incertain).
- Shaïn ne modélise pas et ne code pas sur ce projet : Claude fait le travail et le teste lui-même dans l'émulateur.

## État actuel

- [x] Décomp de Noir 2 importé, build vérifié identique à l'original (SHA1 `e51e6dfb…`).
- [x] Textes du jeu en français (repris de la ROM FR `IREF`), vérifié en jeu.
- [x] Test automatique : émulateur headless + captures (`tools/endless/emu_shot.py`, et `emu_run.py` pour piloter
  les touches et les savestates).
- [x] Prototype : Bourg-en-Vol en 3D à la place de Pavonnay, vérifié en jeu (le joueur marche dans la ville, la
  forêt bloque). Générée par `tools/endless/littleroot.py POKEEMERALD_DIR` (layout de `LittlerootTown/map.bin`) dans
  les chunks `overworld_2_map01_22` (nord) et `_23` (sud) : sol, forêt (plans d'arbres comme Noir 2), fleurs,
  maisons/labo/panneaux = props de Pavonnay (ids 305, 306, 304, 151, 153), collision `terrain_0.csv`.
  `littleroot_events.py` déplace portes, panneaux, PNJ et point d'envol de `res/field/events/aspertia_city.json`.
- [x] Les scènes d'intro de Pavonnay (appel d'Aurea, Bianca, Maman) sont neutralisées dans
  `res/field/scripts/aspertia_city.s` (`Init_Setup` met l'état à 7, `Event_AureaSeasons` est vide) : elles bloquaient
  le jeu car elles visent des coordonnées de Pavonnay. Le nouveau jeu démarre dans Bourg-en-Vol, joueur libre.
- [x] Le joueur est visible dès le début de partie : le jeu le cache pendant le fondu d'ouverture et l'intro de
  Pavonnay le réaffichait en entrant dans la maison ; `AspertiaCity_Event_AureaSeasons` recharge maintenant
  Bourg-en-Vol au point de départ (`MapChangeCore`), ce qui le réaffiche. (Avant ce correctif, le personnage visible
  à l'écran était un PNJ ; le joueur était invisible.)
- [x] Route 101 en 3D à la place de la moitié ouest de la Route 19 (chunk `overworld_2_map01_21`, zone
  `ZONE_ROUTE_19`), juste au nord de Bourg-en-Vol, vérifiée en jeu : `tools/endless/route101.py POKEEMERALD_DIR`
  (layout de `Route101/map.bin` et comportements des metatiles) génère sol, chemins de terre (`michi01a`), herbe
  haute (3 plans `kusa_ec1-3` comme Noir 2), rebords sautables, forêt, panneau, et la collision : herbe haute
  `0x240004`, rebord `0x10075` (saut vers le sud), sol `0x80001f`, terre `0x800003`, mur `0x810001`. Jeu de textures
  `MAP_TEXTURE_SET_SHARED_DANSA01A_183` (celui de la Route 19). La sortie nord de Bourg-en-Vol (colonnes 16-17 de la
  grille) monte tout droit dans la route. La moitié est de la Route 19 (`map02_21`) reste celle du jeu, derrière la
  forêt ; le nord de la Route 101 est fermé (Rosyères pas encore faite).
- [x] Rencontres de la Route 101 d'Émeraude dans `res/field/encounters/route_19.json` (Chenipotte, Medhyèna,
  Zigzaton niv. 2-3, taux herbe 10) : combat vérifié (Medhyèna sauvage, Arcko envoyé).
- [x] Sac du Prof. Seko sur la Route 101 (place d'Émeraude) : choix Arcko / Poussifeu / Gobou niv. 5
  (`Route19_Npc_BirchsBag` dans `res/field/scripts/route_19.s`, l'ancienne fillette de la Route 19 ; il disparaît
  avec le drapeau de la Pierre Eau de la Route 19, restée dans la forêt). Pas encore la scène du Zigzaton.
- [x] Événements de la Route 19 dans ce chunk (Bianca, portail, objets, déclencheurs) déplacés dans la forêt
  (`route101.py` repart de la version d'origine du JSON) ; panneau « Route 101 » et un gamin aux places d'Émeraude.
- [x] Noms de lieux : « Bourg-en-Vol », « Route 101 » et « Rosyères » (`res/text/overrides/places.name.txt`, noms de
  lignes 118, 123 et 125 du fichier).
- [x] Portes de Bourg-en-Vol vérifiées en jeu (maison du joueur, maison de la rivale, labo → intérieurs de Pavonnay).
- [x] Rosyères (`OldaleTown`) : `tools/endless/oldale.py POKEEMERALD_DIR` génère le nouveau chunk
  `overworld_2_map01_20` (au-dessus de la Route 101, modèle ajouté à `generated/map_models.txt`, case de la matrice
  `overworld.json` ligne 20, zone `ZONE_FLOCCESY_TOWN`) : sol, chemins, fleurs, forêt, Centre Pokémon (prop 0),
  3 maisons (305/306), panneau, collision. Ses 4 portes mènent aux intérieurs de Floccesy (Centre Pokémon, 3 maisons).
  `ZONE_FLOCCESY_TOWN` utilise maintenant l'aire `AREA_ASPERTIA_CITY` (les textures de la Route 19 n'ont pas de
  maisons). Les événements de Floccesy sont déplacés (PNJ, panneau, point d'envol). `route101.py` ouvre la sortie nord
  (colonnes 8-11) jusqu'à Rosyères. Vérifié : Bourg-en-Vol → Route 101 → Rosyères à pied, Centre Pokémon.
- [x] Le nouveau jeu commence dans la maison du joueur (`AspertiaCity_Event_AureaSeasons` : `MapChangeCore` vers
  `ZONE_ASPERTIA_CITY_2`) : revenir directement dans la ville laissait parler/déclencheurs inactifs jusqu'à la
  première porte.
- [x] Sans Pokémon, les hautes herbes de la Route 101 sont fermées : deux déclencheurs
  (`Route19_Trigger_NeedPokemon*`, générés par `route101.py`) renvoient le joueur tant qu'il n'a pas pris le starter.
- [x] Workflow GitHub « Build » hérité du décomp supprimé (il échouait toujours : ROM privées, SHA1 d'origine).
- [x] Intro de Noir 2 remplacée par celle d'Émeraude (v0.03) : discours du Prof. Seko (textes de
  `res/text/system/game_start.txt`, mêmes ID), Nénupiot à la place de Pashmilla, choix garçon/fille, nom, pas de nom
  de rival (`src/demo/intro/intro_script.c`, `NewGame_Main` de `src/demo/title/title_game_start.c`). Plus de bannière
  de saison ni de survol d'Unys (`EventGameOpening_Callback`). Il reste les visuels de Noir 2 (sprite de Keteleeria,
  modèles de Matis/Mei) à remplacer par Seko, Brice et Flora.
- [x] **Raccourci de dev** : tenir **R** en validant « Nouvelle partie » saute toute l'intro (garçon nommé « Brice »)
  et arrive dans la maison en ~8 s.
- [x] La partie démarre directement dans la maison du joueur (`EventFieldFirst_Create` dans
  `src/field/event/event_map_change.c`, case (5, 8) de `ZONE_ASPERTIA_CITY_2`) ; les scripts d'ouverture de Pavonnay
  ne tournent plus. Avant (v0.02), la maison était chargée par un script pendant l'ouverture et ses objets
  (figurine, maquette...) ne répondaient pas ou plantaient jusqu'à la première porte.
- [x] Scène du Zigzaton d'Émeraude sur la Route 101 (v0.04), vérifiée en jeu de bout en bout : en entrant sur la
  route depuis Bourg-en-Vol (déclencheur `Route19_Trigger_BirchRescue`), « À-à l'aide ! », Seko et le Zigzaton
  tournent dans l'herbe, Seko demande la Poké Ball de son sac ; tant que c'est en cours, revenir au sud ou aller vers
  les hautes herbes donne « Ne me laisse pas comme ça ! ». Le sac : choix du starter, combat contre Zigzaton niv. 2
  (`CallWildBattle`), remerciements, fondu et arrivée au labo (`RTReserveScript` + `MapChangeCore`), où Seko
  explique qu'on est l'enfant de Norman, laisse le Pokémon et parle de Flora/Brice sur la Route 103. État dans
  `EVENT_WORK_ROUTE_19_BIANCA_ALDER_STATE` (0 avant, 10 pendant, 11 après ; les déclencheurs d'origine de la Route 19
  sont dans la forêt cachée). Seko = PNJ de l'ancien Alder (modèle de Cédric Keteleeria), Zigzaton = PNJ de l'ancienne
  Bianca (Ponchiot `OBJ_CODE_306` en attendant un sprite ; un modèle doit être dans le cache PNJ de la zone,
  `res/field/actors/npc_caches/route_19.json`, sinon il est invisible).
- [x] Le labo de Bourg-en-Vol est maintenant le vrai labo de Keteleeria (`ZONE_NUVEMA_TOWN_LAB`) : Seko (modèle de
  Cédric), son assistant, les Pokémon d'Unys cachés ; sa sortie ramène à la porte du labo de Bourg-en-Vol.
- [x] Arrivée d'Émeraude (v0.05) : la partie démarre dehors, deux cases à gauche de la maison (la place du camion,
  `EventFieldFirst_Create`), le script de zone 30 de Bourg-en-Vol (`AspertiaCity_Event_AureaSeasons`) fait sortir
  Maman, qui accueille le joueur, puis tous deux entrent et Maman parle dans la maison
  (`AspertiaCity2_Event_MomWelcome`) ; ensuite elle envoie chez le Prof. Seko. Seko n'est pas au labo tant qu'il
  n'est pas sauvé (drapeau `EVENT_FLAG_NUVEMA_TOWN_LAB_RECEIVED_JUNIPER_PERMIT`, mis à l'arrivée, retiré au sauvetage).
- [x] **Changer de carte dans un script : `MapChangeWarp ZONE, x, z, dir`** (après `RTReserveScript` pour enchaîner
  un script à l'arrivée ; il gère le fondu). `MapChangeCore` laisse la carte d'arrivée sans portes ni objets actifs
  jusqu'à la porte suivante (cause des plantages de v0.02).
- [x] **Une seule aire pour Hoenn** (v0.06) : le jeu charge l'aire (jeu de textures + jeu de props + éclairage) de
  la zone où l'on entre par une porte ou un fondu, et la garde en marchant d'un chunk à l'autre. Bourg-en-Vol, la
  Route 101 (`ZONE_ROUTE_19`) et Rosyères utilisent donc toutes `AREA_ASPERTIA_CITY` (`route101.py` et `oldale.py`
  l'écrivent). C'était la cause des maisons en rochers de Rosyères (après un combat sur la Route 101, l'aire de la
  Route 19 n'a pas les props 305/306) et des sols violets (textures de la Route 19 lues dans le jeu d'Aspertia, ou
  l'inverse). Toute nouvelle carte de Hoenn reliée à pied doit prendre cette aire.
- [x] **Éclairage d'Émeraude** (v0.06) : `FIELD_LIGHTS_HOENN` (`tools/endless/hoenn_lights.py`), plein jour clair à
  toute heure et toute saison, donné aux aires d'Aspertia ; plus de nuit bleue de Noir 2.
- [x] Collision du Centre Pokémon de Rosyères copiée de celle de Floccesy (7 cases de large, 5 rangées + la rangée de
  la porte), vérifiée en jeu (côtés bloqués, porte → intérieur).
- [x] Maman est là dès l'entrée dans la maison (drapeau levé avant le changement de carte, place (5, 6) dans
  `aspertia_city_2.json`) au lieu d'apparaître après le fondu. Règle : un PNJ d'une scène d'arrivée doit être placé
  avant le changement de carte, jamais avec `ActorAdd` après.
- [x] **Sprites de Boundless Black 2** (v0.07, `tools/endless/boundless_sprites.py BOUNDLESS_ROM`) : Boundless ajoute
  643 codes d'objet après les modèles 3D (Pokémon des Gen 6 à 9, personnages de toutes les régions) et ne change pas
  ceux de Noir 2. Repris : Brice (`OBJ_CODE_BRENDAN`, et le sprite de marche du joueur `hero`), Flora
  (`OBJ_CODE_MAY`, `heroine`), Prof. Seko (`OBJ_CODE_BIRCH`), tenues de ROSA. Codes ajoutés à partir de `0x200b`,
  lus par `GetIndexOfObjID` jusqu'à `0x2100` (`src/system/save_data/save_data_field_actor.c`). Les Pokémon des Gen 1
  à 5 marchant sur la carte existent déjà dans Noir 2 (`OBJ_CODE_POKEMON_*`) : le Zigzaton de la Route 101 est
  `OBJ_CODE_POKEMON_ZIGZAGOON`. Un code doit être dans le cache PNJ de la zone (`npc_caches/`). La course du joueur
  reprend les images de marche (Boundless n'a pas de course) ; vélo, surf, etc. restent ceux de Matis/Mei.
  Sprites de Boundless Black 2 (hack de Noir 2) : crédit à son équipe.
- [x] **Prototype refusé par Shaïn (13/12) : intérieurs en graphismes GBA plaqués** (labo seulement, sur main, jamais
  livré en ROM). Le labo actuel est ce prototype ; à remplacer par des assets recréés (voir Prochaine étape). Détail : `tools/endless/interior.py POKEEMERALD_DIR lab` dessine la
  carte d'Émeraude comme la GBA (`gba_map.py` : tuiles, palettes, métatiles des tilesets de pokeemerald) dans une
  texture d'un nouveau jeu de textures (`res/field/maps/textures/hoenn_lab/`), et la monte en diorama : cases
  praticables au sol, chaque colonne de cases bloquées (murs, étagères, bureaux, machines) en panneau debout incliné
  face à la caméra (53°), sol sous les panneaux. Collision d'Émeraude. Le labo du Prof. Seko remplace le modèle du
  labo de Keteleeria (`ZONE_NUVEMA_TOWN_LAB`), avec sa propre aire `AREA_HOENN_LAB` ; Seko (6, 4), l'assistant
  (9, 8), le tapis de sortie (6-7, 12), arrivée après le sauvetage (6, 5). Vérifié en jeu.
  Ce qu'il a fallu ouvrir : `map_texture_data.py`/`map_model_data.py` construisent les jeux de textures ajoutés
  après ceux du jeu depuis leurs PNG (`generated_set`, 8 bits, une palette par texture), et `AREA_COUNT`
  (`src/system/zone/zone_area_data.c`) passe de 0x199 à 0x200 (au-delà, le jeu chargeait l'aire 0 : textures absentes).
- [x] **Assets recréés (v0.08), aucun asset de Noir 2 dans le début du jeu.** Outils (`tools/endless/`) :
  `kit3d.py` (toiles peintes en numpy, atlas, boîtes/prismes/dômes avec lumière cuite dans COLOR_0, GLB sans
  normales), `paint.py` (textures d'intérieur), `room3d.py` (labo, rez-de-chaussée et chambre de la maison du
  joueur, meubles d'après les métatiles d'Émeraude ; `python3 tools/endless/room3d.py POKEEMERALD lab
  player_house_1f player_house_2f`), `asset_catalog.py` (bibliothèque d'assets triée avec leurs références GBA dans
  `docs/endless/assets/`, `find LAYOUT` cherche les réutilisations), `outdoor_paint.py` + `outdoor3d.py`
  (extérieurs : `python3 tools/endless/outdoor3d.py POKEEMERALD` construit d'un seul tenant les chunks map01_20 à 23,
  Rosyères, Route 101, Bourg-en-Vol, forêt sud : sol et chemins en grille duale (16 transitions peintes), arbres,
  hautes herbes, fleurs, rebords et panneaux en panneaux inclinés face à la caméra, maisons, labo, Centre Pokémon et
  Boutique modélisés ; jeu de textures `hoenn_out`, aire `AREA_HOENN_OUT` pour les trois zones ; le chunk est de la
  Route 19 sort de la matrice). Sprites : `sprite_edits.py` (Maman, assistant, héros, Flora), `birch_sprite.py`
  (Seko trapu d'après l'artwork, raie au milieu), `zigzagoon_sprite.py` (Zigzaton d'après Émeraude). Ordre :
  `boundless_sprites.py`, puis `sprite_edits.py`, puis `birch_sprite.py`.
- [x] Interface, première passe (v0.09) : `intro_professor.py` (grand Seko de l'intro, `res/graphics/intro/professor.*`,
  cellules MCSS d'un seul quad), `ui_colors.py` (bulle de dialogue et fenêtres système en sarcelle, bordure épaisse),
  `ui_recolor.py` (menu du terrain), `ui_subscreen.py` (écran du bas avant le C-Gear : ciel et mer, tuile 0 vide
  obligatoire car BG4/BG5 partagent les tuiles). Panneaux : styles de `winframe/01.pal` (inchangés).
- [x] Interface, deuxième passe (v0.10) : `ui_menu.py` (menu X : cartes crème, médaillon d'icône, curseur corail ;
  couleurs du curseur dans `menu.c`), `ui_icons.py` (icônes du menu en couleurs, une palette d'objet chacune, cellules
  en JSON), `ui_bars.py` (barre d'état, barre du bas et boutons de liste communs), `ui_bag.py` (sac : rayures
  d'Émeraude, fiche crème, liste crème, sac vert ; le texte du haut est l'indice 15/14 de `08.pal`), `ui_party.py`
  (équipe : rayures kaki, emplacements arrondis, une palette par état ; fondu alpha retiré dans
  `party_list_system.c`). Raccourci R+Y : sac rempli et équipe de test (Arcko, Zigzaton, Chenipotte).
- [x] Choix du starter : message du sac fermé avant la liste, image du Pokémon, confirmation oui/non (`route_19.s`).
- [x] Raccourcis de dev (tenir R au lancement d'une nouvelle partie, plus) : L labo, L+Select rez-de-chaussée,
  Select chambre, Haut Route 101 (après la scène de Seko), Bas Rosyères devant le Centre Pokémon. Haut et Bas se
  tiennent après avoir appuyé sur A (sinon ils déplacent le curseur du menu). Le script 30 de l'arrivée ne se lance
  qu'à Bourg-en-Vol (ailleurs, le script 30 de la zone figeait le héros).
- [x] Escaliers de la maison : le warp d'un escalier a `unk4` = 2 (vers le bas) et sa case une pente, choisie par
  `room3d.py` (`stairs_plane`) selon la place de la case : la hauteur d'une pente dépend de sa position dans le chunk
  (`FieldChunkAccessor_GetTerrainCore`), la pente fixe 16/13 mettait le héros 270 unités trop haut dans la chambre.
- [ ] Non vérifié : sauts de rebords, aspect de jour, intérieurs de Rosyères (ceux de Floccesy en attendant).

- [x] v0.24 : PNJ d'Émeraude et intro.
  - PNJ : Bourg-en-Vol (gros monsieur « PC », garçon « Seko au labo », jumelle : herbe puis « tu as sauvé Seko »
    selon `EVENT_WORK_ROUTE_19_BIANCA_ALDER_STATE`), Route 101 (gamin « Pokémon fatigué »), Rosyères (vendeur de la
    Boutique `OBJ_CODE_HOENN_MART_EMPLOYEE` = 8706 dans `boundless_sprites.py`, couleurs dans `sprite_edits.py`,
    qui donne une Potion par `ItemGet_Global_CheckSpaceFlag` ; textes du garçon, de la fille). Cache PNJ de la Route
    101 limité à 26 codes (POKEFAN_M retiré). `sprite_edits.py` n'est pas idempotent pour `mom` : ne pas le relancer
    sans vérifier le diff de `mom/sprite.png`.
  - Nom d'objet invisible dans « Brice reçoit : ! » : `res/text/overrides/items.name_with_article.txt` était vide
    (banque FR vide) ; remplie avec les noms. À revérifier si le texte FR est régénéré.
  - Intro : choix du personnage avec Brice/Flora d'Émeraude agrandis (`intro_gender.py POKEEMERALD_DIR`, écrit les
    textures `int_swan_m/f` des modèles `intro/22` et `23`). Sans R, la partie commence dans le camion
    (`ZONE_ASPERTIA_CITY_4`, salle `room3d.py truck`, `interior.py` « truck ») qui secoue
    (`AspertiaCity4_Event_TruckRide`) ; en sortant à droite (déclencheur `LeaveTruck`), arrivée à Bourg-en-Vol et
    accueil de Maman. Camion dehors : `outdoor3d.py` (`truck()`, logo `outdoor_paint.truck_logo`).
    Deux Monaflèmit déménageurs dans la maison (Émeraude a des Monaflèmit, pas des Machopeur), cachés après Maman.
  - Pokédex : carte de Hoenn sur la page Zone (`hoenn_townmap.py POKEEMERALD_DIR`, d'après la carte d'Émeraude
    repeinte : relief, rivages, routes ; lieux dans `res/town_map/*.json`), zones de Zigzaton, Chenipotte et
    Medhyèna sur la Route 101 (`pokedex.json` « area », `habitats/route_19.json`). Bandeau de titre de la recherche
    en sarcelle (076.pal ligne 4 couleur 11, `ui_pokedex_detail.py`).

Astuce de script : `VMJumpIf CMP_STACK, X` saute quand la comparaison est **fausse** (voir le choix du starter).
Position du joueur en RAM : voir `PLAYER_X`/`PLAYER_Z` dans `emu_run.py` (elle vaut 0 quelques images quand le
bandeau du nom de lieu s'ouvre ; `goto` attend).

## Prochaine étape

Fait (v0.08) : labo, maison du joueur, extérieurs de Bourg-en-Vol, Route 101 et Rosyères recréés, sprites, choix du
starter, Zigzaton. Règles de Shaïn : voir la mémoire du projet (captures à chaque avancée avec la référence GBA à
côté, examiner chaque objet en gros plan, textures douces sans cassure, aucun asset de Noir 2).

À faire, dans l'ordre (après v0.15) :

0. Suite de l'UI selon les maquettes validées (`captures/maquettes_ui`) : combat (v0.18), résumé, liste du
   Pokédex et équipe du terrain (v0.20), pages de détail et recherche du Pokédex (v0.23), carte Hoenn de la page Zone
   et bandeau de la recherche (v0.24) faits ; restent la jauge PV commune (objet « PV » de Noir 2), les polices
   (majuscules accentuées, types qui rentrent), le cadre noir de l'écran du choix du personnage (encore celui de
   Noir 2), les grands sprites Brice/Flora redessinés en DS (v0.24 : Émeraude agrandie), la Poké Ball de Seko pour
   Nénupiot, Flora dans sa chambre. Les arbres au sud de la porte du Centre de Rosyères cachent le héros en
   perspective (à alléger). PNJ et intro faits en v0.24 (voir État actuel). Bug de l'effet d'herbe en barres blanches (signalé en v0.16) : plus reproduit en v0.20 sur la Route
   101 (effet vert normal, captures image par image) ; le gros atlas `o_atlas` a disparu du jeu `hoenn_out` (~100 Ko
   en 8 bits aujourd'hui), ce qui confirme la piste de la mémoire de textures. À revérifier si Shaïn le revoit.

1. Retours de Shaïn sur les extérieurs (captures `v0.08_exterieurs_v1.png`), puis finitions : ombres des arbres,
   intérieurs de Rosyères (aujourd'hui ceux de Floccesy). Maison de Flora faite (v0.12) : `room3d.py may_house_1f
   may_house_2f`, la maison du joueur construite en miroir (`mirror`, comme Émeraude) avec les couleurs de Flora
   (tapis rose, nappe jaune, couette lilas), dans les zones de la maison de Matis (`ASPERTIA_CITY_5`/`_6`) ; mère
   de Flora `OBJ_CODE_RIVAL_MOM` (Boundless 8644, haut bleu), Flora dans sa chambre encore à placer (scène de la
   rencontre).
2. Grand sprite de Seko pour l'intro : v0.09 a une première version (Émeraude agrandie et affinée) ; la redessiner
   avec plus de nuances DS, puis ceux de Brice/Flora.
3. **Suite de l'interface** (menu X, sac, équipe faits en v0.10) : résumé du Pokémon (`p_status`), Pokédex, combat,
   puis la forme du sac (poches de Noir 2 recolorées en vert, à redessiner d'après le sac d'Émeraude).
   Faits en première passe : résumé (`ui_summary.py`, gris teintés en bleus de mer), combat (`ui_battle.py`, Poké
   Ball blanche en bas). **Pokédex** : il se fige si le Pokédex régional (Unys) est vide, ce qui sera toujours le cas
   avec les Pokémon de Hoenn ; quand le script de Seko le donnera, appeler aussi `PokemonDex_SetNationalObtained` et
   `PokemonDex_SetMode(DEX_NATIONAL)` (comme le raccourci R+Y dans `event_map_change.c`).
   Fait en v0.13 : boîte de texte du combat (`ui_battle.py`, 357.pal) et fenêtres système du terrain (`ui_colors.py`,
   police 07.pal index 15) en sarcelle ; graphismes à texte des menus repris de la ROM FR
   (`french_graphics.py US_ROM FR_ROM`, à relancer si un outil réécrit un de ces membres).
4. Camion de déménagement et son intérieur ; puis Route 102, Pétalia, Route 103.

Fait en v0.14 (retours de Shaïn du 13/12 matin, « rendu GBA fade ») : `outdoor3d.py`/`outdoor_paint.py` refaits au
niveau DS. Sol : herbe en touffes (64 px pour 2 cases), chemins en terre posés par-dessus (`o_sand`, bords `o_trans`
transparents côté herbe avec une frange de brins). Arbres construits comme les forêts de Noir 2 (relevé dans
`overworld_2_map02_08` : `ki03ax` plans verticaux croisés 32x53, `ki03bx` anneau de feuillage à y 23, `ki03dx`
cime à y 46,3, `ki02c` ombre au sol) mais avec des textures recréées d'après Émeraude (feuilles en losange, souche
large) ; sol de forêt assombri (`o_shade`, translucide via `MATERIAL_ALPHA` de `kit3d.py`, opacité du matériau).
Bâtiments modélisés : `house_v2`, `lab_v2` (cheminée = socle carré + conduit rond, toit en tuiles plates, terrasse),
`service_v2`. Panneaux : plaque inclinée, textes d'Émeraude. Scène de Seko déplacée 4 cases au nord (rien ne doit
apparaître dans le champ : les PNJ d'une zone ne se chargent qu'en y entrant, les garder à 7 cases au moins de la
limite de zone). Écran du bas animé par la palette (`c_gear_no_c_gear.c`, `ui_subscreen.py`). Aperçu du starter en
fenêtre blanche (`script_command_pokemon_display.c`, palette 14/13). Reste à faire : interface de combat et carte
dresseur (sprite du joueur), reste de l'UI, portes qui s'ouvrent, PNJ d'Émeraude, intro (camion, Machopeur, Poké
Ball de Seko, choix du personnage).

Fait en v0.15 (retours de Shaïn du 13/12 midi) : personnages du terrain en billboards verticaux (type
`FACE_CAMERA_Y`, étirés de 1/cos de l'inclinaison dans `BillboardActorScene_Draw`) : ils ne basculent plus dans le
mur ou le meuble derrière eux, et les pièces gardent leur profondeur d'Émeraude (le recul des murs `push_back_walls`
est retiré). Portes : props de terrain animés du lot d'Aspertia, refaits par `tools/endless/doors.py` (door01 pour
les maisons, door_pc aplati pour le labo, le Centre et la Boutique) et placés par `outdoor3d.py` (`DOOR_PROP`,
`GLASS_PROP`, nœuds `bw2_prop_*` écrits par `kit3d.py`) ; la porte s'ouvre aussi pour Maman (`BMCreateHandleByGPosition`
dans `aspertia_city.s`). Centre Pokémon et Boutique refaits (`service_v3` : coins coupés, bandeau avec l'emblème,
toit à joints debout calme, haut plus clair, couronne du Centre). `emu_run.py` a `film` (image par image).
Reste : les PNJ scriptés ailleurs traversent encore les portes s'ils n'ont pas de commande d'ouverture.

Fait en v0.16 (retour de Shaïn : « les bâtiments ne sont pas assez larges ») : à la hauteur de Noir 2, les bâtiments
doivent occuper toute leur emprise d'Émeraude. Dans `outdoor3d.py`, les murs des maisons, du labo, du Centre et de la
Boutique vont jusqu'au bord des cases et `SPREAD` (2) unités au-delà, les avant-toits débordent de `EAVE` (11) ; les
collisions et les portes restent sur les cases d'Émeraude (un personnage qui longe un mur ne le traverse pas).
Comparaison : `captures/v016_batiments_gba_vs_ds.png`.

Fait en v0.17 (retour de Shaïn : « les arbres ont encore l'air pas fou ») : arbres refaits par
`tools/endless/tree_paint.py`, qui rend chaque arbre en 3D (houppier de onze touffes rondes, feuilles pointues en
cellules de Worley, lumière du nord-ouest, bandes de vert d'Émeraude, contour sélectif, tronc à racines) dans le
repère d'un panneau face à la caméra : la caméra du terrain ne tourne jamais, donc l'image est juste sous tous les
angles et ne coûte qu'un quad par arbre. Quatre variantes (`o_trees`, 256x64), un texel pour un pixel d'écran. Le pied
de l'arbre est à l'avant de ses 2x2 cases (comme Émeraude) et le houppier fait ~36 unités : un arbre ne couvre plus
que ses cases et une rangée derrière, ce qui dégage la devanture du Centre de Rosyères ; dans une forêt, chaque rangée
cache les troncs de la suivante. `outdoor3d.py trees()` les pose (léger décalage vers la caméra un arbre sur deux
pour que les houppiers ne se battent pas). Aperçu hors jeu : `python3 tools/endless/tree_paint.py OUT.png`.
Comparaison : `captures/v017_arbres.png`.

Fait en v0.18 : écran tactile du combat d'après les maquettes. `ui_battle_touch.py` ajoute l'écran oui/non (carte 375,
fenêtre 256,192 : deux boutons crème, Oui ligne 2, Non ligne 3, celles que l'appui fait clignoter), la boule d'attente
(BG 7, 381.png en 256 couleurs, carte 382 : Poké Ball corail et crème cerclée de mer, couleurs prises dans les lignes
fixes de 360.pal) et le curseur corail (421.pal) ; il réutilise les 115 caractères de 358.png que les cartes gardées de
Noir 2 ne lisent pas. `ui_screen.py` : outils pour redessiner un écran 2D entier en couleurs exactes de palette
(feuille de caractères neuve, cartes, `flat_panel`). `ui_battle_bag.py` : sac du combat (`b_bag`, quatre poches
crème à bord rose, bleu, corail, orange avec pastille et icône, emplacements, page Utiliser ; texte sombre
`PRINT_COLOR(1, 2, 0)` et fenêtres des poches déplacées dans `select_bag_bmp.c`, « OBJETS / DE COMBAT » sur deux
lignes). `ui_battle_party.py` : équipe du combat (`b_plist` : plaques crème à bord vert au combat ou sarcelle en
réserve, boutons redessinés là où étaient ceux de Noir 2, pages recolorées slate → crème, la boule devient la mer ;
la ligne 9 de 20.pal donne l'encre sombre aux textes). `trainer_card_sprite.py POKEEMERALD` : carte dresseur avec
Brice et Flora (images de face d'Émeraude, à redessiner façon DS), carte claire à bord marine, texte marine, fond
quadrillé clair. Test de combat sans savestate : nouvelle partie R+Bas+Y (Rosyères, équipe de test), descendre sur la
Route 101 et parler au sac de Seko (voir `/tmp/s/tobattle.txt` du fil : suite de commandes `emu_run.py`).
Capture : `captures/v018_combat_ui.png`.

Fait en v0.19 (retour de Shaïn sur la v0.17 : « ce ne sont pas les mêmes types d'arbres », Centre Pokémon pas
assez fidèle, logo bugué, « P.C » minuscule) : `tree_paint.py` rend maintenant l'arbre d'Émeraude et non un feuillu :
houppier en œuf (profil de révolution `profile`, lancer de rayons), couvert de feuilles en losange en rangées
décalées et cintrées (`leaf_cells`), chaque feuille d'un seul ton (pas de bruit) avec une facette claire en haut à
gauche et un V sombre en bas, dégradé vert-jaune en haut vers olive en bas (selon la hauteur à l'écran, comme la
GBA), tronc court gris. Le pied est au milieu des 2x2 cases, le panneau avancé de `LIFT` vers la caméra pour que le
bas du houppier ne passe pas sous le sol. Sol de forêt moins sombre (`o_shade` à 0,24). Centre Pokémon : emblème
dessiné comme celui d'Émeraude (`emblem` : disque pâle, anneau rouge coupé par une bande blanche, centre rouge),
grande enseigne « P.C » (`pc_sign`, 40x20 texels pour 28 unités, un texel par pixel d'écran), toit à rayures orange
(`stripe_roof_tile`). Le tracé de `emu_run.py goto`/`pos` lit une adresse périmée (0 0) : utiliser `hold`.
Comparaison : `captures/v019_arbres_centre.png`.

Fait en v0.20 (interface d'après les maquettes) : `ui_tiles.py` découpe des images en couleurs (dégradés, ombres,
mer) en tuiles 4 bits qui partagent N lignes de palette (k-means des tuiles, puis 15 couleurs par ligne) : chaque page
est dessinée entière avec `ui_kit` puis découpée. Résumé (`ui_summary.py`) : écran tactile = faits du Pokémon à
gauche (panneau crème à bord orange), plaque du nom, Pokémon sur son ombre et objet à droite (bord vert) ; écran du
haut = onglets INFOS / STATS / CAPAC. / RUBANS (BG 5, 67/77/78/71) et la page (mémo, stats et talent, détail d'une
attaque, rubans) ; pages opaques (fondu alpha retiré, gardé pour l'ombre du sprite 3D), encre sombre et étiquettes
brunes réglées dans `PokemonStatus_InitText` (ligne 14 de la police sur les deux écrans), cartes d'attaques crème
(`007.pal`, texte `004.pal`), objet un peu remonté (`pokemon_status_sub.c`). Liste du Pokédex (`ui_pokedex.py`) :
ressources propres, nouveaux membres 131 à 142 de `pokedex_gra` (un membre s'ajoute avec le numéro suivant), les
autres écrans du Pokédex gardent ceux de Noir 2 ; lignes en pilules dessinées en indices (ligne 1, curseur ligne 3 qui
clignote entre les lignes 12 et 13), en-tête en ligne 4 (ses fenêtres de texte copient ses tuiles), fond fixe (plus
de `PokedexCommon_ScrollBGs`), boutons de mode cachés sans liste d'habitats. Équipe du terrain (`ui_party.py`) :
mer du combat, cartes crème à bord sarcelle (états : rouge K.O., vert marqué, corail sélectionné), lueur du curseur
en corail (`PokemonList_UpdateGlow`, couleurs 2-4 des palettes 6-8), texte sombre (`00.pal`). Captures :
`captures/v019_resume.png`, `v019_pokedex.png`. Accès rapide en émulateur : nouvelle partie R+Bas+Y (Rosyères),
X, Pokémon, Arcko, Résumé ; Pokédex : X puis toucher (190, 42).

Fait en v0.21 (retour de Shaïn : ombres pas cohérentes avec la forme des arbres, feuillage qui va vers l'intérieur
alors qu'Émeraude l'ouvre vers l'extérieur) : dans `tree_paint.py leaf_cells`, les rangées de feuilles s'arquent plus
tôt (`bend` 0,022) et chaque feuille est tournée pour pointer à l'opposé d'un point un peu au-dessus du milieu du
houppier (vers le haut au sommet, vers l'extérieur sur les côtés, vers le bas au pied) ; les feuilles du bord ne
dépassent plus la silhouette de plus de deux texels. Ombre : `tree_paint.tree_shadow` dessine la silhouette du
houppier vue d'en haut (disque festonné par les feuilles, rayon du houppier), posée sous l'arbre avec un léger
décalage vers le sud-est (`SHADOW_SPAN`), au lieu de la tache bosselée commune. Comparaison :
`captures/v021_arbres.png`.

Fait en v0.22 (retour de Shaïn : « beaucoup d'artefacts, le sol clignote quand je me déplace ») : mesuré image par
image en marchant (images consécutives recalées, pixels qui changent puis reviennent). Trois causes :
1. **Densité des textures** : tout l'extérieur était peint à 2 texels par unité, Noir 2 en met 1 (16 par case). La DS
   n'a pas de mipmaps : à ~1,5 texel par pixel, les fins détails (brins d'herbe, joints, tuiles des toits) apparaissent
   et disparaissent quand la caméra bouge. `outdoor3d.py` peint toujours à 2 et réduit de moitié (`kit3d.halve` :
   moyenne de 2x2 texels pondérée par l'opacité) toutes les textures sauf les arbres et l'ombre unie ; UV inchangés.
   Le dessus des rebords lisait l'herbe à 4 texels par unité (corrigé). L'atlas des bâtiments (enseignes, emblèmes)
   reste à 2. Intérieurs : mesurés stables, pas touchés.
2. **Ombres translucides de même ID** : la DS ne mélange jamais un pixel translucide sur un autre de la même ID de
   polygone et trie les polygones translucides par leur hauteur à l'écran ; l'ombre de la forêt (`o_shade`) et celles
   des arbres (`o_tshadow`) se cachaient l'une l'autre dans un ordre qui changeait avec la caméra (sol de forêt qui
   clignote). Chaque couche a maintenant son ID (`kit3d.MATERIAL_POLYGON_ID`, écrit dans les `extras` du GLB et
   appliqué par `map_model_data.py`, bits 24-29 des attributs) : o_shade 60, o_tshadow 61, o_shadow 62. Opacités
   revues pour garder la même teinte (0,13 et 0,3). Toute nouvelle couche translucide au sol doit prendre sa propre ID.
3. **Arbres** : 1,39 texel par unité, un peu plus d'un texel par pixel au fond de l'écran, des marques de feuilles
   sautaient. `tree_paint.PANEL` passe de 46 à 53,3 (1,2 texel par unité, toujours agrandi) : même taille d'arbre.
Mesure (Rosyères, 30 images en marchant, seuil 40) : 1003 pixels qui clignotent par image en v0.21, ~750 en v0.22, et plus
rien sur le sol ; le reste est le léger fourmillement des feuilles, propre à l'échantillonnage de la DS. Comparaison :
`captures/v022_artefacts_avant_apres.png` (v0.21 à gauche). Outil : `python3 tools/endless/flicker.py PREFIX [OUT.png] [SEUIL]` sur un `film PREFIX 60 1 down` d'`emu_run.py`.

Fait en v0.23 (Pokédex, `tools/endless/ui_pokedex_detail.py`, à relancer après toute retouche) : pages de détail
dans le style de la liste. Fond de chaque page = la mer de la liste en une ligne de 15 couleurs (membres 143-146 de
`pokedex_gra`, `sBackgroundFiles` de `pokedex_detail_common.c`, immobile ; 145 = la mer avec un banc de sable où se
tient le Pokémon de la page Forme). Fiche d'infos (`026.png`, `041.nscr`, `032.nscr`, `009.pal`, partagée avec
l'enregistrement après une capture) : carte du Pokémon bleu pâle à bord rouge, panneau crème du nom, du type et de la
taille, boîte de l'empreinte (ligne 1, sa lueur va vers la ligne 2), panneau de la description à bord sarcelle, texte en
encre sombre. Attention : `PokedexInfo` ne charge que 128 tuiles de `026.png` (taille 0x1000) et les pastilles
capturé/vu sont copiées depuis des tuiles fixes des trois premières rangées ; les cadres sont donc calés sur les
tuiles. Barre de titre de chaque page (`014.png`, `004.pal` lignes 0-3) : pilule crème avec Poké Ball, corail (Infos),
vert (Zone), sarcelle (Cri), bleu (Forme). Pastilles et panneaux gris de Noir 2 (palettes 001 ligne 5, 002, 005, 006,
008) passés en crème par `creamify`, écran du cri opaque, textes en `PRINT_COLOR(1, 2, 0)`. Recherche : la grille
devient la mer calme (`097`/`098`, caractères `081`/`082`), boutons et listes crème (075, 076), lettres en encre sombre
(lignes 1-3 de 075, couleurs 14-15). Accès en émulateur : le Pokédex ouvert au toucher ignore la première touche,
appuyer trois fois sur A (60 images d'écart) pour ouvrir la fiche ; B puis START pour la recherche.

Tests en émulateur : `emu_run.py` ; la position du joueur (`PLAYER_X`) est fausse dans certaines pièces, se fier aux
captures. Un savestate ne survit pas à un nouveau build (même de données seules) : repartir de zéro avec le
raccourci R.

Convention de version de la ROM : `EndlessEmerald_vX.XX` (v0.01 = Rosyères, premier test de Shaïn ; v0.02 = correctif du
plantage dans la maison ; dernière : v0.23). Chaque ROM de test est déposée en `.zip` dans `/mnt/project-files/builds/` sous ce nom, avec
le numéro suivant.

## Démarrer une session (espace de travail vierge)

Shaïn envoie dans la conversation : la ROM Noir 2 US (`Pokemon - Black Version 2 (USA, Europe) (NDSi
Enhanced)`), la ROM Noir 2 FR et `mwccarm.zip`. Puis :

```sh
git clone https://github.com/Chenlook/endless-emerald && cd endless-emerald
mkdir -p orig && cp "<ROM US>.nds" orig/baserom_b2_us.nds   # SHA1 e51e6dfb8678a3d19dcd2a10691b96a569ca0abb
unzip -q mwccarm.zip -d tools/                             # decomp.aetias.com est bloqué dans le sandbox
python3 tools/endless/arm7_key.py                          # clé de la zone sécurisée (voir plus bas)
python3 configure.py
ninja build/pokeblack2_us.nds                              # ~5 min la première fois
```

Source des données de Hoenn (maps, hauteurs, PNJ, dialogues, dresseurs, rencontres), à cloner à côté, jamais
compilée ni copiée dans ce repo : `git clone --depth 1 https://github.com/pret/pokeemerald ../pokeemerald`. Plus tard,
pour les données des Pokémon et attaques des Gen 4 à 9 : `https://github.com/rh-hideout/pokeemerald-expansion`.

Dès qu'un overlay change, ARM9 main change (il contient leurs empreintes) et dsd doit rechiffrer la zone sécurisée :
lancer une fois `python3 tools/endless/arm7_key.py` (écrit `orig/arm7_key.bin`, la clé Blowfish prise dans les sources
de DeSmuME) puis `python3 configure.py`. Pour les tests en émulateur, refaire les savestates après chaque build qui
touche au code : un savestate d'un ancien build garde les anciennes empreintes en RAM et le jeu s'arrête au chargement
du prochain overlay (écran noir, PC dans `FS_StartOverlay`). `emu_run.py` a `keydown`/`keyup` (tenir R + A) et `peek`.

Le ninja complet (`ninja` seul) échoue volontairement : il vérifie que le jeu est identique à l'original, ce qui
n'est plus le cas. Toujours viser `build/pokeblack2_us.nds`. La ROM FR ne sert qu'à refaire la traduction.

## Économiser l'usage (abonnement Pro, limite hebdo)

- Une conversation = une étape. Changer de conversation dès qu'une étape est finie ou que la conversation devient
  longue (beaucoup de logs, d'essais ratés, de captures). Avant de changer : mettre à jour ce fichier, commit, push,
  et donner à Shaïn le premier message de la conversation suivante.
- Peu de captures d'écran : vérifier par les données quand c'est possible, regarder une image aux étapes visuelles.
- Ne pas afficher les logs complets : `tail`, `grep`.
- Avancer en continu sans demander de validation à chaque étape ; s'arrêter seulement en cas de blocage réel ou de
  choix que Shaïn doit faire.

## Français

Textes repris de la ROM FR, banque par banque (mêmes fichiers, même nombre de messages) :

```sh
python3 tools/text/text_data.py unpack FR_a_0_0_2 /tmp/fr/system   # a/0/0/2 de la ROM FR (ndspy pour l'extraire)
python3 tools/text/text_data.py unpack FR_a_0_0_3 /tmp/fr/script   # a/0/0/3
python3 tools/endless/fr_text.py /tmp/fr/system res/text/system
python3 tools/endless/fr_text.py /tmp/fr/script res/text/script
```

Chaque message garde son ID anglais. Les textes générés depuis les JSON (`\from{...}` : espèces, attaques, objets…)
viennent de `res/text/overrides/<source>.txt`, que `tools/text/text_sources.py` lit à la place quand il existe.
Restent en anglais : index alphabétiques du chat (`pms_words_initial_*`), `global_black_tower.txt`, textes dessinés
dans les images (logo titre, clavier de saisie du nom). Les nouveaux textes de Hoenn s'écrivent directement en
français.

## Upstream

L'historique du décomp n'est pas dans ce repo ; son commit d'origine est dans le message du premier commit. Pour
récupérer ses avancées : fetch `https://github.com/fuddlesworth/pokebw2` et appliquer le diff entre ce commit et le
nouveau.

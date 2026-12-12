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
- [ ] Non vérifié : entrer dans les maisons et le labo (portes vers les intérieurs de Pavonnay), sortie nord,
  collisions fines (herbe haute, arbres isolés), aspect de la ville de jour.
- [ ] Prototype : Route 101, sortie depuis Bourg-en-Vol, rencontres sauvages.

## Prochaine étape : Route 101

1. Sortie nord de Bourg-en-Vol : le chemin existe déjà dans la grille (colonnes 16-17), il mène au chunk
   `overworld_2_map01_21` (Route 19 de Noir 2). Y générer la Route 101 (`Route101/map.bin` de pokeemerald) avec le même
   principe que `littleroot.py`, ou réutiliser une route de Noir 2 en attendant.
2. Rencontres sauvages : `res/field/encounters/` (zone de la route) avec les Pokémon de `wild_encounters.json` d'Émeraude
   (Zigzaton, Medhyèna, Chenipotte…) ; vérifier qu'un combat se lance dans l'herbe haute (tile type herbe à poser
   dans le CSV de collision).
3. Portes : vérifier l'entrée des 3 bâtiments, puis décider quoi faire des intérieurs (ceux de Pavonnay en attendant).
4. Remplacer les scènes neutralisées par l'intro de Hoenn (camion, Maman, labo de Birch) quand le reste tient.
5. **Risque principal** : les tuiles d'herbe et les rencontres (types de tile du CSV) ; si ça bloque, présenter les
   options à Shaïn.

## Démarrer une session (espace de travail vierge)

Shaïn envoie dans la conversation : la ROM Noir 2 US (`Pokemon - Black Version 2 (USA, Europe) (NDSi
Enhanced)`), la ROM Noir 2 FR et `mwccarm.zip`. Puis :

```sh
git clone https://github.com/Chenlook/endless-emerald && cd endless-emerald
mkdir -p orig && cp "<ROM US>.nds" orig/baserom_b2_us.nds   # SHA1 e51e6dfb8678a3d19dcd2a10691b96a569ca0abb
unzip -q mwccarm.zip -d tools/                             # decomp.aetias.com est bloqué dans le sandbox
python3 configure.py
ninja build/pokeblack2_us.nds                              # ~5 min la première fois
```

Source des données de Hoenn (maps, hauteurs, PNJ, dialogues, dresseurs, rencontres), à cloner à côté, jamais
compilée ni copiée dans ce repo : `git clone --depth 1 https://github.com/pret/pokeemerald ../pokeemerald`. Plus tard,
pour les données des Pokémon et attaques des Gen 4 à 9 : `https://github.com/rh-hideout/pokeemerald-expansion`.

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

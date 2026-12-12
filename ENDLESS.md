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
- [x] Test automatique : émulateur headless + captures (`tools/endless/emu_shot.py`).
- [ ] Prototype : Bourg-en-Vol en 3D à la place de Pavonnay (ville de départ de Noir 2).
- [ ] Prototype : Route 101, sortie depuis Bourg-en-Vol, rencontres sauvages.

## Prochaine étape : prototype Bourg-en-Vol

1. Comprendre comment Pavonnay est faite : matrice de map (`res/field/matrices/`), blocs de 32×32 cases
   (`res/field/maps/models/<modèle>/` : `model.glb` + `terrain_*.csv`), set de textures, zone et header.
   Doc : `docs/data.md`, sections « Map model sources » et zones.
2. Lire Bourg-en-Vol (`LittlerootTown`) dans pokeemerald : layout, metatiles et leurs comportements, hauteurs.
   Source : `git clone --depth 1 https://github.com/pret/pokeemerald` (ou pokeemerald-expansion).
3. Générer le `.glb` (sol, falaises, eau, chemins avec les textures de Noir 2) et placer les objets 3D (empties
   `bw2_prop_NNNN_id_XXXXX`) ; nouveau modèle via `"written": true` / `"template"` (writer de Paper White 2).
4. Générer la collision (`terrain_0.csv`), injecter à la place de Pavonnay, compiler, vérifier par captures.
5. **Risque principal** : l'étape 3. Si l'injection bloque, s'arrêter et présenter les options à Shaïn.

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

# Endless Emerald: recreated assets and their GBA references

Written by `tools/endless/asset_catalog.py` (edit its ASSETS, not this file). Each asset: what it is in Emerald, how the remake builds it, and Emerald's picture of it with its metatiles (tileset, numbers), which `asset_catalog.py ... find LAYOUT` looks for in other maps.

| Asset | Category | Emerald | Remake | GBA | Metatiles |
| --- | --- | --- | --- | --- | --- |
| `box_stack_2` | decor/boxes | Two yellow cardboard boxes stacked, the top one taped (not a cabinet) | `Room.box_stack([11, 11])` | ![box_stack_2](gba/decor/boxes/box_stack_2.png) | Lab: 220 228 |
| `box_stack_3` | decor/boxes | Three yellow cardboard boxes stacked: two flat ones under a taped one (not a drawer cabinet) | `Room.box_stack([8, 8, 11])` | ![box_stack_3](gba/decor/boxes/box_stack_3.png) | Lab: 23a 242 |
| `door_mat_orange` | decor/floor | Orange door mat | `Room.mat(orange)` | ![door_mat_orange](gba/decor/floor/door_mat_orange.png) | BrendansMaysHouse: 202/203 |
| `exit_mat_red` | decor/floor | Red exit mat | `Room.mat, paint.mat` | ![exit_mat_red](gba/decor/floor/exit_mat_red.png) | Lab: 206/207 |
| `rug_blue` | decor/floor | Blue rug with a light border and corner studs | `Room.rug, paint.rug` | ![rug_blue](gba/decor/floor/rug_blue.png) | BrendansMaysHouse: 235/248/249/24a/22e/236 218/219/21a/21b/21c/21d 220/221/222/223/224/225 228/229/22a/22b/22c/22d |
| `game_console` | decor/objects | Purple game console and its controller (Emerald's GameCube); the remake has a Nintendo Switch 2 in its dock, at Shain's request | `Room.b.box(switch2)` | ![game_console](gba/decor/objects/game_console.png) | BrendansMaysHouse: 265 |
| `potted_plant` | decor/plants | Potted plant: broad green leaves in a red-brown pot | `Room.plant, paint.leaves + paint.pot` | ![potted_plant](gba/decor/plants/potted_plant.png) | Lab: 23c 244 |
| `picture_hoenn_map` | decor/wall | Framed picture (a map) on the wall | `Room.on_wall(picture)` | ![picture_hoenn_map](gba/decor/wall/picture_hoenn_map.png) | BrendansMaysHouse: 250 255 |
| `wall_chart` | decor/wall | Research charts pinned on the wall | `Room.on_wall(poster)` | ![wall_chart](gba/decor/wall/wall_chart.png) | Lab: 209/209 |
| `wall_clock` | decor/wall | Round blue wall clock | `Room.on_wall(clock)` | ![wall_clock](gba/decor/wall/wall_clock.png) | BrendansMaysHouse: 287 28f |
| `window` | decor/wall | Window with blue sky panes | `Room.on_wall(window)` | ![window](gba/decor/wall/window.png) | BrendansMaysHouse: 21e |
| `bed` | furniture/bedroom | Bed: white sheets, a pillow, an orange stripe across the duvet, a metal headboard of tubes | `Room.bed` | ![bed](gba/furniture/bedroom/bed.png) | BrendansMaysHouse: 27b/27c/27d 283/284/285 28b/28c/28d |
| `dish_cabinet` | furniture/kitchen | Wooden dish cabinet, yellow top, two glass doors with plates, drawers | `Room.b.box + paint.cupboard(glass)` | ![dish_cabinet](gba/furniture/kitchen/dish_cabinet.png) | BrendansMaysHouse: 233/234 23b/23c |
| `fridge` | furniture/kitchen | White two-door fridge | `Room.b.box + paint.fridge` | ![fridge](gba/furniture/kitchen/fridge.png) | BrendansMaysHouse: 230 238 |
| `kitchen_sink_counter` | furniture/kitchen | Kitchen counter: sink and tap, a plate, wooden cupboards below | `Room.b.box + paint.counter_top + paint.cupboard` | ![kitchen_sink_counter](gba/furniture/kitchen/kitchen_sink_counter.png) | BrendansMaysHouse: 231/232 239/23a |
| `sideboard_white` | furniture/living | Low white sideboard, gray doors | `Room.b.box + paint.cupboard` | ![sideboard_white](gba/furniture/living/sideboard_white.png) | BrendansMaysHouse: 240/241 |
| `tv` | furniture/living | Gray TV on a light blue stand | `Room.b.box + paint.tv_front` | ![tv](gba/furniture/living/tv.png) | BrendansMaysHouse: 242 002 |
| `document_rack` | furniture/office | Document rack: white wire frame on a red base holding a blue binder (not a chair) | `Room.rack, paint.binder_rack` | ![document_rack](gba/furniture/office/document_rack.png) | Lab: 29a |
| `dining_chair_green` | furniture/seats | Green padded wooden chair, seen from the side | `Room.chair_wood` | ![dining_chair_green](gba/furniture/seats/dining_chair_green.png) | BrendansMaysHouse: 219 |
| `office_chair_green` | furniture/seats | Green office chair seen from above, its back on one side | `Room.chair(fabric_green)` | ![office_chair_green](gba/furniture/seats/office_chair_green.png) | Lab: 241 |
| `stool_orange` | furniture/seats | Orange desk seat | `Room.chair(fabric_orange)` | ![stool_orange](gba/furniture/seats/stool_orange.png) | BrendansMaysHouse: 262 |
| `lab_bookcase_glass_low` | furniture/shelves | Low white bookcase: two glass-fronted shelves of books, gray drawers at the foot, a yellow box on its white top | `Room.b.box + paint.glass_shelf, Room.taped` | ![lab_bookcase_glass_low](gba/furniture/shelves/lab_bookcase_glass_low.png) | Lab: 224/225 22c/22d 234/235 |
| `lab_bookshelf_tall` | furniture/shelves | Tall white bookshelf full of books, against the back wall | `Room.shelf(h=42), paint.shelf` | ![lab_bookshelf_tall](gba/furniture/shelves/lab_bookshelf_tall.png) | Lab: 210/211 218/219 |
| `dining_table` | furniture/tables | Table with a pink checkered tablecloth | `Room.b.box(cloth)` | ![dining_table](gba/furniture/tables/dining_table.png) | BrendansMaysHouse: 21a/21b 222/223 |
| `home_pc_desk` | furniture/tables | Yellow hatched desk: white PC and printer | `Room.table + Room.monitor` | ![home_pc_desk](gba/furniture/tables/home_pc_desk.png) | BrendansMaysHouse: 252/254 25a/25b |
| `lab_table_computer` | furniture/tables | Yellow hatched table on brown legs, a beige tower and CRT monitor and keyboard on it | `Room.table + Room.tower + Room.monitor` | ![lab_table_computer](gba/furniture/tables/lab_table_computer.png) | Lab: 21a/21b 222/223 |
| `lab_table_long` | furniture/tables | Long yellow hatched table: a white CRT monitor at one end, a cup of coffee on a saucer | `Room.table + Room.monitor + Room.cup` | ![lab_table_long](gba/furniture/tables/lab_table_long.png) | Lab: 230 238 240 |
| `lab_table_research` | furniture/tables | Yellow hatched table on brown legs with papers and a red or blue book | `Room.table + Room.flat(paper, book_*)` | ![lab_table_research](gba/furniture/tables/lab_table_research.png) | Lab: 20b/20c 222/233 |
| `birch_machine` | machines | Birch's machine: octagonal gray metal base with vents, red glass dome | `Room.machine, paint.metal + paint.gloss` | ![birch_machine](gba/machines/birch_machine.png) | Lab: 214/215 21c/21d |
| `lab_server` | machines | Two white computer towers side by side | `Room.tower x2` | ![lab_server](gba/machines/lab_server.png) | Lab: 216 21e |
| `stairs_down` | structure | Staircase going down in a wall recess | `Room.stairs(up=False)` | ![stairs_down](gba/structure/stairs_down.png) | BrendansMaysHouse: 20c 214 |
| `stairs_up` | structure | Staircase going up in a wall recess, yellow wooden frame | `Room.stairs(up=True)` | ![stairs_up](gba/structure/stairs_up.png) | BrendansMaysHouse: 209 211 |
| `house_floor_wood` | surfaces/floors | Yellow wooden planks with nails | `paint.wood_floor` | ![house_floor_wood](gba/surfaces/floors/house_floor_wood.png) | BrendansMaysHouse: 201 |
| `lab_floor` | surfaces/floors | Light beige floor tiles in a grid | `paint.floor_tiles` | ![lab_floor](gba/surfaces/floors/lab_floor.png) | Lab: 202 |
| `house_wall` | surfaces/walls | Cream house wall | `paint.wall` | ![house_wall](gba/surfaces/walls/house_wall.png) | BrendansMaysHouse: 21e 226 |
| `lab_wall` | surfaces/walls | Lab back wall: cream, a gray-green band | `paint.wall` | ![lab_wall](gba/surfaces/walls/lab_wall.png) | Lab: 208 20a |

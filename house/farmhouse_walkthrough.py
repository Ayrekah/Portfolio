import bpy
import bmesh
from mathutils import Vector

# ==============================================================================
# HISTORIC FARMHOUSE - HOLLOWED WALKTHROUGH MODEL (Blender 4.2+)
# Scale: 1 Blender Unit = 1 Meter (Real-World Scale, Spatial.io Ready)
# Orientation: Front faces -Y | Right is +X | Up is +Z
# Ground Floor: Z = 0.0 | 2nd Floor: Z = 3.05 | Walkout Garage: Z = -2.6
# ==============================================================================

# 1. Clear existing meshes for a clean build
bpy.ops.object.select_all(action='DESELECT')
for obj in list(bpy.data.objects):
    if obj.type == 'MESH':
        bpy.data.objects.remove(obj, do_unlink=True)

# 2. Collections (Toggle roofs or 2nd floor off like a dollhouse while furnishing!)
def get_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col

col_ext_main  = get_collection("01_Exterior_Main_Brick")
col_ext_porch = get_collection("02_Exterior_Front_Porch")
col_ext_wing  = get_collection("03_Exterior_Red_Wing")
col_ext_back  = get_collection("04_Exterior_Back_Additions")
col_roofs     = get_collection("05_Roofs_Toggle_Off_To_View_Inside")
col_int_f1    = get_collection("06_Interior_1st_Floor")
col_int_f2    = get_collection("07_Interior_2nd_Floor")
col_stairs    = get_collection("08_Stairs_And_Fixtures")
col_yard      = get_collection("09_Yard_Terrain")

# 3. Materials
def make_mat(name, color, roughness=0.75, metallic=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if alpha < 1.0:
            bsdf.inputs["Alpha"].default_value = alpha
    return mat

mat_brick     = make_mat("Brick_Red",       (0.42, 0.16, 0.12), roughness=0.85)
mat_barn_red  = make_mat("Siding_BarnRed",  (0.35, 0.09, 0.08), roughness=0.75)
mat_white     = make_mat("Siding_White",    (0.88, 0.88, 0.85), roughness=0.65)
mat_trim      = make_mat("Trim_White",      (0.95, 0.95, 0.95), roughness=0.50)
mat_roof      = make_mat("Roof_Shingle",    (0.14, 0.14, 0.15), roughness=0.90)
mat_stone     = make_mat("Foundation_Stone",(0.48, 0.45, 0.40), roughness=0.90)
mat_glass     = make_mat("Window_Glass",    (0.55, 0.72, 0.82), roughness=0.08, alpha=0.28)
mat_wood      = make_mat("Deck_Wood",       (0.28, 0.19, 0.13), roughness=0.85)
mat_floor     = make_mat("Interior_Floor",  (0.45, 0.31, 0.20), roughness=0.65)
mat_drywall   = make_mat("Interior_Wall",   (0.90, 0.88, 0.84), roughness=0.85)
mat_tile      = make_mat("Bath_Tile",       (0.82, 0.85, 0.86), roughness=0.40)
mat_fixture   = make_mat("Porcelain_White", (0.96, 0.96, 0.96), roughness=0.25)
mat_grass     = make_mat("Yard_Grass",      (0.18, 0.30, 0.12), roughness=0.95)
mat_concrete  = make_mat("Driveway_Conc",   (0.55, 0.54, 0.52), roughness=0.85)
mat_metal     = make_mat("Metal_Dark",      (0.18, 0.18, 0.20), roughness=0.40, metallic=0.8)

# 4. Core Geometry Helpers
def create_mesh_obj(name, verts, faces, col, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm_verts = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([bm_verts[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj

def add_box(name, x0, x1, y0, y1, z0, z1, col, mat=None):
    if abs(x1 - x0) < 1e-4 or abs(y1 - y0) < 1e-4 or abs(z1 - z0) < 1e-4:
        return None
    verts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (3, 0, 4, 7),
    ]
    return create_mesh_obj(name, verts, faces, col, mat)

def add_wall_x(name, x0, x1, y_center, thick, z0, z1, openings, col, mat, add_glass=False):
    """
    Wall running along X from x0 to x1, centered at y_center.
    openings: list of (ox0, ox1, oz0, oz1, is_window)
    Builds clean manifold solid wall segments around all doors & windows (zero booleans!).
    """
    y0, y1 = y_center - thick/2.0, y_center + thick/2.0
    ops = sorted(openings, key=lambda o: o[0])
    cur_x = x0
    idx = 0
    for (ox0, ox1, oz0, oz1, is_win) in ops:
        if ox0 > cur_x + 0.005:
            add_box(f"{name}_seg{idx}", cur_x, ox0, y0, y1, z0, z1, col, mat)
            idx += 1
        # Sill below opening
        if oz0 > z0 + 0.005:
            add_box(f"{name}_sill{idx}", ox0, ox1, y0, y1, z0, oz0, col, mat)
        # Header above opening
        if oz1 < z1 - 0.005:
            add_box(f"{name}_head{idx}", ox0, ox1, y0, y1, oz1, z1, col, mat)
        # Optional glass pane for windows
        if is_win and add_glass:
            add_box(f"{name}_glass{idx}", ox0, ox1, y_center - 0.015, y_center + 0.015, oz0, oz1, col, mat_glass)
        cur_x = max(cur_x, ox1)
        idx += 1
    if x1 > cur_x + 0.005:
        add_box(f"{name}_end", cur_x, x1, y0, y1, z0, z1, col, mat)

def add_wall_y(name, x_center, y0, y1, thick, z0, z1, openings, col, mat, add_glass=False):
    """
    Wall running along Y from y0 to y1, centered at x_center.
    openings: list of (oy0, oy1, oz0, oz1, is_window)
    """
    x0, x1 = x_center - thick/2.0, x_center + thick/2.0
    ops = sorted(openings, key=lambda o: o[0])
    cur_y = y0
    idx = 0
    for (oy0, oy1, oz0, oz1, is_win) in ops:
        if oy0 > cur_y + 0.005:
            add_box(f"{name}_seg{idx}", x0, x1, cur_y, oy0, z0, z1, col, mat)
            idx += 1
        if oz0 > z0 + 0.005:
            add_box(f"{name}_sill{idx}", x0, x1, oy0, oy1, z0, oz0, col, mat)
        if oz1 < z1 - 0.005:
            add_box(f"{name}_head{idx}", x0, x1, oy0, oy1, oz1, z1, col, mat)
        if is_win and add_glass:
            add_box(f"{name}_glass{idx}", x_center - 0.015, x_center + 0.015, oy0, oy1, oz0, oz1, col, mat_glass)
        cur_y = max(cur_y, oy1)
        idx += 1
    if y1 > cur_y + 0.005:
        add_box(f"{name}_end", x0, x1, cur_y, y1, z0, z1, col, mat)

def add_gable_prism(name, x0, x1, y0, y1, z_base, z_peak, col, mat=None):
    ym = (y0 + y1) / 2.0
    verts = [
        (x0, y0, z_base), (x1, y0, z_base), (x1, y1, z_base), (x0, y1, z_base),
        (x0, ym, z_peak), (x1, ym, z_peak)
    ]
    faces = [(0,3,2,1), (0,1,5,4), (2,3,4,5), (0,4,3), (1,2,5)]
    return create_mesh_obj(name, verts, faces, col, mat)

def add_gable_roof(name, x0, x1, y0, y1, z_eave, z_peak, oh_x_l, oh_x_r, oh_y, thick, col, mat=None):
    ym = (y0 + y1) / 2.0
    slope = (z_peak - z_eave) / ((y1 - y0) / 2.0)
    rx0, rx1 = x0 - oh_x_l, x1 + oh_x_r
    ry0, ry1 = y0 - oh_y, y1 + oh_y
    rz_e = z_eave - slope * oh_y
    verts = [
        (rx0, ry0, rz_e), (rx1, ry0, rz_e), (rx0, ym, z_peak), (rx1, ym, z_peak), (rx0, ry1, rz_e), (rx1, ry1, rz_e),
        (rx0, ry0, rz_e+thick), (rx1, ry0, rz_e+thick), (rx0, ym, z_peak+thick), (rx1, ym, z_peak+thick), (rx0, ry1, rz_e+thick), (rx1, ry1, rz_e+thick),
    ]
    faces = [
        (6,7,9,8), (8,9,11,10), (0,2,3,1), (2,4,5,3),
        (0,1,7,6), (4,10,11,5), (0,6,8,2), (2,8,10,4), (1,3,9,7), (3,5,11,9),
    ]
    return create_mesh_obj(name, verts, faces, col, mat)

def add_shed_roof(name, x0, x1, y_high, y_low, z_high, z_low, oh_x_l, oh_x_r, oh_y_low, thick, col, mat=None):
    span = abs(y_low - y_high)
    slope = (z_high - z_low) / span
    direction = 1.0 if y_low > y_high else -1.0
    ry_low = y_low + direction * oh_y_low
    rz_low = z_low - slope * oh_y_low
    rx0, rx1 = x0 - oh_x_l, x1 + oh_x_r
    verts = [
        (rx0, y_high, z_high), (rx1, y_high, z_high), (rx1, ry_low, rz_low), (rx0, ry_low, rz_low),
        (rx0, y_high, z_high+thick), (rx1, y_high, z_high+thick), (rx1, ry_low, rz_low+thick), (rx0, ry_low, rz_low+thick),
    ]
    faces = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (2,3,7,6), (1,2,6,5), (3,0,4,7)]
    return create_mesh_obj(name, verts, faces, col, mat)

def add_hipped_roof_3side(name, x0, x1, y_wall, y_front, z_eave, z_peak, oh, thick, col, mat=None):
    rx0, rx1 = x0 - oh, x1 + oh
    ry_f = y_front - oh
    inset = min((rx1 - rx0) * 0.25, abs(y_wall - ry_f) * 0.6)
    verts = [
        (rx0, ry_f, z_eave), (rx1, ry_f, z_eave), (rx1, y_wall, z_eave), (rx0, y_wall, z_eave),
        (rx0 + inset, y_wall, z_peak), (rx1 - inset, y_wall, z_peak),
        (rx0, ry_f, z_eave+thick), (rx1, ry_f, z_eave+thick), (rx1, y_wall, z_eave+thick), (rx0, y_wall, z_eave+thick),
        (rx0 + inset, y_wall, z_peak+thick), (rx1 - inset, y_wall, z_peak+thick),
    ]
    faces = [
        (6,7,11,10), (6,10,9), (7,8,11), (0,1,7,6), (0,6,9,3), (1,2,8,7), (2,3,9,10,11,8), (0,3,2,1)
    ]
    return create_mesh_obj(name, verts, faces, col, mat)

# ==============================================================================
# 01. MAIN BRICK HOUSE EXTERIOR WALLS (HOLLOWED! X: 0->10.5, Y: 0->6.8, Z: 0->5.8)
# ==============================================================================
T_EXT = 0.28 # Brick wall thickness

# Foundation & 1st Floor Slab
add_box("Main_Foundation", 0.0, 10.5, 0.0, 6.8, -0.6, -0.05, col_ext_main, mat_stone)
add_box("Main_Floor_1",    0.1, 10.4, 0.1, 6.7, -0.05, 0.0,  col_int_f1,   mat_floor)

# Front Brick Wall (Y = 0.0) - Floor 1 (door from porch + 2 flanking windows) & Floor 2 (5 windows)
add_wall_x("Main_Wall_Front_F1", 0.0, 10.5, 0.0, T_EXT, 0.0, 2.95, [
    (0.75, 1.75, 0.70, 2.20, True),   # Left window (Piano Room)
    (4.75, 5.75, 0.00, 2.15, False),  # Front Doorway from Porch into Central Hall
    (8.75, 9.75, 0.70, 2.20, True),   # Right window (Dining Area)
], col_ext_main, mat_brick, add_glass=True)

add_wall_x("Main_Wall_Front_F2", 0.0, 10.5, 0.0, T_EXT, 2.95, 5.80, [
    (0.75, 1.75, 3.65, 5.15, True),
    (2.75, 3.75, 3.65, 5.15, True),
    (4.75, 5.75, 3.65, 5.15, True),
    (6.75, 7.75, 3.65, 5.15, True),
    (8.75, 9.75, 3.65, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

# Back Brick Wall (Y = 6.8) - Floor 1 (Bedroom win + Kitchen doorway to Laundry/Bath) & Floor 2
add_wall_x("Main_Wall_Back_F1", 0.0, 10.5, 6.8, T_EXT, 0.0, 2.95, [
    (1.50, 2.50, 0.70, 2.20, True),   # 1st Fl Bedroom back window
    (7.30, 8.30, 0.00, 2.15, False),  # Doorway from Kitchen into Back White Addition (Laundry/Bath)
], col_ext_main, mat_brick, add_glass=True)

add_wall_x("Main_Wall_Back_F2", 0.0, 10.5, 6.8, T_EXT, 2.95, 5.80, [
    (1.50, 2.50, 3.65, 5.15, True),
    (7.10, 8.10, 3.80, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

# Left Brick Wall (X = 0.0)
add_wall_y("Main_Wall_Left_F1", 0.0, 0.0, 6.8, T_EXT, 0.0, 2.95, [
    (1.30, 2.30, 0.70, 2.20, True),   # Piano Room side window
    (4.50, 5.50, 0.70, 2.20, True),   # 1st Fl Bedroom side window
], col_ext_main, mat_brick, add_glass=True)

add_wall_y("Main_Wall_Left_F2", 0.0, 0.0, 6.8, T_EXT, 2.95, 5.80, [
    (1.30, 2.30, 3.65, 5.15, True),
    (4.50, 5.50, 3.65, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

# Right Brick Wall (X = 10.5) - Connects Main House to Red Family Room!
# Includes original side entrance doorway + 2 former window pass-through openings on either side
add_wall_y("Main_Wall_Right_F1", 10.5, 0.0, 6.8, T_EXT, 0.0, 2.95, [
    (1.10, 2.10, 0.90, 2.10, False),  # Former window pass-through (Dining <-> Family Room)
    (2.90, 3.90, 0.00, 2.15, False),  # Original Side Entrance Doorway (Main House <-> Family Room)
    (4.70, 5.70, 0.90, 2.10, False),  # Former window pass-through (Kitchen <-> Family Room)
], col_ext_main, mat_brick, add_glass=False)

add_wall_y("Main_Wall_Right_F2", 10.5, 0.0, 6.8, T_EXT, 2.95, 5.80, [
    (1.40, 2.40, 3.75, 5.15, True),
    (4.50, 5.50, 3.75, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

# Exterior Brick Chimney
add_box("Main_Chimney", 3.9, 4.7, 6.9, 7.6, -0.6, 8.6, col_ext_main, mat_brick)

# Main Roof & Gables (in Roofs collection)
add_gable_prism("Main_Gable_Ends", 0.0, 10.5, 0.0, 6.8, 5.8, 8.0, col_roofs, mat_white)
add_gable_roof("Main_Roof", 0.0, 10.5, 0.0, 6.8, 5.8, 8.0,
               oh_x_l=0.35, oh_x_r=0.35, oh_y=0.40, thick=0.18, col=col_roofs, mat=mat_roof)

# ==============================================================================
# 02. FRONT PORCH (HOLLOWED! X: 2.25 -> 8.25, Y: -2.3 -> 0.0)
# ==============================================================================
add_box("Porch_Base",  2.25, 8.25, -2.3, 0.0, -0.5, 0.0, col_ext_porch, mat_concrete)
add_box("Porch_Step1", 4.3, 6.2, -2.9, -2.3, -0.5, -0.25, col_ext_porch, mat_concrete)
add_box("Porch_Step2", 4.3, 6.2, -2.6, -2.3, -0.25, 0.0,  col_ext_porch, mat_concrete)

add_wall_x("Porch_Wall_Front", 2.25, 8.25, -2.3, 0.16, 0.0, 2.85, [
    (3.05, 4.05, 1.00, 2.05, True),
    (4.75, 5.75, 0.00, 2.15, False), # Open front porch entry for walking in!
    (6.45, 7.45, 1.00, 2.05, True),
], col_ext_porch, mat_white, add_glass=True)
add_wall_y("Porch_Wall_Left",  2.25, -2.3, 0.0, 0.16, 0.0, 2.85, [( -1.65, -0.65, 1.00, 2.05, True)], col_ext_porch, mat_white, add_glass=True)
add_wall_y("Porch_Wall_Right", 8.25, -2.3, 0.0, 0.16, 0.0, 2.85, [( -1.65, -0.65, 1.00, 2.05, True)], col_ext_porch, mat_white, add_glass=True)
add_hipped_roof_3side("Porch_Roof", 2.25, 8.25, 0.0, -2.3, 2.85, 3.45, oh=0.22, thick=0.14, col=col_roofs, mat=mat_roof)

# ==============================================================================
# 03. RED FAMILY ROOM WING (HOLLOWED! X: 10.5 -> 18.3, Y: 0.3 -> 6.8)
# ==============================================================================
# Lower Walkout Garage Shell
add_box("Wing_Lower_Garage", 10.5, 18.3, 0.3, 6.8, -2.6, -0.05, col_ext_wing, mat_barn_red)
add_box("Garage_Door_Frame", 14.8, 17.6, 0.24, 0.30, -2.6, -0.35, col_ext_wing, mat_trim)
add_box("Garage_Man_Door",   13.7, 14.6, 0.24, 0.30, -2.6, -0.55, col_ext_wing, mat_trim)

# Family Room Floor (same level Z = 0.0 as Main House)
add_box("Wing_Floor", 10.5, 18.3, 0.3, 6.8, -0.05, 0.0, col_int_f1, mat_floor)

# Family Room Walls (one long open room)
add_wall_x("Wing_Wall_Front", 10.5, 18.3, 0.3, 0.20, 0.0, 2.95, [
    (15.2, 17.2, 0.80, 2.40, True),  # Front Bay Window Opening
], col_ext_wing, mat_barn_red, add_glass=True)

add_wall_x("Wing_Wall_Back", 10.5, 18.3, 6.8, 0.20, 0.0, 2.95, [
    (13.5, 14.5, 0.00, 2.15, False), # Doorway to Back Screened Porch
], col_ext_wing, mat_barn_red, add_glass=False)

add_wall_y("Wing_Wall_Right", 18.3, 0.3, 6.8, 0.20, 0.0, 2.95, [
    (1.85, 2.95, 0.95, 2.30, True),  # Right Side Window
], col_ext_wing, mat_barn_red, add_glass=True)

# Wing Roof & Gable
add_gable_prism("Wing_Gable", 10.5, 18.3, 0.3, 6.8, 2.95, 4.55, col_roofs, mat_barn_red)
add_gable_roof("Wing_Roof", 10.5, 18.3, 0.3, 6.8, 2.95, 4.55,
               oh_x_l=0.0, oh_x_r=0.35, oh_y=0.35, thick=0.16, col=col_roofs, mat=mat_roof)

# ==============================================================================
# 04. BACK ADDITIONS (HOLLOWED! White Laundry/Bath + Screened Porch + Deck)
# ==============================================================================
# White Back Addition (X: 4.7 -> 10.5, Y: 6.8 -> 10.2)
add_box("Back_White_Base",  4.7, 10.5, 6.8, 10.2, -0.5, -0.05, col_ext_back, mat_stone)
add_box("Back_White_Floor", 4.7, 10.5, 6.8, 10.2, -0.05, 0.0,  col_int_f1,   mat_tile)

add_wall_x("Back_White_Wall_Back", 4.7, 10.5, 10.2, 0.18, 0.0, 2.85, [
    (5.05, 5.95, 0.90, 2.20, True),
    (6.45, 7.35, 0.90, 2.20, True),
    (7.85, 8.75, 0.90, 2.20, True),
    (9.25, 10.15, 0.90, 2.20, True),
], col_ext_back, mat_white, add_glass=True)

add_wall_y("Back_White_Wall_Left", 4.7, 6.8, 10.2, 0.18, 0.0, 2.85, [
    (7.45, 8.30, 0.90, 2.15, True),
    (8.60, 9.45, 0.90, 2.15, True),
], col_ext_back, mat_white, add_glass=True)

# Partition wall inside White Addition: Laundry (Right/Kitchen side) & Back Bath (Left)
add_wall_y("Int_Back_LaundryBath_Wall", 7.1, 6.8, 10.2, 0.14, 0.0, 2.85, [
    (7.4, 8.3, 0.0, 2.10, False), # Doorway between Laundry and Back Bathroom
], col_int_f1, mat_drywall)

add_shed_roof("Back_White_Roof", 4.7, 10.5, y_high=6.8, y_low=10.2, z_high=3.65, z_low=2.85,
              oh_x_l=0.25, oh_x_r=0.0, oh_y_low=0.30, thick=0.15, col=col_roofs, mat=mat_roof)

# Back Screened Porch (X: 10.5 -> 18.3, Y: 6.8 -> 10.2)
add_box("Back_Porch_Base",  10.5, 18.3, 6.8, 10.2, -0.8, -0.05, col_ext_back, mat_barn_red)
add_box("Back_Porch_Floor", 10.5, 18.3, 6.8, 10.2, -0.05, 0.0,  col_int_f1,   mat_wood)

add_wall_y("Back_Porch_Wall_Left", 10.5, 6.8, 10.2, 0.16, 0.0, 2.65, [], col_ext_back, mat_white)
add_wall_y("Back_Porch_Wall_Right", 18.3, 6.8, 10.2, 0.16, 0.0, 2.65, [
    (7.3, 9.7, 0.95, 2.15, True),
], col_ext_back, mat_barn_red, add_glass=True)
add_wall_x("Back_Porch_Wall_Back", 10.5, 18.3, 10.2, 0.16, 0.0, 2.65, [
    (11.0, 12.2, 0.20, 2.25, True),
    (12.4, 13.6, 0.20, 2.25, True),
    (13.8, 14.8, 0.00, 2.25, False), # Open doorway out to Raised Wood Deck
    (15.0, 16.2, 0.20, 2.25, True),
    (16.4, 17.6, 0.20, 2.25, True),
], col_ext_back, mat_barn_red, add_glass=True)

add_shed_roof("Back_Porch_Roof", 10.5, 18.3, y_high=6.8, y_low=10.2, z_high=3.10, z_low=2.65,
              oh_x_l=0.0, oh_x_r=0.25, oh_y_low=0.30, thick=0.14, col=col_roofs, mat=mat_roof)

# Raised Wooden Deck
add_box("Back_Deck_Platform", 10.5, 17.6, 10.2, 12.3, -0.20, 0.0, col_ext_back, mat_wood)
add_box("Back_Deck_Rail_Top", 10.5, 17.6, 12.18, 12.30, 0.85, 0.95, col_ext_back, mat_wood)
add_box("Back_Deck_Step1", 17.6, 18.3, 10.3, 11.5, -0.50, -0.25, col_ext_back, mat_wood)
add_box("Back_Deck_Step2", 17.6, 18.3, 10.3, 11.5, -0.80, -0.50, col_ext_back, mat_wood)

# ==============================================================================
# 06. INTERIOR 1ST FLOOR PARTITIONS (Main Brick House)
# ==============================================================================
T_INT = 0.14

# Central Hallway Left Wall (X = 4.3) - Door to Piano Room near front (next to stairs!)
add_wall_y("Int_F1_Hall_Left", 4.3, 0.0, 6.8, T_INT, 0.0, 2.85, [
    (0.35, 1.25, 0.0, 2.10, False),  # Doorway into Piano Room (stairs start right beside this!)
], col_int_f1, mat_drywall)

# Central Hallway Right Wall (X = 6.2) - Doorway into Dining Area
add_wall_y("Int_F1_Hall_Right", 6.2, 0.0, 6.8, T_INT, 0.0, 2.85, [
    (0.80, 2.00, 0.0, 2.15, False),  # Wide opening into Dining Area
], col_int_f1, mat_drywall)

# Wall between Piano Room (front-left) and 1st Floor Bedroom (back-left) at Y = 3.4
add_wall_x("Int_F1_Piano_Bedroom_Wall", 0.0, 4.3, 3.4, T_INT, 0.0, 2.85, [
    (3.10, 4.00, 0.0, 2.10, False),  # Doorway from Piano Room into 1st Floor Bedroom
], col_int_f1, mat_drywall)

# Small Hall Bathroom Wall (at back of Central Hall, Y = 4.9, X: 4.3 -> 6.2)
add_wall_x("Int_F1_HallBath_Wall", 4.3, 6.2, 4.9, T_INT, 0.0, 2.85, [
    (5.25, 6.05, 0.0, 2.10, False),  # Doorway into small Hall Bathroom
], col_int_f1, mat_drywall)

# Hall Bathroom Placeholder Fixtures (Tub, Vanity, Toilet)
add_box("Fixture_HallBath_Tub",    4.45, 5.20, 5.10, 6.60, 0.0, 0.55, col_stairs, mat_fixture)
add_box("Fixture_HallBath_Vanity", 5.55, 6.10, 5.75, 6.55, 0.0, 0.85, col_stairs, mat_wood)
add_box("Fixture_HallBath_Toilet", 5.45, 5.90, 5.10, 5.55, 0.0, 0.45, col_stairs, mat_fixture)

# ==============================================================================
# 08. STAIRCASE & BASEMENT DOOR (Central Hall, X: 4.38 -> 5.22, Y: 1.3 -> 4.6)
# ==============================================================================
num_steps = 15
stair_y0, stair_y1 = 1.30, 4.60
stair_z0, stair_z1 = 0.00, 3.05
step_dy = (stair_y1 - stair_y0) / num_steps
step_dz = (stair_z1 - stair_z0) / num_steps

for i in range(num_steps):
    sy0 = stair_y0 + i * step_dy
    sy1 = sy0 + step_dy + 0.02
    sz1 = stair_z0 + (i + 1) * step_dz
    # Solid step from step bottom (or floor for lower steps, open underneath for basement door on upper steps)
    sz0 = max(0.0, sz1 - 0.28) if i >= 8 else 0.0
    add_box(f"Stair_Step_{i+1:02d}", 4.38, 5.22, sy0, sy1, sz0, sz1, col_stairs, mat_floor)

# Under-stairs Basement Door Frame (facing right into the hallway at X = 5.22, Y: 3.6 -> 4.4)
add_box("Basement_Door_Panel", 5.18, 5.24, 3.60, 4.40, 0.0, 1.90, col_stairs, mat_wood)

# ==============================================================================
# 07. INTERIOR 2ND FLOOR SLAB & 4 BEDROOMS (Z: 3.05 -> 5.80)
# ==============================================================================
# 2nd Floor Slab split around the Stairwell Cutout (Cutout: X 4.35->5.25, Y 1.25->4.65)
add_box("F2_Slab_Left",        0.1,  4.35, 0.1,  6.7,  2.85, 3.05, col_int_f2, mat_floor)
add_box("F2_Slab_Right",       5.25, 10.4, 0.1,  6.7,  2.85, 3.05, col_int_f2, mat_floor)
add_box("F2_Slab_Hall_Front",  4.35, 5.25, 0.1,  1.25, 2.85, 3.05, col_int_f2, mat_floor)
add_box("F2_Slab_Hall_Back",   4.35, 5.25, 4.65, 6.7,  2.85, 3.05, col_int_f2, mat_floor)

# Stairwell Safety Railing on 2nd Floor
add_box("F2_Stair_Rail_Side",  5.23, 5.30, 1.25, 4.65, 3.05, 3.95, col_stairs, mat_wood)
add_box("F2_Stair_Rail_Front", 4.35, 5.30, 1.20, 1.27, 3.05, 3.95, col_stairs, mat_wood)

# 2nd Floor Central Hallway Walls (X = 4.3 and X = 6.2) -> 4 Corner Bedrooms!
# Back-Right (top of stairs right), Back-Left (short hall left), Front-Right, Front-Left
add_wall_y("Int_F2_Hall_Left", 4.3, 0.0, 6.8, T_INT, 3.05, 5.80, [
    (0.45, 1.35, 3.05, 5.15, False), # Front-Left Bedroom door (end of hall, left)
    (5.10, 6.00, 3.05, 5.15, False), # Back-Left Bedroom door (short hall from top of stairs)
], col_int_f2, mat_drywall)

add_wall_y("Int_F2_Hall_Right", 6.2, 0.0, 6.8, T_INT, 3.05, 5.80, [
    (0.45, 1.35, 3.05, 5.15, False), # Front-Right Bedroom door (end of hall, right)
    (5.10, 6.00, 3.05, 5.15, False), # Back-Right Bedroom door (right at top of stairs!)
], col_int_f2, mat_drywall)

# Dividing walls between Front & Back Bedrooms on Left and Right (Y = 3.4)
add_wall_x("Int_F2_Left_Divider",  0.0, 4.3,  3.4, T_INT, 3.05, 5.80, [], col_int_f2, mat_drywall)
add_wall_x("Int_F2_Right_Divider", 6.2, 10.5, 3.4, T_INT, 3.05, 5.80, [], col_int_f2, mat_drywall)

# ==============================================================================
# 09. YARD TERRAIN
# ==============================================================================
add_box("Yard_Upper_Lawn",     -4.0, 12.8, -8.0, 15.0, -0.70, -0.45, col_yard, mat_grass)
add_box("Yard_Lower_Driveway", 12.8, 22.0, -8.0, 15.0, -2.75, -2.60, col_yard, mat_concrete)
add_box("Yard_Retaining_Wall", 12.5, 12.9, -6.0,  0.3, -2.60, -0.45, col_yard, mat_stone)

print("Hollowed Farmhouse Walkthrough Model created successfully!")

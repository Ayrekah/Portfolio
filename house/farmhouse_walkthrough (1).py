import bpy
import bmesh
from mathutils import Vector

# ==============================================================================
# HISTORIC FARMHOUSE - HOLLOWED WALKTHROUGH MODEL v2 (Blender 4.2+)
# Scale: 1 Blender Unit = 1 Meter (Real-World Scale)
# Orientation: Front faces -Y | Right is +X | Up is +Z
# Ground Floor: Z = 0.0 | 2nd Floor: Z = 3.05 | Walkout Garage: Z = -2.6
# ==============================================================================

# 1. Clear existing meshes for a clean build
bpy.ops.object.select_all(action='DESELECT')
for obj in list(bpy.data.objects):
    if obj.type == 'MESH':
        bpy.data.objects.remove(obj, do_unlink=True)

# 2. Collections (Toggle roofs or 2nd floor off like a dollhouse while inspecting!)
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

mat_brick        = make_mat("Brick_Red",         (0.42, 0.16, 0.12), roughness=0.85)
mat_barn_red     = make_mat("Siding_BarnRed",    (0.35, 0.09, 0.08), roughness=0.75)
mat_white        = make_mat("Siding_White",      (0.88, 0.88, 0.85), roughness=0.65)
mat_trim         = make_mat("Trim_White",        (0.95, 0.95, 0.95), roughness=0.50)
mat_roof         = make_mat("Roof_Shingle",      (0.14, 0.14, 0.15), roughness=0.90)
mat_stone        = make_mat("Foundation_Stone",  (0.48, 0.45, 0.40), roughness=0.90)
mat_hearth       = make_mat("Hearth_Stone",      (0.58, 0.56, 0.53), roughness=0.85)
mat_glass        = make_mat("Window_Glass",      (0.55, 0.72, 0.82), roughness=0.08, alpha=0.25)
mat_wood         = make_mat("Deck_Wood",         (0.28, 0.19, 0.13), roughness=0.85)
mat_floor        = make_mat("Interior_Floor",    (0.45, 0.31, 0.20), roughness=0.65)
mat_carpet_brown = make_mat("Carpet_Brown",      (0.46, 0.38, 0.29), roughness=0.95)
mat_barnwood_gry = make_mat("Panel_Barnwood_Gry",(0.44, 0.43, 0.40), roughness=0.85)
mat_wood_dark    = make_mat("Panel_Wood_Dark",   (0.18, 0.12, 0.08), roughness=0.80)
mat_beam_dark    = make_mat("Beam_Wood_Dark",    (0.13, 0.08, 0.05), roughness=0.82)
mat_shelf_wood   = make_mat("Shelf_Wood_Warm",   (0.32, 0.19, 0.11), roughness=0.65)
mat_ceiling_wht  = make_mat("Ceiling_White",     (0.93, 0.93, 0.91), roughness=0.85)
mat_drywall      = make_mat("Interior_Wall",     (0.90, 0.88, 0.84), roughness=0.85)
mat_tile         = make_mat("Bath_Tile",         (0.82, 0.85, 0.86), roughness=0.40)
mat_fixture      = make_mat("Porcelain_White",   (0.96, 0.96, 0.96), roughness=0.25)
mat_grass        = make_mat("Yard_Grass",        (0.18, 0.30, 0.12), roughness=0.95)
mat_concrete     = make_mat("Driveway_Conc",     (0.55, 0.54, 0.52), roughness=0.85)
mat_stove        = make_mat("Stove_CastIron",    (0.08, 0.08, 0.09), roughness=0.55, metallic=0.65)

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

def add_slanted_beam(name, x0, x1, y_start, z_start, y_end, z_end, thick_z, col, mat):
    """Creates a clean rectangular rafter/brace running from (y_start, z_start) to (y_end, z_end)."""
    verts = [
        (x0, y_start, z_start),           (x1, y_start, z_start),
        (x1, y_end,   z_end),             (x0, y_end,   z_end),
        (x0, y_start, z_start + thick_z), (x1, y_start, z_start + thick_z),
        (x1, y_end,   z_end   + thick_z), (x0, y_end,   z_end   + thick_z),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (3, 0, 4, 7),
    ]
    return create_mesh_obj(name, verts, faces, col, mat)

def add_wall_x(name, x0, x1, y_center, thick, z0, z1, openings, col, mat, add_glass=False):
    y0, y1 = y_center - thick/2.0, y_center + thick/2.0
    ops = sorted(openings, key=lambda o: o[0])
    cur_x = x0
    idx = 0
    for (ox0, ox1, oz0, oz1, is_win) in ops:
        if ox0 > cur_x + 0.005:
            add_box(f"{name}_seg{idx}", cur_x, ox0, y0, y1, z0, z1, col, mat)
            idx += 1
        if oz0 > z0 + 0.005:
            add_box(f"{name}_sill{idx}", ox0, ox1, y0, y1, z0, oz0, col, mat)
        if oz1 < z1 - 0.005:
            add_box(f"{name}_head{idx}", ox0, ox1, y0, y1, oz1, z1, col, mat)
        if is_win and add_glass:
            add_box(f"{name}_glass{idx}", ox0, ox1, y_center - 0.015, y_center + 0.015, oz0, oz1, col, mat_glass)
        cur_x = max(cur_x, ox1)
        idx += 1
    if x1 > cur_x + 0.005:
        add_box(f"{name}_end", cur_x, x1, y0, y1, z0, z1, col, mat)

def add_wall_y(name, x_center, y0, y1, thick, z0, z1, openings, col, mat, add_glass=False):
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
T_EXT = 0.28

add_box("Main_Foundation", 0.0, 10.5, 0.0, 6.8, -0.6, -0.05, col_ext_main, mat_stone)
add_box("Main_Floor_1",    0.1, 10.4, 0.1, 6.7, -0.05, 0.0,  col_int_f1,   mat_floor)

add_wall_x("Main_Wall_Front_F1", 0.0, 10.5, 0.0, T_EXT, 0.0, 2.95, [
    (0.75, 1.75, 0.70, 2.20, True),
    (4.75, 5.75, 0.00, 2.15, False),
    (8.75, 9.75, 0.70, 2.20, True),
], col_ext_main, mat_brick, add_glass=True)

add_wall_x("Main_Wall_Front_F2", 0.0, 10.5, 0.0, T_EXT, 2.95, 5.80, [
    (0.75, 1.75, 3.65, 5.15, True),
    (2.75, 3.75, 3.65, 5.15, True),
    (4.75, 5.75, 3.65, 5.15, True),
    (6.75, 7.75, 3.65, 5.15, True),
    (8.75, 9.75, 3.65, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

add_wall_x("Main_Wall_Back_F1", 0.0, 10.5, 6.8, T_EXT, 0.0, 2.95, [
    (1.50, 2.50, 0.70, 2.20, True),
    (7.30, 8.30, 0.00, 2.15, False),
], col_ext_main, mat_brick, add_glass=True)

add_wall_x("Main_Wall_Back_F2", 0.0, 10.5, 6.8, T_EXT, 2.95, 5.80, [
    (1.50, 2.50, 3.65, 5.15, True),
    (7.10, 8.10, 3.80, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

add_wall_y("Main_Wall_Left_F1", 0.0, 0.0, 6.8, T_EXT, 0.0, 2.95, [
    (1.30, 2.30, 0.70, 2.20, True),
    (4.50, 5.50, 0.70, 2.20, True),
], col_ext_main, mat_brick, add_glass=True)

add_wall_y("Main_Wall_Left_F2", 0.0, 0.0, 6.8, T_EXT, 2.95, 5.80, [
    (1.30, 2.30, 3.65, 5.15, True),
    (4.50, 5.50, 3.65, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

# Right Brick Wall (X = 10.5) - Exposed Brick Wall of the Family Room!
add_wall_y("Main_Wall_Right_F1", 10.5, 0.0, 6.8, T_EXT, 0.0, 2.95, [
    (1.10, 2.15, 0.85, 2.20, False),  # South former window (recessed display shelves)
    (2.90, 3.90, 0.00, 2.15, False),  # Original Side Entrance Doorway
    (4.65, 5.70, 0.85, 2.20, False),  # North former window (recessed display shelves)
], col_ext_main, mat_brick, add_glass=False)

add_wall_y("Main_Wall_Right_F2", 10.5, 0.0, 6.8, T_EXT, 2.95, 5.80, [
    (1.40, 2.40, 3.75, 5.15, True),
    (4.50, 5.50, 3.75, 5.15, True),
], col_ext_main, mat_brick, add_glass=True)

# White Painted Lintels + Recessed Wooden Display Shelves in the 2 Brick Window Openings
for idx, (wy0, wy1) in enumerate([(1.10, 2.15), (4.65, 5.70)]):
    # White painted stone lintel above opening (visible on family room side)
    add_box(f"Brick_Lintel_Win_{idx+1}", 10.58, 10.66, wy0 - 0.08, wy1 + 0.08, 2.20, 2.38, col_int_f1, mat_trim)
    # White painted sill
    add_box(f"Brick_Sill_Win_{idx+1}",   10.58, 10.68, wy0 - 0.04, wy1 + 0.04, 0.78, 0.86, col_int_f1, mat_trim)
    # Recessed dark wood frame
    add_box(f"Brick_Shelf_FrameL_{idx+1}", 10.42, 10.64, wy0, wy0 + 0.04, 0.85, 2.20, col_int_f1, mat_shelf_wood)
    add_box(f"Brick_Shelf_FrameR_{idx+1}", 10.42, 10.64, wy1 - 0.04, wy1, 0.85, 2.20, col_int_f1, mat_shelf_wood)
    add_box(f"Brick_Shelf_FrameT_{idx+1}", 10.42, 10.64, wy0, wy1, 2.16, 2.20, col_int_f1, mat_shelf_wood)
    # 4 horizontal display shelves inside the brick opening
    for s_i, sz in enumerate([1.15, 1.45, 1.75, 2.00]):
        add_box(f"Brick_Shelf_{idx+1}_{s_i+1}", 10.44, 10.62, wy0 + 0.04, wy1 - 0.04, sz, sz + 0.03, col_int_f1, mat_shelf_wood)

# White lintel & wood trim around the original side entrance doorway
add_box("Brick_Lintel_Door", 10.58, 10.66, 2.82, 3.98, 2.15, 2.33, col_int_f1, mat_trim)
add_box("Brick_Door_TrimL",  10.36, 10.64, 2.86, 2.92, 0.0,  2.15, col_int_f1, mat_shelf_wood)
add_box("Brick_Door_TrimR",  10.36, 10.64, 3.88, 3.94, 0.0,  2.15, col_int_f1, mat_shelf_wood)

add_box("Main_Chimney", 3.9, 4.7, 6.9, 7.6, -0.6, 8.6, col_ext_main, mat_brick)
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
    (4.75, 5.75, 0.00, 2.15, False),
    (6.45, 7.45, 1.00, 2.05, True),
], col_ext_porch, mat_white, add_glass=True)
add_wall_y("Porch_Wall_Left",  2.25, -2.3, 0.0, 0.16, 0.0, 2.85, [(-1.65, -0.65, 1.00, 2.05, True)], col_ext_porch, mat_white, add_glass=True)
add_wall_y("Porch_Wall_Right", 8.25, -2.3, 0.0, 0.16, 0.0, 2.85, [(-1.65, -0.65, 1.00, 2.05, True)], col_ext_porch, mat_white, add_glass=True)
add_hipped_roof_3side("Porch_Roof", 2.25, 8.25, 0.0, -2.3, 2.85, 3.45, oh=0.22, thick=0.14, col=col_roofs, mat=mat_roof)

# ==============================================================================
# 03. RED FAMILY ROOM WING (UPGRADED FROM PHOTOS! X: 10.5 -> 18.3, Y: 0.3 -> 6.8)
# ==============================================================================
# Lower Walkout Garage Shell
add_box("Wing_Lower_Garage", 10.5, 18.3, 0.3, 6.8, -2.6, -0.05, col_ext_wing, mat_barn_red)
add_box("Garage_Door_Frame", 14.8, 17.6, 0.24, 0.30, -2.6, -0.35, col_ext_wing, mat_trim)
add_box("Garage_Man_Door",   13.7, 14.6, 0.24, 0.30, -2.6, -0.55, col_ext_wing, mat_trim)

# Family Room Floor — Mottled Brown/Tan Carpet!
add_box("Wing_Floor_Carpet", 10.5, 18.3, 0.3, 6.8, -0.05, 0.0, col_int_f1, mat_carpet_brown)

# Exterior Red Siding Walls + Interior Barnwood / Dark Wood Paneling
# Front Wall (South, Y = 0.3): Barn red exterior, Weathered Gray Barnwood interior, Bay Window opening (15.0->17.4)
add_wall_x("Wing_Ext_Front", 10.5, 18.3, 0.25, 0.10, 0.0, 2.95, [(15.0, 17.4, 0.75, 2.45, False)], col_ext_wing, mat_barn_red)
add_wall_x("Wing_Int_Front", 10.6, 18.2, 0.35, 0.08, 0.0, 2.95, [(15.0, 17.4, 0.75, 2.45, False)], col_int_f1,   mat_barnwood_gry)

# Cantilevered Bay Window Box (protruding outward to Y = -0.35, walkable view from inside!)
# Bottom seat & Top soffit
bay_bot = [(15.0, 0.35, 0.70), (17.4, 0.35, 0.70), (17.0, -0.35, 0.70), (15.4, -0.35, 0.70),
           (15.0, 0.35, 0.78), (17.4, 0.35, 0.78), (17.0, -0.35, 0.78), (15.4, -0.35, 0.78)]
bay_top = [(15.0, 0.35, 2.42), (17.4, 0.35, 2.42), (17.0, -0.35, 2.42), (15.4, -0.35, 2.42),
           (15.0, 0.35, 2.52), (17.4, 0.35, 2.52), (17.0, -0.35, 2.52), (15.4, -0.35, 2.52)]
box_faces = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (2,3,7,6), (1,2,6,5), (3,0,4,7)]
create_mesh_obj("Wing_Bay_Seat",   bay_bot, box_faces, col_ext_wing, mat_trim)
create_mesh_obj("Wing_Bay_Soffit", bay_top, box_faces, col_ext_wing, mat_trim)
# Bay window mullions & glass
add_box("Wing_Bay_Post_L",    15.36, 15.44, -0.37, -0.30, 0.75, 2.45, col_ext_wing, mat_trim)
add_box("Wing_Bay_Post_R",    16.96, 17.04, -0.37, -0.30, 0.75, 2.45, col_ext_wing, mat_trim)
add_box("Wing_Bay_Glass_F",   15.44, 16.96, -0.35, -0.33, 0.78, 2.42, col_ext_wing, mat_glass)
# Angled side glass panes
create_mesh_obj("Wing_Bay_Glass_L",
    [(15.02, 0.32, 0.78), (15.38, -0.32, 0.78), (15.38, -0.32, 2.42), (15.02, 0.32, 2.42)],
    [(0,1,2,3)], col_ext_wing, mat_glass)
create_mesh_obj("Wing_Bay_Glass_R",
    [(17.02, -0.32, 0.78), (17.38, 0.32, 0.78), (17.38, 0.32, 2.42), (17.02, -0.32, 2.42)],
    [(0,1,2,3)], col_ext_wing, mat_glass)
# Exterior bay brackets
add_box("Wing_Bay_Bracket_L", 15.45, 15.60, -0.15, 0.25, 0.35, 0.70, col_ext_wing, mat_barn_red)
add_box("Wing_Bay_Bracket_R", 16.80, 16.95, -0.15, 0.25, 0.35, 0.70, col_ext_wing, mat_barn_red)

# Back Wall (North, Y = 6.8): Barn red exterior, Weathered Gray Barnwood interior, Wide Sliding Glass Patio Door (13.6->16.2)
add_wall_x("Wing_Ext_Back", 10.5, 18.3, 6.85, 0.10, 0.0, 2.95, [(13.6, 16.2, 0.0, 2.15, False)], col_ext_wing, mat_barn_red)
add_wall_x("Wing_Int_Back", 10.6, 18.2, 6.75, 0.08, 0.0, 2.95, [(13.6, 16.2, 0.0, 2.15, False)], col_int_f1,   mat_barnwood_gry)
# Sliding Patio Door Frame (Left half fixed glass, right half open to walk out to screened porch!)
add_box("Patio_Door_FrameL",  13.60, 13.66, 6.72, 6.88, 0.0,  2.15, col_int_f1, mat_trim)
add_box("Patio_Door_FrameR",  16.14, 16.20, 6.72, 6.88, 0.0,  2.15, col_int_f1, mat_trim)
add_box("Patio_Door_Header",  13.60, 16.20, 6.72, 6.88, 2.12, 2.18, col_int_f1, mat_trim)
add_box("Patio_Door_MidPost", 14.87, 14.93, 6.76, 6.84, 0.0,  2.15, col_int_f1, mat_trim)
add_box("Patio_Door_Glass",   13.66, 14.87, 6.79, 6.81, 0.05, 2.12, col_int_f1, mat_glass)

# East Wall (Far Right, X = 18.3): Barn red exterior, Dark Rustic Brown Wood interior, Double Window near front (Y: 0.9->2.6)
add_wall_y("Wing_Ext_Right", 18.35, 0.3, 6.8, 0.10, 0.0, 2.95, [(0.9, 2.6, 0.85, 2.25, True)], col_ext_wing, mat_barn_red, add_glass=True)
add_wall_y("Wing_Int_Right", 18.25, 0.3, 6.8, 0.08, 0.0, 2.95, [(0.9, 2.6, 0.85, 2.25, False)], col_int_f1,  mat_wood_dark)
# Double Window center wood mullion & trim
add_box("Wing_EastWin_Mullion", 18.22, 18.36, 1.72, 1.78, 0.85, 2.25, col_int_f1, mat_shelf_wood)
add_box("Wing_EastWin_Sill",    18.18, 18.36, 0.86, 2.64, 0.81, 0.86, col_int_f1, mat_shelf_wood)
# East Gable Triangle (Dark rustic wood on inside, barn red on outside)
add_gable_prism("Wing_Gable_Ext", 18.28, 18.38, 0.3, 6.8, 2.95, 4.55, col_roofs, mat_barn_red)
add_gable_prism("Wing_Gable_Int", 18.20, 18.28, 0.3, 6.8, 2.95, 4.55, col_roofs, mat_wood_dark)

# Built-In East-Wall Bookcase / TV Entertainment Unit (X: 17.85->18.20, Y: 2.80->5.40, Z: 0.0->2.75)
add_box("BuiltIn_Bookcase_Back", 18.16, 18.21, 2.80, 5.40, 0.0, 2.75, col_stairs, mat_wood_dark)
for bx_y in [2.80, 3.60, 4.55, 5.36]:
    add_box(f"BuiltIn_Bookcase_Vert_{bx_y:.2f}", 17.85, 18.20, bx_y, bx_y + 0.04, 0.0, 2.75, col_stairs, mat_shelf_wood)
for s_idx, sz in enumerate([0.05, 0.95, 1.40, 1.85, 2.30, 2.71]):
    add_box(f"BuiltIn_Bookcase_Shelf_{s_idx+1}", 17.85, 18.20, 2.80, 5.40, sz, sz + 0.04, col_stairs, mat_shelf_wood)

# "Winter Knight" Black Wood-Burning Stove + Raised Hearth + Stovepipe (Back-East Corner)
add_box("Fixture_Stove_Hearth", 16.85, 18.18, 5.45, 6.68, 0.0,  0.10, col_stairs, mat_hearth)
# Stove Legs
for lx in [17.20, 17.82]:
    for ly in [5.72, 6.26]:
        add_box(f"Fixture_Stove_Leg_{lx:.2f}_{ly:.2f}", lx, lx + 0.06, ly, ly + 0.06, 0.10, 0.24, col_stairs, mat_stove)
# Stove Cast-Iron Body & Stepped Top
add_box("Fixture_Stove_Body", 17.15, 17.92, 5.68, 6.35, 0.24, 0.95, col_stairs, mat_stove)
add_box("Fixture_Stove_Top",  17.22, 17.92, 5.72, 6.35, 0.95, 1.08, col_stairs, mat_stove)
# Vertical Black Stovepipe rising straight up through the vaulted ceiling and roof!
bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=4.4, location=(17.55, 6.02, 3.25))
pipe = bpy.context.active_object
pipe.name = "Fixture_Stove_Pipe"
pipe.data.materials.append(mat_stove)
for c in list(pipe.users_collection):
    c.objects.unlink(pipe)
col_stairs.objects.link(pipe)

# Vaulted Beamed Ceiling (White ceiling panels + Exposed Dark Rafters + 2 Cross-Trusses)
# Put in col_roofs so clicking "Hide Roof" in Dollhouse View reveals the whole family room!
ym_wing = 3.55
# White sloped ceiling panels just under the roof
add_slanted_beam("Wing_Roof_Ceil_Front", 10.60, 18.22, 0.35, 2.93, ym_wing, 4.46, 0.05, col_roofs, mat_ceiling_wht)
add_slanted_beam("Wing_Roof_Ceil_Back",  10.60, 18.22, 6.75, 2.93, ym_wing, 4.46, 0.05, col_roofs, mat_ceiling_wht)
# Ridge beam
add_box("Wing_Roof_RidgeBeam", 10.60, 18.22, ym_wing - 0.07, ym_wing + 0.07, 4.30, 4.48, col_roofs, mat_beam_dark)
# Exposed dark wood rafters every ~0.95m along X
for r_i in range(9):
    rx = 10.72 + r_i * 0.92
    add_slanted_beam(f"Wing_Roof_RafterF_{r_i+1}", rx, rx + 0.09, 0.35, 2.82, ym_wing, 4.36, 0.14, col_roofs, mat_beam_dark)
    add_slanted_beam(f"Wing_Roof_RafterB_{r_i+1}", rx, rx + 0.09, 6.75, 2.82, ym_wing, 4.36, 0.14, col_roofs, mat_beam_dark)
# 2 Heavy Cross-Trusses with horizontal tie-beam + V-shaped diagonal braces
for t_i, tx in enumerate([13.20, 15.80]):
    add_box(f"Wing_Roof_TrussTie_{t_i+1}", tx, tx + 0.14, 0.35, 6.75, 2.82, 2.98, col_roofs, mat_beam_dark)
    add_slanted_beam(f"Wing_Roof_TrussBraceF_{t_i+1}", tx + 0.02, tx + 0.12, ym_wing - 0.15, 2.96, 2.15, 3.80, 0.12, col_roofs, mat_beam_dark)
    add_slanted_beam(f"Wing_Roof_TrussBraceB_{t_i+1}", tx + 0.02, tx + 0.12, ym_wing + 0.15, 2.96, 4.95, 3.80, 0.12, col_roofs, mat_beam_dark)

# Wing Exterior Shingle Roof
add_gable_roof("Wing_Roof", 10.5, 18.3, 0.3, 6.8, 2.95, 4.55,
               oh_x_l=0.0, oh_x_r=0.35, oh_y=0.35, thick=0.16, col=col_roofs, mat=mat_roof)

# ==============================================================================
# 04. BACK ADDITIONS (HOLLOWED! White Laundry/Bath + Screened Porch + Deck)
# ==============================================================================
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

add_wall_y("Int_Back_LaundryBath_Wall", 7.1, 6.8, 10.2, 0.14, 0.0, 2.85, [
    (7.4, 8.3, 0.0, 2.10, False),
], col_int_f1, mat_drywall)

add_shed_roof("Back_White_Roof", 4.7, 10.5, y_high=6.8, y_low=10.2, z_high=3.65, z_low=2.85,
              oh_x_l=0.25, oh_x_r=0.0, oh_y_low=0.30, thick=0.15, col=col_roofs, mat=mat_roof)

# Back Screened Porch
add_box("Back_Porch_Base",  10.5, 18.3, 6.8, 10.2, -0.8, -0.05, col_ext_back, mat_barn_red)
add_box("Back_Porch_Floor", 10.5, 18.3, 6.8, 10.2, -0.05, 0.0,  col_int_f1,   mat_wood)

add_wall_y("Back_Porch_Wall_Left", 10.5, 6.8, 10.2, 0.16, 0.0, 2.65, [], col_ext_back, mat_white)
add_wall_y("Back_Porch_Wall_Right", 18.3, 6.8, 10.2, 0.16, 0.0, 2.65, [
    (7.3, 9.7, 0.95, 2.15, True),
], col_ext_back, mat_barn_red, add_glass=True)
add_wall_x("Back_Porch_Wall_Back", 10.5, 18.3, 10.2, 0.16, 0.0, 2.65, [
    (11.0, 12.2, 0.20, 2.25, True),
    (12.4, 13.6, 0.20, 2.25, True),
    (13.8, 14.8, 0.00, 2.25, False),
    (15.0, 16.2, 0.20, 2.25, True),
    (16.4, 17.6, 0.20, 2.25, True),
], col_ext_back, mat_barn_red, add_glass=True)

add_shed_roof("Back_Porch_Roof", 10.5, 18.3, y_high=6.8, y_low=10.2, z_high=3.10, z_low=2.65,
              oh_x_l=0.0, oh_x_r=0.25, oh_y_low=0.30, thick=0.14, col=col_roofs, mat=mat_roof)

add_box("Back_Deck_Platform", 10.5, 17.6, 10.2, 12.3, -0.20, 0.0, col_ext_back, mat_wood)
add_box("Back_Deck_Rail_Top", 10.5, 17.6, 12.18, 12.30, 0.85, 0.95, col_ext_back, mat_wood)
add_box("Back_Deck_Step1", 17.6, 18.3, 10.3, 11.5, -0.50, -0.25, col_ext_back, mat_wood)
add_box("Back_Deck_Step2", 17.6, 18.3, 10.3, 11.5, -0.80, -0.50, col_ext_back, mat_wood)

# ==============================================================================
# 06. INTERIOR 1ST FLOOR PARTITIONS (Main Brick House)
# ==============================================================================
T_INT = 0.14

add_wall_y("Int_F1_Hall_Left", 4.3, 0.0, 6.8, T_INT, 0.0, 2.85, [
    (0.35, 1.25, 0.0, 2.10, False),
], col_int_f1, mat_drywall)

add_wall_y("Int_F1_Hall_Right", 6.2, 0.0, 6.8, T_INT, 0.0, 2.85, [
    (0.80, 2.00, 0.0, 2.15, False),
], col_int_f1, mat_drywall)

add_wall_x("Int_F1_Piano_Bedroom_Wall", 0.0, 4.3, 3.4, T_INT, 0.0, 2.85, [
    (3.10, 4.00, 0.0, 2.10, False),
], col_int_f1, mat_drywall)

add_wall_x("Int_F1_HallBath_Wall", 4.3, 6.2, 4.9, T_INT, 0.0, 2.85, [
    (5.25, 6.05, 0.0, 2.10, False),
], col_int_f1, mat_drywall)

add_box("Fixture_HallBath_Tub",    4.45, 5.20, 5.10, 6.60, 0.0, 0.55, col_stairs, mat_fixture)
add_box("Fixture_HallBath_Vanity", 5.55, 6.10, 5.75, 6.55, 0.0, 0.85, col_stairs, mat_wood)
add_box("Fixture_HallBath_Toilet", 5.45, 5.90, 5.10, 5.55, 0.0, 0.45, col_stairs, mat_fixture)

# ==============================================================================
# 08. STAIRCASE & BASEMENT DOOR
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
    sz0 = max(0.0, sz1 - 0.28) if i >= 8 else 0.0
    add_box(f"Stair_Step_{i+1:02d}", 4.38, 5.22, sy0, sy1, sz0, sz1, col_stairs, mat_floor)

add_box("Basement_Door_Panel", 5.18, 5.24, 3.60, 4.40, 0.0, 1.90, col_stairs, mat_wood)

# ==============================================================================
# 07. INTERIOR 2ND FLOOR SLAB & 4 BEDROOMS
# ==============================================================================
add_box("F2_Slab_Left",        0.1,  4.35, 0.1,  6.7,  2.85, 3.05, col_int_f2, mat_floor)
add_box("F2_Slab_Right",       5.25, 10.4, 0.1,  6.7,  2.85, 3.05, col_int_f2, mat_floor)
add_box("F2_Slab_Hall_Front",  4.35, 5.25, 0.1,  1.25, 2.85, 3.05, col_int_f2, mat_floor)
add_box("F2_Slab_Hall_Back",   4.35, 5.25, 4.65, 6.7,  2.85, 3.05, col_int_f2, mat_floor)

add_box("F2_Stair_Rail_Side",  5.23, 5.30, 1.25, 4.65, 3.05, 3.95, col_stairs, mat_wood)
add_box("F2_Stair_Rail_Front", 4.35, 5.30, 1.20, 1.27, 3.05, 3.95, col_stairs, mat_wood)

add_wall_y("Int_F2_Hall_Left", 4.3, 0.0, 6.8, T_INT, 3.05, 5.80, [
    (0.45, 1.35, 3.05, 5.15, False),
    (5.10, 6.00, 3.05, 5.15, False),
], col_int_f2, mat_drywall)

add_wall_y("Int_F2_Hall_Right", 6.2, 0.0, 6.8, T_INT, 3.05, 5.80, [
    (0.45, 1.35, 3.05, 5.15, False),
    (5.10, 6.00, 3.05, 5.15, False),
], col_int_f2, mat_drywall)

add_wall_x("Int_F2_Left_Divider",  0.0, 4.3,  3.4, T_INT, 3.05, 5.80, [], col_int_f2, mat_drywall)
add_wall_x("Int_F2_Right_Divider", 6.2, 10.5, 3.4, T_INT, 3.05, 5.80, [], col_int_f2, mat_drywall)

# ==============================================================================
# 09. YARD TERRAIN
# ==============================================================================
add_box("Yard_Upper_Lawn",     -4.0, 12.8, -8.0, 15.0, -0.70, -0.45, col_yard, mat_grass)
add_box("Yard_Lower_Driveway", 12.8, 22.0, -8.0, 15.0, -2.75, -2.60, col_yard, mat_concrete)
add_box("Yard_Retaining_Wall", 12.5, 12.9, -6.0,  0.3, -2.60, -0.45, col_yard, mat_stone)

print("Hollowed Farmhouse Walkthrough Model v2 (Upgraded Family Room) created successfully!")

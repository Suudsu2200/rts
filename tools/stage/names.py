"""Names no script defines, and members that no object could have: what a syntax check can't see."""
import sys,glob,os,re;sys.path.insert(0,'.')
import gdc,gdlib as L
R=sys.argv[1] if len(sys.argv)>1 else '/home/claude/rts/'
KNOWN=set('''Node Node2D Control Label LineEdit RichTextLabel CanvasLayer Camera2D Sprite2D Texture2D ImageTexture Image FastNoiseLite NoiseTexture2D RandomNumberGenerator AStarGrid2D AudioStreamPlayer2D AudioStreamPlayer AudioStreamRandomizer AudioStream AudioServer Input InputEvent InputEventKey InputEventMouseButton InputEventMouseMotion OS DisplayServer RenderingServer ThemeDB StyleBox StyleBoxFlat StyleBoxTexture ColorRect ShaderMaterial Shader Callable Script Font Object Variant Viewport Window SceneTree GameSettings Panel Button TextureRect CanvasTexture CanvasItemMaterial SIDE_LEFT PropertyTweener Tween Mesh ArrayMesh MultiMesh Polygon2D PackedScene weakref get_window get_viewport get_canvas_transform get_global_mouse_position get_theme_default_font set_process set_process_input add_theme_font_size_override add_theme_color_override accept_event mouse_filter mouse_entered mouse_exited size tooltip_text get_local_mouse_position set_anchors_and_offsets_preset set_anchors_preset clip_contents custom_minimum_size mouse_default_cursor_shape material z_as_relative remove_child get_children move_child has_node get_node find_child process_mode hide show is_inside_tree get_parent texture_filter typeof instance_from_id is_same var_to_str printerr prints error_string ease step_decimals nearest_po2 cubic_interpolate bezier_interpolate db_to_linear linear_to_db rotate_toward clip_children sinh cosh snapped snappedi absi stepify wrap TYPE_STRING TYPE_DICTIONARY TYPE_ARRAY super'''.split())
CONST=re.compile(r'^(KEY|MOUSE|HORIZONTAL|VERTICAL|TYPE|SIDE|CORNER|OK|ERR|NOTIFICATION|PROPERTY)_?')
w=gdc.World(R)
for f in sorted(glob.glob(R+'*.gd')):
    n=os.path.basename(f)[:-3];sc=gdc.Script(f,w)
    for q in [sc]+sc.inner:
        if q is not sc:q.outer=sc
        q.scope();
        for nm,ps,st,B,ln in q.funcs:
            loc=q.locals_(ps,B)
            for _,l,t in B:
                lam=set();i=0
                for i,(k,x) in enumerate(t):
                    if x=='func' and t[i+1][1]=='(':lam|={p for p,_ in gdc.params(t[i+2:gdc.close(t,i+1)])}
                ty=set()                           # tokens that are types
                for i,(k,x) in enumerate(t):
                    if x in(':','->','as','is') and i+1<len(t) and t[i+1][0]=='I':ty.add(i+1)
                for i,(k,x) in enumerate(t):
                    if k!='I' or (i and t[i-1][1]=='.') or x in loc or x in lam or x in q.M or x in q.C:continue
                    if q.inner is not None and getattr(q,'outer',None) and (x in q.outer.C):continue
                    if x in('var','for','in','if','else','elif','while','match','return','break','continue','pass','and','or','not','is','as','func','true','false','null','self','await','const','preload','load','new','static'):continue
                    if (x in L.ENV and (x not in('seed',))) or x in KNOWN or CONST.match(x) or x in L.NODE_NAMES or x in L.DRAWS or x.startswith('draw_'):continue
                    print(f'{n}.gd:{l} {nm}: {x}')

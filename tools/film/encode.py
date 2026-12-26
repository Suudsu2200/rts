# frames to mp4, with Blender. args after --: frames-dir out.mp4 [fps]
import bpy, sys, glob, os
a = sys.argv[sys.argv.index("--") + 1:]
files = sorted(os.path.basename(f) for f in glob.glob(a[0] + "/*.jpg"))
s = bpy.context.scene; se = s.sequence_editor_create(); strips = se.strips if hasattr(se, "strips") else se.sequences
st = strips.new_image(name="a", filepath=os.path.join(a[0], files[0]), channel=1, frame_start=1)
for f in files[1:]: st.elements.append(f)
s.frame_start = 1; s.frame_end = len(files)
im = bpy.data.images.load(os.path.join(a[0], files[0]))
r = s.render; r.resolution_x, r.resolution_y = im.size; r.resolution_percentage = 100; r.fps = int(a[2]) if len(a) > 2 else 30
s.view_settings.view_transform = "Standard"
if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"; r.ffmpeg.audio_codec = "NONE"
r.filepath = os.path.abspath(a[1]); r.use_file_extension = False
bpy.ops.render.render(animation=True)
c = bpy.data.movieclips.load(r.filepath); print("VIDEO", tuple(c.size), c.frame_duration, "frames", c.fps, "fps")

# A film from Godot's --write-movie (avi, with sound) to mp4, with Blender. args after --: in.avi out.mp4 [first frame]
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
s = bpy.context.scene; se = s.sequence_editor_create(); strips = se.strips if hasattr(se, "strips") else se.sequences
clip = bpy.data.movieclips.load(os.path.abspath(a[0])); n, first = clip.frame_duration, int(a[2]) if len(a) > 2 else 1
r = s.render; r.fps = round(clip.fps); r.fps_base = 1.0; r.resolution_x, r.resolution_y = clip.size; r.resolution_percentage = 100
strips.new_movie(name="v", filepath=os.path.abspath(a[0]), channel=1, frame_start=1)
strips.new_sound(name="s", filepath=os.path.abspath(a[0]), channel=2, frame_start=1)
s.frame_start = first; s.frame_end = n
s.view_settings.view_transform = "Standard"
if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"
r.ffmpeg.audio_codec = "AAC"; r.ffmpeg.audio_bitrate = 192
r.filepath = os.path.abspath(a[1]); r.use_file_extension = False
bpy.ops.render.render(animation=True)
c = bpy.data.movieclips.load(r.filepath); print("VIDEO", tuple(c.size), c.frame_duration, "frames", c.fps, "fps")

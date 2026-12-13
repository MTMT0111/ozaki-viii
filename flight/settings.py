"""Rendering and output settings for the 2.22:1 action shot."""

import bpy


def gpu(sc):
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    for method in ["OPTIX", "CUDA"]:
        try:
            p.compute_device_type = method
            p.refresh_devices()
        except (RuntimeError, TypeError, ValueError) as error:
            print(f"Could not enable {method}: {error}", flush=True)
            continue
        devices = [d.name for d in p.devices if d.type == method]
        if devices:
            for d in p.devices:
                d.use = d.type == method
            print("RENDER", method, devices, flush=True)
            sc.cycles.device = "GPU"
            return method
    sc.cycles.device = "CPU"
    return "CPU"


def setup(sc, w, samples):
    method = gpu(sc)
    sc.render.resolution_x = w
    sc.render.resolution_y = round(w * 0.45)
    sc.render.resolution_percentage = 100
    sc.render.fps = 24
    sc.frame_start = 1
    sc.frame_end = 144
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.compression = 16
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPTIX" if method == "OPTIX" else "OPENIMAGEDENOISE"
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.041
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.sample_clamp_indirect = 3.0
    sc.cycles.use_light_tree = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.157
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.05

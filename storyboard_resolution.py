"""Portable storyboard sizing and starter-image preparation."""
import warnings

from PIL import Image, ImageOps


def parse_resolution(storyboard):
    """Return (width, height, allow_upscale), or None for legacy fitting."""
    if 'resolution' not in storyboard:
        return None
    value = storyboard['resolution']
    if not isinstance(value, dict):
        raise ValueError('resolution must be an object with width and height')
    unknown = set(value) - {'width', 'height', 'allow_upscale'}
    if unknown:
        raise ValueError('Unknown resolution settings: ' + ', '.join(sorted(unknown)))
    # Full HD needs four temporary rows on each edge for FLUX packing.
    full_hd = (value.get('width'), value.get('height')) == (1920, 1080)
    for key in ('width', 'height'):
        dimension = value.get(key)
        if type(dimension) is not int or dimension <= 0 or (dimension % 16 and not full_hd):
            raise ValueError(f'resolution.{key} must be a positive integer divisible by 16 (or use 1920x1080)')
    allow_upscale = value.get('allow_upscale', False)
    if type(allow_upscale) is not bool:
        raise ValueError('resolution.allow_upscale must be a boolean')
    return value['width'], value['height'], allow_upscale


def fit_starter(source, resolution=None):
    """Prepare RGB pixels using legacy fitting or an exact requested size."""
    with Image.open(source) as image:
        if resolution is not None:
            width, height, allow_upscale = resolution
            if image.width * height != image.height * width:
                raise ValueError(
                    f'Starter aspect ratio {image.width}x{image.height} does not match '
                    f'resolution {width}x{height}'
                )
            if width > image.width:
                if not allow_upscale:
                    raise ValueError(
                        'Upscaling requires resolution.allow_upscale to be true'
                    )
                warnings.warn(
                    f'Upscaling starter from {image.width}x{image.height} to '
                    f'{width}x{height} with Lanczos cannot restore missing detail',
                    UserWarning, stacklevel=2,
                )
        rgb = image.convert('RGB')
    if resolution is None:
        size = (rgb.width // 16 * 16, rgb.height // 16 * 16)
        return ImageOps.fit(rgb, size, Image.Resampling.LANCZOS)
    if rgb.size == (width, height):
        return rgb
    return rgb.resize((width, height), Image.Resampling.LANCZOS)

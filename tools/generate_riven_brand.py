"""Build the original Riven Orbit logo, README preview, and Windows icon.

Usage from the repository root:
    python tools/generate_riven_brand.py --font assets/fonts/RivenDisplay-Regular.ttf

Requires FontTools, Pillow and the Inkscape CLI only for regeneration. No
fonts, external assets or additional dependencies are needed to display the
SVG/PNG/ICO produced by this script or to build/run Blaster with them.
"""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from struct import pack
from subprocess import run
from tempfile import TemporaryDirectory

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image


SIZES = (16, 24, 32, 48, 64, 128, 256)
BONE = '#f1e1c9'
COPPER = '#dba16f'

# Eclipse geometry and the three-pronged Vanguard airframe are separately
# drawn. Its silhouettes are geometric reinterpretations of the stock game
# sprite, not its raster pixels blown up. Keep the ring broken around nose
# and wing: the airframe should have priority over the circular background.
DEFS = '''
  <linearGradient id="field" x2=".72" y2="1">
    <stop stop-color="#25232a"/><stop offset=".54" stop-color="#11151c"/>
    <stop offset="1" stop-color="#0a0e15"/>
  </linearGradient>
  <linearGradient id="orbit" x1=".12" y1=".26" x2=".84" y2=".79">
    <stop stop-color="#d79361"/><stop offset=".49" stop-color="#995739"/>
    <stop offset="1" stop-color="#302329"/>
  </linearGradient>
  <linearGradient id="body" x1=".17" y1="0" x2=".95" y2=".77">
    <stop stop-color="#f3e2c7"/><stop offset=".55" stop-color="#d6b896"/>
    <stop offset="1" stop-color="#966f58"/>
  </linearGradient>
  <linearGradient id="pod" x1=".14" y1=".1" x2=".94" y2="1">
    <stop stop-color="#e7c5a2"/><stop offset=".49" stop-color="#a97b59"/>
    <stop offset="1" stop-color="#5d4138"/>
  </linearGradient>
  <radialGradient id="planet" cx=".3" cy=".17" r=".81">
    <stop stop-color="#432b27"/><stop offset=".44" stop-color="#211e25"/>
    <stop offset="1" stop-color="#10141b"/>
  </radialGradient>
'''


def mark(simple=False, badge=True):
    plate = '''<rect x="1.2" y="1.2" width="97.6" height="97.6" rx="17.4" fill="url(#field)" stroke="#554137" stroke-width="2.4"/>''' if badge else ''
    if simple:
        return plate + '''
      <circle cx="50" cy="50" r="38" fill="#13161d"/>
      <path d="M82 30 A38 38 0 0 0 20 73" fill="none" stroke="#bf754f" stroke-width="6"/>
      <path d="M43 85 A37 37 0 0 0 86 55" fill="none" stroke="#644437" stroke-width="5"/>
      <path d="M23 63V49L30 37H39V66L32 77H23ZM77 63V49L70 37H61V66L68 77H77Z" fill="#c89870"/>
      <path d="M50 18 60 32 59 61 50 75 41 61 40 32Z" fill="#f1e1c9"/>
      <path d="m50 37 5 7-5 10-5-10z" fill="#20292b"/>
      <path d="M24 79h8l-4 8zm44 0h8l-4 8z" fill="#edbe88"/>
        '''
    return plate + '''
      <circle cx="50" cy="50" r="38.5" fill="url(#planet)"/>
      <path d="M82.9 28.1 A39.5 39.5 0 0 0 15.1 69.0" fill="none" stroke="url(#orbit)" stroke-width="3.3"/>
      <path d="M18.6 73.8a39.5 39.5 0 0 0 4 4.8m17.8 9A39 39 0 0 0 88.5 56" fill="none" stroke="#704631" stroke-width="2.2"/>
      <path d="M29 19.2 A38 38 0 0 1 47.1 12" fill="none" stroke="#f2b983" stroke-width="1.7"/>
      <path d="m13.8 54 -2.5 2m75.8-12.6 3.2-2.2m-66.9 43-3.1 3" stroke="#ad7050" stroke-width="1.25" fill="none"/>
      <path d="M22.5 75.5V46.8l8.8-13h8.5l2.3 6.2-2.8 24.4-5.6 11.1ZM77.5 75.5V46.8l-8.8-13h-8.5l-2.3 6.2 2.8 24.4 5.6 11.1Z" fill="url(#pod)" stroke="#15131a" stroke-width="1.2" stroke-linejoin="round"/>
      <path d="M22.8 47 31.4 34H39l-2.7 4.1h-4l-9.5 13.5Z" fill="#f3c89d"/>
      <path d="m76.9 47-8.2-13.2h-7.3l3.3 4.7 4.6.1 7.6 13Z" fill="#c68e64"/>
      <path d="M24.1 53h12.6l-1.8 4.2H24zm0 8.3h10l-2 3.9h-8zm51.8-8.3H63.3l1.8 4.2H76zm0 8.3h-10l2 3.9h8z" fill="#352b2c"/>
      <path d="M50 17.8 60.2 30l.1 24.6-3.5 12-6.8 10-6.8-10-3.5-12 .1-24.6Z" fill="url(#body)" stroke="#17151b" stroke-width="1.05" stroke-linejoin="round"/>
      <path d="M50 17.8 39.8 30v9.1l3.9-7.9 6.3-9.6 7.1 8.6L60.2 30Z" fill="#f6e9d3"/>
      <path d="m50 37.6 5.6 6.4-1.1 8.9-4.5 5.3-4.5-5.3-1.1-8.9Z" fill="#111a1d"/>
      <path d="m47 45 3-4 3 4-1.15 4.25-1.85-1.25-1.85 1.25Z" fill="#a6c5b3"/>
      <path d="m50 63 -3.1-3.2.7 4.4L50 68.9l2.4-4.7.7-4.4Z" fill="#9e694c"/>
      <path d="M23.2 76.9h10.5l-5.2 11.7Zm43.1 0h10.5l-5.3 11.7Z" fill="#c47850"/>
      <path d="M25.9 77.9h5.3l-2.7 7.8Zm42.9 0h5.3l-2.6 7.8Z" fill="#f1d2ab"/>
    '''


def set_text(font, line, x, y, scale, fill, tracking=0):
    """Position existing bespoke glyph outlines without referencing an installed font."""
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    parts = []
    for c in line:
        glyph = glyphs[cmap[ord(c)]]
        p = SVGPathPen(glyphs)
        glyph.draw(p)
        if p.getCommands():
            parts.append(f'<path transform="translate({x:.3f} {y}) scale({scale} {-scale})" d="{p.getCommands()}"/>')
        x += glyph.width * scale + tracking
    return f'<g fill="{fill}" fill-rule="nonzero">' + ''.join(parts) + '</g>'


def lockup(font):
    title = set_text(font, 'BLASTER', 288, 142, .134, BONE, .8)
    subtitle = set_text(font, 'RIVEN ORBIT', 290, 195, .034, COPPER, 3)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="256" viewBox="0 0 960 256" role="img" aria-labelledby="title description">
  <title id="title">Blaster: Riven Orbit</title>
  <desc id="description">A copper eclipse behind the three-pronged Vanguard spacecraft, alongside the Blaster: Riven Orbit wordmark.</desc>
  <defs>{DEFS}
    <linearGradient id="lockup" x2="1" y2=".83"><stop stop-color="#17171e"/><stop offset=".46" stop-color="#0e1219"/><stop offset="1" stop-color="#14161d"/></linearGradient>
    <radialGradient id="warm" cx=".13" cy=".37" r=".53" gradientTransform="translate(0 -.37) scale(1 2)"><stop stop-color="#673b27" stop-opacity=".36"/><stop offset="1" stop-color="#211d24" stop-opacity="0"/></radialGradient>
    <linearGradient id="hairline"><stop stop-color="#97654b"/><stop offset="1" stop-color="#32292b"/></linearGradient>
  </defs>
  <rect x=".65" y=".65" rx="12" width="958.7" height="254.7" fill="url(#lockup)" stroke="#4f3d31" stroke-width="1.3"/>
  <rect x="1.5" y="1.5" rx="11" width="957" height="253" fill="url(#warm)"/>
  <g transform="translate(29 8) scale(2.43)">{mark(badge=False)}</g>
  <path d="M293 161h595m-318 24h318" fill="none" stroke="url(#hairline)" stroke-width="1"/>
  {title}
  {subtitle}
</svg>
'''


def icon_svg(simple):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100"><defs>{DEFS}</defs>{mark(simple=simple)}</svg>'


def export(svg, png, width):
    run(['inkscape', str(svg), f'--export-filename={png}', f'--export-width={width}'], check=True)


def raster_icon(root, temp):
    '''Use individual native-size PNG frames with a large and a micro optical variant.'''
    images = []
    for small in (False, True):
        (temp / f'icon-{small}.svg').write_text(icon_svg(small), encoding='utf-8')
    for size in (*SIZES, 512):
        # High-res intermediate + Lanczos to keep subpixel outlines consistent.
        png = temp / 'render.png'
        export(temp / f'icon-{size <= 24}.svg', png, size * (3 if size <= 64 else 2))
        with Image.open(png) as rendered:
            art = rendered.convert('RGBA').resize((size, size), Image.Resampling.LANCZOS)
        if size == 512:
            art.save(root / 'blaster/icon.png', optimize=True)
            continue
        output = BytesIO()
        art.save(output, format='PNG', optimize=True)
        images.append((size, output.getvalue()))
    # Explicit directory keeps each optical raster, instead of replacing all
    # frames with downsamples of the largest PNG inside an ICO exporter.
    offset = 6 + 16 * len(images)
    dest = root / 'blaster/icon.ico'
    with dest.open('wb') as f:
        f.write(pack('<HHH', 0, 1, len(images)))
        for size, data in images:
            f.write(pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
            offset += len(data)
        for _, data in images:
            f.write(data)


def main():
    root = Path(__file__).resolve().parents[1]
    p = ArgumentParser(description=__doc__)
    p.add_argument('--font', type=Path, default=root / 'assets/fonts/RivenDisplay-Regular.ttf')
    args = p.parse_args()
    assets = root / 'docs/assets'
    assets.mkdir(parents=True, exist_ok=True)
    (root / 'blaster').mkdir(exist_ok=True)
    svg = assets / 'blaster-logo.svg'
    with TTFont(args.font) as font:
        svg.write_text(lockup(font), encoding='utf-8')
    export(svg, assets / 'blaster-logo.png', 960)
    with TemporaryDirectory() as d:
        raster_icon(root, Path(d))


if __name__ == '__main__':
    main()

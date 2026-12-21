from pathlib import Path

import pygame
import pytest

from blaster import riven_type


def render(text, fixed=False, width=220):
    pygame.font.init()
    return riven_type.display_surface(text, (236,227,207), 33,
                                      width=width, height=24, fixed_advance=fixed)


@pytest.mark.skipif(not riven_type.FONT_PATH.is_file(), reason="optional display artwork absent")
def test_display_font_legibility_and_tabular_advance():
    for sample in ("BLASTER","SELECT SHIP","VANGUARD","BOSS HP 26/46"):
        assert render(sample, width=440) is not None
    one=render("00000000",fixed=True)
    two=render("00000001",fixed=True)
    three=render("11111111",fixed=True)
    assert one is not None and two is not None and three is not None
    assert one.get_size()==two.get_size()==three.get_size()
    # Every pixel through seven complete advance cells is bit-identical.
    same=pygame.Rect(0,0,one.get_width()*7//8,one.get_height())
    assert pygame.image.tobytes(one.subsurface(same),"RGBA")==pygame.image.tobytes(two.subsurface(same),"RGBA")
    assert render("BLASTER",width=18) is None
    assert render("Щ") is None


def test_missing_and_corrupt_display_font_allow_caller_fallback(tmp_path, monkeypatch):
    absent=tmp_path/"missing.ttf"
    monkeypatch.setattr(riven_type,"FONT_PATH",absent)
    assert render("BLASTER") is None
    corrupt=Path(tmp_path/"invalid.ttf")
    corrupt.write_bytes(b"not a font")
    monkeypatch.setattr(riven_type,"FONT_PATH",corrupt)
    assert render("BLASTER") is None
    legacy=pygame.font.Font(None,46)
    assert legacy.render("Blaster",True,(255,255,255)).get_bounding_rect().width>0

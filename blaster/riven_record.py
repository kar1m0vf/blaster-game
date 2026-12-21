"""Optional local leaderboard dialog shared by both result screens."""
from collections import Counter
from pathlib import Path

import pygame

from . import settings

BONE=(239,225,203)
COPPER=(202,143,104)
ASH=(171,164,160)
INK=(15,16,21)
EDGE=(70,59,58)


def record_score(game, add_score, normalize_name, read_scores):
    from .riven_type import display_surface

    size=game.screen.get_size()
    width,height=size
    card=pygame.Rect((width-570)//2, (height-386)//2, 570, 386)
    canvas=pygame.Surface(size)
    canvas.fill((11,14,19))
    try:
        sky=pygame.image.load(str(Path(__file__).with_name('art')/'orbit_sky.png'))
        canvas.blit(pygame.transform.smoothscale(sky,size),(0,0))
    except (OSError,pygame.error):
        pass
    body=pygame.font.Font(None,25)
    small=pygame.font.Font(None,19)
    large=pygame.font.Font(None,47)
    name_font=pygame.font.Font(None,34)
    name=''
    notice=''
    hot=None
    box=pygame.Rect(card.left+30,card.top+168,card.width-60,52)
    save=pygame.Rect(card.left+30,card.top+285,167,48)
    cancel=pygame.Rect(card.left+211,card.top+285,129,48)
    headline=display_surface('SAVE SCORE', BONE, 52, width=510, height=40)
    if headline is None:
        headline=large.render('SAVE SCORE',True,BONE)

    def write_local():
        nonlocal notice
        chosen=normalize_name(name)
        score=max(0,int(game.score))
        try:
            previous=Counter((x['name'],x['score']) for x in read_scores())
            intended=add_score(chosen,score)
            saved=read_scores()
        except OSError:
            notice='Could not write the local score file.'
            return False
        if saved!=intended:
            notice='Could not write the local score file.'
            return False
        current=Counter((x['name'],x['score']) for x in saved)
        if current[(chosen,score)]<=previous[(chosen,score)]:
            notice='This score did not enter the local top ten.'
            return False
        return True

    def text(font,value,color,x,y):
        game.screen.blit(font.render(value,True,color),(x,y))

    while True:
        game.clock.tick(settings.FPS)
        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                return 'quit'
            if event.type in (pygame.VIDEORESIZE,pygame.WINDOWSIZECHANGED):
                game._handle_window_change()
                continue
            if event.type==pygame.MOUSEMOTION:
                hot='save' if save.collidepoint(event.pos) else 'cancel' if cancel.collidepoint(event.pos) else None
            if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                if cancel.collidepoint(event.pos):
                    return 'cancelled'
                if save.collidepoint(event.pos) and write_local():
                    return 'saved'
            if event.type==pygame.KEYDOWN:
                if event.key==pygame.K_ESCAPE:
                    return 'cancelled'
                if event.key in (pygame.K_RETURN,pygame.K_KP_ENTER):
                    if write_local():
                        return 'saved'
                elif event.key==pygame.K_BACKSPACE:
                    name=name[:-1]
                    notice=''
                else:
                    char=getattr(event,'unicode','')
                    if len(char)==1 and char.isprintable() and len(name)<16:
                        name+=char
                        notice=''

        game.screen.blit(canvas,(0,0))
        pygame.draw.rect(game.screen,INK,card)
        pygame.draw.rect(game.screen,EDGE,card,1)
        pygame.draw.line(game.screen,COPPER,card.topleft,(card.left+56,card.top),2)
        x=card.left+30
        text(small,'LOCAL LEADERBOARD',COPPER,x,card.top+25)
        game.screen.blit(headline,(x,card.top+55))
        text(body,f'Score   {game.score:d}',BONE,x,card.top+111)
        text(small,'PILOT NAME',ASH,x,card.top+145)
        pygame.draw.rect(game.screen,(23,23,30),box)
        pygame.draw.rect(game.screen,COPPER,box,1)
        display=name if name else normalize_name('')
        prev_clip=game.screen.get_clip()
        game.screen.set_clip(box.inflate(-18,-8))
        text(name_font,display,BONE if name else ASH,box.left+13,box.top+13)
        game.screen.set_clip(prev_clip)
        count=small.render(f'{len(name)}/16',True,ASH)
        game.screen.blit(count,(box.right-count.get_width(),box.bottom+9))
        text(small,notice or 'Leave blank to save as '+normalize_name('')+'.',COPPER if notice else ASH,x,box.bottom+9)
        pygame.draw.rect(game.screen,(255,239,215) if hot=='save' else BONE,save)
        pygame.draw.rect(game.screen,(47,40,42) if hot=='cancel' else (25,25,31),cancel)
        pygame.draw.rect(game.screen,EDGE,cancel,1)
        text(body,'Save score',INK,save.left+21,save.top+15)
        text(body,'Cancel',BONE,cancel.left+18,cancel.top+15)
        text(small,'ENTER  Save   /   ESC  Cancel',ASH,x,card.bottom-33)
        pygame.display.flip()

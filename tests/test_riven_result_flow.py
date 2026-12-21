"""The next screen and local record are actions, not mandatory interruptions."""
from collections import deque
from types import SimpleNamespace

import pygame

from blaster import main, menu, storage
from blaster.main import Game
from blaster.riven_record import record_score


def test_retry_starts_a_new_round_with_same_airframe_without_replay_or_save(monkeypatch):
    title = iter((('start_game', {}), ('quit', {})))
    monkeypatch.setattr(menu, 'title_menu', lambda *a, **kw: next(title))
    monkeypatch.setattr(pygame, 'quit', lambda: None)
    resets=[]
    states=iter(('game_over','victory'))
    def forbid():
        raise AssertionError('replay and score saving must be explicit')
    def reset():
        resets.append((fake.selected_ship_id, fake.wave))
        fake.wave=1
        fake.score=0
    def game():
        assert fake.wave==1 and fake.score==0
        fake.wave=4
        fake.score=1200
        return next(states)
    fake=SimpleNamespace(
        should_quit=False, screen=None, clock=None, font=None, joystick=None,
        selected_ship_id='lancer', wave=1, score=0, _reset_round=reset, gameplay_loop=game,
        _ship_selection_screen=lambda:'selected', game_over_screen=lambda:'restart',
        victory_screen=lambda:'menu', prompt_and_save_score=forbid, death_replay_screen=forbid,
        _stop_round_timers=lambda:None, _save_user_preferences=lambda:None,
    )
    Game.run(fake)
    assert resets==[('lancer',1),('lancer',4)] and fake.should_quit


def test_score_prompt_saved_cancelled_and_local_table(monkeypatch,tmp_path):
    pygame.font.init()
    monkeypatch.setattr(storage,'DATA_DIR',str(tmp_path))
    monkeypatch.setattr(storage,'HIGHSCORES_FILE',str(tmp_path/'highscores.json'))
    monkeypatch.setattr(storage,'_migrate_legacy_file',lambda *args:None)
    monkeypatch.setattr(pygame.display,'flip',lambda:None)
    fake=SimpleNamespace(screen=pygame.Surface((1280,720)),clock=SimpleNamespace(tick=lambda fps:16),score=8364)
    def key(code, char=''):
        return pygame.event.Event(pygame.KEYDOWN,key=code,unicode=char)
    sequence=deque([[],[key(pygame.K_ESCAPE)]])
    monkeypatch.setattr(pygame.event,'get',lambda:sequence.popleft())
    args=(fake,storage.add_highscore,storage.normalize_player_name,storage.load_highscores)
    assert record_score(*args)=='cancelled'
    assert not (tmp_path/'highscores.json').exists()
    sequence.extend([[],[key(pygame.K_a,'A'),key(pygame.K_b,'B'),key(pygame.K_BACKSPACE),key(pygame.K_RETURN)]])
    assert record_score(*args)=='saved'
    assert storage.load_highscores()==[{'name':'A','score':8364}]

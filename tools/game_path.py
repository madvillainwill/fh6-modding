"""Where the game lives, for every tool: fh6.config.psd1's GamePath, or found the same way the scripts find it
(gps/make_gps_tiles.find_game). FH6_GAME in the environment wins. That way nothing has my E:\\XBOX typed into it.

    import game_path
    game_path.content()              # ...\\Forza Horizon 6\\Content
    game_path.media('UI.zip')        # ...\\Content\\media\\UI.zip
"""
import functools
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gps'))


@functools.lru_cache(None)
def content():
    from make_gps_tiles import find_game
    return find_game(os.environ.get('FH6_GAME') or None)


def media(*parts):
    return os.path.join(content(), 'media', *parts)

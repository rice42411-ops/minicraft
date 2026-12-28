
from pythonforandroid.recipes.pygame import Pygame2Recipe

class Pygame261Recipe(Pygame2Recipe):
    version = "2.6.1"
    url = "https://github.com/pygame/pygame/archive/{version}.tar.gz"
    hostpython_prerequisites = ["setuptools", "Cython<3"]

recipe = Pygame261Recipe()

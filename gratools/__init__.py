from .Graph import *
from .Gratools import *

def get_version():
    from importlib.metadata import version
    return version("gratools")

__version__ = get_version()


description_tools = fr"""
    Welcome to GraTools version: {__version__}!
    @author: GraTools team's

            ____                 __________               ____          
          6MMMMMb/               MMMMMMMMMM               `MM          
         8P    YM               /   MM     \               MM          
        6M      Y ___  __    ___    MM   _____     _____   MM   ____   
        MM        `MM 6MM  6MMMMb   MM  6MMMMMb   6MMMMMb  MM  6MMMMb\ 
        MM         MM69 " 8M'  `Mb  MM 6M'   `Mb 6M'   `Mb MM MM'    ` 
        MM     ___ MM'        ,oMM  MM MM     MM MM     MM MM YM.      
        MM     `M' MM     ,6MM9'MM  MM MM     MM MM     MM MM  YMMMMb  
        YM      M  MM     MM'   MM  MM MM     MM MM     MM MM      `Mb 
         8b    d9  MM     MM.  ,MM  MM YM.   ,M9 YM.   ,M9 MM L    ,MM 
          YMMMMM9  _MM_    `YMMM9'Yb_MM_ YMMMMM9   YMMMMM9 _MM_MYMMMM9 
            8                                    /                /
            /''A''\          /''''''\           /     /''''A'''''\
        ..GC|       |..ATG...C...CG...T....TAG..'..GC|            |..
            \..C../      \.............../            \...TATA.../

    Please cite our gitlab: https://forge.ird.fr/diade/gratools.git
"""
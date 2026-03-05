import glob
from typing import List, Set

from x3 import xml2tree

icdfolder: str = "Files/Model System Elements"

xmllist: List[str] = glob.glob("{}/**/*.xml".format(icdfolder), recursive=True)

tag_set: Set[str] = set()
for fpath in xmllist:
    tag = xml2tree(fpath).getroot().tag
    tag_set.add(tag)
    print("tag:{} - fpath:{}".format(tag, fpath))

print("tags:{}".format(sorted(list(tag_set))))

# Hardwares
# LRU      RIU      ARS
# LRUCLass RIUCLass ARSClass
#
# Special Hardware
# CCR //no class but with ACS in it so it hash ACSClasses
# ACSClass GPMClass


# ACS  -  Advanced Communication System
# ARS  -  Aeronautical Radio Navigation Service
# RIU  -  Remote Interface Unit
# LRU  -  Line-Replaceable unit

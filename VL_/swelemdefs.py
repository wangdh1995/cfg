#
#                             ==(W{==========-      /===-
#                               ||  (.--.)         /===-_---~~~~~~~~~------____
#                               | \_,|**|,__      |===-~___                _,-'
#                  -==\\        `\ ' `--'   ),    `//~\\   ~~~~`---.___.-~~
#              ______-==|        /`\_. .__/\ \    | |  \\           _-~`
#        __--~~~  ,-/-==\\      (   | .  |~~~~|   | |   `\        ,'
#     _-~       /'    |  \\     )__/==0==-\<>/   / /      \      /
#   .'        /       |   \\      /~\___/~~\/  /' /        \   /'
#  /  ____  /         |    \`\.__/-~~   \  |_/'  /          \/'
# /-'~    ~~~~~---__  |     ~-/~         ( )   /'        _--~`
#                   \_|      /        _) | ;  ),   __--~~
#                     '~~--_/      _-~/- |/ \   '-~ \
#                    {\__--_/}    / \\_>-|)<__\      \
#                    /'   (_/  _-~  | |__>--<__|      |
#                   |   _/) )-~     | |__>--<__|      |
#                   / /~ ,_/       / /__>---<__/      |
#                  o-o _//        /-~_>---<__-~      /
#                  (^(~          /~_>---<__-      _-~
#                 ,/|           /__>--<__/     _-~
#              ,//('(          |__>--<__|     /                  .----_
#             ( ( '))          |__>--<__|    |                 /' _---_~\
#          `-)) )) (           |__>--<__|    |               /'  /     ~\`\
#         ,/,'//( (             \__>--<__\    \            /'  //        ||
#       ,( ( ((, ))              ~-__>--<_~-_  ~--____---~' _/'/        /'
#     `~/  )` ) ,/|                 ~-_~>--<_/-__       __-~ _/
#   ._-~//( )/ )) `                    ~~-'_/_/ /~~~~~~~__--~
#    ;'( ')/ ,)(                              ~~~~~~~~~~
#   ' ') '( (/
#     '   '  `

import uuid
from collections import OrderedDict

UD = 'Undefined'


class OrderedDictWrapper:
    """
    Wrap normal class to OrderedDict
    """

    def __init__(self):
        pass

    def setattribs(self):
        if not hasattr(self, 'attrib'):
            raise Exception(
                'Child class must has attribute "attrib" string list')
        for a in getattr(self, 'attrib'):
            setattr(self, a, UD)

    def toOrderedDict(self):
        if not hasattr(self, 'attrib'):
            raise Exception(
                'Child class must has attribute "attrib" string list')
        key = getattr(self, 'attrib')
        value = [getattr(self, k) for k in key]
        return OrderedDict(zip(key, value))


# ---- Element Class Definition

class SwitchConfig(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['InputCRC32', 'OutputCRC32',
                       'SwitchLoadPN', 'XsdVersion']
        super().setattribs()


class Switch(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'Network', 'IpAddress', 'Guid', 'ExtGuid']
        super().setattribs()


class AswPhysPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'PortID', 'LinkedHwName', 'LinkedHwPort', 'Speed', 'Medium', 'State',
                       'PriorityQueueDepth1', 'PriorityQueueDepth2', 'DwellTime',
                       'Guid', 'ExtGuid', 'CalculatedWatermark1', 'CalculatedWatermark2']
        super().setattribs()


class EndSystem(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'Guid', 'ExtGuid']
        super().setattribs()


class AesPhysPort(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'Guid', 'ExtGuid', 'Medium', 'Speed']
        super().setattribs()


class VL(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['AesJitter', 'Guid', 'BAG', 'ExtGuid', 'MaxFrameSize',
                       'MinFrameSize', 'Priority', 'SourceEsName', 'VLID', 'VLName']
        super().setattribs()


class DestinationEs(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name']
        super().setattribs()


class VLPath(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['PathName', 'Guid', 'ExtGuid', 'MaxPhysJitter',
                       'MaxPhysLatency', 'MaxSkew', 'PhysJitter', 'PhysLatency']
        super().setattribs()


class Hop(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['EgressPort', 'IngressPort', 'SwitchName']
        super().setattribs()


class TPAccount(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['TPAName', 'MinBAG',
                       'MaxLineSize', 'MaxJitter', 'Guid', 'ExtGuid']
        super().setattribs()


class VLRef(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['VLID']
        super().setattribs()

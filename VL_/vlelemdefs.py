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

class VirtualLinks(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['XsdVersion']
        super().setattribs()


class VirtualLink(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'ID',
                       'Guid', 'AesJitter', 'BAG', 'BAGLimit', 'MTU',
                       'EdeEnable', 'EdeSubscriberIndex',
                       'MaxFrameSize', 'MinFrameSize', 'MaxMessagePeriod',
                       'Networks', 'Priority', 'TTO', 'TTP']
        super().setattribs()


class ComPortRx(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'ID',
                       'Guid', 'BufferSize', 'Mode',
                       'Network', 'UdpDstId'
                       ]
        super().setattribs()


class ComPortTx(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'ID',
                       'Guid', 'IPDestAddrFormat',
                       'PortType', 'SubVLID', 'UdpSrcId'
                       ]
        super().setattribs()


class SubVL(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'Guid',
                       'BufferSize', 'MaxMsgSize', 'SubVLID'
                       ]
        super().setattribs()


class VLPath(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'Guid',
                       'ActualPath', 'ActualPathAlt', 'Destination',
                       'MaxPhysLatency', 'MaxSkew', 'PhysicalLatency', 'PhysJitter'
                       ]
        super().setattribs()


class Port_Ref(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'Guid']
        super().setattribs()


class TxPort_Ref(OrderedDictWrapper):
    def __init__(self):
        super().__init__()
        self.attrib = ['Name', 'Guid']
        super().setattribs()

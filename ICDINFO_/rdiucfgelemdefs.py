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

class AnalogIOConfig(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['InputCRC32', 'OutputCRC32']
        super().setattribs()


class DigitalIOConfig(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['InputCRC32', 'OutputCRC32']
        super().setattribs()


class GatewayConfig(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['InputCRC32', 'OutputCRC32']
        super().setattribs()


class Version_Info(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Part_Number', 'Release_Date', 'Version']
        super().setattribs()


class Unit(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Config_Pin_ID', 'Unit_ID', 'Unit_Name']


class AnalogPorts(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['MaxNumber', 'NumberInUsed']
        super().setattribs()

class DISCPorts(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['MaxNumber', 'NumberInUsed']
        super().setattribs()


class AnalogPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Port_ID', 'Port_Name',
                       'Template_ID', 'Template_Inst_ID', 'Tx_Rx']
        super().setattribs()

class DISCPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Port_ID', 'Port_Name',
                       'Template_ID', 'Template_Inst_ID', 'Tx_Rx']
        super().setattribs()


class A825Ports(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['MaxNumber', 'NumberInUsed']
        super().setattribs()


class A825Port(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Port_ID', 'Port_Name', 'Template_ID',
                       'Template_Inst_ID', 'Tx_Rx', 'Bit_Rate', 'Termination_Res']
        super().setattribs()


class A429Ports(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['MaxNumber', 'NumberInUsed']
        super().setattribs()


class A429Port(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Port_ID', 'Port_Name', 'Template_ID',
                       'Template_Inst_ID', 'Tx_Rx', 'Bit_Rate', 'Bus_Parity']
        super().setattribs()


class RS422Ports(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['MaxNumber', 'NumberInUsed']
        super().setattribs()

class RS422Port(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Port_ID', 'Port_Name', 'Bit_Rate','Data_Bits','Stop_Bits', 'Bus_Parity',
                       'Flow_Control','Template_ID','Template_Inst_ID']
        super().setattribs()

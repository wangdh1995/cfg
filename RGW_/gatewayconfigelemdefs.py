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

# GateWayConfig


class A429BlkMsgRx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()


class A429MsgRx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()

class RS422MsgRx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()

class A825MsgRx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()


class AnalogMsgRx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()

class A429MsgTx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()


class RS422MsgTx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()


class AnalogMsgTx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()

class A825MsgTx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()

class A664MsgTx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()

class MsgUDC_664Rx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Freshness_Period']
        super().setattribs()

class A664MsgRx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Message_Length',
                       'Msg_ID', 'Processing_Period', 'Tx_Rx']
        super().setattribs()

class Unit(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Config_Pin_ID', 'Unit_ID', 'Unit_Name']
        super().setattribs()


class GateWayConfig(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['InputCRC32', 'OutputCRC32']
        super().setattribs()


class Message(OrderedDictWrapper):
    def __init__(self):
        self.attrib = []
        super().setattribs()


class DataSets(OrderedDictWrapper):
    def __init__(self):
        self.attrib = []
        super().setattribs()


class Parameters(OrderedDictWrapper):
    def __init__(self):
        self.attrib = []
        super().setattribs()


class Parameter(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Data_Size', 'Data_Type', 'Parameter_ID']
        super().setattribs()


class DSParamList(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['BitOffsetWithinDS', 'Data_Set_ID']
        super().setattribs()


class DataSet(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Data_Set_ID', 'Size']
        super().setattribs()


class MsgDSList(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['DS_Byte_Offset', 'Data_Set_ID']
        super().setattribs()


class MsgDSListA664(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['DS_Byte_Offset', 'Data_Set_ID','FSB_Byte_Offset']
        super().setattribs()


class MsgPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Port_ID']
        super().setattribs()

class MsgBlock_UDC_Rx(OrderedDictWrapper):
    def __init__(self):
        # self.attrib = ['Freshness_Period']
        self.attrib = ['Freshness_Period', "A429_StartLabel", "A429_EndLabel"]
        super().setattribs()
        
class MsgUDC_Rx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Freshness_Period', 'LABEL', 'SDI_Filter', 'SSM_Check']
        super().setattribs()

class MsgUDC_RS422(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Freshness_Period', 'RS422_WordID']
        super().setattribs()

class MsgUDC_RS422_Tx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['RS422_WordID']
        super().setattribs()

class MsgUDC_DISC(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Characteristic']
        super().setattribs()

class CAN_MsgUDC_Rx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['CAN_Identifier', 'Freshness_Period']
        super().setattribs()


class a664_MsgUDC_Rx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Freshness_Period']
        super().setattribs()


class MsgUDC_Tx(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['LABEL', 'SDI_Derivation', 'SSM_Derivation']
        super().setattribs()


class VersionInfo(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['ICD_Version', 'Part_Number', 'Rlease_Date', 'Version']
        super().setattribs()
# ！GateWayConfig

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

# from .__init__ import DEBUG

# if DEBUG == True:
#     def ret_uudi():
#         return ""
#     uuid.uuid4 = ret_uudi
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
class RS422Word(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'RS422WordID',
                       'RS422WordSize', 'BitOffsetWithinDS']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class HFQueuingPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout', 'Direction',
                       'MessageSize', 'Networks', 'PathName', 'QueueLength', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class HFSamplingPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout', 'Direction',
                       'MessageSize', 'Networks', 'PathName', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class AnalogPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'RIUTemplate',
                       'Direction', 'UDC', 'Physical', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class AnalogPort_a664_iN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction',
                       'Physical', 'RefreshPeriod', 'RIUTemplate', 'UDC']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class Gw_Cmd_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['SrcName', 'SrcGuid', 'CommandLabel']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class CANPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout', 'CANMessageProtocolType',
                       'Direction', 'MessageID', 'Physical', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class RemoteGateway(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'XsdVersion', 'Hardware', 'IpAddress']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Port(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout',
                       'Direction', 'Physical', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A429Port(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout',
                       'Direction', 'Physical', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class A653TypePort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ActivityTimeout', 'Direction',
                       'MessageSize', 'Networks', 'PathName', 'SamplePeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class Dataflow_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['SrcName', 'SrcGuid']
        super().setattribs()


class HFSPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction',
                       'MessageSize', 'Networks', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class HFQPort(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction', 'MessageSize',
                       'Networks', 'QueueLength', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class A664Message(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'EdeEnable', 'MessageOverhead', 'MessagePad', 'MessageSize',
                       'MsgDataProtocolType', 'SubVLID', 'TransmissionIntervalMinimum', 'VLID', 'RequiredSubVLID']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class DS(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ByteOffsetFSF',
                       'ByteOffsetWithinMsg', 'DataSetSize', 'DsDataProtocolType']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class A429Channel_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'A429ProtocolType',
                       'TransmissionIntervalMinimum']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class A429Port_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction',
                       'Physical', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class A429Word(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class A429Word_A664_429Port_In(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A429Word_A664_CANPort_In(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Word_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS', 'RS422WordSize', 'RS422WordID']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class CanMessage_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'TransmissionIntervalMinimum', 'MessageSize']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Message_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'RS422ProtocolType',
                       'TransmissionIntervalMinimum', 'MessageSize']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class CANPort_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'CANMessageProtocolType',
                       'Direction', 'MessageID', 'Physical', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class A429Port_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction',
                       'Physical', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

class RS422Port_A664_IN(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'Direction',
                       'Physical', 'RefreshPeriod']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class DP(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS',
                       'DataFormatType', 'ParameterSize', 'TransmissionIntervalMinimum']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class Copy_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['SrcName', 'SrcGuid']
        super().setattribs()


class Gw_Pub_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['DestName', 'DestGuid']
        super().setattribs()


class Gateway_Ref(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['SrcName', 'SrcGuid']
        super().setattribs()


class FSS(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'ByteOffsetFSF',
                       'ByteOffsetWithinMsg', 'DataSetSize', 'DsDataProtocolType']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'


class FSB(OrderedDictWrapper):
    def __init__(self):
        self.attrib = ['Name', 'Guid', 'BitOffsetWithinDS',
                       'DataFormatType', 'ParameterSize']
        super().setattribs()
        self.Guid = 'a' + str(uuid.uuid4()) + 'a'

from typing import  Dict,List

support_node_attri:Dict[str,List[str]] = dict()

#物理端口
#PhysPort的Notes特殊处理，CLASS中的Notes会被写成ClsNotes,HwType与HwName都是另外加的属性
support_node_attri["AnalogPhysPort"] = ["Name","Guid","AnalogPortType","Direction","TemplateInstance","Notes","ClsNotes","HwType","HwName"]
support_node_attri["CANPhysPort"] = ["Name","Guid","Direction","TemplateInstance","Notes","ClsNotes","CANBitRate","RIUSignalRedundancy","HwType","HwName"]
support_node_attri["A429PhysPort"] = ["Name","Guid","Direction","TemplateInstance","Notes","ClsNotes","BitRate","HwType","HwName"]
support_node_attri["RS422PhysPort"] = ["Name","Guid","BitRate","Parity","Flow_Control","HwType","HwName"]

#应用端口
support_node_attri["A429Port"] = ["Name","Guid","Physical","AppName","HwName","ActivityTimeout","Direction","RefreshPeriod"]
support_node_attri["RS422Port"] = ["Name","Guid","Physical","AppName","HwName","ActivityTimeout","Direction","MessageSize","RefreshPeriod","SamplePeriod"]
support_node_attri["AnalogPort"] = ["Name","Guid","Physical","AppName","HwName","Direction","RefreshPeriod","RIUTemplate","UDC","SamplePeriod"]
support_node_attri["CANPort"] = ["Name","Guid","MessageID","Physical","HwName","AppName","ActivityTimeout","CANMessageProtocolType","Direction","UDC","RefreshPeriod"]
support_node_attri["HFQueuingPort"] = ["Name","Guid","MessageSize","HwName","AppName","RefreshPeriod","Networks","Direction","QueueLength","SamplePeriod","WKSPort","PathName"]
support_node_attri["A653QueuingPort"] = ["Name","Guid","MessageSize","HwName","AppName","RefreshPeriod","Networks","Direction","QueueLength","SamplePeriod","WKSPort","PathName"]
support_node_attri["HFSamplingPort"] = ["Name","Guid","MessageSize","HwName","AppName","RefreshPeriod","Networks","Direction","SamplePeriod","PathName"]
support_node_attri["A653SamplingPort"] = ["Name","Guid","MessageSize","HwName","AppName","RefreshPeriod","Networks","Direction","SamplePeriod","PathName"]

#接收端索引节点
support_node_attri["RPort"] = ["SrcName","SrcGuid"]
support_node_attri["RP"] = ["SrcName","SrcGuid","Name","Guid"]

#消息
support_node_attri["RS422Message"] = ["Name","Guid","MessageSize","RS422ProtocolType","TransmissionIntervalMinimum"]
support_node_attri["RS422Word"] = ["Name","Guid","RS422WordID","RS422WordSize","BitOffsetWithinDS"]
support_node_attri["A429Channel"] = ["Name","Guid","A429ProtocolType","TransmissionIntervalMinimum"]
support_node_attri["A429Word"] = ["Name","Guid","BitOffsetWithinDS"]
support_node_attri["A664Message"] = ['TransmissionIntervalMinimum',  'MsgDataProtocolType', 'MessageSize', 'Guid', 'Name']
support_node_attri["CANMessage"] = ['TransmissionIntervalMinimum', 'MessageSize', 'Guid', 'Name']
support_node_attri["DS"] = ['DataSetSize', 'ByteOffsetFSF', 'ByteOffsetWithinMsg', 'DsDataProtocolType', 'Name', 'Guid']
#A825及A429d的analog的DP
support_node_attri["DP"] = ['FuncRngMax', 'PublishedLatency', 'LsbRes', 'OneState', 'FullScaleRngMax', 'Name', 'Multiplier', 'Units', 'Label', 'CodedSet', \
                'TransmissionIntervalMinimum', 'BitOffsetWithinDS', 'ParameterSize', 'DataFormatType', 'FuncRngMin', 'ZeroState', 'RIULabel', 'Guid', 'Notes', 'FullScaleRngMin']

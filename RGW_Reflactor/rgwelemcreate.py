import re
from lxml import etree
import math
from loguru import logger
from .rgwelemdefs import *
from .common import *


def xcreate_remotegateway_node(rdiu: str, ipaddress: str,protocol):
    """
    功能:创建RGW根节点
    返回值:新创建的节点
    """
    root = RemoteGateway()
    match = re.search(r'\d+$', rdiu)
    idx = match.group() if match else ''
    if protocol == A429_TO_A664:
        root.Name = 'RGW{0}_{1}_In'.format(idx, 'A429') 
    elif protocol == A825_TO_A664:
        root.Name = 'RGW{0}_{1}_In'.format(idx, 'A825') 
    elif protocol == A664_TO_LOWSPEED:
        root.Name = 'RGW{0}_{1}_In'.format(idx, 'A664') 
    elif protocol == RS422_TO_A664:
        root.Name = 'RGW{0}_{1}_In'.format(idx, 'RS422') 
    else:
        raise Exception("unsupport protocol")
    root.XsdVersion = '1.0'  
    root.Hardware = rdiu
    root.IpAddress = ipaddress[:ipaddress.rfind(
        '.')] + '.4' 
    return etree.Element('RemoteGateway', root.toOrderedDict())

def xcreate_a664_poport_node(dport,channel_item,dport_rport_table,rgw_a664message):
    """
    功能:创建打包的A664端口
    返回值:新创建的节点
    """
    rport_tags = [x.getClassName() for x in dport_rport_table[dport]]
    if 'A653SamplingPort' in rport_tags or 'HFSamplingPort' in rport_tags:
        rport_tag = 'A653SamplingPort'
    else:
        rport_tag = 'A653QueuingPort'

    if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
        hfsqport = HFSPort()
        hfsqport.Name = "HFS?_O_{}_A664_{}_Port".format(dport.AppName, channel_item.Name)

    elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
        hfsqport = HFQPort() 
        hfsqport.QueueLength = '2' 
        hfsqport.Name = "HFQ?_O_{}_A664_{}_Port".format(dport.AppName, channel_item.Name) 

    hfsqport.Direction = dport.Direction
    hfsqport.Networks = "Both"
    hfsqport.RefreshPeriod = str(dport.RefreshPeriod)

    if rport_tag in ['A653SamplingPort', 'HFSamplingPort']:
        rgw_hfsqport = etree.Element(
            "HFSamplingPort", hfsqport.toOrderedDict())
    elif rport_tag in ['A653QueuingPort', 'HFQueuingPort']:
        rgw_hfsqport = etree.Element(
            "HFQueuingPort", hfsqport.toOrderedDict())
    else:
        raise Exception("unsupport port tag")

    rgw_hfsqport.set('MessageSize', rgw_a664message.get(
                'MessageSize'))

    return rgw_hfsqport

def xcreate_gateway_ref(dports_item, rdiu,piport_guid_dict):
    """
    功能:创建Gateway_ref节点
    返回值:无
    """
    rgw_gatewayref_list = []
    for dport in dports_item:
        dport_guid  = dport.get("Guid")
        if dport_guid not in piport_guid_dict:
            continue
        src_piport = piport_guid_dict[dport_guid]
        gwrf = Gateway_Ref()
        match = re.search(r'\d+$', rdiu.Name)
        idx = match.group() if match else ''
        gwrf.SrcName = "{0}.{1}".format('RGW{0}_{1}_In'.format(
            idx, 'A429'), src_piport.get("Name"))
        gwrf.SrcGuid = src_piport.get("Guid")
        gwrf = etree.Element('Gateway_Ref', gwrf.toOrderedDict())

        rgw_gatewayref_list.append(gwrf)
    #!for
    return rgw_gatewayref_list
    
def xcreate_dp_node(dp_item):
    """
    功能:复制ICD中的DP节点
    返回值:新创建的节点
    """
    rgw_dp = build_elem(dp_item)
    rgw_dp.set('Guid', 'a'+str(uuid.uuid4())+'a')
    return rgw_dp

def xcreate_a429_normal_ds_node(channel,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):   
    """
    功能:将ICD中的A429Word打包进DS
    返回值:新创建的DS节点列表
    """ 
    rgw_ds_list = []
    for a429word in get_children_qual_endwith(channel,"A429Word"):
        ds = DS()
        ds.Name = a429word.Name
        ds.DsDataProtocolType = "Parametric data"
        ds.DataSetSize = "4"
        rgw_ds = etree.Element("DS", ds.toOrderedDict())
        
        rgw_a429word = A429Word()
        rgw_a429word.Name = a429word.Name
        rgw_a429word.BitOffsetWithinDS = "0" 
        rgw_a429word = etree.Element(
        "A429Word", rgw_a429word.toOrderedDict())
        rgw_ds.append(rgw_a429word)
        
        rgw_a429word.append(xcreate_copy_ref_node(word_item=a429word,channel_item=channel))
        rgw_ds_list.append(rgw_ds)

        dstapp_name_set: Set[str] = set()
        for rp in dpe_rpe_table.get(a429word,[]):
            if not msg_in_other_rgw_route(rp,a429word,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                rgw_a429word.append(xcreate_gwpubref_node(rp))
        #!for
        
        for dp in get_children_qual_endwith(a429word,"A429Word.DP"):
            rgw_dp = xcreate_dp_node(dp)
            rgw_a429word.append(rgw_dp)
            dstapp_name_set.clear()
            for rp in dpe_rpe_table.get(dp,[]):
                if not msg_in_other_rgw_route(rp,dp,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                    rgw_dp.append(xcreate_gwpubref_node(rp))            
            #!for
        #!for
    #!for
    return rgw_ds_list


def xcreate_rs422_ds_node(rs422msg,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):   
    """
    功能:将ICD中的RS422Word打包进DS
    返回值:新创建的DS节点列表
    """ 
    rgw_ds_list = []
    for rs422word in get_children_qual_endwith(rs422msg,"RS422Word"):
        ds = DS()
        ds.Name = rs422word.Name
        ds.DsDataProtocolType = "Parametric data"
        ds.DataSetSize = "4"
        rgw_ds = etree.Element("DS", ds.toOrderedDict())
        
        rgw_rs422word = RS422Word()
        rgw_rs422word.Name = rs422word.Name
        rgw_rs422word.BitOffsetWithinDS = "0" 
        rgw_rs422word = etree.Element(
        "RS422Word", rgw_rs422word.toOrderedDict())
        rgw_ds.append(rgw_rs422word)
        
        rgw_rs422word.append(xcreate_copy_ref_node(word_item=rs422word,channel_item=rs422msg))
        rgw_ds_list.append(rgw_ds)

        dstapp_name_set: Set[str] = set()
        for rp in dpe_rpe_table.get(rs422word,[]):
            if not msg_in_other_rgw_route(rp,rs422word,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                rgw_rs422word.append(xcreate_gwpubref_node(rp))
        #!for
        
        for dp in get_children_qual_endwith(rs422word,"RS422Word.DP"):
            rgw_dp = xcreate_dp_node(dp)
            rgw_rs422word.append(rgw_dp)
            dstapp_name_set.clear()
            for rp in dpe_rpe_table.get(dp,[]):
                if not msg_in_other_rgw_route(rp,dp,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):     
                    rgw_dp.append(xcreate_gwpubref_node(rp))
            #!for
        #!for
    #!for
    return rgw_ds_list


def xcreate_a825_ds(canmsg,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):
    """
    功能:打包ICD中的A825消息块
    返回值:新创建ds
    """ 
    ds = DS()
    ds.Name = canmsg.Name
    ds.DsDataProtocolType = "Parametric data"
    ds.DataSetSize = "4"
    rgw_ds = etree.Element("DS", ds.toOrderedDict())
    
    dstapp_name_set = set()
    for dp in get_children_qual_endwith(canmsg,"CANMessage.DP"):
        rgw_dp = xcreate_dp_node(dp)
        dstapp_name_set.clear()
        for rp in dpe_rpe_table.get(dp,[]):
            if not msg_in_other_rgw_route(rp,dp,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                rgw_dp.append(xcreate_gwpubref_node(rp))
        #!for
        rgw_dp.append(xcreate_copy_ref_node(word_item=dp,channel_item=canmsg))
        rgw_ds.append(rgw_dp)
    #!for

    dstapp_name_set.clear()
    for a429word in get_children_qual_endwith(canmsg,"CANMessage.A429Word"):
        rgw_a429word = A429Word()
        rgw_a429word.Name = a429word.Name
        rgw_a429word.BitOffsetWithinDS = "0"
        rgw_a429word = etree.Element(
            "A429Word", rgw_a429word.toOrderedDict())
        
        dstapp_name_set: Set[str] = set()
        for rp in dpe_rpe_table.get(a429word,[]):
            if not msg_in_other_rgw_route(rp,a429word,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                rgw_a429word.append(xcreate_gwpubref_node(rp))
        #!for
        for dp in get_children_qual_endwith(a429word,"A429Word.DP"):
            rgw_dp = xcreate_dp_node(dp)
            rgw_a429word.append(rgw_dp)
            dstapp_name_set.clear()
            for rp in dpe_rpe_table.get(dp,[]):
                if not msg_in_other_rgw_route(rp,dp,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                    rgw_dp.append(xcreate_gwpubref_node(rp))
            #!for
        #!for

        rgw_a429word.append(xcreate_copy_ref_node(word_item=a429word,channel_item=canmsg))
        rgw_ds.append(rgw_a429word)
    #!for
    
    return rgw_ds

        
def xcreate_a429block_ds_node(channel):
    """
    功能:打包ICD中的A429Channel是Block
    返回值:新创建的block节点列表
    """ 
    ds = DS()
    ds.Name = channel.Name
    ds.DsDataProtocolType = 'Parametric data'
    ds.DataSetSize = '892'
    rgw_ds = etree.Element("DS", ds.toOrderedDict())

    for i, x in enumerate(zip(['PAD', 'LENGTH', 'BLOCK'], ['PAD', 'UINT', 'BLK'], ['16', '16', '7104'])):
        dp = DP()
        dp.Name = x[0]
        dp.DataFormatType = x[1]
        dp.ParameterSize = x[2]
        dp.BitOffsetWithinDS = str(16 * i)
        dp.TransmissionIntervalMinimum = str(channel.TransmissionIntervalMinimum)
        rgw_dp = etree.Element('DP', dp.toOrderedDict())
        rgw_ds.append(rgw_dp)
    #!for

    rgw_ds.append(xcreate_copy_ref_node(word_item=None,channel_item=channel))
    return rgw_ds

def msg_in_other_rgw_route(rp_item, dp_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu)->bool:
    """
    功能:判断是否将该RP信息写入当前RGW文件
    返回值:True、False
    """
    if rp_item.getParent().AppName in dstapp_name_set:
        dp_phys = get_item_port(dp_item).Physical
        rdiu_portas_array = lruport_linked_rdiu[dp_phys]
        if len(rdiu_portas_array) > 1:
            rdiu_item = get_item_rdiu(dp_item)
            #因为进入此规则说明前一个RDIU没有写该RP，因此若该RDIU时最后一个连接着的再不写rp会丢失信息
            if rdiu_item.Name != rdiu_portas_array[-1].split(".")[0]:
                return True
        #!if
    #!if
    if rp_item.Guid in rp_guid_set_in_ds:
        return True
    #!if
    dstapp_name_set.add(rp_item.getParent().AppName)
    rp_guid_set_in_ds.add(rp_item.Guid)

    return False

def xcreate_gwpubref_node(rp_item):
    """
    功能:将RP信息写入gw_pubref
    返回值:新创建的gw_pubref节点
    """ 
    gw_pub_ref = Gw_Pub_Ref()
    gw_pub_ref.DestName = "{0}.{1}".format(rp_item.getParent().AppName, rp_item.Name)
    gw_pub_ref.DestGuid = rp_item.Guid
    rgw_gw_pub_ref = etree.Element(
        "Gw_Pub_Ref", gw_pub_ref.toOrderedDict())
    return rgw_gw_pub_ref

'''
TODO:(xbuild_block_channel_gwpubref_nodes函数备注)

此处A429Block的处理与原版本有出入:
原版打包的A664Message的MsgDataProtocolType="A429 Block，但是DS里拷贝A429Word
本函数自己生成了一个三个DP

测试用例:DestGuid="a81938e54-bfc3-4d64-9841-70e20f5a0d7ea"
'''
def xbuild_block_channel_gwpubref_nodes(rgw_ds_elem,channel,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):
    """
    功能:Channel是Block的RP单独处理
    返回值:无
    """ 
    rp_list = dpe_rpe_table.get(channel,[])
    dstapp_name_set: Set[str] = set()
    for rp in rp_list:
        if not msg_in_other_rgw_route(rp,channel,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
            rgw_ds_elem.append(xcreate_gwpubref_node(rp))
    #!for

    for a429word in get_children_qual_endwith(channel,"A429Channel.A429Word"):
        rp_list = dpe_rpe_table.get(a429word,[])
        for rp in rp_list:
            if not msg_in_other_rgw_route(rp,a429word,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                rgw_ds_elem.append(xcreate_gwpubref_node(rp))
        #!for
        for DP in get_children_qual_endwith(a429word,"A429Channel.A429Word.DP"):
            rp_list = dpe_rpe_table.get(DP,[])
            if not msg_in_other_rgw_route(rp,DP,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                rgw_ds_elem.append(xcreate_gwpubref_node(rp))
        #!for
    #!for

def xbuild_rpchannel_gwpubref_nodes(rgw_ds_elem,channel,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):
    """
    功能:指向Channel的RP单独处理，写入其子节点
    返回值:无
    """ 
    dstapp_name_set: Set[str] = set()
    for rp in dpe_rpe_table.get(channel,[]):
        if not msg_in_other_rgw_route(rp,channel,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
            rgw_ds_elem.append(xcreate_gwpubref_node(rp))

def xcreate_copy_ref_node(*,word_item,channel_item):
    """
    功能:创建CopyRef节点
    返回值:新建的CopyRef节点
    """ 
    copy_ref = Copy_Ref()
    if word_item and channel_item:
        copy_ref.SrcName = "{0}.{1}.{2}".format(get_item_port(word_item).AppName, channel_item.Name,word_item.Name)
        copy_ref.SrcGuid = word_item.Guid
    elif channel_item:
        copy_ref.SrcName = "{0}.{1}".format(get_item_port(channel_item).AppName, channel_item.Name)
        copy_ref.SrcGuid = channel_item.Guid
    else:
        pass
    rgw_copy_ref = etree.Element("Copy_Ref", copy_ref.toOrderedDict())
    return rgw_copy_ref

def xcreate_a825_a664message_node(dports_item):
    #在RemoteInfo_model中已限定CANMessage.__count__ = 1
    canmsg = get_children_qual_endwith(list(dports_item)[0],"CANMessage")[0]
    a664message = A664Message()
    a664message.Name = canmsg.Name
    a664message.EdeEnable = 'False'
    a664message.MessageOverhead = '32'
    a664message.MessagePad = '0'
    a664message.VLID = UD  
    a664message.SubVLID = UD
    a664message.RequiredSubVLID = a664message.SubVLID

    a664message.MsgDataProtocolType = 'Parametric data'
    a664message.TransmissionIntervalMinimum = str(canmsg.TransmissionIntervalMinimum)
    a664meesage_elem = etree.Element(
        'A664Message', a664message.toOrderedDict())
    return a664meesage_elem


def xcreate_rs422_a664message_node(dports_item):
    #在RemoteInfo_model中已限定A429Channel.__count__ = 1
    rs422msg = get_children_qual_endwith(list(dports_item)[0],"RS422Message")[0]
    a664message = A664Message()
    a664message.Name = rs422msg.Name
    a664message.EdeEnable = 'False'
    a664message.MessageOverhead = '32'
    a664message.MessagePad = '0'
    a664message.VLID = UD
    a664message.SubVLID = UD
    a664message.RequiredSubVLID = UD
    a664message.MsgDataProtocolType = 'Parametric data'
    a664message.TransmissionIntervalMinimum = str(rs422msg.TransmissionIntervalMinimum)
    a664meesage_elem = etree.Element(
        'A664Message', a664message.toOrderedDict())
    return a664meesage_elem

def xcreate_a429_a664message_node(dports_item,block):
    #在RemoteInfo_model中已限定A429Channel.__count__ = 1
    channel = get_children_qual_endwith(list(dports_item)[0],"A429Channel")[0]
    a664message = A664Message()
    a664message.Name = channel.Name
    a664message.EdeEnable = 'False'
    a664message.MessageOverhead = '32'
    a664message.MessagePad = '0'
    a664message.VLID = UD
    a664message.SubVLID = UD
    a664message.RequiredSubVLID = UD
    prototype = channel.A429ProtocolType
    if block is True:
        prototype = 'A429 Block'
    else:
        prototype = 'Parametric data'
    a664message.MsgDataProtocolType = prototype
    a664message.TransmissionIntervalMinimum = str(channel.TransmissionIntervalMinimum)
    a664meesage_elem = etree.Element(
        'A664Message', a664message.toOrderedDict())
    return a664meesage_elem

def xbuid_a664message_internal(rgw_a664message,rgw_ds_list,dports_item) -> etree._Element:
    """
    功能:将DS及FSS放进A664Message节点
    返回值:无
    """ 
    DSs = rgw_ds_list
    ByteOffsetFSF = 0
    for i, ds in enumerate(DSs):
        ds.set('ByteOffsetWithinMsg', str((i+1) * 4))
        if ds.attrib.get('Name', 'Undefined').find('FSS') != -1:
            ByteOffsetFSF = int(ds.attrib.get('ByteOffsetWithinMsg', '0'))
        else:
            ds.set('ByteOffsetFSF', str(ByteOffsetFSF))
            ByteOffsetFSF += 1
        # insert DS into A664Message
        rgw_a664message.append(ds)

    if len(DSs) != 0:
        try:
            message_size = int(DSs[-1].attrib.get('ByteOffsetWithinMsg', '0')
                                ) + int(DSs[-1].attrib.get('DataSetSize', '0'))
            rgw_a664message.set('MessageSize', str(message_size))
        except ValueError:
            rgw_a664message.set('MessageSize', UD)
    else:
        logger.error(
            "A664Message element has no DS {0}".format(rgw_a664message.get("Name")))

def xcreate_insert_FSS_inbetween(rgw_ds_list: List[etree._Element]) -> List[etree._Element]:
    """
    功能:为DS节点创建FSS节点信息（最多4个DS生成以恶搞FSS）
    返回值:新建的DS列表（包含FSS）
    """ 
    DSs = rgw_ds_list

    FSB_MAX = 4  # FSS can take at most 4 of FSB
    FSSs = [FSS() for _ in range(math.ceil(len(DSs) / FSB_MAX))]
    for i, fss in enumerate(FSSs):
        fss.Name = 'FSS' + str(i + 1)
        fss.ByteOffsetFSF = '0'
        fss.DataSetSize = '4'  # (Issue: 2018-03-01-3) Is this all 4 ?
        fss.DsDataProtocolType = 'A664_FSS'
        # fss.ByteOffsetWithinMsg = # calculated and assigned later
    FSSs = list(map(lambda x: etree.Element(
        'DS', x.toOrderedDict()), FSSs))

    FSBs = [FSB() for _ in range(len(DSs))]
    for i, fsb in enumerate(FSBs):
        idx = (i // FSB_MAX)
        fsb_idx = i % FSB_MAX
        fsb.Name = 'FSB' + str(i + 1)
        # 24. 16. 8, 0  descending
        fsb.BitOffsetWithinDS = str((FSB_MAX - 1 - fsb_idx) * 8)
        fsb.DataFormatType = 'A664_FSB'
        fsb.ParameterSize = '8'
    FSBs = list(map(lambda x: etree.Element(
        'DP', x.toOrderedDict()), FSBs))

    for i, fsb in enumerate(FSBs):
        idx = (i // FSB_MAX)
        FSSs[idx].append(fsb)

    DSs_new = []
    for i, ods in enumerate(DSs):
        if i % FSB_MAX == 0:
            DSs_new.append(FSSs[i // FSB_MAX])
        DSs_new.append(ods)
    #!for
    return DSs_new

def xpackage_a664port_node(rdiu,piport_guid_dict,rgw_a664mesg_elem,dports,dport_rport_table,protpcol):
    """
    功能:，将DS及GatewayRef打包在a664端口里
    返回值:新组建的a664端口
    """
    if protpcol == A429_TO_A664:
        dport = list(dports)[0]
        channel = get_children_qual_endwith(dport,"A429Channel")[0]
    if protpcol == A825_TO_A664:
        dport = list(dports)[0]
        channel = get_children_qual_endwith(dport,"CANMessage")[0]
    if protpcol == RS422_TO_A664:
        dport = list(dports)[0]
        channel = get_children_qual_endwith(dport,"RS422Message")[0]

    rgw_a664poport_elem = xcreate_a664_poport_node(dport,channel,dport_rport_table,rgw_a664mesg_elem)
    rgw_gatewayref_list = xcreate_gateway_ref(dports,rdiu,piport_guid_dict)
    rgw_a664poport_elem.append(rgw_a664mesg_elem)
    for rgw_gatewayref in rgw_gatewayref_list:
        rgw_a664poport_elem.append(rgw_gatewayref)
    #!for            
    return rgw_a664poport_elem


def xcreate_a429_a664ds_nodes(dports,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):
    """
    功能:打包DS列表，Channel是Block的或者RP指向channel特殊处理
    返回值:普通数据块的DS列表和Block的数据块DS列表
    """ 
    rgw_normal_ds_list = []
    rgw_block_ds_list = []
    for dport in dports:
        #在RemoteInfo_model中已限定A429Channel.__count__ = 1
        channel = get_children_qual_endwith(dport,"A429Channel")[0]
        if channel.A429ProtocolType == "Block-Oriented":
           rgw_ds_elem = xcreate_a429block_ds_node(channel)
           xbuild_block_channel_gwpubref_nodes(rgw_ds_elem,channel,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu)
           rgw_block_ds_list.append(rgw_ds_elem)
        else:
            #判断rp指向chanannel
            channel_rp_list = dpe_rpe_table.get(channel,[])
            if len(channel_rp_list) > 0:
                rgw_ds_elem = xcreate_a429block_ds_node(channel)
                xbuild_rpchannel_gwpubref_nodes(rgw_ds_elem,channel,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu)
                rgw_block_ds_list.append(rgw_ds_elem)
            #!if
            rgw_ds_elem = xcreate_a429_normal_ds_node(channel,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu)
            rgw_normal_ds_list.extend(rgw_ds_elem)
        #!else
    #!for
    return rgw_normal_ds_list,rgw_block_ds_list


def xcreate_rs422_a664ds_nodes(dports,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):
    """
    功能:打包DS列表，Channel是Block的或者RP指向channel特殊处理
    返回值:普通数据块的DS列表和Block的数据块DS列表
    """ 
    rgw_normal_ds_list = []
    for dport in dports:
        #在RemoteInfo_model中已限定A429Channel.__count__ = 1
        rs422msg = get_children_qual_endwith(dport,"RS422Message")[0]
        rgw_ds_elem = xcreate_rs422_ds_node(rs422msg,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu)
        rgw_normal_ds_list.extend(rgw_ds_elem)
        #!else
    #!for
    return rgw_normal_ds_list


def xcreate_a664_a429poport_list(rdiu_item,ds_item,rport_item,dport_item,dpe_rpe_table,rp_guid_set_in_ds,piport_guid_dict,lruport_linked_rdiu):
    rgw_a429_poport_list = []
    for a429word_item in get_children_qual_endwith(ds_item,"DS.A429Word"):       
        #创建A429Port
        a429port = A429Port_A664_IN()
        a429port.RefreshPeriod = str(dport_item.RefreshPeriod)
        a429port.Direction = 'Source'
        a429port.Physical = rport_item.Physical
        a429port.Name =  'po' + rport_item.Name[2:] + '_Port'
        rgw_a429port = etree.Element(
                'A429Port', a429port.toOrderedDict())
        
        #创建A429Channel
        a429channel = A429Channel_A664_IN()
        if ds_item.getParent().MsgDataProtocolType == 'A429 Block':
            a429channel.A429ProtocolType = 'Block-Oriented'
        else:
            a429channel.A429ProtocolType = 'Standard Compliant'
        a429channel.TransmissionIntervalMinimum = str(ds_item.getParent().TransmissionIntervalMinimum)
        rgw_a429channel = etree.Element('A429Channel', a429channel.toOrderedDict())
        rgw_a429port.append(rgw_a429channel)

        #创建A429Word
        a429word = A429Word_A664_429Port_In()
        a429word.Name = a429word_item.Name
        rgw_a429word = etree.Element('A429Word', a429word.toOrderedDict())
        rgw_a429word.append(xcreate_copy_ref_node(word_item=a429word_item,channel_item=ds_item))

        #创建GW_pub_ref
        if ds_item.getParent().MsgDataProtocolType == 'A429 Block':   
            rgw_a429channel.append(xcreate_copy_ref_node(word_item=None,channel_item=ds_item))    
            dstapp_name_set: Set[str] = set()
            for rp in dpe_rpe_table.get(a429word_item,[]):
                if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                    rgw_a429channel.append(xcreate_gwpubref_node(rp))
            #!for

            for dp in get_children_qual_endwith(a429word_item,"A429Word.DP"):
                for rp in dpe_rpe_table.get(dp,[]):
                    if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                        rgw_a429channel.append(xcreate_gwpubref_node(rp))
                #!for
            #!for          
        else:
            rgw_a429channel.append(rgw_a429word)
            #创建GW_pub_ref
            dstapp_name_set: Set[str] = set()
            for rp in dpe_rpe_table.get(a429word_item,[]):
                if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                    rgw_a429word.append(xcreate_gwpubref_node(rp))
            #!for

            for dp in get_children_qual_endwith(a429word_item,"A429Word.DP"):
                rgw_dp = xcreate_dp_node(dp)
                rgw_a429word.append(rgw_dp)
                dstapp_name_set.clear()
                for rp in dpe_rpe_table.get(dp,[]):
                    if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                        rgw_dp.append(xcreate_gwpubref_node(rp))
                #!for
            #!for
        #!Else
        rgw_gatewayref_list = xcreate_gateway_ref([dport_item],rdiu_item,piport_guid_dict)
        for rgw_gatewayref in rgw_gatewayref_list:
            rgw_a429port.append(rgw_gatewayref)
    #!for   
        rgw_a429_poport_list.append(rgw_a429port)
    #!for
    return rgw_a429_poport_list


def xcreate_a664_rs422poport_list(rdiu_item,ds_item,rport_item,dport_item,dpe_rpe_table,rp_guid_set_in_ds,piport_guid_dict,lruport_linked_rdiu):
    rgw_rs422_poport_list = []
    for rs422word_item in get_children_qual_endwith(ds_item,"DS.RS422Word"):       
        #创建Port
        rs422port = RS422Port_A664_IN()
        rs422port.RefreshPeriod = str(dport_item.RefreshPeriod)
        rs422port.Direction = 'Source'
        rs422port.Physical = rport_item.Physical
        rs422port.Name =  'po' + rport_item.Name[2:] + '_Port'
        rgw_rs422port = etree.Element(
                'RS422Port', rs422port.toOrderedDict())
        
        #创建A429Channel
        rs422msg = RS422Message_A664_IN()
        rs422msg.RS422ProtocolType = 'Standard Compliant'
        rs422msg.MessageSize = str(ds_item.getParent().MessageSize)
        rs422msg.TransmissionIntervalMinimum = str(ds_item.getParent().TransmissionIntervalMinimum)
        rgw_rs422msg = etree.Element('RS422Message', rs422msg.toOrderedDict())
        rgw_rs422port.append(rgw_rs422msg)

        #创建A429Word
        rs422word = RS422Word_A664_IN()
        rs422word.Name = rs422word_item.Name
        rs422word.BitOffsetWithinDS = str(rs422word_item.BitOffsetWithinDS)
        rs422word.RS422WordSize = str(rs422word_item.RS422WordSize)
        rs422word.RS422WordID = str(rs422word_item.RS422WordID)
        rgw_rs422word = etree.Element('RS422Word', rs422word.toOrderedDict())
        rgw_rs422word.append(xcreate_copy_ref_node(word_item=rs422word_item,channel_item=ds_item))
        rgw_rs422msg.append(rgw_rs422word)

        #创建GW_pub_ref
        dstapp_name_set: Set[str] = set()
        for rp in dpe_rpe_table.get(rs422word_item,[]):
            if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                rgw_rs422word.append(xcreate_gwpubref_node(rp))
        #!for

        for dp in get_children_qual_endwith(rs422word_item,"RS422Word.DP"):
            rgw_dp = xcreate_dp_node(dp)
            rgw_rs422word.append(rgw_dp)
            dstapp_name_set.clear()
            for rp in dpe_rpe_table.get(dp,[]):
                if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                    rgw_dp.append(xcreate_gwpubref_node(rp))
            #!for
        #!for
        rgw_gatewayref_list = xcreate_gateway_ref([dport_item],rdiu_item,piport_guid_dict)
        for rgw_gatewayref in rgw_gatewayref_list:
            rgw_rs422port.append(rgw_gatewayref)
        #!for   
        rgw_rs422_poport_list.append(rgw_rs422port)
    #!for
    return rgw_rs422_poport_list

def xcreate_a664_a825port(dport_item,rport_item):
    #创建A825Port
    a825port = CANPort_A664_IN()
    a825port.RefreshPeriod = str(dport_item.RefreshPeriod)
    a825port.Direction = 'Source'
    a825port.Physical = rport_item.Physical
    a825port.MessageID = rport_item.MessageID
    a825port.CANMessageProtocolType = rport_item.CANMessageProtocolType
    a825port.Name =  'po' + rport_item.Name[2:] + '_Port'
    rgw_a825port = etree.Element(
            'CANPort', a825port.toOrderedDict())
    return rgw_a825port

def xcreate_a664_canmsg(ds_item,rport_item):
    #创建CANMessage
    canmessage = CanMessage_A664_IN()
    canmessage.Name = ds_item.Name
    canmessage.MessageSize = str(ds_item.DataSetSize)
    canmessage.TransmissionIntervalMinimum = str(ds_item.getParent().TransmissionIntervalMinimum)
    rgw_canmsg = etree.Element('CANMessage', canmessage.toOrderedDict())
    return rgw_canmsg

def xcreate_a664_po_can_DP(dp_item,ds_item,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):
    rgw_dp = xcreate_dp_node(dp_item)
    dstapp_name_set = set()
    for rp in dpe_rpe_table.get(dp_item,[]):
        if not msg_in_other_rgw_route(rp,dp_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
            rgw_dp.append(xcreate_gwpubref_node(rp))
    #!for
    rgw_dp.append(xcreate_copy_ref_node(word_item=dp_item,channel_item=ds_item))
    return rgw_dp

def xcreate_a664_po_can_a429word(a429word_item,ds_item,dpe_rpe_table,rport_item,rp_guid_set_in_ds,lruport_linked_rdiu):
    #创建A429Word
    a429word = A429Word_A664_CANPort_In()
    a429word.Name = a429word_item.Name
    a429word.BitOffsetWithinDS = str(a429word_item.BitOffsetWithinDS)
    rgw_a429word = etree.Element('A429Word', a429word.toOrderedDict())
    rgw_a429word.append(xcreate_copy_ref_node(word_item=a429word_item,channel_item=ds_item))

    #创建GW_pub_ref
    dstapp_name_set: Set[str] = set()
    for rp in dpe_rpe_table.get(a429word_item,[]):
        if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
            rgw_a429word.append(xcreate_gwpubref_node(rp))
    #!for

    for dp in get_children_qual_endwith(a429word_item,"A429Word.DP"):
        rgw_dp = xcreate_dp_node(dp)
        rgw_a429word.append(rgw_dp)
        dstapp_name_set.clear()
        for rp in dpe_rpe_table.get(dp,[]):
            if not msg_in_other_rgw_route(rp,rport_item,dstapp_name_set,rp_guid_set_in_ds,lruport_linked_rdiu):
                
                rgw_dp.append(xcreate_gwpubref_node(rp))
        #!for
    #!for
    return rgw_a429word

def xcreate_a664_a825poport_list(rdiu_item,ds_item,rport_item,dport_item,dpe_rpe_table,rp_guid_set_in_ds,piport_guid_dict,lruport_linked_rdiu):
    rgw_a825_poport_list = []
    rgw_a825port = xcreate_a664_a825port(dport_item,rport_item)
    rgw_a825_poport_list.append(rgw_a825port)
    rgw_canmsg = xcreate_a664_canmsg(ds_item,rport_item)
    rgw_a825port.append(rgw_canmsg)
    

    for a429word_item in get_children_qual_endwith(ds_item,"DS.A429Word"):     
        rgw_a429word = xcreate_a664_po_can_a429word(a429word_item,ds_item,dpe_rpe_table,rport_item,rp_guid_set_in_ds,lruport_linked_rdiu)
        rgw_canmsg.append(rgw_a429word)
    
    for dp in get_children_qual_endwith(ds_item,"DS.DP"):
        rgw_dp = xcreate_a664_po_can_DP(dp,ds_item,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu)
        rgw_canmsg.append(rgw_dp)
    #!for
    rgw_gatewayref_list = xcreate_gateway_ref([dport_item],rdiu_item,piport_guid_dict)
    for rgw_gatewayref in rgw_gatewayref_list:
        rgw_a825port.append(rgw_gatewayref)
    #!for            
    return rgw_a825_poport_list
        

def xcreate_a825_a664ds_nodes(dports,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu):
    """
    功能:打包a825 DS列表
    返回值:创建的DS列表
    """ 
    rgw_ds_list = []
    for dport in dports:
        #在RemoteInfo_model中已限定CANMessage.__count__ = 1
        canmsg = get_children_qual_endwith(dport,"CANMessage")[0]
        rgw_ds_elem = xcreate_a825_ds(canmsg,dpe_rpe_table,rp_guid_set_in_ds,lruport_linked_rdiu)
        rgw_ds_list.append(rgw_ds_elem)
    #!for
    return rgw_ds_list

def xcreate_receive_a825port_nodes(dport_list):
    """
    功能:打包的A825消息接收端口
    返回值:新建的CANPortIn
    """ 
    receive_a825port_nodes: List[etree._Element] = []
    for dport in dport_list:
        elem = CANPort()
        elem.Name = "pi{0}_{1}".format(dport.Name[2:], dport.AppName)
        elem.CANMessageProtocolType = dport.CANMessageProtocolType
        elem.ActivityTimeout = str(dport.ActivityTimeout) if hasattr(dport,"ActivityTimeout") else \
                        str(dport.RefreshPeriod * 3)
        elem.Direction = "Destination"
        elem.MessageID = dport.MessageID
        elem.SamplePeriod = "5" 
        elem.Physical = dport.Physical

        sub_elem = Dataflow_Ref()  # type: ignore
        sub_elem.SrcName = "{0}.{1}".format(dport.AppName,dport.Name)
        sub_elem.SrcGuid = dport.Guid

        elem = etree.Element('CANPort', elem.toOrderedDict())
        sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

        elem.append(sub_elem)  # type: ignore
        receive_a825port_nodes.append(elem)
    #!for
    return receive_a825port_nodes

def xcreate_receive_a429port_nodes(dport_list):
    """
    功能:打包的A429消息接收端口
    返回值:新建的A429PortIn
    """ 
    receive_a429port_nodes: List[etree._Element] = []
    for dport in dport_list:
        elem = A429Port()
        elem.Name = "pi{0}_{1}".format(dport.Name[2:], dport.AppName)
        elem.ActivityTimeout = str(dport.ActivityTimeout) if hasattr(dport, 'ActivityTimeout') else \
            str(dport.RefreshPeriod * 3)
        elem.Direction = "Destination"
        elem.SamplePeriod = "5"  
        elem.Physical = dport.Physical

        sub_elem = Dataflow_Ref() 
        sub_elem.SrcName = "{0}.{1}".format(
            dport.AppName, dport.Name)  
        sub_elem.SrcGuid = dport.Guid

        elem = etree.Element('A429Port', elem.toOrderedDict())
        sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

        elem.append(sub_elem)
        receive_a429port_nodes.append(elem)

    return receive_a429port_nodes


def xcreate_receive_rs422port_nodes(dport_list):
    """
    功能:打包的RS422消息接收端口
    返回值:新建的RS422PortIn
    """ 
    receive_rs422port_nodes: List[etree._Element] = []
    for dport in dport_list:
        elem = RS422Port()
        elem.Name = "pi{0}_{1}".format(dport.Name[2:], dport.AppName)
        elem.ActivityTimeout = str(dport.ActivityTimeout) if hasattr(dport, 'ActivityTimeout') else \
            str(dport.RefreshPeriod * 3)
        elem.Direction = "Destination"
        elem.SamplePeriod = "5"  
        elem.Physical = dport.Physical

        sub_elem = Dataflow_Ref() 
        sub_elem.SrcName = "{0}.{1}".format(
            dport.AppName, dport.Name)  
        sub_elem.SrcGuid = dport.Guid

        elem = etree.Element('RS422Port', elem.toOrderedDict())
        sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

        elem.append(sub_elem)
        receive_rs422port_nodes.append(elem)

    return receive_rs422port_nodes


def xcreate_receive_a664port_nodes(dport_list):
    """
    功能:打包的A664消息接收端口
    返回值:新建的A664PortIn
    """ 
    receive_a664port_nodes: List[etree._Element] = []
    num = 0
    for dport in dport_list:
        num = num + 1
        if dport.getClassName() in ['A653SamplingPort', 'HFSamplingPort']:
            elem = HFSamplingPort()
            elem.Name = "HFS{0}_I_{1}".format(
                num, dport.Name)

        elif dport.getClassName() in ['A653QueuingPort', 'HFQueuingPort']:
            elem = HFQueuingPort()
            elem.Name = "HFQ{0}_I_{1}".format(
                num, dport.Name)
            elem.QueueLength = "2"
        else:
            logger.error("unknown port type{0}".format(dport.getClassName()))
         
        elem.ActivityTimeout = str(dport.ActivityTimeout) if hasattr(dport,"ActivityTimeout") else \
                    str(dport.RefreshPeriod * 3)
        elem.MessageSize = str(dport.MessageSize)
        elem.Networks = dport.Networks
        elem.Direction = "Destination" 
        elem.PathName = "VLPath" + UD
        elem.SamplePeriod = "5"

        sub_elem = Dataflow_Ref()
        sub_elem.SrcName = "{0}.{1}".format(
            dport.AppName, dport.Name) 
        sub_elem.SrcGuid = dport.Guid

        elem = etree.Element(dport.getClassName(), elem.toOrderedDict())
        sub_elem = etree.Element('Dataflow_Ref', sub_elem.toOrderedDict())

        elem.append(sub_elem)
        receive_a664port_nodes.append(elem)

    return receive_a664port_nodes

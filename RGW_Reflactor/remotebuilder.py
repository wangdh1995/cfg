from lxml import etree
from x3 import xml2file,x3
from .common import *
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)

from loguru import logger
logger.disable("xo")

class RemoteBuilder:
    def __init__(self,icd_verison,icd_tuple_list,guid_item_except_logicbus_map):
        self.icd_verison_ = icd_verison
        self.icd_tuple_list_ = icd_tuple_list
        self.guid_item_map_ = guid_item_except_logicbus_map
        self.tag_xmlmapper_dict_ = self.get_tag_mappers_dict()
        self.rdiu_ipaddress_dict_ = self.get_rdiu_ipaddress()

    def get_rdiu_ipaddress(self):
        """
        功能:获取RDIU的IP地址
        返回值:RDIU与IP对应表
        """
        #得到所有的rdiu应用实例
        app_mapper_list = self.tag_xmlmapper_dict_.get("RIUApplication",[]) + self.tag_xmlmapper_dict_.get("HostedFunction",[])
        rdiu_ipaddress_dict = dict()
        for mapper in app_mapper_list:
            if self.icd_verison_ == "MSE":
                if "/RIUApplication" not in mapper:
                    continue
                rdiu_ipaddress_dict[mapper["/RIUApplication"].Hardware] = mapper["/RIUApplication"].IpAddress
            if self.icd_verison_ == "BP2.0":
                rdiu_ipaddress_dict[mapper["/HostedFunction"].Hardware] = mapper["/HostedFunction"].IpAddress
        #!for
        return rdiu_ipaddress_dict

    def get_tag_mappers_dict(self):
        """
        功能:将ICD 节点实例List转为Dict
        返回值:以节点实例的Tag为key的字典
        """
        tag_xmlmapper_dict = dict()
        for tag, xmlmapper in self.icd_tuple_list_:
            if tag not in tag_xmlmapper_dict:
                tag_xmlmapper_dict[tag] = []
            tag_xmlmapper_dict[tag].append(xmlmapper)
        return tag_xmlmapper_dict
    
        
    def protocol_bus(self, dport,rport):
        """
        功能:判断发送端到接收端的总线协议
        返回值:协议类型(整数)
        """
        protocol = None
        if dport.getClassName() in frozenset(["A429Port"]) and rport.getClassName() in  frozenset(
            ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"]):
            protocol = A429_TO_A664

        elif dport.getClassName() in frozenset(["RS422Port"]) and rport.getClassName() in  frozenset(
            ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"]):
            protocol = RS422_TO_A664

        elif dport.getClassName() in frozenset(["CANPort"]) and rport.getClassName() in  frozenset(
            ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"]):
            protocol = A825_TO_A664

        elif dport.getClassName() in frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"]) and \
                rport.getClassName() in  frozenset(["A429Port", "CANPort","RS422Port"]
            ):
            protocol = A664_TO_LOWSPEED

        else:
            pass

        return protocol

    def get_linked_rdiu(self,lruport_linked_rdius,dport,rport,protocol):
        if A664_TO_LOWSPEED == protocol:
            rphys = rport.Physical
            if rphys not in lruport_linked_rdius:
                return None
            return lruport_linked_rdius[rphys]
        else:
            dphys = dport.Physical
            if dphys not in lruport_linked_rdius:
                return None
            return lruport_linked_rdius[dphys]            

    def fetch_dpe_rpe_dict(self):
        """
        功能:获取ICD中按照协议划分的发送端口、发送信号与接收端口、接收信号
        返回值:发送端口、发送信号与接收端口、接收信号对应的按照协议划分的字典
            [protocol][dport][rport table]
            [protocol][dp][rp table]
        """        
        #得到所有的应用实例
        app_mapper_list = self.tag_xmlmapper_dict_.get("SwitchApplication",[]) +\
            self.tag_xmlmapper_dict_.get("A653ApplicationComponent",[]) +\
            self.tag_xmlmapper_dict_.get("RIUApplication",[]) +\
            self.tag_xmlmapper_dict_.get("HostedFunction",[]) 

        #得到所有的Pubref实例
        pubref_mapper_list = []
        for mapper in app_mapper_list:
            for xpath, item in mapper.items():
                pubref_mapper_list += get_all_children_recursive(item,"Pub_Ref")
            #!for
        #!for
              
        #按照总线协议划分端口和信号
        lruport_linked_rdius = self.fetch_lruport_linked_rdiu()
        rdiu_dport_rport_table = dict()
        rdiu_dp_rp_table = dict()
        for pub_Ref in pubref_mapper_list:
            dp = pub_Ref.srcObj
            rp = pub_Ref.getParent()

            dport = get_item_port(dp)
            rport = rp.getParent() 

            protocol = self.protocol_bus(dport,rport)
            if protocol is None:
                continue
            linekd_rdiu  = self.get_linked_rdiu(lruport_linked_rdius,dport,rport,protocol)
            if linekd_rdiu is None:
                continue
            for rdiu in  linekd_rdiu :
                if rdiu not in rdiu_dport_rport_table:
                    rdiu_dport_rport_table[rdiu] = dict()
                if dport not in rdiu_dport_rport_table[rdiu]:
                    rdiu_dport_rport_table[rdiu][dport] = []
                rdiu_dport_rport_table[rdiu][dport].append(rport)   

                if rdiu not in rdiu_dp_rp_table:
                    rdiu_dp_rp_table[rdiu] = dict()
                if dp not in rdiu_dp_rp_table[rdiu]:
                    rdiu_dp_rp_table[rdiu][dp] = []
                rdiu_dp_rp_table[rdiu][dp].append(rp)  
            #!for
        #!for
        for rdiu_name,dport_rport_table in rdiu_dport_rport_table.items():
            for key in dport_rport_table.keys():
                dport_rport_table[key] = list(set(dport_rport_table[key]))

        for rdiu_name,dp_rp_table in rdiu_dp_rp_table.items():
            for key in dp_rp_table.keys():
                dp_rp_table[key] = list(set(dp_rp_table[key]))

        return rdiu_dport_rport_table,rdiu_dp_rp_table

    def fetch_lruport_linked_rdiu(self):
        """
        功能:获取LRU连接着的RDIU端口
        返回值:以LRU为key的字典 [lru port][rdiu port]
        """  
        lruport_linked_rdiu:Dict[str,List] = dict()
        xmlmapper_list =  self.tag_xmlmapper_dict_.get("LogicalBuses",[])

        for mapper in xmlmapper_list:
            lb_item_list = []
            for xpath, item in mapper.items():
                if "LogicalBuses.LB" == item.getClassQualName() and item.PhysProtocolType in ["A429","CAN","Analog","RS422"]:
                    lb_item_list.append(item)

            for lb in lb_item_list:
                lru_lb_portref_array = []
                rdiu_lb_portref_array = []
                for portref in lb.getChildrenIter():
                    physport =  self.guid_item_map_.get(portref.Guid)                
                    if physport.getParent().getClassQualName() == "RIU":
                        rdiu_lb_portref_array.append(portref)
                    else:
                        lru_lb_portref_array.append(portref)
                #!for
                for lru_port in lru_lb_portref_array:
                    #A429有方向
                    # if lru_port.getParent().PhysProtocolType == "A429":
                    #     src_phys = self.guid_item_map_.get(lru_port.Guid)
                    #     if src_phys is None:
                    #         continue
                    #     if src_phys.classDef.Direction != "Destination":
                    #         continue        
                    #!if                    
                    lru_port_name = lru_port.Name                 
                    for rdiu_port in rdiu_lb_portref_array:
                        rdiu_port_name = rdiu_port.Name                     
                        if lru_port_name not in lruport_linked_rdiu:
                            lruport_linked_rdiu[lru_port_name] = []
                        lruport_linked_rdiu[lru_port_name].append(rdiu_port_name.split(".")[0])
                    #!for
                #!for
            #!for
        #!for
        return lruport_linked_rdiu


    def fetch_rdiuport_linked_lruports(self):
        """
        功能:获取RDIU连接着的外设端口
        返回值:以RDIU为key的字典 [rdiu name][rdiu port][lru port]
        """  
        riu_linked_lruports_dict:Dict[str,List] = dict()
        xmlmapper_list =  self.tag_xmlmapper_dict_.get("LogicalBuses",[])

        for mapper in xmlmapper_list:
            lb_item_list = []
            for xpath, item in mapper.items():
                if "LogicalBuses.LB" == item.getClassQualName() and item.PhysProtocolType in ["A429","CAN","Analog","RS422"]:
                    lb_item_list.append(item)

            for lb in lb_item_list:
                lru_lb_portref_array = []
                rdiu_lb_portref_array = []
                for portref in lb.getChildrenIter():
                    physport =  self.guid_item_map_.get(portref.Guid)                
                    if physport.getParent().getClassQualName() == "RIU":
                        rdiu_lb_portref_array.append(portref)
                    else:
                        lru_lb_portref_array.append(portref)
                #!for
                for rdiuport in rdiu_lb_portref_array:
                    rdiu_physport = self.guid_item_map_.get(rdiuport.Guid)  
                    rdiu_name = rdiu_physport.getParent().Name
                    if rdiu_name is None:
                        continue
                    if rdiu_name not in riu_linked_lruports_dict:
                        riu_linked_lruports_dict[rdiu_name] = dict()
                    if rdiu_physport.Guid not in riu_linked_lruports_dict[rdiu_name]:
                        riu_linked_lruports_dict[rdiu_name][rdiu_physport] = []

                    for port_ref in lru_lb_portref_array:
                        lru_physport = self.guid_item_map_.get(port_ref.Guid)  
                        if lru_physport is None:
                            continue
                        riu_linked_lruports_dict[rdiu_name][rdiu_physport].append(lru_physport)
                    #!for
                #!for
            #!for
        #!for
        return riu_linked_lruports_dict
                    
    def convert_rport_elem(self,rport):
        """
        功能:创建Rport索引节点
        返回值:新建的RPort_Ref节点
        """ 
        new_rport_elem = etree.Element("RPort_Ref") 
        new_rport_elem.set("SrcName",rport.Name)
        new_rport_elem.set("SrcGuid",rport.Guid)
        return new_rport_elem

    def convert_rp_elem(self,rp):
        """
        功能:创建RP索引节点
        返回值:新建的RP_Ref节点
        """ 
        new_rp_elem = etree.Element("RP_Ref") 
        new_rp_elem.set("SrcName",get_item_port(rp).Name + "." + rp.Name)
        new_rp_elem.set("SrcGuid",rp.Guid)
        return new_rp_elem

    def build_rdiu_lbarray_elem(self,riu_linked_lruports_guid_dict):
        """
        功能:生成中间文件的LogicalBuses连接信息
        返回值:以RDIU为Key的LogicalBus字典
        """  
        new_rdiuname_lbelems_dict = dict()
        for rdiu_name,rdiu_port_linked_ports in riu_linked_lruports_guid_dict.items():         
            for rdiuport,lru_ports in rdiu_port_linked_ports.items():
                new_lb_elem = etree.Element("LB")
                if rdiu_name not in new_rdiuname_lbelems_dict:
                    new_rdiuname_lbelems_dict[rdiu_name] = []
                new_rdiuname_lbelems_dict[rdiu_name].append(new_lb_elem)

                new_rdiuport_elem = build_elem(rdiuport)
                new_rdiuport_elem.set("HwType",rdiuport.getParent().getClassQualName())
                new_rdiuport_elem.set("HwName",rdiu_name)
                new_lb_elem.append(new_rdiuport_elem)
                for lru_port in lru_ports:
                    new_lruport_elem = build_elem(lru_port)
                    new_lruport_elem.set("HwType",lru_port.getParent().getClassQualName())
                    new_lruport_elem.set("HwName",lru_port.getParent().Name)
                    new_lb_elem.append(new_lruport_elem)

        return new_rdiuname_lbelems_dict

    def build_rs422msg_channel(self,dport,dpe_rp_table):      
        """
        功能:生成中间文件的RS422Message节点
        返回值:新建的RS422Message节点
        """  
        rs422msg_list = get_children_qual_endwith(dport,"RS422Message")
        if len(rs422msg_list) == 0:
            return None

        rs422msg = rs422msg_list[0]
        new_rs422msg_elem = build_elem(rs422msg)

        rplist = dpe_rp_table.get(rs422msg,[])
        for rp in rplist:
            new_rp_elem = self.convert_rp_elem(rp)
            new_rs422msg_elem.append(new_rp_elem)
        
        for rs422word in get_children_qual_endwith(rs422msg,"RS422Word"):
            new_word_elem = build_elem(rs422word)
            rplist = dpe_rp_table.get(rs422word,[])
            for rp in rplist:
                new_rp_elem = self.convert_rp_elem(rp)
                new_word_elem.append(new_rp_elem)
            
            for dp in get_children_qual_endwith(rs422word,"RS422Word.DP"):
                new_dp_elem = build_elem(dp)
                new_word_elem.append(new_dp_elem)

                rplist = dpe_rp_table.get(dp,[])
                for rp in rplist:
                    new_rp_elem = self.convert_rp_elem(rp)
                    new_dp_elem.append(new_rp_elem)
                #!for
            #!for
            if len(x3(new_word_elem).selectall(".//RP_Ref")) == 0:
                continue
            new_rs422msg_elem.append(new_word_elem)
        #!for
        return new_rs422msg_elem


    def build_a664msg_channel(self,dport,dpe_rp_table):   
        """
        功能:生成中间文件的A664Message节点
        返回值:新建的A664Message节点
        """     
        a664msg_list = get_children_qual_endwith(dport,"A664Message")
        if len(a664msg_list) == 0:
            return None
        a664msg = a664msg_list[0]
        new_a664msg_elem = build_elem(a664msg)
        
        for ds in list(filter(lambda x:"FSS" not in x.Name,get_children_qual_endwith(a664msg,"A664Message.DS"))):
            new_ds_elem = build_elem(ds)

            for dp in get_children_qual_endwith(ds,"A664Message.DS.DP"):
                new_dp_elem = build_elem(dp)

                rplist = dpe_rp_table.get(dp,[])
                for rp in rplist:
                    new_rp_elem = self.convert_rp_elem(rp)
                    new_dp_elem.append(new_rp_elem)
                #!for
                if len(x3(new_dp_elem).selectall(".//RP_Ref")) == 0:    
                    continue
                new_ds_elem.append(new_dp_elem)

            for word in get_children_qual_endwith(ds,"DS.A429Word"):
                new_word_elem = build_elem(word)

                rplist = dpe_rp_table.get(word,[])
                for rp in rplist:
                    new_rp_elem = self.convert_rp_elem(rp)
                    new_word_elem.append(new_rp_elem)
                
                for dp in get_children_qual_endwith(word,"DS.A429Word.DP"):
                    new_dp_elem = build_elem(dp)
                    new_word_elem.append(new_dp_elem)

                    rplist = dpe_rp_table.get(dp,[])
                    for rp in rplist:
                        new_rp_elem = self.convert_rp_elem(rp)
                        new_dp_elem.append(new_rp_elem)
                    #!for
                #!for
                if len(x3(new_word_elem).selectall(".//RP_Ref")) == 0:    
                    continue
                new_ds_elem.append(new_word_elem)
            #!for   
            for word in get_children_qual_endwith(ds,"DS.RS422Word"):
                new_word_elem = build_elem(word)

                rplist = dpe_rp_table.get(word,[])
                for rp in rplist:
                    new_rp_elem = self.convert_rp_elem(rp)
                    new_word_elem.append(new_rp_elem)
                
                for dp in get_children_qual_endwith(word,"RS422Word.DP"):
                    new_dp_elem = build_elem(dp)
                    new_word_elem.append(new_dp_elem)

                    rplist = dpe_rp_table.get(dp,[])
                    for rp in rplist:
                        new_rp_elem = self.convert_rp_elem(rp)
                        new_dp_elem.append(new_rp_elem)
                    #!for
                #!for
                if len(x3(new_word_elem).selectall(".//RP_Ref")) == 0:    
                    continue
                new_ds_elem.append(new_word_elem)
            #!for   
            if len(x3(new_ds_elem).selectall(".//RP_Ref")) == 0:    
                continue
            new_a664msg_elem.append(new_ds_elem)
        #!for
        return new_a664msg_elem

    def build_a429msg_channel(self,dport,dpe_rp_table):   
        """
        功能:生成中间文件的A429Channel节点
        返回值:新建的A429Channel节点
        """             
        a429channel_list = get_children_qual_endwith(dport,"A429Channel")
        if len(a429channel_list) == 0:
            return None
        a429channel = a429channel_list[0]
        new_channel_elem = build_elem(a429channel)

        rplist = dpe_rp_table.get(a429channel,[])
        for rp in rplist:
            new_rp_elem = self.convert_rp_elem(rp)
            new_channel_elem.append(new_rp_elem)
        
        for a429word in get_children_qual_endwith(a429channel,"A429Word"):
            new_word_elem = build_elem(a429word)
            rplist = dpe_rp_table.get(a429word,[])
            for rp in rplist:
                new_rp_elem = self.convert_rp_elem(rp)
                new_word_elem.append(new_rp_elem)
            
            for dp in get_children_qual_endwith(a429word,"A429Word.DP"):
                new_dp_elem = build_elem(dp)
                new_word_elem.append(new_dp_elem)

                rplist = dpe_rp_table.get(dp,[])
                for rp in rplist:
                    new_rp_elem = self.convert_rp_elem(rp)
                    new_dp_elem.append(new_rp_elem)
                #!for
            #!for
            if len(x3(new_word_elem).selectall(".//RP_Ref")) == 0:
                continue
            new_channel_elem.append(new_word_elem)
        #!for
        return new_channel_elem


    def build_a825msg_channel(self,dport,dpe_rp_table):   
        """
        功能:生成中间文件的CANMessage节点
        返回值:新建的CANMessage节点
        """                 
        canmsg_list = get_children_qual_endwith(dport,"CANMessage")
        if len(canmsg_list) == 0:
            return None
        canmsg = canmsg_list[0] #TODO:  do it better
        new_canmsg_elem = build_elem(canmsg)

        rplist = dpe_rp_table.get(canmsg,[])
        for rp in rplist:
            new_rp_elem = build_elem(rp)
            new_canmsg_elem.append(new_rp_elem)
        
        for dp in get_children_qual_endwith(canmsg,"CANMessage.DP"):
            new_dp_elem = build_elem(dp)
            rplist = dpe_rp_table.get(dp,[])
            for rp in rplist:
                new_rp_elem = self.convert_rp_elem(rp)
                new_dp_elem.append(new_rp_elem)
                #!for
            #!for
            if len(x3(new_dp_elem).selectall(".//RP_Ref")) == 0:
                continue
            new_canmsg_elem.append(new_dp_elem)

        for a429word in get_children_qual_endwith(canmsg,"CANMessage.A429Word"):
            new_word_elem = build_elem(a429word)
            rplist = dpe_rp_table.get(a429word,[])
            for rp in rplist:
                new_rp_elem = self.convert_rp_elem(rp)
                new_word_elem.append(new_rp_elem)
            
            for dp in get_children_qual_endwith(a429word,"A429Word.DP"):
                new_dp_elem = build_elem(dp)
                new_word_elem.append(new_dp_elem)

                rplist = dpe_rp_table.get(dp,[])
                for rp in rplist:
                    new_rp_elem = self.convert_rp_elem(rp)
                    new_dp_elem.append(new_rp_elem)
                #!for
            #!for
            if len(x3(new_word_elem).selectall(".//RP_Ref")) == 0:
                continue
            new_canmsg_elem.append(new_word_elem)
        #!for
        return new_canmsg_elem

    def build_rdiu_msgelem_dict(self,rdiu_dport_rport_table,rdiu_dp_rp_table):
        """
        功能:生成中间文件的DPort节点
        返回值:新建的DPort节点
        """    
        new_rdiu_msg_elems_dict = dict()
        for rdiu_name,dport_rport_table in rdiu_dport_rport_table.items():
            new_msg_elem = etree.Element("Message")
            #创建Dport和DP节点
            new_dports_elem = etree.Element("DPorts")
            new_msg_elem.append(new_dports_elem)
            new_rdiu_msg_elems_dict[rdiu_name] = new_msg_elem
            if rdiu_name not in rdiu_dp_rp_table:
                continue
            dp_rp_table = rdiu_dp_rp_table[rdiu_name]
            for dport in dport_rport_table.keys():
                new_dport_elem = build_elem(dport)
                new_dports_elem.append(new_dport_elem)
                new_channel_elem = None
                if dport.getClassName() == "A429Port":
                    new_channel_elem = self.build_a429msg_channel(dport,dp_rp_table)
                elif dport.getClassName() == "CANPort":
                    new_channel_elem = self.build_a825msg_channel(dport, dp_rp_table)
                elif dport.getClassName() == "RS422Port":
                    new_channel_elem = self.build_rs422msg_channel(dport, dp_rp_table)
                elif dport.getClassName() in ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"]:
                    new_channel_elem = self.build_a664msg_channel(dport,dp_rp_table)
                else:
                    continue

                if new_channel_elem is None or len(x3(new_channel_elem).selectall(".//RP_Ref")) == 0:
                    continue         
                for rport in dport_rport_table[dport]:
                    new_rport_elem = self.convert_rport_elem(rport)
                    new_dport_elem.append(new_rport_elem)
                #!for
                new_dport_elem.append(new_channel_elem)   
            #!for   

            #创建Rport和RP节点
            new_rports_elem = etree.Element("RPorts")
            new_msg_elem.append(new_rports_elem)   
            # DP-RP表中所有RP元素，ICD中没有对应DP的RP不会写入该表中
            rps_set = set(value for key in dp_rp_table.keys() for value in dp_rp_table[key])
            
            for dport in  dport_rport_table.keys():
                for rport in dport_rport_table[dport]:
                    new_rport_elem = build_elem(rport)
                    if new_rport_elem is None:
                        continue
                    new_rports_elem.append(new_rport_elem)
                    for rp in get_all_children_recursive(rport,"RP"):
                        if rp not in rps_set:
                            continue
                        new_rp_elem = build_elem(rp)
                        new_rport_elem.append(new_rp_elem)
                    #!for
                #!for             
            #!for
        #!for
        return new_rdiu_msg_elems_dict

    def build_remoteinfo(self,outpath):
        """
        生成中间文件RemoteInfo
        """
        riu_linked_lruports_guid_dict = self.fetch_rdiuport_linked_lruports()
        rdiu_dport_rport_table,rdiu_dp_rp_table = self.fetch_dpe_rpe_dict()
        new_rdiuname_lbelems_dict = self.build_rdiu_lbarray_elem(riu_linked_lruports_guid_dict)
        new_rdiuname_msgelem_dict = self.build_rdiu_msgelem_dict(rdiu_dport_rport_table,rdiu_dp_rp_table)
        
        root_elem = etree.Element("RemoteInfo")
        root_elem.set("icd_version",self.icd_verison_)
        for rdiu_name,new_lbelem_array in new_rdiuname_lbelems_dict.items():
            new_rdiu_elem = etree.Element("RDIU") 
            new_rdiu_elem.set("IpAddress",self.rdiu_ipaddress_dict_[rdiu_name])
            new_rdiu_elem.set("Name",rdiu_name)
            root_elem.append(new_rdiu_elem)

            new_lbs_elem = etree.Element("LogicalBuses")
            new_rdiu_elem.append(new_lbs_elem)

            for new_lb_elem in new_lbelem_array:
                new_lbs_elem.append(new_lb_elem)

            if rdiu_name not in new_rdiuname_msgelem_dict:
                continue
            new_message_elem = new_rdiuname_msgelem_dict[rdiu_name]
            new_rdiu_elem.append(new_message_elem)
            #!for
        #!for
        logger.info(f'wtring...' + outpath)
        xml2file(root_elem, outpath)




        
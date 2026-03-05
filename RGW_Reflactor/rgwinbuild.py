import os
from lxml import etree
from .rgwelemcreate import *
from x3 import xml2file,xml2tree,x3
from .common import *
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)

class RgwInBuild():
    def __init__(self,all_item,outdir: str):
        self.all_item_ = all_item
        self.out_dir_ = outdir
        self.lruport_linked_rdiu_ = self.fetch_lruport_linked_rdiu()
        self.guid_item_dict_ = self.get_guid_ritem_dict()
        self.rdiu_protocol_dport_rport_table_ = self.fetch_rdiu_protocol_dport_rport_table()
        self.rdiu_protocol_dpe_rpe_table_ = self.get_rdiu_protocol_dpe_rpe_table(self.rdiu_protocol_dport_rport_table_)
        self.rdiu_ipaddress_dict_ = self.fetch_rdiu_ipaddress()

    def fetch_rdiu_ipaddress(self):
        rdiu_ipaddress_dict = dict()
        for RDIU in get_children_qual_endwith(self.all_item_["/RemoteInfo"],"RemoteInfo.RDIU"):
            rdiu_ipaddress_dict[RDIU] = RDIU.IpAddress
        return rdiu_ipaddress_dict

    def fetch_lruport_linked_rdiu(self):
        """
        功能:获取LRU连接着的RDIU端口
        返回值:以LRU为key的字典 [lru port][rdiu port]
        """  
        lruport_linked_rdiu:Dict[str,List] = dict()
        for lb in get_children_qual_endwith(self.all_item_["/RemoteInfo"],"LogicalBuses.LB"):
            lru_lb_portref_array = []
            rdiu_lb_portref_array = []
            for portref in lb.getChildrenIter():           
                if portref.HwType== "RIU":
                    rdiu_lb_portref_array.append(portref)
                elif portref.HwType== "LRU":
                    lru_lb_portref_array.append(portref)
                else:
                    pass
            #!for
            for lru_port in lru_lb_portref_array:                 
                lru_port_name = lru_port.HwName + "."+ lru_port.Name                 
                for rdiu_port in rdiu_lb_portref_array:
                    rdiu_port_name = rdiu_port.HwName + "."+ rdiu_port.Name                     
                    if lru_port_name not in lruport_linked_rdiu:
                        lruport_linked_rdiu[lru_port_name] = []
                    lruport_linked_rdiu[lru_port_name].append(rdiu_port_name)
                #!for
            #!for
        #!for
        return lruport_linked_rdiu

    def split_dport_rport_table(self, dport_rport_table):
        """
        功能:合并相同接收端的发送端口
        返回值:合并的发送端口(多对一)和普通端口(一对一)
        """
        aggregate_sets = []
        port_confluence = {}
        for src, dst_list in dport_rport_table.items():
            for dst in dst_list:
                if dst not in port_confluence:
                    port_confluence[dst] = {src}
                else:
                    port_confluence[dst].add(src)
        #!for confluence
        for dst, src_list in port_confluence.items():
            src_set = set(src_list)
            alone = True
            for agg_set in aggregate_sets:
                if len(agg_set & src_set) > 0:
                    agg_set.update(src_set)
                    alone = False
            #!for
            if alone:
                aggregate_sets.append(src_set)
            #!if
        #!for
        return aggregate_sets

    def get_guid_piport(self,rgw_a429portlist):
        """
        功能:获取PiPort与ICD中发送端口的映射关系
        返回值:ICD中发送端口Guid与Piport的字典
        """
        gateway_guid_elem_dict = dict()
        for rgw_a429port in rgw_a429portlist:
            dataflowref = x3(rgw_a429port).select(".//Dataflow_Ref")
            gateway_guid_elem_dict[dataflowref.attrib("SrcGuid")] = rgw_a429port
        return gateway_guid_elem_dict

    def buid_a429_to_a664_poports(self,rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                            dport_rport_table,dpe_rpe_table,piport_guid_dict):
        rgw_a664port_list = []
        for dports in aggregate_dport_sets:
            rgw_normal_ds_list,rgw_block_ds_list = xcreate_a429_a664ds_nodes(dports,dpe_rpe_table,
                                                    rp_guid_set_in_ds,self.lruport_linked_rdiu_)
            #普通数据块打包成A664Port
            if len(rgw_normal_ds_list) > 0:
                rgw_ds_with_fss_list = xcreate_insert_FSS_inbetween(rgw_normal_ds_list)
                rgw_a664mesg_elem = xcreate_a429_a664message_node(dports,False)
                xbuid_a664message_internal(rgw_a664mesg_elem,rgw_ds_with_fss_list,dports)
                rgw_normal_a664poport_elem = xpackage_a664port_node(rdiu_item,piport_guid_dict,rgw_a664mesg_elem,\
                                        dports,dport_rport_table,A429_TO_A664)           
                rgw_a664port_list.append(rgw_normal_a664poport_elem)
            #!if    

            #Channel是Block的或者RP指向channel的数据块打包成A664Port
            if len(rgw_block_ds_list) > 0:
                rgw_ds_with_fss_list = xcreate_insert_FSS_inbetween(rgw_block_ds_list)
                rgw_a664mesg_elem = xcreate_a429_a664message_node(dports,True)
                xbuid_a664message_internal(rgw_a664mesg_elem,rgw_ds_with_fss_list,dports)
                rgw_block_a664poport_elem = xpackage_a664port_node(rdiu_item,piport_guid_dict,rgw_a664mesg_elem,\
                                        dports,dport_rport_table,A429_TO_A664)           
                rgw_a664port_list.append(rgw_block_a664poport_elem)
            #!if
        #!for
        return rgw_a664port_list


    def buid_rs422_to_a664_poports(self,rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                            dport_rport_table,dpe_rpe_table,piport_guid_dict):
        rgw_a664port_list = []
        for dports in aggregate_dport_sets:
            rgw_normal_ds_list = xcreate_rs422_a664ds_nodes(dports,dpe_rpe_table,
                                                    rp_guid_set_in_ds,self.lruport_linked_rdiu_)
            #普通数据块打包成A664Port
            rgw_ds_with_fss_list = xcreate_insert_FSS_inbetween(rgw_normal_ds_list)
            rgw_a664mesg_elem = xcreate_rs422_a664message_node(dports)
            xbuid_a664message_internal(rgw_a664mesg_elem,rgw_ds_with_fss_list,dports)
            rgw_normal_a664poport_elem = xpackage_a664port_node(rdiu_item,piport_guid_dict,rgw_a664mesg_elem,\
                                    dports,dport_rport_table,RS422_TO_A664)           
            rgw_a664port_list.append(rgw_normal_a664poport_elem)
        #!for
        return rgw_a664port_list


    def buid_a664to_lowspeed_poports(self,rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                            dport_rport_table,dpe_rpe_table,piport_guid_dict):
        rgw_poport_list = []
        for dports in aggregate_dport_sets:
            for dport in dports:
                for a664ds in get_children_qual_endwith(dport,"A664Message.DS"):
                    #先找出Rport后面要用
                    rp_list = []
                    for dpe_item in get_children_qual_endwith(a664ds,"DS.A429Word") + \
                                        get_children_qual_endwith(a664ds,"DS.A429Word.DP")+\
                                        get_children_qual_endwith(a664ds,"DS.RS422Word") + \
                                        get_children_qual_endwith(a664ds,"DS.RS422Word.DP")+\
                                        get_children_qual_endwith(a664ds,"DS.DP"):
                        rp_list.extend(dpe_rpe_table.get(dpe_item,[]))
                    if len(rp_list) == 0:
                        continue
                    rport = get_item_port(rp_list[0])
                    if rport.getClassName() == "A429Port":
                        poport_list = xcreate_a664_a429poport_list(rdiu_item,a664ds,rport,dport,dpe_rpe_table,rp_guid_set_in_ds,piport_guid_dict,self.lruport_linked_rdiu_)
                    elif rport.getClassName() == "RS422Port":
                        poport_list = xcreate_a664_rs422poport_list(rdiu_item,a664ds,rport,dport,dpe_rpe_table,rp_guid_set_in_ds,piport_guid_dict,self.lruport_linked_rdiu_)
                    elif rport.getClassName() == "CANPort":
                        poport_list = xcreate_a664_a825poport_list(rdiu_item,a664ds,rport,dport,dpe_rpe_table,rp_guid_set_in_ds,piport_guid_dict,self.lruport_linked_rdiu_)
                    else:
                        continue
                    rgw_poport_list.extend(poport_list)
                #!for
            #!for
        #!for
        return rgw_poport_list

    def buid_a825_to_a664_poports(self,rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                            dport_rport_table,dpe_rpe_table,piport_guid_dict):
        rgw_a664port_list = []
        for dports in aggregate_dport_sets:
            rgw_ds_list = xcreate_a825_a664ds_nodes(dports,dpe_rpe_table,
                                                    rp_guid_set_in_ds,self.lruport_linked_rdiu_)
            #普通数据块打包成A664Port
            rgw_ds_with_fss_list = xcreate_insert_FSS_inbetween(rgw_ds_list)
            rgw_a664mesg_elem = xcreate_a825_a664message_node(dports)
            xbuid_a664message_internal(rgw_a664mesg_elem,rgw_ds_with_fss_list,dports)
            rgw_normal_a664poport_elem = xpackage_a664port_node(rdiu_item,piport_guid_dict,rgw_a664mesg_elem,\
                                    dports,dport_rport_table,A825_TO_A664)           
            rgw_a664port_list.append(rgw_normal_a664poport_elem)
        return rgw_a664port_list


    def build_a664port_piports_lowspeed_poports(self,rdiu_item,protocol,protocol_dport_rport_table,protocol_dpe_rpe_table):
        """
        功能:创建高速Piport节点和低速端口节点
        返回值:Piport列表和Poport列表
        """
        rgw_poport_list = []
        rgw_piport_list = []
        if protocol not in protocol_dport_rport_table or\
            protocol not in protocol_dpe_rpe_table:
            return rgw_piport_list,rgw_poport_list

        #按照RDIU及数据协议取出端口以及信号的对应列表
        dport_rport_table = protocol_dport_rport_table[protocol]
        dpe_rpe_table = protocol_dpe_rpe_table[protocol]
        #合并发送端口
        aggregate_dport_sets = self.split_dport_rport_table(dport_rport_table)

        #创建A664PortIN        
        rgw_piport_list = xcreate_receive_a664port_nodes(list(dport_rport_table.keys()))

        rp_guid_set_in_ds = set()
        piport_guid_dict = self.get_guid_piport(rgw_piport_list)

        #打包低速消息    
        rgw_poport_list = self.buid_a664to_lowspeed_poports(rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                                dport_rport_table,dpe_rpe_table,piport_guid_dict)

        return rgw_piport_list,rgw_poport_list

    def build_lowspeed_piports_a664_poports(self,rdiu_item,protocol,protocol_dport_rport_table,protocol_dpe_rpe_table):
        """
        功能:创建低速Piport节点和A664Poport节点
        返回值:Piport列表和A664Poport列表
        """
        rgw_a664port_list = []
        rgw_piport_list = []
        if protocol not in protocol_dport_rport_table or\
            protocol not in protocol_dpe_rpe_table:
            return rgw_piport_list,rgw_a664port_list

        #按照RDIU及数据协议取出端口以及信号的对应列表
        dport_rport_table = protocol_dport_rport_table[protocol]
        dpe_rpe_table = protocol_dpe_rpe_table[protocol]
        #合并发送端口
        aggregate_dport_sets = self.split_dport_rport_table(dport_rport_table)

        #创建A429PortIN
        if protocol == A429_TO_A664:           
            rgw_piport_list = xcreate_receive_a429port_nodes(list(dport_rport_table.keys()))

        #创建RS422PortIN
        if protocol == RS422_TO_A664:           
            rgw_piport_list = xcreate_receive_rs422port_nodes(list(dport_rport_table.keys()))

        #创建CANPortIN
        elif protocol == A825_TO_A664:           
            rgw_piport_list = xcreate_receive_a825port_nodes(list(dport_rport_table.keys()))
        else:
            pass
        rp_guid_set_in_ds = set()
        piport_guid_dict = self.get_guid_piport(rgw_piport_list)

        #打包A664消息
        if protocol == A429_TO_A664:    
            rgw_a664port_list = self.buid_a429_to_a664_poports(rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                                dport_rport_table,dpe_rpe_table,piport_guid_dict)
        if protocol == RS422_TO_A664:    
            rgw_a664port_list = self.buid_rs422_to_a664_poports(rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                                dport_rport_table,dpe_rpe_table,piport_guid_dict)                
        if protocol == A825_TO_A664:     
            rgw_a664port_list = self.buid_a825_to_a664_poports(rdiu_item,aggregate_dport_sets,rp_guid_set_in_ds,\
                                dport_rport_table,dpe_rpe_table,piport_guid_dict)

        return rgw_piport_list,rgw_a664port_list

    def save_rgw_elem_xml(self,rdiu,rgw_lowpeed_port_list,rgw_a664_poport_list,protocol):
        """
        功能:将创建的RGW元素组合然后写进xml文件
        返回值:无
        """
        #对打包的A664端口进行整理   
        if len(rgw_lowpeed_port_list) == 0 and len(rgw_a664_poport_list) ==0:
            return

        #创建RGW根节点
        root_elem: etree._Element = xcreate_remotegateway_node(rdiu.Name, self.rdiu_ipaddress_dict_[rdiu],protocol)

        #同一个A664Port下的RP所在接收端口不能在同一个HardWare下，有的话则新分配一个664端口
        rgw_a664port_new_list = a664ports_group_by_sameRxHw(rgw_a664_poport_list,self.guid_item_dict_)
        for a664port_new in rgw_a664port_new_list:
            rgw_a664_poport_list.append(a664port_new)
        #!for

        #命名打包的664端口和消息
        rename_664msg_port(rgw_a664_poport_list)
        
        #组合RGW的IN和OUT部分                
        for rgw_piport in rgw_lowpeed_port_list:
            root_elem.append(rgw_piport)
        #!for
        for rgw_a664port in sorted(rgw_a664_poport_list, key=lambda x: x.attrib['Name']):
            root_elem.append(rgw_a664port)
        #!for

        rgw_fpath = os.path.join(self.out_dir_,root_elem.get("Name") + '.xml')
        xml2file(root_elem, rgw_fpath)

        #重新设置Guid
        rgw_filw_root = xml2tree(rgw_fpath).getroot()
        for A664Message in x3(rgw_filw_root).selectall(".//A664Message"):
            remove_guid_recursive(A664Message.parent())
            set_guid_recursive(A664Message.parent())    
        xml2file(rgw_filw_root, rgw_fpath)

    def build_rgw(self):
        """
        功能:输出RGW文件
        """
        for rdiu,protocol_dport_rport_table in self.rdiu_protocol_dport_rport_table_.items():    
            #获取信号对应关系     
            protocol_dpe_rpe_table = self.rdiu_protocol_dpe_rpe_table_[rdiu]     

            #创建A429PortIN
            rgw_a429port_list,rgw_a664port_list = self.build_lowspeed_piports_a664_poports(rdiu,A429_TO_A664,\
                                        protocol_dport_rport_table,protocol_dpe_rpe_table)
            self.save_rgw_elem_xml(rdiu,rgw_a429port_list,rgw_a664port_list,A429_TO_A664)

            #创建RS422PortIN
            rgw_a429port_list,rgw_a664port_list = self.build_lowspeed_piports_a664_poports(rdiu,RS422_TO_A664,\
                                        protocol_dport_rport_table,protocol_dpe_rpe_table)
            self.save_rgw_elem_xml(rdiu,rgw_a429port_list,rgw_a664port_list,RS422_TO_A664)

            #创建CANPortIN
            rgw_canport_list,rgw_a664port_list = self.build_lowspeed_piports_a664_poports(rdiu,A825_TO_A664,\
                                        protocol_dport_rport_table,protocol_dpe_rpe_table)
            self.save_rgw_elem_xml(rdiu,rgw_canport_list,rgw_a664port_list,A825_TO_A664)

            # #创建A664PortIN
            rgw_a664port_list,rgw_lowspeed_port_list = self.build_a664port_piports_lowspeed_poports(rdiu,A664_TO_LOWSPEED,\
                                        protocol_dport_rport_table,protocol_dpe_rpe_table)
            self.save_rgw_elem_xml(rdiu,rgw_lowspeed_port_list,rgw_a664port_list,A664_TO_LOWSPEED)
        #!for

    def get_guid_ritem_dict(self):
        """
        功能:获取Rport与RP的Guid对应的节点实例表
        返回值:Guid对应实例的字典
        """
        guid_item_dict = dict()
        for rports in get_children_qual_endwith(self.all_item_["/RemoteInfo"],"RPorts"):
            for rport in rports.getChildrenIter():
                guid_item_dict[rport.Guid] = rport
                for rp in rport.getChildrenIter():
                    guid_item_dict[rp.Guid] = rp
                #!for
            #!for
        #!for
        return guid_item_dict
    
    def fetch_dport_rport_table(self,protocol,dports_item):  
        """
        功能:根据总线类型，获取Dports节点下的Dport与Rport表
        返回值:Dport与Rport字典
        """     
        if protocol == A429_TO_A664:
            port_tag_list = ["A429Port"]
        if protocol == A825_TO_A664:
            port_tag_list = ["CANPort"]
        if protocol == RS422_TO_A664:
            port_tag_list = ["RS422Port"]
        if protocol == A664_TO_LOWSPEED:
            port_tag_list = ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort"]

        dport_rport_table = dict()
        for port_tag in port_tag_list:
            for dport in get_children_qual_endwith(dports_item,port_tag): 
                if dport not in dport_rport_table:
                    dport_rport_table[dport] = []
                for rport_ref in get_children_qual_endwith(dport,"RPort_Ref"):
                    rport = self.guid_item_dict_.get(rport_ref.SrcGuid)
                    if rport is None:
                        continue
                    dport_rport_table[dport].append(rport)
                #!for
            #!for
        #!for
        return dport_rport_table

    def fetch_rdiu_protocol_dport_rport_table(self):
        """
        功能:从中间文件中找出按照RDIU以及协议划分的Dport、Rport表
        返回值:RDIU以及协议划分的Dport、Rport表
        """     
        rdiu_protocol_dport_rport_table = dict()
        for rdiu in get_children_qual_endwith(self.all_item_["/RemoteInfo"],"RemoteInfo.RDIU"):
            if rdiu not in rdiu_protocol_dport_rport_table:
                rdiu_protocol_dport_rport_table[rdiu] = dict()
            for dports in get_children_qual_endwith(rdiu,"DPorts"): 
                rdiu_protocol_dport_rport_table[rdiu][A429_TO_A664] = self.fetch_dport_rport_table(A429_TO_A664,dports)
                rdiu_protocol_dport_rport_table[rdiu][A825_TO_A664] = self.fetch_dport_rport_table(A825_TO_A664,dports)
                rdiu_protocol_dport_rport_table[rdiu][RS422_TO_A664] = self.fetch_dport_rport_table(RS422_TO_A664,dports)
                rdiu_protocol_dport_rport_table[rdiu][A664_TO_LOWSPEED] = self.fetch_dport_rport_table(A664_TO_LOWSPEED,dports)
            #!for
        #!for
        return rdiu_protocol_dport_rport_table

    def fetch_dpe_rpe_table(self,dport):
        """
        功能:从Dport节点下的Dp、Rp表
        返回值:dp、rp表
        """  
        dpe_rpe_table = dict()
        for rp_ref in get_all_children_recursive(dport,"RP_Ref"): 
            rpe = self.guid_item_dict_.get(rp_ref.SrcGuid)
            if rpe is None:
                continue   
            dpe = rp_ref.getParent() 
            if dpe not in dpe_rpe_table:
                dpe_rpe_table[dpe] = []
            dpe_rpe_table[dpe].append(rpe)
        #!for
        return dpe_rpe_table

    def get_rdiu_protocol_dpe_rpe_table(self,rdiu_protocol_dport_rport_table):
        """
        功能:从Dport、Rport表中找出dp、rp表
        返回值:dp、rp表
        """  
        rdiu_protocol_dpe_rpe_table = dict()
        for rdiu, protocol_dport_rport in rdiu_protocol_dport_rport_table.items():
            if rdiu not in rdiu_protocol_dpe_rpe_table:
                rdiu_protocol_dpe_rpe_table[rdiu] = dict()
            for prorocol,dport_rport in protocol_dport_rport.items():
                if prorocol not in rdiu_protocol_dpe_rpe_table[rdiu]:
                    rdiu_protocol_dpe_rpe_table[rdiu][prorocol] = dict()
                for dport in dport_rport.keys():
                    dpe_rpe_table = self.fetch_dpe_rpe_table(dport)
                    for dpe,rpe_list in dpe_rpe_table.items():
                        if dpe not in  rdiu_protocol_dpe_rpe_table[rdiu][prorocol]:
                            rdiu_protocol_dpe_rpe_table[rdiu][prorocol][dpe] = []
                        rdiu_protocol_dpe_rpe_table[rdiu][prorocol][dpe].extend(rpe_list)
                    #!for
                #!for
            #!for
        #!for
        return rdiu_protocol_dpe_rpe_table

                    


from lxml import etree
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple)
from copy import copy, deepcopy
from x3 import x3
from .attribsetting import support_node_attri
import uuid
UD = 'Undefined'

A429_TO_A664 = 1
RS422_TO_A664 = 2
A825_TO_A664 = 3
A664_TO_LOWSPEED = 4

def remove_guid_recursive(elem: x3):
    attri_set = set()
    for attri, value in elem._elem.items():
        attri_set.add(attri)
    if "Guid" in attri_set:
        elem['Guid'] = UD
    for x in elem:
        remove_guid_recursive(x)

def set_guid_recursive( elem: x3):
    attri_set = set()
    for attri, value in elem._elem.items():
        attri_set.add(attri)
    if "Guid" in attri_set:
        elem['Guid'] = 'a'+str(uuid.uuid4())+'a'
    for x in elem:
        set_guid_recursive(x)

def get_item_port(item):
	"""
	功能:获取实例的Port父节点
	返回值:Port实例
	"""
	if not item:
		return None
	if item.getClassName() in  ["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort",\
					"A429Port", "CANPort",  "AnalogPort","RS422Port"]:
		return item
	return get_item_port(item.getParent())

def get_item_rdiu(item):
	"""
	功能:获取中间文件实例的所在的RDIU节点
	返回值:RDIU实例
	"""
	if not item:
		return None
	if item.getClassName() == "RDIU":
		return item
	return get_item_rdiu(item.getParent())
	
def get_children_qual_endwith(item,end_qual):
	"""
	功能:获取以指定字符串结尾的QualName实例
	返回值:子节点实例列表
	"""
	all_children = []
	for child in item.getChildrenIter():
		if child.getClassQualName().endswith(end_qual):
			all_children.append(child)
		else:
			all_children.extend(get_children_qual_endwith(child, end_qual))
	return all_children

def get_all_children_recursive(item,tag):
	"""
	功能:获取所有指定节点名的子节点实例,所有包含tag的层级
		如下图，可用root查找所有的A节点
		<Root>
		<A> <-----
			<B>
				<A> <-------
		<B>
			<A> <------
	返回值:所有子节点实例列表
	"""
	all_children = []
	for child in item.getChildrenIter():
		if child.getClassName() == tag:
			all_children.append(child)
		all_children.extend(get_all_children_recursive(child, tag))
	return all_children

def is_support_attri(attri,elem):
	"""
	功能:判断属性是否是中间文件需要
	返回值:True 需要,False 不需要
	"""  
	if elem.getClassName() not in support_node_attri:
		return False
	if attri not in support_node_attri[elem.getClassName()]:
		return False
	return True

def build_elem(elem):
	"""
	功能:根据elem实例的属性生成xml元素节点
	返回值:xml节点
	"""
	new_elem = etree.Element(elem.getClassName())
	attri_list:Dict = dict()
	for attri, value in elem.items():
		if is_support_attri(attri,elem) is False:
			continue
		attri_list[attri] = value
	
	if elem.getClassName() in frozenset(["A653SamplingPort", "A653QueuingPort", "HFSamplingPort", "HFQueuingPort",
						"A429Port","RS422Port","AnalogPort","CANPort"]):
		attri_list["AppName"] = elem.getParent().Name
		attri_list["HwName"] = elem.getParent().Hardware
		

	elem_cls = elem.classDef if hasattr(elem,"classDef")   else None
	if elem_cls is None:
		return assign(new_elem,attri_list)
		
	for attri, value in elem_cls.items():
		if "Notes" == attri:#特殊处理
			attri = "ClsNotes"
		if is_support_attri(attri,elem) is False:
			continue
		if attri in attri_list:
			continue
		attri_list[attri] = value
	
	return assign(new_elem,attri_list)

def assign(elem:etree.Element,attri_value_dict:Dict):
	"""
	功能:给节点赋值属性和值
	返回值:节点元素
	"""  
	for attri,value in attri_value_dict.items():
		elem.set(attri, str(value))
	return elem

def sort_rxport_hw(rport_list):
	"""
	功能:对接收端口按照设备进行分组，若设备存在多个接收端口剩下的接收端口放在另一个字典里
	返回值:设备与接收端口对应字典和已存在设备的接收端口列表
	"""
	group_hw_dict = dict()
	exrport_list = []
	for rport in rport_list:
		rxhw = rport.HwName
		if rxhw not in group_hw_dict:
			group_hw_dict[rxhw] = rport
		else:
			exrport_list.append(rport)
	#!for
	return group_hw_dict,exrport_list

def rename_664msg_port(rgw_a664portlist):
	"""
	功能:对A664端口和A664Msg先排序在命名
	返回值:无
	"""
	HFS_COUNT = 0
	HFQ_COUNT = 0
	for rgw_a664port in sorted(rgw_a664portlist, key=lambda x: x.attrib['Name']):
		name = rgw_a664port.attrib["Name"]
		type_ = name[:name.find('?')]
		if type_ == 'HFS':
			HFS_COUNT += 1
			rgw_a664port.attrib['Name'] = name.replace(
				'?', str(HFS_COUNT), 1)
		elif type_ == 'HFQ':
			HFQ_COUNT += 1
			rgw_a664port.attrib['Name'] = name.replace(
				'?', str(HFQ_COUNT), 1)
		#elif
		a664msg = x3(rgw_a664port).select(".//A664Message")
		if a664msg is None:
			continue
		a664msg_name = a664msg.attrib("Name")
		if type_ == 'HFS':
			a664msg.__setitem__('Name',a664msg_name +"_S_"+str(HFS_COUNT))
		elif type_ == 'HFQ':
			a664msg.__setitem__('Name',a664msg_name +"_Q_"+str(HFQ_COUNT))
		#elif
	#!for
	
def a664ports_group_by_sameRxHw(rgw_a664portlist,guid_item_dict):
	"""
	功能:同一个664端口下不能存在相同设备的接收端口，若存在则新分配在一个A664端口里
	返回值:新增的A664端口列表
	"""
	a664port_rxport_rp_table=dict()
	for rgw_a664port in rgw_a664portlist:    
		if rgw_a664port not in a664port_rxport_rp_table:
			a664port_rxport_rp_table[rgw_a664port] = dict()
		#!if
		for gw_ref in x3(rgw_a664port).selectall(".//Gw_Pub_Ref"): 
			rp = guid_item_dict[gw_ref.attrib("DestGuid")]
			rport = rp.getParent()            
			if rport not in a664port_rxport_rp_table[rgw_a664port]:
				a664port_rxport_rp_table[rgw_a664port][rport] = []
			a664port_rxport_rp_table[rgw_a664port][rport].append(gw_ref)
		#!for
    #!for           
	same_rxhw_a664port_rport_dict = dict()
	for a664port,rxport_rp_table in a664port_rxport_rp_table.items():
		rxhw_set = set()
		for rport,gw_ref_list in rxport_rp_table.items():
			rxhw = rport.HwName
			if rxhw not in rxhw_set:
				rxhw_set.add(rxhw)
			else:
				if a664port not in same_rxhw_a664port_rport_dict:
					same_rxhw_a664port_rport_dict[a664port] = []
				same_rxhw_a664port_rport_dict[a664port].append(rport)
                #!for
            #!else
        #!for
    #!for

	rgw_a664port_new_list = []
	for a664port,rport_list in same_rxhw_a664port_rport_dict.items():
		rxport_rp_table = a664port_rxport_rp_table[a664port]
		group1_hw_dict,exrport_list = sort_rxport_hw(rport_list)
        
		while len(group1_hw_dict)>0:
			a664port_new = deepcopy(a664port)
			rgw_a664port_new_list.append(a664port_new)

			gw_ref_guid_set = []
			for rport in group1_hw_dict.values():
				gw_ref_list = rxport_rp_table[rport]
				gw_ref_guid_set.extend([gw.attrib("DestGuid") for gw in gw_ref_list])
			#!for

			for gw_ref in x3(a664port_new).selectall(".//Gw_Pub_Ref"):
				if gw_ref.attrib("DestGuid") in gw_ref_guid_set:
					continue
				else:
					gw_ref.remove()
			#!for

			for gw_ref in x3(a664port).selectall(".//Gw_Pub_Ref"):
				if gw_ref.attrib("DestGuid") in gw_ref_guid_set:
					gw_ref.remove()                          
				else:
					continue
            #!for
			group1_hw_dict,exrport_list = sort_rxport_hw(exrport_list)
		#!while
    #!for
	return rgw_a664port_new_list

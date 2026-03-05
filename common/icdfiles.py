import glob
import os
from copy import copy, deepcopy
from typing import Any, Dict, List, Optional, Set, Tuple, Union

import networkx as nx
from lxml import etree
from networkx import DiGraph
from x3 import x3, x3_group

from .ngraph import NetworkGraph
from .utility import XmlElemPuller, XmlFilePuller

def view_phygraph(dg: DiGraph, filename: str):
    NetworkGraph.visualize(dg, filename)


class IcdReader:
    """
    Icd File Reader
    """
    def __init__(self, appinfo_ICD:str):
        """
        """
        self._xmlpuller = XmlFilePuller(cachesize=2000)
        self._xmlelempuller = XmlElemPuller(self._xmlpuller, cachesize=8000)
        self._physgraph: Optional[nx.DiGraph] = None

        if os.path.isfile(appinfo_ICD):
            self._appinfo_root  =  self._xmlpuller.get(appinfo_ICD).getroot()
            self._guid_elem_map = self.fetch_guid_elem(self._appinfo_root)
        elif os.path.isdir(appinfo_ICD):
                from ConverICD import appinfo
                from ConverICD import neteworktopo

                self._topo_root = neteworktopo.buid_networktopo(appinfo_ICD)
                self._appinfo_root = appinfo.buld_appinfo(appinfo_ICD)
                self._guid_elem_map = self.fetch_guid_elem(self._appinfo_root)

    def fetch_guid_elem(self,root_elem:etree._Element):
        guid_elem_map:Dict[str,etree._Element] = dict()
        for elem in root_elem.iter():
            elem_guid = elem.attrib.get("Guid", None)
            if elem_guid is None:
                continue
            guid_elem_map[elem_guid] = elem
        return guid_elem_map

    def getelem(self, guid:str) -> Optional[etree._Element]:
        if guid not in  self._guid_elem_map:
           return None
        else:
            return  self._guid_elem_map[guid]
        
    def tx_app(self,elem: x3):
        parent = elem.parent()
        if not parent:
            return None
        if parent.tag == "Application":
            return parent
        else:
            return self.tx_app(parent)

    def getclselem(self, srcguid) -> Optional[etree._Element]:
        elem = self.getelem(srcguid)
        return elem

    def getphysgraph(self) -> nx.DiGraph:
        if self._physgraph is None:
            self._physgraph = NetworkGraph.build_physgraph(self)
        return self._physgraph

    def port_node(self,elem: x3):
        parent = elem.parent()
        if not parent:
            return None
        if "PORT" in parent._elem.tag.upper():
            return parent
        else:
            return self.port_node(parent)


class NetworkTopo:
    def __init__(self, dg: nx.DiGraph,topo_root:x3):
        self._dg = dg
        self._es_hwtype_dict = self.fetch_endsystem_hwtype(topo_root)

    def is_switch(self,hw_name:str):
        if hw_name in self._es_hwtype_dict and \
            self._es_hwtype_dict[hw_name] in ['ACS','ARS']:
            return True
        return False

    def is_gpm_riu(self,hw_name:str):
        if hw_name in self._es_hwtype_dict and \
            self._es_hwtype_dict[hw_name] in ['GPM', 'RIU']:    # glzhu modify, 2020-8-24, RDIU software use A653
            return True
        return False
    
    def fetch_endsystem_hwtype(self,topo_root:x3):
        es_hwtype_dict:Dict[str,str] = dict()
        for es in topo_root.selectall(".//EndSystem"):
            es_hwtype_dict[es.attrib("Name")] = es.attrib("HwType")
        return es_hwtype_dict  

    def nodes(self) -> Any:
        return self._dg.nodes

    def out_hws(self, hw: str) -> List[str]:
        """
        return hardware lists contains hardware linked to this `hw` and the link direction is
        `hw` ------> hw_)
        since Network is unidirectional graph.
        """
        return list(self._dg.successors(hw))

    def in_hws(self, hw: str) -> List[str]:
        """
        return hardware lists contains hardware linked to this `hw` and the link direction is
        `hw` <------ hw_)
        since Network is unidirectional graph.
        """
        return list(self._dg.predecessors(hw))

    def linkage(self, srchw: str, dsthw: str) -> Dict[str, str]:
        """
        return linkage information between srchw and dsthw
        Notice that linkage here is _direct_ linkage, if there is any other hardware between 
        them please use `hops` instead.
        """
        return self._dg[srchw][dsthw]

    def hw_info(self, hw: str) -> Dict[str, str]:
        """
        return hardware informations
        """
        return self._dg.nodes[hw]

    def hops(self, srchw: str, dsthw: str) -> Tuple[List[str], List[Dict[str, str]]]:
        """
        return hops information between srchw and dsthw
        return list contains
        ( [ hardware0, hardware1, hardware2 ], [ {edge_info0-1}, {edge_info1-2} ] )
        """
        path: List[str] = nx.shortest_path(self._dg, srchw, dsthw)
        pairs = zip(path[0:-1], path[1:])
        hops: List[Dict[str, str]] = []
        for src, dst in pairs:
            hops.append(self._dg[src][dst])
        #!for
        return path, hops

    def all_hops(self, srchw: str, dsthw: str) -> List[Tuple[List[str], List[Dict[str, str]]]]:
        """
        return all hops information between srchw and dsthw
        [ 
          ( [ hardware0, hardware1, hardware2 ], [ {edge_info0-1}, {edge_info1-2} ] )
          ( [ hardware0, hardware3, hardware2 ], [ {edge_info0-3}, {edge_info1-3} ] ) 
        ]
        """

        ''' zhual delete: may be lack of Nwtwork B,not use all_shortest_paths
        path_list: List[List[str]] = list(
            nx.all_shortest_paths(self._dg, srchw, dsthw))
        for path in path_list:

            # FIXED: hops must be switches
            if len(path) == 2:
                continue
            invalidpath = False
            for hw in path[1:-1]:
                if "ARS" not in hw and "ACS" not in hw:
                    invalidpath = True
            #!for
            if invalidpath:
                continue

            valid_path_list.append(path)
            pairs = zip(path[0:-1], path[1:])
            hops: List[Dict[str, str]] = []
            for src, dst in pairs:
                hops.append(self._dg[src][dst])
            #!for
            hops_list.append(hops)
        #!for
        '''
        # NOT SHORTEST PATH BUT PATH..
        hops_list: List[List[Dict[str, str]]] = []
        valid_path_list: List[List[str]] = []

        if len(valid_path_list) == 0:
            all_simple_paths = sorted(list(nx.all_simple_paths(self._dg, srchw, dsthw, cutoff=5)), key=lambda x: len(x))
            for path in all_simple_paths:
                invalidpath = False
                sw_set = set()
                for hw in path[1:-1]:
                    if self.is_switch(hw) is False:
                        invalidpath = True
                    
                    if hw in sw_set:
                        invalidpath = True
                    else:
                        sw_set.add(hw)
                # !for
                if invalidpath:
                    continue

                pairs = zip(path[0:-1], path[1:])
                hops: List[Dict[str, str]] = []
                for src, dst in pairs:
                    hops.append(self._dg[src][dst])
                # !for
                #            
                valid_path_list.append(path)
                hops_list.append(hops)
                
            #!for
        return list(zip(valid_path_list, hops_list))
